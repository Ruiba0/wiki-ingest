---
description: 处理 raw/ 中的新来源，编译为 wiki 页面（含图片视觉编译）
argument-hint: "[可选：raw 文件路径，如 raw/articles/foo.md]"
---

# Ingest 操作

处理 `raw/` 中的新来源，将其编译为结构化的 wiki 页面。图片在此时完成视觉理解，编译为 image 页。

> **Schema 上下文**：遵循 vault 根目录 `CLAUDE.md` 的约定（页面模板、frontmatter、双链、kebab-case、冲突标注、raw 不可变、review 门控、多模态门控）。本命令是 CLAUDE.md §6.1 的可执行细化版本。
> 若调用时传入了文件路径（`$ARGUMENTS`），优先处理该文件；否则按步骤 1–3 自动选取待处理源。

## 执行步骤

1. **查阅 `raw/index.md`**：在 `pending_review` 区找待处理文件（也可交叉查 `wiki/log.md` 的 ingest 记录，已 ingest 的跳过）
2. **扫描 `raw/` 各子目录**：`articles/`、`videos/`、`threads/` 中查找待处理文件；若文件未登记在 `raw/index.md`，先补登为 `pending_review`
3. **确定 ingest unit**：
   - 调用时指定了文件则优先处理：`$ARGUMENTS`
   - 同一主题的相关文件作为一组
   - 默认：单个文件为一个 unit（推荐 batch size 1-5）
4. **完整阅读来源**：读取 raw 文件全文；带图时先读文本，再按需查看 `raw/assets/` 中的图片
5. **与用户讨论**：分享关键发现，确认重点方向，询问用户想强调什么
6. **创建 source 页**（`wiki/sources/`）：
   - 文件名：`YYYY-MM-DD-<slug>.md`
   - 填写 frontmatter：`type: source`、`title`、`source_type`、`authors`、`date`、`external_url`、`raw_note`、`tags`、`aliases`、`tldr`、`status: active`、`explored: false`、`date_created`、`date_modified`
   - 核心摘要 200-500 字
   - 列出可抽取实体和概念（带 `[[]]` 链接）
   - 标注与现有 wiki 的连接
   - Bias checks：反方观点 / 数据缺口（如适用）
7. **创建/更新 entity 页**（`wiki/entities/`）：
   - 实体在 2+ 来源中出现 -> 完整页面（`status: active`）
   - 首次出现 -> stub 页面（`status: stub`、`explored: false`）
8. **创建/更新 concept 页**（`wiki/concepts/`）：
   - 概念在 2+ 来源中出现 -> 完整页面（`status: active`）
   - 首次出现 -> stub 页面（`status: stub`、`explored: false`）
9. **维护交叉引用**：
   - 更新所有相关页面的 `sources`、`related` 字段
   - 确保无 dangling wikilink（提及但无页面的实体/概念：当场建 stub，或登记到 `index.md` 的"待建页面"区）
10. **图片编译**（多模态，仅此阶段调视觉）：
    - 扫描源中引用的图片（`![](url)` / `![[asset]]`）与 `raw/assets/` 下**所有**图片
    - 对每张图片调用 **Read（Vision）** 完成视觉理解
    - 生成 image 页（`wiki/images/<slug>.md`，模板见 CLAUDE.md §4.6）：填 `caption`（含检索关键词）、`visual_description`（架构图描述组件/连接/数据流/执行顺序；流程图描述步骤/分支）、`extracted_text`（OCR 全部可见文字）、`asset_path`、`related`
    - 页面顶部嵌入原图 `![[raw/assets/xxx.png]]`
    - **禁止无意义描述**（如"一张关于 XX 的图片"）
    - 建立 `related` 双向关联：image 页 `related` 链 concept/entity；对应 concept/entity 页 `related` 加 image
    - 在相关 concept/entity 页增加 `## 图解` 段：嵌入原图 + 链接 `[[images/xxx]]`
11. **更新 `raw/index.md`**：将处理完的文件从 `pending_review` 移到 `ingested`，链到新 source 页
12. **更新 `wiki/index.md`**：添加新页面条目（含 Images 段，链接 + caption）
13. **追加 `wiki/log.md`**：
    ```
    ## [YYYY-MM-DD] ingest | 标题
    - 处理详情
    - raw 文件：filename.md
    - 图片：N 张已编译为 image 页
    ```

## 质量检查

完成前自检：
- [ ] 所有新页面包含完整 frontmatter（含 tldr、status、explored、date_created、date_modified）
- [ ] 所有新页面 `explored: false`、`status` 取值合法
- [ ] 所有 `[[]]` 链接指向已存在的页面（无 dangling）
- [ ] source 页面包含 bias checks（如适用）
- [ ] **图片**：每张图片都有 image 页；caption/visual_description 含实质语义（非空话）；related 双向；concept/entity 有 `## 图解` 段
- [ ] raw/index.md、wiki/index.md、log.md 已更新
- [ ] **raw 原始文件未被修改**（含图片文件；仅 raw/index.md 可更新）

## 重要约束

- raw 原始文件**完全不可变**，不修改、不移动、不重命名（含 `raw/assets/` 中的图片）；`raw/index.md` 是唯一可写的例外
- 处理状态由 `raw/index.md`（pending_review/ingested）与 `wiki/log.md` 共同追踪，不在原始文件层面做任何标记
- raw 文件按类型存放：`articles/`、`videos/`、`threads/`、`assets/`。`raw_note` 字段需包含完整子目录路径（如 `[[raw/articles/filename]]` 或 `[[raw/threads/<slug>]]`）
- **线程源**：AI 开发/对话线程的转录存 `raw/threads/`，与文章/视频同为原始资料。摄入方式一致：线程转录 → source 页（`raw_note` 指回 `raw/threads/`）→ 派生 entity/concept/synthesis
- **review 门控**：AI 恒设 `explored: false`，绝不自封 `true`；`status: stub` 的页面待 2+ 来源后扩充为 `status: active`
- **多模态门控**：视觉理解仅在 ingest 阶段（本命令步骤 10）；图片文件不改，视觉语义编译进 image 页，供 query 阶段只读使用
