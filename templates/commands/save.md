---
description: 将对话中有价值的内容归档到 wiki
argument-hint: "[可选：synthesis | output，指定归档类型]"
---

# Save 操作

将当前对话中有价值的内容（问答、分析、发现）归档到 wiki，使其成为持久知识。

> **Schema 上下文**：遵循 vault 根目录 `CLAUDE.md` 的约定（页面模板、frontmatter、双链、kebab-case、review 门控）。本命令是 CLAUDE.md §6.4 的可执行细化版本。
> 若传入 `$ARGUMENTS`（synthesis | output），按指定类型归档；否则按步骤 1 自动判断。

## 执行步骤

1. **判断类型**：
   - **跨源综合分析**（综合了多个来源的比较、结论）-> `wiki/synthesis/`
   - **有价值问答**（基于 wiki 回答的问题）-> `wiki/outputs/`
   - 若调用时指定了类型（`$ARGUMENTS`），以指定为准
2. **确定 slug**：从内容中提炼 kebab-case 文件名（output 带日期前缀 `YYYY-MM-DD-<slug>.md`；synthesis 用 `<slug>.md`）
3. **创建页面**：
   - 使用 synthesis（§4.4）或 output（§4.5）模板
   - 填写完整 frontmatter：`type`、`title`、`aliases`、`tags`、`tldr`、`sources`、`related`、`status: active`、`explored: false`、`date_created`、`date_modified`（output 还需 `form`、`query`；synthesis 还需 `synthesis_type`）
   - 正文整理为结构化的 wiki 内容（不是聊天记录的简单复制）
4. **更新交叉引用**：
   - 在相关页面的 `related` 字段中添加新页面（双向）
   - 在 `wiki/index.md` 添加条目（链接 + tldr）
5. **追加 `wiki/log.md`**：`## [YYYY-MM-DD] save | 标题`

## 质量检查

- [ ] 内容已结构化为 wiki 格式（标题、列表、表格），不是原始聊天记录
- [ ] 所有关键论断有 `[[]]` 引用
- [ ] frontmatter 完整（含 tldr、sources、related、status、explored、date_created、date_modified）
- [ ] 新页面 `explored: false`、`status` 合法
- [ ] 相关页面的 `related` 已双向更新
- [ ] index.md 和 log.md 已更新

## 重要约束

- **review 门控**：AI 恒设 `explored: false`，绝不自封 `true`
- save 是把对话价值"编译"进 wiki 的机制--好答案不应消失在聊天历史里
- 若内容更适合作为某个现有 entity/concept 页的补充，优先增量更新该页，而非新建 synthesis/output
