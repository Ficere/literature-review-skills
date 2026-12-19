# SUBMISSION — 深度研究与文献综述：综合证据，也说明边界

## 好任务

**真实问题**：深度研究与文献综述的失败很少是"没写够"，而是**边界和出处说不清**：研究问题
没操作化、纳排标准事后拼凑、引文找不到原文位置、数字来源不明、"材料说没说"和"我推断"
混在一起、来源冲突被静默抹平、材料缺口被一句"值得进一步研究"带过。读者（审稿人/同事/复核
者）无法从结论回到具体材料去核对。本 Skill 针对的正是这类任务：给定一组科研材料
（PDF/DOCX/TXT/JSON/CSV，例如 9 个来源/10 条记录）和一个研究问题，交付**有协议、有定位、
有边界**的综述与证据矩阵。

**为什么值得做**：综述结论要能进入真实科研流程（开题、立项、写作前的证据盘点），必须做到
可复核：每条事实/数字能回到原文块；推断有 warrant 与限制；冲突保留并解释；空白单列；同一
输入由第二个人按同一协议与校验脚本能复跑。平台用 3 个固定案例、基础 Agent vs Skill Agent
对照（每条件 3 次重复）评价实际效果、使用增益、创新、体验与生态；本包把这些要求固化成
"先协议 → 抽取 → 证据矩阵 → claim 台账 → 硬校验 → 组装"的可重复流水线。

**边界**：不联网检索、不补造文献/数据；不运行实验、不做统计建模；不写最终同行评议或临床/
政策建议。材料未覆盖的问题只写为未知/空白。

## 好作品

**入口**：`SKILL.md`（合法 `name`/`description` YAML frontmatter；触发条件、不变量、运行
契约、Step 0–7 可复制命令、三类 claim 规则、异常处理、限制、自检）。

**文件清单**（文本文件，无二进制、无符号链接；≤50 文件/≤500KB 单文件/≤2MB）：

| 路径 | 作用 |
|---|---|
| `SKILL.md` | 主流程、规则、异常处理、输出契约 |
| `scripts/probe_env.py` | 探测 PDF/DOCX 抽取路线（pdftotext>pypdf>fitz>pdfplumber>builtin） |
| `scripts/discover_input.py` | 盘点 `/input`、读 `case.json`/`task.md`、把任意形态的 `output_contract` 规范成"字段→候选文件名" |
| `scripts/extract_sources.py` | 全部输入→可定位块 `S01.B003`（PDF 按页、CSV 按行、JSON 按记录、文本按段），写 `sources.json`/`sources.txt`/`extraction_report.json` |
| `scripts/validate_evidence.py` | 硬门禁：引文逐字、数字接地/derived、材料覆盖、协议完整、fact/inference/unknown 规则、冲突/空白/不确定性字段 |
| `scripts/assemble_outputs.py` | 生成 `review.md`、`evidence_matrix.csv/.json`、`protocol.json`、`claims.json`、`uncertainty.json`、`verification_report.json`、`sources_manifest.json`、`result.json`；按契约字段写文件 |
| `scripts/drslib.py` | 文本规范化（空白/引号/连字符/NFKC）、引文匹配、数字 token、分块、哈希、JSON 读写 |
| `scripts/selfcheck.py` | 合成案例端到端自检（31 项，含负例） |
| `reference/schemas.md` | protocol/evidence/claims/综述/result 的 schema 与字段规则 |
| `reference/method.md` | 抽取定位、筛选决策、综合与冲突处理、置信度、数字核对方法 |
| `reference/quality_checklist.md` | 交付前逐项质量清单 |
| `templates/*.json` | protocol / evidence / claims 模板 |
| `examples/` | 合成输入与示例输出（明确标注示例，非正式案例答案） |

**关键设计**：

1. **先协议后结论**：`protocol.json` 强制研究问题、范围、纳入/排除标准（`I1/E1` 可被引用）、
   判定规则、检索/筛选阶段、证据字段；`evidence.json` 的 record 必须引用协议标准 id。
2. **逐字引文门禁**：所有 `block_id + quote` 由 `validate_evidence.py` 在抽取的原文块中做规范化
   逐字匹配；伪造/改写引文直接失败。定位到页/段/行/JSON 项/CSV 行。
3. **数字接地**：claim 中每个数字必须出现在引用块原文，或列入 `derived`（`value`+可核对
   `formula`，支持 `count(records where …)` 这类计数）；防止"凭印象写效应量"。
4. **来源全覆盖**：任何材料文件没有进入 records 或 `screening_log` → `E_COVERAGE` 失败，避免
   "只挑顺手的来源"。
