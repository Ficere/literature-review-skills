# SUBMISSION — 跨语言文献检索：找到文献，也保留筛选依据

## 好任务

**真实问题**：同一项研究在不同语言里的写法差别很大：中文"细胞焦亡"、英文 pyroptosis、日文
片假名转写、德文本地复合词；缩写在不同语种指向不同概念；用户通常只用母语提问，检索系统只
返回母语论文，非英语原始研究、本地期刊与区域会议论文被系统性漏掉。简单翻译也解决不了：
字面同义词不是学科用词，译文与原文用词不一致导致召回骤降，译文与原文并非同一语义造成误配。
更麻烦的是版本：命中的是原文还是译文、同一篇论文是否以多个语种/重复记录虚高计数，往往没有
记录。判断这项工作做对，不看接入了多少翻译接口、报了多少语种，而看三件事：非英语文献是否被
真实找回、术语对齐是否经得起人工核对、每条命中能否说清来自哪个语种和哪个版本。

**为什么值得做**：跨语种检索要能用于系统综述、区域文献覆盖、方法学比较，必须做到：术语表可
审计（每个译法有出处、置信度、回译、假朋友排除）；逐语种查询可复核；每条命中绑定原文证据与
语种/版本/来源/归属；同一作品的多视图（原文/译文/摘要-only/重复）归并计数；无法核实的写
待复核/缺口，不声称实时覆盖或全球新颖性。本 Skill 把"术语表 → 查询 → 本地取回 → 视图归并 →
证据绑定 → 覆盖/缺口/边界"固化为可重复流程；平台用固定 3 个案例、基础 Agent vs 加载 Skill 的
Agent 对照（3 次重复）评效果与增益。本课题不负责整篇翻译、写作润色或未经授权的跨境抓取。

## 好作品

**入口**：`SKILL.md`（合法 `name`/`description` YAML frontmatter；何时用/不适用、12 条硬规则、
运行契约、Step 0–8 可复制命令、输入映射、术语/回译规则、语种版本去重规则、覆盖缺口边界、
异常降级、质量自检）。

**文件清单**（文本文件，无二进制/符号链接）：

| 路径 | 内容 |
|---|---|
| `SKILL.md` | 主流程、规则、输入映射、异常处理与自检 |
| `scripts/probe_env.py` | Python/工具/PDF 路线探测 → `work/env.json` |
| `scripts/discover_input.py` | 递归找 `case_id`、`output_contract`、文件清单、状态提示 |
| `scripts/extract_docs.py` | 文件（PDF/DOCX/TXT/MD/JSON/CSV/HTML/JSONL）与 case/JSON 中的视图/记录 → `[D# b#### p# §Section]` 可引用语料 + `facts/tables/records` |
| `scripts/xling_lib.py` | 重音/大小写/简单词形容忍的分词与短语定位、停用词+脚本语言检测、DOI 归一、case 问题提取 |
| `scripts/build_views.py` | 记录+文档 → views（view_id/doc_id/标题/作者/年份/DOI/来源/attribution/声明与推断语种/版本线索/显式 translation_of、duplicate_of、is_duplicate、abstract_only） |
| `scripts/version_map.py` | 确定性作品归并：相同 DOI + 显式 translation_of/duplicate_of/version_of + 同语种同标题 + 相同文本哈希 → works/canonical/basis/counts；跨语言仅列 `possible_links` 不自动合并 |
| `scripts/build_queries.py` | 校验术语表（provenance/confidence/type/回译/mt_service 服务+版本/假朋友 why_not/case 问题覆盖/目标语言译法或 gap）→ 生成逐语种查询（OR 扩展、短语引号、排除假朋友、glossary-derived provenance） |
| `scripts/corpus_search.py` | 仅在输入 views 上本地检索：命中术语+逐字 quote+偏移、标题命中、语言匹配、known-item 线索（DOI/标题/作者/年份）→ `search_hits.json` |
| `scripts/validate_results.py` | 硬门禁：问题覆盖与状态、view/work 一致性、版本/语种声明一致、显式 duplicate 必须 exclude、match_terms 逐字定位、DOI 防伪造、风险术语必须回译且 different_meaning 不能 include、目标语言缺失必须有 gap、coverage 与计算一致、limits 边界声明；写 `evidence.json` |
| `scripts/assemble_outputs.py` | 生成 `term_table.json`、`queries.json`、`version_map.json`（selected_works/计数）、`candidates.json`（summary）、`backtranslation_checks.json`、`evidence.json`、`search_report.md`、`result.json`（case_id+契约字段） |
| `scripts/validate_outputs.py` | 独立最终门禁：文本-only、契约字段、术语表/查询/归并/候选/证据/报告齐项、重复视图规则、计数一致、回译记录 |
| `scripts/selfcheck.py` | 合成案例端到端 + 17 个负例门禁 |
| `reference/terminology_and_translation.md` | 概念拆分、译法 type/provenance/confidence、回译流程、假朋友/误译来源、最小示例 |
| `reference/language_version_rules.md` | metadata/body 语种分开、版本枚举与声明约束、作品归并证据表、计数口径、常见错误 |
| `reference/search_and_dedup_rules.md` | 检索范围、查询生成、命中≠纳入、候选筛选字段、覆盖/gap/边界、计数一致 |
| `reference/output_schema.md` | `term_table.json`/`candidates.json` 与全部输出的字段、契约映射、脚本 CLI |
| `templates/term_table.template.json` / `templates/candidates.template.json` | 可复制模板 |
| `examples/` | 合成案例（3 作品×6 视图）+ 示例输出（`SELF-XLING-01`，明确标注示例） |

