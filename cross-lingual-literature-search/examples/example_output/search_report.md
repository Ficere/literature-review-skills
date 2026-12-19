# 跨语言文献检索报告 — SELF-XLING-01

- 检索范围：organizer-local snapshot: 6 views of 3 works provided in case.json (no live remote coverage)
- 生成时间：2026-12-19T00:11:16Z；状态：`ok`
- 视图 6 个 → 归并后独立作品 3 篇；候选结果 7 条（纳入 5 条，涉及 3 篇作品）；重复视图 1 个已合并；缺口 0 项
- 说明：本报告只基于输入提供的本地语料/快照与查询日志，不声称实时覆盖、未见语种或全球新颖性；语种/版本/归并依据逐条列出，供人工复核。

## 1. 研究问题与答案摘要

### Q1 [answered] Encontre o artigo original em português e a tradução completa publicada em inglês sobre a inativação fotodinâmica de biofilmes de Candida albicans com azul de metileno.

- 源语言：pt；目标语言：['en']；解释：Known-item, pt->en: locate the Portuguese original (V1/W1) and its published English full translation (V2/W1) on photodynamic inactivation of Candida albicans biofilms with methylene blue; reject the lexically similar Portuguese abstract of another work (V4/W2).
- 使用查询：Q1-pt, Q1-en；有纳入结果的语言：['en', 'pt']；缺失目标语言：[]

| 结果 | 作品 | 标题 | 年份 | 正文语种 | 元数据语种 | 版本 | 决定 | 相关性 | 来源 |
|---|---|---|---|---|---|---|---|---|---|
| R1 | W1 | Inativação fotodinâmica de biofilmes de Candida albicans com azul de m | 2022 | pt | pt | original | include | high | Revista Sintética de Microbiologia |
| R2 | W1 | Photodynamic inactivation of Candida albicans biofilms with methylene  | 2022 | en | en | translation | include | high | Synthetic Journal of Photobiology (publisher translation) |
| R7 | W2 | Terapia fotodinâmica antimicrobiana de biofilmes orais: um estudo in v | 2021 | pt | pt | abstract_only | exclude | low | Synthetic Journal of Oral Microbiology (resumo traduzido) |

### Q2 [answered] Find the English-language original study and its Portuguese abstract-only version on antimicrobial photodynamic therapy of oral biofilms.

- 源语言：en；目标语言：['pt']；解释：Known-item, en->pt: locate the English original (V3/W2) and its Portuguese abstract-only version (V4/W2) on antimicrobial photodynamic therapy of oral biofilms.
- 使用查询：Q2-en, Q2-pt；有纳入结果的语言：['en', 'pt']；缺失目标语言：[]

| 结果 | 作品 | 标题 | 年份 | 正文语种 | 元数据语种 | 版本 | 决定 | 相关性 | 来源 |
|---|---|---|---|---|---|---|---|---|---|
| R3 | W2 | Antimicrobial photodynamic therapy of oral biofilms: a synthetic in vi | 2021 | en | en | original | include | high | Synthetic Journal of Oral Microbiology |
| R4 | W2 | Terapia fotodinâmica antimicrobiana de biofilmes orais: um estudo in v | 2021 | pt | pt | abstract_only | include | high | Synthetic Journal of Oral Microbiology (resumo traduzido) |

### Q3 [answered] Localize o estudo original em inglês e a cópia duplicada sobre a inativação fotodinâmica mediada por azul de metileno de biofilmes orais multiespécies.

- 源语言：pt；目标语言：['en']；解释：Known-item, pt->en: locate the English original (V5/W3) and identify the explicit duplicate record (V6/W3); the duplicate is merged into W3 and excluded from the answer.
- 使用查询：Q3-pt, Q3-en；有纳入结果的语言：['en']；缺失目标语言：[]

| 结果 | 作品 | 标题 | 年份 | 正文语种 | 元数据语种 | 版本 | 决定 | 相关性 | 来源 |
|---|---|---|---|---|---|---|---|---|---|
| R5 | W3 | Methylene blue-mediated photodynamic inactivation of multispecies oral | 2020 | en | en | original | include | high | Synthetic Biofilm Letters |
| R6 | W3 | Methylene blue-mediated photodynamic inactivation of multispecies oral | 2020 | en | en | duplicate | exclude | low | Synthetic Biofilm Letters (duplicate record in aggregator) |

