# SUBMISSION — 文献研究质量评价：找到文献，也保留筛选依据

## 好任务

**真实问题**：判断一篇文献"靠不靠谱"不能停在"设计合理、样本适中、结论可靠"。研究者需要的是：
每一类质量维度（研究设计与执行、样本与抽样、测量与结局、统计分析、报告完整性）有明确判断；
每个判断能指回原文的具体句子/页/节；原文没报告的内容被诚实标成"证据不足"而不是补一个合理
判断；总体等级能从各维度按固定阈值解释出来；同批文献的检索范围、逐条查询来源、纳入/排除
理由、重复版本和缺口都有记录，第二个人能按记录复核出可比结论。这类工作现在大多靠个人经验，
同一篇文献的维度划分、证据选取和风险等级常常对不上；现有 Agent 又容易复述摘要、给等级不给
证据、缺证据时靠"看起来合理"补齐。

**为什么值得做**：这类评价要进入真实科研流程（系统综述筛选、内部评审、投稿前自查、证据
审计），就必须可复核、可复算、可追溯。本 Skill 把"证据绑定 → 维度判断 → 确定性分级 → 检索/
筛选/去重留痕 → 复核记录"固化为可重复流程；平台用固定 3 个案例、基础 Agent vs 加载 Skill 的
Agent 对照（3 次重复）评效果与增益。它不替代同行评审、事实核验或临床/政策决策。

## 好作品

**入口**：`SKILL.md`（合法 `name`/`description` YAML frontmatter；何时用/不适用、12 条不可
违反规则、运行契约、Step 0–7 可复制命令、输入映射指南、证据契约、分级规则、异常与降级、
质量自检）。读取后可独立照做；所有领域知识都来自输入文件，不预置答案。

**文件清单**（文本文件，约 120 KB，无二进制/符号链接）：

| 路径 | 内容 |
|---|---|
| `SKILL.md` | 主流程、规则、输入映射、异常处理与自检 |
| `scripts/probe_env.py` | Python/工具/PDF 提取路线探测 → `work/env.json` |
| `scripts/discover_input.py` | 递归定位 `case_id`、`output_contract`、文件清单、状态提示（partial/not_imported/errors…） |
| `scripts/extract_docs.py` | 全部材料（PDF/DOCX/TXT/MD/JSON/CSV/HTML/JSONL）与 case.json 内嵌文献/记录/视图 → `[D# b#### p# §Section]` 可引用语料；`facts.json`/`case_tables.txt`/`records.json` |
| `scripts/locate_evidence.py` | 逐字引文定位（支持省略号分段、引号/空白规范化、大小写回退）与"未报告"检索核验 |
| `scripts/grade_appraisal.py` | 证据最低要求、四类核心维度、abstract-only/unknown 规则校验；确定性计算总体风险/可信度/证据覆盖/报告完整性/可纳入综合 |
| `scripts/assemble_outputs.py` | 检索轨迹与复核记录校验、契约字段映射、生成 `quality_appraisal.json`/`evidence.json`/`retrieval_trace.json`/`review_log.json`/`appraisal_report.md`/`result.json` |
| `scripts/validate_outputs.py` | 最终门禁：文本-only、`case_id`+契约字段存在、维度/等级重算一致、证据再定位、轨迹合规、报告齐项 |
| `scripts/sourcelib.py` / `scripts/trace_rules.py` | 文本抽取/规范化/定位库；检索轨迹与部分导入诚实性规则库 |
| `scripts/selfcheck.py` | 合成案例端到端 + 11 个负例门禁 |
| `reference/quality_dimensions.md` | 四类核心维度定义、判断锚点、RCT/队列/病例对照/横断面/诊断/系统综述/临床前/建模/病例报告/定性检查点与报告规范 |
| `reference/evidence_contract.md` | 逐字引文、未报告项检索词、定位字段、多语言/图表规则 |
| `reference/grading_rules.md` | 总体风险、可信度、覆盖、完整性、可纳入综合的精确规则与算例 |
| `reference/output_schema.md` | 中间/最终 JSON schema、契约映射、脚本 CLI |
| `templates/*.json` | `appraisal` / `retrieval_trace` / `review_log` 模板 |
| `examples/` | 合成案例输入 + 示例输出（`case_id=SELF-QA-01`，明确标注示例） |

**关键设计（逐条对应评分点）**：

- **评价表而非摘要复述**：每篇必须写四类核心维度 + 类型检查点 + 报告条目，每个判断带
  `rationale` 与证据引用；`appraisal_report.md` 自动渲染成"维度—判断—理由—证据—等级"表。
