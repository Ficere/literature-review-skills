---
name: cross-lingual-literature-search
description: 跨语言文献检索 Skill：把研究问题变成可复核的跨语种检索流程——建立术语表（同义词/缩写/上下位/音译/本地译名 + 翻译出处与置信度 + 回译 + 假朋友排除）、生成逐语种查询式、在给定本地语料/视图中取回候选、标注每条命中的正文语种/元数据语种/版本（原文/译文/摘要-only/重复/预印本）与来源/DOI/署名、按 DOI/显式字段/文本归并同一作品的多视图（去重后计数）、对低置信度或高风险术语命中做回译复核，并写清缺口、覆盖边界与"不声称实时/未见语种/最新"的局限。触发：「跨语言检索」「找非英语原文/译文」「中英/英葡/多语种术语对齐」「同一篇的译文、摘要版、重复记录怎么算」「保留每条结果的语种和版本」「回译防误译」；输出 term_table.json、queries.json、version_map.json、candidates.json、backtranslation_checks.json、evidence.json、search_report.md 与符合 output_contract 的 result.json。
---

# 跨语言文献检索：找到文献，也保留筛选依据

把（可能是母语的）研究问题变成**可复核的跨语种检索**：不是整句机翻后照搬结果，而是先明确
"问的是什么概念、目标语种是什么"，为每个概念建立带出处、置信度、回译和假朋友标记的术语表，
生成逐语种查询，在给定语料里取回候选，再逐条核对语种/版本/归属/证据，把同一作品的多个
视图（原文、译文、摘要-only、重复记录）归并成一篇作品计数，并诚实写出没覆盖到的语言/来源。

## 何时使用

- 「这个问题在中文/英文/葡萄牙语/日文/德文文献里分别怎么找」「准确把术语对齐到各语种」
  「输入只有我的母语问题，怎么找回非英语原文」「找这篇论文的原始语种版本和译文/摘要版」
  「同一篇论文有多个版本/重复记录，别重复计数」「验证译文命中是否真的同义（回译/误译复核）」
  「输出可追溯候选集、逐语种查询式、语种与版本标注、缺口与遗漏说明」。
- 输入：`/input/case.json`（研究问题、源/目标语种、语料视图/记录、可能的查询日志与
  `output_contract`）、`/input/task.md`、`/input` 下 JSON/JSONL/CSV/PDF/DOCX/TXT 等视图正文；
  **字段名不固定**，必须读实际文件。

**不适用**：整篇翻译、写作润色、未经授权的跨境抓取；实时数据库/网络检索（除非 task.md
明确允许且提供工具）；全球新颖性或"最新发表"声明；超出输入语种/语料范围的覆盖保证。

## 不可违反的规则

1. **只认输入**：研究问题、语种、视图/记录、标题、作者、年份、DOI/PMID/URL、来源、署名
   （attribution）、正文/摘要都来自输入；**不得新造文献、标题、DOI、元数据或正文引文**；
   输入没有的写 `unknown`/`missing_fields`。
2. **两类"语言"分开标**：`language_of_metadata`（题名/摘要/元数据语种）与 `language_of_body`
   （正文语种）分别给 ISO 代码或 `unknown`；输入声明的语言与推断的冲突时以声明为准并写明
   证据/不确定；不得只写"英文文献"而忽略原文/译文版本。
3. **版本必须标**：`original`｜`translation`｜`abstract_only`｜`duplicate`｜`preprint`｜
   `published`｜`accepted_manuscript`｜`unknown`；译文/摘要-only/重复视图不得标成 `original`。
4. **证据逐字可定位**：纳入（include）的结果至少要有 1 条 `match_terms`：写了哪个术语、在
   哪个语种、命中在 title/abstract/body、**逐字 quote**；脚本会核对 quote 在原视图中逐字存在
   并给出 doc/block/page/section。没有逐字证据/只在印象里"相关"的结果不能 include。
