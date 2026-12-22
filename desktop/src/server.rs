// Copyright: Anki Software, LLC and contributors
// License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html

use std::collections::HashMap;
use std::convert::Infallible;
use std::net::SocketAddr;
use std::path::Component;
use std::path::Path;
use std::path::PathBuf;
use std::sync::Arc;
use std::time::Duration;

use anki::backend::Backend;
use anki_proto::collection::NestedOpChanges;
use anki_proto::collection::OpChanges;
use anki_proto::collection::OpChangesOnly;
use axum::body::Body;
use axum::body::Bytes;
use axum::extract::Path as AxumPath;
use axum::extract::Query;
use axum::extract::State;
use axum::http::header;
use axum::http::HeaderMap;
use axum::http::HeaderValue;
use axum::http::Response;
use axum::http::StatusCode;
use axum::response::sse::Event;
use axum::response::sse::Sse;
use axum::response::IntoResponse;
use axum::routing::get;
use axum::routing::post;
use axum::Json;
use axum::Router;
use futures::stream::Stream;
use prost::Message;
use rand::distr::Alphanumeric;
use rand::RngExt;
use serde::Deserialize;
use serde_json::json;
use serde_json::Value;
use tokio::sync::RwLock;

use crate::addon_host::AddonHost;
use crate::csp;
use crate::events::EventBus;
use crate::events::HostEvent;

const BRIDGE_SHIM_JS: &str = include_str!("../assets/bridge-shim.js");

/// Endpoints allowed without a Bearer token (used by sandboxed reviewer/previewer).
const UNAUTH_ALLOWED_ENDPOINTS: &[&str] = &[
    "getSchedulingStatesWithContext",
    "setSchedulingStates",
    "i18nResources",
    "congratsInfo",
];

#[derive(Clone)]
pub struct AppConfig {
    pub host: String,
    pub port: u16,
    pub sveltekit_dir: PathBuf,
    pub web_assets_dir: PathBuf,
    pub api_token: String,
}

impl AppConfig {
    pub fn generate_token() -> String {
        rand::rng()
            .sample_iter(&Alphanumeric)
            .take(43)
            .map(char::from)
            .collect()
    }
}

#[derive(Clone, Debug)]
pub struct LegacyPageEntry {
    pub html: String,
    pub is_editor: bool,
}

#[derive(Clone)]
pub struct AppState {
    pub backend: Backend,
    pub config: Arc<AppConfig>,
    pub events: EventBus,
    pub addon_host: Arc<Option<AddonHost>>,
    pub legacy_pages: Arc<RwLock<HashMap<String, LegacyPageEntry>>>,
    pub actual_port: Arc<RwLock<u16>>,
}

impl AppState {
    pub fn new(
        backend: Backend,
        config: AppConfig,
        events: EventBus,
        addon_host: Option<AddonHost>,
    ) -> Self {
        let port = config.port;
        Self {
            backend,
            config: Arc::new(config),
            events,
            addon_host: Arc::new(addon_host),
            legacy_pages: Arc::new(RwLock::new(HashMap::new())),
            actual_port: Arc::new(RwLock::new(port)),
        }
    }
}

pub fn build_router(state: AppState) -> Router {
    Router::new()
        .route("/_anki/readyz", get(handle_readyz))
        .route("/_anki/bridge-shim.js", get(handle_bridge_shim))
        .route("/_anki/events", get(handle_events))
        .route("/_anki/bridge", post(handle_bridge_command))
        .route("/_anki/legacyPageData", get(handle_legacy_page_data))
        .route("/_anki/addons/menus", get(handle_addon_menus))
        .route("/_anki/addons/invoke", post(handle_addon_invoke))
        .route(
            "/_anki/addons/widget_event",
            post(handle_addon_widget_event),
        )
        .route(
            "/_anki/{*path}",
            get(handle_anki_static).post(handle_backend_rpc),
        )
        .route("/_app/{*path}", get(handle_svelte_app_asset))
        .route("/_addons/{addon}/{*path}", get(handle_addon_web_export))
        .route("/favicon.ico", get(handle_favicon))
        .route("/", get(handle_root))
        .route("/{*path}", get(handle_catch_all))
        .with_state(state)
}

