# 示例（合成案例，非正式案例答案）

- `synthetic_case/manuscript.md`：自造合成稿件（虚构 RCT，DOI 使用 10.5555 测试前缀），含可核验的
  一致性问题（摘要 64 vs 方法 60）、缺声明（伦理/知情同意/COI/注册/数据可用性）、引用 [5] 无条目、
  [3][4] 未被引用、仅 p 值无 CI、图注无来源、DOI 待核验等；另有"邮箱/资助/作者贡献"等容易误报的项。
- `synthetic_case/case.json`：虚构目标期刊指南 v3.2（`journal_guidelines.requirements`）、
  `review_facets` 与 `output_contract`；合成示例的 `task.md` 也在同目录。
- `example_output/`：用本 Skill 在该合成案例上运行 `probe_env → discover_input → extract_docs →
  rule_checks → validate_findings → assemble_outputs → validate_outputs` 的产物
  （`case_id=SELF-AUDIT-01`，14 条 findings、16 个规则候选全部处置）。**这是示例，不是任何
  正式隐藏案例的预置答案**；正式运行时一切来自真实输入。
- 复现：`python3 scripts/selfcheck.py --work /tmp/audit-selfcheck`（重新生成产物并跑 13 个负例门禁）。
