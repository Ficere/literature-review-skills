# 输出 schema 与脚本 CLI

所有 JSON 为 UTF-8、`indent=2`；`*` 必填，`?` 可选。证据 id：`F##:loc`（位置引文）、
`F##:s#`（支持证据/缺项）。

## 1. `work/findings.json`（你写）

```jsonc
{
  "case_id?": "（脚本会用 input_manifest 的 case_id）",
  "scope*": "审了什么/哪些文档/面/限制（非空）",
  "facets*": [
    {"id*": "academic_integrity", "label?": "学术诚信",
     "status*": "checked_with_findings|checked_no_issue|partially_checked|not_checked|not_applicable",
     "finding_ids*": ["F04"], "notes": "查了什么/为什么部分"}
  ],
  "findings*": [
    {
      "id*": "F01", "facet*": "citation|ethics|privacy_data|copyright|academic_integrity|submission|facts|statistics|methods|other",
      "type*": "factual_error|norm_violation|evidence_insufficient|suggestion|pending_review",
      "severity*": "critical|major|minor|info",
      "title*": "一句话问题（≤240 字符）",
      "location*": {"doc*": "D1", "section?": "Methods", "quote?": "稿件逐字引文"},
      "supporting_evidence?": [
        {"id?": "E1", "quote?": "另一处逐字引文", "note?": "..."},
        {"id?": "E2", "not_reported": true, "search_terms*": ["...", "..."], "note?": "..."}
      ],
      "basis*": {"kind*": "input_guideline|manuscript_internal|general_norm|external_unverified",
                 "ref*": "JG-ETH-1 / NORM-COI-01 / Abstract vs Methods",
                 "source?": "case.json#journal_guidelines.requirements[0]（input_guideline 必填）",
                 "explanation*": "依据说明（为什么这算问题/要求原文含义）"},
      "why*": "为什么是问题/影响（≥12 字符）",
      "revision*": "具体可执行修改建议（≥12 字符，不能只写'建议进一步检查完善'）",
      "verification*": "verified|needs_external_check|unverifiable",
      "confidence?": "high|medium|low",
      "rule_candidate_id?": "RC-001（由规则候选转成 finding 时必填）",
      "related_finding_ids?": ["F02"]
    }
  ],
  "checklist*": [
    {"id?": "CHK-01", "facet*": "ethics", "item*": "伦理批准声明", "result*": "issue|no_issue|unverifiable|not_applicable|not_checked",
     "finding_ids?": ["F02"], "note?": "必须写查了什么/为什么不可核验"}
  ],
  "pending_review*": [
    {"id?": "P1", "facet*": "copyright", "reason*": "...", "needed*": "...",
     "finding_id?": "F13", "rule_candidate_id?": "RC-014"}
  ],
  "not_checked*": [
    {"facet*": "copyright", "item*": "Figure 1 是否第三方素材", "reason*": "...", "rule_candidate_id?": "RC-014"}
  ],
  "rule_dispositions*": [
    {"candidate_id*": "RC-001", "disposition*": "finding|no_issue|unverifiable|not_applicable|not_checked",
     "finding_id?": "F02", "reason?": "非 finding 处置必填理由"}
  ],
  "limits*": ["离线无法核验 DOI/查重/图像；仅依据提供的材料"]
}
```

要点（脚本强制）：

- **证据**：`location.quote` 必须逐字可定位；缺项类在 `supporting_evidence` 用
  `not_reported`+`search_terms`（至少 2 个具体词/短语，全文命中即失败）。每个 finding 至少
  有一个位置引文或已核验缺项；两者都没有会报错。
- **factual_error**：`verified` + (`manuscript_internal` 且可用逐字引文 ≥2 条，或 `input_guideline`)。
- **norm_violation**：`verified`；依据为 `general_norm`（必须在规范库）/`input_guideline`/
  `manuscript_internal`；`external_unverified` 不行。
- **evidence_insufficient**：`verified`。
- **pending_review**：`needs_external_check|unverifiable`；并须有 `pending_review[]` 条目
  （`finding_id` 指向它）。
- **suggestion**：核验状态不限；`external_unverified` 只允许 pending_review/suggestion。
- **critical**：`verified` + 依据为 `manuscript_internal`/`input_guideline`。
- **学术不端措辞**（造假/抄袭/伪造/misconduct/fabricat/plagiar…）：只能 `pending_review` +
  非 verified；否则拒绝。
- **revision**：不能只有"建议/请/进一步/检查/完善/核实"等空话（脚本去掉这些词后剩余 <6 字符即拒）。
- **facets**：六标准面 `academic_integrity`、`citation`、`privacy_data`、`copyright`、`ethics`、
  `submission` 必须有；输入的 `review_facets`（如 `academic_integrity` 等或自定义名）必须被覆盖；
  `checked_with_findings` 要挂 finding_ids；`checked_no_issue` 不挂；`not_applicable` 写 notes；
  `partially_checked`/`not_checked` 要在 `not_checked[]` 有对应 facet 条目。
- **checklist**：非空；每个标准面至少一项；`issue` 必须挂 finding_ids；`no_issue`/`unverifiable`/
  `not_applicable` 不应挂 finding（建议放 pending）；`unverifiable`/`not_checked` 必须写 note。
