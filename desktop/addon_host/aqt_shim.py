# Copyright: Anki Software, LLC and contributors
# License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
"""Installs fake `aqt`, `aqt.qt`, `aqt.gui_hooks`, `aqt.utils`, `anki.hooks`,
and `PyQt6.*` modules into `sys.modules` so unmodified legacy Anki add-ons can
import and run inside the Python add-on compatibility host.
"""

from __future__ import annotations

import sys
import types
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from addon_manager import AddonManager
from hooks_shim import addHook, gui_hooks, remHook, runFilter, runHook, wrap
import qt_shim


@dataclass
class WebContent:
    """Mirrors aqt.webview.WebContent mutated in webview_will_set_content."""

    head: str = ""
    body: str = ""
    css: list[str] = field(default_factory=list)
    js: list[str] = field(default_factory=list)
    context: Any = None


class _FakeWebView:
    def __init__(self, name: str, event_sink: Callable[[str, dict[str, Any]], None] | None) -> None:
        self.name = name
        self._event_sink = event_sink
        self._eval_log: list[str] = []

    def eval(self, js: str) -> None:
        self._eval_log.append(js)
        if self._event_sink is not None:
            self._event_sink("eval_js", {"js": js, "webview_id": self.name})

    def evalWithCallback(self, js: str, cb: Callable[[Any], None]) -> None:
        self.eval(js)
        cb(None)


class _MainWindowForm:
    def __init__(self) -> None:
        self.menubar = qt_shim.QMenuBar()
        self.menuFile = self.menubar.addMenu("&File")
        self.menuEdit = self.menubar.addMenu("&Edit")
        self.menuView = self.menubar.addMenu("&View")
        self.menuTools = self.menubar.addMenu("&Tools")
        self.menuHelp = self.menubar.addMenu("&Help")
        self.centralwidget = qt_shim.QWidget()

    def menus_dict(self) -> dict[str, Any]:
        return {
            "File": self.menuFile.to_dict(),
            "Edit": self.menuEdit.to_dict(),
            "View": self.menuView.to_dict(),
            "Tools": self.menuTools.to_dict(),
            "Help": self.menuHelp.to_dict(),
        }


class _ProgressManager:
    def single_shot(self, ms: int, func: Callable[[], Any], label: str | None = None) -> None:
        func()

    def busy(self) -> bool:
        return False


class _TaskManager:
    def run_on_main(self, func: Callable[[], Any]) -> None:
        func()

    def run_in_background(self, task: Callable[[], Any], on_done: Callable[[Any], None] | None = None) -> None:
        result = task()
        if on_done is not None:
            on_done(result)


class _ProfileManager:
    def __init__(self, addons_dir: str) -> None:
        self._addons_dir = addons_dir

    def addonFolder(self) -> str:
        return self._addons_dir


class FakeMainWindow(qt_shim.QWidget):
    """Fake `aqt.mw` (AnkiQt) exposed to legacy add-ons."""

    def __init__(
        self,
        addon_manager: AddonManager,
        event_sink: Callable[[str, dict[str, Any]], None] | None = None,
    ) -> None:
        super().__init__()
        self.addonManager = addon_manager
        self._event_sink = event_sink
        self.form = _MainWindowForm()
        self.state = "startup"
        self.col: Any = None
        self.pm = _ProfileManager(addon_manager.addonsFolder())
        self.web = _FakeWebView("main", event_sink)
        self.bottomWeb = _FakeWebView("bottom", event_sink)
        self.toolbarWeb = _FakeWebView("toolbar", event_sink)
        self.progress = _ProgressManager()
        self.taskman = _TaskManager()
        self.app = qt_shim.QObject()
        self.reset_count = 0

    def reset(self, keep_undo: bool = False) -> None:
        self.reset_count += 1


class _DialogManager:
    def __init__(self) -> None:
        self._dialogs: dict[str, tuple[type, Any]] = {}

    def register_dialog(self, name: str, creator: Callable[..., Any]) -> None:
        self._dialogs[name] = (creator, None)

    def open(self, name: str, *args: Any, **kwargs: Any) -> Any:
        entry = self._dialogs.get(name)
        if entry is None:
            return None
        creator, instance = entry
        if instance is None:
            instance = creator(*args, **kwargs)
            self._dialogs[name] = (creator, instance)
        return instance


