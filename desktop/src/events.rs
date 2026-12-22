// Copyright: Anki Software, LLC and contributors
// License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html

use serde::Serialize;
use serde_json::Value;
use tokio::sync::broadcast;

/// Events pushed from the Rust desktop shell to connected WebViews over SSE.
#[derive(Clone, Debug, Serialize)]
#[serde(tag = "type", rename_all = "snake_case")]
pub enum HostEvent {
    OperationDidExecute {
        changes: Value,
        webview_id: Option<String>,
    },
    MenusChanged {
        menus: Value,
    },
    ShowInfo {
        text: String,
        title: Option<String>,
    },
    ShowWarning {
        text: String,
        title: Option<String>,
    },
    Tooltip {
        msg: String,
        period_ms: u64,
    },
    EvalJs {
        js: String,
        webview_id: Option<String>,
    },
    DialogOpened {
        dialog: Value,
    },
    DialogClosed {
        dialog_id: String,
    },
    WebExportsChanged,
}

#[derive(Clone)]
pub struct EventBus {
    tx: broadcast::Sender<HostEvent>,
}

impl Default for EventBus {
    fn default() -> Self {
        Self::new(128)
    }
}

impl EventBus {
    pub fn new(capacity: usize) -> Self {
        let (tx, _) = broadcast::channel(capacity);
        Self { tx }
    }

    pub fn publish(&self, event: HostEvent) {
        // Ignore error when no subscribers are connected yet.
        let _ = self.tx.send(event);
    }

    pub fn subscribe(&self) -> broadcast::Receiver<HostEvent> {
        self.tx.subscribe()
    }
}
