---
name: academic-compliance-audit
description: 学术规范与合规审查 Skill：对给定论文/科研材料做可复核的合规与质量审查，逐条产出「问题—原文位置—依据—类型—严重度—具体修改建议」，区分事实错误、规范违反、证据不足、建议性意见与待复核；覆盖学术诚信、引用规范、隐私与数据合规、版权与许可、伦理审查、投稿要求六个检查面，并把目标期刊/会议指南拆条映射到稿件。每条判断绑定原文逐字引文或经全文检索确认的缺项；无法离线核实的外部事实（DOI/元数据/是否重复发表/图片复用）只列待复核，绝不认定学术不端或编造条款。触发：「审一下这篇稿子的学术规范/合规问题」「查引用与参考文献对不对」「伦理/知情同意/利益冲突/数据可用性声明缺什么」「目标期刊要求逐条对照」「版权/许可/隐私风险」「给我带位置、依据、严重度和修改建议的审查报告」；输出 findings.json、checklist.json、evidence.json、boundaries.json、audit_report.md 与符合 output_contract 的 result.json。
---

# 学术规范与合规检查：发现问题，也给出证据

把一份稿件/科研材料变成**可交付、可复核的审查报告**：每条问题都有原文位置、可核对依据、
类型与严重度、可执行的修改建议；漏报与误报同样要避免——不把风格差异、学科惯例或个人表述
判成违规，不把"没写"直接说成造假，也不编造期刊条款、文献元数据或实验结果。没查到的/核
不了的，列待复核或未检查并写清原因。

## 何时使用

- 「投稿/结题/答辩前帮我按学术规范过一遍」「审一下引用、伦理、利益冲突、数据可用性」
  「目标期刊要求逐条对照：字数/摘要结构/图表数/参考文献格式/声明类条目」「隐私与版权风险」
  「给我一份逐条有位置、依据、严重度和修改建议的审查报告」。
- 输入：`/input/case.json`、`/input/task.md` 与 `/input` 下材料（稿件全文 PDF/DOCX/TXT/MD，
  投稿指南/checklist/补充材料/图表说明等）。题目可能要求特定 `review_facets`、`finding_types`、
  证据/修改要求；**字段名不固定**，必须读实际文件。

**不适用**：论文润色、代写/代投稿、数据重新分析、实验方案设计；法务意见或伦理委员会的正式
结论；把"可能是学术不端"写成已认定结论。不覆盖与材料无关的领域知识扩展。

## 不可违反的规则

1. **只认输入，不编依据**：稿件原文、指南条款、版本、日期都来自输入；引用通用规范只能用
   `reference/norm_catalogue.json` 里的 id（不得发明条款号/期刊规则/影响因子/审稿周期）；
   目标期刊要求只来自输入提供的指南，并注明来源位置与版本。
2. **每条问题必须有原文位置**：`location.quote` 是稿件逐字引文（可定位到 doc/块/页/节），或
   经全文检索确认的缺项证据（`not_reported` + 具体 `search_terms`，脚本核验这些词不出现）。
   两者都没有就不成立为问题（可放待复核/未检查）。
3. **区分类型**：`factual_error`（稿件内部矛盾或对指南/明确要求的事实错误，必须已核验）｜
   `norm_violation`（违反规范/指南，必须已核验）｜`evidence_insufficient`（该报告/证明的
   内容缺失，基于已核验缺项）｜`suggestion`（建议性意见）｜`pending_review`（无法从输入核实、
   需外部/人工复核）。不能把"没写"当 `factual_error` 或学术不端。
4. **严重度与依据匹配**：`critical` 只用于已核验的稿件内部矛盾或输入明确指南要求的关键缺项
   （basis 必须是 `manuscript_internal` 或 `input_guideline`）；仅凭通用规范（`general_norm`）
   最多 `major`。风格差异、惯例差异一律不是 `critical`/`norm_violation`（除非输入指南明文要求）。