**关键设计（逐条对应评分点）**：

- **真正跑通跨语言链路**：原问题 → 源/目标语种 → 概念拆解与术语表 → 逐语种查询 → 本地取回 →
  逐条对齐原文证据。术语表、查询、命中、结果、证据、归并、缺口全部落盘可复核。
- **术语对齐经得起核对**：每个译法标明 type/provenance/confidence；低/中置信度高危译法必须
  回译；`mt_service` 必须写服务与版本；假朋友写 why_not 并排除出查询；报表按概念列出各语种
  译法与来源。校验会拒绝缺 provenance/confidence/回译/why_not 的术语表。
- **命中真实、语种/版本标对**：include 必须有逐字 quote（脚本定位 doc/block/page/section）；
  `language_of_body` 与 `language_of_metadata` 分开并与视图声明一致；`version` 受声明约束
  （duplicate/abstract-only/translation 不得误标 original）；DOI/PMID 必须来自输入（防伪造）；
  摘要-only 只能引摘要；`attribution` 保留输入出处。
- **去重计数**：`version_map.py` 只用 DOI/显式字段/同语种标题/文本哈希归并；显式重复视图必须
  `version=duplicate` + `decision=exclude`；unique works 只计一次；跨语言标题相似不自动合并
  （列 possible_links）；三处计数（version_map / computed_coverage / result summary）一致。
- **回译防误译**：include 命中低/中置信度或语义风险高的译法时必须 `back_translation.performed
  =true` + verdict + note；`different_meaning` 不能 include；`backtranslation_checks.json` 与报告
  逐条展示。
- **缺口/覆盖/边界诚实**：目标语言无 include 结果必须有 `language_gap` gap；空答案 `no_result`；
  `coverage.complete=true` 只在所有问题 answered、所有目标语言覆盖、无部分导入时允许（校验
  会拒）；`limits` 必须写明只基于输入本地语料/快照、无实时/未见语种/最新声明；报告明确"不
  声称实时覆盖、未见语种或全球新颖性"。
- **可靠体验**：中文+English 触发词；Step 0–8 可复制命令；输入覆盖 PDF/DOCX/TXT/MD/JSON/CSV/
  HTML/JSONL 与内嵌视图；异常表覆盖正文缺失、目标语种无结果、术语无译法、MT 失败、语种不确定、
  版本冲突、重复计数、跨语言标题相似、超长、部分导入、解析失败；`status ok/partial/failed`；
  仅标准库。
