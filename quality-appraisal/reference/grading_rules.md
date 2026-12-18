# 分级规则（确定性、可复算）

等级不是模型直接给的：`grade_appraisal.py` 读取你写的维度判断与证据，按下列规则计算总体风险、
可信度、证据覆盖、报告完整性、可纳入综合标记，写入 `appraisal.graded.json`。`assemble_outputs.py`
原样带入 `quality_appraisal.json`；`validate_outputs.py` 会按同一规则重算并比对，手改会被拒绝。

## 1. 输入

每篇文献（`appraisal.json.documents[]`）：

- `scope`：`full_text`｜`partial_text`｜`abstract_only`｜`unknown`
- `domains`：四个核心维度 `design_conduct`、`sample_sampling`、`measurement_outcomes`、
  `statistical_reporting`，每个 `{judgment, rationale, evidence[]}`
- `type_checkpoints[]`：`{id, name, judgment, rationale, evidence[]}`（可为空）
- `reporting[]`：`{item, status, evidence[], note}`（可为空）
- 证据必须是已解析的逐字引文或确认未报告项，规则见 `reference/evidence_contract.md`。

## 2. 总体风险 `overall_risk`

把四类核心维度与所有类型检查点的判断合在一起：

1. 任一为 `high_concern` → **`high_concern`**；
2. 否则任一为 `some_concerns` → **`some_concerns`**；
3. 否则任一为 `unclear`，或四类核心维度全部 `not_applicable` → **`unclear`**；
4. 否则（所有适用判断都是 `low_concern`/`not_applicable`）→ **`low_concern`**。

范围修正（在 1–4 之后执行）：

- `scope=abstract_only`：若结果为 `low_concern` → 改为 **`unclear`**（摘要不足以确认执行质量，
  不能给低风险）。其他等级不变（摘要中明确可见的严重问题可以保留 some/high）。
- `scope=unknown`：强制 **`unclear`**（不看维度判断）。

`threshold_rule` 字段记录实际执行的规则文本；`high_risk_drivers`、`some_concern_drivers`、
`unclear_drivers` 列出驱动项（`core:<维度>` / `checkpoint:<id>`），报告逐篇显示。

### 为什么这样定阈值

- 任何 `high_concern` 都代表足以实质影响结论可信度的缺陷，不能因为其他维度好就被平均掉。
- 多个 `some_concerns` 不会自动升级为 high：它们仍属于"有担忧但可解读"；是否 high 由具体
  维度是否达到严重缺陷决定（避免机械累加分数）。
- `unclear` 表示证据不足，既不是"没问题"也不是"有问题"；不能把"没报告"当 low，也不能把
  "没报告"当 high。摘要-only 的 low 是典型误判，故禁止。

## 3. 可信度 `confidence`

衡量**这次评价**的证据充分程度：

| scope | 条件 | confidence |
|---|---|---|
| `full_text` | 四类核心维度都有逐字引文 | `high` |
| `full_text` | 2–3 类核心维度有逐字引文 | `medium` |
| `full_text` | <2 类核心维度有逐字引文 | `low` |
| `partial_text` | ≥2 类核心维度有逐字引文 | `medium` |
| `partial_text` | <2 类 | `low` |
| `abstract_only` / `unknown` | 任意 | `low` |

注意：`unclear` 判断若引用了可命中的引文（如摘要里的研究类型描述），该维度仍算"有引文"；
`confidence` 衡量证据可得性，不直接等于总体风险。

## 4. 证据覆盖 `evidence_coverage`

- 适用核心维度 = 四类核心中判断不是 `not_applicable` 的维度。
- 其中"有可用证据" = 至少有一条可解析的逐字引文 **或** 经确认的未报告项。
- `evidence_coverage = 有可用证据的适用核心维度数 / 适用核心维度数`（0–1，三位小数）。
- 核心维度全部 `not_applicable` 时为 0.0。

## 5. 报告完整性 `reporting_completeness`

- 只统计 `status` 为 `reported`、`not_reported`、`unclear` 的条目（`not_applicable` 排除）。
- `reporting_completeness = count(reported) / count(rated)`（0–1，三位小数）。
- 没有 `reporting[]` 条目时为 `null`（报告中留空）。
- 该比例只说明报告条目覆盖，不代表质量高低；请结合 `reporting[]` 明细解读。

## 6. 可纳入综合 `synthesis_eligible`

`true` 当且仅当：`scope` ∈ {`full_text`, `partial_text`} 且 `overall_risk` ∈
{`low_concern`, `some_concerns`}。`high_concern`、`unclear`、`abstract_only`、`unknown` 均
为 `false`。这只是本量表的机械标记，最终是否纳入系统综述还要看研究问题/效应量可比性。

## 7. 算例

### 例 A：全文 RCT（用于本地自检的合成示例 D1）

- 四类核心维度均 `some_concerns`（便利抽样/无样本量依据；评估者未盲；完整病例分析/未校正
  多重比较；随机化与分配隐藏有报告）。
- 类型检查点：随机序列 low、分配隐藏 low、盲法 some、样本量依据 some。
- 计算：无 high；有 some → 总体 **some_concerns**；scope=full_text，四类核心都有引文 →
  confidence **high**；四类核心都有证据 → coverage **1.00**；7 个报告条目 5 个 reported →
  reporting_completeness **0.714**；synthesis_eligible **true**。

### 例 B：摘要-only 队列（合成示例 D2）

- 四类核心均 `unclear`（2 类维度引用了摘要句，覆盖率按"有可用证据"计为 0.5）。
- 计算：无 some/high；有 unclear → 总体 **unclear**；scope=abstract_only → confidence **low**；
  synthesis_eligible **false**。

### 例 C：全文研究，仅一个维度 `some_concerns`，其余 low → 总体 `some_concerns`，
confidence 视核心维度引文数；若 `high_concern` 仅在某个类型检查点（如随机化破坏）→ 总体
`high_concern`。

### 例 D：全文研究，四类核心都 `low_concern` 但某类型检查点 `unclear` → 总体 `unclear`
（不能因为核心维度好就忽略类型关键项的不确定）。

### 例 E：`scope=unknown`（扫描件无法读取）→ 总体强制 `unclear`，confidence low，
所有维度应为 `unclear`（或 `not_applicable`）。

## 8. 常见错误（校验会拒绝）

- `low_concern` 只有 `not_reported` 证据 → 拒绝：`low_concern requires at least one verbatim quote`。
- `high_concern` 只有未报告证据 → 拒绝。
- `some_concerns` 没有任何可用证据 → 拒绝。
- `abstract_only` 下核心维度或总体为 `low_concern` → 拒绝。
- `unknown` 下非 `unclear`/`not_applicable` → 拒绝。
- 引用不存在的证据 id、重复证据 id、未知核心维度键 → 拒绝。
- 证据引文定位失败 / 未报告检索词命中原文 → 拒绝（先把证据修到可复核，再重跑）。
- 修改 `quality_appraisal.json` 的 `overall_risk` 使其与维度判断不一致 → `validate_outputs` 拒绝。
