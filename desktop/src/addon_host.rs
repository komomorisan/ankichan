// Copyright: Anki Software, LLC and contributors
// License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html

use std::collections::HashMap;
use std::path::Path;
use std::path::PathBuf;
use std::process::Stdio;
use std::sync::atomic::AtomicU64;
use std::sync::atomic::Ordering;
use std::sync::Arc;

use anyhow::anyhow;
use anyhow::Context;
use anyhow::Result;
use serde::Deserialize;
use serde::Serialize;
use serde_json::json;
use serde_json::Value;
use tokio::io::AsyncBufReadExt;
use tokio::io::AsyncWriteExt;
use tokio::io::BufReader;
use tokio::process::Child;
use tokio::process::ChildStdin;
use tokio::process::Command;
use tokio::sync::oneshot;
use tokio::sync::Mutex;
use tracing::debug;
use tracing::warn;

use crate::events::EventBus;
use crate::events::HostEvent;

#[derive(Debug, Serialize)]
struct RpcRequest {
    id: u64,
    method: String,
    params: Value,
}

#[derive(Debug, Deserialize)]
struct InboundMessage {
    #[serde(default)]
    id: Option<u64>,
    #[serde(default)]
    result: Option<Value>,
    #[serde(default)]
    error: Option<String>,
    #[serde(default)]
    event: Option<String>,
    #[serde(default)]
    params: Option<Value>,
}

/// Supervises the optional Python add-on compatibility host process ("fake hand")
/// over newline-delimited JSON-RPC on stdin/stdout.
pub struct AddonHost {
    stdin: Arc<Mutex<ChildStdin>>,
    pending: Arc<Mutex<HashMap<u64, oneshot::Sender<Result<Value>>>>>,
    next_id: AtomicU64,
    child: Mutex<Child>,
    web_exports: Arc<Mutex<HashMap<String, String>>>,
}

impl AddonHost {
    /// Spawn the Python add-on compatibility host pointing at `host_script`
    /// and managing add-ons under `addons_dir`.
    pub async fn spawn(
        python_bin: &str,
        host_script: &Path,
        addons_dir: &Path,
        events: EventBus,
        safe_mode: bool,
    ) -> Result<Self> {
        let mut cmd = Command::new(python_bin);
        cmd.arg("-u")
            .arg(host_script)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::inherit());

        let mut child = cmd
            .spawn()
            .with_context(|| format!("failed to spawn Python add-on host ({python_bin})"))?;
        let stdin = child
            .stdin
            .take()
            .ok_or_else(|| anyhow!("missing stdin pipe on add-on host"))?;
        let stdout = child
            .stdout
            .take()
            .ok_or_else(|| anyhow!("missing stdout pipe on add-on host"))?;

        let pending: Arc<Mutex<HashMap<u64, oneshot::Sender<Result<Value>>>>> =
            Arc::new(Mutex::new(HashMap::new()));
        let web_exports: Arc<Mutex<HashMap<String, String>>> = Arc::new(Mutex::new(HashMap::new()));

        let pending_reader = Arc::clone(&pending);
        let web_exports_reader = Arc::clone(&web_exports);
        tokio::spawn(async move {
            let mut lines = BufReader::new(stdout).lines();
            while let Ok(Some(line)) = lines.next_line().await {
                if line.trim().is_empty() {
                    continue;
                }
                let msg: InboundMessage = match serde_json::from_str(&line) {
                    Ok(m) => m,
                    Err(err) => {
                        warn!("invalid JSON from add-on host: {err}: {line}");
                        continue;
                    }
                };
                if let Some(id) = msg.id {
                    if let Some(tx) = pending_reader.lock().await.remove(&id) {
                        if let Some(err) = msg.error {
                            let _ = tx.send(Err(anyhow!("{err}")));
                        } else {
                            let _ = tx.send(Ok(msg.result.unwrap_or(Value::Null)));
                        }
                    }
                } else if let Some(event) = msg.event {
                    let params = msg.params.unwrap_or(Value::Null);
                    handle_host_event(&event, params, &events, &web_exports_reader).await;
                }
            }
            debug!("Python add-on host stdout closed");
        });

        let host = Self {
            stdin: Arc::new(Mutex::new(stdin)),
            pending,
            next_id: AtomicU64::new(1),
            child: Mutex::new(child),
            web_exports,
        };

