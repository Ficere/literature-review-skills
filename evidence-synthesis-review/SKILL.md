---
name: deep-research-evidence-synthesis
description: 把给定的一组科研材料（PDF/DOCX/TXT/MD/JSON/CSV）做成可复核的深度研究与文献综述：先立可前瞻的检索/纳排协议（研究问题、范围、纳排标准、证据字段），再逐来源抽取可定位证据块、构建证据矩阵、区分「材料事实 / 合理推断 / 无法确定」、保留冲突与空白，输出综述、证据矩阵、claim 台账与符合 output_contract 的 result.json。适用于「帮我做综述/深度研究/系统筛选/证据综合/文献对比/趋势与选题评估/哪些证据支持这个结论」等请求；不适用于编造文献、只做摘要不复核来源、或需要联网检索而输入未提供的场景。
---

# 深度研究与文献综述：综合证据，也说明边界

把一组**给定的**科研材料变成一份**可追溯、可复核、边界清楚**的综述：先写检索与纳排
协议，再抽取证据、建矩阵、写结论。每条事实、每个数字都能回到原文块；推断明确标为
推断并写出 warrant；材料没说的写成「无法确定」，不补造。

## 何时使用

- 「围绕这个研究问题做文献综述/深度研究」「比较这些研究的结论」「按纳排标准筛选这些文献」
  「做证据矩阵/证据综合」「这些材料支持什么结论、有哪些空白和冲突」。
- 输入：`/input/case.json`、`/input/task.md`，以及 `/input` 下若干材料文件
  （PDF / DOCX / TXT / MD / JSON / CSV / HTML 等，数量与类型随案例变化，例如 9 个来源/10 条记录）。
- 输出：`/app/output` 下的综述、证据矩阵、`protocol.json`、`claims.json`、`uncertainty.json`、
  `verification_report.json`、按 `output_contract` 命名的文件与 `result.json`。

**不适用**：输入里没有的文献/数据（不得凭记忆补充并当作材料事实）；只要求翻译/改写一段文字；
需要运行实验或做数据建模（另用相应 Skill）；最终同行评议/合规裁定。

## 不变量（任何一步都不能破）

1. **只认输入里的材料**：外部常识只能作为明确标注的「合理推断」或背景，不得写成材料事实；
   不得编造文献、引文、数字。
2. **引文逐字可核验**：每条事实/推断证据都要给 `block_id` + `quote`；`quote` 必须能在该块
   原文中逐字找到（空白/引号/连字符规范化后）。
3. **数字有出处**：claim 里每个数字必须出现在所引用的原文块中，或列入 `derived`
   （`value` + 可核对 `formula`，如记录计数）。
4. **每个材料都被筛选覆盖**：每个材料来源要么进入证据矩阵（include/exclude/unclear 记录），
   要么在 `screening_log` 里给出排除/不明确理由；漏掉任何来源校验直接失败。
5. **三类分开**：`fact`（材料事实）/`inference`（合理推断，带 `premises`+`reasoning`）/
   `unknown`（无法确定，带 `why_unknown`）。
6. **先协议、后结论**：先写 `protocol.json`（研究问题、范围、纳排标准、证据字段、检索/筛选
   阶段），再按协议筛选与抽取；不得看到结论后倒改标准（若必须改，记录理由）。
7. **诚实交付**：校验没过就交 `status: partial` 的结果，写明卡在哪；不要等完美才写文件，
   先把已核验部分落盘再增量改进。

## 运行契约（以 `/input/case.json` 与 `task.md` 为准）

- 输入：`/input/case.json`、`/input/task.md`、`/input` 下其他材料文件（PDF 给的是真实 PDF，
  没有预抽取答案层，必须自己读文件）。
- 输出：`/app/output/`；工作目录 `/app/work/`；Skill 目录 `/skills/weekly-skill/`。
- `result.json` 必须含 `case_id` 和 `output_contract` 的**每个**字段；字段值用相对文件名。
- 预算：64 次模型请求、900 秒、每次响应 16384 tokens。**先落盘、再改进**：Step 4 后即可写出
  第一版产物，随后补证据/修订并在 `changes` 记录。
- 只用 Python 3 标准库（脚本不联网）。

## 工作流（按顺序执行；可复制命令）

### Step 0 — 环境探测（5 秒）

```bash
SKILL=/skills/weekly-skill; W=/app/work; O=/app/output; I=/input
mkdir -p "$W" "$O"
python3 "$SKILL/scripts/probe_env.py" --work "$W"
```

