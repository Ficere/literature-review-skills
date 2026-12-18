#!/usr/bin/env python3
"""End-to-end self-check on a synthetic, self-authored case (never a hidden case).

Runs: probe_env -> discover_input -> extract_docs -> grade_appraisal ->
      assemble_outputs -> validate_outputs, plus negative tests that prove the
      gates reject fabricated/mis-levelled/missing evidence and binary outputs.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import sourcelib as S  # noqa: E402

FAILS = []
CHECKS = 0


def check(cond, msg):
    global CHECKS
    CHECKS += 1
    if not cond:
        FAILS.append(msg)
        print("  FAIL:", msg)
    else:
        print("  ok:", msg)


def run(cmd, expect=0):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable] + [str(x) for x in cmd], capture_output=True,
                       text=True, env=env)
    if p.returncode != expect:
        print("---- command failed:", " ".join(str(x) for x in cmd))
        print(p.stdout[-4000:])
        print(p.stderr[-2000:])
    return p


def read(path, default=None):
    return S.read_json(path, default)


def write(path, obj):
    S.write_json(path, obj)


def make_appraisal():
    return {
        "case_id": "SELF-QA-01",
        "research_question": "In adults with type 2 diabetes, does a daily 30-minute walking programme lower HbA1c at 12 weeks compared with usual care?",
        "documents": [
            {
                "doc": "D1", "label": "syn-rct-01",
                "title": "Walking for 30 minutes daily in adults with type 2 diabetes: a randomised trial (synthetic example)",
                "study_type": "rct", "scope": "full_text",
                "evidence": [
                    {"id": "E01", "quote": "We randomly assigned 84 adults with type 2 diabetes to daily 30-minute walking (n=42) or usual care (n=42) for 12 weeks."},
                    {"id": "E02", "quote": "Participants and outcome assessors were not blinded."},
                    {"id": "E03", "quote": "Participants were recruited from a single outpatient clinic by convenience sampling."},
                    {"id": "E04", "not_reported": True, "search_terms": ["power calculation", "sample size calculation", "sample size estimation"]},
                    {"id": "E05", "quote": "HbA1c was measured at baseline and 12 weeks in a central laboratory."},
                    {"id": "E06", "quote": "The analysis excluded 9 participants (11%) who withdrew and used complete-case analysis."},
                    {"id": "E07", "quote": "We tested five secondary outcomes without adjustment for multiple comparisons."},
                    {"id": "E08", "quote": "Randomisation used a computer-generated sequence; allocation was concealed in sequentially numbered opaque envelopes."},
                    {"id": "E09", "quote": "The study was approved by the institutional review board of Example Hospital (approval no. SYN-2023-01), and all participants provided written informed consent."},
                    {"id": "E10", "quote": "The authors declare no conflict of interest."},
                    {"id": "E11", "quote": "Data are available from the corresponding author on reasonable request."},
                    {"id": "E12", "not_reported": True, "search_terms": ["trial registration", "ClinicalTrials.gov", "ISRCTN", "registered protocol"]},
                    {"id": "E13", "not_reported": True, "search_terms": ["power calculation", "sample size calculation", "sample size estimation", "a priori sample size"]}
                ],
                "domains": {
                    "design_conduct": {"judgment": "some_concerns", "evidence": ["E01", "E02", "E08"],
                                       "rationale": "随机序列与分配隐藏有报告（E01/E08），但参与者与结局评估者未设盲（E02），设计执行存在偏倚风险。"},
                    "sample_sampling": {"judgment": "some_concerns", "evidence": ["E03", "E04"],
                                        "rationale": "单中心便利抽样，且未做正式样本量/功效估算（E03；E04 全文检索确认未报告）。"},
                    "measurement_outcomes": {"judgment": "some_concerns", "evidence": ["E05", "E02"],
                                             "rationale": "HbA1c 由中心实验室测量（E05），但结局评估者未设盲（E02）。"},
                    "statistical_reporting": {"judgment": "some_concerns", "evidence": ["E06", "E07"],
                                              "rationale": "排除 11% 退出者并用完整病例分析（E06），5 个次要结局未做多重性校正（E07）。"}
                },
                "type_checkpoints": [
                    {"id": "RCT-1", "name": "random sequence generation", "judgment": "low_concern",
                     "evidence": ["E08"], "rationale": "计算机生成随机序列且有报告。"},
                    {"id": "RCT-2", "name": "allocation concealment", "judgment": "low_concern",
                     "evidence": ["E08"], "rationale": "顺序编号不透明信封隐藏分配。"},
                    {"id": "RCT-3", "name": "blinding", "judgment": "some_concerns",
                     "evidence": ["E02"], "rationale": "参与者与结局评估者未设盲。"},
                    {"id": "RCT-4", "name": "sample size justification", "judgment": "some_concerns",
                     "evidence": ["E04"], "rationale": "未报告样本量/功效估算（全文检索确认未报告）。"}
                ],
                "reporting": [
                    {"item": "CONSORT randomization", "status": "reported", "evidence": ["E08"], "note": ""},
                    {"item": "CONSORT sample size", "status": "not_reported", "evidence": ["E13"], "note": "未找到功效/样本量估算"},
                    {"item": "CONSORT trial registration", "status": "not_reported", "evidence": ["E12"], "note": ""},
                    {"item": "ethics approval", "status": "reported", "evidence": ["E09"], "note": ""},
                    {"item": "informed consent", "status": "reported", "evidence": ["E09"], "note": ""},
                    {"item": "conflict of interest", "status": "reported", "evidence": ["E10"], "note": ""},
                    {"item": "data availability", "status": "reported", "evidence": ["E11"], "note": ""}
                ],
                "notes": "合成示例 RCT。", "limitations": []
            },
            {
                "doc": "D2", "label": "syn-cohort-02",
                "title": "Daily walking and HbA1c in a retrospective cohort (synthetic example, abstract only)",
                "study_type": "cohort", "scope": "abstract_only",
                "evidence": [
                    {"id": "E01", "quote": "We examined the association between daily walking and HbA1c in a retrospective cohort of 120 adults with type 2 diabetes (synthetic abstract)."},
                    {"id": "E02", "quote": "We found a lower HbA1c among walkers (mean difference -0.4%, p=0.02)."}
                ],
                "domains": {
                    "design_conduct": {"judgment": "unclear", "evidence": ["E01"],
                                       "rationale": "仅有摘要，无法评价混杂控制、时间顺序等设计执行细节。"},
                    "sample_sampling": {"judgment": "unclear", "evidence": [],
                                        "rationale": "仅有摘要，抽样框架、样本量依据和选择偏倚不可评。"},
                    "measurement_outcomes": {"judgment": "unclear", "evidence": [],
                                             "rationale": "仅有摘要，结局测量方式未报告，不可评。"},
                    "statistical_reporting": {"judgment": "unclear", "evidence": ["E02"],
                                              "rationale": "摘要只给出均值差与 p 值（E02），无效应量不确定区间与模型信息，不可评。"}
                },
                "type_checkpoints": [],
                "reporting": [],
                "notes": "合成示例，仅摘要。",
                "limitations": ["仅有摘要，不能评价研究执行偏倚风险。"]
            }
        ],
        "limitations": ["合成示例仅用于自检；不代表任何正式案例结果。",
                        "欧洲 PMC 快照为部分导入，可能漏记录；D2 仅有摘要。"]
    }


def make_trace():
    return {
        "case_id": "SELF-QA-01",
        "research_question": "In adults with type 2 diabetes, does a daily 30-minute walking programme lower HbA1c at 12 weeks compared with usual care?",
        "scope": {
            "sources": ["Crossref (organizer-local snapshot)", "Europe PMC (organizer-local snapshot)"],
            "languages": ["en"], "date_range": "2015-2025",
            "inclusion_criteria": ["adult T2D", "walking intervention/exposure", "HbA1c outcome"],
            "exclusion_criteria": ["animal-only", "abstract without outcome data"]
        },
        "queries": [
            {"id": "Q1", "source": "Crossref", "query": "daily walking AND type 2 diabetes AND HbA1c",
             "provenance": "case.json import_states.crossref (organizer-local snapshot)",
             "executed": True, "n_results": 2},
            {"id": "Q2", "source": "Europe PMC", "query": "walking AND HbA1c AND adults",
             "provenance": "case.json import_states.europepmc (partial: 1 of 2 records imported)",
             "executed": True, "n_results": 1}
        ],
        "iterations": [
            {"round": 1, "action": "run both organizer-local snapshots", "outcome": "3 records retrieved, 1 explicit duplicate",
             "next": "screen and appraise available full texts/abstracts"}
        ],
        "candidates": [
            {"candidate_id": "C1", "doc": "D1", "title": "Walking for 30 minutes daily in adults with type 2 diabetes: a randomised trial (synthetic example)",
             "year": 2023, "doi": "10.5555/synthetic.qa.0001", "language": "en", "version": "original",
             "source": "Crossref", "source_locator": "case.json#documents[0]", "decision": "include",
             "relevance": "high", "rationale": "RCT in adults with T2D; HbA1c primary outcome at 12 weeks matches the question.",
             "evidence": ["D1:E01"]},
            {"candidate_id": "C2", "doc": "D2", "title": "Daily walking and HbA1c in a retrospective cohort (synthetic example, abstract only)",
             "year": 2021, "doi": "10.5555/synthetic.qa.0002", "language": "en", "version": "abstract_only",
             "source": "Europe PMC", "source_locator": "case.json#documents[1]", "decision": "include",
             "relevance": "medium", "rationale": "Same population and outcome but abstract-only and retrospective; appraise with low confidence.",
             "evidence": ["D2:E01"]},
            {"candidate_id": "C3", "title": "Walking for 30 minutes daily in adults with type 2 diabetes: a randomised trial (synthetic example)",
             "year": 2023, "doi": "10.5555/synthetic.qa.0001", "language": "en", "version": "duplicate",
             "source": "Europe PMC", "source_locator": "case.json#import_states.europepmc", "decision": "exclude",
             "relevance": "low", "rationale": "Duplicate of C1: identical DOI and title in the Europe PMC snapshot; merged into W1 and counted once.",
             "evidence": []}
        ],
        "duplicates": [
            {"work_id": "W1", "views": ["C1", "C3"], "canonical": "C1",
             "basis": "identical DOI 10.5555/synthetic.qa.0001 and identical title"}
        ],
        "coverage": {
            "claimed_sources": ["Crossref", "Europe PMC"],
            "completed_sources": ["Crossref"],
            "not_completed_sources": ["Europe PMC (partial: 1 of 2 records imported)"],
            "claimed_languages": ["en"], "complete": False
        },
        "gaps": [
            {"type": "not_imported", "detail": "Europe PMC snapshot is partial: only 1 of 2 records imported; the remaining record is unavailable in this run",
             "impact": "one record may be missing"},
            {"type": "missing_fulltext", "detail": "D2 has only an abstract; conduct domains cannot be appraised",
             "impact": "D2 judged with low confidence"}
        ],
        "limits": [
            "Organizer-local snapshots only; no live remote coverage or full bibliographic verification",
            "Partial import and an abstract-only record: see gaps; not a complete evidence synthesis",
            "Synthetic self-check example; not a formal case result"
        ]
    }


def make_review_log():
    return {
        "review_status": "not_human_reviewed",
        "reviewer": "self-check (single agent, no independent second reviewer)",
        "entries": [],
        "open_disagreements": [],
        "rule_updates": [
            {"change": "absence evidence must list specific search terms; generic terms rejected",
             "reason": "avoid claiming 'not reported' when the concept is reported with different wording",
             "status": "adopted"}
        ],
        "limitations": ["No independent second reviewer in this synthetic run; disagreement workflow not exercised."]
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    a = ap.parse_args()
    base = Path(a.work) / "_selfcheck"
    if base.exists():
        shutil.rmtree(base)
    base.mkdir(parents=True)
    case = base / "case"
    ex = ROOT / "examples" / "synthetic_case"
    if ex.exists():
        shutil.copytree(ex, case)
    else:
        print("examples/synthetic_case missing")
        return 1
    work = base / "work"
    out = base / "output"

    p = run([HERE / "probe_env.py", "--work", work, "--input", case])
    check(p.returncode == 0 and (work / "env.json").exists(), "probe_env writes env.json")
    p = run([HERE / "discover_input.py", "--input", case, "--work", work])
    man = read(work / "input_manifest.json", {})
    check(p.returncode == 0 and man.get("case_id") == "SELF-QA-01", "discover_input finds case_id")
    check("quality_appraisal" in (man.get("output_contract") or {}), "discover_input extracts output_contract")
    p = run([HERE / "extract_docs.py", "--input", case, "--work", work])
    mats = read(work / "materials.json", {})
    ids = [d["id"] for d in mats.get("documents", [])]
    check(p.returncode == 0 and ids == ["D1", "D2"], f"extract_docs indexes the two inline documents (got {ids})")
    recs = read(work / "records.json", {}).get("records", [])
    check(len(recs) == 2, f"records.json harvests 2 structured records (got {len(recs)})")
    check((work / "materials.txt").exists() and "[D1 b" in (work / "materials.txt").read_text(),
          "materials.txt has block anchors")

    write(work / "appraisal.json", make_appraisal())
    p = run([HERE / "grade_appraisal.py", "--work", work])
    check(p.returncode == 0 and "RESULT: PASS" in p.stdout, "grade_appraisal passes on valid appraisal")
    graded = read(work / "appraisal.graded.json", {})
    gd = {d["doc"]: d for d in graded.get("documents", [])}
    check(gd["D1"]["grade"]["overall_risk"] == "some_concerns", "D1 overall=some_concerns")
    check(gd["D1"]["grade"]["confidence"] == "high", "D1 confidence=high (4 core quote-evidenced domains)")
    check(gd["D1"]["grade"]["evidence_coverage"] == 1.0, "D1 evidence_coverage=1.0")
    check(abs(gd["D1"]["grade"]["reporting_completeness"] - 5 / 7) < 0.002,
          f"D1 reporting_completeness=5/7 (got {gd['D1']['grade']['reporting_completeness']})")
    check(gd["D1"]["grade"]["synthesis_eligible"] is True, "D1 eligible for synthesis")
    check(gd["D2"]["grade"]["overall_risk"] == "unclear", "D2 overall=unclear (abstract only)")
    check(gd["D2"]["grade"]["confidence"] == "low", "D2 confidence=low")
    check(gd["D2"]["grade"]["synthesis_eligible"] is False, "D2 not eligible for synthesis")
    ev = read(work / "evidence.json", {})
    check(ev["counts"].get("verbatim", 0) == 12 and ev["counts"].get("verified_absence", 0) == 3,
          f"evidence resolved: {ev.get('counts')}")
    check(any(i["evidence_id"] == "D1:E04" and i["kind"] == "absence" for i in ev["items"]),
          "absence evidence recorded as verified_absence")
    check(any(i["evidence_id"] == "D1:E06" and i.get("locator", {}).get("block_id") for i in ev["items"]),
          "verbatim evidence has block/page locator")

    write(work / "retrieval_trace.json", make_trace())
    write(work / "review_log.json", make_review_log())
    p = run([HERE / "assemble_outputs.py", "--input", case, "--work", work, "--output", out])
    check(p.returncode == 0 and "RESULT: PASS" in p.stdout, "assemble_outputs passes and prints RESULT: PASS")
    res = read(out / "result.json", {})
    check(res.get("case_id") == "SELF-QA-01" and res.get("status") == "partial",
          f"result.json case_id and honest status=partial (got {res.get('status')})")
    for f in ("quality_appraisal.json", "evidence.json", "retrieval_trace.json", "review_log.json", "appraisal_report.md"):
        check((out / f).exists(), f"output {f} written")
    check((out / "quality_appraisal.json").exists() and all((out / res[k]).exists() for k in ("quality_appraisal", "evidence", "retrieval_trace", "review_log", "report")),
          "all output_contract fields map to existing files")
    check("证据定位" in (out / "appraisal_report.md").read_text(), "report contains evidence-location section")
    p = run([HERE / "validate_outputs.py", "--input", case, "--work", work, "--output", out])
    check(p.returncode == 0 and "RESULT: PASS" in p.stdout, "validate_outputs passes on assembled output")

    # ---------------- negative tests ----------------
    print("-- negative tests --")

    def neg_work(name):
        w = base / f"work_{name}"
        shutil.copytree(work, w)
        return w

    # 1) fabricated quote
    w = neg_work("badquote")
    ap = read(w / "appraisal.json")
    ap["documents"][0]["evidence"][0]["quote"] = "This sentence is not in the paper at all."
    write(w / "appraisal.json", ap)
    p = run([HERE / "grade_appraisal.py", "--work", w], expect=1)
    check(p.returncode == 1 and "RESULT: FAIL" in p.stdout, "grade rejects a quote that does not resolve verbatim")

    # 2) low_concern supported only by absence
    w = neg_work("lowabsence")
    ap = read(w / "appraisal.json")
    ap["documents"][0]["domains"]["design_conduct"] = {"judgment": "low_concern", "evidence": ["E04"],
                                                       "rationale": "没有发现问题。"}
    write(w / "appraisal.json", ap)
    p = run([HERE / "grade_appraisal.py", "--work", w], expect=1)
    check(p.returncode == 1 and "RESULT: FAIL" in p.stdout, "grade rejects low_concern supported only by absence")

    # 3) abstract-only low_concern
    w = neg_work("absolow")
    ap = read(w / "appraisal.json")
    ap["documents"][1]["domains"]["design_conduct"] = {"judgment": "low_concern", "evidence": ["E01"],
                                                       "rationale": "摘要显示为回顾性队列。"}
    write(w / "appraisal.json", ap)
    p = run([HERE / "grade_appraisal.py", "--work", w], expect=1)
    check(p.returncode == 1 and "RESULT: FAIL" in p.stdout, "grade rejects low_concern on abstract-only text")

    # 4) absence contradicted
    w = neg_work("absbad")
    ap = read(w / "appraisal.json")
    for e in ap["documents"][0]["evidence"]:
        if e["id"] == "E04":
            e["search_terms"] = ["sample size"]
    write(w / "appraisal.json", ap)
    p = run([HERE / "grade_appraisal.py", "--work", w], expect=1)
    check(p.returncode == 1 and "absence_contradicted" in p.stdout, "grade rejects absence whose search term occurs in the text")

    # 5) unknown evidence reference
    w = neg_work("badref")
    ap = read(w / "appraisal.json")
    ap["documents"][0]["domains"]["design_conduct"]["evidence"].append("E99")
    write(w / "appraisal.json", ap)
    p = run([HERE / "grade_appraisal.py", "--work", w], expect=1)
    check(p.returncode == 1 and "RESULT: FAIL" in p.stdout, "grade rejects unknown evidence id")

    # 6) fabricated DOI in retrieval trace
    w = neg_work("fakedoi")
    tr = read(w / "retrieval_trace.json")
    c = dict(tr["candidates"][1])
    c.update({"candidate_id": "C4", "doi": "10.9999/fake.0001", "decision": "exclude"})
    tr["candidates"].append(c)
    write(w / "retrieval_trace.json", tr)
    p = run([HERE / "assemble_outputs.py", "--input", case, "--work", w, "--output", base / "out_fakedoi"], expect=1)
    check(p.returncode == 1 and "RESULT: FAIL" in p.stdout and "fabricate" in p.stdout,
          "assemble rejects a DOI that is absent from all inputs")

    # 7) over-claiming complete coverage when input state hints are partial
    w = neg_work("overclaim")
    tr = read(w / "retrieval_trace.json")
    tr["coverage"] = {"claimed_sources": ["Crossref", "Europe PMC"], "completed_sources": ["Europe PMC"],
                      "not_completed_sources": [], "complete": True}
    tr["gaps"] = []
    tr["limits"] = ["Snapshots were used."]
    write(w / "retrieval_trace.json", tr)
    p = run([HERE / "assemble_outputs.py", "--input", case, "--work", w, "--output", base / "out_overclaim"], expect=1)
    check(p.returncode == 1 and "RESULT: FAIL" in p.stdout, "assemble rejects over-claimed coverage given partial state hints")

    # 8) review_log claims human review with no entries
    w = neg_work("badreview")
    rl = read(w / "review_log.json")
    rl["review_status"] = "human_reviewed"
    rl["entries"] = []
    write(w / "review_log.json", rl)
    p = run([HERE / "assemble_outputs.py", "--input", case, "--work", w, "--output", base / "out_badreview"], expect=1)
    check(p.returncode == 1 and "RESULT: FAIL" in p.stdout, "assemble rejects human_reviewed without entries")

    # 9) binary file in outputs is refused
    outneg = base / "output_binary"
    shutil.copytree(out, outneg)
    (outneg / "preview.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 32)
    p = run([HERE / "validate_outputs.py", "--input", case, "--work", work, "--output", outneg], expect=1)
    check(p.returncode == 1 and "text-only" in p.stdout, "validate rejects binary files in outputs")

    # 10) tampered overall grade is caught
    outneg = base / "output_grade"
    shutil.copytree(out, outneg)
    qa = read(outneg / "quality_appraisal.json")
    qa["documents"][0]["grade"]["overall_risk"] = "low_concern"
    write(outneg / "quality_appraisal.json", qa)
    p = run([HERE / "validate_outputs.py", "--input", case, "--work", work, "--output", outneg], expect=1)
    check(p.returncode == 1 and "recomputation" in p.stdout, "validate rejects a tampered overall grade")

    # 11) contract field removed from result.json is caught
    outneg = base / "output_contract"
    shutil.copytree(out, outneg)
    res = read(outneg / "result.json")
    res.pop("report", None)
    res["output_files"].pop("report", None)
    write(outneg / "result.json", res)
    p = run([HERE / "validate_outputs.py", "--input", case, "--work", work, "--output", outneg], expect=1)
    check(p.returncode == 1 and "report" in p.stdout, "validate rejects a missing output_contract field")

    print(f"RESULT: {'PASS' if not FAILS else 'FAIL'} ({CHECKS - len(FAILS)}/{CHECKS} checks)")
    if not FAILS:
        print("SELFCHECK_OUTPUT:", out)
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
