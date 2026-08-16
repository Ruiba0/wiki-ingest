"""Target configuration for wiki-ingest.

Each target is a wiki *vault* (repository-level, per the design decision).
State lives in ~/.wiki-ingest/config.json so all adapters share one registry.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

CONFIG_DIR = Path(os.path.expanduser("~")) / ".wiki-ingest"
CONFIG_PATH = CONFIG_DIR / "config.json"
SCHEMA_VERSION = 1

# Theme parameters recorded per target, used only at scaffold time.
THEME_FIELDS = ("theme", "topic_scope", "raw_forms")


class ConfigError(Exception):
    pass


def _empty() -> Dict[str, Any]:
    return {"schema_version": SCHEMA_VERSION, "targets": {}}


def load() -> Dict[str, Any]:
    if not CONFIG_PATH.exists():
        return _empty()
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        raise ConfigError(f"无法读取配置 {CONFIG_PATH}: {e}")
    data.setdefault("schema_version", SCHEMA_VERSION)
    data.setdefault("targets", {})
    return data


def save(data: Dict[str, Any]) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def get_target(name: str) -> Optional[Dict[str, Any]]:
    return load()["targets"].get(name)


def add_target(
    name: str,
    vault: str,
    *,
    theme: Optional[str] = None,
    topic_scope: Optional[str] = None,
    raw_forms: Optional[str] = None,
) -> Dict[str, Any]:
    data = load()
    targets = data["targets"]
    if name in targets:
        raise ConfigError(f"目标 '{name}' 已存在（vault: {targets[name]['vault']}）。先 remove 再 add。")
    entry = {"vault": os.path.abspath(vault)}
    for field, value in (
        ("theme", theme),
        ("topic_scope", topic_scope),
        ("raw_forms", raw_forms),
    ):
        if value:
            entry[field] = value
    targets[name] = entry
    save(data)
    return entry


def remove_target(name: str) -> None:
    data = load()
    if name not in data["targets"]:
        raise ConfigError(f"目标 '{name}' 不存在。")
    del data["targets"][name]
    save(data)


def list_targets() -> Dict[str, Dict[str, Any]]:
    return load()["targets"]