5. **术语表要可审计**：每个译法必须有 `provenance`（`provided_glossary`/
   `provided_parallel_text`/`dictionary`/`agent_knowledge`/`mt_service`）、`confidence`
   （high/medium/low）；`mt_service` 必须写翻译服务与版本；`low` 置信度、`literal`/
   `broader`/`narrower` 类型或 `semantic_risk=high` 的译法**必须有回译**；假朋友要写
   `why_not`（为什么不是翻译）并从查询中排除。**不得声称做了实时机器翻译**。
6. **逐语种查询**：每个问题的源语言与每个目标语言都要有查询式（术语表派生）；查询里记录
   使用的术语、排除的假朋友、出处（glossary-derived，非实时 MT）；没有某语种术语时要么补
   译法，要么在 `gaps` 里声明（不得悄悄跳过目标语种）。
7. **覆盖诚实**：每个问题在 `candidates.questions` 里写 `answered`/`partial`/`no_result`；
   任何目标语种没有 include 结果时，必须在 `gaps` 写 `language_gap`（带 question_id、language、
   detail、impact）；空结果写 `no_result`；不得用 `coverage.complete=true` 掩盖缺失。输入若有
   `partial`/`not_imported`/接口错误等状态，同样写进 `gaps`/`limits` 且 `complete` 不得为 true。
8. **去重与计数**：同一作品的不同视图（原文/译文/摘要-only/重复记录）只计 1 篇作品
   （unique works = `version_map.works` 数）；显式重复视图（`is_duplicate`/`duplicate_of`/
   `version=duplicate`）必须 `version=duplicate` 且 `decision=exclude`（合并、不作为独立答案），
   rationale 写明合并依据；译文/摘要视图可 include（如果问题问的就是它），但不重复计作品。
9. **归并要有依据**：只用相同 DOI/PMID/arXiv、显式 `translation_of`/`duplicate_of`/`version_of`、
   同语种同标题、相同文本哈希等证据归并；跨语言标题相似但无显式字段/相同标识时**不得自动
   合并**，只能列为 possible_links 供人工核对。
10. **回译/误译复核**：低/中置信度或语义风险高的术语命中（include 时）必须写
    `back_translation{performed:true, back_translation, verdict: same_meaning|different_meaning,
    note}`；`different_meaning` 不能 include（改 exclude/borderline 并说明）；高风险命中也可
    回译后降级/排除。
11. **边界声明**：`limits` 必须写明只基于输入提供的本地语料/快照、无实时覆盖/无未见语种保证；
    不声称最新发表或全球新颖性；`result.json` 带 `case_id` 与 `output_contract` 每个字段。
12. **不预置答案、不提交**：3 个固定案例从真实输入运行；示例只是接口演示；只写 `/app/work`
    与 `/app/output`，不改输入、不改脚本让校验通过。

## 运行契约

| 项 | 约定 |
|---|---|
| Skill 目录 | `/skills/weekly-skill`（`SKILL.md`、`scripts/`、`reference/`、`templates/`、`examples/`） |
| 输入 | `/input/case.json`、`/input/task.md`、`/input` 下视图/语料/查询日志（JSON/JSONL/CSV/PDF/DOCX/TXT…） |
| 工作目录 | `/app/work`；输出目录 `/app/output` |
| 预算 | 64 次模型请求、900 秒、每次响应 16384 token；先落诚实部分结果再迭代 |
| 资源限制 | 提交包只放文本（≤50 文件、单文件 ≤500KB、总计 ≤2MB、无符号链接）；脚本仅 Python 3 标准库（PDF 提取按需 pdftotext/pypdf/PyMuPDF/pdfplumber） |
| 标准输出 | `term_table.json`、`queries.json`、`version_map.json`、`candidates.json`、`backtranslation_checks.json`、`evidence.json`、`search_report.md`、`result.json`（含 `case_id` + 契约字段） |
| 状态 | `ok` / `partial` / `failed` |

## 工作流（命令可直接复制）

```bash
SKILL=/skills/weekly-skill; W=/app/work; O=/app/output; I=/input
mkdir -p "$W" "$O"
```

