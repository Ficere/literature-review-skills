# 术语表、翻译出处、回译与假朋友

跨语言检索的核心不是"把问题整句翻译"，而是**把概念对齐到各语种的学科用词**，并让每条对齐
可审计：用了什么词、从哪来、有多确定、是否同义、哪些近形词不能碰。

## 1. 从问题到概念

1. 把研究问题/已知条目拆成 3–8 个**检索概念**（研究对象、干预/暴露、结局、材料/方法、限定词）。
2. 每个概念选一个源语言 `source_term`（问题里的原词），必要时给 `aliases`（同义/缩写/复数/
   本地写法）；`source_language` 写 ISO 代码（pt/en/es/fr/de/it/nl/zh/ja/ko/ru…）。
3. 对每个目标语言给出 `translations[lang]`：可以多个（同义词/缩写/拼写变体/上下位），每条
   带 `type`、`provenance`、`confidence`、`back_translation`、`semantic_risk`、可选
   `translation_service`/`translation_version`/`note`。
4. 已知条目（known-item）线索（标题/DOI/作者/年份，来自 `known_item_hints` 或问题本身）单独
   用于核对，不要把线索当成"必须逐字出现"的查询词硬塞进术语表；但可把线索中的关键名词加进
   概念以生成查询。

## 2. `type`（译法关系）

| type | 含义 | 例 |
|---|---|---|
| `exact` | 学科里对应同一概念的标准译法 | inativação fotodinâmica ↔ photodynamic inactivation |
| `near_synonym` | 近义/常用变体（可能语境略窄） | fotossensibilizador ↔ photosensitizer/photosensitiser |
| `abbreviation` | 缩写/首字母缩略词 | terapia fotodinâmica antimicrobiana ↔ aPDT |
| `transliteration` | 音译/转写（中日韩/俄语人名、术语） | — |
| `broader` | 上位概念（检索扩展用，可能召回过多） | inativação fotodinâmica → photodynamic therapy |
| `narrower` | 下位概念（可能漏检） | — |
| `literal` | 字面直译（高风险，需回译） | — |
| `other` | 其他（在 note 说明） | — |

**优先 exact / abbreviation / near_synonym（并带证据）**；`broader`/`narrower` 只作扩展，
必须回译并在结果说明其作用；`literal` 基本不可直接用于 include，除非回译确认同义并有原文
平行文本支持。

## 3. `provenance`（译法出处）

| provenance | 何时用 | 要求 |
|---|---|---|
| `provided_parallel_text` | 输入里有原文+译文平行文本（如 publisher translation 的标题/摘要/正文） | 在 note 写哪条视图/句子 |
| `provided_glossary` | 输入明确提供术语表/对照表 | note 写条目 |
| `dictionary` | 通用词典/领域词表 | 写词典名（可放 note）；置信度通常 medium |
| `agent_knowledge` | 模型自身语言知识，输入无直接依据 | 置信度谨慎；低/中必须回译；在 limitations/说明中标注 |
| `mt_service` | 使用了机器翻译服务 | **必须写 `translation_service` 与 `translation_version`**；不得声称实时；服务失败写进 gaps |

**不能声称**：没有调用翻译服务就不要写 `mt_service`；也不能说"已实时检索/已翻译全文"。

## 4. `confidence` 与 `semantic_risk`

- `confidence`：high（平行文本/术语表直接支持或术语标准唯一）；medium（词典/领域常用但我方
  无平行证据）；low（字面/生僻/学科不确定/缩写歧义）。
- `semantic_risk`：low/medium/high（是否可能"词面对应、语义不同"或范围不同）。
- **规则**：`low` 置信度、`type ∈ {literal, broader, narrower}` 或 `semantic_risk=high` 的译法
  **必须有具体 `back_translation`**（把译法再译回源语言，写清是否同义）。
- 若同一缩写在不同语种指向不同概念（如 "aPDT" vs 某本地缩写），在 `false_friends` 或
  `note` 说明，并在查询里限定语境词。

## 5. 回译（back-translation）怎么做

1. 选高风险译法（低频/低置信度/上下位/字面/缩写/多义词/跨语种冲突）。
2. 把该译法（或短语）再译回源语言（或源语言对应的学科说法），写出回译文本。
3. 比较回译与 `source_term` 的概念范围：
   - `same_meaning`：同义/同一概念 → 可用于查询/纳入；
   - `different_meaning`：词面像但语义不同 → **不得用于 include**，从查询删除或降级为排除词；
   - `partially`/范围不同 → 写 note，降为 broader/narrower，必要时不用于 include。
4. 在 `candidates.json` 中，**纳入结果若命中风险术语**，必须写
   `back_translation: {performed: true, back_translation, verdict, note}`；未命中风险术语可写
   `verdict: not_needed`（或省略）。`verdict=different_meaning` 的结果不能 include。

## 6. 假朋友（false friends）与误译来源

| 来源 | 例 | 处理 |
|---|---|---|
| 字面直译 | inactivation photodynamic（应为 photodynamic inactivation） | 列 false_friends（why_not="word-for-word calque"），不进查询 |
| 近形不同概念 | photosynthesis vs photosensitizer | false_friends + why_not；查询里避免 |
| 同形异义 | 缩写/普通词在另一语种有别的学科含义 | false_friends/note，限定语境词 |
| 语序/复合词 | 德语复合词、葡萄牙语形容词后置、日文汉字词 | 用 `aliases` 与多个译法覆盖；查询用引号短语 + OR |
| 词形变化 | plural/gender/连字符 | 译文给常见词形或在 alias 覆盖；检索端已做重音/词形容忍匹配（查 `corpus_search` 的匹配规则） |

## 7. 术语表最小示例（合成）

```json
{
  "concept_id": "C4", "source_term": "azul de metileno", "source_language": "pt", "aliases": [],
  "translations": {"en": [
    {"term": "methylene blue", "type": "exact", "provenance": "provided_parallel_text",
     "confidence": "high", "back_translation": "azul de metileno"},
    {"term": "methylthioninium chloride", "type": "near_synonym", "provenance": "dictionary",
     "confidence": "medium", "semantic_risk": "medium", "back_translation": "cloreto de metiltionínio"}
  ]},
  "false_friends": [
    {"term": "methyl blue", "language": "en",
     "why_not": "different dye (acid blue 93), not methylene blue; would cause false positives"}
  ]
}
```

## 8. 覆盖检查

- 每个问题的每个目标语言，至少有一个概念给出了该语言的译法（否则 `term_table.gaps` 声明）；
- 关键概念（研究对象/干预/结局）缺译法 → 即使整体能查，也要在 gaps/limits 说明；
- 已知条目线索（标题/DOI）与术语表并行使用：术语表负责"跨语种找到"，线索负责"确认是这一篇"。

## 9. 常见错误（校验会拒绝或降级）

- 译法没有 `provenance` 或 `confidence`；
- `mt_service` 没写服务/版本；
- low 置信度 / broader / narrower / literal / semantic_risk=high 的译法没有回译；
- 假朋友没有 `why_not`；
- 把字面直译当 exact；把 target 语言写成 source 语言（无跨语言目标）；
- 问题未覆盖（输入问题在术语表里缺 id/文本不匹配）；
- 用回译后的词冒充原文引文（证据必须是原文逐字）。
