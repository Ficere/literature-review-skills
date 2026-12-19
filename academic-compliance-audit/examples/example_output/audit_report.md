# 学术规范与合规审查报告 — SELF-AUDIT-01

- 审查范围：Synthetic manuscript (D1) checked against the synthetic journal guideline v3.2 and the six compliance facets plus facts/statistics; no external DOI/reference verification or image-data checks possible offline.
- 生成时间：2026-12-19T00:02:17Z；状态：`partial`
- 问题 14 条（严重度 {'major': 5, 'minor': 4, 'info': 5}；类型 {'factual_error': 1, 'norm_violation': 6, 'suggestion': 4, 'evidence_insufficient': 1, 'pending_review': 2}）；待复核 2 项；未检查 1 项；规则候选 16 个（已处置 16）
- 说明：本报告是稿件/材料层面的规范与证据审查，不是法务意见或伦理委员会的正式意见；外部事实（文献元数据、是否重复发表等）未核验时只列待复核，不认定学术不端。

## 1. 审查覆盖与结果状态

| 检查面 | 状态 | 相关问题 | 备注 |
|---|---|---|---|
| academic_integrity 学术诚信 | checked_with_findings | F04, F11 | COI 缺失；资助未披露（建议） |
| citation 引用规范 | checked_with_findings | F06, F07, F08 | 正文—文献对应、未引用条目；外部元数据待核验（F14） |
| privacy_data 隐私与数据合规 | checked_with_findings | F10 | 无患者标识符；数据可用性声明缺失 |
| copyright 版权与许可 | partially_checked | — | Figure 1 来源/许可无法仅凭文本确认，见 F13/P1 与 not_checked |
| ethics 伦理审查 | checked_with_findings | F02, F03, F05 | 伦理批准、知情同意、试验注册均缺失 |
| submission 投稿要求 | checked_with_findings | F10 | 目标期刊 v3.2 强制声明类条目映射；字数/图数/编号风格通过 |
| facts 事实一致性 | checked_with_findings | F01 | 摘要与方法样本量矛盾；过度表述（建议） |
| statistics 统计报告 | checked_with_findings | F09 | 主要比较缺效应量与置信区间 |

- 结果状态：发现问题 14 条；待复核 2 项；未检查 1 项。未检查/无法核验的范围见第 5、6 节；不对未核实内容作结论。

## 2. 问题清单（位置—类型—严重度—建议）

| ID | 检查面 | 类型 | 严重度 | 问题 | 位置 | 核验状态 |
|---|---|---|---|---|---|---|
| F01 | facts | factual_error | **major** | 摘要样本量与 Methods 不一致（64 vs 60） | D1 Abstract | verified |
| F02 | ethics | norm_violation | **major** | 缺少伦理批准声明 | D1 Methods | verified |
| F03 | ethics | norm_violation | **major** | 缺少知情同意声明 | D1 Methods | verified |
| F04 | academic_integrity | norm_violation | **major** | 缺少利益冲突声明 | D1 Methods | verified |
| F05 | ethics | norm_violation | **major** | 缺少临床试验注册信息 | D1 Methods | verified |
| F06 | citation | norm_violation | **minor** | 正文引用 [5] 在参考文献表中缺失 | D1 Introduction | verified |
| F07 | citation | suggestion | **info** | 参考文献 [3] 未在正文引用 | D1 References | verified |
| F08 | citation | suggestion | **info** | 参考文献 [4] 未在正文引用 | D1 References | verified |
| F09 | statistics | evidence_insufficient | **minor** | 主要比较仅报告 p 值，缺少效应量与置信区间 | D1 Results | verified |
| F10 | privacy_data | norm_violation | **minor** | 缺少数据可用性声明（期刊强制项） | D1 Methods | verified |
| F11 | academic_integrity | suggestion | **info** | 未说明资助来源 | D1 Methods | verified |
| F12 | facts | suggestion | **info** | 讨论使用 'prove/first time' 过度表述 | D1 Discussion | verified |
| F13 | copyright | pending_review | **minor** | Figure 1 来源/许可无法从文本确认 | D1 Results | needs_external_check |
| F14 | citation | pending_review | **info** | 参考文献 [1] DOI/元数据待外部核验 | D1 References | needs_external_check |

