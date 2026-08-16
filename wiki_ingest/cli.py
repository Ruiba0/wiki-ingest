"""Command-line interface for wiki-ingest.

v1 scope: target (vault) registry management + vault scaffolding. The distillation
itself is done by an in-session subagent (per the chosen design), which uses this
CLI for the mechanical parts: registering targets and creating vaults.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import config, scaffold
from .config import THEME_FIELDS


def _theme_kwargs(args) -> dict:
    return {f: getattr(args, f, None) for f in THEME_FIELDS}


def cmd_targets_list(args) -> int:
    targets = config.list_targets()
    if not targets:
        print("（无已登记的 wiki 目标）")
        return 0
    for name, entry in targets.items():
        extra = ""
        if entry.get("theme"):
            extra = f"  [主题: {entry['theme']}]"
        print(f"{name}\t{entry['vault']}{extra}")
    return 0


def cmd_targets_add(args) -> int:
    # 先查重再建骨架：避免 scaffold 成功后 add_target 因重名失败，留下未登记的孤儿 vault
    existing = config.get_target(args.name)
    if existing:
        print(f"登记失败：目标 '{args.name}' 已存在（vault: {existing['vault']}）。先 remove 再 add。",
              file=sys.stderr)
        return 1
    vault = Path(args.vault).expanduser()
    if args.create:
        try:
            scaffold.scaffold_vault(vault, vault_name=args.name, params=_theme_kwargs(args))
        except FileExistsError as e:
            print(f"创建失败：{e}", file=sys.stderr)
            return 1
    try:
        entry = config.add_target(
            args.name,
            str(vault),
            **{k: v for k, v in _theme_kwargs(args).items() if v},
        )
    except config.ConfigError as e:
        print(f"登记失败：{e}", file=sys.stderr)
        return 1
    print(f"已登记目标 '{args.name}' -> {entry['vault']}"
          + ("（已新建仓库骨架）" if args.create else ""))
    return 0


def cmd_targets_remove(args) -> int:
    try:
        config.remove_target(args.name)
    except config.ConfigError as e:
        print(f"移除失败：{e}", file=sys.stderr)
        return 1
    print(f"已移除目标 '{args.name}'（未删除磁盘上的 vault 文件）")
    return 0


def cmd_targets_show(args) -> int:
    entry = config.get_target(args.name)
    if not entry:
        print(f"目标 '{args.name}' 不存在。", file=sys.stderr)
        return 1
    for k, v in entry.items():
        print(f"{k}: {v}")
    return 0


def cmd_scaffold(args) -> int:
    """补齐已登记目标的仓库骨架（增量：已有文件一律不覆盖）。"""
    entry = config.get_target(args.name)
    if not entry:
        print(f"目标 '{args.name}' 不存在。先 targets add。", file=sys.stderr)
        return 1
    params = {f: entry.get(f) for f in THEME_FIELDS}
    vault = scaffold.scaffold_vault(
        Path(entry["vault"]), vault_name=args.name, params=params, merge=True
    )
    print(f"已补齐仓库骨架：{vault}（已存在的文件未改动）")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wiki-ingest",
        description="把 AI 开发线程的知识路由进多个 LLM-wiki 仓库。",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    t = sub.add_parser("targets", help="管理 wiki 目标（vault 级）")
    tsub = t.add_subparsers(dest="targets_action", required=True)

    tp = tsub.add_parser("list", help="列出所有目标")
    tp.set_defaults(func=cmd_targets_list)

    ta = tsub.add_parser("add", help="登记一个新 wiki 目标")
    ta.add_argument("name", help="目标名（如 学习 / works）")
    ta.add_argument("--vault", required=True, help="vault 目录绝对路径")
    ta.add_argument("--create", action="store_true", help="同时用模板新建仓库骨架")
    ta.add_argument("--theme", help="一句话主题（写入 CLAUDE.md 核心定位）")
    ta.add_argument("--topic-scope", help="主题范围（写入 CLAUDE.md）")
    ta.add_argument("--raw-forms", help="原始资料形态（写入 CLAUDE.md）")
    ta.set_defaults(func=cmd_targets_add)

    tr = tsub.add_parser("remove", help="移除目标登记")
    tr.add_argument("name")
    tr.set_defaults(func=cmd_targets_remove)

    ts = tsub.add_parser("show", help="查看单个目标详情")
    ts.add_argument("name")
    ts.set_defaults(func=cmd_targets_show)

    sc = sub.add_parser("scaffold", help="为已登记目标补齐仓库骨架（增量，不覆盖已有文件）")
    sc.add_argument("name")
    sc.set_defaults(func=cmd_scaffold)

    return parser


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, OSError):
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