5. **三类分开**：`fact` 需可核验 support（或 derived 计数）；`inference` 需 premises+warrant；
   `unknown` 需 why_unknown；`conflicts` 需 resolution；`uncertainty` 至少 1 条并尽量写 handling。
6. **通用契约映射**：`output_contract` 是 dict/list/string 均可；字段名或候选文件名按语义
   映射到综述/矩阵/协议/claims/uncertainty，并在 `result.json` 顶层回填每个契约字段。
7. **可复用**：无案例硬编码；脚本仅标准库；PDF/DOCX 多级回退；抽取出问题会出现在
   `extraction_report.json` 并要求写进不确定性/限制，不静默跳过。

**最小调用**（合成示例见 `examples/`）：

```bash
SKILL=/skills/weekly-skill; W=/app/work; O=/app/output; I=/input
mkdir -p "$W" "$O"
python3 "$SKILL/scripts/probe_env.py" --work "$W"
python3 "$SKILL/scripts/discover_input.py" --input "$I" --work "$W"
python3 "$SKILL/scripts/extract_sources.py" --input "$I" --work "$W"
# 读 sources.txt / case.json，写 work/protocol.json
# 写 work/evidence.json（逐条 record + block_id/quote）
# 写 work/claims.json（fact/inference/unknown/conflicts/gaps/uncertainty）
python3 "$SKILL/scripts/validate_evidence.py" --work "$W"
python3 "$SKILL/scripts/assemble_outputs.py" --input "$I" --work "$W" --output "$O"
```

**适用条件**：输入是给定材料（任何含文本的格式），输出契约含综述/证据矩阵/协议等；若输入
还要求外部联网检索，则不适用（不联网）。输出契约的字段名不确定时由 `discover_input.py`
按候选文件名/语义映射；仍无法映射的字段按综述/矩阵等默认语义写文件并在 `result.json` 回填。

## 好效果

**本地真实执行证据**（合成自备案例 `SELF-DRS-01`，**不涉及任何隐藏/正式案例**）：

```bash
cd <skill-dir>
PYTHONDONTWRITEBYTECODE=1 python3 outputs/scripts/selfcheck.py --work work
# → RESULT: PASS (31/31 checks)
```

合成输入：`task.md`、`case.json`（含 research_question、output_contract）、一份 txt 研究
摘要、一份**真实最小 PDF**（两页，由 selfcheck 生成，走内置 PDF 文本流解析）、一份 CSV
记录表、一份 JSON 元数据。自检断言包括：

- 抽取：4 个材料来源全部索引；PDF 两页分别成块（`p.1#b01`…）；CSV 每行一块；JSON 记录成块；
- 协议/证据/claim：3 条记录（2 include / 1 exclude）+ 1 条 screening_log 覆盖全部材料；
  2 fact、1 inference、1 unknown；冲突、空白、不确定性各就位；
- 校验与组装：`validate_evidence.py` PASS（46 checks），`assemble_outputs.py` 生成契约文件
  `review_report.md`、`evidence_matrix.csv`、`protocol.json` 与 `result.json`（含 case_id 与
  全部契约字段）；综述含 `18.5%`、`9.2%`、`[S01.B…]` 定位与三类标签；矩阵 3 数据行 17 列；
- **负例均被拒绝**：伪造引文（`QUOTE_NOT_FOUND`）、claim 数字无出处（`CLAIM_NUMBERS`）、
  材料未覆盖（`E_COVERAGE`）、缺协议（`MISSING_PROTOCOL`）、fact 无 support
  （`CLAIM_FACT_SUPPORT`）、inference 无 warrant（`CLAIM_INF_REASONING`）；这些情况下
  `assemble_outputs.py` 仍会写产物但 `status=partial`；
- `derived` 计数 claim（`count(records where screening.decision==include)`）被接受；
- 确定性：同一 `work/*.json` 重复运行输出一致（除时间戳）。

**尚未验证 / 限制（如实说明）**：

- 未在平台 3 个固定隐藏案例上运行，**没有平台分数**；本报告不含任何 benchmark 分数；
- 未做本地"基础 Agent vs Skill Agent"对照——由平台在固定案例 × 3 次重复上产生；
- 隐藏案例的输入 schema 未知：`protocol/evidence/claims` 由 Agent 按材料写，若映射错会传导；
  SKILL 要求回原料核对并让校验失败的项显式报错；
- PDF 抽取复杂版式/表格可能丢结构；内置 PDF 文本流解析只覆盖简单文本 PDF；本地无
  pdftotext/pypdf 时靠内置路径，运行时优先外置/库路线；
- 数字接地是词面出现检查（不做单位换算）；`derived` 公式需可核对（计数类）。