## 3. 问题详情（原文位置、依据、修改建议）

### F01 [major] 摘要样本量与 Methods 不一致（64 vs 60）

- 检查面 / 类型：`facts` / `factual_error`；核验：`verified`；置信度：high
- 位置：`D1` Abstract
- 原文：> We randomly assigned 64 adults with type 2 diabetes to a daily 30-minute walking programme (n=32) or usual care (n=32) for 12 weeks.
  - 证据 `F01:loc`：“We randomly assigned 64 adults with type 2 diabetes to a daily 30-minute walking programme (n=32) or usual care (n=32) for 12 weeks.” — D1 b0003 p1 §Abstract
  - 证据 `F01:s1`：“60 participants were randomised (30 per group) to daily walking or usual care for 12 weeks.” — D1 b0007 p1 §Methods
- 依据：`manuscript_internal` `Abstract vs Methods` — Abstract reports 64 randomised participants; Methods reports 60 randomised participants; the two totals cannot both be correct without an explanation.
- 为什么是问题：同一试验的随机化总人数在摘要（64）与方法（60）不一致，读者无法判断真实样本量。
- 修改建议：核对实际随机化人数并统一 Abstract 与 Methods 的样本量（正文已写两组各 30 人，合计应为 60）；若 64 与 60 属不同分析集（ITT vs 完成者），必须在摘要与流程中分别标注分母。
- 来源规则候选：`RC-013`

### F02 [major] 缺少伦理批准声明

- 检查面 / 类型：`ethics` / `norm_violation`；核验：`verified`；置信度：high
- 位置：`D1` Methods
- 原文：> Adults with type 2 diabetes were recruited from a single outpatient clinic by convenience sampling.
  - 证据 `F02:loc`：“Adults with type 2 diabetes were recruited from a single outpatient clinic by convenience sampling.” — D1 b0007 p1 §Methods
  - 证据 `F02:s1`（未报告；全文检索词=['ethic', 'irb', 'institutional review board', 'ethics committee', 'ethics approval', 'ethical approval', '伦理', '伦理委员会', '伦理审查']）→ verified_absence
- 依据：`input_guideline` `JG-ETH-1`（source: case.json#journal_guidelines.requirements[0]） — Target journal v3.2 requires an ethics approval statement for human-subjects research; the manuscript reports recruiting adults but full-text search finds no ethics/IRB statement.
- 为什么是问题：涉及人类参与者的研究必须报告伦理审查/豁免，缺失使研究合规性无法核验。
- 修改建议：在 Methods 或声明部分补充伦理批准：批准委员会名称、批准号（或豁免说明）；如实际未申请，需按期刊要求说明豁免依据与替代审查安排。
- 来源规则候选：`RC-001`

### F03 [major] 缺少知情同意声明

- 检查面 / 类型：`ethics` / `norm_violation`；核验：`verified`；置信度：high
- 位置：`D1` Methods
- 原文：> Adults with type 2 diabetes were recruited from a single outpatient clinic by convenience sampling.
  - 证据 `F03:loc`：“Adults with type 2 diabetes were recruited from a single outpatient clinic by convenience sampling.” — D1 b0007 p1 §Methods
  - 证据 `F03:s1`（未报告；全文检索词=['informed consent', 'written consent', 'consent was obtained', '知情同意', 'consent']）→ verified_absence
- 依据：`input_guideline` `JG-ETH-2`（source: case.json#journal_guidelines.requirements[1]） — Target journal v3.2 requires an informed-consent statement for human research; no consent wording was found.
- 为什么是问题：人类研究需说明知情同意（或豁免），当前稿件无法核验参与者是否知情同意。
- 修改建议：在 Methods 补充知情同意声明（如 'All participants provided written informed consent'），或说明伦理委员会批准的知情同意豁免及理由。
- 来源规则候选：`RC-002`

