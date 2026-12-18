# 证据契约：逐字引文、未报告项与定位

## 1. 引文（`quote`）

- 从 `work/materials.txt`（或原文 PDF 文本）**逐字复制**，不要转述、不要翻译、不要改写标点。
- 可以跨句：用 `...`、`…` 或 `[...]` 连接各段，**每段都必须是原文连续子串**；脚本按顺序
  定位，全部命中才算 `verbatim_with_ellipsis`。
- 标点/空白差异：NFKC、弯引号/破折号统一为 ASCII、连续空白折叠为一个空格后匹配。全半角
  差异一般可容忍；大小写不一致会被标记 `case_insensitive`（建议仍按原样复制）。
- 不能拼接不同位置造成原文没有的句子；不要省略否定词/限定词而改变原意。
- 多语言文献：引文保留**原语言**原文；需要中文解释时写在 `note` 或 rationale 中。把外语
  翻成中文再当 `quote` 会定位失败。
- 表格/图：可引用表题、图注、表内可读文字；在 rationale/note 中注明表/图编号与页/节。
  仅存在于图像中的内容（文本层读不到）不要当逐字证据；如必须使用，先 OCR 并把 OCR 得到
  的文本逐字复制，同时标注 `note: "OCR from figure/table, verify"`。

### 证据条目形态

```json
{"id": "E01", "quote": "Participants and outcome assessors were not blinded.", "note": "Methods, blinding"}
```

`id` 文档内唯一（`E01`、`E02`…）；跨文档引用时在判断里写本地 id，脚本会登记为
`D#:E##`。证据应放在**引用它的那篇文献**的 `evidence[]` 里。

## 2. 未报告项（absence）

"没报告"本身是结论，必须能被复核：给出**具体**检索词，脚本在全文检索，确保一个都不出现。

```json
{"id": "E04", "not_reported": true, "search_terms": ["power calculation", "sample size calculation", "sample size estimation"], "note": "Methods 与全文未找到样本量依据"}
```

- `search_terms` 至少 2 个，宜 2–6 个：具体短语/同义词/报告规范关键词（按原文语言）。
- **不要用泛词**（"sample"、"size"、"method"、"注册"单独出现）——它们在全文几乎必然出现，
  会被判 `absence_contradicted`，也不能证明"未报告"。
- 若任一检索词命中（不区分大小写、空白规范化），脚本返回 `absence_contradicted` 并列出
  命中词：说明原文其实报告了该内容，应改用逐字引文，或换更精确的检索词后重查。
- 只有当"未报告"本身构成报告缺陷时才把它用于判断（如没有样本量依据/未注册/未报告伦理）；
  不要把"某个泛概念没出现"当成研究质量低。

## 3. 定位与状态

`grade_appraisal.py` / `locate_evidence.py` 会为每条证据生成：

- `status`：`verbatim` | `verbatim_with_ellipsis` | `case_insensitive` | `verified_absence`
  | `not_found` | `absence_contradicted` | `doc_not_found` | `empty`
- `locator`：`doc`、`block_id`、`page`、`section`、`char_start`、`char_end`；
  多条 span（省略号/跨块）时有 `all_blocks` 与 `span_count`。
- `spans[]`：每段命中位置的明细（block/page/section/char）。

只有 `verbatim*` / `case_insensitive` / `verified_absence` 可用于判断；其余都会让
`grade_appraisal.py` 报错（`RESULT: FAIL`），必须修正。

## 4. 判断的证据最低要求（脚本强制）

| 判断 | 逐字引文 | 未报告项 | 说明 |
|---|---|---|---|
| `low_concern` | 必需（≥1） | 不足以单独支持 | 必须有正向证据证明关键做法有报告 |
| `some_concerns` | 或 | 可单独支持 | 依据可以是原文缺点或经确认的缺项 |
| `high_concern` | 必需（≥1） | 不足以单独支持 | 严重缺陷必须是原文可见的事实，而非"没写" |
| `unclear` | 可选 | 可选 | 必须写清缺什么/为何不能判 |
| `not_applicable` | 不必 | 不必 | 必须写清适用性理由 |

`reporting[]`：`reported` 需要逐字引文；`not_reported` 需要 `verified_absence` 证据；
`unclear`/`not_applicable` 可不带证据。引用不存在的证据 id 会直接报错。

## 5. 找不到引文时怎么办

1. 回 `work/materials.txt` 找原句，逐字复制（注意连字符 `-`/`–`、括号、百分号、引号）。
2. 确认该文本在 `D#` 文档里：PDF 提取可能跨页/跨栏，可用 `...` 连接两段。
3. 还是找不到 → 该判断不能依赖这句引文：改用其他能命中的证据，或把判断降为 `unclear`，
   或把 `scope` 改为 `partial_text`/`unknown` 并在限制里说明。
4. 不要修改 `source_index.json`、`evidence.json` 或脚本去"让它过"。

## 6. 数量与篇幅

- 每篇通常 6–15 条证据足够：每个核心维度 1–3 条、类型检查点/报告条目按需引用，可复用同一
  证据 id（如同一句同时支持设计与盲法）。
- 报告里的证据定位表会自动列出被引用的每条证据摘要与位置。
- 引文太长时截取关键句（必须是原文连续片段）；不要贴整段 2000 字。
