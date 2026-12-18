---
name: literature-quality-appraisal
description: 文献研究质量评价 Skill：对给定科研文献/报告逐篇产出「维度—判断—证据—等级」的可复核评价表。覆盖研究设计与执行（design & conduct）、样本与抽样、测量与结局、统计分析与报告完整性四类核心维度，并按研究类型（RCT/队列/病例对照/横断面/诊断/系统综述/临床前/建模等）补充检查点；每条判断绑定原文逐字引文或经全文检索确认的未报告项，等级由确定性阈值从维度判断汇总（含摘要-only 弃权规则）；同时记录检索范围、逐条查询与出处、候选文献的纳入/排除理由、多版本/重复去重、缺口与局限，以及人工复核/分歧/判据改进记录。触发：「评价这篇论文/这批文献的研究质量」「偏倚风险怎么判」「研究设计是否支持结论」「文献筛选与证据定位」「复核评价表」「提炼维度—证据—等级」「哪些没报告」；输出 quality_appraisal.json、evidence.json、retrieval_trace.json、review_log.json、appraisal_report.md 与符合 output_contract 的 result.json。
---

# 文献研究质量评价：找到文献，也保留筛选依据

把一组候选文献变成**可复核的评价表**：每篇文献的四类核心维度 + 类型特有检查点都有明确判断、
判断绑定原文可定位证据、等级由维度判断按固定规则汇总；同时保留检索范围、逐条查询出处、
候选纳入/排除依据、重复版本合并、缺口与局限、人工复核入口。不把摘要换种说法，不补造
原文没有的内容，不凭印象给等级。

## 何时使用

- 「评价这篇论文的研究质量 / 偏倚风险」「这个研究设计支持它的结论吗」「样本与统计站得住吗」
  「哪些项没报告」「给我一份维度—判断—证据—等级的评价表」。
- 「这批候选文献哪些该纳入、排序/筛选依据是什么」「同一篇的多个版本/预印本/译文怎么算」
  「检索范围、查询记录、遗漏说明」「检索导入是部分的，能得出什么结论」。
- 「复核评价表：第二个人能否按记录复现同一判断」「分歧如何裁决、判据如何沉淀」。
- 输入：`/input/case.json`、`/input/task.md` 以及 `/input` 下材料（PDF/DOCX/TXT/MD/JSON/CSV/HTML…）。
  案例可能是实际论文全文、摘要-only 记录、出版商/索引接口响应、引用关系图、查询/迭代/导入状态等；
  **字段名不固定**，必须读实际文件（见「输入映射」）。

**不适用**：只做元数据编目或摘要翻译；替作者改写论文；事实/临床/政策决策；同行评审结论；
对未提供的文献编造评价（没有原文就写 `scope=unknown` / 不可评，而不是猜）。

## 不可违反的规则

1. **只认输入**：文献、元数据、DOI/PMID、数字、统计量、查询与响应都来自输入文件；输入没有的
   标 `missing_fields`/`not_provided`/`unclear`；**绝不新造 DOI、标题、作者、统计量或原文引文**。
2. **证据先于判断**：每个 `low_concern` / `high_concern` 判断至少要有 1 条**逐字引文**（可定位到
   文档/块/页/节）；`some_concerns` 可用逐字引文或**经全文检索确认的未报告项**；`unclear` 允许
   不给证据但必须写理由；`not_applicable` 必须写适用性理由。没有证据就弃权为 `unclear`，
   不允许"看起来合理"。
3. **"没报告"必须检索**：未报告项要写 `search_terms`（具体检索词/短语），`locate_evidence` /
   `grade_appraisal` 会核验这些词在全文确实都不出现；泛词（如 "sample"）不算证据。
   没有原文时不能声称"未报告"。
4. **四类核心维度全覆盖**：`design_conduct`（设计与执行）、`sample_sampling`（样本与抽样）、
   `measurement_outcomes`（测量与结局）、`statistical_reporting`（统计分析与报告完整性）
   ——每篇都要有判断、理由、证据引用；并补充其研究类型应有的检查点（见
   `reference/quality_dimensions.md`，不要求覆盖全部学科，但不能缺该类型最关键项）。
5. **等级可计算、不可手改**：总体风险、可信度、证据覆盖、报告完整性由 `grade_appraisal.py`
   按 `reference/grading_rules.md` 重算；你只写维度判断与证据，不写（或不要覆盖）总体等级。
