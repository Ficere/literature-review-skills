# 输出 schema 与脚本 CLI

所有 JSON 为 UTF-8、`indent=2`；`*` 必填，`?` 可选。证据 id 形如 `R1:m1`（结果 R1 的第 1 条
match quote）。

## 1. `work/term_table.json`（你写）

```jsonc
{
  "case_id?": "（脚本会用 input_manifest 的 case_id）",
  "questions*": [
    {"question_id*": "Q1", "question?": "（留空则由 case 问题回填）", "source_language*": "pt",
     "target_languages*": ["en"], "known_item_hints?": {"title": "...", "doi": "...", "authors": "...", "year": 2022},
     "interpretation?": "known-item: ..."}
  ],
  "concepts*": [
    {
      "concept_id*": "C1", "source_term*": "inativação fotodinâmica", "source_language*": "pt",
      "aliases?": ["fotodinâmica"],
      "translations*": {
        "en": [
          {"term*": "photodynamic inactivation", "type?": "exact|near_synonym|abbreviation|transliteration|broader|narrower|literal|other",
           "provenance*": "provided_glossary|provided_parallel_text|dictionary|agent_knowledge|mt_service",
           "confidence*": "high|medium|low", "back_translation?": "...", "semantic_risk?": "low|medium|high",
           "translation_service?": "（mt_service 必填）", "translation_version?": "（mt_service 必填）",
           "note?": "出处/说明"}
        ]
      },
      "false_friends?": [
        {"term*": "inactivation photodynamic", "language?": "en", "why_not*": "word-for-word calque; ..."}
      ]
    }
  ],
  "gaps?": [
    {"question_id?": "Q2", "language*": "pt", "concept_id?": "C1", "reason*": "no reliable Portuguese term ..."}
  ],
  "notes?": "..."
}
```

脚本强制（`build_queries.py`）：

- `questions` 非空；每个 case 问题都必须被覆盖（按 id 或问题文本匹配；可从 case 回填文本/语言）；
  `source_language` 非空；`target_languages` 非空列表；target 全等于 source 会警告。
- `concepts` 非空；`source_term`/`source_language` 非空；`translations` 是 `{lang: [term objects]}`；
  每个 term 有 `provenance`（枚举）+`confidence`（枚举）+`type`（枚举，默认 exact）；
  `mt_service` 必须有 `translation_service`+`translation_version`；
  `type ∈ {literal, broader, narrower}` 或 `semantic_risk=high` 或 `confidence=low` 必须有具体
  `back_translation`（不能是 n/a/-）。
- `false_friends` 每项有 `term`+`why_not`。
- **目标语言无术语**：必须要么补译法，要么在 `gaps` 里写 `{question_id, language, reason}`
  （否则报错 "no term-table terms available for target language"）。
- 输出 `work/term_table.validated.json` + `work/queries.json`。

## 2. `work/candidates.json`（你写）

```jsonc
{
  "case_id?": "（脚本用 manifest）",
  "search_scope*": {
    "corpus?": "organizer-local snapshot ... no live coverage", "sources?": ["..."],
    "languages?": ["pt","en"], "date_range?": "...", "inclusion_criteria?": ["..."],
    "exclusion_criteria?": ["..."]
  },
  "questions*": [
    {"question_id*": "Q1", "status*": "answered|partial|no_result",
     "interpretation*": "known-item pt->en: ... (>=6 字符)", "query_ids*": ["Q1-pt","Q1-en"],
     "result_ids*": ["R1","R2"], "notes?": "..."}
  ],
  "results*": [
    {
      "result_id*": "R1", "question_id*": "Q1", "view_id*": "V1", "work_id*": "W1",
      "title*": "原文标题", "title_translation?": "（译文标题，仅检索对照）",
      "authors?": "...", "year?": 2022, "doi?": "10.xxxx/...（必须出现在输入中）", "pmid?": "...", "arxiv?": "...",
      "source*": "期刊/来源", "source_locator*": "case.json#views[0]", "url?": "https://...",
      "language_of_metadata*": "pt", "language_of_body*": "pt",
      "version*": "original|translation|abstract_only|duplicate|preprint|published|accepted_manuscript|unknown",
      "is_original?": true, "attribution*": "Original article, ...（没有写 'not stated'）",
      "match_terms*": [
        {"term*": "inativação fotodinâmica", "lang*": "pt", "where*": "title|abstract|body",
         "quote*": "（视图里的逐字引文）"}
      ],
      "relevance*": "high|medium|low（或 0-1）", "score?": 1.0, "decision*": "include|exclude|borderline",
      "rationale*": "为什么选/不选（>=8 字符）",
      "back_translation?": {"performed": true|false, "back_translation": "...", "verdict": "same_meaning|different_meaning|not_needed", "note": "..."},
      "missing_fields?": ["full_text"], "notes?": "..."
    }
  ],
  "coverage*": {"complete?": true|false, "views_total?": 6, "unique_works?": 3, "duplicate_views?": 1},
  "gaps*": [{"type*": "language_gap|no_result|missing_translation|missing_fulltext|metadata_conflict|not_imported|permission|api_error|other",
             "question_id?": "Q2", "language?": "pt", "detail*": "...", "impact?": "..."}],
  "limits*": ["Only the provided local corpus/snapshot was searched; no live coverage ..."],
  "notes?": "..."
}
```