pub async fn start_server(
    state: AppState,
) -> anyhow::Result<(SocketAddr, tokio::task::JoinHandle<()>)> {
    let addr: SocketAddr = format!("{}:{}", state.config.host, state.config.port).parse()?;
    let listener = tokio::net::TcpListener::bind(addr).await?;
    let local_addr = listener.local_addr()?;
    *state.actual_port.write().await = local_addr.port();

    let app = build_router(state);
    let handle = tokio::spawn(async move {
        let _ = axum::serve(listener, app).await;
    });
    Ok((local_addr, handle))
}

fn is_valid_local_origin(headers: &HeaderMap, bind_host: &str) -> bool {
    if bind_host == "0.0.0.0" {
        return true;
    }
    if let Some(origin) = headers.get(header::ORIGIN).and_then(|v| v.to_str().ok()) {
        if !origin.starts_with("http://127.0.0.1")
            && !origin.starts_with("http://localhost")
            && !origin.starts_with("tauri://")
            && origin != "null"
        {
            return false;
        }
    }
    if let Some(host) = headers.get(header::HOST).and_then(|v| v.to_str().ok()) {
        let hostname = host.split(':').next().unwrap_or(host);
        if hostname != "127.0.0.1" && hostname != "localhost" && hostname != "[::1]" {
            return false;
        }
    }
    true
}

fn check_bearer_auth(headers: &HeaderMap, expected_token: &str) -> bool {
    let Some(auth) = headers
        .get(header::AUTHORIZATION)
        .and_then(|v| v.to_str().ok())
    else {
        return false;
    };
    let Some(provided) = auth.strip_prefix("Bearer ") else {
        return false;
    };
    provided == expected_token
}

fn sanitize_relative_path(raw: &str) -> Option<PathBuf> {
    let mut out = PathBuf::new();
    for component in Path::new(raw).components() {
        match component {
            Component::Normal(part) => out.push(part),
            Component::CurDir => {}
            Component::ParentDir | Component::RootDir | Component::Prefix(_) => return None,
        }
    }
    Some(out)
}

fn guess_mime(path: &Path) -> &'static str {
    match path
        .extension()
        .and_then(|e| e.to_str())
        .map(|s| s.to_ascii_lowercase())
        .as_deref()
    {
        Some("html") | Some("htm") => "text/html; charset=utf-8",
        Some("js") | Some("mjs") => "application/javascript; charset=utf-8",
        Some("css") => "text/css; charset=utf-8",
        Some("json") => "application/json; charset=utf-8",
        Some("svg") => "image/svg+xml",
        Some("png") => "image/png",
        Some("jpg") | Some("jpeg") => "image/jpeg",
        Some("gif") => "image/gif",
        Some("webp") => "image/webp",
        Some("ico") => "image/x-icon",
        Some("woff2") => "font/woff2",
        Some("woff") => "font/woff",
        Some("ttf") => "font/ttf",
        Some("mp3") => "audio/mpeg",
        Some("ogg") => "audio/ogg",
        Some("wav") => "audio/wav",
        Some("mp4") => "video/mp4",
        Some("webm") => "video/webm",
        Some("wasm") => "application/wasm",
        _ => "application/octet-stream",
    }
}

fn binary_response(status: StatusCode, content_type: &str, body: Vec<u8>) -> Response<Body> {
    Response::builder()
        .status(status)
        .header(header::CONTENT_TYPE, content_type)
        .body(Body::from(body))
        .unwrap()
}

async fn serve_file_with_headers(
    path: &Path,
    csp_header: Option<&str>,
    cache_control: Option<&str>,
) -> Response<Body> {
    match tokio::fs::read(path).await {
        Ok(bytes) => {
            let mut builder = Response::builder()
                .status(StatusCode::OK)
                .header(header::CONTENT_TYPE, guess_mime(path));
            if let Some(csp_val) = csp_header {
                builder = builder.header("Content-Security-Policy", csp_val);
            }
            if let Some(cc) = cache_control {
                builder = builder.header(header::CACHE_CONTROL, cc);
            }
            builder.body(Body::from(bytes)).unwrap()
        }
        Err(_) => (StatusCode::NOT_FOUND, "not found").into_response(),
    }
}

async fn handle_readyz(State(state): State<AppState>) -> impl IntoResponse {
    if state.backend.is_collection_open() {
        (StatusCode::OK, "ok")
    } else {
        (StatusCode::SERVICE_UNAVAILABLE, "collection not open")
    }
}

async fn handle_bridge_shim() -> impl IntoResponse {
    Response::builder()
        .status(StatusCode::OK)
        .header(
            header::CONTENT_TYPE,
            "application/javascript; charset=utf-8",
        )
        .header(header::CACHE_CONTROL, "no-store")
        .body(Body::from(BRIDGE_SHIM_JS))
        .unwrap()
}