## 2. 术语表（术语扩展、翻译出处与回译）

| 概念 | 源术语（语言） | 各语言译法（类型/出处/置信度） | 假朋友（不用于检索） |
|---|---|---|---|
| C1 | inativação fotodinâmica (pt) | en:photodynamic inactivation [exact/provided_parallel_text/high] (回译: inativação fotodinâmica); en:photodynamic therapy [broader/dictionary/medium] (回译: terapia fotodinâmica) | inactivation photodynamic (en) — word-for-word calque; English literature uses 'photodynamic inactivation' |
| C2 | biofilme (pt) | en:biofilm [exact/provided_parallel_text/high] (回译: biofilme); en:biofilms [exact/provided_parallel_text/high] (回译: biofilmes) | — |
| C3 | Candida albicans (pt) | en:Candida albicans [exact/provided_parallel_text/high] (回译: Candida albicans); en:C. albicans [abbreviation/provided_parallel_text/high] (回译: Candida albicans) | — |
| C4 | azul de metileno (pt) | en:methylene blue [exact/provided_parallel_text/high] (回译: azul de metileno); en:methylthioninium chloride [near_synonym/dictionary/medium] (回译: cloreto de metiltionínio) | methyl blue (en) — different dye (acid blue 93), not methylene blue; would cause false positives |
| C5 | terapia fotodinâmica antimicrobiana (pt) | en:antimicrobial photodynamic therapy [exact/provided_parallel_text/high] (回译: terapia fotodinâmica antimicrobiana); en:aPDT [abbreviation/provided_parallel_text/high] (回译: terapia fotodinâmica antimicrobiana); en:antimicrobial photodynamic inactivation [near_synonym/dictionary/medium] (回译: inativação fotodinâmica antimicrobiana) | — |
| C6 | fotossensibilizador (pt) | en:photosensitizer [exact/provided_parallel_text/high] (回译: fotossensibilizador); en:photosensitiser [exact/dictionary/medium] (回译: fotossensibilizador) | photosynthesis (en) — look-alike of 'fotossíntese'; unrelated process, would retrieve plant papers |
| C7 | biofilmes orais (pt) | en:oral biofilms [exact/provided_parallel_text/high] (回译: biofilmes orais); en:oral biofilm [exact/provided_parallel_text/high] (回译: biofilme oral); en:multispecies oral biofilms [near_synonym/provided_parallel_text/medium] (回译: biofilmes orais multiespécies) | — |

## 3. 逐语言查询式

| 查询 | 问题 | 语种 | 查询式 | 排除的假朋友 | 出处 |
|---|---|---|---|---|---|
| Q1-pt | Q1 | pt | "inativação fotodinâmica" OR fotodinâmica OR biofilme OR biofilmes OR "Candida albicans" OR "C. albicans" OR "azul de metileno" OR "terapia fotodinâmica antimic | — | glossary-derived from term_table.json (no live machine translation; per-term pro |
| Q1-en | Q1 | en | "photodynamic inactivation" OR "photodynamic therapy" OR biofilm OR biofilms OR "Candida albicans" OR "C. albicans" OR "methylene blue" OR "methylthioninium chl | inactivation photodynamic, methyl blue, photosynthesis | glossary-derived from term_table.json (no live machine translation; per-term pro |
| Q2-en | Q2 | en | "photodynamic inactivation" OR "photodynamic therapy" OR biofilm OR biofilms OR "Candida albicans" OR "C. albicans" OR "methylene blue" OR "methylthioninium chl | inactivation photodynamic, methyl blue, photosynthesis | glossary-derived from term_table.json (no live machine translation; per-term pro |
| Q2-pt | Q2 | pt | "inativação fotodinâmica" OR fotodinâmica OR biofilme OR biofilmes OR "Candida albicans" OR "C. albicans" OR "azul de metileno" OR "terapia fotodinâmica antimic | — | glossary-derived from term_table.json (no live machine translation; per-term pro |
| Q3-pt | Q3 | pt | "inativação fotodinâmica" OR fotodinâmica OR biofilme OR biofilmes OR "Candida albicans" OR "C. albicans" OR "azul de metileno" OR "terapia fotodinâmica antimic | — | glossary-derived from term_table.json (no live machine translation; per-term pro |
| Q3-en | Q3 | en | "photodynamic inactivation" OR "photodynamic therapy" OR biofilm OR biofilms OR "Candida albicans" OR "C. albicans" OR "methylene blue" OR "methylthioninium chl | inactivation photodynamic, methyl blue, photosynthesis | glossary-derived from term_table.json (no live machine translation; per-term pro |

