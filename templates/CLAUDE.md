# {{wiki_name}} Wiki 维护指南

> 本文件是本 vault 的 **schema**：它告诉 LLM 这个 wiki 是什么、如何组织、遵循哪些约定、以及摄入/查询/检查/归档时该怎么做。
> 理论溯源：Karpathy 的 *LLM Wiki* 模式。原文是抽象的"想法文件"；本文件是它的**具体实例**，并随实践与 LLM 共同演化（co-evolve）。

---

## 1. 核心定位

这个 wiki 是关于 **{{wiki_theme}}** 的持久化知识库。

**主题范围**：{{topic_scope}}

**原始资料形态**：{{raw_forms}}

**核心信念（来自 Karpathy）**：知识**编译一次，而后保持更新**，而非每次查询重新推导。wiki 是一个**持久的、复利的产物**--交叉引用已预先存在，矛盾已预先标注，综述已反映你读过的一切。每加一个源、每问一个问题，wiki 都变得更丰富。

**分工**：
- **人类**：筛选源（curation）、指引分析方向、提出好问题、思考意味着什么、**review 页面**（把 `explored` 置 `true`）。
- **LLM**：其余一切--摘要、交叉引用、归档、簿记、保持一致性。LLM 不会无聊、不会忘记更新一条交叉引用、能一次触及 10–15 个文件。维护成本趋近于零，这正是 wiki 能持续存活的原因。

---

## 2. 三层架构

| 层 | 路径 | 谁写 | 性质 |
|---|---|---|---|
| **Raw（原始资料）** | `raw/` | 人类放入原始资料；LLM 维护 `raw/index.md` | 原始资料不可变；索引可更新 |
| **Wiki（知识层）** | `wiki/` | **LLM 完全拥有** | 结构化、互链的 markdown，持续维护 |
| **Schema（本文件）** | `CLAUDE.md` | 人类与 LLM 共同演化 | 告诉 LLM 如何构建与维护 wiki |

- **raw 原始资料不可变**：LLM 从 raw 读取，**绝不修改、删除、重命名** `raw/articles/`、`raw/videos/`、`raw/assets/` 中的任何原始文件。若源有问题，在对应 source 页里标注，不动 raw。
- **raw/index.md 是例外**：`raw/index.md` 是 LLM 维护的 raw 文件索引与处理状态（见 §7.3），是 raw 不可变规则的唯一例外。
- **wiki 由 LLM 拥有**：人类阅读，LLM 编写。新源到达时 LLM 创建/更新页面、维护交叉引用、保持一致。
- **schema 是关键配置**：它把 LLM 从"通用聊天机器人"变成"有纪律的 wiki 维护者"。发现新规律时，回头修订本文件。

---

## 3. 目录结构

```
{{vault_name}}/                    # vault 根
├── CLAUDE.md                   # = 本文件（schema）
├── .claude/commands/           # 自定义 slash 命令（/ingest、/query、/lint…）
├── raw/                        # 原始资料（LLM 绝不修改原始文件）
│   ├── index.md                # LLM 维护的 raw 索引 + 处理状态（pending_review/ingested）
│   ├── articles/               # 文章、帖子、文档（.md）
│   ├── videos/                 # 视频转录稿 / 字幕（.md）
│   ├── threads/                # AI 开发/对话线程的原始转录（.md，归档时落盘于此）
│   └── assets/                 # 图片、数据文件（.png/.jpg/.json…）
└── wiki/                       # LLM 编写并维护的知识层
    ├── index.md                # 内容目录（内容导向，每次 ingest 更新）
    ├── log.md                  # 时间线（append-only，可 grep）
    ├── lint-report-YYYY-MM-DD.md  # 每次 lint 生成的健康检查报告
    ├── sources/                # 每个 raw 源对应一页：摘要 + 关键声明
    ├── entities/               # 具体实体：产品/框架/模型/组织/协议/人物
    ├── concepts/               # 领域概念与方法
    ├── synthesis/              # 跨源综合：对比、时间线、综述、论点
    ├── images/                 # 每张图片一页：视觉语义 + OCR + 关联（图片知识节点）
    └── outputs/                # query 产出的高价值产物，归档回 wiki
```