5. **不认定学术不端**：造假/伪造/抄袭/重复发表/学术不端等只能出现在 `pending_review`
   （`verification=needs_external_check|unverifiable`）或建议中；无权威外部核查不得断言。
6. **类型—依据一致性**：`factual_error` 需 `verification=verified` 且 `basis.kind` 为
   `manuscript_internal`（≥2 条逐字引文）或 `input_guideline`；`norm_violation` 需
   `verification=verified` 且依据为规范库/输入指南/稿件内部；`evidence_insufficient` 需已核验
   缺项；`pending_review` 需 `needs_external_check`/`unverifiable`。`external_unverified` 依据
   只能支持 `pending_review`/`suggestion`。
7. **六个检查面都要有覆盖记录**（学术诚信、引用规范、隐私与数据合规、版权与许可、伦理审查、
   投稿要求）：`facets` 写状态与关联问题；`checklist` 逐项写 `issue/no_issue/unverifiable/
   not_applicable/not_checked`；输入给的 `review_facets`/检查项必须覆盖。`not_checked`/
   `partially_checked` 必须在 `not_checked[]` 写原因。
8. **规则候选逐个处置**：先跑 `rule_checks.py` 得到确定性候选；**每个候选**都要在
   `rule_dispositions` 里给出 `finding`（关联 finding 且 finding 标注 `rule_candidate_id`）/
   `no_issue`/`unverifiable`（进待复核）/`not_applicable`/`not_checked`（进未检查）与理由。
   不能漏掉候选，也不能把候选不经验证直接当问题（误报同样扣分）。
9. **修改建议要具体可执行**：写清改哪句/补什么（委员会+批准号、注册号、DOI、图注许可、
   重排编号、报告 CI 等），不写"建议进一步检查完善"式空话（校验会拒绝）。
10. **待复核与边界**：`verification != verified` 的问题必须有 `pending_review` 条目（写清
    `reason` 与还需要什么 `needed`）；`limits` 写清材料范围、离线无法核验的内容、未做的
    外部查重/图像检查；报告声明"非法务意见、非伦理委员会正式意见"。
11. **不预置答案、不提交**：3 个固定案例从真实输入运行；示例只是接口演示。只写 `/app/work`、
    `/app/output`，不改输入，不改脚本让校验通过。
12. **诚实状态**：`ok`（全部检查面完整核查）/`partial`（有部分检查/未检查项或解析错误）/
    `failed`（无材料可读），由脚本按实情填写。

## 运行契约

| 项 | 约定 |
|---|---|
| Skill 目录 | `/skills/weekly-skill`（`SKILL.md`、`scripts/`、`reference/`、`templates/`、`examples/`） |
| 输入 | `/input/case.json`、`/input/task.md`、`/input` 下稿件与指南/材料（PDF/DOCX/TXT/MD/JSON/CSV/HTML…） |
| 工作目录 | `/app/work`；输出目录 `/app/output` |
| 预算 | 64 次模型请求、900 秒、每次响应 16384 token；先落诚实部分结果再迭代 |
| 资源限制 | 提交包只放文本（≤50 文件、单文件 ≤500KB、总计 ≤2MB、无符号链接）；脚本仅 Python 3 标准库（PDF 提取按需 pdftotext/pypdf/PyMuPDF/pdfplumber） |
| 标准输出 | `findings.json`、`checklist.json`、`evidence.json`、`boundaries.json`、`audit_report.md`、`result.json`；`result.json` **必含 `case_id` + `output_contract` 每个字段（值为相对路径）** |
| 状态 | `ok` / `partial` / `failed` |

## 工作流（命令可直接复制）

```bash
SKILL=/skills/weekly-skill; W=/app/work; O=/app/output; I=/input
mkdir -p "$W" "$O"
```

### Step 0 — 环境与输入侦察（1–2 步）

