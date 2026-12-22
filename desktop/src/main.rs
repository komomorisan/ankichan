// Copyright: Anki Software, LLC and contributors
// License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html

use std::path::PathBuf;

use anki::backend::init_backend;
use anki_proto::backend::BackendInit;
use anki_proto::collection::OpenCollectionRequest;
use ankichan_desktop::addon_host::AddonHost;
use ankichan_desktop::events::EventBus;
use ankichan_desktop::server::start_server;
use ankichan_desktop::server::AppConfig;
use ankichan_desktop::server::AppState;
use anyhow::anyhow;
use anyhow::Result;
use clap::Parser;
use prost::Message;
use tracing::info;
use tracing::warn;

#[derive(Debug, Parser)]
#[command(
    name = "ankichan-desktop",
    about = "Rust + WebView desktop shell for Anki"
)]
struct Cli {
    /// Interface to bind the embedded mediasrv-compatible HTTP server to.
    #[arg(long, default_value = "127.0.0.1")]
    host: String,

    /// Port to bind (0 chooses an ephemeral port).
    #[arg(long, default_value_t = 40000)]
    port: u16,

    /// Optional path to an Anki collection (`collection.anki2`) to open at startup.
    #[arg(long)]
    collection: Option<PathBuf>,

    /// Directory containing the built SvelteKit static output (`out/sveltekit`).
    #[arg(long)]
    svelte_dist: Option<PathBuf>,

    /// Directory containing legacy web assets (`qt/aqt/data/web`).
    #[arg(long)]
    web_assets: Option<PathBuf>,

    /// Directory containing Anki add-ons (`addons21/`).
    #[arg(long)]
    addons_dir: Option<PathBuf>,

    /// Path to the Python add-on compatibility host entrypoint script.
    #[arg(long)]
    addon_host_script: Option<PathBuf>,

    /// Python interpreter used to run legacy add-ons.
    #[arg(long, default_value = "python3")]
    python: String,

    /// Disable loading legacy Python add-ons.
    #[arg(long)]
    no_addons: bool,

    /// Skip loading enabled add-ons (safe mode).
    #[arg(long)]
    safe_mode: bool,

    /// Print the generated per-session Bearer token on stdout.
    #[arg(long)]
    print_token: bool,

    /// Open the app UI in the system browser (headless mode only).
    #[arg(long)]
    open: bool,
}

fn bundle_resources_dir() -> Option<PathBuf> {
    let resources = std::env::current_exe()
        .ok()?
        .parent()?
        .parent()?
        .join("Resources");
    resources.is_dir().then_some(resources)
}

fn resolve_path(explicit: Option<PathBuf>, bundled_rel: &str, dev_default: &str) -> PathBuf {
    explicit
        .or_else(|| {
            let candidate = bundle_resources_dir()?.join(bundled_rel);
            candidate.exists().then_some(candidate)
        })
        .unwrap_or_else(|| PathBuf::from(dev_default))
}

fn default_collection_path() -> Option<PathBuf> {
    let home = PathBuf::from(std::env::var_os("HOME")?);
    #[cfg(target_os = "macos")]
    let (anki_dir, fallback_dir) = (
        home.join("Library/Application Support/Anki2/User 1"),
        home.join("Library/Application Support/Ankichan/User 1"),
    );
    #[cfg(not(target_os = "macos"))]
    let (anki_dir, fallback_dir) = (
        home.join(".local/share/Anki2/User 1"),
        home.join(".local/share/Ankichan/User 1"),
    );

    let existing = anki_dir.join("collection.anki2");
    if existing.exists() {
        return Some(existing);
    }
    let _ = std::fs::create_dir_all(&fallback_dir);
    Some(fallback_dir.join("collection.anki2"))
}

#[cfg(not(feature = "native-webview"))]
fn open_in_browser(url: &str) {
    #[cfg(target_os = "macos")]
    let _ = std::process::Command::new("open").arg(url).spawn();
    #[cfg(target_os = "linux")]
    let _ = std::process::Command::new("xdg-open").arg(url).spawn();
    #[cfg(target_os = "windows")]
    let _ = std::process::Command::new("cmd")
        .args(["/C", "start", "", url])
        .spawn();
}

