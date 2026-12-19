# SUBMISSION — 学术规范与合规检查：发现问题，也给出证据

## 好任务

**真实问题**：投稿、结题、答辩或对外发布前，科研人员需要把一份材料按学术规范过一遍：引用是否
真实且格式合规、方法和统计是否交代清楚、涉及人的数据与受限信息是否处理得当、图片与代码的授权
是否清楚、是否符合目标期刊/会议的投稿要求。人工逐条比对耗时易漏；通用 Agent 常在两个极端之间
摇摆——只给一段"建议检查参考文献格式是否规范"的泛泛提醒（报不出具体条目），或大面积误报（把
风格差异、学科惯例判成学术不端）。同时，"没写"常被直接说成"造假/抄袭"，或凭空编造期刊条款、
字数上限与文献元数据。

**为什么值得做**：审查报告要真正进入修改与投稿流程，必须同时做到：每条问题可指回原文具体位置、
依据可独立核对（输入指南条款 / 稿件内部矛盾 / 通用规范 id）、问题类型与严重度区分清楚（事实错误 /
规范违反 / 证据不足 / 建议 / 待复核）、修改建议具体可执行、漏报与误报都受控、无法离线核验的外部
事实只列待复核。本 Skill 用"确定性候选 → Agent 核验分类 → 硬门禁"的流程固化这些要求；平台用固定
3 个案例、基础 Agent vs 加载 Skill 的 Agent 对照（3 次重复）评效果与增益。

**边界**：不做论文润色、代写/代投稿、数据重新分析、实验方案设计；不提供法务意见或伦理委员会正式
意见；不认定学术不端（只作待复核/建议）。

## 好作品

**入口**：`SKILL.md`（合法 `name`/`description` YAML frontmatter；何时用/不适用、12 条硬规则、
运行契约、Step 0–7 可复制命令、输入映射、六检查面清单、类型/严重度/依据矩阵、规则候选处置表、
异常降级、质量自检）。

**文件清单**（文本文件，无二进制/符号链接）：

| 路径 | 内容 |
|---|---|
| `SKILL.md` | 主流程、规则、输入映射、异常处理与自检 |
| `scripts/probe_env.py` | Python/工具/PDF 路线探测 → `work/env.json` |
| `scripts/discover_input.py` | 递归找 `case_id`、`output_contract`、文件清单、状态提示 |
| `scripts/extract_docs.py` | 稿件/指南/补充材料与 case.json 内嵌文本 → `[D# b#### p# §Section]` 可引用语料 + `facts.json`/`case_tables.txt`/`records.json` |
| `scripts/rule_checks.py` | 确定性候选：缺声明（伦理/同意/动物/注册/COI/资助/数据/贡献/局限性/报告规范，按人类/试验/动物条件触发）、编号制与作者—年份引文—文献映射、DOI 待外部核验、摘要 vs 方法样本量、p/CI 近似一致、图表来源、邮箱/参与者标识、占位符、过度表述、内部/跨文档重复文本 → `rule_candidates.json/.txt` |
| `scripts/validate_findings.py` | 硬门禁：类型/严重度/核验/依据一致性（`general_norm` 必须来自规范库、`input_guideline` 要 source、`factual_error` 需 ≥2 引文、`critical` 限制、学术不端措辞限制）、引文逐字定位、缺项检索核验、`review_facets`/六面覆盖、checklist、pending/not_checked 完整性、**每个规则候选必须处置**、建议具体性（拒绝空话） |
| `scripts/assemble_outputs.py` | 生成 `findings.json`（含 outcome/verdict）、`checklist.json`、`evidence.json`、`boundaries.json`、`audit_report.md`、`result.json`（case_id + 契约字段 + 依据来源） |
| `scripts/validate_outputs.py` | 最终独立门禁：文本-only、契约字段存在、finding 规则复审、引文再定位、候选处置覆盖、报告齐项 |
| `scripts/sourcelib.py` / `scripts/locate_evidence.py` | 文本抽取/规范化/逐字定位/缺项核验库；独立证据解析 |
| `scripts/selfcheck.py` | 合成案例端到端 + 13 个负例门禁 |
| `reference/compliance_checklists.md` | 六检查面逐项清单（看什么/证据/误报）、指南拆条方法、额外面 |
| `reference/severity_and_types.md` | 类型—严重度—核验—依据规则 + 算例 + 反例 |
| `reference/false_positives_and_boundaries.md` | 什么不算违规、什么只能待复核、学术不端边界、漏报防护 |
| `reference/norm_catalogue.json` | 通用规范库（19 条：伦理/注册/COI/资助/数据/贡献/引用/格式/元数据/隐私/版权/统计/报告规范/投稿/重复/事实），含范围与误报提示；`general_norm` 唯一允许的 ref 来源 |
| `reference/output_schema.md` | `findings.json` 与全部输出的字段、契约映射、脚本 CLI |
| `templates/findings.template.json` / `templates/checklist.template.json` | 可复制模板 |
| `examples/` | 合成稿件 + 合成指南 + 示例输出（`SELF-AUDIT-01`，明确标注示例） |

**关键设计（逐条对应评分点）**：