```bash
python3 "$SKILL/scripts/probe_env.py" --work "$W"
python3 "$SKILL/scripts/discover_input.py" --input "$I" --work "$W"
```

记下 `CASE_ID`、`OUTPUT_CONTRACT`、`INPUT_FILES`、`STATE_HINTS`。完整读 `$I/task.md`：本题的
检查面（`review_facets`）、要求的 finding 类型、证据/修改要求、目标 venue 或指南版本可能在
这里。**必须读稿件全文，不只读摘要**。

### Step 1 — 抽取全部材料

```bash
python3 "$SKILL/scripts/extract_docs.py" --input "$I" --work "$W"
```

输出 `$W/materials.txt`（`[D# b#### p# §Section]` 块锚定全文，文件与 case.json 内嵌文本）、
`$W/materials.json`、`$W/source_index.json`、`$W/case.pretty.json`、`$W/facts.json`、
`$W/case_tables.txt`（指南/检查项等对象列表 + 标量叶子）、`$W/records.json`。看 `DOCUMENTS`、
`ERRORS`；PDF 无文本层时按"异常与降级"处理（OCR 或标 unknown，不猜内容）。

### Step 2 — 跑确定性规则候选

```bash
python3 "$SKILL/scripts/rule_checks.py" --work "$W"
```

读 `$W/rule_candidates.txt`（或 `rule_candidates.json`）。它只产出**候选**（带逐字引文或
已核验的未报告检索词），不做判定：

- 缺声明类（伦理批准/知情同意/动物伦理/试验注册/COI/资助/数据可用性/作者贡献/局限性/
  报告规范；按人类研究、试验、动物研究条件触发）；
- 引用—参考文献对应（编号制/作者—年份；正文引用无条目、条目未被引用、无参考文献节）；
- 参考文献 DOI/元数据需外部核验（只提示）；
- 摘要 vs 方法样本量不一致、p 值 vs 置信区间近似不一致；
- 图表题注缺少来源/许可提示；邮箱/参与者标识符 PII 提示；占位符；过度表述；内部/跨文档重复文本。

### Step 3 — 通读全文，建立检查面覆盖与问题清单

读 `$W/materials.txt`、`$W/case_tables.txt`（指南条款、review facets、输出契约）与 task.md。
先列出**目标 venue 的指南条款**（若有）：逐条给出 `JG-*` 编号、原文要求与来源
（`case.json#路径` 或 `file#…`），再映射到稿件：满足 / 缺失 / 超限 / 冲突 / 不可核验。
没有指南时，投稿要求面用通用规范（`NORM-ITAL-01` 等）且只写可核验项，不编造字数/费用/时限。

### Step 4 — 写 `work/findings.json`

按 `reference/output_schema.md` 与 `templates/findings.template.json`：

- `scope`（审了什么/范围/方式）、`facets[]`（六标准面 + 额外面；状态、finding_ids、notes）、
  `findings[]`（id/facet/type/severity/title/location/why/revision/basis/verification/
  confidence/supporting_evidence/rule_candidate_id）、`checklist[]`（逐项检查结果）、
  `pending_review[]`、`not_checked[]`、`rule_dispositions[]`（覆盖每个 `RC-*`）、`limits[]`。
- 每个 finding 的 `location.quote` 从 `materials.txt` 逐字复制；缺项类问题在
  `supporting_evidence` 写 `{"id":"E1","not_reported":true,"search_terms":[...]}`（可复用
  规则候选里的检索词，或更具体的同义短语）。
- `basis`：`{"kind": "input_guideline|manuscript_internal|general_norm|external_unverified", "ref": "...", "source": "...", "explanation": "..."}`。
  `general_norm` 的 `ref` 必须是 `reference/norm_catalogue.json` 里的 id；`input_guideline`
  必须写 `source`（指南在输入中的位置）；`manuscript_internal` 至少 2 条引文（矛盾双方）。
