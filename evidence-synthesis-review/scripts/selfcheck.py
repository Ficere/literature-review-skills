#!/usr/bin/env python3
"""End-to-end synthetic self-check (no hidden/formal case is used).

Run: PYTHONDONTWRITEBYTECODE=1 python3 scripts/selfcheck.py --work /tmp/drs-selfcheck
Builds a synthetic library (txt + JSON + CSV + a real minimal PDF), runs the whole
pipeline via subprocess, then asserts outputs and negative paths.
"""
from __future__ import annotations

import argparse
import copy
import json
import shutil
import subprocess
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
PY = sys.executable


def run(script, *args):
    r = subprocess.run([PY, str(HERE / script), *[str(a) for a in args]],
                       capture_output=True, text=True, env={"PYTHONDONTWRITEBYTECODE": "1",
                                                            "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"})
    return r


def wjson(p, o):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(o, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def make_pdf(path: Path, pages: list[str]):
    """Minimal valid PDF (Helvetica, one text line per paragraph, uncompressed)."""
    objs = []

    def esc(s):
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    page_indices = []
    # 1 catalog, 2 pages, 3 font
    objs.append("<< /Type /Catalog /Pages 2 0 R >>")
    objs.append("")
    objs.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    for txt in pages:
        content = "BT /F1 11 Tf 50 780 Td 14 TL "
        first = True
        for line in txt.splitlines():
            if first:
                content += f"({esc(line)}) Tj "
                first = False
            else:
                content += f"T* ({esc(line)}) Tj "
        content += "ET"
        cid = len(objs) + 1
        objs.append(f"<< /Length {len(content)} >>\nstream\n{content}\nendstream")
        pid = len(objs) + 1
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                    f"/Resources << /Font << /F1 3 0 R >> >> /Contents {cid} 0 R >>")
        page_indices.append(pid)
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(f'{i} 0 R' for i in page_indices)}] /Count {len(page_indices)} >>"
    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for i, o in enumerate(objs, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for off in offsets[1:]:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(out))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/tmp/drs-selfcheck")
    ap.add_argument("--keep", action="store_true")
    a = ap.parse_args()
    base = Path(a.work)
    if base.exists():
        shutil.rmtree(base)
    inp, work, out = base / "input", base / "work", base / "output"
    inp.mkdir(parents=True)
    checks = []

    def ok(name, cond, detail=""):
        checks.append((name, bool(cond), detail))
        print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if (detail and not cond) else ""))

    # ------------------------------------------------------------ synthetic input
    (inp / "task.md").write_text("# Synthetic task\n\nCompare the two intervention studies and the registry table.\n", encoding="utf-8")
    wjson(inp / "case.json", {
        "case_id": "SELF-DRS-01",
        "research_question": "Does intervention X reduce biomarker Y in adults?",
        "output_contract": {"review_report": "review_report.md", "evidence_matrix": "evidence_matrix.csv",
                            "protocol": "protocol.json"},
        "questions": ["What is the effect of X on Y?"],
    })
    (inp / "smith2023_trial.txt").write_text(
        "# Smith 2023 randomized trial of intervention X\n\n"
        "Abstract. In a randomized trial of 120 adults, intervention X reduced biomarker Y by 18.5% "
        "compared with placebo over 12 weeks (p = 0.02). Adverse events were mild in both arms.\n\n"
        "Methods. Adults aged 18-65 years were randomized 1:1 to X (n=60) or placebo (n=60); the primary "
        "outcome was change in biomarker Y at week 12.\n\n"
        "Limitations. The trial was single-centre and follow-up ended at 12 weeks.\n", encoding="utf-8")
    make_pdf(inp / "lee2024_cohort.pdf", [
        "Lee 2024 prospective cohort of intervention X\n\n"
        "In 240 adults followed for 24 weeks, intervention X was associated with a 9.2% reduction in "
        "biomarker Y relative to usual care (95% CI 4.1-14.3).\n\n"
        "The authors note that residual confounding by diet cannot be excluded.\n",
        "Supplementary note: the 24-week effect estimate was not replicated in the smaller subgroup "
        "of 40 participants (change 1.1%, p = 0.61).",
    ])
    (inp / "records.csv").write_text(
        "record_id,source,citation,study_type,key_result\n"
        "R-001,registry,Registry 2022,registry summary,Biomarker Y baseline mean was 42.0 mg/L\n"
        "R-002,registry,Registry 2022,registry summary,Intervention X was unavailable at 2 of the 5 sites\n", encoding="utf-8")
    wjson(inp / "notes.json", {"project": "synthetic", "measures": [{"name": "biomarker Y", "unit": "mg/L"}]})

    r = run("probe_env.py", "--work", work)
    ok("probe_env exits 0", r.returncode == 0, r.stderr[-400:])
    r = run("discover_input.py", "--input", inp, "--work", work)
    ok("discover_input exits 0", r.returncode == 0, r.stderr[-400:])
    info = json.loads((work / "case_info.json").read_text())
    ok("case_id detected", info["case_id"] == "SELF-DRS-01", info.get("case_id"))
    ok("contract fields mapped", [e["field"] for e in info["contract_fields"]] == ["review_report", "evidence_matrix", "protocol"]
       and info["contract_fields"][0]["candidate_files"] == ["review_report.md"], info["contract_fields"])
    r = run("extract_sources.py", "--input", inp, "--work", work)
    ok("extract_sources exits 0", r.returncode == 0, r.stdout[-800:] + r.stderr[-400:])
    sj = json.loads((work / "sources.json").read_text())
    src = {s["path"]: s for s in sj["sources"]}
    ok("4 material sources indexed", len(src) == 4 and sj["counts"]["materials"] == 4, str(list(src)))
    ok("PDF extracted by builtin", any(f["path"] == "lee2024_cohort.pdf" and f["method"] == "builtin" and f["blocks"] >= 1
                                        for f in json.loads((work / "extraction_report.json").read_text())["files"]))
    pdf_blocks = src["lee2024_cohort.pdf"]["blocks"]
    ok("PDF has 2 pages locators", len(pdf_blocks) >= 2 and pdf_blocks[0]["locator"].startswith("p.1")
       and any(b["locator"].startswith("p.2") for b in pdf_blocks), [b["locator"] for b in pdf_blocks])
    ok("CSV rows are separate blocks", len(src["records.csv"]["blocks"]) == 3 and
       any("R-002" in b["text"] for b in src["records.csv"]["blocks"]))
    ok("JSON records indexed", any("biomarker Y" in b["text"] for b in src["notes.json"]["blocks"]))

    # find verbatim quotes from the extracted blocks
    def find_block(path, needle):
        for b in src[path]["blocks"]:
            if needle in b["text"]:
                return b
        raise SystemExit(f"needle not found in {path}: {needle}")

    b_smith1 = find_block("smith2023_trial.txt", "120 adults")
    b_smith2 = find_block("smith2023_trial.txt", "primary ")
    b_lee1 = find_block("lee2024_cohort.pdf", "240 adults")
    b_lee2 = find_block("lee2024_cohort.pdf", "40 participants")
    b_reg1 = find_block("records.csv", "42.0 mg/L")
    b_reg2 = find_block("records.csv", "2 of the 5 sites")
    b_notes = find_block("notes.json", "biomarker Y")

    protocol = {
        "research_question": "Does intervention X reduce biomarker Y in adults?",
        "scope": {"population": "adults", "outcome": "biomarker Y", "timeframe": "any", "languages": ["English"]},
        "screening": {
            "inclusion_criteria": [{"id": "I1", "criterion": "Reports intervention X and a quantitative outcome on biomarker Y"},
                                   {"id": "I2", "criterion": "Human participants"}],
            "exclusion_criteria": [{"id": "E1", "criterion": "No quantitative biomarker Y result"},
                                   {"id": "E2", "criterion": "Not about intervention X"}],
            "decision_rule": "Include if I1 and I2 both hold and no exclusion criterion applies; otherwise exclude with reason.",
        },
        "search_strategy": {"sources": ["all files provided in /input"], "queries": ["intervention X", "biomarker Y", "Y reduction"],
                            "screening_stages": ["title/abstract", "full text", "data extraction"]},
        "evidence_fields": ["study_type", "population", "intervention_or_exposure", "comparator", "outcome", "key_result", "limitations"],
        "limitations": ["Synthetic self-check case; three sources only; no external search."],
    }
    evidence = {"records": [
        {"record_id": "R01", "source_id": src["smith2023_trial.txt"]["source_id"],
         "citation": "Smith 2023 randomized trial", "study_type": "RCT", "population": "120 adults",
         "intervention_or_exposure": "intervention X", "comparator": "placebo", "outcome": "biomarker Y change at week 12",
         "key_result": "18.5% reduction vs placebo (p=0.02)", "limitations": "single-centre, 12 weeks",
         "screening": {"decision": "include", "criterion_ids": ["I1", "I2"], "reason": "RCT with quantitative Y outcome in adults",
                       "block_id": b_smith1["block_id"], "quote": "intervention X reduced biomarker Y by 18.5% compared with placebo over 12 weeks"}},
        {"record_id": "R02", "source_id": src["lee2024_cohort.pdf"]["source_id"],
         "citation": "Lee 2024 prospective cohort", "study_type": "cohort", "population": "240 adults",
         "intervention_or_exposure": "intervention X", "comparator": "usual care", "outcome": "biomarker Y at 24 weeks",
         "key_result": "9.2% reduction (95% CI 4.1-14.3)", "limitations": "residual confounding by diet",
         "screening": {"decision": "include", "criterion_ids": ["I1", "I2"], "reason": "prospective cohort reporting adjusted reduction",
                       "block_id": b_lee1["block_id"], "quote": "intervention X was associated with a 9.2% reduction in biomarker Y relative to usual care"}},
        {"record_id": "R03", "source_id": src["records.csv"]["source_id"],
         "citation": "Registry 2022 row R-001", "study_type": "registry summary", "population": "not reported",
         "intervention_or_exposure": "not reported", "comparator": "not reported", "outcome": "baseline biomarker Y",
         "key_result": "baseline mean 42.0 mg/L", "limitations": "no effect estimate",
         "screening": {"decision": "exclude", "criterion_ids": ["E1"], "reason": "no quantitative effect estimate for X on Y",
                       "block_id": b_reg1["block_id"], "quote": "Biomarker Y baseline mean was 42.0 mg/L"}},
    ], "screening_log": [
        {"source_id": src["notes.json"]["source_id"], "decision": "unclear",
         "reason": "metadata only (variable definition), no participant results", "block_id": b_notes["block_id"],
         "quote": "biomarker Y"},
    ]}
    claims = {
        "claims": [
            {"claim_id": "C1", "type": "fact", "confidence": "high",
             "statement": "干预 X 使生物标志物 Y 在 12 周时相对安慰剂下降 18.5%。",
             "support": [{"source_id": src["smith2023_trial.txt"]["source_id"], "block_id": b_smith1["block_id"],
                          "quote": "intervention X reduced biomarker Y by 18.5% compared with placebo over 12 weeks"}]},
            {"claim_id": "C2", "type": "fact", "confidence": "moderate",
             "statement": "在 240 名成人的前瞻队列中，干预 X 与 Y 下降 9.2% 相关。",
             "support": [{"source_id": src["lee2024_cohort.pdf"]["source_id"], "block_id": b_lee1["block_id"],
                          "quote": "In 240 adults followed for 24 weeks, intervention X was associated with a 9.2% reduction"}]},
            {"claim_id": "C3", "type": "inference", "confidence": "low",
             "statement": "短期随机试验的效应量大于观察性队列，方向一致。",
             "premises": ["C1", "C2"],
             "reasoning": "C1 为随机对照（18.5%），C2 为观察性队列（9.2%）；两者方向一致但设计不同，因此只能推断短期效应量更大。",
             "support": []},
            {"claim_id": "C4", "type": "unknown", "confidence": "low",
             "statement": "24 周以后 Y 是否持续下降无法确定。",
             "why_unknown": "最长随访仅 24 周，材料中没有更长期的数据。"},
        ],
        "conflicts": [
            {"id": "CF1", "statement": "队列总体 9.2% 的效应在 40 人亚组中未复现（1.1%，p=0.61）。",
             "resolution": "保留两者；亚组样本小且为探索性，主结论以总体估计为准并标注异质性。",
             "support": [{"source_id": src["lee2024_cohort.pdf"]["source_id"], "block_id": b_lee2["block_id"],
                          "quote": "the 24-week effect estimate was not replicated in the smaller subgroup of 40 participants"}]},
        ],
        "gaps": [{"id": "G1", "statement": "没有 24 周以上的长期随访数据。"}],
        "uncertainty": [
            {"id": "U1", "kind": "conflict", "item": "总体效应与 40 人亚组结果不一致", "handling": "作为冲突列出，不合并为单一估计"},
            {"id": "U2", "kind": "bias", "item": "观察性队列存在饮食残余混杂", "handling": "降级为低置信度推断依据"},
            {"id": "U3", "kind": "gap", "item": "缺少长期随访", "handling": "结论不外推到 24 周以后"},
        ],
        "limitations": ["Synthetic self-check case, not a real review."],
    }
    wjson(work / "protocol.json", protocol)
    wjson(work / "evidence.json", evidence)
    wjson(work / "claims.json", claims)

    r = run("validate_evidence.py", "--work", work)
    ok("validate passes on grounded synthetic case", r.returncode == 0 and "RESULT: PASS" in r.stdout,
       r.stdout[-1500:] + r.stderr[-500:])
    r = run("assemble_outputs.py", "--input", inp, "--work", work, "--output", out)
    ok("assemble passes", r.returncode == 0 and "RESULT: PASS" in r.stdout, r.stdout[-1500:] + r.stderr[-500:])
    res = json.loads((out / "result.json").read_text())
    ok("result.json has case_id + contract fields", res["case_id"] == "SELF-DRS-01" and
       res.get("review_report") == "review_report.md" and res.get("evidence_matrix") == "evidence_matrix.csv"
       and res.get("protocol") == "protocol.json", json.dumps(res.get("outputs")))
    ok("contract files exist and non-empty", all((out / f).is_file() and (out / f).stat().st_size > 0
                                                 for f in ("review_report.md", "evidence_matrix.csv", "protocol.json", "result.json")))
    review = (out / "review_report.md").read_text()
    ok("review contains grounded number and block refs", "18.5%" in review and "9.2%" in review and "[S01.B" in review)
    ok("review has fact/inference/unknown labels", "材料事实" in review and "合理推断" in review and "无法确定" in review)
    import csv as _csv
    rows = list(_csv.reader((out / "evidence_matrix.csv").read_text().splitlines()))
    ok("evidence matrix has 3 data rows + header", len(rows) == 4 and rows[0][0] == "record_id" and len(rows[0]) >= 16,
       f"rows={len(rows)} cols={len(rows[0]) if rows else 0}")
    ok("summary counts consistent", res["summary"]["records"] == 3 and res["summary"]["claims"]["fact"] == 2
       and res["summary"]["included_records"] == 2, json.dumps(res["summary"]))

    # ------------------------------------------------------------------ negatives
    def neg(name, mutate, expect_code, need_validate=True):
        w2 = base / f"neg_{name}"
        if w2.exists():
            shutil.rmtree(w2)
        shutil.copytree(work, w2)
        mutate(w2)
        rr = run("validate_evidence.py", "--work", w2)
        good = rr.returncode == 1 and expect_code in rr.stdout
        ok("negative:" + name, good, rr.stdout[-600:])
        if good and need_validate:
            rr2 = run("assemble_outputs.py", "--input", inp, "--work", w2, "--output", base / f"neg_out_{name}")
            r2 = json.loads((w2 / "validation.json").read_text())
            ok("negative-assemble:" + name + " marked partial", rr2.returncode == 0 and
               json.loads((base / f"neg_out_{name}" / "result.json").read_text())["status"] == "partial",
               rr2.stdout[-300:])

    def m_fake(w):
        c = json.loads((w / "claims.json").read_text())
        c["claims"][0]["support"][0]["quote"] = "intervention X reduced biomarker Y by 99% in 5000 adults"
        wjson(w / "claims.json", c)

    neg("fabricated_quote", m_fake, "QUOTE_NOT_FOUND")

    def m_num(w):
        c = json.loads((w / "claims.json").read_text())
        c["claims"][0]["statement"] = "干预 X 使 Y 下降 77.7%。"
        wjson(w / "claims.json", c)

    neg("number_not_in_source", m_num, "CLAIM_NUMBERS")

    def m_cov(w):
        e = json.loads((w / "evidence.json").read_text())
        e["screening_log"] = []
        wjson(w / "evidence.json", e)

    neg("unscreened_material", m_cov, "E_COVERAGE")

    def m_proto(w):
        (w / "protocol.json").unlink()

    neg("missing_protocol", m_proto, "MISSING_PROTOCOL")

    def m_fact(w):
        c = json.loads((w / "claims.json").read_text())
        c["claims"][0]["support"] = []
        wjson(w / "claims.json", c)

    neg("fact_without_support", m_fact, "CLAIM_FACT_SUPPORT")

    def m_inf(w):
        c = json.loads((w / "claims.json").read_text())
        c["claims"][2]["reasoning"] = ""
        wjson(w / "claims.json", c)

    neg("inference_without_warrant", m_inf, "CLAIM_INF_REASONING")

    def m_derived(w):
        c = json.loads((w / "claims.json").read_text())
        c["claims"].append({"claim_id": "C9", "type": "fact", "statement": "共纳入 3 项研究。",
                            "support": [], "derived": [{"value": "3", "formula": "count(records where screening.decision==include)"}]})
        # also grounds 3 from derived
        wjson(w / "claims.json", c)

    w2 = base / "neg_derived_ok"
    if w2.exists():
        shutil.rmtree(w2)
    shutil.copytree(work, w2)
    m_derived(w2)
    rr = run("validate_evidence.py", "--work", w2)
    ok("derived count claim accepted with formula", rr.returncode == 0, rr.stdout[-800:])

    print(f"\nRESULT: {'PASS' if all(c[1] for c in checks) else 'FAIL'} ({sum(1 for c in checks if c[1])}/{len(checks)} checks)")
    if not a.keep:
        for p in base.glob("neg_*"):
            shutil.rmtree(p, ignore_errors=True)
    return 0 if all(c[1] for c in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