### Step 0 — 环境与输入侦察

```bash
python3 "$SKILL/scripts/probe_env.py" --work "$W"
python3 "$SKILL/scripts/discover_input.py" --input "$I" --work "$W"
```

记下 `CASE_ID`、`OUTPUT_CONTRACT`、`INPUT_FILES`、`STATE_HINTS`。完整读 `$I/task.md`：本题的
research questions、源/目标语种、要返回的字段与"不声称"的边界往往写在这里。

### Step 1 — 抽取材料为可引用语料

```bash
python3 "$SKILL/scripts/extract_docs.py" --input "$I" --work "$W"
```

文件（PDF/DOCX/TXT/MD/JSON/CSV/HTML/JSONL）与 case.json/JSON 文件中的记录/视图都变成 `D#`
文档（`materials.txt` 有 `[D# b#### p# §Section]` 锚点）；`records.json` 汇总每条记录的
id/title/doi/语言/版本/显式引用字段；`case_tables.txt` 展开 case.json 的对象列表与标量。

### Step 2 — 建立视图与语种/版本线索

```bash
python3 "$SKILL/scripts/build_views.py" --work "$W"
```

读 `views.json`：每条记录的 `view_id`、`doc_id`、标题、作者、年份、DOI、来源、`attribution`、
声明/推断的语种与版本线索、`translation_of`/`duplicate_of`/`is_duplicate`/`abstract_only`、
`version_cues`。语种推断是启发式提示，**以输入声明的 body/metadata language 为准**；推断
置信度低时在结果里写依据或标 unknown。

### Step 3 — 视图归并与去重（确定性）

```bash
python3 "$SKILL/scripts/version_map.py" --work "$W"
```

读 `version_map.json`：`works[]`（work_id、views、canonical_view、basis、confidence、languages、
versions）、`possible_links`（只有标题相似、未自动合并）、`counts`（views/works/multi_view_works/
duplicate_views/unique_works）。归并依据：相同 DOI、显式 `translation_of`/`duplicate_of`/
`version_of`、同语种同标题、相同文本哈希。**跨语言标题相似不会自动合并**——除非有显式字段/
相同标识；发现 possible_links 时在 candidates 的 `gaps`/`notes` 或 limits 说明是否已人工核对。

### Step 4 — 读全景，写术语表 `work/term_table.json`

先读 `materials.txt`、`views.json`、`version_map.json`、`case_tables.txt`、`task.md`，确定每个
问题的源语言/目标语言与其已知条目线索（`known_item_hints` 里的标题/DOI/作者/年份）。

按 `reference/output_schema.md` 与 `templates/term_table.template.json` 写
`work/term_table.json`：`questions[]`（每个 case 问题都要有：question_id、question、source_language、
target_languages，可留空由脚本从 case 回填文本/语言）、`concepts[]`（concept_id、source_term、
source_language、aliases、translations{lang:[{term,type,provenance,confidence,back_translation,
semantic_risk,translation_service,translation_version,note}]}、false_friends[{term,language,
why_not}]）、`gaps[]`（目标语言没有术语时声明）。

术语选择规则（详见 `reference/terminology_and_translation.md`）：
- 优先使用输入里**已提供的平行文本/译文**（如 publisher translation 的标题/摘要）作译法 →
  `provenance=provided_parallel_text`；术语表/词典 → `dictionary`；自己知道但输入无据 →
  `agent_knowledge`（必要时置信度 medium/low + 回译）；**不要调用或声称实时 MT**；若用
  `mt_service` 则写服务名与版本。
- 每个概念至少给源语言术语，并给各目标语言的对应词（精确/近义/缩写/音译/上下位）；
  能对应多个说法时分别给出；**找不回对应译法**时写 `gaps`（question_id/language/concept_id/reason），
  不要用字面词硬译。
- 假朋友（拼写相近但概念不同、字面翻译、缩写跨语种冲突）必须列入 `false_friends` 并写
  `why_not`；它们不会进入查询。