- 规则候选要么转成 finding（并写 `rule_candidate_id`），要么在 `rule_dispositions` 里给
  `no_issue`/`unverifiable`/`not_applicable`/`not_checked` + 理由。**漏处置会被校验拒绝。**

### Step 5 — 校验 findings

```bash
python3 "$SKILL/scripts/validate_findings.py" --work "$W" --input "$I"
```

输出 `$W/evidence.json`（逐条证据定位/缺项核验）与 `$W/findings.validated.json`。`RESULT: FAIL`
时按 `ERROR:` 修 `findings.json`（或补读原文/补引文/降为待复核/补处置），不要改门禁。

### Step 6 — 组装并做最终门禁

```bash
python3 "$SKILL/scripts/assemble_outputs.py" --input "$I" --work "$W" --output "$O"
python3 "$SKILL/scripts/validate_outputs.py" --input "$I" --work "$W" --output "$O"
```

`assemble_outputs.py` 生成 `findings.json`、`checklist.json`、`evidence.json`、
`boundaries.json`、`audit_report.md`、`result.json`（含 `case_id` + 契约字段）并打印
`RESULT: PASS`。`validate_outputs.py` 独立复查：文本-only、契约字段、类型/严重度/依据规则、
引文再定位、候选处置覆盖、待复核/未检查完整性、报告齐项。

### Step 7 — 收尾

- `facets` 中任何 `partially_checked`/`not_checked` 都要有 `not_checked[]` 条目；`limits` 写清
  离线无法做的核验（DOI/查重/图像）与未覆盖范围。
- 如需额外产物（task.md 要求），按 `output_contract` 文件名写入 `/app/output`；**不要放
  PNG/PDF/DOCX 到提交包**（图示放 `/app/work` 并在报告引用路径）。
- 先保存已有结果（即使 `partial`）再迭代。

## 输入映射（字段名不固定时怎么做）

`extract_docs.py` 把每个有文本的输入文件与 case.json 中内嵌的文本记录都变成 `D#` 文档；
`materials.json` 的 `path` 显示来源。`records.json` 汇总结构化记录；`case_tables.txt` 展开
对象列表与标量。据此：

| 需要的内容 | 常见位置（以实际读到的为准） |
|---|---|
| 稿件全文 | 输入文件（PDF/DOCX/TXT/MD）或 `manuscript`/`paper`/`text`/`full_text`/`article`/`content` 字段 |
| 目标期刊/会议指南 | `journal_guidelines`/`guidelines`/`submission_requirements`/`author_instructions`/`requirements[]`（含版本/日期）或独立文件 |
| 检查面/要求 | `review_facets`/`focus_areas`/`checklist`/`review_items`/`finding_types`/`evidence_requirements`/`revision_requirements`；task.md |
| 补充材料/图表/数据 | 其它文件或 `figures`/`tables`/`supplementary`/`data` 字段 |
| 输出契约 | `output_contract`（脚本递归查找并打印字段）；task.md 的交付要求 |
| 状态/边界 | `partial`/`not_imported`/`errors`/`status`/`available`（`discover_input` 打印 `STATE_HINTS`） |

规则：

- 输入若指定了 `review_facets` 或检查项（可能不是标准六面），**以输入为准**：在 `facets`
  与 `checklist` 中逐条覆盖，必要时加自定义面（如 `facts`、`statistics`、`methods`）。
- 若输入给的是"短摘录"还是"全文"：以实际文本为准；只有摘要时不能评"全文缺某声明"（不能把
  摘要没写伦理当违规），把相应检查记为 `not_checked`/`unverifiable` 并在 limits 说明。
- 同一材料多版本（草稿/修订稿）：以 task.md 指定版本为准，默认以最新/完整版本；在 scope 写明。
- `output_contract` 字段名不是默认文件名时，脚本按字段语义映射（见 `reference/output_schema.md`）。

## 检查面清单（要点；详见 `reference/compliance_checklists.md`）

