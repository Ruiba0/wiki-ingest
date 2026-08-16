"""wiki-ingest 一键安装 / 卸载。

跨平台（Windows + macOS + Linux/POSIX）。安装 = 生成 CLI 启动器 + 把各工具适配器
拷入对应配置目录；卸载 = 精确删除本次生成/拷贝的文件，绝不碰用户其他配置。

本环境可能为内网/离线，pip 无法联网抓 setuptools 构建，因此**不依赖 pip**：
直接生成一个 `wiki-ingest` 启动器（Windows 放 Python 的 Scripts 目录；macOS/Linux
放 sysconfig scripts 或 ~/.local/bin），通过 python 运行项目源码。

用法：
    python3 -m installer.install install      # macOS/Linux
    py -m installer.install install           # Windows
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import sysconfig
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = Path.home() / ".wiki-ingest"
MANIFEST_PATH = CONFIG_DIR / "install-manifest.json"

IS_WINDOWS = sys.platform == "win32"

# 启动器用的 python 命令（Windows 用 py launcher，POSIX 用 python3）
PY_CMD = "py -3" if IS_WINDOWS else "python3"

# 每个工具适配器：源目录 -> 目标目录（Claude Code / Codex 配置目录在各平台同路径 ~/.claude、~/.codex）
ADAPTERS = {
    "claude-code": {
        "src": ROOT / "adapters" / "claude-code",
        "dst": Path.home() / ".claude",
        "map": {
            "agents": "agents",
            "commands": "commands",
        },
    },
    # Codex 适配器为尽力而为版本，接口（~/.codex/prompts）未实测验证。
    "codex": {
        "src": ROOT / "adapters" / "codex",
        "dst": Path.home() / ".codex",
        "map": {
            "prompts": "prompts",
        },
        "note": "Codex 适配器基于未核实接口搭建，请对照本机 Codex 版本验证。",
    },
}


def _on_path(directory: Path) -> bool:
    target = str(directory).rstrip("/\\")
    return any(
        d and d.rstrip("/\\").lower() == target.lower()
        for d in os.environ.get("PATH", "").split(os.pathsep)
    )


def _pick_bin_dir() -> Path:
    """选择启动器安装目录，要求：存在 + 可写 + 已在 PATH（避免改用户的 PATH）。"""
    candidates = [Path(sysconfig.get_path("scripts"))]
    if not IS_WINDOWS:
        candidates.append(Path.home() / ".local" / "bin")
    for d in candidates:
        if d.exists() and os.access(d, os.W_OK) and _on_path(d):
            return d
    # 兜底：~/.local/bin（POSIX 惯例），并提示用户加 PATH
    fallback = candidates[-1]
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


def _manifest() -> list:
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return []


def _save_manifest(entries: list) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(
        json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def _launcher_filenames() -> list:
    if IS_WINDOWS:
        return ["wiki-ingest.cmd", "wiki-ingest"]  # .cmd 供 cmd/PowerShell，sh 供 git-bash
    return ["wiki-ingest"]  # POSIX/macOS 只写 sh


def _install_launcher(bin_dir: Path) -> list:
    """生成 wiki-ingest 启动器。返回生成的文件路径列表。"""
    generated = []
    for name in _launcher_filenames():
        target = bin_dir / name
        if name.endswith(".cmd"):
            content = (
                "@echo off\r\n"
                'set "PYTHONPATH=%USERPROFILE%\\.wiki-ingest\\lib;%PYTHONPATH%"\r\n'
                f"{PY_CMD} -m wiki_ingest %*\r\n"
            )
        else:
            content = (
                "#!/usr/bin/env sh\n"
                'PYTHONPATH="$HOME/.wiki-ingest/lib${PYTHONPATH:+:$PYTHONPATH}" '
                f"{PY_CMD} -m wiki_ingest \"$@\"\n"
            )
        target.write_text(content, encoding="utf-8")
        if not name.endswith(".cmd"):
            os.chmod(target, 0o755)  # write_text 默认 0644，POSIX 启动器需要可执行位
        generated.append(str(target))
        print(f"[+] {target}")
    if not _on_path(bin_dir):
        print(f"[!] 启动器目录不在 PATH：{bin_dir}")
        if not IS_WINDOWS:
            print('    请手动加入 PATH，例如在 ~/.zshrc 或 ~/.bashrc 添加：')
            print(f'    export PATH="$HOME/.local/bin:$PATH"')
    return generated


# 启动器文件名（跨平台合集，用于从 manifest 中区分启动器与适配器条目）
LAUNCHER_NAMES = {"wiki-ingest", "wiki-ingest.cmd"}


def _uninstall_launcher(paths: list) -> None:
    for path in paths:
        p = Path(path)
        if p.exists():
            p.unlink()
            print(f"[-] {p}")
        else:
            print(f"[skip] 已不存在：{p}")


def _install_lib() -> list:
    """拷贝运行库到 ~/.wiki-ingest/lib；launcher 指向它，与源仓库位置解耦。

    重装时先清空旧 lib，保证升级后不留陈旧模块。"""
    lib = CONFIG_DIR / "lib"
    if lib.exists():
        shutil.rmtree(lib)
    lib.mkdir(parents=True, exist_ok=True)
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
    shutil.copytree(ROOT / "wiki_ingest", lib / "wiki_ingest", dirs_exist_ok=True, ignore=ignore)
    shutil.copytree(ROOT / "templates", lib / "templates", dirs_exist_ok=True, ignore=ignore)
    print(f"[+] {lib}/（wiki_ingest + templates 运行库；launcher 指向此处，源仓库此后可移动/删除）")
    return [str(lib)]


def _uninstall_lib(entries: list) -> None:
    # 仅允许删除 CONFIG_DIR 内部的目录，防御 manifest 被篡改后的误删
    for path in entries:
        p = Path(path)
        if p.is_dir() and p != CONFIG_DIR and CONFIG_DIR in p.parents:
            shutil.rmtree(p)
            print(f"[-] {p}")


def _install_adapters(prev_installed: set) -> list:
    installed = []
    for tool, spec in ADAPTERS.items():
        if not spec["src"].exists():
            print(f"[skip] 适配器 {tool}:源目录不存在 {spec['src']}")
            continue
        for src_sub, dst_sub in spec["map"].items():
            src_dir = spec["src"] / src_sub
            if not src_dir.exists():
                continue
            dst_dir = spec["dst"] / dst_sub
            dst_dir.mkdir(parents=True, exist_ok=True)
            for f in src_dir.glob("*.md"):
                target = dst_dir / f.name
                if target.exists() and str(target) not in prev_installed:
                    # 覆盖非本工具安装的文件前先备份，卸载时自动还原
                    bak = target.with_name(target.name + ".pre-wiki-ingest.bak")
                    if not bak.exists():
                        shutil.copy2(target, bak)
                        print(f"[!] {target} 已存在，原文件备份为 {bak}（卸载时自动还原）")
                shutil.copy2(f, target)
                installed.append(str(target))
                print(f"[+] {target}")
    return installed


def _uninstall_adapters(entries: list) -> None:
    for path in entries:
        p = Path(path)
        if p.exists():
            bak = p.with_name(p.name + ".pre-wiki-ingest.bak")
            if bak.exists():
                os.replace(bak, p)
                print(f"[还原] {p}（恢复覆盖前的用户文件）")
            else:
                p.unlink()
                print(f"[-] {p}")
    for tool, spec in ADAPTERS.items():
        for dst_sub in spec["map"].values():
            d = spec["dst"] / dst_sub
            if d.exists() and not any(d.iterdir()):
                try:
                    d.rmdir()
                    print(f"[-] (空目录) {d}")
                except OSError:
                    pass


def cmd_install(args) -> int:
    prev_installed = set(_manifest())
    bin_dir = _pick_bin_dir()
    print(f"== 生成 wiki-ingest CLI 启动器 -> {bin_dir} ==")
    launchers = _install_launcher(bin_dir)
    print("\n== 安装运行库 ==")
    lib_entries = _install_lib()
    print("\n== 安装工具适配器 ==")
    installed = _install_adapters(prev_installed)
    _save_manifest(launchers + lib_entries + installed)
    for tool, spec in ADAPTERS.items():
        if spec.get("note"):
            print(f"[!] {tool}: {spec['note']}")
    print("\n安装完成。新增仓库：wiki-ingest targets add <名> --vault <路径> --create --theme <主题>")
    print("归档线程：在 Claude Code 里对当前线程说 /wiki <名>（或中文“存到 <名>”）。")
    return 0


def cmd_uninstall(args) -> int:
    # 按 manifest 记录的实际路径卸载，而不是重新猜测 bin 目录——
    # 安装与卸载之间 PATH/python 环境可能已变化，重猜会删错/漏删。
    entries = _manifest()
    launcher_entries = [e for e in entries if Path(e).name in LAUNCHER_NAMES]
    lib_dir = CONFIG_DIR / "lib"
    lib_entries = [e for e in entries if Path(e) == lib_dir or lib_dir in Path(e).parents]
    adapter_entries = [e for e in entries
                       if e not in launcher_entries and e not in lib_entries]
    if not launcher_entries:
        # 兜底：旧版 manifest 未记录启动器时，退回按当前 bin 目录猜测
        launcher_entries = [str(_pick_bin_dir() / n) for n in _launcher_filenames()]
    print("== 卸载启动器 ==")
    _uninstall_launcher(launcher_entries)
    print("\n== 卸载运行库 ==")
    _uninstall_lib(lib_entries)
    print("\n== 卸载适配器 ==")
    _uninstall_adapters(adapter_entries)
    _save_manifest([])
    print("\n卸载完成。你的 ~/.wiki-ingest/config.json（已登记的 wiki 目标）保留未动。")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="wiki-ingest installer")
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("install", help="生成 CLI 启动器 + 各工具适配器")
    sub.add_parser("uninstall", help="卸载（保留已登记的 wiki 目标配置）")
    return p


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, OSError):
            pass
    args = build_parser().parse_args(argv)
    return cmd_install(args) if args.action == "install" else cmd_uninstall(args)


if __name__ == "__main__":
    sys.exit(main())