### F04 [major] 缺少利益冲突声明

- 检查面 / 类型：`academic_integrity` / `norm_violation`；核验：`verified`；置信度：high
- 位置：`D1` Methods
- 原文：> Adults with type 2 diabetes were recruited from a single outpatient clinic by convenience sampling.
  - 证据 `F04:loc`：“Adults with type 2 diabetes were recruited from a single outpatient clinic by convenience sampling.” — D1 b0007 p1 §Methods
  - 证据 `F04:s1`（未报告；全文检索词=['conflict of interest', 'competing interests', 'conflicts of interest', 'competing interest', 'declare no conflict', '利益冲突', '利益声明']）→ verified_absence
- 依据：`input_guideline` `JG-COI-1`（source: case.json#journal_guidelines.requirements[3]） — Target journal v3.2 requires a conflict-of-interest statement; none is present in the full text.
- 为什么是问题：无利益冲突声明，无法判断作者是否存在可能影响研究结论的利益关系。
- 修改建议：补充利益冲突声明（如 'The authors declare no competing interests'）；若存在任何财务或非财务利益，逐一如实披露。
- 来源规则候选：`RC-004`

### F05 [major] 缺少临床试验注册信息

- 检查面 / 类型：`ethics` / `norm_violation`；核验：`verified`；置信度：high
- 位置：`D1` Methods
- 原文：> Adults with type 2 diabetes were recruited from a single outpatient clinic by convenience sampling.
  - 证据 `F05:loc`：“Adults with type 2 diabetes were recruited from a single outpatient clinic by convenience sampling.” — D1 b0007 p1 §Methods
  - 证据 `F05:s1`（未报告；全文检索词=['clinicaltrials.gov', 'isrctn', 'chictr', 'trial registration', 'registration number', 'registered at', '注册号', '临床试验注册']）→ verified_absence
- 依据：`input_guideline` `JG-REG-1`（source: case.json#journal_guidelines.requirements[2]） — The manuscript describes a randomised trial but reports no registry/registration number.
- 为什么是问题：随机对照试验不报告注册信息，无法核验预设结局与事后改动，是期刊强制项。
- 修改建议：在 Methods 或摘要末尾补充试验注册机构与注册号（如 ClinicalTrials.gov NCTxxxxxxxx / ISRCTNxxxxxxxx），并说明主要结局是否与注册一致；若未注册，说明原因。
- 来源规则候选：`RC-003`

### F06 [minor] 正文引用 [5] 在参考文献表中缺失

- 检查面 / 类型：`citation` / `norm_violation`；核验：`verified`；置信度：high
- 位置：`D1` Introduction
- 原文：> Previous trials have reported modest effects [2,5].
  - 证据 `F06:loc`：“Previous trials have reported modest effects [2,5].” — D1 b0005 p1 §Introduction
- 依据：`general_norm` `NORM-CITE-01` — In-text citation [5] has no matching numbered entry in the reference list (only [1]-[4] are present).
- 为什么是问题：正文引用的文献在参考文献表中不存在，读者无法核对论断来源。
- 修改建议：为 [5] 补充完整参考文献条目（作者、题名、期刊、年、卷、页、DOI），或修正正文引用编号使之与现有条目对应；随后按正文引用顺序重排全部编号。
- 来源规则候选：`RC-009`

### F07 [info] 参考文献 [3] 未在正文引用

- 检查面 / 类型：`citation` / `suggestion`；核验：`verified`；置信度：medium
- 位置：`D1` References
- 原文：> [3] Example D.
  - 证据 `F07:loc`：“[3] Example D.” — D1 b0013 p1 §References
