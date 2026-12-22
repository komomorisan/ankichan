// Copyright: Anki Software, LLC and contributors
// License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html

use std::path::PathBuf;

use anki::backend::init_backend;
use anki_proto::backend::BackendInit;
use ankichan_desktop::addon_host::AddonHost;
use ankichan_desktop::events::EventBus;
use ankichan_desktop::events::HostEvent;
use ankichan_desktop::server::start_server;
use ankichan_desktop::server::AppConfig;
use ankichan_desktop::server::AppState;
use prost::Message;
use reqwest::StatusCode;
use serde_json::json;
use serde_json::Value;

fn create_backend() -> anki::backend::Backend {
    let init = BackendInit {
        preferred_langs: vec!["en_US".to_string()],
        locale_folder_path: String::new(),
        server: false,
    };
    let mut bytes = Vec::new();
    init.encode(&mut bytes).unwrap();
    init_backend(&bytes).unwrap()
}

#[tokio::test]
async fn server_routes_csp_auth_and_named_rpc() {
    let tmp = tempfile::tempdir().unwrap();
    let svelte_dir = tmp.path().join("sveltekit");
    let web_dir = tmp.path().join("web");
    std::fs::create_dir_all(&svelte_dir).unwrap();
    std::fs::create_dir_all(&web_dir).unwrap();
    std::fs::write(
        svelte_dir.join("index.html"),
        r#"<!doctype html><html><head><meta http-equiv="content-security-policy" content="script-src 'self' 'sha256-ABCDEF=='"></head><body>ok</body></html>"#,
    )
    .unwrap();

    let token = "test-secret-token".to_string();
    let state = AppState::new(
        create_backend(),
        AppConfig {
            host: "127.0.0.1".into(),
            port: 0,
            sveltekit_dir: svelte_dir,
            web_assets_dir: web_dir,
            api_token: token.clone(),
        },
        EventBus::default(),
        None,
    );
    let (addr, handle) = start_server(state).await.unwrap();
    let base = format!("http://{addr}");
    let client = reqwest::Client::new();

    // Collection is not open yet -> 503.
    let res = client
        .get(format!("{base}/_anki/readyz"))
        .send()
        .await
        .unwrap();
    assert_eq!(res.status(), StatusCode::SERVICE_UNAVAILABLE);

    // Bridge shim is served as JS.
    let res = client
        .get(format!("{base}/_anki/bridge-shim.js"))
        .send()
        .await
        .unwrap();
    assert_eq!(res.status(), StatusCode::OK);
    let js = res.text().await.unwrap();
    assert!(js.contains("bridgeCommand"));

    // Protected RPC requires Bearer token.
    let res = client
        .post(format!("{base}/_anki/getDeckNames"))
        .send()
        .await
        .unwrap();
    assert_eq!(res.status(), StatusCode::UNAUTHORIZED);

    // With Bearer token, named RPC dispatches into Rust Backend (returns 500 CollectionNotOpen, proving lookup succeeded).
    let res = client
        .post(format!("{base}/_anki/getDeckNames"))
        .bearer_auth(&token)
        .send()
        .await
        .unwrap();
    assert_ne!(res.status(), StatusCode::NOT_FOUND);
    assert_ne!(res.status(), StatusCode::UNAUTHORIZED);

    // Untrusted SvelteKit route gets strict script-src with extracted sha256 hash.
    let res = client.get(format!("{base}/editor")).send().await.unwrap();
    assert_eq!(res.status(), StatusCode::OK);
    let csp = res
        .headers()
        .get("content-security-policy")
        .unwrap()
        .to_str()
        .unwrap()
        .to_string();
    assert!(csp.contains("'sha256-ABCDEF=='"));
    assert!(csp.contains("form-action 'none'"));

    // Trusted SvelteKit route gets frame-ancestors 'none'.
    let res = client.get(format!("{base}/graphs")).send().await.unwrap();
    assert_eq!(res.status(), StatusCode::OK);
    let csp = res
        .headers()
        .get("content-security-policy")
        .unwrap()
        .to_str()
        .unwrap()
        .to_string();
    assert_eq!(csp, "frame-ancestors 'none'");

    // Root redirects to /deck-browser so SvelteKit client router never lands on /.
    let no_redirect = reqwest::Client::builder()
        .redirect(reqwest::redirect::Policy::none())
        .build()
        .unwrap();
    let res = no_redirect.get(format!("{base}/")).send().await.unwrap();
    assert_eq!(res.status(), StatusCode::TEMPORARY_REDIRECT);
    assert_eq!(
        res.headers().get("location").unwrap().to_str().unwrap(),
        "/deck-browser"
    );

    handle.abort();
}

