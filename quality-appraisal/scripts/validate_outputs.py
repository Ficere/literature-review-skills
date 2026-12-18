#!/usr/bin/env python3
"""Final gate on /app/output: contract, schema, evidence, grades, text-only files."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sourcelib as S  # noqa: E402
import trace_rules as TR  # noqa: E402
from assemble_outputs import validate_review_log  # noqa: E402

CORE = ("design_conduct", "sample_sampling", "measurement_outcomes", "statistical_reporting")
JUDGMENTS = ("low_concern", "some_concerns", "high_concern", "unclear", "not_applicable")
QUOTE_OK = {"verbatim", "verbatim_with_ellipsis", "case_insensitive"}
ABSENCE_OK = {"verified_absence"}


def recompute_overall(doc):
    core = {k: doc["domains"][k]["judgment"] for k in CORE}
    cps = [c["judgment"] for c in doc.get("type_checkpoints", [])]
    scope = doc.get("scope")
    all_j = list(core.values()) + cps
    if "high_concern" in all_j:
        overall = "high_concern"
    elif "some_concerns" in all_j:
        overall = "some_concerns"
    elif "unclear" in all_j or all(v == "not_applicable" for v in core.values()):
        overall = "unclear"
    else:
        overall = "low_concern"
    if scope == "abstract_only" and overall == "low_concern":
        overall = "unclear"
    if scope == "unknown":
        overall = "unclear"
    return overall


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--output", default="/app/output")
    a = ap.parse_args()
    inp, work, out = Path(a.input), Path(a.work), Path(a.output)
    errors, checks = [], []

    def check(cond, msg):
        checks.append((bool(cond), msg))
        if not cond:
            errors.append(msg)

    manifest = S.read_json(work / "input_manifest.json", {}) or {}
    idx = S.read_json(work / "source_index.json", {}) or {}
    case = S.read_json(work / "case.pretty.json", {}) or {}

    # ---- text-only outputs ----
    files = sorted(p for p in out.rglob("*") if p.is_file())
    check(bool(files), "output directory has files")
    bad_ext = [p.name for p in files if p.suffix.lower() in S.SUBMISSION_BINARY_EXTS]
    check(not bad_ext, f"outputs are text-only (no binary files); found {bad_ext}")

    # ---- result.json ----
    res_path = out / "result.json"
    check(res_path.exists(), "result.json exists")
    res = S.read_json(res_path, {}) if res_path.exists() else {}
    check(isinstance(res, dict) and res.get("case_id") == manifest.get("case_id"),
          f"result.case_id matches input ({res.get('case_id')!r} == {manifest.get('case_id')!r})")
    check(res.get("status") in ("ok", "partial", "failed"),
          f"result.status valid: {res.get('status')!r}")
    contract = manifest.get("output_contract") or {}
    for field in contract:
        val = res.get(field) if field not in ("case_id", "status") else (res.get("output_files") or {}).get(field)
        if val is None:
            val = (res.get("output_files") or {}).get(field)
        check(isinstance(val, str) and val and (out / val).exists(),
              f"contract field {field!r} maps to an existing output file ({val!r})")
        if isinstance(val, str):
            check(".." not in Path(val).parts and not Path(val).is_absolute(),
                  f"contract field {field!r} path is relative and inside outputs")

    # ---- quality_appraisal.json ----
    qa = S.read_json(out / "quality_appraisal.json", None)
    check(isinstance(qa, dict), "quality_appraisal.json is valid JSON object")
    qa = qa or {}
    docs = qa.get("documents") or []
    check(bool(docs), "quality_appraisal has at least one appraised document")
    check(qa.get("case_id") == manifest.get("case_id"), "quality_appraisal.case_id matches input")
    check(bool(str(qa.get("research_question") or "").strip()), "quality_appraisal research_question non-empty")
    for d in docs:
        did = d.get("doc")
        check(isinstance(d.get("domains"), dict) and all(k in d["domains"] for k in CORE),
              f"{did}: all four core domains present")
        for k in CORE:
            j = (d.get("domains") or {}).get(k, {}).get("judgment")
            check(j in JUDGMENTS, f"{did}: {k} judgment valid ({j!r})")
            check(bool(str((d.get("domains") or {}).get(k, {}).get("rationale") or "").strip()),
                  f"{did}: {k} rationale non-empty")
        g = d.get("grade") or {}
        recomputed = recompute_overall(d)
        check(g.get("overall_risk") == recomputed,
              f"{did}: stored overall_risk matches recomputation ({g.get('overall_risk')} vs {recomputed})")
        check(0.0 <= float(g.get("evidence_coverage", -1)) <= 1.0,
              f"{did}: evidence_coverage in [0,1]")
        if d.get("scope") == "abstract_only":
            check(all((d["domains"][k]["judgment"] != "low_concern") for k in CORE),
                  f"{did}: abstract_only forbids low_concern core judgments")
            check(g.get("overall_risk") != "low_concern",
                  f"{did}: abstract_only forbids low overall risk")
            check(g.get("confidence") == "low", f"{did}: abstract_only confidence is low")
        if d.get("scope") == "unknown":
            check(g.get("overall_risk") == "unclear", f"{did}: unknown scope -> unclear overall")

    # ---- evidence.json ----
    ev = S.read_json(out / "evidence.json", {}) or {}
    items = ev.get("items") or []
    docs_map = {d["id"]: d for d in idx.get("documents", [])}
    for it in items:
        if it.get("kind") == "absence":
            ok = it.get("status") in ABSENCE_OK
            check(ok, f"evidence {it.get('evidence_id')}: verified absence ({it.get('status')})")
        else:
            ok = it.get("status") in QUOTE_OK
            check(ok, f"evidence {it.get('evidence_id')}: quote resolved ({it.get('status')})")
            if ok and docs_map and it.get("doc_id") in docs_map:
                loc = S.locate_quote(docs_map[it["doc_id"]], it.get("quote", ""), allow_ellipsis=True)
                check(loc.get("status") in OK_STATUSES_QUOTE,
                      f"evidence {it.get('evidence_id')}: re-resolves in source {it['doc_id']} ({loc.get('status')})")
    # every evidence id referenced by a document must exist
    ev_ids = {it.get("evidence_id") for it in items}
    for d in docs:
        for ref in d.get("evidence", []) or []:
            check(ref in docs_map, f"{d.get('doc')}: referenced doc {ref!r} indexed")
        # evidence refs in domains are local ids; verify local ids exist in work evidence
        for k in CORE:
            for eid in d["domains"][k].get("evidence", []):
                check(f"{d['doc']}:{eid}" in ev_ids,
                      f"{d['doc']}: domain {k} evidence {eid} present in evidence.json")
        for cp in d.get("type_checkpoints", []) or []:
            for eid in cp.get("evidence", []):
                check(f"{d['doc']}:{eid}" in ev_ids,
                      f"{d['doc']}: checkpoint {cp.get('id')} evidence {eid} present in evidence.json")

    # ---- retrieval_trace.json ----
    trace = S.read_json(out / "retrieval_trace.json", None)
    check(isinstance(trace, dict), "retrieval_trace.json is valid JSON object")
    trace = trace or {}
    hay = []
    if (work / "case.pretty.json").exists():
        hay.append((work / "case.pretty.json").read_text(encoding="utf-8", errors="replace"))
    for d in idx.get("documents", []):
        hay.append(d.get("text", ""))
    terrs, _, _ = TR.validate_retrieval_trace(trace, "\n".join(hay), set(docs_map), ev_ids, manifest)
    for e in terrs[:20]:
        check(False, f"retrieval_trace: {e}")
    check(trace.get("case_id") == manifest.get("case_id"), "retrieval_trace.case_id matches input")

    # ---- review_log.json ----
    rl = S.read_json(out / "review_log.json", None)
    check(isinstance(rl, dict), "review_log.json is valid JSON object")
    rl_errs = []
    if isinstance(rl, dict):
        validate_review_log(rl, rl_errs, [])
    for e in rl_errs[:10]:
        check(False, f"review_log: {e}")

    # ---- report ----
    rep = out / "appraisal_report.md"
    check(rep.exists(), "appraisal_report.md exists")
    text = rep.read_text(encoding="utf-8", errors="replace") if rep.exists() else ""
    if manifest.get("case_id"):
        check(manifest["case_id"] in text, "report mentions case_id")
    for d in docs:
        check(d.get("doc", "") in text, f"report mentions document {d.get('doc')}")
        check((d.get("grade") or {}).get("overall_risk", "") in text,
              f"report states overall grade for {d.get('doc')}")
    check("证据定位" in text, "report has an evidence-location section")
    check("复核" in text, "report has a review/audit section")

    # ---- summary ----
    passed = sum(1 for ok, _ in checks if ok)
    for ok, msg in checks:
        if not ok:
            print("FAIL:", msg)
    print(f"CHECKS: {passed}/{len(checks)} passed")
    print("RESULT:", "PASS" if not errors else "FAIL")
    return 0 if not errors else 1


OK_STATUSES_QUOTE = {"verbatim", "verbatim_with_ellipsis", "case_insensitive"}

if __name__ == "__main__":
    sys.exit(main())