- 低置信度/高风险译法必须给回译（back_translation）：把译法再译回源语言，检查是否同义。

### Step 5 — 生成逐语种查询

```bash
python3 "$SKILL/scripts/build_queries.py" --work "$W"
```

它校验术语表（provenance/confidence/回译/mt_service 服务与版本/假朋友理由/问题覆盖），并
生成 `queries.json`：每个问题 × 源语言/目标语言一条查询（术语 OR 扩展、引号短语、排除假朋友、
provenance）。`RESULT: FAIL` 时按 `ERROR` 修 `term_table.json`。

### Step 6 — 在输入语料上检索（本地）

```bash
python3 "$SKILL/scripts/corpus_search.py" --work "$W"
```

读 `search_hits.json`：每条查询的命中的视图（分数、命中术语、quote、是否标题命中、语种匹配、
known-item 相似度）。**分数只是启发式检索信号，不是相关性结论**；命中不等于纳入——必须逐条
核对是否同一作品、是否问的语言/版本、术语是否真的同义。它只搜索输入语料，**不联网**。

### Step 7 — 写 `work/candidates.json`

按 `reference/output_schema.md` 与 `templates/candidates.template.json`：

- `search_scope`（语料/来源/语种/日期/纳入排除标准，注明是本地快照）；
- `questions[]`（每个 case 问题：question_id、status、interpretation、query_ids、result_ids、notes）；
- `results[]`（每条候选：result_id、question_id、view_id、work_id（须与 version_map 一致）、title、
  title_translation、authors、year、doi、source、source_locator、url、language_of_metadata、
  language_of_body、version、is_original、attribution、match_terms（term/lang/where/quote）、
  relevance、score、decision（include/exclude/borderline）、rationale、back_translation、
  missing_fields、notes）；
- `coverage`（complete、views_total、unique_works、duplicate_views——若给出须与计算一致）；
- `gaps[]`（type: language_gap/no_result/missing_translation/missing_fulltext/metadata_conflict/
  not_imported/permission/api_error/other + detail + impact + question_id/language）；
- `limits[]`（**必须写清只基于输入提供语料/快照、无实时覆盖/未见语种保证**）。

规则：每个问题至少有一个查询；每个问题在 `results` 里有决定（include 的结果必须至少有 1 条
可定位 match_terms）；目标语言缺失要有 gap；重复视图 version=duplicate 且 exclude；跨问题
复用同一视图/作品可以，但同一结果的 work_id 不能错；DOI/PMID 必须原样出现在输入中；
`title_translation` 仅作为检索对照，不要冒充原文标题。

### Step 8 — 校验并组装

```bash
python3 "$SKILL/scripts/validate_results.py" --work "$W" --input "$I"
python3 "$SKILL/scripts/assemble_outputs.py" --input "$I" --work "$W" --output "$O"
python3 "$SKILL/scripts/validate_outputs.py" --input "$I" --work "$W" --output "$O"
```

`validate_results.py` 落证据（`evidence.json`）并校验：视图/作品一致性、语种与版本声明一致、
重复视图排除、match_terms 逐字定位、DOI 不伪造、风险术语回译、覆盖/gap 一致、limits 边界；
失败按 `ERROR` 修。`assemble_outputs.py` 生成全部最终文件与 `result.json`；`validate_outputs.py`
独立复查（文本-only、契约、术语表/查询/归并/候选/证据/报告齐项）。先保存诚实部分结果再迭代。

## 输入映射（字段名不固定时怎么做）

`extract_docs.py` 把文件与 case.json/JSON 材料里的记录/视图都变成 `D#` 文档；`records.json`
汇总每条记录（`record_id/title/doi/language/version/source/...`，`meta` 保留全部标量字段）；
`build_views.py` 把记录与文档关联成 `views`（含声明语言/版本与推断）。据此：