**各目录职责**：
- `sources/` - 一个 raw 源 -> 一页。提取摘要与关键声明，并链到它涉及的 entity/concept。
- `entities/` - 每个**具体事物**一页（有名字、可点名）。随新源增量更新。
- `concepts/` - 每个**概念/方法**一页。解释它是什么、怎么工作、例子、关联。
- `synthesis/` - 跨多个源的**分析性**页面（对比表、演进时间线、综述、论点）。
- `outputs/` - query 产生的好答案（对比、分析、slides、图表）归档于此，不让它消失在聊天历史里。

---

## 4. 页面类型与模板

### 4.0 通用 frontmatter 约定

- 所有 wiki 页面**必须有** YAML frontmatter。
- 通用字段：
  - `type` - source | entity | concept | synthesis | output
  - `title`、`aliases`（别名数组，供 Obsidian 双链匹配）、`tags`
  - `tldr` - 一句话摘要，供 `index.md` 目录与快速定位
  - `status` - stub | active | evolving | deprecated | unknown（**全页面通用**；`stub` = 内容不完整，`active` = 完整可用）
  - `explored` - 布尔；**AI 恒设 `false`**，人类 review 后才置 `true`（review 门控，见 §5.8）
  - `date_created` - `YYYY-MM-DD`（页面创建日期）
  - `date_modified` - `YYYY-MM-DD`（最后修改日期）
  - `related` - 可选；关联页面的 wikilink 列表，用于结构化交叉引用（synthesis/output 必填，见 §4.4/§4.5）
- 日期一律 `YYYY-MM-DD`。
- 文件名用 **kebab-case 英文 slug**（见 §5）；`title` 可含中文。

### 4.1 source 页（`wiki/sources/`）

文件名：`YYYY-MM-DD-<slug>.md`（日期为摄入日期）。

```yaml
---
type: source
title: "示例：一篇值得摄入的文章"
source_type: article        # article | paper | video | post | doc | book
authors: ["作者名"]
date: 2026-08-10            # 源本身的发布/创作日期（未知填 unknown）
external_url: ""
raw_note: "[[raw/articles/<slug>]]"   # 指向 raw 原始文件（wikilink，含完整子目录路径）
tags: [<domain-tag>]
aliases: ["<别名>"]
tldr: "一句话概括该源的核心贡献。"
status: active
explored: false
date_created: 2026-08-10    # = 摄入日期
date_modified: 2026-08-10
---
```

正文结构：
- **Summary** - 200–500 字概括。
- **Key claims** - 带引用的关键论点（每条尽量可追溯到 raw 中的位置）。
- **Entities** - `[[wiki/entities/xxx]]` 列表。
- **Concepts** - `[[wiki/concepts/xxx]]` 列表。
- **Notable quotes** - 原文金句（简短）。
- **Open questions** - 该源引发但未解决的问题。
- **Bias checks** - 反方观点 / 数据缺口（如适用）。

### 4.2 entity 页（`wiki/entities/`）

文件名：`<slug>.md`，如 `<some-entity>.md`。

```yaml
---
type: entity
title: "<实体名>"
entity_type: product        # product | framework | library | model | org | protocol | person | platform
aliases: ["<别名>"]
tldr: "一句话：这是什么实体。"
status: active              # stub | active | evolving | deprecated | unknown
explored: false
date_created: 2026-08-10
date_modified: 2026-08-10
tags: [<domain-tag>]
---
```

正文（完整页面）：**Overview** / **Key facts**（带来源） / **Timeline**（可选） / **Relations**（链到相关 entity/concept） / **Sources**（`[[wiki/sources/xxx]]`）。

