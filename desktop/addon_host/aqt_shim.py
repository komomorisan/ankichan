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
    pyqt6.__path__ = []  # type: ignore[attr-defined]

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

    # Experimental: install patchable aqt.* facade classes & wire onto mw.
    _install_patchable_aqt_submodules(aqt_mod, mw)

    # Experimental: install sys.meta_path finder for PyQt5/PyQt6/PySide6/qtpy/sip.
    _install_experimental_qt_finder()

    return mw


# ---------------------------------------------------------------------------
# Experimental Deep Monkey-Patching Proxies & Third-Party Qt Import Finder
# ---------------------------------------------------------------------------

_compat_report: dict[str, list[str]] = {
    "monkeypatched": [],
    "stubbed_modules": [],
    "stubbed_symbols": [],
}


def get_compat_report() -> dict[str, list[str]]:
    """Return diagnostics for experimental shims touched by loaded add-ons."""
    return {k: list(v) for k, v in _compat_report.items()}


def reset_compat_report() -> None:
    for values in _compat_report.values():
        values.clear()


class _PatchableMeta(type):
    """Records attribute overrides so add-on monkey-patching is observable."""

    def __setattr__(cls, name: str, value: Any) -> None:
        entry = f"{cls.__name__}.{name}"
        if entry not in _compat_report["monkeypatched"]:
            _compat_report["monkeypatched"].append(entry)
        super().__setattr__(name, value)


class _PatchableBase(metaclass=_PatchableMeta):
    def __init__(self, mw: Any = None, *args: Any, **kwargs: Any) -> None:
        self.mw = mw

    def __getattr__(self, name: str) -> Any:
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        _record_stub_symbol(f"{self.__class__.__name__}.{name}")

        def _noop(*args: Any, **kwargs: Any) -> None:
            return None

        return _noop


class Reviewer(_PatchableBase):
    def _showQuestion(self) -> None:
        return None

    def _showAnswer(self) -> None:
        return None

    def _redraw_current_card(self) -> None:
        return None

    def _answerCard(self, ease: int) -> None:
        return None

    def _initWeb(self) -> None:
        return None


class Editor(_PatchableBase):
    def loadNote(self, focusTo: int | None = None) -> None:
        return None

    def saveNow(self, callback: Callable[[], Any] | None = None, keepFocus: bool = False) -> None:
        if callback is not None:
            callback()


class DeckBrowser(_PatchableBase):
    def _renderPage(self, reuse: bool = False) -> None:
        return None

    def show(self) -> None:
        return None


class Overview(_PatchableBase):
    def _renderPage(self) -> None:
        return None

    def show(self) -> None:
        return None


class Toolbar(_PatchableBase):
    def draw(self, buf: str = "", link_handler: Any = None) -> None:
        return None

    def _centerLinks(self) -> str:
        return ""


class Browser(_PatchableBase):
    def search(self) -> None:
        return None


class _CompatSubmodule(types.ModuleType):
    """Dynamic fallback module for unshimmed aqt.* or Qt submodules."""

    def __getattr__(self, name: str) -> Any:
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        if hasattr(qt_shim, name):
            return getattr(qt_shim, name)
        qualified = f"{self.__name__}.{name}"
        _record_stub_symbol(qualified)

        if name in ("QtWidgets", "QtGui", "QtCore", "QtNetwork", "QtWebEngineWidgets", "QtSvg", "QtSvgWidgets"):
            sub = _CompatSubmodule(qualified)
            setattr(self, name, sub)
            return sub

        if name[:1].isupper():
            stub_cls = type(name, (qt_shim.QObject,), {})
            setattr(self, name, stub_cls)
            return stub_cls

        def _noop(*args: Any, **kwargs: Any) -> None:
            return None

        return _noop


def _record_stub_symbol(qualified: str) -> None:
    if qualified not in _compat_report["stubbed_symbols"]:
        _compat_report["stubbed_symbols"].append(qualified)


def _install_patchable_aqt_submodules(aqt_mod: types.ModuleType, mw: FakeMainWindow) -> None:
    mw.reviewer = Reviewer(mw)  # type: ignore[attr-defined]
    mw.deckBrowser = DeckBrowser(mw)  # type: ignore[attr-defined]
    mw.overview = Overview(mw)  # type: ignore[attr-defined]
    mw.toolbar = Toolbar(mw)  # type: ignore[attr-defined]

    mapping: dict[str, dict[str, Any]] = {
        "aqt.reviewer": {"Reviewer": Reviewer},
        "aqt.editor": {"Editor": Editor},
        "aqt.deckbrowser": {"DeckBrowser": DeckBrowser},
        "aqt.overview": {"Overview": Overview},
        "aqt.toolbar": {"Toolbar": Toolbar},
        "aqt.browser": {"Browser": Browser},
        "aqt.browser.browser": {"Browser": Browser},
        "aqt.models": {},
        "aqt.clayout": {},
        "aqt.fields": {},
        "aqt.addons": {},
        "aqt.preferences": {},
        "aqt.profiles": {},
        "aqt.stats": {},
        "aqt.customstudy": {},
        "aqt.filtered_deck": {},
        "aqt.deckconf": {},
        "aqt.deckoptions": {},
        "aqt.sound": {},
        "aqt.operations": {},
    }
    for mod_name, exports in mapping.items():
        mod = _CompatSubmodule(mod_name)
        for key, value in exports.items():
            setattr(mod, key, value)
        sys.modules[mod_name] = mod
        parts = mod_name.split(".")
        if len(parts) == 2:
            setattr(aqt_mod, parts[1], mod)


_QT_COMPAT_PREFIXES = ("PyQt6.", "PyQt5", "PySide6", "qtpy", "sip")


class _ExperimentalQtModuleFinder:
    """meta_path finder intercepting unshimmed third-party Qt module imports."""

    def find_spec(self, fullname: str, path: Any = None, target: Any = None) -> Any:
        if any(fullname == p or fullname.startswith(p if p.endswith(".") else f"{p}.") for p in _QT_COMPAT_PREFIXES):
            import importlib.machinery

            return importlib.machinery.ModuleSpec(fullname, self, is_package=True)
        return None

    def create_module(self, spec: Any) -> types.ModuleType:
        name = spec.name
        if name not in _compat_report["stubbed_modules"]:
            _compat_report["stubbed_modules"].append(name)
        mod = _CompatSubmodule(name)
        mod.__path__ = []  # type: ignore[attr-defined]
        return mod

    def exec_module(self, module: types.ModuleType) -> None:
        return None


def _install_experimental_qt_finder() -> None:
    if not any(isinstance(f, _ExperimentalQtModuleFinder) for f in sys.meta_path):
        sys.meta_path.insert(0, _ExperimentalQtModuleFinder())