| 需要的内容 | 常见位置（以实际读到的为准） |
|---|---|
| 研究问题/目标语种 | `research_questions[]`/`questions[]`（question、source_language、target_languages、known_item_hints）或 task.md |
| 视图/记录/语料 | `views[]`/`records[]`/`works[]`/`documents[]`/`corpus[]`/`items[]`（内嵌文本或 JSON 文件）；或 PDF/TXT/MD 正文 |
| 原文/译文/摘要/重复字段 | `version`/`version_type`、`translation_of`/`translated_from`、`duplicate_of`/`is_duplicate`、`abstract_only`、`body_language`/`language`、`metadata_language`、`attribution`、`source`、`doi`、`url` |
| 查询日志/接口响应 | `queries[]`/`iterations[]`/`search_log`/`responses[]`（若提供，作为 provenance 引用；**不得把本地快照说成实时检索**） |
| 输出契约 | `output_contract`（脚本递归查找并打印字段）；task.md 的交付要求 |
| 状态/边界 | `partial`/`not_imported`/`errors`/`status`/`coverage`（`discover_input` 打印 `STATE_HINTS`）、task.md 的"不声称"声明 |

规则：若输入给的问题没有 question_id，按顺序给 `Q1..Qn`（`build_queries` 会与 case 问题按
id/文本匹配并回填）；若输入给的语种是 `zh-CN`/`Portuguese` 等，脚本会归一为 `zh`/`pt`；
若视图正文缺失或只有题名，`evidence`/`match_terms` 只能引用题名/摘要中确实存在的逐字文本，
不得编造正文引文（`missing_fields` 写 `full_text`，`version=abstract_only`）。

## 证据与引用（要点；详见 `reference/output_schema.md`）

- `match_terms` 的 `quote` 必须是该视图文档（题名/摘要/正文）里的**逐字片段**；`where` 写
  `title`/`abstract`/`body`。允许省略号分段，脚本定位到 doc/block/page/section/char offsets。
- 术语命中必须在原文里真实存在（不是译文回译后"应该会出现"）；找不到逐字证据就不能 include。
- `attribution` 保留输入里的署名/出处（如 "Publisher full translation of X (2022)"）；
  输入没有写 `not stated`，不要编造译者/出版社。
- `source_locator` 指向输入位置（如 `case.json#views[0]`、`file.json#$.views[3]`、URL/DOI）供
  人工复核；DOI/PMID 若给必须原样出现在输入中（校验会核对，防伪造）。

## 语种、版本与去重规则（要点；详见 `reference/language_version_rules.md`）

- **语言**：优先输入声明（`body_language`/`language`/`metadata_language`）；未声明时用脚本/停用词
  启发式（`build_views` 的 `body_language_inferred` 含 confidence 与 evidence）；置信度低/短文本
  标 `unknown` 或说明依据，不要凭国家/期刊猜。
- **版本**：`original`（原始语种原文）｜`translation`（完整译文）｜`abstract_only`（只有摘要/
  译文摘要）｜`duplicate`（重复记录）｜`preprint`｜`published`｜`accepted_manuscript`｜`unknown`。
  显式字段（`translation_of`、`abstract_only`、`is_duplicate`、`version`）优先；与脚本归一冲突时
  以显式字段为准并在 notes 说明。译文正文明细不等于原文正文；摘要-only 的证据只来自摘要。
- **归并**：相同 DOI/PMID/arXiv → 同一作品；显式 `translation_of`/`duplicate_of`/`version_of` →
  同一作品；同语种同标题或相同文本哈希 → 重复视图；跨语言标题相似但无显式证据 → 不自动合并
  （放 `possible_links` 供人工核对）。作品按 `version_map.works` 计一次。
- **重复视图**：必须在 `results` 里给 `version=duplicate` + `decision=exclude` + 合并依据；
  它不单独作为答案，也不使 `unique_works` 增加。
- **译文/摘要视图**：问题点名要译文/摘要版时可 include；同一作品（原文+译文都 include）在
  `unique_works` 里只算一篇。

## 覆盖、缺口与边界

- 每个问题的每个目标语言：有 include 结果，或 `gaps` 写 `language_gap`（question_id、language、
  detail、impact）。空答案写 `no_result`。`coverage.complete` 只有在所有问题 answered、所有
  目标语言覆盖且无部分导入时才可为 true；否则 false。