- 依据：`general_norm` `NORM-CITE-01` — Reference [3] appears in the reference list but no in-text citation [3] was found.
- 为什么是问题：未被正文引用的条目不符合编号制参考文献表与正文一一对应的惯例（属建议性清理项）。
- 修改建议：在正文相应位置引用 [3]，或从参考文献表中删除该条目；若保留为补充阅读，请按期刊格式单独标注。
- 来源规则候选：`RC-010`

### F08 [info] 参考文献 [4] 未在正文引用

- 检查面 / 类型：`citation` / `suggestion`；核验：`verified`；置信度：medium
- 位置：`D1` References
- 原文：> [4] Example E.
  - 证据 `F08:loc`：“[4] Example E.” — D1 b0013 p1 §References
- 依据：`general_norm` `NORM-CITE-01` — Reference [4] appears in the reference list but no in-text citation [4] was found.
- 为什么是问题：未被正文引用的条目不符合编号制参考文献表与正文一一对应的惯例（属建议性清理项）。
- 修改建议：在正文相应位置引用 [4]，或从参考文献表中删除该条目；若保留为补充阅读，请按期刊格式单独标注。
- 来源规则候选：`RC-011`

### F09 [minor] 主要比较仅报告 p 值，缺少效应量与置信区间

- 检查面 / 类型：`statistics` / `evidence_insufficient`；核验：`verified`；置信度：high
- 位置：`D1` Results
- 原文：> The between-group difference in HbA1c was -0.5% (p = 0.03).
  - 证据 `F09:loc`：“The between-group difference in HbA1c was -0.5% (p = 0.03).” — D1 b0009 p1 §Results
  - 证据 `F09:s1`（未报告；全文检索词=['95% confidence interval', '95% CI', 'confidence interval']）→ verified_absence
- 依据：`general_norm` `NORM-STAT-01` — Results report p = 0.03 only; no confidence interval or standard error for the between-group difference is reported.
- 为什么是问题：仅报告 p 值无法判断效应大小与估计精度，读者不能评估临床意义。
- 修改建议：在 Results 报告组间差的 95% 置信区间或标准误（如 '-0.5% (95% CI ...)'，数值以实际数据为准）及 t 检验的自由度/假设检验信息。

### F10 [minor] 缺少数据可用性声明（期刊强制项）

- 检查面 / 类型：`privacy_data` / `norm_violation`；核验：`verified`；置信度：high
- 位置：`D1` Methods
- 原文：> Adults with type 2 diabetes were recruited from a single outpatient clinic by convenience sampling.
  - 证据 `F10:loc`：“Adults with type 2 diabetes were recruited from a single outpatient clinic by convenience sampling.” — D1 b0007 p1 §Methods
  - 证据 `F10:s1`（未报告；全文检索词=['data availability', 'data are available', 'data availability statement', 'data can be obtained', 'data are deposited', '数据可用性', '数据获取']）→ verified_absence
- 依据：`input_guideline` `JG-DATA-1`（source: case.json#journal_guidelines.requirements[4]） — Target journal v3.2 requires a data availability statement; none is present.
- 为什么是问题：缺少数据可用性声明违反目标期刊强制要求，也影响结果可复核性。
- 修改建议：补充数据可用性声明：说明数据是否公开、存放位置/访问条件，或因隐私/伦理限制的具体受限原因。
- 来源规则候选：`RC-006`

### F11 [info] 未说明资助来源

- 检查面 / 类型：`academic_integrity` / `suggestion`；核验：`verified`；置信度：medium
- 位置：`D1` Methods
- 原文：> Adults with type 2 diabetes were recruited from a single outpatient clinic by convenience sampling.
  - 证据 `F11:loc`：“Adults with type 2 diabetes were recruited from a single outpatient clinic by convenience sampling.” — D1 b0007 p1 §Methods
  - 证据 `F11:s1`（未报告；全文检索词=['funding', 'funded by', 'this work was supported', 'grant', '资助', '基金项目']）→ verified_absence