## 4. 语种、版本与去重归并

| 作品 | 视图 | 规范视图 | 语言 | 版本 | 归并依据 | 置信度 |
|---|---|---|---|---|---|---|
| W1 | V1, V2 | V1 | en, pt | original, translation | explicit translation_of: V1 | high |
| W2 | V3, V4 | V3 | en, pt | abstract_only, original | explicit translation_of: V3 | high |
| W3 | V5, V6 | V5 | en | duplicate, original | same DOI 10.5555/synth.en.0003; explicit duplicate_of: V5; same normalised title+language (en) | high |

- 计数规则：works are counted once (unique works = len(works)); views of the same work (original/translation/abstract-only/duplicate) are not counted as separate works
- W1：2 个视图（V1, V2）合并为 1 篇作品；纳入结果引用该作品 ✓
- W2：2 个视图（V3, V4）合并为 1 篇作品；纳入结果引用该作品 ✓
- W3：2 个视图（V5, V6）合并为 1 篇作品；纳入结果引用该作品 ✓

## 5. 候选结果、命中证据与回译复核

### R1 [include] Inativação fotodinâmica de biofilmes de Candida albicans com azul de metileno: um estudo in vitro sintético

- 作品/视图：W1 / V1（问题 Q1）；正文语种=pt，元数据语种=pt，版本=original；相关性=high；分数=1.0
- 标题译文（非原文，标注供检索对照）：Photodynamic inactivation of Candida albicans biofilms with methylene blue: a synthetic English translation of Silva & Costa (2022)
- 来源：Revista Sintética de Microbiologia；定位：case.json#views[0]；URL：https://example.org/synth/pt/0001
- 署名/归属（attribution）：Artigo original, Revista Sintética de Microbiologia (Silva & Costa, 2022)
- 决定理由：Portuguese original full text: title/DOI match the known-item hint and all Portuguese query terms occur in title/body; work W1.
- 回译复核：performed=False；verdict=not_needed；回译=；说明=No low/medium-confidence or risky term used for this match.
- 命中证据（逐字引文 + 定位）：
  - `R1:m1` 术语“inativação fotodinâmica”（pt，where=title）：“Inativação fotodinâmica de biofilmes de Candida albicans com azul de metileno” — D1 b0001 p1 §
  - `R1:m2` 术语“biofilme”（pt，where=body）：“biofilmes de Candida albicans” — D1 b0001 p1 §

### R2 [include] Photodynamic inactivation of Candida albicans biofilms with methylene blue: a synthetic English translation of Silva & Costa (2022)

- 作品/视图：W1 / V2（问题 Q1）；正文语种=en，元数据语种=en，版本=translation；相关性=high；分数=0.95
- 标题译文（非原文，标注供检索对照）：（原文为葡萄牙语；标题译文为已发表英文译本题名）
- 来源：Synthetic Journal of Photobiology (publisher translation)；定位：case.json#views[1]；URL：https://example.org/synth/en/0001
- 署名/归属（attribution）：Publisher full translation of Silva & Costa (2022), Revista Sintética de Microbiologia
- 决定理由：Published full English translation of the Portuguese original (explicit translation_of=V1); attribution preserved; counted within the same work W1, not as a new work.
- 回译复核：performed=False；verdict=not_needed；回译=；说明=Matched terms are high-confidence parallel-text equivalents.
- 命中证据（逐字引文 + 定位）：
  - `R2:m1` 术语“photodynamic inactivation”（en，where=title）：“Photodynamic inactivation of Candida albicans biofilms with methylene blue” — D2 b0001 p1 §
  - `R2:m2` 术语“methylene blue”（en，where=title）：“with methylene blue” — D2 b0001 p1 §

### R3 [include] Antimicrobial photodynamic therapy of oral biofilms: a synthetic in vitro study