脚本强制（`validate_results.py`）：

- `questions` 必须覆盖 `term_table.validated.questions` 的每个问题；`status` 枚举；`interpretation`
  ≥6 字符；`query_ids` 存在且非空；`result_ids` 存在且 question_id 匹配；`answered` 至少 1 条
  include；`no_result` 不能有 include。
- `results`：`result_id` 唯一；`question_id` 已知；`view_id` 在 views；`work_id` 必须等于
  version_map 的归并结果；`decision`/`relevance`/`version` 枚举；`title`/`source`/`source_locator`/
  `attribution`/`language_of_body`/`language_of_metadata` 非空；`rationale` ≥8 字符。
- 标识符防伪造：`doi`/`pmid`/`arxiv` 若给，必须原样出现在输入（大小写/前缀不敏感）。
- 版本一致性：声明的 `version` 与结果 `version` 必须一致（转许 translation→abstract_only/
  duplicate、abstract_only→duplicate）；显式 duplicate 必须 `version=duplicate` 且
  `decision=exclude` 且 rationale 提到 duplicate/merge；abstract-only 视图必须
  `version=abstract_only`；translation 视图必须 `translation`/`abstract_only`/`duplicate`；
  `language_of_body`/`language_of_metadata` 与声明一致。
- 证据：`match_terms` 每条的 `quote` 必须在视图文档里逐字定位（允许省略号分段）；include 必须
  至少 1 条解析成功；解析失败/无索引文档 → 报错。证据登记为 `R#:m#`（写 `evidence.json`）。
- 风险术语回译：include 结果命中低/中置信度或语义风险高/broader/narrower/literal 的译法时，
  必须有 `back_translation.performed=true` + `back_translation` 文本 + `verdict` + `note`；
  `verdict=different_meaning` 不能 include；`verdict=different_meaning` 且 include 直接报错。
- 覆盖：每个问题的每个目标语言无 include 结果 → 必须有 gap 解释（按 question_id+language 匹配）；
  空答案必须有 gap；`coverage.views_total/unique_works/duplicate_views` 若给必须等于计算值；
  `coverage.complete=true` 要求所有问题 answered、所有目标语言覆盖，且输入 state hints 无 partial；
  `limits` 非空且必须包含边界词（local/snapshot/provided/no live/离线/本地/仅… 等）。
- 输出 `work/candidates.validated.json` + `work/evidence.json`。

## 3. 最终输出（`/app/output`）

### `term_table.json`（脚本生成）
你写的 validated 内容 + `case_id`/`generated_at`。

### `queries.json`
`questions[]`、`queries[]`（query_id=问题id-语种；language、query、terms、excluded_false_friends、
source_language、provenance、strategy、known_item_hints）、`missing_language_queries`、`gaps`、
`note`。

### `version_map.json`
`works[]`（work_id、views、canonical_view、basis、confidence、languages、versions、titles、dois、
included_result_ids、returned、counted_once）、`possible_links`、`counts`（views/works/
multi_view_works/duplicate_views/unique_works/views_in_multi_view_works）、`counting_rule`、
`selected_works`、`case_id`。