#[tokio::test]
async fn live_python_addon_host_integration() {
    let tmp = tempfile::tempdir().unwrap();
    let addons_dir = tmp.path().join("addons21");
    let addon_dir = addons_dir.join("rust_bridge_demo");
    let web_export_dir = addon_dir.join("web");
    std::fs::create_dir_all(&web_export_dir).unwrap();
    std::fs::write(web_export_dir.join("hello.js"), "export const ok = true;").unwrap();
    std::fs::write(
        addon_dir.join("__init__.py"),
        r#"
from aqt import mw
from aqt.qt import QAction, qconnect
from aqt.utils import showInfo

mw.addonManager.setWebExports(__name__, r"web/.*\.js$")
act = QAction("Demo Action", mw)
qconnect(act.triggered, lambda: showInfo("triggered from Rust!"))
mw.form.menuTools.addAction(act)
"#,
    )
    .unwrap();

    let host_script = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("addon_host")
        .join("bridge_server.py");
    let events = EventBus::default();
    let mut rx = events.subscribe();

    let host = AddonHost::spawn("python3", &host_script, &addons_dir, events.clone(), false)
        .await
        .unwrap();
    let summary = host.load_addons().await.unwrap();
    assert_eq!(summary["loaded"], json!(["rust_bridge_demo"]));

    let token = "tok123".to_string();
    let state = AppState::new(
        create_backend(),
        AppConfig {
            host: "127.0.0.1".into(),
            port: 0,
            sveltekit_dir: tmp.path().to_path_buf(),
            web_assets_dir: tmp.path().to_path_buf(),
            api_token: token.clone(),
        },
        events,
        Some(host),
    );
    let (addr, handle) = start_server(state.clone()).await.unwrap();
    let base = format!("http://{addr}");
    let client = reqwest::Client::new();

    // Fetch menus registered by the legacy Python add-on.
    let menus: Value = client
        .get(format!("{base}/_anki/addons/menus"))
        .send()
        .await
        .unwrap()
        .json()
        .await
        .unwrap();
    let action_id = menus["menus"]["Tools"]["actions"][0]["id"]
        .as_str()
        .unwrap()
        .to_string();

    // Trigger that QAction from Rust -> HTTP -> Python -> QAction.triggered -> showInfo event back to Rust EventBus.
    let invoke_res = client
        .post(format!("{base}/_anki/addons/invoke"))
        .bearer_auth(&token)
        .json(&json!({ "action_id": action_id }))
        .send()
        .await
        .unwrap();
    assert_eq!(invoke_res.status(), StatusCode::OK);

    let mut got_show_info = false;
    while let Ok(ev) = tokio::time::timeout(std::time::Duration::from_secs(2), rx.recv()).await {
        if let Ok(HostEvent::ShowInfo { text, .. }) = ev {
            assert_eq!(text, "triggered from Rust!");
            got_show_info = true;
            break;
        }
    }
    assert!(got_show_info, "expected ShowInfo event from Python add-on");

    // Fetch add-on web export served via Rust HTTP server.
    let res = client
        .get(format!("{base}/_addons/rust_bridge_demo/web/hello.js"))
        .send()
        .await
        .unwrap();
    assert_eq!(res.status(), StatusCode::OK);
    assert_eq!(res.text().await.unwrap(), "export const ok = true;");

    if let Some(h) = state.addon_host.as_ref() {
        let _ = h.shutdown().await;
    }
    handle.abort();
}