- 作品/视图：W2 / V3（问题 Q2）；正文语种=en，元数据语种=en，版本=original；相关性=high；分数=1.0
- 标题译文（非原文，标注供检索对照）：Terapia fotodinâmica antimicrobiana de biofilmes orais: um estudo in vitro sintético
- 来源：Synthetic Journal of Oral Microbiology；定位：case.json#views[2]；URL：https://example.org/synth/en/0002
- 署名/归属（attribution）：Original article, Synthetic Journal of Oral Microbiology (Nguyen & Patel, 2021)
- 决定理由：English original full text; known-item title/DOI match; the broader query term 'photodynamic therapy' is documented and back-translation-checked.
- 风险术语（低/中置信度或语义风险）：[{'term': 'photodynamic therapy', 'type': 'broader', 'confidence': 'medium', 'semantic_risk': 'medium'}]
- 回译复核：performed=True；verdict=same_meaning；回译=terapia fotodinâmica；说明=Broader term 'photodynamic therapy' back-translates to 'terapia fotodinâmica'; same domain meaning confirmed; the result is anchored by the exact title match 'Antimicrobial photodynamic therapy of oral biofilms'.
- 命中证据（逐字引文 + 定位）：
  - `R3:m1` 术语“antimicrobial photodynamic therapy”（en，where=title）：“Antimicrobial photodynamic therapy of oral biofilms” — D3 b0001 p1 §
  - `R3:m2` 术语“oral biofilms”（en，where=title）：“oral biofilms” — D3 b0001 p1 §
  - `R3:m3` 术语“photodynamic therapy”（en，where=title）：“photodynamic therapy” — D3 b0001 p1 §

### R4 [include] Terapia fotodinâmica antimicrobiana de biofilmes orais: um estudo in vitro sintético (resumo em português)

- 作品/视图：W2 / V4（问题 Q2）；正文语种=pt，元数据语种=pt，版本=abstract_only；相关性=high；分数=0.9
- 标题译文（非原文，标注供检索对照）：Antimicrobial photodynamic therapy of oral biofilms: a synthetic in vitro study (Portuguese abstract)
- 来源：Synthetic Journal of Oral Microbiology (resumo traduzido)；定位：case.json#views[3]；URL：https://example.org/synth/pt/0002
- 署名/归属（attribution）：Resumo traduzido do artigo original de Nguyen & Patel (2021)
- 决定理由：Portuguese abstract-only translation of the English original (explicit translation_of=V3 and abstract_only flag); included as the requested Portuguese view but evidence is limited to the abstract.
- 回译复核：performed=False；verdict=not_needed；回译=；说明=Source-language Portuguese terms matched directly.
- 命中证据（逐字引文 + 定位）：
  - `R4:m1` 术语“terapia fotodinâmica antimicrobiana”（pt，where=title）：“Terapia fotodinâmica antimicrobiana de biofilmes orais” — D4 b0001 p1 §
  - `R4:m2` 术语“azul de metileno”（pt，where=abstract）：“O azul de metileno foi usado como fotossensibilizador” — D4 b0001 p1 §

### R5 [include] Methylene blue-mediated photodynamic inactivation of multispecies oral biofilms (synthetic example)

- 作品/视图：W3 / V5（问题 Q3）；正文语种=en，元数据语种=en，版本=original；相关性=high；分数=1.0
- 标题译文（非原文，标注供检索对照）：Inativação fotodinâmica mediada por azul de metileno de biofilmes orais multiespécies (exemplo sintético)
- 来源：Synthetic Biofilm Letters；定位：case.json#views[4]；URL：https://example.org/synth/en/0003
- 署名/归属（attribution）：Original article, Synthetic Biofilm Letters (Garcia & Kim, 2020)
- 决定理由：English original full text; title/DOI match the known-item hint; duplicate view V6 belongs to the same work and is merged.
- 回译复核：performed=False；verdict=not_needed；回译=；说明=High-confidence parallel-text equivalents matched in the title.
- 命中证据（逐字引文 + 定位）：
  - `R5:m1` 术语“photodynamic inactivation”（en，where=title）：“Methylene blue-mediated photodynamic inactivation of multispecies oral biofilms” — D5 b0001 p1 §
  - `R5:m2` 术语“methylene blue”（en，where=title）：“Methylene blue-mediated photodynamic inactivation” — D5 b0001 p1 §

### R6 [exclude] Methylene blue-mediated photodynamic inactivation of multispecies oral biofilms (synthetic example)

- 作品/视图：W3 / V6（问题 Q3）；正文语种=en，元数据语种=en，版本=duplicate；相关性=low；分数=1.0
- 来源：Synthetic Biofilm Letters (duplicate record in aggregator)；定位：case.json#views[5]；URL：https://example.org/synth/en/0003
- 署名/归属（attribution）：Original article, Synthetic Biofilm Letters (Garcia & Kim, 2020); duplicate record
- 决定理由：Explicit duplicate record of V5 (same DOI 10.5555/synth.en.0003, is_duplicate=true, duplicate_of=V5); merged into work W3 and not counted as a separate answer.
- 回译复核：performed=False；verdict=not_needed；回译=；说明=