6. **摘要-only / 全文不可得要弃权**：`scope=abstract_only` 时不得把研究执行类维度判为
   `low_concern`，总体等级不得为 `low_concern`（计算为 unclear）、可信度强制 `low`；
   `scope=unknown` 时总体强制 `unclear`。摘要里明确报告的问题可以判 `some_concerns`/`high_concern`。
7. **检索/筛选可追溯**：`retrieval_trace.json` 要写研究问题、检索范围、逐条查询（查询式+来源+
   provenance，即来自哪个输入响应/本地快照）、候选文献（标题/语言/版本/来源/定位/决定/相关性/
   理由/缺失字段）、迭代记录、重复/多版本合并（`duplicates`：views+依据+规范视图）、缺口
   （`gaps`：no_result/missing_metadata/missing_fulltext/not_imported/api_error/permission/
   conflict…）、覆盖声明（claimed/completed/not_completed/complete）与 `limits`。
8. **增量导入/部分响应要诚实**：输入里的 `import_states`、`partial`、`not_imported`、`pending`、
   `errors` 等状态必须在 `gaps`/`limits`/`coverage.complete` 中体现；不得声称实时检索、全量
   覆盖、完整引文核验或"最新"；只能声明"本次输入/快照范围内已完成什么"。
9. **版本与去重**：同一作品的不同版本（原文/译文/预印本/摘要-only/重复记录）必须合并计数，
   保留每个视图的来源与语种；重复组要写依据（相同 DOI/标题/显式 duplicate 字段）；候选计数
   与规范视图分开说明。
10. **复核留痕**：`review_log.json` 记录复核入口（`entries`：对象/记录判断/是否分歧/裁决）、
    未决分歧、判据改进（`rule_updates`：change+reason+status）与复核局限；没有独立第二复核人时
    如实写 `review_status=not_human_reviewed` 并在 `limitations` 说明，不得伪造复核。
11. **不预置答案**：3 个固定案例各自从真实输入运行；示例只是接口演示，不是答案。只写
    `/app/work` 与 `/app/output`，不修改输入。
12. **诚实状态**：`ok`（可读且完成）｜`partial`（有产出但覆盖/材料不完整）｜`failed`（无材料
    可读）由脚本按实情填写；未读到的不写"已核对"。

## 运行契约

| 项 | 约定 |
|---|---|
| Skill 目录 | `/skills/weekly-skill`（`SKILL.md`、`scripts/`、`reference/`、`templates/`、`examples/`） |
| 输入 | `/input/case.json`、`/input/task.md`、`/input` 下材料（PDF/DOCX/TXT/JSON/CSV/HTML/JSONL…） |
| 工作目录 | `/app/work`；输出目录 `/app/output` |
| 预算 | 64 次模型请求、900 秒、每次响应 16384 token；先保存诚实的部分结果再迭代 |
| 资源限制 | 提交包只放文本资源（≤50 文件、单文件 ≤500KB、总计 ≤2MB、无符号链接）；脚本仅 Python 3 标准库（PDF 提取按需用 pdftotext/pypdf/PyMuPDF，缺失时回退） |
| 标准输出 | `quality_appraisal.json`、`evidence.json`、`retrieval_trace.json`、`review_log.json`、`appraisal_report.md`、`result.json`；`result.json` **必含 `case_id` + `output_contract` 每个字段（值为相对路径）** |
| 状态 | `ok` / `partial` / `failed`（由 `assemble_outputs.py` 按材料与覆盖填写） |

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

记下 `CASE_ID`、`OUTPUT_CONTRACT`（字段→文件名提示）、`INPUT_FILES`、`STATE_HINTS`。完整读
`$I/task.md`：案例的检查重点、证据范围、必须返回的字段往往在 task.md 里。

### Step 1 — 抽取全部材料为可引用语料

```bash
python3 "$SKILL/scripts/extract_docs.py" --input "$I" --work "$W"
```

输出：

- `$W/materials.txt`：所有文档按 `[D# b#### p# §Section]` 锚定的全文（PDF/DOCX/文本/JSON/HTML，
  以及 case.json 中内嵌的文献记录/响应/视图）；`$W/materials.json`：文档/块索引；
  `$W/source_index.json`：含全文的索引（证据定位/校验用）；
- `$W/case.pretty.json`、`$W/facts.json`（所有 JSON 叶子）、`$W/case_tables.txt`（case.json 中
  的对象列表逐行展开 + 标量叶子）；`$W/records.json`：从 case.json/JSON 材料里收获的结构化记录
  （id/title/doi/pmid/language/version/duplicate 字段/摘要等），方便逐条筛选与去重。