- 依据：`general_norm` `NORM-FUND-01` — No funding statement or 'no specific funding' declaration was found.
- 为什么是问题：资助信息缺失使读者无法判断资助方是否影响研究设计与结论（一般规范，非期刊强制项）。
- 修改建议：补充资助声明（如 'This research received no specific grant...' 或列明基金号），并说明资助方在研究设计、分析与投稿中的角色。
- 来源规则候选：`RC-005`

### F12 [info] 讨论使用 'prove/first time' 过度表述

- 检查面 / 类型：`facts` / `suggestion`；核验：`verified`；置信度：medium
- 位置：`D1` Discussion
- 原文：> These findings prove that walking is the first time an effective lifestyle intervention for type 2 diabetes.
  - 证据 `F12:loc`：“These findings prove that walking is the first time an effective lifestyle intervention for type 2 diabetes.” — D1 b0011 p1 §Discussion
- 依据：`general_norm` `NORM-FACT-01` — 'prove' and 'first time' overstate what a single small single-centre trial can establish.
- 为什么是问题：单中心小样本试验不足以证明因果或'首次'，过度表述会误导读者。
- 修改建议：将 'prove/first time' 改为与证据强度相称的表述（如 'was associated with a modest reduction in this single-centre trial'），并补充与既往研究的比较。
- 来源规则候选：`RC-016`

### F13 [minor] Figure 1 来源/许可无法从文本确认

- 检查面 / 类型：`copyright` / `pending_review`；核验：`needs_external_check`；置信度：low
- 位置：`D1` Results
- 原文：> Figure 1. HbA1c at baseline and 12 weeks in the walking and usual care groups.
  - 证据 `F13:loc`：“Figure 1. HbA1c at baseline and 12 weeks in the walking and usual care groups.” — D1 b0009 p1 §Results
- 依据：`general_norm` `NORM-COPY-01` — The Figure 1 caption carries no source/permission/licence statement; whether the figure is original or third-party cannot be decided from the input.
- 为什么是问题：若 Figure 1 为改编/复用第三方图片，缺少来源与许可标注会构成版权风险；仅凭文本无法判定。
- 修改建议：请作者确认 Figure 1 是否原创；若改编或复用，在图注注明来源、许可类型（如 CC BY 4.0）与许可范围，并核对是否需替换为原创图。
- 来源规则候选：`RC-014`

### F14 [info] 参考文献 [1] DOI/元数据待外部核验

- 检查面 / 类型：`citation` / `pending_review`；核验：`needs_external_check`；置信度：low
- 位置：`D1` References
- 原文：> doi:10.5555/synthetic.ref.0001
  - 证据 `F14:loc`：“doi:10.5555/synthetic.ref.0001” — D1 b0013 p1 §References
- 依据：`general_norm` `NORM-CITE-03` — DOI metadata cannot be resolved in this offline run; the identifier should be checked before production.
- 为什么是问题：离线无法解析 DOI，不能确认 [1] 的作者/题名/期刊/年卷页与 DOI 一致。
- 修改建议：在联网环境解析 doi:10.5555/synthetic.ref.0001 并逐项核对作者、题名、期刊、年卷页；无法解析时按稿约要求补全或删除不可核验的 DOI。
- 来源规则候选：`RC-012`

## 4. 检查清单（逐项）

