# 示例（合成，非正式案例）

- `synthetic_case/`：自造的最小输入（task.md、case.json、一份 txt 研究摘要、一份 CSV 记录表、
  一份 JSON 元数据）。`selfcheck.py` 运行时会在临时目录生成一份真实的最小 PDF
  （`lee2024_cohort.pdf`，两页，builtin 文本 PDF），以便验证 PDF 抽取路径；提交包不能含二进制，
  所以这里不包含该 PDF。
- `example_output/`：用 `selfcheck.py` 在上述合成输入上跑完整流程后的输出（`case_id=SELF-DRS-01`，
  所有引文逐字可核验）。**这是示例，不是任何正式/隐藏案例的答案。**

复现：

```bash
cd <skill-dir>
PYTHONDONTWRITEBYTECODE=1 python3 scripts/selfcheck.py --work /tmp/drs-selfcheck
# → RESULT: PASS (31/31 checks)
```
