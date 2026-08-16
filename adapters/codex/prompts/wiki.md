---
description: 把当前 Codex 开发线程蒸馏并归档到指定 wiki 仓库
argument-hint: "[可选：目标仓库名，省略则列出全部供选择]"
---

# Wiki Ingest（尽力而为版，未实测验证）

把当前 Codex 线程的知识蒸馏归档到 wiki 仓库。

> ⚠️ 本适配器基于未经核实的接口信息搭建，安装后需对照你本机 Codex 版本实测：
> 确认 `wiki-ingest` 可调用、vault 路径正确、写入结果符合该仓库 CLAUDE.md 约定。

## 执行步骤（在本会话内完成，Codex 无子 agent 隔离）

0. **确定目标仓库**（在会话内交互，Codex 无独立子 agent）：
   - **若 `$ARGUMENTS` 非空**：直接用作目标仓库名。
   - **若 `$ARGUMENTS` 为空**：运行 `wiki-ingest targets list`（不可用时用兜底 `PYTHONPATH="$HOME/.wiki-ingest/lib" python3 -m wiki_ingest targets list`）列出全部已登记目标；把清单打印给用户，请其回复目标名或「新建」。
     - 无已登记目标、或用户回复「新建」：向用户询问**仓库名、vault 绝对路径、主题**三项，运行 `wiki-ingest targets add <名> --vault <路径> --create --theme <主题>` 建库+登记，以该名为目标。
     - 用户选定已有目标名后继续。
1. 运行 `wiki-ingest targets show <目标名>` 读目标配置，拿到 `vault` 路径。
   - 若该命令不可用，改用 `PYTHONPATH="$HOME/.wiki-ingest/lib" python3 -m wiki_ingest targets show <目标名>`（Windows 先 `set PYTHONPATH=%USERPROFILE%\.wiki-ingest\lib`，再 `py -3 -m wiki_ingest ...`；运行库固定装于 `~/.wiki-ingest/lib`，无需知道源仓库位置）。
2. **先读仓库权威 ingest 纪律**：完整读取 `vault/CLAUDE.md` 与 `vault/.claude/commands/ingest.md`，按它执行（唯一权威来源，防纪律漂移）。
3. **落 raw**：把当前线程转录整理成 markdown 写入 `vault/raw/threads/YYYY-MM-DD-<slug>.md`（不可变），并登记 `raw/index.md`。
4. **再编译进 wiki**：按 ingest 命令建 `vault/wiki/sources/YYYY-MM-DD-<slug>.md`（`raw_note` 指回 raw），再据其派生/更新 `wiki/entities/`、`wiki/concepts/`，有价值的综合分析建 `wiki/synthesis/`。
5. 更新 `vault/raw/index.md`、`vault/wiki/index.md` 与 `vault/wiki/log.md`，补 `[[]]` 双链。
6. 返回 ≤5 行总结：落盘的 raw 文件、写入的 wiki 文件、tldr、建议 review。

## 硬约束

- **唯一权威来源 = 仓库的 `CLAUDE.md` + `.claude/commands/ingest.md`**，一切按它们执行。
- **三层纪律**：线程先落 `raw/threads/` → `wiki/sources/` 总结页 → 再派生 entity/concept/synthesis，**不允许跳过 raw/source 直接写知识层**。
- 遵守目标 vault 的 CLAUDE.md 全部约定：frontmatter、kebab-case、`explored: false`（review 门控）、raw 不可变。
- 线程是 raw 源，蒸馏后才是 wiki 知识——不整段复制聊天记录到知识层（raw/threads/ 可保留较完整转录）。
- 若内容无长期价值，可建议不归档。
