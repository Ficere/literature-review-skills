# 输出 schema 与字段说明

所有 JSON 使用 UTF-8、`indent=2`。`*` 表示必填；`?` 可选。证据 id（`E01`）在文档内唯一，
脚本登记为 `D#:E01`；候选证据为 `cand:C1`。

## 1. `work/appraisal.json`（你写）

```jsonc
{
  "case_id*": "输入 case_id（与 input_manifest 一致）",
  "research_question*": "研究问题（一句话；来自输入/task.md）",
  "documents*": [
    {
      "doc*": "D1",                    // 来自 materials.json 的 D#
      "label?": "short name",
      "title?": "文献标题（原文）",
      "study_type*": "rct|cohort|case_control|cross_sectional|diagnostic|systematic_review|meta_analysis|qualitative|preclinical|case_report|modeling|other|unclear",
      "scope*": "full_text|partial_text|abstract_only|unknown",
      "evidence*": [
        {"id*": "E01", "quote*": "原文逐字引文", "note?": "位置/说明"},
        {"id*": "E02", "not_reported": true, "search_terms*": ["power calculation", "sample size calculation"], "note?": "..."}
      ],
      "domains*": {
        "design_conduct*":      {"judgment*": "some_concerns", "evidence*": ["E01"], "rationale*": "依据/取值理由"},
        "sample_sampling*":     {"judgment*": "...", "evidence*": ["..."], "rationale*": "..."},
        "measurement_outcomes*":{"judgment*": "...", "evidence*": ["..."], "rationale*": "..."},
        "statistical_reporting*":{"judgment*": "...", "evidence*": ["..."], "rationale*": "..."}
      },
      "type_checkpoints*": [
        {"id*": "RCT-1", "name*": "random sequence generation", "judgment*": "low_concern", "evidence*": ["E03"], "rationale*": "..."}
      ],
      "reporting*": [
        {"item*": "CONSORT randomization", "status*": "reported|not_reported|unclear|not_applicable", "evidence*": ["E03"], "note?": "..."}
      ],
      "notes?": "备注",
      "limitations?": ["该篇的局限（缺页/仅有摘要/无法核验等）"]
    }
  ],
  "limitations?": ["整次评价的局限"],
  "notes?": "..."
}
```

- `judgment` 枚举：`low_concern`、`some_concerns`、`high_concern`、`unclear`、`not_applicable`。
- `evidence` 引用本文件 `evidence[]` 的**本地 id**（不要写 `D1:E01`）。
- `research_question` 应与 `retrieval_trace.research_question` 一致（不一致会警告）。
- 建议：每篇 `evidence` 覆盖所有被引用的本地 id；`reporting` 列出输入要求核查的条目。

## 2. `work/retrieval_trace.json`（你写）