记下可用的 PDF/DOCX 抽取路线（pdftotext > pypdf > fitz > pdfplumber > builtin）。

### Step 1 — 盘点输入与契约

```bash
python3 "$SKILL/scripts/discover_input.py" --input "$I" --work "$W"
```

读 `$W/case_info.json`：`case_id`、`research_question`、`questions`、`contract_fields`
（`output_contract` 字段→候选文件名）。**完整读 `/input/task.md` 和 `/input/case.json`**
（不要只看摘要）——题目要求的对象、字段、证据范围都在里面。

### Step 2 — 抽取全部来源为可定位文本块

```bash
python3 "$SKILL/scripts/extract_sources.py" --input "$I" --work "$W"
```

产物：`$W/sources.json`（每个来源 `S01…`，每块 `block_id=S01.B003`，`locator` 如 `p.3#b02`、
`row 5`、`item 3`）、`$W/sources.txt`（人读）、`$W/extraction_report.json`。
- 先看 `extraction_report.json`：`status != ok` 的文件（扫描件 PDF、空文件、解析失败）
  要如实记录，不能当作「没有证据」或「支持结论」。
- 用 `sources.txt` 通读材料（可分段读），按 `task.md` 找研究问题、纳排要求、必需字段。

### Step 3 — 写检索与纳排协议 `protocol.json`

一次性写完 `$W/protocol.json`（模板见 `templates/protocol.template.json`，schema 见
`reference/schemas.md`）。至少包含：

- `research_question`（与 task/case 一致，可操作化）
- `scope`：对象/人群、时间范围、来源类型、语言、领域等
- `screening.inclusion_criteria` / `exclusion_criteria`（每条 `{id, criterion}`，id 如 `I1`/`E1`）
- `screening.decision_rule`（两条都满足才 include；不明确 → unclear 并列待确认）
- `search_strategy`：使用的来源范围、查询词/主题、筛选阶段（如 title→full text→extraction）
- `evidence_fields`（≥3，如 study_type / population / intervention_or_exposure / comparator /
  outcome / key_result / limitations / sample_size / follow_up）
- `limitations`：本综述边界（仅给定材料、语言、时间等）

### Step 4 — 建证据矩阵 `evidence.json`

通读 `sources.txt`，对每条可比较的文献/记录写一条 record（模板
`templates/evidence.template.json`）：

- `record_id`、`source_id`、`citation`（作者/年份/标题或材料内标识）
- 证据字段（至少填 2 个 `evidence_fields`）；没有的字段留空或写 `not reported`，**不要猜**
- `screening`：`decision`（include/exclude/unclear）、`criterion_ids`（对应 Step 3 的 id）、
  `reason`、`block_id`、`quote`（逐字来自该块）
- 对**没有任何 record** 的材料来源，在 `screening_log` 里写
  `{source_id, decision: exclude|unclear, reason, block_id?, quote?}`。
- 一个来源含多条记录（如 CSV/JSON 的记录表）时，可以每个 record 一条；重复记录/别名去重并说明。

**先跑一次校验尽早暴露问题：**

```bash
python3 "$SKILL/scripts/validate_evidence.py" --work "$W"   # 此时 claims.json 还没写会报缺失，正常
```

### Step 5 — 写 claim 台账 `claims.json`

把综合结论拆成可核验的 claim（模板 `templates/claims.template.json`）：

- `fact`：只陈述材料里直接写明的内容；`support` ≥1（`source_id`+`block_id`+逐字 `quote`）。
- `inference`：跨来源综合/比较/外推；必须写 `premises`（claim_id 或证据对象）与
  `reasoning`（为什么能这样推、限制在哪）。
- `unknown`：材料不足以判断的；写 `why_unknown`（缺什么数据/为什么矛盾）。
- 数字：statement 中的每个数字必须出现在所引 `support` 块的原文里；计数类可写
  `derived: [{"value": "3", "formula": "count(records where screening.decision==include)"}]`。
- `conflicts`（每项 `statement`+`resolution`，可带 `support`）、`gaps`、`uncertainty`
  （每项 `{id, kind, item, handling}`，至少 1 条；没有冲突/空白也要显式写
  `none identified` 类条目并说明）、`limitations`、可选 `conclusion`（有边界的一段话）。

**硬门禁：**

```bash
python3 "$SKILL/scripts/validate_evidence.py" --work "$W"
# 必须看到 RESULT: PASS；未过就按 ERROR 修 work/*.json 后重跑，不要绕过
```