> **Stub 策略**：实体首次出现时先建 stub（`status: stub`、`explored: false`，仅 frontmatter + tldr），在 2+ 来源中提及后扩充为完整页面（置 `status: active`）。

### 4.3 concept 页（`wiki/concepts/`）

文件名：`<slug>.md`，如 `<some-concept>.md`。

```yaml
---
type: concept
title: "<概念/方法名>"
aliases: ["<别名>"]
tldr: "一句话：这是什么概念/方法。"
status: active
explored: false
date_created: 2026-08-10
date_modified: 2026-08-10
tags: [<domain-tag>]
---
```

正文（完整页面）：**Overview** / **How it works** / **Examples** / **Related concepts** / **Sources** / **Open questions**。

> **Stub 策略**：概念首次出现时先建 stub（`status: stub`、`explored: false`，仅 frontmatter + tldr），在 2+ 来源中提及后扩充为完整页面（置 `status: active`）。

### 4.4 synthesis 页（`wiki/synthesis/`）

文件名：`<slug>.md`，如 `<comparison>.md`。

```yaml
---
type: synthesis
title: "<综合标题>"
synthesis_type: comparison  # comparison | timeline | overview | thesis | taxonomy
tldr: "一句话：综合了什么。"
sources: ["[[wiki/sources/xxx]]", "[[wiki/sources/yyy]]"]
related: []
status: active
explored: false
date_created: 2026-08-10
date_modified: 2026-08-10
tags: [<domain-tag>]
---
```

正文为分析性内容，**必须**双链到所涉 entity/concept/source。

### 4.5 output 页（`wiki/outputs/`）

文件名：`YYYY-MM-DD-<slug>.md`。

```yaml
---
type: output
title: "<问题/答案标题>"
form: markdown             # markdown | table | marp | chart | canvas
query: "<当初的问题>"
sources: ["[[wiki/sources/xxx]]"]
related: []
tldr: "一句话：这个产出的价值。"
status: active
explored: false
date_created: 2026-08-10
date_modified: 2026-08-10
tags: [<domain-tag>]
---
```

正文为 query 产物本身（对比表/分析/slides/图表）。好答案归档于此，让探索同样复利。

### 4.6 image 页（`wiki/images/`）

文件名：`<slug>.md`（kebab-case，描述性命名）。图片文件保留在 `raw/assets/`，image 页只引用不改。

```yaml
---
type: image
title: "<图名>"
aliases: ["<别名>"]
tags: [<domain-tag>]
tldr: "一句话：图是什么。"
caption: "高质量摘要，含检索关键词。"
visual_description: "描述图的组成、连接关系、数据流、执行顺序（架构图/流程图按需）。"
extracted_text: "OCR 全部可见文字"
asset_path: "[[raw/assets/<img>.png]]"
related: ["[[wiki/concepts/xxx]]"]
status: active
explored: false
date_created: 2026-08-10
date_modified: 2026-08-10
---
```

正文顶部嵌入原图，随后是视觉描述、提取文字、关联：

```markdown
![[raw/assets/<img>.png]]

## 视觉描述
（架构图：组件、连接关系、数据流、执行顺序；流程图：步骤与分支）

## 提取文字
（OCR 全部可见文字）

## 关联
- [[wiki/concepts/xxx]]
```

> **禁止无意义描述**：caption / visual_description 必须含实质语义，不得是"一张关于 XX 的图片"这类空话。图片成为与 concept/entity 同级的一级知识节点；视觉语义在 ingest 阶段编译（见 §5.9），query 阶段只读不调视觉。

---

## 5. 核心原则

