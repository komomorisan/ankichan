# Copyright: Anki Software, LLC and contributors
# License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
"""Compatible AddonManager mirroring qt/aqt/addons.py."""

from __future__ import annotations

import json
import logging
import os
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ANKI_POINT_VERSION = 250900


class AbortAddonImport(Exception):
    """Raised by an add-on to abort its own import silently."""


@dataclass
class AddonMeta:
    dir_name: str
    name: str = ""
    enabled: bool = True
    mod: int = 0
    min_point_version: int = 0
    max_point_version: int = 0
    human_version: str = ""
    conflicts: list[str] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict)

    def compatible(self, point_version: int = ANKI_POINT_VERSION) -> bool:
        if self.min_point_version and point_version < self.min_point_version:
            return False
        # Negative max_point_version indicates a hard upper bound (mirrors qt/aqt/addons.py).
        if self.max_point_version < 0 and point_version > abs(self.max_point_version):
            return False
        return True


class AddonManager:
    """Drop-in replacement for aqt.addons.AddonManager."""

    def __init__(
        self,
        addons_dir: str | Path,
        event_sink: Callable[[str, dict[str, Any]], None] | None = None,
        safe_mode: bool = False,
        point_version: int = ANKI_POINT_VERSION,
    ) -> None:
        self._addons_dir = Path(addons_dir)
        self._event_sink = event_sink
        self.safe_mode = safe_mode
        self.point_version = point_version
        self._config_actions: dict[str, Callable[[], None]] = {}
        self._config_updated_actions: dict[str, Callable[[dict[str, Any]], None]] = {}
        self._config_help_actions: dict[str, Callable[[], str]] = {}
        self._web_exports: dict[str, str] = {}
        self._loaded: list[str] = []
        self._errors: list[dict[str, str]] = []

        if self._addons_dir.exists():
            folder = str(self._addons_dir)
            if folder not in sys.path:
                sys.path.insert(0, folder)

    def addonsFolder(self, module: str | None = None) -> str:
        if module:
            return str(self._addons_dir / self.addonFromModule(module))
        return str(self._addons_dir)

    def addonFromModule(self, module: str) -> str:
        return module.split(".")[0]

    def allAddons(self) -> list[str]:
        if not self._addons_dir.exists():
            return []
        addons = [
            entry.name
            for entry in self._addons_dir.iterdir()
            if entry.is_dir() and (entry / "__init__.py").exists()
        ]
        reverse = bool(os.getenv("ANKIREVADDONS"))
        return sorted(addons, reverse=reverse)

    def _meta_path(self, module: str) -> Path:
        return self._addons_dir / self.addonFromModule(module) / "meta.json"

    def _read_raw_meta(self, module: str) -> dict[str, Any]:
        path = self._meta_path(module)
        if not path.exists():
            return {}
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _write_raw_meta(self, module: str, data: dict[str, Any]) -> None:
        path = self._meta_path(module)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def addon_meta(self, dir_name: str) -> AddonMeta:
        raw = self._read_raw_meta(dir_name)
        return AddonMeta(
            dir_name=dir_name,
            name=str(raw.get("name") or dir_name),
            enabled=not bool(raw.get("disabled", False)),
            mod=int(raw.get("mod", 0) or 0),
            min_point_version=int(raw.get("min_point_version", 0) or 0),
            max_point_version=int(raw.get("max_point_version", 0) or 0),
            human_version=str(raw.get("human_version", "") or ""),
            conflicts=list(raw.get("conflicts", []) or []),
            raw=raw,
        )

    addonMeta = addon_meta

    def all_addon_meta(self) -> list[AddonMeta]:
        return [self.addon_meta(name) for name in self.allAddons()]

    def loadAddons(self) -> dict[str, Any]:
        self._loaded.clear()
        self._errors.clear()
        if self.safe_mode:
            return {"loaded": [], "errors": [], "skipped": True}

        for meta in self.all_addon_meta():
            if not meta.enabled or not meta.compatible(self.point_version):
                continue
            try:
                __import__(meta.dir_name)
                self._loaded.append(meta.dir_name)
            except AbortAddonImport:
                continue
            except Exception as err:
                self._errors.append({"addon": meta.dir_name, "error": str(err)})

        return {"loaded": list(self._loaded), "errors": list(self._errors)}

    def addonConfigDefaults(self, module: str) -> dict[str, Any] | None:
        path = self._addons_dir / self.addonFromModule(module) / "config.json"
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None

    def getConfig(self, module: str) -> dict[str, Any] | None:
        config = self.addonConfigDefaults(module)
        if config is None:
            return None
        raw_meta = self._read_raw_meta(module)
        user_conf = raw_meta.get("config")
        if isinstance(user_conf, dict):
            config.update(user_conf)
        return config

    def writeConfig(self, module: str, conf: dict[str, Any]) -> None:
        addon = self.addonFromModule(module)
        raw_meta = self._read_raw_meta(addon)
        raw_meta["config"] = conf
        self._write_raw_meta(addon, raw_meta)
        cb = self._config_updated_actions.get(addon)
        if cb is not None:
            cb(conf)

    def setConfigAction(self, module: str, fn: Callable[[], None]) -> None:
        self._config_actions[self.addonFromModule(module)] = fn

    def setConfigUpdatedAction(self, module: str, fn: Callable[[dict[str, Any]], None]) -> None:
        self._config_updated_actions[self.addonFromModule(module)] = fn

    def set_config_help_action(self, module: str, action: Callable[[], str]) -> None:
        self._config_help_actions[self.addonFromModule(module)] = action

    def setWebExports(self, module: str, pattern: str) -> None:
        addon = self.addonFromModule(module)
        self._web_exports[addon] = pattern
        if self._event_sink is not None:
            self._event_sink("web_exports_changed", {"exports": dict(self._web_exports)})

    def getWebExports(self) -> dict[str, str]:
        return dict(self._web_exports)

    def match_web_export(self, addon: str, sub_path: str) -> str | None:
        pattern = self._web_exports.get(addon)
        if not pattern:
            return None
        if not re.match(pattern, sub_path):
            return None
        addon_root = (self._addons_dir / addon).resolve()
        candidate = (addon_root / sub_path).resolve()
        try:
            candidate.relative_to(addon_root)
        except ValueError:
            return None
        return str(candidate) if candidate.is_file() else None

    def get_logger(self, module: str) -> logging.Logger:
        return logging.getLogger(f"anki.addon.{self.addonFromModule(module)}")
