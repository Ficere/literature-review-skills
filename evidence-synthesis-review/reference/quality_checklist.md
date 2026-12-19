# 质量检查清单（交付前逐项）

## 任务与协议
- [ ] `protocol.json` 的研究问题与 task/case 一致且具体（含对象、干预/暴露、结局）
- [ ] 范围写了人群/时间/语言/来源类型/领域中的相关维度
- [ ] 纳入与排除标准各 ≥1 条，编号（I1/E1）可被 record 引用；判定规则明确
- [ ] 有可前瞻的检索/筛选阶段（来源、查询词、阶段）——不是事后总结
- [ ] 证据字段 ≥3 个且能跨研究比较

## 证据矩阵
- [ ] 每个材料来源都被覆盖：进入 records 或 screening_log
- [ ] 每条 record 有 citation、≥2 个证据字段、decision、reason、block_id+quote
- [ ] 引用 quote 逐字来自该 block（规范化空白/引号/连字符后）
- [ ] 缺失字段留空/`not reported`，没有猜测值
- [ ] 同一来源多条记录时分别编号；重复/别名有去重说明

## 综合与边界
- [ ] 每条 `fact` 有 support 或 derived 计数
- [ ] 每条 `inference` 有 premises + reasoning（说明为什么能推、限制）
- [ ] 每条 `unknown` 有 why_unknown
- [ ] claim 中的数字都在引用块中出现，或列入 derived 且有可核对 formula
- [ ] 冲突单列并写 resolution（保留异质性，不静默取平均）
- [ ] 证据空白 gaps 与 uncertainty（含 handling、limitations）写清
- [ ] 结论有边界：适用对象/时间/来源质量/样本量/设计局限；不外推到 24 周这类未覆盖范围

## 交付与诚实
- [ ] `validate_evidence.py` → `RESULT: PASS`（改 JSON，不改检查）
- [ ] `assemble_outputs.py` → `RESULT: PASS`；`result.json` 含 case_id 与全部契约字段
- [ ] 契约文件非空、文件名正确；`status` 与校验一致
- [ ] 抽取失败/空文件/格式不支持已记录并进入 uncertainty/limitations
- [ ] 综述的每个关键判断带 `[Sxx.Byyy]`；来源清单有路径与 sha256
- [ ] 没有编造文献/数字/引文；没有预置答案；没有把示例当正式结果