def install_fake_anki_modules(
    addon_manager: AddonManager,
    event_sink: Callable[[str, dict[str, Any]], None] | None = None,
) -> FakeMainWindow:
    """Install the complete fake-hand module surface into sys.modules."""
    qt_shim.set_event_sink(event_sink)
    mw = FakeMainWindow(addon_manager, event_sink=event_sink)
    dialogs = _DialogManager()

    def _emit(event: str, params: dict[str, Any]) -> None:
        if event_sink is not None:
            event_sink(event, params)

    # aqt
    aqt_mod = types.ModuleType("aqt")
    aqt_mod.mw = mw  # type: ignore[attr-defined]
    aqt_mod.dialogs = dialogs  # type: ignore[attr-defined]
    aqt_mod.gui_hooks = gui_hooks  # type: ignore[attr-defined]

    # aqt.qt + PyQt6.*
    aqt_qt = types.ModuleType("aqt.qt")
    for attr in dir(qt_shim):
        if not attr.startswith("_"):
            setattr(aqt_qt, attr, getattr(qt_shim, attr))
    aqt_mod.qt = aqt_qt  # type: ignore[attr-defined]

    pyqt6 = types.ModuleType("PyQt6")
    pyqt6_widgets = types.ModuleType("PyQt6.QtWidgets")
    pyqt6_gui = types.ModuleType("PyQt6.QtGui")
    pyqt6_core = types.ModuleType("PyQt6.QtCore")
    for attr in dir(qt_shim):
        if attr.startswith("Q") or attr in ("Qt", "qconnect"):
            val = getattr(qt_shim, attr)
            setattr(pyqt6_widgets, attr, val)
            setattr(pyqt6_gui, attr, val)
            setattr(pyqt6_core, attr, val)
    pyqt6.QtWidgets = pyqt6_widgets  # type: ignore[attr-defined]
    pyqt6.QtGui = pyqt6_gui  # type: ignore[attr-defined]
    pyqt6.QtCore = pyqt6_core  # type: ignore[attr-defined]

    # aqt.gui_hooks
    aqt_gui_hooks = types.ModuleType("aqt.gui_hooks")
    aqt_gui_hooks.__getattr__ = lambda name: getattr(gui_hooks, name)  # type: ignore[attr-defined]

    # aqt.utils
    aqt_utils = types.ModuleType("aqt.utils")
    aqt_utils.showInfo = lambda text, title=None, **kw: _emit("show_info", {"text": str(text), "title": title})  # type: ignore[attr-defined]
    aqt_utils.show_info = aqt_utils.showInfo  # type: ignore[attr-defined]
    aqt_utils.showWarning = lambda text, title=None, **kw: _emit("show_warning", {"text": str(text), "title": title})  # type: ignore[attr-defined]
    aqt_utils.show_warning = aqt_utils.showWarning  # type: ignore[attr-defined]
    aqt_utils.tooltip = lambda msg, period=3000, **kw: _emit("tooltip", {"msg": str(msg), "period": int(period)})  # type: ignore[attr-defined]
    aqt_utils.askUser = lambda text, **kw: True  # type: ignore[attr-defined]
    aqt_utils.openLink = lambda url: _emit("open_link", {"url": str(url)})  # type: ignore[attr-defined]
    aqt_utils.tr = types.SimpleNamespace()  # type: ignore[attr-defined]

    # aqt.webview
    aqt_webview = types.ModuleType("aqt.webview")
    aqt_webview.WebContent = WebContent  # type: ignore[attr-defined]
    aqt_webview.AnkiWebView = _FakeWebView  # type: ignore[attr-defined]

    # anki + anki.hooks
    anki_mod = sys.modules.get("anki") or types.ModuleType("anki")
    anki_hooks = types.ModuleType("anki.hooks")
    anki_hooks.addHook = addHook  # type: ignore[attr-defined]
    anki_hooks.remHook = remHook  # type: ignore[attr-defined]
    anki_hooks.runHook = runHook  # type: ignore[attr-defined]
    anki_hooks.runFilter = runFilter  # type: ignore[attr-defined]
    anki_hooks.wrap = wrap  # type: ignore[attr-defined]
    anki_mod.hooks = anki_hooks  # type: ignore[attr-defined]

    sys.modules["aqt"] = aqt_mod
    sys.modules["aqt.qt"] = aqt_qt
    sys.modules["aqt.gui_hooks"] = aqt_gui_hooks
    sys.modules["aqt.utils"] = aqt_utils
    sys.modules["aqt.webview"] = aqt_webview
    sys.modules["aqt.dialogs"] = types.ModuleType("aqt.dialogs")
    sys.modules["PyQt6"] = pyqt6
    sys.modules["PyQt6.QtWidgets"] = pyqt6_widgets
    sys.modules["PyQt6.QtGui"] = pyqt6_gui
    sys.modules["PyQt6.QtCore"] = pyqt6_core
    sys.modules["anki"] = anki_mod
    sys.modules["anki.hooks"] = anki_hooks

    return mw