1. **学术诚信 `academic_integrity`**：数据/图像复用与重复发表；署名与致谢、作者贡献；利益
   冲突；基金披露与资助方角色；文本/数据重复。没有外部查重证据时只列待复核/建议。
2. **引用规范 `citation`**：正文引用与参考文献一一对应（编号制/作者—年份）；被引文献是否
   真实存在、元数据一致（离线不可核验 → 待复核）；正文论断与所引文献对应（引而不证/张冠李戴
   → 需读原文，缺外部全文时待复核）；格式一致性（按输入指南版本；无指南时仅风格建议）。
3. **隐私与数据合规 `privacy_data`**：可识别个人信息（姓名/邮箱/电话/证件号/精确出生日期/
   地址/参与者编号）；受限/未公开数据与授权/伦理依据；数据可用性声明；脱敏建议。**通讯作者
   邮箱/单位属正常出版信息，不单独判违规**。
4. **版权与许可 `copyright`**：图表/图片/代码/数据集的来源标注、许可类型（CC BY、copyright、
   permission）、复用条件；缺来源时先确认是否原创（原创则 no_issue；不确定则待复核）。
5. **伦理审查 `ethics`**：人类研究伦理批件/豁免；知情同意/豁免；动物伦理与 3R；风险获益
   表述与实际设计一致；试验注册（前瞻性干预试验）；数据二次使用的授权。
6. **投稿要求 `submission`**：把目标指南拆成可核对条目（字数/摘要结构/图表数/参考文献风格/
   必需声明/文件格式/匿名评审要求等），逐条映射：满足/缺失/超限/冲突/不可核验，注明指南
   版本与日期、来源位置。**指南未提供时不得编造超限阈值**，记 `unverifiable`/`not_checked`。
7. 额外面（按输入或材料实际）：`facts`（内部数字/单位/时间/分组一致）、`statistics`（效应量、
   不确定性、方法、多重比较、缺失数据）、`methods`（报告规范条目）、`language`（仅当指南
   明文要求）、`other`。

## 类型、严重度与依据（要点；详见 `reference/severity_and_types.md`）

- **类型**：`factual_error`（已核验的事实/数字矛盾或对明确要求的事实错误）｜`norm_violation`
  （已核验的规范/指南违反）｜`evidence_insufficient`（该报告/证明的内容缺失，已核验缺项）｜
  `suggestion`（建议性改进，不算违规）｜`pending_review`（需外部/人工复核，不能下结论）。
- **严重度**：`critical`（已核验的关键矛盾/输入指南强制项缺失，实质影响可信度/合规）｜
  `major`（重要规范缺失或实质缺陷）｜`minor`（局部/格式/次要声明缺失）｜`info`（建议/提示）。
  `critical` 只能配 `verification=verified` 且 `basis.kind` 为 `manuscript_internal`/
  `input_guideline`。
- **核验状态**：`verified`（已由原文/输入指南核实）｜`needs_external_check`（需联网/外部
  权威核验）｜`unverifiable`（当前材料无法核验）。非 `verified` 必须进 `pending_review`。
- **依据种类**：`input_guideline`（输入提供的期刊/会议/机构指南条款，带 source）｜
  `manuscript_internal`（稿件内部矛盾/对自身声明的核对，≥2 条引文）｜`general_norm`（通用
  学术规范，仅限 norm_catalogue.json 的 id）｜`external_unverified`（外部未核验，仅支持
  待复核/建议）。

## 规则候选处置（反漏报/反误报）

`rule_checks.py` 的候选不是结论。逐条处置示例：