- **pending_review**：所有 `verification != verified` 的 finding 必须有 `finding_id` 条目；
  每个条目 `reason`+`needed` 非空；`rule_dispositions` 的 `unverifiable` 需 `rule_candidate_id`
  条目。
- **rule_dispositions**：必须覆盖 `rule_candidates.json` 的全部 `RC-*`；`finding` 需存在的
  `finding_id` 且该 finding 的 `rule_candidate_id` 等于该候选；`not_checked` 需在 `not_checked[]`
  有 `rule_candidate_id` 条目；`no_issue`/`not_applicable` 需理由（≥4 字符）。
- **limits**：非空列表。

## 2. 最终输出（`/app/output`）

### `findings.json`（脚本生成）
`case_id`、`skill`、`skill_version`、`scope`、`outcome`（`verdict`: issues_found/passed_with_limits/
passed、issue_count、issues_by_severity/type/facet、pending_review_ids、not_checked_count、
facets_with_issues/clear/partial）、`facets`、`findings`（规范化：含 evidence_ids /
quote_evidence_count / absence_evidence_count / rule_candidate_id）、`checklist`、
`pending_review`、`not_checked`、`rule_dispositions`、`rule_candidate_counts`、`basis_sources`、
`limits`、`summary`、`sources`。

### `checklist.json`
`case_id`、`status`、`facets`、`checklist`、`pending_review`、`not_checked`、
`rule_candidate_counts`、`rule_dispositions`、`summary`。

### `evidence.json`
`items[]`：`evidence_id`、`finding_id`、`source`、`kind`（quote/absence）、`doc_id`、`quote` 或
`search_terms`+`matched_terms`、`status`、`locator`（doc/block_id/page/section/char_start/
char_end）或 `verified_absence`、`note`、`local_id`；`counts`。

### `boundaries.json`
`case_id`、`scope`、`basis_sources`（id/kind/title/text/source/used_by）、`pending_review`、
`not_checked`、`limits`、`verification_policy`、`disclaimer`。

### `audit_report.md`
章节：标题/范围/状态摘要；1 审查覆盖与结果状态；2 问题清单（位置—类型—严重度—建议）；
3 问题详情（每条：位置/原文/证据定位/依据/why/修改建议/来源候选）；4 检查清单；
5 待复核项；6 未检查项与适用范围（含 limits）；7 规则候选处置；8 方法、依据来源与边界。

### `result.json`

```jsonc
{
  "case_id": "…", "status": "ok|partial|failed",
  "skill": "academic-compliance-audit", "skill_version": "1.0.0",
  "output_files": {"<contract field>": "相对路径"},
  "<contract field>": "相对路径",
  "summary": {"n_findings": 14, "by_severity": {}, "by_type": {}, "by_facet": {},
              "n_pending": 2, "n_not_checked": 1, "n_rule_candidates": 16,
              "facets": {}, "verdict": "issues_found"},
  "sources": [{"id": "D1", "path": "manuscript.md", "sha256": "…"}],
  "uncertainty": ["limits…", "pending review: P1 …"],
  "change_records": [{"at": "…", "change": "initial assembly", "reason": "…"}],
  "run": {"generated_at": "…", "python": "…", "scripts": ["…"]}
}
```

保留键（不与 contract 字段重名）：`case_id`、`status`、`sources`、`uncertainty`、
`change_records`、`run`、`output_files`、`summary`、`report_path`。契约字段名→文件：
findings/issue → `findings.json`；checklist/coverage/facet → `checklist.json`；evidence →
`evidence.json`；boundaries/basis/pending/limit → `boundaries.json`；report/markdown →
`audit_report.md`；都不匹配则写 JSON 汇总槽；若契约提示了 `.json/.md` 文件名则按提示写入。

## 3. 脚本职责与 CLI

| 脚本 | 作用 | 命令 |
|---|---|---|
| `probe_env.py` | 环境/提取路线探测 | `--work W [--input I]` |
| `discover_input.py` | case_id、output_contract、文件、状态提示 | `--input I --work W` |
| `extract_docs.py` | 材料/内嵌文本 → 可引用语料 + facts/tables/records | `--input I --work W` |
| `rule_checks.py` | 确定性规则候选（引文/缺项/数字/图表/PII/重复/过度表述） | `--work W [--docs D1,D2]` |
| `locate_evidence.py` | 单独解析 quotes/findings 引文（可选） | `--work W` |
| `validate_findings.py` | findings 门禁 + 证据落地 + 规范库/候选处置/边界校验 | `--work W --input I` |
| `assemble_outputs.py` | 组装 `findings.json`/`checklist.json`/`evidence.json`/`boundaries.json`/`audit_report.md`/`result.json` | `--input I --work W --output O` |
| `validate_outputs.py` | 独立最终门禁（文本-only、契约、重判、再定位、候选覆盖、报告齐项） | `--input I --work W --output O` |
| `selfcheck.py` | 合成示例端到端 + 13 个负例 | `--work W` |
| `sourcelib.py` | 文本抽取/规范化/定位/缺项核验库 | 被 import |
| `reference/norm_catalogue.json` | 通用规范库（`general_norm` 唯一允许的 ref 来源） | 被 validate/assemble 读取 |