### R7 [exclude] Terapia fotodinâmica antimicrobiana de biofilmes orais: um estudo in vitro sintético (resumo em português)

- 作品/视图：W2 / V4（问题 Q1）；正文语种=pt，元数据语种=pt，版本=abstract_only；相关性=low；分数=0.55
- 来源：Synthetic Journal of Oral Microbiology (resumo traduzido)；定位：case.json#views[3]；URL：https://example.org/synth/pt/0002
- 署名/归属（attribution）：Resumo traduzido do artigo original de Nguyen & Patel (2021)
- 决定理由：Lexical overlap on Portuguese query terms but this is the Portuguese abstract of a different work (W2, oral biofilms, Nguyen & Patel), not the Candida albicans known item asked in Q1; excluded as query-drift false positive.
- 回译复核：performed=False；verdict=not_needed；回译=；说明=
- 命中证据（逐字引文 + 定位）：
  - `R7:m1` 术语“terapia fotodinâmica antimicrobiana”（pt，where=title）：“Terapia fotodinâmica antimicrobiana de biofilmes orais” — D4 b0001 p1 §

## 6. 回译/误译复核记录

| 结果 | 问题 | 视图 | 风险术语 | 是否回译 | 结论 | 说明 |
|---|---|---|---|---|---|---|
| R1 | Q1 | V1 | — | False | not_needed | No low/medium-confidence or risky term used for this match. |
| R2 | Q1 | V2 | — | False | not_needed | Matched terms are high-confidence parallel-text equivalents. |
| R3 | Q2 | V3 | photodynamic therapy | True | same_meaning | Broader term 'photodynamic therapy' back-translates to 'terapia fotodinâmica'; same domain meaning confirmed; the result is anchored by the exact title match 'Antimicrobial photodynamic therapy of oral biofilms'. |
| R4 | Q2 | V4 | — | False | not_needed | Source-language Portuguese terms matched directly. |
| R5 | Q3 | V5 | — | False | not_needed | High-confidence parallel-text equivalents matched in the title. |
| R6 | Q3 | V6 | — | False | not_needed |  |
| R7 | Q1 | V4 | — | False | not_needed |  |

## 7. 缺口、覆盖与限制

本次输入范围内未记录缺口（不代表不存在，见限制）。

**覆盖声明**：
- Q1：目标语言 ['en']；有纳入结果 ['en', 'pt']；缺失 []
- Q2：目标语言 ['pt']；有纳入结果 ['en', 'pt']；缺失 []
- Q3：目标语言 ['en']；有纳入结果 ['en']；缺失 []

**限制：**
- Only the organizer-local corpus of 6 views (3 works) was searched; no live remote coverage, no unseen-language coverage, and no claim of latest publication or global novelty.
- Language/version labels rely on provided metadata plus heuristic detection; spot-check before external reuse.
- Synthetic self-check example; not a formal case result.

## 8. 方法、语种判断与免责

- 流程：`probe_env` → `discover_input` → `extract_docs` → `build_views`（记录+全文→视图，语种启发式判断）→ `version_map`（DOI/显式字段/同语种标题/文本哈希归并）→ Agent 写 `work/term_table.json` → `build_queries`（术语表→逐语种查询）→ `corpus_search`（仅在输入语料上检索）→ Agent 写 `work/candidates.json` → `validate_results` → `assemble_outputs` → `validate_outputs`。
- 语种判断：以输入声明的 body/metadata language 为准；无声明时使用脚本/停用词启发式并标注置信度；置信度低时在结果中写明依据并可能列为待复核。
- 版本判断：original / translation / abstract_only / duplicate / preprint 等；同一作品的多视图只计 1 篇（unique works），重复视图不单独计为答案。
- 翻译/回译：查询由术语表生成，不声称实时机器翻译；每个译法记录出处、置信度与（必要时的）回译；低/中置信度或语义风险高的术语命中时必须回译复核，`different_meaning` 不得纳入。
- 未做：实时数据库/网络检索、未见语种覆盖、全球新颖性或最新发表声明、整篇翻译。