- **生态贡献**：术语/翻译规则、语种/版本/归并规则、检索/边界规则、schema、模板、合成案例与
  17 个负例自检；公开 GitHub 目录。
- **GitHub 公开链接 +5**：`GITHUB_URL.txt` 指向公开仓库目录（未登录 curl 200）。

**最小调用示例**（合成示例，非正式案例答案）：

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

## 好效果

**本地自检（真实执行）**：`python3 scripts/selfcheck.py --work <dir>` 在自造合成案例上跑通全流程，
输出 **`RESULT: PASS (75/75 checks)`**：

- 合成案例（3 部虚构作品 × 6 个视图）：`build_views` 把 6 条记录与 6 个文档关联，语种推断正确
  （V1 葡语、V2 英语）；`version_map` 归并为 3 篇作品：W1={V1,V2}（`translation_of`）、
  W2={V3,V4}（`translation_of`+abstract-only）、W3={V5,V6}（`duplicate_of`+同 DOI+同文本），
  canonical 均为原文视图，`unique_works=3`、`duplicate_views=1`。
- 术语表 7 个概念（葡↔英）：译法带 `provided_parallel_text`/`dictionary` 出处、置信度、回译；
  含 `broader`/`near_synonym` 风险译法与 3 个假朋友（"inactivation photodynamic"、"methyl blue"、
  "photosynthesis"，均带 why_not 并排除出查询）；`build_queries` 生成 6 条逐语种查询
  （Q1-pt/Q1-en、Q2-en/Q2-pt、Q3-pt/Q3-en）。
- `corpus_search` 在本地 6 视图上检索：Q1-pt 命中 V1、Q1-en 命中 V2、Q2-en 命中 V3、Q2-pt 命中
  V4、Q3-en 命中 V5；known-item DOI 线索对 V1 得 1.0。**命中仅作提示**，Agent 逐条核对。
- 7 条候选：5 include（R1 V1原文、R2 V2完整译文、R3 V3原文、R4 V4摘要-only译本、R5 V5原文）、
  1 duplicate exclude（R6 V6，合并依据写明）、1 误命中排除（R7 V4 在 Q1 中因词面重叠但属不同
  作品，说明 query-drift）；12 条 match_terms 逐字引文全部定位；R3 命中 broader 术语
  "photodynamic therapy" → 回译 `same_meaning` 并记录；`backtranslation_checks` 显示 performed=1。
- 覆盖：3 个问题全部 answered，所有目标语言有 include 结果；`coverage.complete=true`、gaps=0、
  limits 写明本地语料/无实时覆盖/无未见语种保证；`status=ok`；`unique_works=3`、
  `included_unique_works=3`、`duplicate_views_merged=1` 三处一致。
- 17 个负例（均应被拒）：伪造引文、伪造 DOI、显式 duplicate 被 include、duplicate 被改成
  original、目标语言缺失且无 gap、缺 gap 时 coverage.complete 仍为 true、风险术语无回译、
  `different_meaning` 仍 include、work_id 与 version_map 矛盾、低置信度译法无回译、`mt_service`
  无服务+版本、假朋友无 why_not、术语表漏 case 问题、outputs 放 PNG、缺契约字段、缺失语言加
  gap 后正确接受（partial 状态）、以及 gap 后组装状态为 partial。
- 示例输出见 `examples/example_output/`。

**诚实边界**：3 个正式隐藏案例的语料/schema 未公开，本地只在合成案例上验证流程与规则；未在
平台隐藏案例运行，**无平台分数**；基础 Agent vs Skill Agent 对照由平台生成。本 Skill 只搜索
输入提供的本地语料/快照，不联网、不做整篇翻译、不声称实时覆盖、未见语种或全球新颖性；语种
与版本以输入声明为准、启发式推断只作提示；所有无法核验的缺口/冲突写入 gaps/limits。
