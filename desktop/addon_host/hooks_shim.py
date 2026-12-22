# Copyright: Anki Software, LLC and contributors
# License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
"""Dual hook system mirroring pylib/anki/hooks.py and aqt/gui_hooks.py.

Supports:
- Legacy `addHook`, `remHook`, `runHook`, `runFilter`, `wrap` (before/after/around)
- Modern `gui_hooks.<name>` singletons with `.append/.remove/.count/__call__`,
  action vs filter semantics, fault isolation (removing crashing callbacks),
  and automatic forwarding to legacy hooks when registered.
"""

from __future__ import annotations

import functools
import logging
from collections.abc import Callable
from typing import Any

logger = logging.getLogger("ankichan.hooks")

# Global legacy hook registry mirroring pylib/anki/hooks.py.
_legacy_hooks: dict[str, list[Callable[..., Any]]] = {}

# Known filter hooks whose first argument is threaded through listeners.
_FILTER_HOOKS: dict[str, str | None] = {
    "webview_did_receive_js_message": "webview_did_receive_js_message",
    "card_will_show": None,
    "reviewer_will_init_answer_buttons": None,
    "reviewer_will_answer_card": None,
    "reviewer_will_compare_answer": None,
    "reviewer_will_render_compared_answer": None,
    "reviewer_will_play_question_sounds": None,
    "reviewer_will_play_answer_sounds": None,
    "editor_will_munge_html": None,
    "editor_will_load_note": None,
    "editor_will_use_font_for_field": None,
    "editor_did_init_buttons": "setupEditorButtons",
    "editor_did_init_left_buttons": None,
    "editor_did_init_shortcuts": "setupEditorShortcuts",
    "top_toolbar_did_init_links": None,
    "top_toolbar_will_set_left_tray_content": None,
    "top_toolbar_will_set_right_tray_content": None,
    "browser_will_search": None,
    "default_search": None,
    "media_file_filter": None,
}

# Mapping from modern action hooks to legacy hook names.
_LEGACY_ACTION_MAP: dict[str, str] = {
    "profile_did_open": "profileLoaded",
    "profile_will_close": "unloadProfile",
    "reviewer_did_show_question": "showQuestion",
    "reviewer_did_show_answer": "showAnswer",
    "reviewer_did_answer_card": "reviewCleanup",
    "editor_did_focus_field": "editFocusGained",
    "editor_did_unfocus_field": "editFocusLost",
    "browser_menus_did_init": "browser.setupMenus",
    "browser_will_show_context_menu": "browser.onContextMenu",
}


def addHook(name: str, func: Callable[..., Any]) -> None:
    hooks = _legacy_hooks.setdefault(name, [])
    if func not in hooks:
        hooks.append(func)


def remHook(name: str, func: Callable[..., Any]) -> None:
    hooks = _legacy_hooks.get(name)
    if hooks and func in hooks:
        hooks.remove(func)


def runHook(name: str, *args: Any) -> None:
    for func in list(_legacy_hooks.get(name, [])):
        func(*args)


def runFilter(name: str, arg: Any, *args: Any) -> Any:
    for func in list(_legacy_hooks.get(name, [])):
        arg = func(arg, *args)
    return arg


def wrap(
    old: Callable[..., Any],
    new: Callable[..., Any],
    pos: str = "after",
) -> Callable[..., Any]:
    """Mirrors anki.hooks.wrap(old, new, pos='after'|'before'|'around')."""

    @functools.wraps(old)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if pos == "before":
            new(*args, **kwargs)
            return old(*args, **kwargs)
        if pos == "after":
            ret = old(*args, **kwargs)
            new(*args, **kwargs)
            return ret
        if pos == "around":
            kwargs["_old"] = old
            return new(*args, **kwargs)
        raise ValueError(f"unsupported wrap position: {pos!r}")

    return wrapped


class HookSingleton:
    """Action hook singleton matching Anki's generated gui_hooks."""

    def __init__(self, name: str, legacy_hook: str | None = None) -> None:
        self.name = name
        self.legacy_hook = legacy_hook
        self._hooks: list[Callable[..., Any]] = []

    def append(self, callback: Callable[..., Any]) -> None:
        if callback not in self._hooks:
            self._hooks.append(callback)

    def remove(self, callback: Callable[..., Any]) -> None:
        if callback in self._hooks:
            self._hooks.remove(callback)

    def count(self) -> int:
        return len(self._hooks)

    def __call__(self, *args: Any) -> None:
        for hook in list(self._hooks):
            try:
                hook(*args)
            except Exception:
                # Mirror hookslib.py fault isolation: remove crashing callback.
                if hook in self._hooks:
                    self._hooks.remove(hook)
                raise
        if self.legacy_hook:
            runHook(self.legacy_hook, *args)


class FilterSingleton(HookSingleton):
    """Filter hook singleton that threads arg0 through every registered callback."""

    def __call__(self, arg0: Any, *rest: Any) -> Any:
        for hook in list(self._hooks):
            try:
                arg0 = hook(arg0, *rest)
            except Exception:
                if hook in self._hooks:
                    self._hooks.remove(hook)
                raise
        if self.legacy_hook:
            arg0 = runFilter(self.legacy_hook, arg0, *rest)
        return arg0


class GuiHooksNamespace:
    """Dynamic namespace exposing all 150+ aqt.gui_hooks singletons."""

    def __init__(self) -> None:
        self._registry: dict[str, HookSingleton] = {}

    def __getattr__(self, name: str) -> HookSingleton:
        if name.startswith("_"):
            raise AttributeError(name)
        hook = self._registry.get(name)
        if hook is None:
            if name in _FILTER_HOOKS:
                hook = FilterSingleton(name, _FILTER_HOOKS[name])
            else:
                hook = HookSingleton(name, _LEGACY_ACTION_MAP.get(name))
            self._registry[name] = hook
        return hook

    def clear_all(self) -> None:
        self._registry.clear()


gui_hooks = GuiHooksNamespace()