1. **raw 不可变** - LLM 只读 `raw/articles/`、`raw/videos/`、`raw/assets/`，绝不修改/删除/重命名原始文件。问题在 source 页标注。`raw/index.md` 是唯一可写的例外（索引与处理状态）。
2. **双链要求（强制）** -
   - 统一使用 Obsidian wikilink：`[[wiki/concepts/xxx]]`（可省略 `.md`）。
   - 每个 entity/concept 页**至少 1 条出链**到 source，且**至少被 1 处入链**引用（无孤儿）。
   - source 页**必须**链到它涉及的每个 entity/concept。
   - 提及一个尚无页面的实体/概念时：要么当场建 stub 页（`status: stub`），要么在 `index.md` 的"待建页面"区登记--**不要留断链**。
3. **kebab-case 命名** - 所有文件名小写、连字符分隔、英文 slug：`tool-use.md`、`2026-08-10-<slug>.md`。日期前缀仅用于 source 与 output。
4. **冲突标注（标注分歧 + 双方观点）** - 当新源与已有声明矛盾，**不删旧、不静默覆盖**，用 Obsidian callout 显式标注：

   ```markdown
   > [!conflict] 分歧：<争议点>
   > **观点 A** - [[wiki/sources/xxxx]]：<观点内容>。
   > **观点 B** - [[wiki/sources/yyyy]]：<观点内容>。
   > **当前倾向**：未决（待更多证据）
   > **更新**：2026-08-10
   ```

   `当前倾向` ∈ {未决 / 倾向 A / 倾向 B / 已解决->结论}。
5. **引用可追溯** - wiki 中的事实性声明尽量链回 source 页；source 页尽量可定位到 raw 位置（`raw_note` 字段）。
6. **增量优于重写** - 新源到达时更新现有页面，而非新建重复页。先 `index.md` 查重。
7. **图片** - raw 中的图片放 `raw/assets/`。每张图片在 `wiki/images/` 生成一个 image 页（§4.6），编译视觉语义（caption/visual_description/extracted_text），使图片成为可检索、可关联的一级知识节点。图片文件本身不改；wiki 中以 `![[raw/assets/xxx.png]]` 嵌入。
8. **review 门控（explored）** - AI **恒设 `explored: false`**，绝不自封 `true`；只有人类 review 后才置 `true`。`status: stub` 的页面应在 2+ 来源支撑后扩充并改 `status: active`。query 遇 `explored: false` 页面应提示"未经人 review"。
9. **多模态门控（视觉）** - 视觉理解**仅在 ingest 阶段**发生（调用 Read Vision 生成 image 页）。**Query 阶段禁止再次调用 Read（Vision）分析图片**，仅使用 image 页已编译的视觉语义（caption/visual_description/extracted_text）进行检索与推理。

---

## 6. 操作流程

### 6.1 Ingest（摄入新源）

详细可执行步骤见 `/ingest` 命令（`.claude/commands/ingest.md`）。概要：

1. 查 `raw/index.md` 的 `pending_review` 项找待处理源（也可查 `log.md`）-> 读源（带图先读文本，再按需查 `raw/assets/`）-> 与用户确认重点。
2. 建 source 页：`wiki/sources/YYYY-MM-DD-<slug>.md`，填 frontmatter（`raw_note`/`external_url`/`tldr`/`status: active`/`explored: false`/`date_created`/`date_modified`）+ Summary/Key claims/Entities/Concepts/Bias checks。
3. 更新 entity / concept 页：已有页增量更新；首次出现建 **stub**（`status: stub`、`explored: false`），2+ 来源后扩为完整页（`status: active`）。
4. 检查冲突：与现有声明比对，有矛盾则按 §5.4 标注，不覆盖。
5. 维护交叉引用（无 dangling）-> 更新 `raw/index.md`（该文件置 `ingested` 并链 source）-> 更新 `wiki/index.md` -> append `log.md`。
6. **图片编译**：扫描源中引用的图片与 `raw/assets/` 下所有图片，对每张调用 **Read（Vision）** 完成视觉理解，生成 image 页（§4.6，填 caption/visual_description/extracted_text）；建立 `related` 双向关联；在相关 concept/entity 页加 `## 图解` 段（嵌入原图 + 链 `[[images/xxx]]`）；更新 index/log。