```jsonc
{
  "case_id?": "（脚本会补）",
  "research_question*": "研究问题（≥8 字符）",
  "scope*": {
    "sources": ["Crossref (organizer-local snapshot)", "Europe PMC"],
    "languages": ["en", "zh"],
    "date_range": "2015-2025",
    "inclusion_criteria": ["..."],
    "exclusion_criteria": ["..."]
  },
  "queries*": [
    {"id?": "Q1", "source*": "Crossref", "query*": "检索式/关键词", "filters?": {"...": "..."},
     "provenance*": "来自哪个输入响应/本地快照/查询日志（不可声称实时）",
     "executed?": true, "n_results?": 2, "result_ids?": ["C1"], "error?": "若失败写清"}
  ],
  "iterations?": [
    {"round": 1, "action": "追加检索/去重/核验", "outcome": "结果", "next": "下一步"}
  ],
  "candidates*": [
    {"candidate_id*": "C1", "title*": "标题（缺失则 missing_fields 含 title）",
     "authors?": "…", "year?": 2023, "doi?": "10.xxx/…（必须出现在输入中）", "pmid?": "…",
     "language*": "en", "version*": "original|translation|abstract_only|duplicate|preprint|published|accepted_manuscript|unknown",
     "source*": "Crossref|Europe PMC|publisher|manual…", "source_locator*": "输入文件/响应/路径/URL",
     "decision*": "include|exclude|borderline", "relevance*": "high|medium|low 或 0-1",
     "rationale*": "相关性/筛选依据（≥8 字符）", "doc?": "D1（若已索引）",
     "evidence?": ["D1:E01"], "quote?": "可选：候选相关的原文引文（脚本会定位登记）",
     "missing_fields?": ["pmid", "title"], "notes?": "…"}
  ],
  "duplicates*": [
    {"work_id*": "W1", "views*": ["C1", "C3"], "canonical?": "C1", "basis*": "相同 DOI/标题/显式 duplicate 字段"}
  ],
  "coverage*": {
    "claimed_sources": ["Crossref", "Europe PMC"],
    "completed_sources": ["Crossref"],
    "not_completed_sources": ["Europe PMC (partial)"],
    "claimed_languages": ["en"],
    "complete": false
  },
  "gaps*": [
    {"type*": "not_imported|missing_metadata|missing_fulltext|no_result|api_error|permission|conflict|language_gap|other",
     "detail*": "说明（≥可读文本）", "impact?": "对结论的影响", "ref?": "相关文件/字段"}
  ],
  "limits*": ["不能声明实时/全量覆盖；写清只覆盖了什么、缺什么、哪些判断受限"]
}
```

脚本强制规则（`trace_rules.py`）：

- `research_question` 非空（≥8 字符）；`scope` 非空；`queries` 非空且每条有查询文本、来源、
  provenance；`executed=false` 需写 error/status/note。
- 每个候选有 `source`、`source_locator`、`language`、`version`、`decision`、`relevance`、
  `rationale`（≥8 字符）；空标题必须声明在 `missing_fields`；唯一 `candidate_id`。
- 候选的 DOI/PMID 等标识若给，必须**原样出现在输入**（大小写/前缀不敏感），否则判为伪造。
- `duplicates` 每组 ≥2 个候选 id、basis 非空、canonical 属于该组、候选不能跨组重复。
- `candidates` 为空时 `gaps` 必须解释原因；每个 gap 有 type+detail；`limits` 非空列表。
- `coverage` 对象；claimed_sources 必须在 completed/not_completed/gaps 中交代；
  若输入 `state_hints` 显示部分导入/未完成，则 `coverage.complete` 不能为 true，且
  `limits`/`gaps`/`coverage` 必须出现 partial/incomplete/部分/未完成/not_imported 等字样。
- 候选 `evidence[]` 里的每个 id 必须在证据登记表中；`doc` 必须在 `source_index` 中。

## 3. `work/review_log.json`（你写）

```jsonc
{
  "case_id?": "（脚本会补）",
  "review_status*": "not_human_reviewed|single_reviewer_check|human_reviewed",
  "reviewer?": "复核人/方式（无独立复核如实写）",
  "entries*": [
    {"entry_id?": "RL1", "target*": "D1:design_conduct 或 F/判断对象", "recorded_judgment*": "记录的原判断",
     "disagreement?": true, "adjudication?": "有分歧必填：裁决规则与结论",
     "reviewer?": "…", "at?": "ISO 时间", "note?": "…"}
  ],
  "open_disagreements*": ["尚未裁决的分歧（写清双方理由与待定条件）"],
  "rule_updates*": [
    {"change*": "判据/量表/阈值如何改", "reason*": "依据", "status*": "proposed|adopted|rejected", "evidence?": "…"}
  ],
  "limitations*": ["复核局限；not_human_reviewed 时必写"]
}
```

- `single_reviewer_check` / `human_reviewed` 必须有 `entries`；`human_reviewed` 建议 ≥2 条。
- 有 `disagreement` 的条目必须有 `adjudication`。

## 4. 最终输出（`/app/output`）

### `quality_appraisal.json`（脚本生成）
`case_id`、`research_question`、`rubric_version`、`summary`（n_documents、overall_risk_counts、
scope_counts、study_type_counts、confidence_counts、synthesis_eligible、evidence_counts、
warnings、errors、input_state_hints、limitations）、`documents[]`（含 `domains`、
`type_checkpoints`、`reporting`、`grade`、`notes`、`limitations`）、`evidence_counts`、
`limitations`、`sources[]`（id/path/role/chars/sha256/duplicate_of）、`method`。