- **证据真实可定位**：每条判断绑定逐字引文（脚本给出 doc/block/page/section/char offsets）
  或经全文检索确认的未报告项（必须给具体 `search_terms`，命中原文即失败）。`validate_outputs`
  会重新定位每条引文；缺证据时 `low_concern`/`high_concern` 直接拒绝，强制弃权为 `unclear`。
- **缺证据可弃权**：摘要-only 禁止 `low_concern`、总体不得 low、可信度强制 low；`scope=unknown`
  强制 `unclear`；`unclear` 必须写清缺什么。这就是题面要求的"不补造、承认证据不足"。
- **分级可解释、可复算**：总体风险由维度判断按固定阈值计算（任一 high→high；否则任一 some→
  some_concerns；…；abstract-only 修正），带 `high_risk_drivers`/`some_concern_drivers`/
  `unclear_drivers` 与 `threshold_rule`；`validate_outputs` 重算比对，手改等级会被拒绝。
- **检索/筛选/去重/缺口可追溯**：`retrieval_trace.json` 强制研究问题、范围、查询式+来源+
  provenance、候选（标题/语言/版本/来源/定位/决定/相关性/理由/缺失字段）、重复组（views+
  依据+规范视图）、缺口、覆盖、限制；候选 DOI/PMID 若不是原样出现在输入中会被判为伪造。
- **部分导入要诚实**：`discover_input` 摘录 `import_states`/`partial`/`not_imported`/`errors`
  等状态；若输入显示部分导入，`coverage.complete=true` 或完全不提 partial 会被拒绝。
- **复核入口与判据沉淀**：`review_log.json` 记录复核状态、条目（目标/记录判断/分歧/裁决）、
  未决分歧、`rule_updates`（change+reason+status）；没有独立复核时如实写
  `not_human_reviewed` + 局限，脚本拒绝伪造 `human_reviewed`。
- **可复用/生态**：量表、证据契约、分级规则、schema、模板、合成示例与自检脚本齐全；无案例
  硬编码，输入 schema 不固定时由 Agent 按 SKILL 的"输入映射"将材料映射进 `appraisal.json`
  并标来源；脚本仅用 Python 3 标准库（PDF 提取按需调用 pdftotext/pypdf/PyMuPDF/pdfplumber
  并在报告中标注实际路线）。

**最小调用示例**（合成示例，非正式案例答案）：

```bash
SKILL=/skills/weekly-skill; W=/app/work; O=/app/output; I=/input
python3 "$SKILL/scripts/probe_env.py" --work "$W"
python3 "$SKILL/scripts/discover_input.py" --input "$I" --work "$W"
python3 "$SKILL/scripts/extract_docs.py" --input "$I" --work "$W"
# 读 materials.txt / case_tables.txt → 写 work/appraisal.json
python3 "$SKILL/scripts/grade_appraisal.py" --work "$W"
# 写 work/retrieval_trace.json、work/review_log.json
python3 "$SKILL/scripts/assemble_outputs.py" --input "$I" --work "$W" --output "$O"
python3 "$SKILL/scripts/validate_outputs.py" --input "$I" --work "$W" --output "$O"
```

## 好效果

**本地自检（真实执行）**：`python3 scripts/selfcheck.py --work <dir>` 在自造合成案例
（虚构 RCT 全文 + 摘要-only 队列；含部分导入状态）上跑通全流程，输出 **`RESULT: PASS (39/39 checks)`**：

- 合成 RCT（全文）：四类核心维度 `some_concerns` → 总体 `some_concerns`、可信度 `high`、证据
  覆盖 1.00、报告完整性 5/7=0.714、可纳入综合 true；12 条逐字引文 + 3 条未报告项全部可定位/
  核验（`D1:E01` 等带 block/page/section 定位）。
- 摘要-only 队列：四类核心 `unclear` → 总体 `unclear`、可信度 low、可纳入综合 false；
  总状态如实为 `partial`（因部分导入 + 摘要-only）。
- 证据门禁负例全部被拒（11 项）：伪造引文、用"未报告"独自支持 low、abstract-only 给 low、
  未报告检索词其实命中原文、引用不存在的证据、候选 DOI 不在输入中、部分导入却声称
  `coverage.complete=true`、无记录却声称 `human_reviewed`、outputs 放 PNG、手改总体等级、
  缺 output_contract 字段。
- 示例输出见 `examples/example_output/`（`result.json`、`quality_appraisal.json`、
  `evidence.json`、`retrieval_trace.json`、`review_log.json`、`appraisal_report.md`）。

**诚实边界**：3 个正式隐藏案例的输入 schema/内容未公开，本地只在合成案例上验证流程与规则；
未在平台隐藏案例运行，**没有平台分数**；基础 Agent vs Skill Agent 的对照由平台生成。本包不
声称任何基准分数，也不替代同行评审/事实核验/临床或政策决策。
