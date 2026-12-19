# 深度研究综述：Does intervention X reduce biomarker Y in adults?

- **Case**：`SELF-DRS-01`  
- **状态**：`ok`  
- **生成时间（UTC）**：2026-12-19T01:11:56Z  
- **来源**：4 个文件（材料 4 个），证据记录 3 条（纳入 2 条）  
- **校验**：PASS（errors=0, warnings=0）

## 1. 研究问题与范围

**研究问题**：Does intervention X reduce biomarker Y in adults?

**范围**：

- `population`：adults
- `outcome`：biomarker Y
- `timeframe`：any
- `languages`：English

## 2. 检索与纳排规则（prospective protocol）

- **sources**：
  - all files provided in /input
- **queries**：
  - intervention X
  - biomarker Y
  - Y reduction
- **screening_stages**：
  - title/abstract
  - full text
  - data extraction

**纳入标准**：
- [I1] Reports intervention X and a quantitative outcome on biomarker Y
- [I2] Human participants

**排除标准**：
- [E1] No quantitative biomarker Y result
- [E2] Not about intervention X

**判定规则**：Include if I1 and I2 both hold and no exclusion criterion applies; otherwise exclude with reason.

## 3. 证据矩阵（摘要）

| record | 来源 | 引用 | 设计/类型 | 关键结果 | 决策 | 定位 |
|---|---|---|---|---|---|---|
| R01 | S04 | Smith 2023 randomized trial | RCT | 18.5% reduction vs placebo (p=0.02) | include | `S04.B001` (b01) |
| R02 | S01 | Lee 2024 prospective cohort | cohort | 9.2% reduction (95% CI 4.1-14.3) | include | `S01.B001` (p.1#b01) |
| R03 | S03 | Registry 2022 row R-001 | registry summary | baseline mean 42.0 mg/L | exclude | `S03.B002` (row 1) |

**未进入矩阵的来源（排除/不明确）**：

| 来源 | 决策 | 理由 | 依据 |
|---|---|---|---|
| S02 | unclear | metadata only (variable definition), no participant results | `S02.B002` |

## 4. 综合发现（有来源定位）

- **C1（材料事实）** 干预 X 使生物标志物 Y 在 12 周时相对安慰剂下降 18.5%。 — 依据：[S04.B001]
  - 置信度：high
- **C2（材料事实）** 在 240 名成人的前瞻队列中，干预 X 与 Y 下降 9.2% 相关。 — 依据：[S01.B001]
  - 置信度：moderate
- **C3（合理推断）** 短期随机试验的效应量大于观察性队列，方向一致。 — 依据：premises: C1, C2
  - 推断依据（warrant）：C1 为随机对照（18.5%），C2 为观察性队列（9.2%）；两者方向一致但设计不同，因此只能推断短期效应量更大。
  - 置信度：low
- **C4（无法确定）** 24 周以后 Y 是否持续下降无法确定。
  - 无法确定的原因：最长随访仅 24 周，材料中没有更长期的数据。
  - 置信度：low

## 5. 冲突、证据空白与不确定性

**冲突**：
- CF1: 队列总体 9.2% 的效应在 40 人亚组中未复现（1.1%，p=0.61）。 → 处理：保留两者；亚组样本小且为探索性，主结论以总体估计为准并标注异质性。

**证据空白**：
- G1: 没有 24 周以上的长期随访数据。

**不确定性清单**：
- U1 [conflict] 总体效应与 40 人亚组结果不一致 → 作为冲突列出，不合并为单一估计
- U2 [bias] 观察性队列存在饮食残余混杂 → 降级为低置信度推断依据
- U3 [gap] 缺少长期随访 → 结论不外推到 24 周以后

## 6. 结论与边界

结论仅限上述有来源定位的 claim 与证据矩阵；材料未覆盖的问题不作扩展判断，推断与事实分开标注，无法确定项列于第 5 节。

**局限与边界**：
- Synthetic self-check case, not a real review.

## 7. 来源清单（可追溯）

- `S01` lee2024_cohort.pdf — Lee 2024 prospective cohort of intervention X  (sha256 `97465d95d5a26d1c…`, 3 blocks)
- `S02` notes.json — synthetic  (sha256 `4c43cd45cbe8e45a…`, 2 blocks)
- `S03` records.csv — record_id | source | citation | study_type | key_result  (sha256 `ccda6e5193d1b947…`, 3 blocks)
- `S04` smith2023_trial.txt — Smith 2023 randomized trial of intervention X  (sha256 `8e7ff26fba043ba6…`, 1 blocks)

## 8. 可复现与校验

- 所有引文（`block_id`+`quote`）均由 `validate_evidence.py` 在抽取的原文块中逐字（规范化空白/引号/连字符后）核对。
- claim 中的数字必须出现在所引用块的原文中，或列入 `derived` 并给出可核对公式。
- 每个材料文件必须进入证据矩阵或 `screening_log`；未覆盖即校验失败。
- 校验记录：`verification_report.json`（ok=True, checks=46, errors=0）。