> 一个源通常触及 5–15 个 wiki 页面（含图片则更多），这是正常的。

### 6.2 Query（查询）

详细可执行步骤见 `/query` 命令（`.claude/commands/query.md`）。概要：

1. 先读 `wiki/index.md`（通过 tldr 定位相关页面）-> 读相关 wiki 页完整内容。
2. 信息不足时回溯 raw：经 source 页的 `raw_note` 读原始资料；遇矛盾标注则展示双方观点。
3. 合成答案：每个关键论断用 `[[wikilink]]` 引用出处，**标注置信度（high/medium/low）**，矛盾明确展示。
4. **图文联合**：检索相关 image 页（按 caption/visual_description/extracted_text），命中时在回答中嵌入原图 + 一句说明 + 来源 `[[images/xxx]]`。**禁止调用 Read（Vision）**--仅用 ingest 阶段编译的 image 页语义。
5. 若有长期价值，建议用 `/save` 归档；若发现应有却无页面的概念/实体，建议下次 ingest 补充。

> Query 为**只读**操作，不修改 wiki（除非用户决定 save）。遇 `explored: false` 提示"该页未经人 review"；`date_modified` 较久提示可能过时。**视觉只读编译结果，不调 Vision**（多模态门控，见 §5.9）。

### 6.3 Lint（健康检查）

详细可执行步骤见 `/lint` 命令（`.claude/commands/lint.md`）。概要：

1. **结构完整性**：dangling wikilinks、孤儿页面（index/log 除外）、`wiki/index.md` 同步。
2. **Frontmatter 合规**：必填字段（`title`/`tldr`/`type`/`status`/`explored`/`date_created`/`date_modified`）、`type` 合法、**explored 门控**（AI 不应设 `true`）。
3. **内容质量**：矛盾未标注、bias checks 缺失、stub 僵局（`status: stub` 久未扩）、过时内容（`date_modified` 超 6 个月且 `explored: false`）。
4. **队列状态**：`pending_review` 堆积、`raw/index.md` 准确性。
5. **输出**：生成 `wiki/lint-report-YYYY-MM-DD.md`；低风险自动修复，高风险仅报告；append `log.md`。

### 6.4 Save（归档好答案）

详细可执行步骤见 `/save` 命令（`.claude/commands/save.md`）。概要：

1. **判断类型**：跨源综合分析 -> `wiki/synthesis/`；有价值问答 -> `wiki/outputs/`。
2. 创建页面（synthesis 用 §4.4 模板，output 用 §4.5 模板），填全套 frontmatter（`tldr`/`sources`/`related`/`status: active`/`explored: false`/`date_created`/`date_modified`；output 加 `form`/`query`，synthesis 加 `synthesis_type`）。
3. 正文结构化为 wiki 内容（非聊天记录复制），关键论断带 `[[wikilink]]`。
4. **双向更新 `related`**：相关页面的 `related` 字段加上新页面。
5. 更新 `wiki/index.md` -> append `log.md`。

> 这样你的探索与摄入同样复利--好答案不会消失在聊天历史里。若内容更适合补进现有 entity/concept 页，优先增量更新而非新建。

---

## 7. 索引、日志与报告

### 7.1 `wiki/index.md`（内容导向目录）

按类别组织的全量目录，每页一行：链接 + tldr + 元数据（取自各页 frontmatter 的 `tldr`）。**每次 ingest/save 后更新**。

```markdown
# Index

> wiki 内容目录。query 时先读这里定位页面。按类别组织。

## Entities
- [[wiki/entities/<slug>]] - <tldr> (N sources, YYYY-MM-DD)

## Concepts
- [[wiki/concepts/<slug>]] - <tldr> (N sources, YYYY-MM-DD)

## Sources
- [[wiki/sources/YYYY-MM-DD-<slug>]] - <tldr> (YYYY-MM-DD)

## Synthesis
- [[wiki/synthesis/<slug>]] - <tldr> (YYYY-MM-DD)

## Outputs
- [[wiki/outputs/YYYY-MM-DD-<slug>]] - <tldr> (YYYY-MM-DD)

## Images
- [[wiki/images/<slug>]] - caption（关联：concept/entity）

## 待建页面
- （被提及但尚未成页的实体/概念登记于此，避免断链）
```

