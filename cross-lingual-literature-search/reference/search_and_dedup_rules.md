# 查询生成、检索范围、筛选与边界

## 1. 检索范围（`search_scope`）

先写清楚再动手：

```json
{
  "corpus": "organizer-local snapshot: 6 views of 3 works provided in case.json (no live remote coverage)",
  "sources": ["case.json views (organizer-local corpus)"],
  "languages": ["pt", "en"],
  "date_range": "2020-2022 (as provided)",
  "inclusion_criteria": ["view belongs to the known work asked about", "requested language/version view"],
  "exclusion_criteria": ["duplicate views (merged, not counted)", "lexical-overlap hits from a different work"]
}
```

- 必须说明语料是**输入提供的本地快照/视图/文件**，不是实时数据库；若输入给了查询日志/接口
  响应，引用其 provenance，但不得把它说成"我刚实时检索"。
- 若 task.md 明确给了目标语种/日期/来源范围，以 task.md 为准并写明。
- 只搜索输入语料：`corpus_search.py` 不发网络请求。

## 2. 查询生成

`build_queries.py` 按问题 × 语种（源语言 + 每个目标语言）生成查询：

- 查询 = 该语种下所有概念的术语（`source_term` + `aliases` 当语言等于概念源语言；`translations[lang]`
  否则）用 `OR` 连接；多词/带连字符的术语加引号；假朋友不进入查询并被记录为 `excluded_false_friends`。
- `provenance` 固定为"glossary-derived from term_table.json（no live machine translation；per-term
  provenance/confidence/back-translation recorded）"。
- 每个问题必须有源语言查询 + 每个目标语言查询；某目标语言没有术语时：
  - 要么在 `term_table.translations` 补上译法（带 provenance/confidence）；
  - 要么在 `term_table.gaps` 写 `{question_id, language, reason}`；`queries.missing_language_queries`
    记录缺查询的语种，candidates `gaps` 再次说明影响。
- 已知条目线索（`known_item_hints`：标题/DOI/作者/年份）不强制进入查询式，但可用于确认命中：
  `corpus_search.py` 会单独计算 known-item 匹配（DOI 精确、标题 Jaccard、作者/年份）；结果里
  保留线索匹配分数供核对。
- 不要用整句机翻作为查询；不要用假朋友/字面直译；不要在同一查询里混入多语种术语（逐语种
  查询才可审计）。

## 3. 检索命中（`search_hits.json`）

`corpus_search.py` 对每条查询在每个视图上：

- 做重音/大小写/简单词形（复数/前缀）容忍匹配；记录每命中术语的逐字 quote 与 char offsets；
  统计标题命中数、语言匹配、known-item 相似度；按启发式分数排序（仅作提示）。
- **命中 ≠ 纳入**：可能是错作品、错语种、错版本、查询漂移、假朋友、摘要-only 等；必须逐条读
  `materials.txt` 对照后才决定 include/exclude/borderline，并写 rationale。
- include 的结果必须有 `match_terms`（逐字 quote）；只靠"感觉相关"不能 include。

## 4. 候选筛选（`candidates.json`）

每个 `result` 的字段与决定要点：

| 字段 | 要求 |
|---|---|
| `question_id` / `view_id` / `work_id` | 问题在 term_table；view 在 views；work 与 version_map 一致 |
| `title` | 原文标题（逐字来自视图；缺失写 missing_fields） |
| `title_translation` | 仅供检索对照的译文标题，明确标注译文，不冒充原文 |
| `authors/year/doi/url` | 来自视图/输入；DOI 等标识必须原样出现在输入中 |
| `language_of_metadata` / `language_of_body` | ISO 代码/unknown；与视图声明一致（或写清依据） |
| `version` | original/translation/abstract_only/duplicate/preprint/published/accepted_manuscript/unknown；遵守声明约束 |
| `attribution` | 输入里的署名/出处；没有写 `not stated` |
| `source` / `source_locator` | 来源名称 + 可回溯定位（`case.json#views[0]`、文件路径、URL/DOI） |
| `match_terms` | include 必填 ≥1；每条 `{term, lang, where, quote}`，quote 逐字可定位 |
| `relevance` | high/medium/low 或 0–1 |
| `decision` | include / exclude / borderline；显式 duplicate 必须 exclude |
| `rationale` | 为什么选/不选（≥8 字符；duplicate 要写合并依据；错作品要写为什么错） |
| `back_translation` | 命中风险术语（低/中置信度、broader/narrower/literal、semantic_risk=high）且 include 时必须 performed=true + verdict + note |
| `missing_fields` | 缺失的字段/正文（如 `full_text`、`pmid`） |

**筛选原则**：

- 先判"是不是同一作品/已知条目"（标题/DOI/线索），再判"语种/版本是否正是问题要的"；
- 一个查询的多个命中可以分别给决定；同一作品的不同视图可以都出现（原文 include + 译文 include），
  但重复视图 exclude 且计数只算作品一次；
- 排除的候选也保留（带理由/证据），便于复核"为什么没选"；不要把排除项从 results 里删掉后
  声称"没有误命中"。
- 不要把"分数高"当理由；理由要落到术语命中、语种/版本、来源或线索匹配。

## 5. 覆盖、缺口与诚实边界

- `candidates.questions[]` 每个问题：`status ∈ {answered, partial, no_result}`；
  `interpretation` 写清问题在问什么（known-item 找哪篇/哪些视图）；`query_ids` 列使用的查询；
  `result_ids` 列相关结果；`answered` 至少有 1 条 include；`no_result` 无 include。
- `computed_coverage`（脚本计算）：
  - `views_total`、`unique_works`、`duplicate_views`、`results_total`、`results_included`、
    `included_unique_works`；
  - 每问题：`target_languages`、`languages_with_included_results`、`missing_languages`。
  若你在 `coverage` 里写这些数，必须与计算一致。
- 目标语言缺失：必须 `gaps` 有对应条目（`language_gap`/`no_result`/`missing_translation`/
  `missing_fulltext`/`not_imported`/`permission`/`api_error`/`other`），写清 question_id、
  language、detail、impact。
- `coverage.complete`：只有所有问题 `answered`、所有目标语言有 include 结果、无缺口/部分导入
  时才为 `true`；否则 `false`（或省略）。输入 state hints 显示 partial/not_imported 时
  不得为 true。
- `gaps` 还用于：缺失元数据、冲突元数据、无法获取全文、仅有摘要、接口失败、权限受限、未导入
  记录、未见语种、无查询结果等。
- `limits` **必须**写明：只基于输入提供的本地语料/快照；无实时/远程覆盖、无未见语种保证、不
  声称最新发表或全球新颖性；语种/版本/归并依据需人工复核；未做整篇翻译等。缺边界声明会被拒。
- 不要声称：已经检索了未提供的数据库/语种；"全球唯一/最新"；"所有译文都已找到"；"完全去重"。
- 需要外部核验（如 DOI 真实性、译者/许可）时写 `missing_fields`/gap/limits，不推测。

## 6. 计数口径（必须一致）

- 视图（views）= 输入记录数（含译文/摘要/重复）；作品（works）= 去重后的独立论文数。
- 问题答案里 include 的"结果"可以是多个视图，但 `included_unique_works` 只算涉及的 work 数；
  `unique works` 是 `version_map.works` 的总数，不是 include 的视图数。
- 重复视图：出现在 results 里（exclude + 合并依据），不进 include，也不进 unique works 新增。
- 报告/`result.json` 里写清这几个数（views_total / unique_works / results_included /
  included_unique_works / duplicate_views_merged）。
