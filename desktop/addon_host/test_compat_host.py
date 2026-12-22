# Copyright: Anki Software, LLC and contributors
# License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
"""Comprehensive tests for the Python/PyQt legacy add-on compatibility host."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

_HOST_DIR = os.path.dirname(os.path.abspath(__file__))
if _HOST_DIR not in sys.path:
    sys.path.insert(0, _HOST_DIR)

from addon_manager import AddonManager
from aqt_shim import WebContent, install_fake_anki_modules
from hooks_shim import addHook, gui_hooks, remHook, runFilter, runHook, wrap
import qt_shim


class CompatHostTests(unittest.TestCase):
    def setUp(self) -> None:
        self.events: list[tuple[str, dict]] = []
        self.tmp = tempfile.TemporaryDirectory()
        self.addons_dir = Path(self.tmp.name)
        gui_hooks.clear_all()
        qt_shim.reset_registry()
        self.mgr = AddonManager(
            self.addons_dir,
            event_sink=lambda ev, params: self.events.append((ev, params)),
        )
        self.mw = install_fake_anki_modules(
            self.mgr,
            event_sink=lambda ev, params: self.events.append((ev, params)),
        )

    def tearDown(self) -> None:
        for key in list(sys.modules):
            if key.startswith("fake_test_addon_"):
                del sys.modules[key]
        if str(self.addons_dir) in sys.path:
            sys.path.remove(str(self.addons_dir))
        self.tmp.cleanup()

    def _write_addon(self, name: str, code: str, meta: dict | None = None, config: dict | None = None) -> Path:
        folder = self.addons_dir / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "__init__.py").write_text(code, encoding="utf-8")
        if meta is not None:
            (folder / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
        if config is not None:
            (folder / "config.json").write_text(json.dumps(config), encoding="utf-8")
        return folder

    def test_legacy_hooks_and_wrap_around(self) -> None:
        log: list[str] = []
        addHook("customEvent", lambda x: log.append(f"hook:{x}"))
        runHook("customEvent", "hi")
        self.assertEqual(log, ["hook:hi"])
        remHook("customEvent", log.append)

        self.assertEqual(runFilter("myFilter", 5), 5)
        addHook("myFilter", lambda x: x * 3)
        self.assertEqual(runFilter("myFilter", 5), 15)

        def base(x: int) -> int:
            return x + 1

        def around(x: int, _old) -> int:
            return _old(x) * 10

        wrapped = wrap(base, around, pos="around")
        self.assertEqual(wrapped(2), 30)

    def test_gui_hooks_action_filter_and_fault_isolation(self) -> None:
        seen: list[str] = []
        gui_hooks.reviewer_did_show_question.append(lambda card: seen.append(card))
        gui_hooks.reviewer_did_show_question("card1")
        self.assertEqual(seen, ["card1"])

        # Filter hook threads first argument through listeners.
        gui_hooks.card_will_show.append(lambda html, card, kind: f"{html}<br/><b>{kind}</b>")
        self.assertEqual(gui_hooks.card_will_show("Q", "c1", "review"), "Q<br/><b>review</b>")

        # Fault isolation: raising callback is removed after throwing.
        def boom() -> None:
            raise RuntimeError("addon bug")

        gui_hooks.profile_did_open.append(boom)
        with self.assertRaises(RuntimeError):
            gui_hooks.profile_did_open()
        self.assertEqual(gui_hooks.profile_did_open.count(), 0)

    def test_menu_action_and_qconnect_roundtrip(self) -> None:
        from aqt import mw
        from aqt.qt import QAction, qconnect
        from aqt.utils import showInfo

        action = QAction("Say Hello", mw)
        qconnect(action.triggered, lambda: showInfo("Hello from legacy addon!", title="Greeting"))
        mw.form.menuTools.addAction(action)

        menus = mw.form.menus_dict()
        tools_actions = menus["Tools"]["actions"]
        self.assertEqual(len(tools_actions), 1)
        self.assertEqual(tools_actions[0]["text"], "Say Hello")

        action.trigger()
        info_events = [p for ev, p in self.events if ev == "show_info"]
        self.assertEqual(len(info_events), 1)
        self.assertEqual(info_events[0]["text"], "Hello from legacy addon!")
        self.assertEqual(info_events[0]["title"], "Greeting")

    def test_qdialog_widget_tree_and_events(self) -> None:
        from aqt.qt import QDialog, QLineEdit, QPushButton, QVBoxLayout, qconnect

        dlg = QDialog()
        dlg.setWindowTitle("Addon Settings")
        layout = QVBoxLayout(dlg)
        edit = QLineEdit("initial")
        btn = QPushButton("Save")
        saved: list[str] = []
        qconnect(btn.clicked, lambda: (saved.append(edit.text()), dlg.accept()))
        layout.addWidget(edit)
        layout.addWidget(btn)

        dlg.show()
        tree = dlg.to_tree()
        self.assertEqual(tree["kind"], "QDialog")
        self.assertEqual(tree["title"], "Addon Settings")
        self.assertEqual(len(tree["children"]), 2)

        edit.handle_event("change", "updated value")
        btn.handle_event("click")
        self.assertEqual(saved, ["updated value"])
        event_names = [ev for ev, _ in self.events]
        self.assertIn("dialog_opened", event_names)
        self.assertIn("dialog_closed", event_names)

    def test_config_web_exports_and_path_traversal_guard(self) -> None:
        folder = self._write_addon(
            "fake_test_addon_cfg",
            code="pass",
            config={"limit": 10, "enabled": True},
            meta={"name": "Config Test", "custom_key": "keep_me"},
        )
        web_dir = folder / "web"
        web_dir.mkdir()
        asset = web_dir / "widget.js"
        asset.write_text("console.log('ok');", encoding="utf-8")

        conf = self.mgr.getConfig("fake_test_addon_cfg")
        self.assertEqual(conf, {"limit": 10, "enabled": True})
        self.mgr.writeConfig("fake_test_addon_cfg", {"limit": 42, "enabled": False})
        raw_meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual(raw_meta["custom_key"], "keep_me")
        self.assertEqual(self.mgr.getConfig("fake_test_addon_cfg"), {"limit": 42, "enabled": False})

        self.mgr.setWebExports("fake_test_addon_cfg", r"web/.*\.js$")
        self.assertEqual(
            self.mgr.match_web_export("fake_test_addon_cfg", "web/widget.js"),
            str(asset.resolve()),
        )
        self.assertIsNone(self.mgr.match_web_export("fake_test_addon_cfg", "../secret.txt"))
        self.assertIsNone(self.mgr.match_web_export("fake_test_addon_cfg", "meta.json"))

    def test_addon_loading_respects_disabled_compat_and_abort(self) -> None:
        self._write_addon(
            "fake_test_addon_ok",
            code=(
                "from aqt import mw\n"
                "from aqt.qt import QAction\n"
                "mw.form.menuTools.addAction(QAction('Loaded OK', mw))\n"
            ),
        )
        self._write_addon(
            "fake_test_addon_disabled",
            code="raise RuntimeError('should not run')",
            meta={"disabled": True},
        )
        self._write_addon(
            "fake_test_addon_old",
            code="raise RuntimeError('should not run')",
            meta={"max_point_version": -230000},
        )
        self._write_addon(
            "fake_test_addon_abort",
            code="from addon_manager import AbortAddonImport\nraise AbortAddonImport()\n",
        )
        summary = self.mgr.loadAddons()
        self.assertEqual(summary["loaded"], ["fake_test_addon_ok"])
        self.assertEqual(summary["errors"], [])

    def test_webview_content_and_js_message_hooks(self) -> None:
        def inject(wc: WebContent, context: str) -> None:
            wc.css.append("/_addons/myaddon/style.css")
            wc.js.append("/_addons/myaddon/main.js")

        gui_hooks.webview_will_set_content.append(inject)
        wc = WebContent(head="<title>Test</title>")
        gui_hooks.webview_will_set_content(wc, "reviewer")
        self.assertEqual(wc.css, ["/_addons/myaddon/style.css"])
        self.assertEqual(wc.js, ["/_addons/myaddon/main.js"])

        gui_hooks.webview_did_receive_js_message.append(
            lambda handled, msg, ctx: (True, {"echo": msg}) if msg.startswith("myaddon:") else (handled, None)
        )
        self.assertEqual(
            gui_hooks.webview_did_receive_js_message((False, None), "myaddon:ping", "reviewer"),
            (True, {"echo": "myaddon:ping"}),
        )

    def test_qtableview_and_qtreeview_serialization(self) -> None:
        from aqt.qt import QStandardItem, QStandardItemModel, QTableView, QTreeView, qconnect

        table_model = QStandardItemModel()
        table_model.setHorizontalHeaderLabels(["Front", "Back"])
        table_model.appendRow([QStandardItem("Hello"), QStandardItem("Szia")])
        table_model.appendRow([QStandardItem("Thanks"), QStandardItem("Köszönöm")])
        table = QTableView()
        table.setModel(table_model)

        clicked_rows: list[int] = []
        qconnect(table.clicked, lambda idx: clicked_rows.append(idx.row()))
        table.handle_event("select", {"row": 1, "column": 0})

        props = table._serialize_props()
        self.assertEqual(props["component"], "table")
        self.assertEqual(props["headers"], ["Front", "Back"])
        self.assertEqual(props["rows"], [["Hello", "Szia"], ["Thanks", "Köszönöm"]])
        self.assertEqual(clicked_rows, [1])

        tree_model = QStandardItemModel()
        parent = QStandardItem("Languages")
        parent.appendRow(QStandardItem("Hungarian"))
        tree_model.appendRow(parent)
        tree = QTreeView()
        tree.setModel(tree_model)
        tree_props = tree._serialize_props()
        self.assertEqual(tree_props["component"], "tree")
        self.assertEqual(tree_props["nodes"][0]["text"], "Languages")
        self.assertEqual(tree_props["nodes"][0]["children"][0]["text"], "Hungarian")

    def test_custom_paintevent_records_json_commands(self) -> None:
        from aqt.qt import QColor, QPainter, QPen, QWidget, render_paint_commands

        class CustomBadgeWidget(QWidget):
            def paintEvent(self, event) -> None:
                p = QPainter(self)
                p.fillRect(0, 0, 120, 40, QColor("#2563eb"))
                p.setPen(QPen("#ffffff", 2))
                p.drawRoundedRect(2, 2, 116, 36, 12)
                p.drawText(16, 24, "XP +10")
                p.end()

        w = CustomBadgeWidget()
        w.resize(120, 40)
        cmds = render_paint_commands(w)
        ops = [c["op"] for c in cmds]
        self.assertEqual(ops, ["fillRect", "setPen", "drawRoundedRect", "drawText"])
        self.assertEqual(cmds[-1]["text"], "XP +10")

    def test_deep_monkeypatch_on_aqt_reviewer(self) -> None:
        from aqt.reviewer import Reviewer
        from aqt_shim import get_compat_report, reset_compat_report

        reset_compat_report()
        calls: list[str] = []
        orig = Reviewer._showQuestion

        def patched(self_rev, _old) -> None:
            calls.append("before")
            _old(self_rev)
            calls.append("after")

        Reviewer._showQuestion = wrap(orig, patched, pos="around")
        self.mw.reviewer._showQuestion()
        self.assertEqual(calls, ["before", "after"])
        self.assertIn("Reviewer._showQuestion", get_compat_report()["monkeypatched"])
        # Restore original method so tests stay isolated.
        Reviewer._showQuestion = orig

    def test_unshimmed_third_party_qt_imports(self) -> None:
        from aqt_shim import get_compat_report, reset_compat_report

        reset_compat_report()
        from PyQt5.QtWidgets import QDialog as PyQt5Dialog  # type: ignore[import-not-found]
        from PyQt6.QtSvgWidgets import QSvgWidget  # type: ignore[import-not-found]
        from qtpy import QtWidgets as QtPyWidgets  # type: ignore[import-not-found]

        self.assertIs(PyQt5Dialog, qt_shim.QDialog)
        self.assertIs(QtPyWidgets.QWidget, qt_shim.QWidget)
        svg = QSvgWidget()
        self.assertIsInstance(svg, qt_shim.QObject)

        report = get_compat_report()
        self.assertIn("PyQt6.QtSvgWidgets", report["stubbed_modules"])
        self.assertIn("PyQt6.QtSvgWidgets.QSvgWidget", report["stubbed_symbols"])


if __name__ == "__main__":
    unittest.main()