| 候选 | 可能的正确处置 |
|---|---|
| `MISSING-ETHICS`（人类研究） | 转 `norm_violation`/`factual_error`（依指南强制性与核验方式）；若声明在输入的另一文件/title page → 改引文处并标 no_issue，附理由；若只给摘要 → no_issue 或 not_checked（摘要不代表全文） |
| `MISSING-AUTHOR-CONTRIB` | 指南未要求 → `no_issue`；指南要求 → finding |
| `PII-EMAIL-CHECK`（通讯作者邮箱） | 正常出版信息 → `no_issue`（写明未发现患者标识符）；若含患者/参与者标识符 → finding/待复核 |
| `FIGURE-ATTRIBUTION-CHECK` | 图注无来源：作者原创 → `no_issue`；第三方素材或未知 → 待复核/规范违反（需证据）；有来源与许可 → `no_issue` |
| `REFERENCE-METADATA-NEEDS-EXTERNAL-CHECK` | 离线不可核验 → 待复核（`pending_review`）或 `unverifiable` 处置，不断言错误 |
| `REFERENCE-NEVER-CITED` | 编号/作者—年份解析确认未被引用 → 建议性 finding；若文中有替代引用形式（上标/范围）→ `no_issue` |
| `CITATION-WITHOUT-REFERENCE` | 确认无对应条目 → finding；若参考文献在补充文件/被截断 → `not_checked`/待复核 |
| `SAMPLE-SIZE-INCONSISTENT` | 读双方语境：确为同一口径矛盾 → `factual_error`；不同分析集 → `no_issue` 或在 finding 说明 |
| `P_VALUE_CI_MISMATCH` | 核对检验/区间类型：确矛盾 → `factual_error`；不同端点/多组 → `no_issue` |
| `OVERCLAIM-LANGUAGE` | 最多 `suggestion`（过度表述），不是学术不端 |
| `POSSIBLE-DUPLICATE-*` | 缺外部查重 → 待复核，不写"抄袭/重复发表"定论 |

## 异常与降级

| 情形 | 处理 |
|---|---|
| PDF 无文本层/扫描件 | `extract_docs` 报 "no extractable text" → 用平台 PDF 渲染/OCR；仍无法读 → 记 `not_checked`/`unverifiable` + limits，不猜内容 |
| 仅有摘要/短摘录 | 不能因摘要未写伦理/COI/数据声明而判违规；把相应项标 `unchecked`/`unverifiable`（注明仅摘要） |
| 缺页/截断 | 只就可见部分检查；缺页项标 `partially_checked`/`not_checked` 并写原因 |
| 未提供目标指南 | 投稿要求面只做通用可核验项；字数/图表数/费用/时限等标 `unverifiable`/`not_checked`，不编造 |
| 引用/参考文献在补充文件或被截断 | 引用检查标 `unchecked` 或待复核，不据残缺列表判"编造文献" |
| 引用元数据无法离线核验 | 一律 `pending_review`/`unverifiable`，不认定假文献/抄袭 |
| 图表/图片无法解析或来源不明 | 标待复核（需作者确认原创或提供许可）；不做图像复用/图像取证结论 |
| 涉及受限数据/隐私 | 描述风险与所需授权/脱敏，不下法律结论；把法律/伦理裁定列为"需机构确认" |
| 材料自相矛盾 | 作为 `factual_error`（≥2 条逐字引文）或 `evidence_insufficient`；在 why 说明影响 |
| 超长稿件 | 先分块读完全文再审查；四类声明的全文检索由脚本保证；列表过长时聚焦主要问题但候选必须全部处置 |
| 输入是部分导入/错误状态 | 在 `limits`/`not_checked` 写明（只覆盖已提供材料），不声称已检查未提供部分 |
| 工具/解析失败 | 不假装成功；记录 `not_checked`/`unverifiable` 与 limits，保留已完成结果 |

## 输出文件

