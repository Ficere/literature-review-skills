# 类型、严重度、核验状态与依据

## 1. 问题类型（`type`）

| type | 含义 | 必须满足 | 例 |
|---|---|---|---|
| `factual_error` | 稿件内部事实/数字矛盾，或对输入明确要求/指南的事实错误 | `verification=verified`；依据为 `manuscript_internal`（≥2 条逐字引文）或 `input_guideline` | 摘要 n=64 vs 方法 n=60；正文称"随机"但方法写"便利抽样" |
| `norm_violation` | 违反通用规范或输入指南的明确条目 | `verification=verified`；依据为 `general_norm`（规范库 id）/`input_guideline`/`manuscript_internal` | 人类研究无伦理批准声明；指南要求数据可用性声明而全文无；正文引用 [5] 无参考文献条目 |
| `evidence_insufficient` | 应当报告/证明的内容缺失，或论据不足以支持断言 | `verification=verified`（基于已核验缺项） | 只报 p 值无效应量/CI；声称"首次"无依据 |
| `suggestion` | 建议性改进；不是违规 | 任意核验状态（依据可为规范/稿件/外部未核验） | 引用条目未被正文引用（清理项）；过度表述；资助未披露（非强制） |
| `pending_review` | 当前输入无法核实，需外部/人工复核；**不是错误结论** | `verification=needs_external_check` 或 `unverifiable` | DOI 无法离线解析；图表是否原创/需许可；是否重复发表/抄袭 |

**不要**：把"没报告"写成 `factual_error`；把风格差异写成 `norm_violation`；把"可能"写成
学术不端定论。

## 2. 严重度（`severity`）

| severity | 标准 | 依据限制 |
|---|---|---|
| `critical` | 已核验的关键矛盾/实质缺陷，或输入指南强制项关键缺失，足以影响结论可信度/合规性 | 必须 `verified` 且 `basis.kind` ∈ {`manuscript_internal`, `input_guideline`}；**仅通用规范（general_norm）不能给 critical** |
| `major` | 重要规范缺项或实质方法/报告缺陷 | 任意已核验依据 |
| `minor` | 局部缺项/格式/次要声明 | 已核验或建议 |
| `info` | 提示/可选建议/待复核的 info 级事项 | 任意 |

严重度不是"吐槽强度"：它影响作者修改优先级。同类问题保持一致（如"期刊强制声明缺失"一般
major；"未引用条目"一般 info；"风格差异"不高于 info 且通常是 suggestion 或不报）。

## 3. 核验状态（`verification`）

- `verified`：已由稿件原文（逐字引文/全文检索确认缺项）或输入指南核对。
- `needs_external_check`：需联网/外部权威（DOI 解析、数据库检索、机构确认、图像取证）。
- `unverifiable`：当前材料/工具无法核验，且不一定有外部途径。

**规则**：`verification != verified` 的 finding 必须在 `pending_review[]` 有对应条目（`finding_id`
指向它），写清 `reason`（为什么不能核验）与 `needed`（需要谁/什么材料/哪一步核验）。
`pending_review` 类型必须有非 verified 状态；`factual_error`/`norm_violation`/
`evidence_insufficient` 必须 `verified`。

## 4. 依据（`basis`）

```json
{"kind": "general_norm", "ref": "NORM-COI-01", "source": "reference/norm_catalogue.json",
 "explanation": "全文检索未发现任何 COI/competing interests 声明"}
```

| kind | 什么时候用 | 要求 |
|---|---|---|
| `input_guideline` | 输入提供了目标期刊/会议/机构的明确要求 | `ref` = 指南条目 id（如 `JG-ETH-1`）；`source` = 在输入中的位置（如 `case.json#journal_guidelines.requirements[0]`）；`explanation` 引用其原文含义 |
| `manuscript_internal` | 稿件内部自相矛盾/对自身声明的核对 | `ref` = 比较对象（如 `Abstract vs Methods`）；至少 2 条逐字引文（`location` + `supporting_evidence`） |
| `general_norm` | 无输入指南时的通用学术规范 | `ref` 必须是 `reference/norm_catalogue.json` 的 id；不得编造 id/条款；`source` 可写规范库路径 |
| `external_unverified` | 外部信息尚未核验 | 只能支持 `pending_review`/`suggestion`，`verification` 不能是 `verified` |

**通用规范（general_norm）不是法律条款**：它描述学术界普遍做法，允许在误报提示下作为
`major/minor` 依据，但不能单独支持 `critical`，也不能用来给"学术不端"定性。

## 5. 不规范/错误审查的典型反例

| 反例 | 为什么错 | 正确做法 |
|---|---|---|
| "作者未引用某文献，涉嫌抄袭" | 无外部查重/原文对照，不能认定抄袭 | `pending_review`，说明需要查重/原文对照 |
| "参考文献格式不规范，学术不端" | 风格差异不是不端 | 按指南判格式（指南未给 → 建议/不报） |
| "摘要没写伦理，伦理违规" | 摘要通常不写伦理；需查全文 | 全文检索；若全文没有 → 依据指南判缺失；只有摘要 → 不检查 |
| "通讯作者邮箱泄露隐私" | 正常出版信息 | `no_issue`，说明未含患者标识符 |
| "Figure 1 没标来源，侵权" | 可能为作者原创 | 待复核（需作者确认/许可）；原创则 no_issue |
| "p=0.03 却无 CI，数据造假" | 报告不足 ≠ 造假 | `evidence_insufficient`/建议，要求补 CI |
| "样本量 64 vs 60，肯定造假" | 可能是分析集不同 | `factual_error`（内部不一致）major，请作者统一/说明 |
| "指南要求 3000 字，稿件超了" 但输入没有指南 | 编造规则 | 只查输入给的内容；缺指南 → `unverifiable`/`not_checked` |

## 6. 算例（合成示例）

- **F01** 摘要 64 vs 方法 60：`factual_error` / major / verified / basis manuscript_internal
  （2 条逐字引文） → 通过。
- **F02** 无伦理声明（人类研究）+ 指南要求：`norm_violation` / major / verified / basis
  input_guideline JG-ETH-1 + 缺项证据（search_terms 经全文核验缺失）→ 通过。
- **F06** 正文引用 [5] 无条目：`norm_violation` / minor / verified / basis general_norm
  NORM-CITE-01 → 通过。
- **F09** 仅 p 值无 CI：`evidence_insufficient` / minor / verified / basis general_norm
  NORM-STAT-01 + 缺项证据 → 通过。
- **F13** 图注无来源：`pending_review` / minor / needs_external_check / basis general_norm
  NORM-COPY-01 → pending P1 → 通过。
- **F14** DOI 离线无法核验：`pending_review` / info / needs_external_check / basis
  general_norm NORM-CITE-03 → pending P2 → 通过。
- 若把 F13 写为 `norm_violation` + `verified` "侵权" → 校验会因缺依据/需要外部核验而拒；
  若把 F04 标题写"作者存在学术不端/造假"而 type 不是 pending_review → 校验拒绝。