async fn handle_events(
    State(state): State<AppState>,
) -> Sse<impl Stream<Item = Result<Event, Infallible>>> {
    let rx = state.events.subscribe();
    let unfold = futures::stream::unfold(rx, |mut rx| async move {
        loop {
            match rx.recv().await {
                Ok(ev) => {
                    let data = serde_json::to_string(&ev).unwrap_or_else(|_| "{}".to_string());
                    return Some((Ok(Event::default().data(data)), rx));
                }
                Err(tokio::sync::broadcast::error::RecvError::Lagged(_)) => continue,
                Err(tokio::sync::broadcast::error::RecvError::Closed) => return None,
            }
        }
    });
    Sse::new(unfold).keep_alive(
        axum::response::sse::KeepAlive::new()
            .interval(Duration::from_secs(15))
            .text("ping"),
    )
}

#[derive(Deserialize)]
struct BridgeRequest {
    cmd: String,
    #[serde(default)]
    context: Option<String>,
}

async fn handle_bridge_command(
    State(state): State<AppState>,
    headers: HeaderMap,
    Json(req): Json<BridgeRequest>,
) -> Response<Body> {
    if !is_valid_local_origin(&headers, &state.config.host) {
        return (StatusCode::FORBIDDEN, "forbidden origin").into_response();
    }
    if !check_bearer_auth(&headers, &state.config.api_token) {
        return (StatusCode::UNAUTHORIZED, "unauthorized").into_response();
    }

    // Give legacy Python add-ons first crack via webview_did_receive_js_message.
    if let Some(host) = state.addon_host.as_ref() {
        let context = req.context.as_deref().unwrap_or("unknown");
        if let Ok(res) = host
            .fire_hook(
                "webview_did_receive_js_message",
                json!([[false, null], req.cmd, context]),
            )
            .await
        {
            if let Some(arr) = res.as_array() {
                if arr.first().and_then(Value::as_bool) == Some(true) {
                    let val = arr.get(1).cloned().unwrap_or(Value::Null);
                    return Json(json!({ "handled": true, "result": val })).into_response();
                }
            }
        }
    }

    let cmd = req.cmd.as_str();
    let result = match cmd {
        "domDone" | "editorReady" => json!({ "ok": true }),
        _ => json!({ "ok": true, "cmd": cmd }),
    };
    Json(json!({ "handled": true, "result": result })).into_response()
}

#[derive(Deserialize)]
struct LegacyPageQuery {
    id: String,
}

async fn handle_legacy_page_data(
    State(state): State<AppState>,
    Query(query): Query<LegacyPageQuery>,
) -> Response<Body> {
    let pages = state.legacy_pages.read().await;
    let Some(entry) = pages.get(&query.id) else {
        return (StatusCode::NOT_FOUND, "legacy page not found").into_response();
    };
    let port = *state.actual_port.read().await;
    let csp_val = if entry.is_editor {
        csp::legacy_editor_csp(port)
    } else {
        csp::TRUSTED_PAGE_CSP.to_string()
    };
    Response::builder()
        .status(StatusCode::OK)
        .header(header::CONTENT_TYPE, "text/html; charset=utf-8")
        .header("Content-Security-Policy", csp_val)
        .body(Body::from(entry.html.clone()))
        .unwrap()
}

async fn handle_addon_menus(State(state): State<AppState>) -> Response<Body> {
    if let Some(host) = state.addon_host.as_ref() {
        match host.get_menus().await {
            Ok(menus) => return Json(menus).into_response(),
            Err(err) => {
                return (StatusCode::INTERNAL_SERVER_ERROR, err.to_string()).into_response()
            }
        }
    }
    Json(json!({ "menus": {} })).into_response()
}

#[derive(Deserialize)]
struct InvokeActionRequest {
    action_id: String,
}

async fn handle_addon_invoke(
    State(state): State<AppState>,
    headers: HeaderMap,
    Json(req): Json<InvokeActionRequest>,
) -> Response<Body> {
    if !check_bearer_auth(&headers, &state.config.api_token) {
        return (StatusCode::UNAUTHORIZED, "unauthorized").into_response();
    }
    if let Some(host) = state.addon_host.as_ref() {
        match host.invoke_menu_action(&req.action_id).await {
            Ok(val) => return Json(val).into_response(),
            Err(err) => {
                return (StatusCode::INTERNAL_SERVER_ERROR, err.to_string()).into_response()
            }
        }
    }
    (StatusCode::NOT_FOUND, "add-on host disabled").into_response()
}