| 文件 | 内容 |
|---|---|
| `findings.json` | `case_id`、`scope`、`outcome`（verdict/计数/各面状态）、`facets`、`findings`（类型/严重度/位置/依据/why/revision/verification/证据引用）、`checklist`、`pending_review`、`not_checked`、`rule_dispositions`、`basis_sources`、`limits`、`summary`、`sources` |
| `checklist.json` | 检查面状态、逐项检查结果、待复核/未检查、规则候选计数与处置 |
| `evidence.json` | 证据登记表：每条 `evidence_id`（`F##:loc`、`F##:s#`）、quote 或 search_terms、status、locator（block/page/section/char offsets） |
| `boundaries.json` | 审查范围、依据来源（指南/规范全文与 used_by）、待复核、未检查、limits、核验政策、免责声明 |
| `audit_report.md` | 人读报告：覆盖与状态、问题清单、逐条问题详情（位置/依据/建议/证据定位）、检查清单、待复核、未检查、规则候选处置、方法与局限 |
| `result.json` | `case_id`、`status`、`summary`、`sources`、`uncertainty`、`change_records`、`run`，以及 `output_contract` 每个字段→相对路径（另含 `output_files`） |

## 质量自检清单（提交前）

- [ ] `validate_outputs.py` 输出 `RESULT: PASS`；outputs 只有文本文件。
- [ ] 每条 finding 有 `location.quote` 或已核验缺项证据；`factual_error` 有 ≥2 条逐字引文（或输入指南依据）；
      `norm_violation`/`evidence_insufficient` 均 verified；`pending_review` 有 pending 条目。
- [ ] `general_norm` 只用规范库 id；`critical` 仅限内部矛盾/输入指南；无学术不端定论。
- [ ] 六标准面 + 输入要求的面都在 `facets` 与 `checklist` 有覆盖；`not_checked`/`partially_checked`
      有原因；`limits` 写清离线无法核验项。
- [ ] `rule_dispositions` 覆盖全部 `RC-*`，finding 回链 `rule_candidate_id`；无漏处置。
- [ ] 修改建议具体（含补什么/改哪句），无"建议进一步检查完善"式空话。
- [ ] `result.json` 含 `case_id` + `output_contract` 所有字段且文件存在；报告含各节与所有 finding id。

## 最小调用示例（合成示例，非正式案例答案）

```bash
SKILL=/skills/weekly-skill; W=/app/work; O=/app/output; I=/input
python3 "$SKILL/scripts/probe_env.py" --work "$W"
python3 "$SKILL/scripts/discover_input.py" --input "$I" --work "$W"
python3 "$SKILL/scripts/extract_docs.py" --input "$I" --work "$W"
python3 "$SKILL/scripts/rule_checks.py" --work "$W"
# 读 materials.txt + rule_candidates.txt + case_tables.txt，写 work/findings.json
python3 "$SKILL/scripts/validate_findings.py" --work "$W" --input "$I"
python3 "$SKILL/scripts/assemble_outputs.py" --input "$I" --work "$W" --output "$O"
python3 "$SKILL/scripts/validate_outputs.py" --input "$I" --work "$W" --output "$O"
```

示例输入：`examples/synthetic_case/`（合成稿件 + 合成投稿指南）；示例输出：
`examples/example_output/`（`case_id=SELF-AUDIT-01`，**合成示例**）。复现：
`python3 scripts/selfcheck.py --work /tmp/audit-selfcheck`。

## 参考资源

- `reference/compliance_checklists.md`：六个检查面的逐项清单、目标指南拆条方法、按材料类型
  的必查项与常见误报防护。
- `reference/severity_and_types.md`：类型/严重度/核验状态/依据的判定规则与算例。
- `reference/false_positives_and_boundaries.md`：什么不算违规、什么只能待复核、学术不端的
  边界、外部核验清单。
- `reference/norm_catalogue.json`：可用作 `general_norm` 依据的通用规范条目（id/文本/范围/
  典型严重度/误报提示）。
- `reference/output_schema.md`：`findings.json` 与最终输出的字段与示例、脚本 CLI。
- `templates/`：findings / checklist 模板；`examples/`：合成案例与输出。
