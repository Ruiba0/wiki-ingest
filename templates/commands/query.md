---
description: 基于 wiki 内容回答问题，附带引用与图文
argument-hint: "[要查询的问题]"
---

# Query 操作

基于已有的 wiki 内容回答用户的问题。优先从编译好的 wiki 综合答案，而非从 raw 重新检索。

> **Schema 上下文**：遵循 vault 根目录 `CLAUDE.md` 的约定。本命令是 CLAUDE.md §6.2 的可执行细化版本。
> 用户的问题：$ARGUMENTS（若为空，先询问用户要查询的问题，再执行下方流程）。

## 执行步骤

1. **读取 `wiki/index.md`**：通过 tldr 快速扫描所有页面（含 Images 段的 caption），定位与问题相关的页面
2. **拉取相关页面**：读取相关 wiki 页面的完整内容
3. **检查是否需要回溯 raw**：
   - 如果 wiki 信息不足以回答，查看相关 source 页面的 `raw_note`，回溯阅读原始资料
   - 如果 wiki 中存在矛盾标注，需要展示双方观点
4. **综合回答**：
   - 每个关键论断**必须引用 `[[]]` 页面**作为出处
   - 标注置信度（high/medium/low）
   - 如果存在矛盾，明确展示
5. **图文联合**：
   - 检索相关 image 页（按 `caption` / `visual_description` / `extracted_text` 匹配问题）
   - 命中时，在回答相应位置嵌入原图 + 一句说明 + 来源：
     ```
     ![[raw/assets/xxx.png]]

     > 图：一句图片说明。

     来源：[[images/xxx]]
     ```
   - 实现"图文并茂"的回答
6. **建议归档**：
   - 如果这个问答有长期价值，建议用户用 `/save` 归档
   - 如果发现 wiki 中缺少某个应该有页面的概念/实体，建议下次 ingest 时补充

## 注意事项

- **永远优先从 wiki 回答**，而不是从 raw 重新检索
- 如果 wiki 完全没有覆盖这个问题，明确告知用户，建议添加相关来源
- `explored: false` 表示该页**未经人 review**，引用时提示置信度可能偏低；`status: stub` 表示页面内容不完整
- 如果 `date_modified` 较久（如超过 6 个月），提醒用户信息可能过时、需要更新
- **禁止调用 Read（Vision）分析图片**（多模态门控，见 CLAUDE.md §5.9）：视觉语义在 ingest 阶段已编译进 image 页，query 阶段只读这些编译结果（caption/visual_description/extracted_text）进行检索与推理，不再调视觉模型
- 本操作为**只读**：不修改 wiki 页面（除非用户决定 `/save` 归档）