async fn start_backend_and_server(
    cli: &Cli,
) -> Result<(String, AppState, tokio::task::JoinHandle<()>)> {
    let svelte_dist = resolve_path(cli.svelte_dist.clone(), "sveltekit", "out/sveltekit");
    let web_assets = resolve_path(cli.web_assets.clone(), "web", "qt/aqt/data/web");
    let addon_host_script = resolve_path(
        cli.addon_host_script.clone(),
        "addon_host/bridge_server.py",
        "desktop/addon_host/bridge_server.py",
    );

    let init = BackendInit {
        preferred_langs: vec!["en_US".to_string()],
        locale_folder_path: String::new(),
        server: false,
    };
    let backend = init_backend(&init.encode_to_vec()).map_err(|e| anyhow!(e))?;

    if let Some(col_path) = cli.collection.clone().or_else(default_collection_path) {
        if let Some(parent) = col_path.parent() {
            let _ = std::fs::create_dir_all(parent);
        }
        let req = OpenCollectionRequest {
            collection_path: col_path.to_string_lossy().to_string(),
            media_folder_path: col_path
                .with_file_name("collection.media")
                .to_string_lossy()
                .to_string(),
            media_db_path: col_path
                .with_file_name("collection.media.db2")
                .to_string_lossy()
                .to_string(),
        };
        match backend.run_service_method_by_name("open_collection", &req.encode_to_vec()) {
            Some(Ok(_)) => info!("opened collection: {}", col_path.display()),
            Some(Err(err_bytes)) => {
                let msg = anki_proto::backend::BackendError::decode(&err_bytes[..])
                    .map(|e| e.message)
                    .unwrap_or_else(|_| "unknown backend error".to_string());
                warn!("failed to open collection {}: {msg}", col_path.display());
            }
            None => warn!("open_collection RPC not available"),
        }
    }

    let events = EventBus::default();
    let addon_host = if !cli.no_addons {
        if let Some(addons_dir) = &cli.addons_dir {
            let host = AddonHost::spawn(
                &cli.python,
                &addon_host_script,
                addons_dir,
                events.clone(),
                cli.safe_mode,
            )
            .await?;
            let load_summary = host.load_addons().await?;
            info!("add-on host loaded: {load_summary}");
            Some(host)
        } else {
            None
        }
    } else {
        None
    };

    let api_token = AppConfig::generate_token();
    if cli.print_token {
        println!("ANKICHAN_API_TOKEN={api_token}");
    }
    let config = AppConfig {
        host: cli.host.clone(),
        port: cli.port,
        sveltekit_dir: svelte_dist,
        web_assets_dir: web_assets,
        api_token,
    };
    let state = AppState::new(backend, config, events, addon_host);
    let (addr, server_handle) = start_server(state.clone()).await?;
    let url = format!("http://{addr}/deck-browser");
    info!("ankichan-desktop listening on {url}");
    Ok((url, state, server_handle))
}

#[cfg(feature = "native-webview")]
fn main() -> Result<()> {
    use tao::dpi::LogicalSize;
    use tao::event::Event;
    use tao::event::WindowEvent;
    use tao::event_loop::ControlFlow;
    use tao::event_loop::EventLoop;
    use tao::window::WindowBuilder;
    use wry::WebViewBuilder;

    tracing_subscriber::fmt::init();
    let cli = Cli::parse();

    let runtime = tokio::runtime::Runtime::new()?;
    let (url, state, server_handle) = runtime.block_on(start_backend_and_server(&cli))?;

    let event_loop = EventLoop::new();
    let window = WindowBuilder::new()
        .with_title("Anki")
        .with_inner_size(LogicalSize::new(1100.0, 760.0))
        .with_min_inner_size(LogicalSize::new(640.0, 480.0))
        .build(&event_loop)?;

    let _webview = WebViewBuilder::new().with_url(&url).build(&window)?;

    let mut shutdown_state = Some(state);
    let mut server_handle = Some(server_handle);
    let mut runtime = Some(runtime);

    event_loop.run(move |event, _, control_flow| {
        *control_flow = ControlFlow::Wait;
        if let Event::WindowEvent {
            event: WindowEvent::CloseRequested,
            ..
        } = event
        {
            info!("window closed, shutting down...");
            if let (Some(st), Some(rt)) = (shutdown_state.take(), runtime.take()) {
                if let Some(host) = st.addon_host.as_ref() {
                    let _ = rt.block_on(host.shutdown());
                }
            }
            if let Some(handle) = server_handle.take() {
                handle.abort();
            }
            *control_flow = ControlFlow::Exit;
        }
    });
}

#[cfg(not(feature = "native-webview"))]
#[tokio::main]
async fn main() -> Result<()> {
    tracing_subscriber::fmt::init();
    let cli = Cli::parse();
    let (url, state, server_handle) = start_backend_and_server(&cli).await?;

    if cli.open {
        open_in_browser(&url);
    }

    tokio::signal::ctrl_c().await?;
    info!("shutting down...");
    if let Some(host) = state.addon_host.as_ref() {
        let _ = host.shutdown().await;
    }
    server_handle.abort();
    Ok(())
}
