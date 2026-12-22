#!/usr/bin/env python3
# Copyright: Anki Software, LLC and contributors
# License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
"""Newline-delimited JSON-RPC host process bridging legacy Python/PyQt add-ons
to the Rust ankichan-desktop shell.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any

# Ensure sibling modules in desktop/addon_host are importable.
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from addon_manager import AddonManager
from aqt_shim import FakeMainWindow, install_fake_anki_modules
from hooks_shim import gui_hooks
import qt_shim


class BridgeServer:
    def __init__(self) -> None:
        self.addon_manager: AddonManager | None = None
        self.mw: FakeMainWindow | None = None

    def emit_event(self, event: str, params: dict[str, Any]) -> None:
        msg = json.dumps({"event": event, "params": params})
        sys.stdout.write(msg + "\n")
        sys.stdout.flush()

    def handle_request(self, method: str, params: dict[str, Any]) -> Any:
        if method == "init":
            addons_dir = params.get("addons_dir", "")
            safe_mode = bool(params.get("safe_mode", False))
            self.addon_manager = AddonManager(
                addons_dir=addons_dir,
                event_sink=self.emit_event,
                safe_mode=safe_mode,
            )
            self.mw = install_fake_anki_modules(
                self.addon_manager,
                event_sink=self.emit_event,
            )
            return {"ok": True, "addons_dir": addons_dir, "safe_mode": safe_mode}

        if method == "load_addons":
            assert self.addon_manager is not None
            summary = self.addon_manager.loadAddons()
            gui_hooks.main_window_did_init()
            return summary

        if method == "fire_hook":
            name = str(params["name"])
            args = params.get("args", [])
            hook = getattr(gui_hooks, name)
            return hook(*args)

        if method == "invoke_menu_action":
            action_id = str(params["action_id"])
            obj = qt_shim.get_object_by_id(action_id)
            if isinstance(obj, qt_shim.QAction):
                obj.trigger()
                return {"ok": True, "action_id": action_id}
            return {"ok": False, "error": f"action not found: {action_id}"}

        if method == "invoke_widget_event":
            widget_id = str(params["widget_id"])
            event = str(params["event"])
            value = params.get("value")
            obj = qt_shim.get_object_by_id(widget_id)
            if isinstance(obj, qt_shim.QWidget):
                return obj.handle_event(event, value)
            return {"ok": False, "error": f"widget not found: {widget_id}"}

        if method == "get_menus":
            if self.mw is None:
                return {"menus": {}}
            return {"menus": self.mw.form.menus_dict()}

        if method == "get_web_exports":
            if self.addon_manager is None:
                return {"exports": {}}
            return {"exports": self.addon_manager.getWebExports()}

        if method == "match_web_export":
            if self.addon_manager is None:
                return {"file_path": None}
            addon = str(params["addon"])
            sub_path = str(params["sub_path"])
            return {"file_path": self.addon_manager.match_web_export(addon, sub_path)}

        if method == "get_compat_report":
            from aqt_shim import get_compat_report

            return get_compat_report()

        if method == "shutdown":
            return {"ok": True}

        raise ValueError(f"unknown RPC method: {method}")

    def run_forever(self) -> None:
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            req = json.loads(line)
            req_id = req.get("id")
            method = req.get("method", "")
            params = req.get("params", {}) or {}
            try:
                result = self.handle_request(method, params)
                resp = {"id": req_id, "result": result}
            except Exception as err:
                resp = {"id": req_id, "error": str(err)}
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
            if method == "shutdown":
                break


if __name__ == "__main__":
    BridgeServer().run_forever()