看输出里的 `DOCUMENTS`、`ERRORS`、`RECORDS`。PDF 是扫描件/无文本层时，`ERRORS` 会写明
"no extractable text"：改用运行时提供的 PDF 渲染/OCR 工具，或把该文档标为 `unknown` 并在
限制里说明（不得凭文件名猜内容）。

### Step 2 — 通读，建立输入事实模型

读 `$W/case_tables.txt`、`$W/materials.txt`（长文用 read 工具分块读完）、`$W/records.json`、
`$W/case.pretty.json` 相关部分和 `task.md`。先回答：

- **研究问题与检索范围**是什么？有没有写明的纳入/排除标准、语种、日期、来源？
- **有几篇/几条候选记录**？哪些有全文、哪些只有摘要、哪些是重复/译文/预印本？
- **输入状态**：哪些来源已导入/部分导入/失败（`STATE_HINTS` + task.md）？
- **每篇的研究类型**是什么（RCT/队列/病例对照/横断面/诊断/系统评价/临床前/建模/病例报告/
  定性/其他/不清楚）？依据原文的哪句话（引文）？
- **output_contract** 要求哪些字段/文件？`task.md` 还要求哪些输出？

### Step 3 — 写 `work/appraisal.json`

按 `$SKILL/reference/output_schema.md` 与 `templates/appraisal.template.json`：
每篇文献一条，含 `doc`（`D#`）、`label`、`title`、`study_type`、`scope`、`evidence[]`、
`domains`（四个核心维度）、`type_checkpoints[]`、`reporting[]`、`notes`、`limitations`。
`evidence[]` 里每条证据给一个文档内唯一 `id`（`E01`…）：要么给 `quote`（从原文复制，可省略号
分段），要么 `{"not_reported": true, "search_terms": [...]}`。**只引用真正读到的原文**；
不要用输入里的元数据/标签替代原文内容。

### Step 4 — 落地证据并确定性分级

```bash
python3 "$SKILL/scripts/grade_appraisal.py" --work "$W"
```

- 逐条解析引文（verbatim / 省略号分段 / 大小写容错；失败即报错）与"未报告"检索（搜索词命中即
  报错），生成 `$W/evidence.json` 与 `$W/appraisal.graded.json`；
- 校验四类核心维度、判断枚举、证据最低要求、abstract-only 与 unknown 规则；
- 计算每篇的总体风险、可信度、证据覆盖、报告完整性、是否可纳入综合。
- 看到 `RESULT: FAIL` 就修 `appraisal.json`（或补读原文）再跑，**不要改脚本或伪造证据**。

如果引文定位失败：回到 `materials.txt` 找到原文并逐字复制（注意连字符、引号、空格）；
`not_found` 的引文不能留在证据里；确实读不到原文 → 把相应判断改为 `unclear` 并写理由。

### Step 5 — 写 `work/retrieval_trace.json` 与 `work/review_log.json`

按 `reference/output_schema.md` 写：

- `retrieval_trace.json`：`research_question`、`scope`、`queries[]`、`iterations[]`、
  `candidates[]`、`duplicates[]`、`coverage`、`gaps[]`、`limits[]`。候选必须给标题（缺失则
  `missing_fields` 含 `"title"`）、语言、版本、来源、来源定位、决定（include/exclude/borderline）、
  相关性、理由；有 DOI 的 **必须原样出现在输入中**（校验会核对，无法出现就放 `missing_fields`）。
  有 `quote` 的候选会自动定位并加入证据登记表。部分导入/摘要-only 等情况写进 `gaps` 与 `limits`。
- `review_log.json`：`review_status`（`not_human_reviewed`/`single_reviewer_check`/
  `human_reviewed`）、`reviewer`、`entries[]`、`open_disagreements[]`、`rule_updates[]`、
  `limitations[]`。未做独立复核就选 `not_human_reviewed` 并在 `limitations` 说明。

### Step 6 — 组装与门禁

```bash
python3 "$SKILL/scripts/assemble_outputs.py" --input "$I" --work "$W" --output "$O"
python3 "$SKILL/scripts/validate_outputs.py" --input "$I" --work "$W" --output "$O"
```

