# 示例（合成案例，非正式案例答案）

- `synthetic_case/case.json`：自造合成案例（3 部虚构作品 × 6 个视图：葡萄牙语原文 + 英文完整译文；
  英文原文 + 葡萄牙语摘要-only 译文；英文原文 + 显式重复记录）。含 3 个双向 known-item 问题
  （Q1 pt→en、Q2 en→pt、Q3 pt→en）、known-item 线索、`output_contract`。DOI 使用 10.5555 测试前缀。
- `example_output/`：用本 Skill 在该合成案例上运行 `probe_env → discover_input → extract_docs →
  build_views → version_map → build_queries → corpus_search → validate_results → assemble_outputs →
  validate_outputs` 的产物（`case_id=SELF-XLING-01`，6 视图→3 作品、7 条候选/5 条纳入、1 条回译）
  。**这是示例，不是任何正式隐藏案例的预置答案**；正式运行时一切来自真实输入。
- 复现：`python3 scripts/selfcheck.py --work /tmp/xling-selfcheck`（重新生成产物并跑 17 个负例门禁）。
