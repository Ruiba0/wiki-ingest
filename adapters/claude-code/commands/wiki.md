---
description: 把当前开发线程蒸馏并归档到指定 wiki 仓库（未指定时交互选择）
argument-hint: "[可选：目标仓库名，省略则列出全部供选择]"
---

# Wiki Ingest

把当前线程的知识蒸馏归档到 wiki 仓库。

## 1. 确定目标仓库

- **若 `$ARGUMENTS` 非空**：直接用作目标仓库名，跳到第 2 步。
- **若 `$ARGUMENTS` 为空**：交互式确定--
  1. 运行 `wiki-ingest targets list` 列出全部已登记目标（命令不可用时用兜底 `PYTHONPATH="$HOME/.wiki-ingest/lib" python3 -m wiki_ingest targets list`）。
  2. **无已登记目标**：直接告诉用户「尚无已登记目标，需新建」，询问下方三项并建库。
  3. **有已登记目标**：用 **AskUserQuestion** 让用户选择：
     - 每个已登记目标作为一个选项，label 为目标名，description 为「vault 路径 + 主题」。
     - 最后一个选项固定为「+ 新建仓库」。
     - 若目标数 ≤ 3：全部选项 + 「+ 新建仓库」放进同一个 AskUserQuestion（≤4 选项上限内）。
     - 若目标数 > 3：超 4 选项上限，改为先把清单打印出来，再请用户直接回复目标名或「新建」。
  4. **用户选「+ 新建仓库」**：向用户询问三项--**仓库名**、**vault 绝对路径**、**主题**（一句话），然后运行
     `wiki-ingest targets add <名> --vault <路径> --create --theme <主题>`
     （命令不可用时同上兜底）完成建库+登记，以该名为目标。
  5. **用户选了某已有目标**：直接用该目标名。

## 2. 归档（交给子 agent，主线程不做任何 wiki 文件读写）

确定目标名后，调用 **Agent 工具** spawn 一个 `wiki-ingest` 子 agent（`subagent_type: wiki-ingest`），prompt 中给出目标仓库名，让它：

1. 自动定位当前线程的会话记录（`~/.claude/projects/**/*.jsonl` 最新且匹配当前 cwd 者，并校验尾部含本触发指令）
2. 读目标仓库配置（`wiki-ingest targets show <名>`，不可用时用 `PYTHONPATH="$HOME/.wiki-ingest/lib" python3 -m wiki_ingest targets show <名>`）
3. **先读仓库权威 ingest 纪律**：`vault/.claude/commands/ingest.md` + `CLAUDE.md`，按它执行
4. **落 raw**：把线程转录写入 `raw/threads/`（不可变）
5. **再编译进 wiki**：按 ingest 命令建 `wiki/sources/` 总结页（`raw_note` 指回），再派生出 entity / concept / synthesis
6. 更新 `wiki/index.md`、`wiki/log.md`、`raw/index.md`，补双链
7. 返回 ≤5 行总结

子 agent 返回后，把它的 ≤5 行总结转达给用户。

## 关键点

- 子 agent 在**独立上下文**运行--wiki 的读写在它那边完成，**不要在主线程做任何 wiki 文件读写**。
- **唯一权威来源**是目标仓库的 `ingest.md` + `CLAUDE.md`；子 agent 先读它们再执行，避免纪律漂移。
- **三层纪律**：线程先落 `raw/threads/` -> `wiki/sources/` 总结页 -> 再派生 entity/concept/synthesis，**不允许跳过 raw/source 直接写知识层**。
- 蒸馏而非复制：线程是原始资料(raw)，进 wiki 的必须是编译后的结构化笔记。