- **可交付审查报告**：`audit_report.md` 自动生成"覆盖与状态 → 问题清单 → 逐条详情（位置/原文/
  依据/why/具体修改建议/证据定位）→ 检查清单 → 待复核 → 未检查 → 规则候选处置 → 方法/依据/
  边界"；`findings.json`/`checklist.json`/`boundaries.json` 给机器可读版本。
- **"问题真的成立、依据引对"**：引文必须逐字可定位；缺项必须用具体 `search_terms` 经全文核验
  确实不出现；`general_norm` 只能引用规范库 id（编造 ref 被拒）；`input_guideline` 必须注明输入
  来源；`factual_error` 必须 ≥2 条引文（矛盾双方）或输入指南；`critical` 只允许内部矛盾/输入
  指南强制项；**风格差异不被当作违规**（无指南时只允许建议/不报）。
- **按材料实际风险面逐项检查**：六标准面 + 输入 `review_facets` 全覆盖；每个面在 `checklist` 有
  项；`rule_checks` 扫缺声明/引用/数字/图表/PII/重复/过度表述等；每个规则候选必须处置
  （finding/no_issue/unverifiable/not_applicable/not_checked），防漏报也防直接照单全收。
- **可核验性**：每条证据给 block/page/section/char 定位；`boundaries.json` 汇总每条依据来源与
  引用者；报告逐条展示证据原文与位置；`validate_outputs` 再定位每条引文。
- **使用增益/效率**：固定流程与检查清单、确定性候选发现、自动证据定位与报告渲染、修订建议
  结构化；第二人只需复核有争议项与待复核项。无预置答案、无案例硬编码。
- **创新增益**：规则候选 + 类型/依据/严重度约束 + 规范库 + "不改证据不放过"门禁；把"什么不能
  断言"（学术不端/外部元数据/图像许可/法律裁定）固化成 pending 机制与措辞检查；指南拆条
  （`JG-*`）与稿件逐条映射。
- **可靠体验**：中文+English 触发词；Step 0–7 命令；PDF/DOCX/TXT/MD/JSON/CSV/HTML/JSONL 输入；
  异常表覆盖扫描件、仅摘要、缺页、无指南、参考文献截断、离线元数据、图像来源不明、受限数据、
  超长、部分导入；`status ok/partial/failed`；仅标准库。
- **生态贡献**：规范库、清单、类型/严重度规则、模板、合成示例与 13 个负例自检；公开仓库目录。
- **GitHub 公开链接 +5**：`GITHUB_URL.txt` 指向公开仓库目录（未登录 curl 200）。

**最小调用示例**（合成示例，非正式案例答案）：

```bash
SKILL=/skills/weekly-skill; W=/app/work; O=/app/output; I=/input
python3 "$SKILL/scripts/probe_env.py" --work "$W"
python3 "$SKILL/scripts/discover_input.py" --input "$I" --work "$W"
python3 "$SKILL/scripts/extract_docs.py" --input "$I" --work "$W"
python3 "$SKILL/scripts/rule_checks.py" --work "$W"
# 读 materials.txt / rule_candidates.txt / case_tables.txt → 写 work/findings.json
python3 "$SKILL/scripts/validate_findings.py" --work "$W" --input "$I"
python3 "$SKILL/scripts/assemble_outputs.py" --input "$I" --work "$W" --output "$O"
python3 "$SKILL/scripts/validate_outputs.py" --input "$I" --work "$W" --output "$O"
```

## 好效果

**本地自检（真实执行）**：`python3 scripts/selfcheck.py --work <dir>` 在自造合成案例上跑通全流程，
输出 **`RESULT: PASS (52/52 checks)`**：

- 合成稿件（虚构 RCT，`case_id=SELF-AUDIT-01`）：规则引擎产出 **16 个候选**（缺伦理/同意/注册/
  COI/资助/数据/作者贡献/报告规范、引用 [5] 无条目、[3][4] 未被引用、DOI 待核验、样本量 64 vs 60、
  图注来源、邮箱、过度表述），全部在 `rule_dispositions` 处置（13 个转 finding、3 个判 no_issue：
  作者贡献/报告规范/通讯作者邮箱，演示误报抑制）。
- **14 条 findings**：factual_error 1、norm_violation 6、suggestion 4、evidence_insufficient 1、
  pending_review 2；严重度 major 5 / minor 4 / info 5；15 条逐字引文 + 7 条经全文核验的缺项
  全部可定位/核验；2 个待复核（图注来源、DOI 元数据）、1 个未检查（版权面 Figure 1 来源）→
  输出状态如实为 `partial`。
- **13 个负例全部被拒**：伪造引文、自造规范 id、`factual_error` 仅 1 条引文、通用规范给
  critical、断言学术不端措辞、空话式修改建议、漏处置规则候选、非 verified 无 pending 条目、
  partially_checked 面缺 not_checked、checklist issue 无 finding_ids、outputs 放 PNG、
  缺契约字段、交付件里自造规范 id。
- 示例输出见 `examples/example_output/`。

**诚实边界**：3 个正式隐藏案例的材料/指南未公开，本地只在合成案例上验证流程与规则；未在平台
隐藏案例运行，**无平台分数**；基础 Agent vs Skill Agent 对照由平台生成。离线无法核验 DOI、外部
查重、图像复用与法律/伦理最终裁定——这些一律落在待复核/未检查，不写结论。本包不替代法务意见
或伦理委员会正式意见。