#[derive(Deserialize)]
struct WidgetEventRequest {
    widget_id: String,
    event: String,
    #[serde(default)]
    value: Value,
}

async fn handle_addon_widget_event(
    State(state): State<AppState>,
    headers: HeaderMap,
    Json(req): Json<WidgetEventRequest>,
) -> Response<Body> {
    if !check_bearer_auth(&headers, &state.config.api_token) {
        return (StatusCode::UNAUTHORIZED, "unauthorized").into_response();
    }
    if let Some(host) = state.addon_host.as_ref() {
        match host
            .call(
                "invoke_widget_event",
                json!({
                    "widget_id": req.widget_id,
                    "event": req.event,
                    "value": req.value,
                }),
            )
            .await
        {
            Ok(val) => return Json(val).into_response(),
            Err(err) => {
                return (StatusCode::INTERNAL_SERVER_ERROR, err.to_string()).into_response()
            }
        }
    }
    (StatusCode::NOT_FOUND, "add-on host disabled").into_response()
}

async fn handle_backend_rpc(
    State(state): State<AppState>,
    AxumPath(method): AxumPath<String>,
    headers: HeaderMap,
    body: Bytes,
) -> Response<Body> {
    if !is_valid_local_origin(&headers, &state.config.host) {
        return (StatusCode::FORBIDDEN, "forbidden origin").into_response();
    }
    let is_allowlisted = UNAUTH_ALLOWED_ENDPOINTS.contains(&method.as_str());
    if !is_allowlisted && !check_bearer_auth(&headers, &state.config.api_token) {
        return (StatusCode::UNAUTHORIZED, "unauthorized").into_response();
    }

    let op_changes_type: u8 = headers
        .get("Anki-Op-Changes")
        .and_then(|v| v.to_str().ok())
        .and_then(|s| s.parse().ok())
        .unwrap_or(0);
    let webview_id = headers
        .get("Anki-Webview-Id")
        .and_then(|v| v.to_str().ok())
        .map(String::from);

    let result = state.backend.run_service_method_by_name(&method, &body);
    match result {
        Some(Ok(out_bytes)) => {
            if op_changes_type > 0 {
                let changes_json = decode_op_changes_summary(op_changes_type, &out_bytes);
                state.events.publish(HostEvent::OperationDidExecute {
                    changes: changes_json,
                    webview_id,
                });
            }
            if out_bytes.is_empty() {
                StatusCode::NO_CONTENT.into_response()
            } else {
                binary_response(StatusCode::OK, "application/binary", out_bytes)
            }
        }
        Some(Err(err_bytes)) => {
            let msg = anki_proto::backend::BackendError::decode(&err_bytes[..])
                .map(|e| e.message)
                .unwrap_or_else(|_| "backend error".to_string());
            (StatusCode::INTERNAL_SERVER_ERROR, msg).into_response()
        }
        None => (
            StatusCode::NOT_FOUND,
            format!("unknown RPC method: {method}"),
        )
            .into_response(),
    }
}

fn decode_op_changes_summary(kind: u8, bytes: &[u8]) -> Value {
    let changes = match kind {
        1 => OpChanges::decode(bytes).ok(),
        2 => OpChangesOnly::decode(bytes).ok().and_then(|o| o.changes),
        3 => NestedOpChanges::decode(bytes)
            .ok()
            .and_then(|n| n.changes)
            .and_then(|o| o.changes),
        _ => None,
    };
    let Some(c) = changes else {
        return json!({});
    };
    json!({
        "card": c.card,
        "note": c.note,
        "deck": c.deck,
        "tag": c.tag,
        "notetype": c.notetype,
        "config": c.config,
        "deck_config": c.deck_config,
        "mtime": c.mtime,
        "browser_table": c.browser_table,
        "browser_sidebar": c.browser_sidebar,
        "note_text": c.note_text,
        "study_queues": c.study_queues,
    })
}

async fn handle_svelte_app_asset(
    State(state): State<AppState>,
    AxumPath(path): AxumPath<String>,
) -> Response<Body> {
    let Some(rel) = sanitize_relative_path(&path) else {
        return (StatusCode::FORBIDDEN, "invalid path").into_response();
    };
    let full = state.config.sveltekit_dir.join("_app").join(&rel);
    let cache = if path.contains("immutable/") {
        Some("public, max-age=31536000, immutable")
    } else {
        None
    };
    serve_file_with_headers(&full, None, cache).await
}