### `candidates.json`
`case_id`、`skill`、`search_scope`、`questions`、`results`（含 `match_terms` + `evidence_id`、
`risk_terms`、`back_translation`）、`coverage`、`computed_coverage`、`gaps`、`limits`、`summary`
（views_total/unique_works/results_total/results_included/included_unique_works/duplicate_views_merged/
questions/missing_target_languages/gaps/backtranslation_performed/backtranslation_different_meaning）、
`sources`。

### `backtranslation_checks.json`
`items[]`（result_id、question_id、view_id、decision、risk_terms、risk_detail、performed、
back_translation、verdict、note）、counts（results_checked/performed/same_meaning/different_meaning/
not_required）、rule。

### `evidence.json`
`items[]`：`evidence_id`（R#:m#）、result_id、view_id、doc_id、term、quote、status、locator
（doc/block_id/page/section/char_start/char_end）、spans；`counts`。

### `search_report.md`
章节：标题/范围/状态摘要；1 研究问题与答案摘要；2 术语表（含假朋友与回译）；3 逐语言查询式；
4 语种、版本与去重归并；5 候选结果、命中证据与回译复核；6 回译/误译复核记录；7 缺口、覆盖与
限制；8 方法、语种判断与免责。

### `result.json`

```jsonc
{
  "case_id": "…", "status": "ok|partial|failed",
  "skill": "cross-lingual-literature-search", "skill_version": "1.0.0",
  "output_files": {"<contract field>": "相对路径"},
  "<contract field>": "相对路径",
  "summary": {"views_total": 6, "unique_works": 3, "results_total": 7, "results_included": 5,
              "included_unique_works": 3, "duplicate_views_merged": 1, "questions": {},
              "missing_target_languages": {}, "gaps": 0, "backtranslation_performed": 1, ...},
  "sources": [{"id": "D1", "path": "case.json#$.views[0]", "sha256": "…"}],
  "uncertainty": ["limits…", "gap[...]: ..."],
  "change_records": [{"at": "…", "change": "initial assembly", "reason": "…"}],
  "run": {"generated_at": "…", "python": "…", "scripts": ["…"]}
}
```

保留键：`case_id`、`status`、`sources`、`uncertainty`、`change_records`、`run`、`output_files`、
`summary`、`report_path`。契约字段名→文件：term/glossary/translat → `term_table.json`；quer →
`queries.json`；version/dedup/dedupe/work → `version_map.json`；backtrans/mis → 
`backtranslation_checks.json`；evidence → `evidence.json`；candidate/result/answer → `candidates.json`；
report/md → `search_report.md`；都不匹配则写 JSON 汇总槽；契约提示了 `.json/.md` 文件名则按提示
写入。

## 4. 脚本职责与 CLI

| 脚本 | 作用 | 命令 |
|---|---|---|
| `probe_env.py` | 环境/提取路线探测 | `--work W [--input I]` |
| `discover_input.py` | case_id、output_contract、文件、状态提示 | `--input I --work W` |
| `extract_docs.py` | 文件 + case/JSON 记录 → 可引用语料 + facts/tables/records | `--input I --work W` |
| `build_views.py` | 记录+文档 → views（声明/推断语种、版本线索、attribution） | `--work W` |
| `version_map.py` | DOI/显式字段/同语种标题/文本哈希 → works 归并 + counts + possible_links | `--work W` |
| `build_queries.py` | 校验 term_table → 逐语种查询（含缺失语言声明） | `--work W` |
| `corpus_search.py` | 在 views 上本地检索（启发式分数、命中术语/quote、known-item 线索） | `--work W [--top N]` |
| `validate_results.py` | 候选/证据/版本/覆盖/回译/边界门禁，写 evidence.json | `--work W --input I` |
| `assemble_outputs.py` | 组装 7 个输出 + `result.json` | `--input I --work W --output O` |
| `validate_outputs.py` | 独立最终门禁（文本-only、契约、术语表/查询/归并/证据/报告齐项） | `--input I --work W --output O` |
| `selfcheck.py` | 合成案例端到端 + 17 个负例 | `--work W` |
| `xling_lib.py` / `sourcelib.py` | 分词/重音容忍/语言检测/问题提取；文本抽取/规范化/定位 | 被 import |
