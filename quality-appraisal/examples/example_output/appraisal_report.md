# 文献研究质量评价报告 — SELF-QA-01

- 研究问题：In adults with type 2 diabetes, does a daily 30-minute walking programme lower HbA1c at 12 weeks compared with usual care?
- 生成时间：2026-12-18T23:53:42Z
- 量表版本：`quality-appraisal-v1`；总体状态：`partial`
- 评价文献数：2；风险分布：{'some_concerns': 1, 'unclear': 1}；范围分布：{'full_text': 1, 'abstract_only': 1}；可信度分布：{'high': 1, 'low': 1}

## 1. 评价表总览

| 文献 | 标题 | 研究类型 | 文本范围 | 总体风险 | 可信度 | 证据覆盖 | 报告完整性 | 可纳入综合 |
|---|---|---|---|---|---|--:|--:|:-:|
| D1 | Walking for 30 minutes daily in adults with type 2 diabetes: a randomi | rct | full_text | **some_concerns** | high | 1.00 | 0.71 | yes |
| D2 | Daily walking and HbA1c in a retrospective cohort (synthetic example,  | cohort | abstract_only | **unclear** | low | 0.50 |  | no |

分级规则（确定性，由 `grade_appraisal.py` 重算）：任一核心维度或研究类型检查点 `high_concern` → 总体 high；否则任一 `some_concerns` → some_concerns；否则任一 `unclear`/核心维度全部 not_applicable → unclear；否则 low_concern。摘要-only 文本禁止 `low_concern`（降为 unclear）；scope=unknown 强制 unclear。证据覆盖 = 有可核验证据（逐字引文或经全文检索确认未报告）的适用核心维度 / 适用核心维度。

## 2. 检索与筛选依据

- 范围 `sources`：["Crossref (organizer-local snapshot)", "Europe PMC (organizer-local snapshot)"]
- 范围 `languages`：["en"]
- 范围 `date_range`："2015-2025"
- 范围 `inclusion_criteria`：["adult T2D", "walking intervention/exposure", "HbA1c outcome"]
- 范围 `exclusion_criteria`：["animal-only", "abstract without outcome data"]

| 查询 | 来源 | 查询式/说明 | 执行出处(provenance) | 结果数 |
|---|---|---|---|--:|
| Q1 | Crossref | daily walking AND type 2 diabetes AND HbA1c | case.json import_states.crossref (organizer-local snapshot) | 2 |
| Q2 | Europe PMC | walking AND HbA1c AND adults | case.json import_states.europepmc (partial: 1 of 2 records imported) | 1 |

迭代记录：
- 第 1 轮：run both organizer-local snapshots → 3 records retrieved, 1 explicit duplicate ；下一步：screen and appraise available full texts/abstracts

| 候选 | 标题 | 年份 | 语言 | 版本 | 来源 | 决定 | 相关性 | 理由 |
|---|---|---:|---|---|---|---|---|---|
| C1 | Walking for 30 minutes daily in adults with type 2 diabetes: a randomi | 2023 | en | original | Crossref | include | high | RCT in adults with T2D; HbA1c primary outcome at 12 weeks matches the question. |
| C2 | Daily walking and HbA1c in a retrospective cohort (synthetic example,  | 2021 | en | abstract_only | Europe PMC | include | medium | Same population and outcome but abstract-only and retrospective; appraise with low confidence. |
| C3 | Walking for 30 minutes daily in adults with type 2 diabetes: a randomi | 2023 | en | duplicate | Europe PMC | exclude | low | Duplicate of C1: identical DOI and title in the Europe PMC snapshot; merged into W1 and counted once. |

**同一作品的多版本/重复记录（计数时合并）：**
- W1：['C1', 'C3']；规范视图=C1；依据：identical DOI 10.5555/synthetic.qa.0001 and identical title

**缺口 / 异常 / 缺失：**
- [not_imported] Europe PMC snapshot is partial: only 1 of 2 records imported; the remaining record is unavailable in this run（影响：one record may be missing）
- [missing_fulltext] D2 has only an abstract; conduct domains cannot be appraised（影响：D2 judged with low confidence）

- 覆盖声明：完成任务=['Crossref']；未完成=['Europe PMC (partial: 1 of 2 records imported)']；complete=False

**检索局限：** Organizer-local snapshots only; no live remote coverage or full bibliographic verification；Partial import and an abstract-only record: see gaps; not a complete evidence synthesis；Synthetic self-check example; not a formal case result

## 3. 逐篇质量评价（维度—判断—证据—等级）

### [D1] Walking for 30 minutes daily in adults with type 2 diabetes: a randomised trial (synthetic example)

- 研究类型：`rct`；文本范围：`full_text`；总体风险：**some_concerns**；可信度：high；证据覆盖：1.00；报告完整性：0.71
- 风险驱动项：high=[]；some=['core:design_conduct', 'core:sample_sampling', 'core:measurement_outcomes', 'core:statistical_reporting', 'checkpoint:RCT-3', 'checkpoint:RCT-4']；unclear=[]
- 分级规则执行：any high -> high; else any some -> some_concerns; else any unclear/NA -> unclear; else low

| 核心维度 | 判断 | 理由 | 证据 |
|---|---|---|---|
| design_conduct | **some_concerns** | 随机序列与分配隐藏有报告（E01/E08），但参与者与结局评估者未设盲（E02），设计执行存在偏倚风险。 | E01, E02, E08 |
| sample_sampling | **some_concerns** | 单中心便利抽样，且未做正式样本量/功效估算（E03；E04 全文检索确认未报告）。 | E03, E04 |
| measurement_outcomes | **some_concerns** | HbA1c 由中心实验室测量（E05），但结局评估者未设盲（E02）。 | E05, E02 |
| statistical_reporting | **some_concerns** | 排除 11% 退出者并用完整病例分析（E06），5 个次要结局未做多重性校正（E07）。 | E06, E07 |

| 研究类型检查点 | 判断 | 理由 | 证据 |
|---|---|---|---|
| RCT-1 random sequence generation | **low_concern** | 计算机生成随机序列且有报告。 | E08 |
| RCT-2 allocation concealment | **low_concern** | 顺序编号不透明信封隐藏分配。 | E08 |
| RCT-3 blinding | **some_concerns** | 参与者与结局评估者未设盲。 | E02 |
| RCT-4 sample size justification | **some_concerns** | 未报告样本量/功效估算（全文检索确认未报告）。 | E04 |

| 报告条目 | 状态 | 说明 | 证据 |
|---|---|---|---|
| CONSORT randomization | reported |  | E08 |
| CONSORT sample size | not_reported | 未找到功效/样本量估算 | E13 |
| CONSORT trial registration | not_reported |  | E12 |
| ethics approval | reported |  | E09 |
| informed consent | reported |  | E09 |
| conflict of interest | reported |  | E10 |
| data availability | reported |  | E11 |

证据定位：
- `E01` “We randomly assigned 84 adults with type 2 diabetes to daily 30-minute walking (n=42) or usual care (n=42) for 12 weeks.” — D1 b0001 p1 § [verbatim]
- `E02` “Participants and outcome assessors were not blinded.” — D1 b0003 p1 §Methods [verbatim]
- `E08` “Randomisation used a computer-generated sequence; allocation was concealed in sequentially numbered opaque envelopes.” — D1 b0003 p1 §Methods [verbatim]
- `E03` “Participants were recruited from a single outpatient clinic by convenience sampling.” — D1 b0003 p1 §Methods [verbatim]
- `E04`（未报告；全文检索词=['power calculation', 'sample size calculation', 'sample size estimation']）→ verified_absence
- `E05` “HbA1c was measured at baseline and 12 weeks in a central laboratory.” — D1 b0003 p1 §Methods [verbatim]
- `E06` “The analysis excluded 9 participants (11%) who withdrew and used complete-case analysis.” — D1 b0003 p1 §Methods [verbatim]
- `E07` “We tested five secondary outcomes without adjustment for multiple comparisons.” — D1 b0003 p1 §Methods [verbatim]
- `E13`（未报告；全文检索词=['power calculation', 'sample size calculation', 'sample size estimation', 'a priori sample size']）→ verified_absence
- `E12`（未报告；全文检索词=['trial registration', 'ClinicalTrials.gov', 'ISRCTN', 'registered protocol']）→ verified_absence
- `E09` “The study was approved by the institutional review board of Example Hospital (approval no. SYN-2023-01), and all participants provided written informed consent.” — D1 b0009 p1 §Ethics [verbatim]
- `E10` “The authors declare no conflict of interest.” — D1 b0011 p1 §Funding [verbatim]
- `E11` “Data are available from the corresponding author on reasonable request.” — D1 b0011 p1 §Funding [verbatim]

备注：合成示例 RCT。

### [D2] Daily walking and HbA1c in a retrospective cohort (synthetic example, abstract only)

- 研究类型：`cohort`；文本范围：`abstract_only`；总体风险：**unclear**；可信度：low；证据覆盖：0.50；报告完整性：
- 风险驱动项：high=[]；some=[]；unclear=['core:design_conduct', 'core:sample_sampling', 'core:measurement_outcomes', 'core:statistical_reporting']
- 分级规则执行：any high -> high; else any some -> some_concerns; else any unclear/NA -> unclear; else low

| 核心维度 | 判断 | 理由 | 证据 |
|---|---|---|---|
| design_conduct | **unclear** | 仅有摘要，无法评价混杂控制、时间顺序等设计执行细节。 | E01 |
| sample_sampling | **unclear** | 仅有摘要，抽样框架、样本量依据和选择偏倚不可评。 | — |
| measurement_outcomes | **unclear** | 仅有摘要，结局测量方式未报告，不可评。 | — |
| statistical_reporting | **unclear** | 摘要只给出均值差与 p 值（E02），无效应量不确定区间与模型信息，不可评。 | E02 |

证据定位：
- `E01` “We examined the association between daily walking and HbA1c in a retrospective cohort of 120 adults with type 2 diabetes (synthetic abstract).” — D2 b0001 p1 § [verbatim]
- `E02` “We found a lower HbA1c among walkers (mean difference -0.4%, p=0.02).” — D2 b0001 p1 § [verbatim]

备注：合成示例，仅摘要。

该篇局限：仅有摘要，不能评价研究执行偏倚风险。

## 4. 人工复核记录

- 复核状态：`not_human_reviewed`；复核人：self-check (single agent, no independent second reviewer)

未决分歧：无（或未做独立复核，见复核状态）

量表/判据改进记录：
- [adopted] absence evidence must list specific search terms; generic terms rejected（原因：avoid claiming 'not reported' when the concept is reported with different wording）

复核局限：No independent second reviewer in this synthetic run; disagreement workflow not exercised.

## 5. 方法、局限与可复现性

- 流程：`probe_env` → `discover_input` → `extract_docs` →（通读材料，写 `work/appraisal.json`）→ `grade_appraisal`（证据落地 + 规则重算）→ `assemble_outputs` → `validate_outputs`。
- 所有判断均绑定证据：逐字引文（允许省略号分段，须逐段命中）或经全文检索确认的未报告项；证据不可解析时 `grade_appraisal.py` 拒绝通过。
- 未使用任何案例预置答案；等级由维度判断按固定阈值计算，不由模型直接给总评。
- 本包不替代同行评审、事实核验、临床/政策决策。
- 本次限制：
  - 合成示例仅用于自检；不代表任何正式案例结果。
  - 欧洲 PMC 快照为部分导入，可能漏记录；D2 仅有摘要。