| 检查项 | 检查面 | 结果 | 关联问题 | 说明 |
|---|---|---|---|---|
| CHK-01 利益冲突声明是否齐全 | academic_integrity | issue | F04 |  |
| CHK-02 重复文本/重复发表迹象 | academic_integrity | no_issue | — | rule_checks 未检出 ≥150 字符的重复段落；外部查重与图像重复不在文本审查范围 |
| CHK-03 资助来源披露 | academic_integrity | no_issue | — | 作为建议 F11 列出；投稿指南 v3.2 未强制 |
| CHK-04 正文引用与参考文献表一一对应 | citation | issue | F06 | [5] 无对应条目 |
| CHK-05 参考文献条目均被正文引用 | citation | issue | F07, F08 | [3][4] 未被引用 |
| CHK-06 外部 DOI/元数据核验 | citation | unverifiable | — | 离线无法解析 DOI；见 F14 与 P2 |
| CHK-07 参与者可识别信息 | privacy_data | no_issue | — | 仅发现通讯作者邮箱；无患者标识符；PII 候选已判 no_issue |
| CHK-08 数据可用性声明 | privacy_data | issue | F10 |  |
| CHK-09 图表来源与许可标注 | copyright | unverifiable | — | Figure 1 是否原创未知；见 F13 与 P1 |
| CHK-10 伦理批准声明 | ethics | issue | F02 |  |
| CHK-11 知情同意声明 | ethics | issue | F03 |  |
| CHK-12 临床试验注册 | ethics | issue | F05 |  |
| CHK-13 指南强制声明类条目（伦理/COI/数据） | submission | issue | F02, F04, F10 | 对应 JG-ETH-1/JG-COI-1/JG-DATA-1 |
| CHK-14 摘要字数 ≤250 | submission | no_issue | — | 摘要约 65 词（程序统计，JG-ABS-1） |
| CHK-15 图表数量 ≤5 | submission | no_issue | — | 仅检测到 1 个 Figure 标题（JG-FIG-1） |
| CHK-16 参考文献编号格式（Vancouver） | submission | no_issue | — | 方括号编号风格符合 JG-REF-1；编号缺失在 F06 报告 |
| CHK-17 摘要与方法样本量一致 | facts | issue | F01 |  |
| CHK-18 效应量与不确定性报告 | statistics | issue | F09 |  |
| CHK-19 报告规范（CONSORT）条目 | methods | no_issue | — | 投稿指南未要求正文声明报告规范；不构成投稿违规 |

## 5. 待复核项（不凭空下结论）

| ID | 检查面 | 原因 | 还需要什么 | 关联 |
|---|---|---|---|---|
| P1 | copyright | Figure 1 来源/许可未知（可能为作者原创） | 作者确认是否原创；若为第三方素材，提供来源与许可（如 CC BY） | F13 |
| P2 | citation | 离线无法解析 DOI，不能确认 [1] 元数据一致 | 联网解析 doi:10.5555/synthetic.ref.0001 并核对作者/题名/期刊/年卷页 | F14 |

## 6. 未检查项与适用范围

| 检查面 | 项目 | 未检查原因 |
|---|---|---|
| copyright | Figure 1 是否第三方素材及其许可范围 | 输入未说明图片来源；需作者确认或提供许可信息 |

**本次审查的限制：**
- 仅依据 case 内 manuscript.md 与合成投稿指南 v3.2 审查；未联网核验 DOI/文献元数据，未做图像重复/原始数据分析。
- 合成自检示例，非正式案例结果。

## 7. 规则候选处置（避免漏报与误报）

- 规则候选计数：{'MISSING-ETHICS': 1, 'MISSING-CONSENT': 1, 'MISSING-REGISTRATION': 1, 'MISSING-COI': 1, 'MISSING-FUNDING': 1, 'MISSING-DATA-AVAILABILITY': 1, 'MISSING-AUTHOR-CONTRIB': 1, 'MISSING-REPORTING-GUIDELINE': 1, 'CITATION-WITHOUT-REFERENCE': 1, 'REFERENCE-NEVER-CITED': 2, 'REFERENCE-METADATA-NEEDS-EXTERNAL-CHECK': 1, 'SAMPLE-SIZE-INCONSISTENT': 1, 'FIGURE-ATTRIBUTION-CHECK': 1, 'PII-EMAIL-CHECK': 1, 'OVERCLAIM-LANGUAGE': 1}