- 输入若只是组织方本地快照/视野（如 "no live coverage"、"unseen language"）：`limits` 必须写明
  只搜索了提供语料、未声称实时/全球/最新；`coverage` 的 claimed/completed 若给要一致。
- 未提供某目标语言的译法：术语表 `gaps` 声明 → 查询缺失记录在 `queries.missing_language_queries`
  → candidates `gaps` 里再次说明影响；不要静默漏掉语种。
- 元数据缺失/冲突（如 DOI 不一致、年份不同、作者不同）：在 `gaps` 记 `metadata_conflict` 或
  `missing_fields`，并说明采用了哪个值、依据是什么，不静默选一个。

## 异常与降级

| 情形 | 处理 |
|---|---|
| 视图正文缺失/只有题名 | 仍可返回已知条目，但 `missing_fields` 写 `full_text`、`version` 按实际（题名-only 至少 `unknown`/`abstract_only` 不适用时说明），match_terms 只能引题名中逐字存在的片段 |
| 某些语种无结果 | `gaps` 记 `language_gap`/`no_result` + question_id + language + impact；`coverage.complete=false`；问题状态 `partial`/`no_result` |
| 术语无对应译法 | 术语表 `gaps` 声明（concept_id/language/reason）；查询缺失记录；不要字面硬译 |
| 翻译服务失败/限额（若用 MT） | 写明 `mt_service` 服务/版本/失败原因；降级为 `agent_knowledge`+回译或在 gaps 说明；不声称已实时翻译 |
| 语种识别不确定 | 用声明语言；无声明且推断置信度低 → `unknown` + 说明依据或列 gap；不要凭国家/期刊猜 |
| 原文/译文版本冲突 | 以显式字段/DOI/版本信息为准；冲突写 `metadata_conflict`；不把译文当原文 |
| 同一论文多视图/重复计数 | version_map 归并；duplicate 必须 exclude；unique works 只计一次；在报告说明每组视图 |
| 跨语言标题相似但无证据 | 不自动合并，列 `possible_links`；在 limits/notes 说明是否人工核对 |
| 稿件/视图超长 | 分块读；检索用脚本；证据只需关键片段；不要只读标题就 include |
| 输入部分导入/接口错误 | `gaps` 记 `not_imported`/`api_error`/`permission`；`coverage.complete=false`；limits 说明 |
| 无任何候选 | `candidates.results` 可为空，questions 标 `no_result`，`gaps` 说明；不补造文献 |
| 文件解析失败 | 不假装成功；把失败写 `gaps`/`limits`，保留已完成结果 |
| 需要联网但无工具 | 不假装已联网；明确本地快照边界（limits）；需要外部核验的写 `missing_fields`/gap |

## 输出文件

| 文件 | 内容 |
|---|---|
| `term_table.json` | `case_id`、`questions[]`、`concepts[]`（源术语/别名/各语言译法：type/provenance/confidence/back_translation/semantic_risk/服务与版本/note；假朋友 why_not）、`gaps[]`、`notes` |
| `queries.json` | `questions[]`、`queries[]`（query_id、question_id、language、query、terms、excluded_false_friends、source_language、provenance、strategy、known_item_hints）、`missing_language_queries`、`gaps` |
| `version_map.json` | `works[]`（work_id、views、canonical_view、basis、confidence、languages、versions、titles、dois、included_result_ids、returned、counted_once）、`possible_links`、`counts`、`counting_rule`、`selected_works` |
| `candidates.json` | `case_id`、`search_scope`、`questions[]`、`results[]`（含 match_terms 与证据 id、risk_terms、back_translation、decision 等）、`coverage`、`computed_coverage`、`gaps`、`limits`、`summary`、`sources` |
| `backtranslation_checks.json` | `items[]`（result_id、question_id、view_id、decision、risk_terms、performed、back_translation、verdict、note）与 counts |
| `evidence.json` | `items[]`：`evidence_id`（`R#:m#`）、result_id/view_id/doc_id、term、quote、status、locator（block/page/section/char offsets）、spans；`counts` |
| `search_report.md` | 人读报告：问题与答案摘要、术语表与假朋友、逐语言查询式、语种/版本/去重归并、候选结果与命中证据、回译复核、缺口/覆盖/限制、方法/免责 |
| `result.json` | `case_id`、`status`、`summary`、`sources`、`uncertainty`、`change_records`、`run`，以及 `output_contract` 每个字段→相对路径（另含 `output_files`） |

