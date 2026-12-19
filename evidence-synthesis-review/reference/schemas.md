# 数据契约与写法

所有 JSON 用 UTF-8；字段名固定，未知字段会被忽略但不建议添加。

## 1. protocol.json

```json
{
  "research_question": "一句话研究问题（与 case/task 对齐）",
  "scope": {"population": "...", "timeframe": "any", "languages": ["English"], "source_types": ["RCT", "cohort"]},
  "screening": {
    "inclusion_criteria": [{"id": "I1", "criterion": "..."}, {"id": "I2", "criterion": "..."}],
    "exclusion_criteria": [{"id": "E1", "criterion": "..."}],
    "decision_rule": "I1 且 I2 且无排除项 → include；缺关键信息 → unclear"
  },
  "search_strategy": {
    "sources": ["/input 下全部材料"],
    "queries": ["关键词/主题"],
    "screening_stages": ["title/abstract", "full text", "data extraction"]
  },
  "evidence_fields": ["study_type", "population", "intervention_or_exposure", "comparator", "outcome", "key_result", "limitations"],
  "limitations": ["仅基于给定材料"]
}
```

校验要求：问题 ≥8 字；scope 至少一个维度；纳入/排除标准各 ≥1 条且每条含 `criterion`；
`decision_rule` 非空；`search_strategy` 至少给出来源/查询/阶段之一；`evidence_fields` ≥3。

## 2. evidence.json

```json
{
  "records": [{
    "record_id": "R01",
    "source_id": "S01",
    "citation": "Smith 2023 trial",
    "study_type": "RCT",
    "population": "120 adults",
    "intervention_or_exposure": "intervention X",
    "comparator": "placebo",
    "outcome": "biomarker Y at week 12",
    "key_result": "18.5% reduction (p=0.02)",
    "limitations": "single-centre, 12 weeks",
    "screening": {"decision": "include", "criterion_ids": ["I1", "I2"], "reason": "...",
                  "block_id": "S01.B001", "quote": "逐字引文"}
  }],
  "screening_log": [{"source_id": "S04", "decision": "unclear", "reason": "...", "block_id": "S04.B001", "quote": "..."}]
}
```

- `decision` ∈ include/exclude/unclear；每条 record 必须有 `reason` 与可核验的 `block_id`+`quote`。
- `criterion_ids` 必须来自 protocol 的标准 id（给出 id 时校验）。
- 每个 `role=material` 的来源必须出现在 records 或 screening_log 中。
- 证据字段至少填 2 个；缺的留空/`not reported`。

## 3. claims.json

```json
{
  "claims": [
    {"claim_id": "C1", "type": "fact", "confidence": "high",
     "statement": "干预 X 使 Y 在 12 周时相对安慰剂下降 18.5%。",
     "support": [{"source_id": "S01", "block_id": "S01.B001", "quote": "逐字引文"}]},
    {"claim_id": "C2", "type": "inference", "confidence": "low",
     "statement": "短期试验效应量大于观察性队列，方向一致。",
     "premises": ["C1"], "reasoning": "设计差异导致效应量可比性有限…", "support": []},
    {"claim_id": "C3", "type": "unknown", "confidence": "low",
     "statement": "24 周之后是否持续下降无法确定。", "why_unknown": "最长随访 24 周。"},
    {"claim_id": "C4", "type": "fact", "confidence": "high",
     "statement": "共纳入 2 项研究。",
     "support": [], "derived": [{"value": "2", "formula": "count(records where screening.decision==include)"}]}
  ],
  "conflicts": [{"id": "CF1", "statement": "...", "resolution": "...", "support": [...]}],
  "gaps": [{"id": "G1", "statement": "..."}],
  "uncertainty": [{"id": "U1", "kind": "conflict|bias|gap|missing", "item": "...", "handling": "..."}],
  "limitations": ["..."],
  "conclusion": "可选：有边界的一段结论"
}
```

规则：
- `fact`：至少 1 条可核验 support，或 `derived`（`value`+可核对 `formula`）。
- `inference`：至少 1 个 premise（claim_id 或证据对象）+ 非空 `reasoning`（≥6 字）。
- `unknown`：非空 `why_unknown`；不要求 support。
- 数字：statement 中每个数字必须出现在 support 引用的原文块，或等于某个 `derived.value`；
  `formula` 中的数字也要在引用块出现，或使用 `count(...)/n_records(...)` 这类可核对计数。
- `conflicts` 每项需 `statement`+`resolution`；`gaps` 每项需 `statement`；
  `uncertainty` 至少 1 项，每项 `item/description` + `handling`（缺失会 warn）。
- 没有冲突/空白时保留空列表，并在 `uncertainty` 写一条 `none identified` 说明依据。

## 4. 综述（review.md）结构

1. 标题 + case/status/时间/规模/校验 元信息
2. 研究问题与范围
3. 检索与纳排规则（prospective protocol）
4. 证据矩阵摘要（表：record/来源/引用/设计/关键结果/决策/定位）
5. 综合发现（逐条 claim，标 `材料事实/合理推断/无法确定`，带 `[S01.B003]`；推断写 warrant）
6. 冲突、证据空白与不确定性（+ handling）
7. 结论与边界（只写证据支持的；不外推）
8. 来源清单（source_id、路径、sha256 前缀、块数）
9. 可复现与校验说明

## 5. result.json

必含：`case_id`、`status`（ok/partial）、`research_question`、`summary`、`outputs`
（契约字段→文件名）、`claims`、`conflicts`、`gaps`、`uncertainty`、`evidence_matrix`、
`protocol`、`sources`、`verification`、`limitations`、`changes`、`run`，以及
`output_contract` 的**每个字段**（值为相对文件名）。`files` 列出全部交付文件。