### `evidence.json`（脚本生成）
`items[]`：`evidence_id`、`source`、`kind`（quote/absence）、`doc_id`、`quote` 或
`search_terms`+`matched_terms`、`status`、`locator`（doc/block_id/page/section/char_start/
char_end；多 span 时 all_blocks/span_count）、`spans[]`、`note`、`local_id`、`candidates?`；
`counts` 各状态计数。

### `retrieval_trace.json`（脚本生成）
你的内容 + `case_id`、`evidence_refs`；`duplicates` 与 `dedup` 统一（如只写 `dedup` 会映射
为 `duplicates`）。

### `review_log.json`（脚本生成）
你的内容 + `case_id`、`generated_at`。

### `appraisal_report.md`（脚本生成）
含：总览表（每篇研究类型/范围/总体风险/可信度/覆盖/报告完整性/可纳入）、分级规则说明、
检索范围/查询表/迭代/候选表/重复组/缺口/覆盖/限制、逐篇四类维度表+类型检查点表+报告条目表+
证据定位（引文+block/page/section）、复核记录、方法/输入状态/局限。

### `result.json`（脚本生成）

```jsonc
{
  "case_id": "…",
  "status": "ok|partial|failed",
  "skill": "literature-quality-appraisal",
  "skill_version": "1.0.0",
  "output_files": {"<contract field>": "相对路径"},
  "<contract field>": "相对路径",          // output_contract 每个字段（除非与保留键冲突）
  "summary": {"n_documents": 2, "overall_risk_counts": {}, "candidate_count": 3, "gaps": 2},
  "sources": [{"id": "D1", "path": "…", "sha256": "…"}],
  "uncertainty": ["…"],
  "change_records": [{"at": "…", "change": "initial assembly", "reason": "…"}],
  "run": {"generated_at": "…", "python": "…", "scripts": ["…"]}
}
```

保留键（不与 contract 字段重名）：`case_id`、`status`、`sources`、`uncertainty`、
`change_records`、`run`、`output_files`、`summary`、`report_path`。若 contract 字段名
（如 `summary`）与保留键冲突，该字段会出现在 `output_files` 中。
`output_contract` 字段→文件名规则：提示了 `.json/.md` 文件名就用它（文件内容为对应产物）；
否则按字段名匹配（含 quality/appraisal/evaluat → `quality_appraisal.json`；evidence →
`evidence.json`；retriev/search/candidate/quer → `retrieval_trace.json`；review/log →
`review_log.json`；report/md → `appraisal_report.md`）；都不匹配则写一个 JSON 汇总槽并在
`output_files` 映射。`result`/`result_json` 字段映射到 `result.json` 自身。

## 5. 脚本职责与 CLI

| 脚本 | 作用 | 命令 |
|---|---|---|
| `probe_env.py` | 环境/PDF 路径探测 | `--work W [--input I]` |
| `discover_input.py` | case_id、output_contract、文件、状态提示 | `--input I --work W` |
| `extract_docs.py` | 材料→`[D# b#### p# §sec]` 可引用语料 + facts/tables/records | `--input I --work W [--max-chars N]` |
| `locate_evidence.py` | 独立解析 quotes/appraisal/findings 中的证据 | `--work W [--out F]` |
| `grade_appraisal.py` | 证据校验 + 维度/等级规则 | `--work W` |
| `assemble_outputs.py` | 检索轨迹/复核校验 + 组装全部输出 | `--input I --work W --output O` |
| `validate_outputs.py` | 输出独立门禁（文本-only、契约、重算、再定位） | `--input I --work W --output O` |
| `selfcheck.py` | 合成示例端到端 + 负例 | `--work W` |
| `sourcelib.py` / `trace_rules.py` | 文本抽取/规范化/定位、检索轨迹规则库 | 被 import |
