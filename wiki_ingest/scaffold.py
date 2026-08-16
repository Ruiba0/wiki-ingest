"""Scaffold a new LLM-wiki vault from the bundled clean templates.

The templates/ tree is the decoupled, theme-parameterized copy of the reference
vault's conventions. Creating a vault = copy structure + substitute theme
placeholders into CLAUDE.md.
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Dict, Optional

from .config import THEME_FIELDS

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"

WIKI_SUBDIRS = ("sources", "entities", "concepts", "synthesis", "images", "outputs")
RAW_SUBDIRS = ("articles", "videos", "threads", "assets")

# Placeholders that CLAUDE.md template substitutes. wiki_name/wiki_theme fall
# back to the vault name when no theme is given; topic_scope may be multi-line.
def placeholder_map(vault_name: str, params: Dict[str, Optional[str]]) -> Dict[str, str]:
    theme = params.get("theme")
    return {
        "{{wiki_name}}": theme or vault_name,
        "{{wiki_theme}}": theme or vault_name,
        "{{topic_scope}}": params.get("topic_scope") or "（待补充：本 wiki 的主题范围）",
        "{{raw_forms}}": params.get("raw_forms") or "文章、论文、视频、帖子、文档、书",
        "{{vault_name}}": vault_name,
    }


def render(text: str, vault_name: str, params: Dict[str, Optional[str]]) -> str:
    for placeholder, value in placeholder_map(vault_name, params).items():
        text = text.replace(placeholder, value)
    return text


def _copy_if_missing(src: Path, dst: Path) -> None:
    if not dst.exists():
        shutil.copy2(src, dst)


def scaffold_vault(
    vault: Path,
    *,
    vault_name: str,
    params: Dict[str, Optional[str]],
    templates_dir: Path = TEMPLATES_DIR,
    merge: bool = False,
) -> Path:
    """Create a vault skeleton at `vault`.

    merge=False：拒绝覆盖已含 CLAUDE.md 的 vault（防损坏既有 wiki）。
    merge=True：增量补齐模式--CLAUDE.md 已存在则保留不动，只补缺失的
    目录/命令/obsidian 配置/索引页（用于模板升级后向既有 vault 补件）。
    所有非 CLAUDE.md 文件一律"存在即跳过"，绝不覆盖。
    """
    vault = Path(vault).resolve()
    claude_md = vault / "CLAUDE.md"
    if claude_md.exists() and not merge:
        raise FileExistsError(f"{vault} 已包含 CLAUDE.md，拒绝覆盖，避免损坏已有 wiki。")

    # Directory tree（mkdir 幂等）
    (vault / "raw").mkdir(parents=True, exist_ok=True)
    for sub in RAW_SUBDIRS:
        (vault / "raw" / sub).mkdir(parents=True, exist_ok=True)
    (vault / "wiki").mkdir(parents=True, exist_ok=True)
    for sub in WIKI_SUBDIRS:
        (vault / "wiki" / sub).mkdir(parents=True, exist_ok=True)

    # CLAUDE.md from template, theme substituted（merge 时已存在则保留用户版本）
    if not claude_md.exists():
        schema = (templates_dir / "CLAUDE.md").read_text(encoding="utf-8")
        claude_md.write_text(render(schema, vault_name, params), encoding="utf-8")

    # Commands
    commands_dir = vault / ".claude" / "commands"
    commands_dir.mkdir(parents=True, exist_ok=True)
    for cmd in (templates_dir / "commands").glob("*.md"):
        _copy_if_missing(cmd, commands_dir / cmd.name)

    # Obsidian config (excludes workspace user-state files by design)
    obsidian_dir = vault / ".obsidian"
    obsidian_dir.mkdir(parents=True, exist_ok=True)
    for cfg in (templates_dir / "obsidian").glob("*.json"):
        _copy_if_missing(cfg, obsidian_dir / cfg.name)

    # Seed index/log files
    skeleton = templates_dir / "skeleton"
    _copy_if_missing(skeleton / "raw" / "index.md", vault / "raw" / "index.md")
    _copy_if_missing(skeleton / "wiki" / "index.md", vault / "wiki" / "index.md")
    _copy_if_missing(skeleton / "wiki" / "log.md", vault / "wiki" / "log.md")

    return vault