### Step 6 — 组装交付物

```bash
python3 "$SKILL/scripts/assemble_outputs.py" --input "$I" --work "$W" --output "$O"
```

写出：`review.md`（综述）/ `evidence_matrix.csv` + `.json` / `protocol.json` / `claims.json` /
`uncertainty.json` / `verification_report.json` / `sources_manifest.json` /
`evidence.json` / `result.json`，并把 `output_contract` 的每个字段映射到实际文件
（合同里给了文件名就按该文件名写，例如 `review_report.md`、`evidence_matrix.csv`）。
`result.json` 同时含 `case_id`、`status`、`summary`、`claims`、`conflicts`、`gaps`、
`uncertainty`、`verification`、`limitations`、`changes` 以及各契约字段。

### Step 7 — 交付前自检（30 秒）

1. `python3 "$SKILL/scripts/validate_evidence.py" --work "$W"` → `RESULT: PASS`。
2. `$O/result.json` 的 `case_id`、所有 `output_contract` 字段存在且指向非空文件；
   `status` 与 validation 一致（通过=ok，否则 partial）。
3. 综述里每条结论带 `[Sxx.Byyy]` 定位；数字能在引用块找到；推断/无法确定已标注。
4. 未处理的材料/抽取失败/冲突/空白在综述第 5 节与 `uncertainty.json` 出现。
5. 时间不够：`validate` 未过也要 `assemble` 出 `status: partial` 的诚实版本并写清限制。

## 写作规则（综述结构，见 `reference/schemas.md` §4）

1. 研究问题与范围；2. 检索与纳排（协议）；3. 证据矩阵摘要表；4. 综合发现（按 claim 逐条，
标 `材料事实/合理推断/无法确定`，带 `[block_id]`）；5. 冲突、空白与不确定性；
6. 结论与边界（不外推）；7. 来源清单（路径+sha256）；8. 可复现与校验。
- 结论必须是「有条件的」：写清适用人群/时间/来源质量/样本量/设计局限。
- 多来源综合时按结果维度（人群/干预/结局/效应量/时间）对齐，不要按来源逐篇流水账；
  效应量/方向/显著性不一致要单列冲突并给解释或保留。

## 异常处理

| 情况 | 处置 |
|---|---|
| 扫描件/无文本 PDF | `extract_sources` 报 `empty`/`unreadable` → 记录到 `uncertainty` 与 `limitations`；如有 OCR/外部工具可用则用，否则在综述中写「未能抽取」并列为 gap，不猜内容 |
| 缺 `case.json` / 无 output_contract | 用 `task.md` 产出默认文件（review.md、evidence_matrix.csv、protocol.json…），`result.json` 写 `outputs` 映射；不编造 case_id |
| 材料缺字段 | 矩阵留空/`not reported`；列入 `gaps`/`uncertainty`，不得填推测值 |
| 来源间冲突 | 写入 `conflicts`（双方证据+处理/保留理由）；不要静默取平均或删一边 |
| 重要材料读不出/格式不支持 | `extraction_report.json` 标出；不要跳过（会导致 coverage 失败或需在 screening_log 说明） |
| 校验失败 | 按 `validation.json` 的 error 逐条修 JSON；禁止删检查项/改脚本绕过 |
| 预算将尽 | 先保存已通过校验的子集：减少 claim 数、把未核验项改成 unknown/gap，重新 validate+assemble 出 partial |

## 限制

- 不联网、不做外部检索；结论只覆盖输入材料。
- 抽取是启发式的：PDF 复杂版式/表格可能丢失结构；CSV/JSON 每行/每条记录成块，字段原样保留。
- 数字核对是**词面接地**（原文出现）而非单位换算；`derived` 计数公式需可核对。
- 引用位置精确到文本块（页/段/行/JSON 项/CSV 行），不是字符偏移。
- 不提供最终同行评议或临床/政策建议。

## 本地自检

```bash
PYTHONDONTWRITEBYTECODE=1 python3 scripts/selfcheck.py --work /tmp/drs-selfcheck
# → RESULT: PASS (31/31 checks)
```

自检用**合成**案例（txt + 真 PDF + CSV + JSON）跑通全流程，并验证负例：伪造引文、
数字无出处、材料未覆盖、缺协议、fact 无支撑、inference 无 warrant 都会被拒绝；
`derived` 计数（count(records where …)）被接受。示例见 `examples/`（明确标注示例）。