| 候选 | 处置 | 关联问题 | 理由 |
|---|---|---|---|
| RC-001 | finding | F02 |  |
| RC-002 | finding | F03 |  |
| RC-003 | finding | F05 |  |
| RC-004 | finding | F04 |  |
| RC-005 | finding | F11 |  |
| RC-006 | finding | F10 |  |
| RC-007 | no_issue | — | 目标期刊投稿指南 v3.2 未要求作者贡献声明；不构成投稿违规，仅可选建议 |
| RC-008 | no_issue | — | 投稿指南未要求在正文写明报告规范名称；CONSORT 条目属于另行核查，不作为稿件问题 |
| RC-009 | finding | F06 |  |
| RC-010 | finding | F07 |  |
| RC-011 | finding | F08 |  |
| RC-012 | finding | F14 |  |
| RC-013 | finding | F01 |  |
| RC-014 | finding | F13 |  |
| RC-015 | no_issue | — | 通讯作者邮箱属于正常出版信息；未发现患者/参与者可识别信息，不构成隐私问题 |
| RC-016 | finding | F12 |  |

## 8. 方法、依据来源与边界

- 流程：`probe_env` → `discover_input` → `extract_docs` → `rule_checks`（确定性候选）→ Agent 通读全文写 `work/findings.json`（逐条核验、定类型/严重度/建议、处置每个候选）→ `validate_findings`（证据落地 + 规则门禁）→ `assemble_outputs` → `validate_outputs`。
- 判断分类：`factual_error`（稿件内部/指南可证的事实错误）｜`norm_violation`（规范/指南违反）｜`evidence_insufficient`（证据/报告不足）｜`suggestion`（建议性意见）｜`pending_review`（待复核）。严重度：critical/major/minor/info；`critical` 仅限已核验的内部矛盾或输入明确指南要求。
- 依据来源：
  - `Abstract vs Methods`（manuscript_internal）Abstract reports 64 randomised participants; Methods reports 60 randomised participants; the two totals cannot both be correct without an explanation. [used by F01]
  - `JG-ETH-1`（input_guideline）Target journal v3.2 requires an ethics approval statement for human-subjects research; the manuscript reports recruiting adults but full-text search finds no ethics/IRB statement. [used by F02] — case.json#journal_guidelines.requirements[0]
  - `JG-ETH-2`（input_guideline）Target journal v3.2 requires an informed-consent statement for human research; no consent wording was found. [used by F03] — case.json#journal_guidelines.requirements[1]
  - `JG-COI-1`（input_guideline）Target journal v3.2 requires a conflict-of-interest statement; none is present in the full text. [used by F04] — case.json#journal_guidelines.requirements[3]
  - `JG-REG-1`（input_guideline）The manuscript describes a randomised trial but reports no registry/registration number. [used by F05] — case.json#journal_guidelines.requirements[2]
  - `NORM-CITE-01`（general_norm）In-text citations and the reference list should correspond [used by F06, F07, F08] — reference/norm_catalogue.json
  - `NORM-STAT-01`（general_norm）Statistical reporting should include uncertainty and effect size [used by F09] — reference/norm_catalogue.json
  - `JG-DATA-1`（input_guideline）Target journal v3.2 requires a data availability statement; none is present. [used by F10] — case.json#journal_guidelines.requirements[4]
  - `NORM-FUND-01`（general_norm）Funding sources should be disclosed [used by F11] — reference/norm_catalogue.json
  - `NORM-FACT-01`（general_norm）Internal factual/arithmetic claims should be consistent across the manuscript [used by F12] — reference/norm_catalogue.json
  - `NORM-COPY-01`（general_norm）Third-party figures, tables, code and data need source and licence/attribution [used by F13] — reference/norm_catalogue.json
  - `NORM-CITE-03`（general_norm）Reference metadata must be verifiable; unverified metadata must be flagged for review [used by F14] — reference/norm_catalogue.json
- 学术不端（造假/抄袭/伪造/重复发表等）需要外部证据与正式调查：文本中只作为 `pending_review` 或提示列出，不在本报告中认定；风格差异不作为违规。

