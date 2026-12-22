// Copyright: Anki Software, LLC and contributors
// License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html

use std::path::PathBuf;

use anki::backend::init_backend;
use anki_proto::backend::BackendInit;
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

#[derive(Debug, Parser)]
#[command(name = "ankichan-desktop", about = "Rust + WebView desktop shell for Anki")]
struct Cli {
    /// Interface to bind the embedded mediasrv-compatible HTTP server to.
    #[arg(long, default_value = "127.0.0.1")]
    host: String,

    /// Port to bind (0 chooses an ephemeral port).
    #[arg(long, default_value_t = 40000)]
    port: u16,

    /// Directory containing the built SvelteKit static output (`out/sveltekit`).
    #[arg(long, default_value = "out/sveltekit")]
    svelte_dist: PathBuf,

    /// Directory containing legacy web assets (`qt/aqt/data/web`).
    #[arg(long, default_value = "qt/aqt/data/web")]
    web_assets: PathBuf,

    /// Directory containing Anki add-ons (`addons21/`).
    #[arg(long)]
    addons_dir: Option<PathBuf>,

    /// Path to the Python add-on compatibility host entrypoint script.
    #[arg(long, default_value = "desktop/addon_host/bridge_server.py")]
    addon_host_script: PathBuf,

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
}

#[tokio::main]
async fn main() -> Result<()> {
    tracing_subscriber::fmt::init();
    let cli = Cli::parse();

    let init = BackendInit {
        preferred_langs: vec!["en_US".to_string()],
        locale_folder_path: String::new(),
        server: false,
    };
    let mut init_bytes = Vec::new();
    init.encode(&mut init_bytes)?;
    let backend = init_backend(&init_bytes).map_err(|e| anyhow!(e))?;

    let events = EventBus::default();
    let addon_host = if !cli.no_addons {
        if let Some(addons_dir) = &cli.addons_dir {
            let host = AddonHost::spawn(
                &cli.python,
                &cli.addon_host_script,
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
        host: cli.host,
        port: cli.port,
        sveltekit_dir: cli.svelte_dist,
        web_assets_dir: cli.web_assets,
        api_token,
    };
    let state = AppState::new(backend, config, events, addon_host);
    let (addr, server_handle) = start_server(state.clone()).await?;
    info!("ankichan-desktop listening on http://{addr}");

    tokio::signal::ctrl_c().await?;
    info!("shutting down...");
    if let Some(host) = state.addon_host.as_ref() {
        let _ = host.shutdown().await;
    }
    server_handle.abort();
    Ok(())
}
