# wiki-ingest

把 **AI 开发线程（Claude Code / Codex）的知识蒸馏并路由进多个 Obsidian LLM-wiki 仓库**的工具。

在开发线程里开发完一个功能，说一句「存到 学习」，后台子 agent 就会把本线程的知识按该 wiki 仓库的
schema 编译成结构化笔记写入仓库——上下文零污染、知识持续复利。

## 特性

- **多 wiki 目标**（仓库级）：一个目标 = 一个 Obsidian vault，配置驱动，随时增删。
- **对话内触发**：命令 `/wiki <目标>` 或中文「存到 <目标>」均可。
- **新建仓库即脚手架**：`--create` 用纯净模板生成完整 LLM-wiki 骨架（CLAUDE.md / 目录树 / commands / obsidian 配置）。
- **三层纪律**：线程转录先落 `raw/threads/`（不可变）→ `wiki/sources/` 总结页 → 派生 entity/concept/synthesis；子 agent 归档时**先读仓库的 `ingest` 命令**作为唯一权威来源。
- **上下文隔离**：Claude Code 通过**会话内子 agent** 在独立上下文完成蒸馏与写入，主开发线程零污染。
- **一键安装/卸载**：不依赖 pip（内网/离线可用），launcher + manifest 精确回滚。
- **模板解耦**：`templates/` 是从参考 wiki 提取的**主题参数化**纯净模板，与参考仓库解耦、可随约定再提取。

## 安装（一键）

```bash
# 克隆仓库（本仓库即全部配套代码）
git clone https://github.com/Ruiba0/wiki-ingest wiki-ingest
cd wiki-ingest

# 一键安装（生成 CLI 启动器 + 拷贝适配器到 ~/.claude、~/.codex）
python3 -m installer.install install        # macOS / Linux
py -m installer.install install             # Windows
```

> 要求本机有 **Python 3**（macOS 用 `python3`；Windows 用 `py -3`，若默认 `python` 是 2.x 务必用 `py`）。
> 安装做三件事：把 `wiki-ingest` 启动器放进一个已在 PATH 的 bin 目录（Windows：Python 的 Scripts 目录；macOS/Linux：sysconfig scripts 或 `~/.local/bin`，若不在 PATH 会提示你加入）；把 `wiki_ingest/` + `templates/` 运行库拷贝到 `~/.wiki-ingest/lib`（launcher 指向它，之后**源仓库移动/删除均不影响使用**，升级时重跑一遍安装即可）；把适配器拷入各工具配置目录（若覆盖你的同名文件，会先备份、卸载时自动还原）。不依赖 pip，内网/离线可用。

## 使用

```bash
# 1. 登记一个 wiki 目标（并新建仓库骨架）
wiki-ingest targets add 学习 --vault D:/notes/学习 --create --theme "FastAPI 后端工程知识"

# 2. 在开发线程里归档当前对话
/wiki 学习          # 或中文：存到 学习
```

其他命令：`wiki-ingest targets list` / `show <名>` / `remove <名>`（remove 只删登记，不动 vault 文件）。

## 卸载

```bash
python3 -m installer.install uninstall      # macOS / Linux
py -m installer.install uninstall           # Windows
```

精确删除安装时生成/拷贝的文件（启动器 + `~/.wiki-ingest/lib` 运行库 + 适配器；若适配器曾覆盖你的同名文件，卸载时自动还原备份），保留 `~/.wiki-ingest/config.json`（已登记的目标）。

## 架构

```
├── wiki_ingest/        核心 CLI（Python，仅标准库）：config / scaffold / cli
├── templates/          纯净仓库模板（CLAUDE.md 主题参数化 + commands + obsidian + skeleton）
├── adapters/
│   ├── claude-code/    agents/wiki-ingest.md（子 agent 定义）+ commands/wiki.md
│   └── codex/          prompts/wiki.md（尽力而为，见限制）
├── installer/          install.py（一键安装/卸载，跨平台；安装时拷贝运行库到 ~/.wiki-ingest/lib）
└── pyproject.toml      包元数据（可选；实际安装走 launcher，不依赖 pip 构建）
```

三层架构（参考 Karpathy *LLM Wiki* 模式）：`raw/` 原始资料不可变 → `wiki/` 由 LLM 编译维护 → `CLAUDE.md` 是 schema（人类与 LLM 共同演化）。`explored` 是人工 review 门控：AI 恒设 `false`，人类审阅后才置 `true`。

## 已知限制

- **Codex 适配器未实测验证**：接口（`~/.codex/prompts`、hooks、sessions）基于未核实的资料搭建，安装后请对照本机 Codex 版本实测；网络恢复后应核实修正。
- **平台**：Windows + macOS/Linux（launcher 方案，启动器按平台生成：Windows `.cmd` + sh，macOS/Linux sh）。macOS 路径已按平台处理，但**未在真实 macOS 上实测**——安装后请按 README 验证一遍，有出入告诉我修正。
- **长线程**：子 agent 对超大会话做"尾部 + 关键消息"部分采样蒸馏，并会明确标注。