`assemble_outputs.py` 先复核检索轨迹与复核记录，再生成 `quality_appraisal.json`、
`evidence.json`、`retrieval_trace.json`、`review_log.json`、`appraisal_report.md`、
`result.json`（含 `case_id` 与 `output_contract` 每个字段），输出 `RESULT: PASS` 才算通过。
`validate_outputs.py` 独立检查：outputs 只有文本、`result.json` 字段与文件存在、维度/等级一致、
证据可再定位、检索轨迹合规、报告含每篇文献与等级。失败时按 `FAIL:` 行修正后重跑。

### Step 7 — 收尾与限制

- 若任务要求额外文件（task.md 明确列出的），先按 `output_contract` 文件名写入 `$O`，并在
  `result.json` 中保留字段；不要提交二进制（需要图示时用运行时工具生成到 `/app/work` 并在
  报告中引用路径，**不要把 PNG/PDF/DOCX 放进提交包**）。
- 在 `appraisal.json.limitations`、`retrieval_trace.limits`、`review_log.limitations` 三处写清
  实际限制（缺页/扫描件/摘要-only/部分导入/接口失败/冲突/无独立复核等）。
- 先保存已有结果（哪怕 `partial`），再迭代补全。

## 输入映射（字段名不固定时怎么做）

`extract_docs.py` 把**每个有文本内容的输入文件**和 **case.json 中形如文献/记录/响应/视图的内嵌对象**
都转成 `D#` 文档；`materials.json` 的 `path` 字段显示来源（`case.json#$.documents[0]` 等）。
`records.json` 把结构化记录汇总成一行一条（`record_id/title/doi/language/version/source/...`）。
据此建立映射（在 `appraisal.json` / `retrieval_trace.json` 里如实写下用了哪些 `D#` 与路径）：

| 你需要的内容 | 常见位置（以实际读到的为准） |
|---|---|
| 研究问题/检索范围 | `case.json` 的 `research_question`/`question`/`objective`/`scope`/`search_scope`/`inclusion_criteria`/`task.md` |
| 候选文献/记录 | `documents[]`/`records[]`/`works[]`/`views[]`/`candidates[]`/`responses[]`/`results[]`/`articles[]`（内嵌文本或引用文件） |
| 全文/摘要 | 文件（PDF/TXT/MD/HTML）或记录里的 `text`/`full_text`/`abstract`/`content`/`translation` 等字段；没有全文就标 `scope=abstract_only` |
| 引用关系图/参考文献 | `references[]`/`reference_graph`/`citations[]`/`cited_by[]`/`retained_reference_graph` |
| 查询/迭代/质量流程 | `queries[]`/`iterations[]`/`workflow`/`quality_workflow`/`screening_log`/`import_states`/`snapshot`/`state` |
| 输出契约 | `output_contract`（脚本会递归查找并打印字段）；task.md 的交付要求 |
| 状态/覆盖 | `import_states`/`partial`/`not_imported`/`pending`/`errors`/`coverage`/`status`（`discover_input` 打印 `STATE_HINTS`） |

映射规则：

- **不要凭字段名猜研究对象**：读 `task.md` + 文档正文确定研究问题与纳入范围。
- 每篇被评价的文献对应 `appraisal.json.documents` 的 `doc`（可多篇共用同一 `D#` 仅当它们确实是
  同一文本；否则新建条目）。重复文本 `materials.json` 会标 `duplicate_of`，不要重复计为独立研究。
- 若输入给的证据范围/检查点（如 `review_facets`、`required_checks`、`evidence_scope`、`rubric`）
  与通用量表不同：**以输入为准**，把它映射进四类核心维度或 `type_checkpoints`，并在
  `reporting` 中逐条覆盖，不要漏项。
- 若 `output_contract` 字段名不是脚本默认文件名：脚本会按字段名写入映射文件（见
  `reference/output_schema.md`），你只需确保字段语义对应到正确的产物。

## 证据契约（要点；详见 `reference/evidence_contract.md`）

- `quote`：从原文逐字复制（保留原语言；中文/英文/标点按原文）。允许用 `...` / `…` 分段，
  每段都必须命中；全/半角引号、破折号、空白差异会做规范化匹配并标记；大小写不一致标记为
  `case_insensitive`（尽量保持原样）。
- 定位：脚本给出 `doc_id`、`block_id`、`page`、`section`、`char_start/char_end`，报告逐条展示。
- `not_reported`：`search_terms` 至少给 2–4 个**具体**词/短语（中英文皆可，按原文语言），例如
  "power calculation"、"sample size calculation"、"CONSORT"、"trial registration"；脚本在
  全文检索，若任一命中则判 `absence_contradicted`（说明该内容其实有报告，不能声称缺失）。
