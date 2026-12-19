# 语种、版本与去重归并规则

## 1. 两种语言标注（必须分开）

| 字段 | 含义 | 依据 |
|---|---|---|
| `language_of_metadata` | 题名/摘要/元数据字段的语言 | 输入 `metadata_language`/`language`/`lang` 声明；无声明则看题名/摘要文本（推断置信度）；不能确定写 `unknown` |
| `language_of_body` | 正文（full text/abstract）的语言 | 输入 `body_language`/`language` 声明；无声明则看正文文本；仅有摘要时 = 摘要语言 |

- 用 ISO 639-1 代码（pt/en/es/fr/de/it/nl/zh/ja/ko/ru/ar/el/he/hi/th…）或 `unknown`。
- 输入声明的值优先；与推断冲突时以声明为准并在 notes 写"声明 vs 推断"依据；没有声明且推断
  置信度低时写 `unknown`，在 `missing_fields`/gaps 说明。
- 常见误判：把期刊所在国家当语种；把 DOI/出版商语言当正文语种；把英译标题当原文语种；
  把日文汉字当中文（有假名才是日文）；短文本/标题-only 语言不可靠。
- `build_views.py` 的 `body_language_inferred` 给 {lang, confidence, evidence}；`title_language_inferred`
  给题名语种。它们只是提示，不替代声明。

## 2. 版本类型（`version`）

| version | 含义 | 判定依据 |
|---|---|---|
| `original` | 原始语种原文（完整） | `version=original`/无相反字段且正文完整、语言=源语言 |
| `translation` | 完整译文（另一语种） | 显式 `translation_of`/`version=translation`/平行文本标题匹配；**正文语种不同于原文** |
| `abstract_only` | 只有摘要（或译文摘要） | `abstract_only=true`/`version=abstract_only`/文本仅摘要 |
| `duplicate` | 重复记录（同作品同版本再次出现） | `is_duplicate=true`/`duplicate_of`/`version=duplicate`/相同 DOI+标题/相同文本 |
| `preprint` | 预印本（未正式发表） | `version=preprint`/medRxiv/bioRxiv/arXiv 等标识 |
| `published` | 正式出版版本（Version of Record） | `version=published` |
| `accepted_manuscript` | 接收稿/作者稿 | `version=accepted_manuscript`/postprint |
| `unknown` | 无法判定 | 缺版本信息 |

**约束**（脚本会校验）：

- 显式 duplicate/`is_duplicate=true` 的视图：`version` 必须是 `duplicate`，`decision` 必须是
  `exclude`（合并、不作为独立答案）。若问题专门问"重复记录"，可在 `questions.notes` 或
  `rationale` 说明，但仍按合并口径计数。
- 显式 `abstract_only=true` 的视图：`version` 必须是 `abstract_only`（除非同时 duplicate → `duplicate`）。
- 显式 `translation_of`/`version=translation` 的视图：`version` 必须是 `translation`、`abstract_only`
  或 `duplicate`（取决于它是否完整/仅摘要/重复）。
- 输入声明的 `version`（如 `translation`）与结果 `version` 不一致会被拒绝；声明值无法识别时
  按内容判断并在 notes 写依据。
- **摘要-only 的证据边界**：只能引用摘要/题名里逐字出现的文本；`missing_fields` 可写
  `full_text`；不要把摘要没写的内容当"未报告"或"不存在"。

## 3. 作品（work）归并

同一篇论文可能以多个视图出现：原文、出版商译文、摘要-only 翻译、聚合器重复记录、预印本等。
`version_map.py` 只用确定性证据归并：

| 证据 | 归并 | confidence |
|---|---|---|
| 相同规范 DOI（`10.xxxx/...`，忽略大小写/前缀） | 同一 work | high |
| 显式 `translation_of` / `duplicate_of` / `version_of`（view/record id 或 DOI） | 同一 work | high |
| 同语种 + 规范化标题相同（≥12 字符） | 同一 work（重复视图） | medium |
| 同语种 + 索引文本哈希相同（≥200 字符） | 同一 work | high |
| 跨语言标题相似（无显式字段/相同标识） | **不自动合并** → `possible_links` 供人工核对 | — |

- `works[]` 每个含 `work_id`、`views`、`canonical_view`、`basis`、`confidence`、`languages`、
  `versions`；canonical view 优先原文/完整文本，排除 duplicate/abstract-only（除非只有这些）。
- 计数口径：**unique works = len(works)**；`views` 只是视图数。同一作品的原文+译文都 include
  时，作品只计一次；`included_unique_works` 是纳入结果涉及的 work 数。
- 不得把不同作品合并；也不得把同一作品拆成多篇计数。`possible_links` 里未核对的跨语言相似
  不计入归并，必要时在 limits/notes 说明是否人工核对。
- 三处计数必须一致：`version_map.counts.unique_works` = `candidates.computed_coverage.unique_works`
  = 结果中的 `coverage.unique_works`（若给出）。`duplicate_views` 同理。

## 4. 常见错误

| 错误 | 后果 | 正确做法 |
|---|---|---|
| 把译文标题当原文标题 | 语种/版本标错 | 标题保留原文标题；译文放 `title_translation`（注明译文） |
| 把摘要-only 当全文 | 过度声称证据 | version=abstract_only；缺失字段写 full_text |
| 把重复记录当新作品 | 虚高计数 | version=duplicate + exclude + 合并依据 |
| 把同一作品的译文/原文算两篇 | unique works 虚高 | 归并到同一 work；只计一次 |
| 跨语言标题相似就合并 | 错并不同作品 | 只列 possible_links，不自动合并 |
| 没有声明时凭国家猜语言 | 语种标错 | 用文本判断（置信度+证据）或 unknown |
| 把 DOI 写错/编一个 | 伪造标识符（校验失败） | 只用输入里出现过的 DOI/PMID |
| 译文/预印本与正式版冲突时静默选一个 | 不可复核 | 记 metadata_conflict / 在 notes 说明采用值与理由 |

## 5. 示例（合成案例）

- W1：V1 葡萄牙语原文（version=original，body=pt，metadata=pt）+ V2 英文完整译文
  （version=translation，body=en，translation_of=V1）→ 同 DOI 不同（pt.0001 vs en.0001），
  靠显式 `translation_of` 归并；canonical=V1。
- W2：V3 英文原文 + V4 葡萄牙语摘要-only（abstract_only=true，translation_of=V3）→ 归并 W2；
  canonical=V3；V4 include 时 evidence 仅来自摘要。
- W3：V5 英文原文 + V6 重复记录（is_duplicate=true，duplicate_of=V5，同 DOI）→ 归并 W3；
  V6 必须 exclude；unique works=3，views=6，duplicate_views=1。
