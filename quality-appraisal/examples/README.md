# 示例（合成案例，非正式案例答案）

- `synthetic_case/case.json`：自造合成案例（虚构 RCT + 摘要-only 队列，DOI 使用 10.5555 测试前缀），
  仅用于演示输入 schema（内嵌文献、检索范围、部分导入状态、output_contract）与本地自检。
- `example_output/`：用本 Skill 在该合成案例上运行 `probe_env → discover_input → extract_docs →
  grade_appraisal → assemble_outputs → validate_outputs` 的产物（`case_id=SELF-QA-01`）。
  **这是示例，不是任何正式隐藏案例的预置答案**；正式运行时所有内容来自真实输入。
- 复现示例：`python3 scripts/selfcheck.py --work /tmp/qa-selfcheck`（会在 `_selfcheck/output`
  重新生成全部产物，并跑 11 个负例门禁）。