### 7.2 `wiki/log.md`（可 grep 的时间线）

**append-only**，绝不改写历史条目。每条以一致前缀 `## [YYYY-MM-DD] type | title` 开头，使其可被 unix 工具解析。

```markdown
# Log

> append-only 时间线。每条以 `## [YYYY-MM-DD] type | title` 开头。
> 快速查看最近 5 条：`grep "^## \[" wiki/log.md | tail -5`
> 只看 ingest：`grep "ingest |" wiki/log.md`

## [YYYY-MM-DD] ingest | <标题>
- 源：raw/articles/<filename>.md
- 新建：sources/YYYY-MM-DD-<slug>、concepts/<slug>
- 触及页面：N

## [YYYY-MM-DD] query | <问题>
- 读取：concepts/<slug>
- 已建议 save 为 outputs/YYYY-MM-DD-<slug>

## [YYYY-MM-DD] save | <标题>
- 新建：outputs/YYYY-MM-DD-<slug>

## [YYYY-MM-DD] lint | 健康检查
- 发现：N 个孤儿页面、M 处断链
```

`type` ∈ `{ ingest, query, lint, save }`。grep 示例：
- 最近 5 条：`grep "^## \[" wiki/log.md | tail -5`
- 某类型：`grep "ingest |" wiki/log.md`
- 某日：`grep "^\## \[YYYY-MM-DD\]" wiki/log.md`

### 7.3 `raw/index.md`（raw 索引与处理状态）

LLM 维护的 `raw/` 文件索引与处理状态（原始文件不可变，但此索引由 LLM 更新）。新文件放入 raw/ 后登记为 `pending_review`；ingest 后改为 `ingested` 并链到 source 页。

```markdown
# Raw Index

> raw/ 文件索引与处理状态。新文件 -> pending_review；ingest 后 -> ingested。

## pending_review
- raw/articles/xxx.md - 待摄入

## ingested
- raw/articles/<slug>.md - [[wiki/sources/YYYY-MM-DD-<slug>]] (YYYY-MM-DD)
```

**状态机**：`pending_review`（新放入、待 ingest）-> `ingested`（已建 source 页）。`/lint` 检查 `pending_review` 堆积与 `raw/index.md` 与实际文件、`log.md` 的一致性。

### 7.4 `wiki/lint-report-YYYY-MM-DD.md`（lint 报告）

每次 `/lint` 生成，记录：检查结果清单、自动修复的低风险项、待用户判断的高风险问题、建议的新问题/新源。同时 append 一条 `lint` 记录到 `log.md`。

---

## 附录：快速备忘

- **首次会话**：若 `wiki/index.md`/`log.md`/`raw/index.md` 不存在，先创建它们（用 §7 格式）。
- **查重优先**：动手建页前先读 `wiki/index.md`，避免重复。
- **Obsidian 是 IDE，LLM 是程序员，wiki 是代码库**--这是 Karpathy 的隐喻：人类在 Obsidian 里实时浏览 LLM 的编辑（跟链、看 graph、读更新页）。
- **自定义命令**：`/ingest`、`/query`、`/lint`、`/save`（`.claude/commands/`）是各操作的可执行入口。
- **可选工具**（按需引入，非必须）：qmd（本地 markdown 搜索，BM25+向量+重排）、Dataview（基于 frontmatter 的动态表）、Marp（markdown slides）、Obsidian Web Clipper（网页转 markdown 源）。
- **版本控制**：整个 wiki 就是 markdown 的 git 仓库--版本历史、分支、协作免费获得。