async fn handle_anki_static(
    State(state): State<AppState>,
    AxumPath(path): AxumPath<String>,
) -> Response<Body> {
    let Some(rel) = sanitize_relative_path(&path) else {
        return (StatusCode::FORBIDDEN, "invalid path").into_response();
    };
    let full = state.config.web_assets_dir.join(&rel);
    serve_file_with_headers(&full, None, None).await
}

async fn handle_addon_web_export(
    State(state): State<AppState>,
    AxumPath((addon, sub_path)): AxumPath<(String, String)>,
) -> Response<Body> {
    let Some(safe_sub) = sanitize_relative_path(&sub_path) else {
        return (StatusCode::FORBIDDEN, "invalid path").into_response();
    };
    let Some(host) = state.addon_host.as_ref() else {
        return (StatusCode::NOT_FOUND, "add-on host disabled").into_response();
    };
    let sub_str = safe_sub.to_string_lossy().to_string();
    match host.match_web_export(&addon, &sub_str).await {
        Ok(Some(file_path)) => serve_file_with_headers(&file_path, None, None).await,
        _ => (StatusCode::NOT_FOUND, "add-on export not found").into_response(),
    }
}

async fn handle_favicon(State(state): State<AppState>) -> Response<Body> {
    let full = state.config.web_assets_dir.join("imgs/favicon.ico");
    serve_file_with_headers(&full, None, None).await
}

async fn handle_root(State(state): State<AppState>) -> Response<Body> {
    serve_sveltekit_index(&state, "deck-browser").await
}

async fn handle_catch_all(
    State(state): State<AppState>,
    AxumPath(path): AxumPath<String>,
) -> Response<Body> {
    let first_segment = path.split('/').next().unwrap_or("");
    if csp::SVELTEKIT_ROUTES.contains(&first_segment) {
        return serve_sveltekit_index(&state, first_segment).await;
    }

    // Fall back to collection media directory with strict UNTRUSTED_MEDIA_CSP.
    let Some(rel) = sanitize_relative_path(&path) else {
        return (StatusCode::FORBIDDEN, "invalid path").into_response();
    };
    let Some(media_dir) = state.backend.media_dir() else {
        return (StatusCode::NOT_FOUND, "not found").into_response();
    };
    let full = media_dir.join(rel);
    serve_file_with_headers(&full, Some(csp::UNTRUSTED_MEDIA_CSP), None).await
}

async fn serve_sveltekit_index(state: &AppState, route: &str) -> Response<Body> {
    let index_path = state.config.sveltekit_dir.join("index.html");
    let raw = match tokio::fs::read(&index_path).await {
        Ok(bytes) => bytes,
        Err(_) => return (StatusCode::NOT_FOUND, "SvelteKit build not found").into_response(),
    };
    let port = *state.actual_port.read().await;
    let (body, csp_header) = if csp::is_untrusted_sveltekit_route(route) {
        let hash = csp::extract_sveltekit_script_hash(&raw);
        let stripped = csp::strip_csp_meta(&raw);
        (
            stripped,
            csp::untrusted_sveltekit_csp(port, hash.as_deref()),
        )
    } else {
        let stripped = csp::strip_csp_meta(&raw);
        let injected = inject_desktop_shim(&stripped, &state.config.api_token);
        (injected, csp::TRUSTED_PAGE_CSP.to_string())
    };
    Response::builder()
        .status(StatusCode::OK)
        .header(header::CONTENT_TYPE, "text/html; charset=utf-8")
        .header(
            "Content-Security-Policy",
            HeaderValue::from_str(&csp_header).unwrap(),
        )
        .body(Body::from(body))
        .unwrap()
}

fn inject_desktop_shim(html: &[u8], api_token: &str) -> Vec<u8> {
    let snippet = format!(
        "<script>globalThis.__ANKICHAN_API_TOKEN=\"{api_token}\";</script><script src=\"/_anki/bridge-shim.js\"></script>"
    );
    let text = String::from_utf8_lossy(html);
    if text.contains("</head>") {
        text.replacen("</head>", &format!("{snippet}</head>"), 1)
            .into_bytes()
    } else {
        format!("{snippet}{text}").into_bytes()
    }
}
