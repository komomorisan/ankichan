// Copyright: Anki Software, LLC and contributors
// License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
//
// Drop-in shim for Qt's QWebChannel bridgeCommand/pycmd inside any OS WebView
// (Tauri/Wry) or browser, with zero changes to the SvelteKit UI.
(function () {
    if (globalThis.__ankichanBridgeInstalled) return;
    globalThis.__ankichanBridgeInstalled = true;

    const apiToken = globalThis.__ANKICHAN_API_TOKEN || "";

    function bridgeCommand(cmd, cb) {
        const headers = { "Content-Type": "application/json" };
        if (apiToken) {
            headers["Authorization"] = "Bearer " + apiToken;
        }
        fetch("/_anki/bridge", {
            method: "POST",
            headers,
            body: JSON.stringify({ cmd: String(cmd) }),
        })
            .then((res) => res.json())
            .then((data) => {
                if (typeof cb === "function") {
                    cb(data && data.result !== undefined ? data.result : null);
                }
            })
            .catch((err) => {
                console.error("[ankichan-bridge] command failed:", cmd, err);
                if (typeof cb === "function") cb(null);
            });
    }

    globalThis.bridgeCommand = bridgeCommand;
    globalThis.pycmd = bridgeCommand;

    // Subscribe to server-sent host events (OpChanges, add-on UI commands).
    try {
        const source = new EventSource("/_anki/events");
        source.onmessage = function (ev) {
            let payload;
            try {
                payload = JSON.parse(ev.data);
            } catch {
                return;
            }
            if (payload.type === "operation_did_execute") {
                if (globalThis.anki && typeof globalThis.anki.onOperationDidExecute === "function") {
                    globalThis.anki.onOperationDidExecute(payload.changes || {});
                }
            } else if (payload.type === "eval_js" && typeof payload.js === "string") {
                try {
                    // Trusted host-originated eval for legacy add-on compatibility.
                    new Function(payload.js)();
                } catch (err) {
                    console.error("[ankichan-bridge] eval_js error:", err);
                }
            } else {
                globalThis.dispatchEvent(new CustomEvent("ankichan:event", { detail: payload }));
            }
        };
    } catch (err) {
        console.warn("[ankichan-bridge] SSE unavailable:", err);
    }
})();