## 质量自检清单（提交前）

- [ ] `validate_results.py` 与 `validate_outputs.py` 均 `RESULT: PASS`；outputs 只有文本文件。
- [ ] 每个 case 问题都在 `term_table.questions` 与 `candidates.questions`；每个问题有源语言
      查询 + 每个目标语言查询；没有目标语言被静默跳过（缺失必有 gap）。
- [ ] 每个译法有 provenance+confidence；`mt_service` 有服务+版本；低置信度/高风险有回译；
      假朋友有 `why_not` 且排除出查询。
- [ ] 每个 include 结果有逐字 `match_terms` 且 quote 可在视图文档定位；语种（body/metadata）、
      版本、来源、归属、DOI 与输入一致；没有伪造标识符。
- [ ] 重复视图 `version=duplicate` 且 `decision=exclude`；unique works 计数与 version_map 一致；
      译文/摘要视图标对了版本；没有把同一作品的不同视图算成多篇。
- [ ] 高风险术语命中（include）有回译复核且不是 `different_meaning`。
- [ ] `gaps`/`limits` 写清缺失语种/来源/部分导入与"本地快照、无实时覆盖"的边界；
      `coverage.complete` 与实际情况一致。
- [ ] `result.json` 含 `case_id` + `output_contract` 所有字段且指向存在文件；报告含各节。

## 最小调用示例（合成示例，非正式案例答案）

```bash
SKILL=/skills/weekly-skill; W=/app/work; O=/app/output; I=/input
python3 "$SKILL/scripts/probe_env.py" --work "$W"
python3 "$SKILL/scripts/discover_input.py" --input "$I" --work "$W"
python3 "$SKILL/scripts/extract_docs.py" --input "$I" --work "$W"
python3 "$SKILL/scripts/build_views.py" --work "$W"
python3 "$SKILL/scripts/version_map.py" --work "$W"
# 读 materials.txt / views.json / version_map.json → 写 work/term_table.json
python3 "$SKILL/scripts/build_queries.py" --work "$W"
python3 "$SKILL/scripts/corpus_search.py" --work "$W"
# 读 search_hits.json 并逐条核对 → 写 work/candidates.json
python3 "$SKILL/scripts/validate_results.py" --work "$W" --input "$I"
python3 "$SKILL/scripts/assemble_outputs.py" --input "$I" --work "$W" --output "$O"
python3 "$SKILL/scripts/validate_outputs.py" --input "$I" --work "$W" --output "$O"
```

示例输入：`examples/synthetic_case/`（3 部虚构作品 × 6 个视图，含原文/完整译文/摘要-only/重复）；
示例输出：`examples/example_output/`（`case_id=SELF-XLING-01`，**合成示例**）。复现：
`python3 scripts/selfcheck.py --work /tmp/xling-selfcheck`。

## 参考资源

- `reference/terminology_and_translation.md`：术语表构建、翻译出处/置信度、回译、假朋友、
  语种内形态与复合词、跨语言匹配策略。
- `reference/language_version_rules.md`：语种/版本标注、直接/间接证据、归并与去重规则、
  计数口径、常见误判。
- `reference/search_and_dedup_rules.md`：查询生成、检索范围/出处、候选筛选、覆盖/gap、边界声明。
- `reference/output_schema.md`：`term_table.json`、`candidates.json` 与全部输出的字段、示例、
  脚本 CLI。
- `templates/`：term_table / candidates 模板；`examples/`：合成案例与输出。