        let _ = host
            .call(
                "init",
                json!({
                    "addons_dir": addons_dir.to_string_lossy(),
                    "safe_mode": safe_mode,
                }),
            )
            .await?;

        Ok(host)
    }

    pub async fn call(&self, method: &str, params: Value) -> Result<Value> {
        let id = self.next_id.fetch_add(1, Ordering::Relaxed);
        let req = RpcRequest {
            id,
            method: method.to_string(),
            params,
        };
        let mut line = serde_json::to_string(&req)?;
        line.push('\n');

        let (tx, rx) = oneshot::channel();
        self.pending.lock().await.insert(id, tx);
        {
            let mut stdin = self.stdin.lock().await;
            stdin.write_all(line.as_bytes()).await?;
            stdin.flush().await?;
        }
        rx.await.context("add-on host dropped response channel")?
    }

    pub async fn load_addons(&self) -> Result<Value> {
        self.call("load_addons", json!({})).await
    }

    pub async fn fire_hook(&self, name: &str, args: Value) -> Result<Value> {
        self.call("fire_hook", json!({ "name": name, "args": args }))
            .await
    }

    pub async fn invoke_menu_action(&self, action_id: &str) -> Result<Value> {
        self.call("invoke_menu_action", json!({ "action_id": action_id }))
            .await
    }

    pub async fn get_menus(&self) -> Result<Value> {
        self.call("get_menus", json!({})).await
    }

    pub async fn match_web_export(&self, addon: &str, sub_path: &str) -> Result<Option<PathBuf>> {
        let resp = self
            .call(
                "match_web_export",
                json!({ "addon": addon, "sub_path": sub_path }),
            )
            .await?;
        Ok(resp
            .get("file_path")
            .and_then(Value::as_str)
            .map(PathBuf::from))
    }

    pub async fn cached_web_exports(&self) -> HashMap<String, String> {
        self.web_exports.lock().await.clone()
    }

    pub async fn shutdown(&self) -> Result<()> {
        let _ = self.call("shutdown", json!({})).await;
        let _ = self.child.lock().await.kill().await;
        Ok(())
    }
}

async fn handle_host_event(
    event: &str,
    params: Value,
    events: &EventBus,
    web_exports: &Arc<Mutex<HashMap<String, String>>>,
) {
    match event {
        "show_info" => {
            events.publish(HostEvent::ShowInfo {
                text: params
                    .get("text")
                    .and_then(Value::as_str)
                    .unwrap_or_default()
                    .to_string(),
                title: params.get("title").and_then(Value::as_str).map(String::from),
            });
        }
        "show_warning" => {
            events.publish(HostEvent::ShowWarning {
                text: params
                    .get("text")
                    .and_then(Value::as_str)
                    .unwrap_or_default()
                    .to_string(),
                title: params.get("title").and_then(Value::as_str).map(String::from),
            });
        }
        "tooltip" => {
            events.publish(HostEvent::Tooltip {
                msg: params
                    .get("msg")
                    .and_then(Value::as_str)
                    .unwrap_or_default()
                    .to_string(),
                period_ms: params.get("period").and_then(Value::as_u64).unwrap_or(3000),
            });
        }
        "eval_js" => {
            events.publish(HostEvent::EvalJs {
                js: params
                    .get("js")
                    .and_then(Value::as_str)
                    .unwrap_or_default()
                    .to_string(),
                webview_id: params
                    .get("webview_id")
                    .and_then(Value::as_str)
                    .map(String::from),
            });
        }
        "menus_changed" => {
            events.publish(HostEvent::MenusChanged { menus: params });
        }
        "dialog_opened" => {
            events.publish(HostEvent::DialogOpened { dialog: params });
        }
        "dialog_closed" => {
            events.publish(HostEvent::DialogClosed {
                dialog_id: params
                    .get("dialog_id")
                    .and_then(Value::as_str)
                    .unwrap_or_default()
                    .to_string(),
            });
        }
        "web_exports_changed" => {
            if let Some(obj) = params.get("exports").and_then(Value::as_object) {
                let mut guard = web_exports.lock().await;
                guard.clear();
                for (k, v) in obj {
                    if let Some(s) = v.as_str() {
                        guard.insert(k.clone(), s.to_string());
                    }
                }
            }
            events.publish(HostEvent::WebExportsChanged);
        }
        other => {
            debug!("unhandled add-on host event: {other}");
        }
    }
}