- 表格/图：引文可引表题、图注、表内文字；报告里注明表/图编号与页码/节。无法从文本层读到的
  图表内容 → 不用作证据（或在限制里说明）。
- 多语言：引文保留原语言原文；可在 `note` 里附中文释义，但原文必须逐字。翻成中文后再引用
  会匹配失败。
- 引文不得转述、不得拼凑不同位置、不得省略到改变原意；跨句可以 `...` 连接，但每段须连续。

## 分级规则（要点；详见 `reference/grading_rules.md`）

- 判断枚举：`low_concern`（低风险/充分）｜`some_concerns`（有一些担忧）｜`high_concern`（高
  风险/严重缺陷）｜`unclear`（证据不足/未报告无法判断）｜`not_applicable`（该维度不适用）。
- 总体风险（确定性）：任一核心维度或类型检查点 `high_concern` → `high_concern`；否则任一
  `some_concerns` → `some_concerns`；否则任一 `unclear` 或核心维度全 `not_applicable` →
  `unclear`；否则 `low_concern`。`scope=abstract_only` 时 `low_concern` 改为 `unclear`；
  `scope=unknown` 强制 `unclear`。
- 可信度：`full_text` 且四类核心维度都有逐字引文 → high（≥2 个有引文 → medium，否则 low）；
  `partial_text` ≥2 → medium，否则 low；`abstract_only`/`unknown` → low。
- 证据覆盖 = 有可用证据（逐字引文或经确认未报告）的适用核心维度数 / 适用核心维度数；
  报告完整性 = `reported` / (reported+not_reported+unclear)；可纳入综合 = 全文/部分全文且
  总体为非 high 风险。
- 不要只给孤立等级：报告中每条等级都带风险驱动项与规则说明；类型检查点与报告条目逐条列出。

## 复核记录（要点）

- `entries[]`：`entry_id`、`target`（如 `D1:design_conduct` 或 `D1:统计口径`）、
  `recorded_judgment`、`disagreement`（true/false 或说明）、`adjudication`（有分歧必填裁决
  规则与结论）、`reviewer`/`channel`/`at` 可选。
- `rule_updates[]`：人工改动/复核发现的判据改进（`change`、`reason`、`status`：
  proposed/adopted/rejected、`evidence` 可选）——让改动沉淀为可复用规则而不是一次性修补。
- `open_disagreements[]`：尚未裁决的分歧（写清双方理由与待定条件）。
- `review_status=not_human_reviewed` 是诚实的默认；不要编造复核人或复核意见。

## 异常与降级

| 情形 | 处理 |
|---|---|
| PDF 无文本层/扫描件 | `extract_docs` 报 "no extractable text" → 用平台 PDF 渲染/OCR 工具；仍无法读取则标 `scope=unknown`，在 limits 说明，不猜内容 |
| 仅有摘要 | `scope=abstract_only`；执行类维度 `unclear`（摘要明确报告严重问题才可 `some_concerns`/`high_concern`）；总体不得 low；可信度 low |
| 缺页/截断 | `scope=partial_text`；只在可读部分作判断，限制里写缺哪部分；不能假设缺失部分"没问题" |
| 文档超长 | 先分块读；四类核心维度 + 类型检查点优先；不得只读摘要就评全文 |
| 元数据缺失/冲突 | 缺 DOI/年份等写 `missing_fields`；冲突（如两来源年份/作者不同）在 `gaps` 记 `conflict`，选规范值并写依据，不静默选一个 |
| 无候选/空结果 | 保留 `candidates: []`，`gaps` 说明 `no_result`/`not_imported`/`permission`/`api_error`，`status` 可为 partial；不补造文献 |
| 输入仅部分导入 | `coverage.complete=false`，`not_completed_sources` 与 `gaps` 写清；`limits` 说明结论只覆盖已导入部分 |
| 同一文献多版本/重复 | `duplicates[]` 合并，保留各视图来源与语种；评价以规范视图为准，可在 `notes` 说明其他视图差异 |
| 引文定位失败 | 回原文逐字核对/改用可命中片段/改判 `unclear`；不可保留未解析引文 |
| 语言特殊（非英文） | 引文保留原语言；`language` 按实际写（不按期刊/国家猜）；译文/原文版本分别记录 |
| 工具/接口失败 | 不假装成功；把失败写入 `gaps`（`api_error`/`permission`）与 `limits`，保留已有结果 |
| 缺 `appraisal.json` 等中间文件 | 脚本会 `RESULT: FAIL` 并说明缺什么；先补写再重跑 |

## 输出文件

| 文件 | 内容 |
|---|---|
| `quality_appraisal.json` | `case_id`、`research_question`、`rubric_version`、`summary`（含计数、限制、输入状态提示）、`documents[]`（每篇：研究类型、范围、四类维度+类型检查点+报告条目+判断+理由+证据引用、grade 计算结果、局限）、`sources[]`、`method` |
| `evidence.json` | 证据登记表：每条 `evidence_id`（`D#:E##` 或 `cand:C#`）、`doc_id`、`kind`（quote/absence）、`quote` 或 `search_terms`、`status`、`locator`（block/page/section/char offsets）或 `verified_absence` |
| `retrieval_trace.json` | 研究问题、范围、查询、迭代、候选、重复组、覆盖、缺口、限制 |
| `review_log.json` | 复核状态、条目、未决分歧、判据改进、复核局限 |
| `appraisal_report.md` | 人读报告：总览表、检索/筛选依据、逐篇维度表与证据定位、复核记录、方法/局限 |
| `result.json` | `case_id`、`status`、`summary`、`sources`、`uncertainty`、`change_records`、`run`，以及 `output_contract` 每个字段→相对文件路径（另含 `output_files` 映射） |

## 质量自检清单（提交前）

- [ ] `validate_outputs.py` 输出 `RESULT: PASS`；`outputs/` 内全是文本文件（无 PDF/PNG/DOCX/zip）。
- [ ] 每篇文献四类核心维度齐全；每个 `low_concern`/`high_concern` 都有逐字引文；每个未报告项
      都有具体 `search_terms` 且经检索确认未出现。
- [ ] 总体等级由脚本计算；abstract-only 没有 low；unknown 强制 unclear。
- [ ] 检索轨迹有研究问题、范围、查询式+来源+provenance、候选（含语言/版本/来源/决定/理由）、
      重复合并、缺口、覆盖、限制；候选 DOI 全部来自输入。
- [ ] 输入状态提示（部分导入/摘要-only/错误）体现在 `gaps`/`limits`/`coverage`；没有声称实时或全量。
- [ ] `review_log` 如实（无独立复核就写 not_human_reviewed + 局限）。
- [ ] `result.json` 含 `case_id` + `output_contract` 所有字段且指向存在的文件；`appraisal_report.md`
      包含每篇的等级与证据定位。

## 最小调用示例（合成示例，非正式案例答案）

```bash
SKILL=/skills/weekly-skill; W=/app/work; O=/app/output; I=/input
python3 "$SKILL/scripts/probe_env.py" --work "$W"
python3 "$SKILL/scripts/discover_input.py" --input "$I" --work "$W"
python3 "$SKILL/scripts/extract_docs.py" --input "$I" --work "$W"
# 读 work/materials.txt + work/case_tables.txt，写 work/appraisal.json
python3 "$SKILL/scripts/grade_appraisal.py" --work "$W"
# 写 work/retrieval_trace.json + work/review_log.json
python3 "$SKILL/scripts/assemble_outputs.py" --input "$I" --work "$W" --output "$O"
python3 "$SKILL/scripts/validate_outputs.py" --input "$I" --work "$W" --output "$O"
```

示例输入：`examples/synthetic_case/`；示例输出：`examples/example_output/`（`case_id=SELF-QA-01`，
**合成示例**）。复现：`python3 scripts/selfcheck.py --work /tmp/qa-selfcheck`。

## 参考资源

- `reference/quality_dimensions.md`：四类核心维度定义、判断锚点、按研究类型的检查点与报告清单
  （RCT/队列/病例对照/横断面/诊断/系统综述/临床前/建模/病例报告/定性）。
- `reference/evidence_contract.md`：引文/未报告项/定位/多语言/图表证据规则。
- `reference/grading_rules.md`：等级、可信度、覆盖、完整性、可纳入综合的精确规则与算例。
- `reference/output_schema.md`：`appraisal.json`、`retrieval_trace.json`、`review_log.json`
  与最终输出的字段与示例。
- `templates/`：可复制的 JSON 模板；`examples/`：合成案例与输出。
