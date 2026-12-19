#!/usr/bin/env python3
"""Final gate on /app/output: contract, typed findings, evidence re-resolution,
catalogue integrity, facet coverage, pending/unchecked boundaries, text-only files."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sourcelib as S  # noqa: E402
from validate_findings import (  # noqa: E402
    TYPES, SEVERITIES, VERIFICATIONS, FACET_STATUSES, CHECK_RESULTS, DISPOSITIONS,
    BASIS_KINDS, STANDARD_FACETS, QUOTE_OK, ABSENCE_OK, load_catalogue, concrete_enough,
    extract_focus_facets, MISCONDUCT_RE,
)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--output", default="/app/output")
    a = ap.parse_args()
    inp, work, out = Path(a.input), Path(a.work), Path(a.output)
    checks, errors = [], []

    def check(cond, msg):
        checks.append(bool(cond))
        if not cond:
            errors.append(msg)

    manifest = S.read_json(work / "input_manifest.json", {}) or {}
    idx = S.read_json(work / "source_index.json", {}) or {}
    docs = {d["id"]: d for d in idx.get("documents", [])}
    catalogue = load_catalogue()
    rc = S.read_json(work / "rule_candidates.json", {}) or {}
    rc_ids = [c["candidate_id"] for c in rc.get("candidates", [])]

    files = sorted(p for p in out.rglob("*") if p.is_file())
    check(bool(files), "output directory has files")
    bad_ext = [p.name for p in files if p.suffix.lower() in S.SUBMISSION_BINARY_EXTS]
    check(not bad_ext, f"outputs are text-only (no binary files); found {bad_ext}")

    res = S.read_json(out / "result.json", None)
    check(isinstance(res, dict), "result.json exists and is valid JSON")
    res = res or {}
    check(res.get("case_id") == manifest.get("case_id"),
          f"result.case_id matches input ({res.get('case_id')!r} == {manifest.get('case_id')!r})")
    check(res.get("status") in ("ok", "partial", "failed"), f"result.status valid ({res.get('status')!r})")
    contract = manifest.get("output_contract") or {}
    for field in contract:
        val = res.get(field)
        if val is None:
            val = (res.get("output_files") or {}).get(field)
        check(isinstance(val, str) and val and (out / val).exists(),
              f"contract field {field!r} maps to an existing output file ({val!r})")
        if isinstance(val, str):
            check(".." not in Path(val).parts and not Path(val).is_absolute(),
                  f"contract field {field!r} path is relative and inside outputs")

    # ---- findings.json ----
    fd = S.read_json(out / "findings.json", None)
    check(isinstance(fd, dict), "findings.json exists and is valid JSON")
    fd = fd or {}
    check(fd.get("case_id") == manifest.get("case_id"), "findings.case_id matches input")
    findings = fd.get("findings") or []
    check(isinstance(findings, list), "findings.findings is a list")
    check(bool(str(fd.get("scope") or "").strip()), "findings.scope non-empty")
    fids = []
    for f in findings:
        fid = f.get("id")
        fids.append(fid)
        check(bool(fid), "finding has id")
        check(f.get("type") in TYPES, f"{fid}: type valid ({f.get('type')!r})")
        check(f.get("severity") in SEVERITIES, f"{fid}: severity valid ({f.get('severity')!r})")
        check(f.get("verification") in VERIFICATIONS, f"{fid}: verification valid ({f.get('verification')!r})")
        for k in ("title", "why", "revision"):
            check(bool(str(f.get(k) or "").strip()), f"{fid}: {k} non-empty")
        check(concrete_enough(f.get("revision"), 6), f"{fid}: revision is concrete/actionable")
        b = f.get("basis") or {}
        check(b.get("kind") in BASIS_KINDS, f"{fid}: basis.kind valid")
        check(bool(str(b.get("ref") or "").strip()), f"{fid}: basis.ref non-empty")
        check(bool(str(b.get("explanation") or "").strip()), f"{fid}: basis.explanation non-empty")
        if b.get("kind") == "general_norm":
            check(b.get("ref") in catalogue, f"{fid}: general_norm ref exists in catalogue ({b.get('ref')})")
        if b.get("kind") == "input_guideline":
            check(bool(str(b.get("source") or "").strip()), f"{fid}: input_guideline basis has source")
        if f.get("type") == "factual_error":
            check(f.get("verification") == "verified", f"{fid}: factual_error is verified")
            check(b.get("kind") in ("manuscript_internal", "input_guideline"),
                  f"{fid}: factual_error basis is manuscript_internal/input_guideline")
            check(int(f.get("quote_evidence_count") or 0) >= 2, f"{fid}: factual_error has >=2 verbatim quotes")
        if f.get("type") == "norm_violation":
            check(f.get("verification") == "verified", f"{fid}: norm_violation is verified")
        if f.get("type") == "pending_review":
            check(f.get("verification") in ("needs_external_check", "unverifiable"),
                  f"{fid}: pending_review verification valid")
        if b.get("kind") == "external_unverified":
            check(f.get("type") in ("pending_review", "suggestion"),
                  f"{fid}: external_unverified only supports pending_review/suggestion")
            check(f.get("verification") != "verified", f"{fid}: external_unverified not verified")
        if f.get("severity") == "critical":
            check(f.get("verification") == "verified", f"{fid}: critical requires verified")
            check(b.get("kind") in ("manuscript_internal", "input_guideline"),
                  f"{fid}: critical requires manuscript_internal/input_guideline")
        blob = " ".join(str(f.get(k) or "") for k in ("title", "why", "revision"))
        if MISCONDUCT_RE.search(blob):
            check(f.get("type") == "pending_review" and f.get("verification") in ("needs_external_check", "unverifiable"),
                  f"{fid}: misconduct wording only as pending_review + external verification")
        loc = f.get("location") or {}
        check(loc.get("doc") in docs, f"{fid}: location.doc indexed ({loc.get('doc')!r})")
        q = str(loc.get("quote") or "")
        if q and docs.get(loc.get("doc")):
            r = S.locate_quote(docs[loc["doc"]], q, allow_ellipsis=True)
            check(r.get("status") in QUOTE_OK, f"{fid}: location quote re-resolves (status={r.get('status')})")
    check(len(fids) == len(set(fids)), "finding ids are unique")

    # ---- evidence.json ----
    ev = S.read_json(out / "evidence.json", {}) or {}
    items = ev.get("items") or []
    ev_ids = {it.get("evidence_id") for it in items}
    for it in items:
        if it.get("kind") == "absence":
            check(it.get("status") in ABSENCE_OK, f"evidence {it.get('evidence_id')}: verified absence")
        else:
            check(it.get("status") in QUOTE_OK, f"evidence {it.get('evidence_id')}: quote resolved")
            doc = docs.get(it.get("doc_id"))
            if doc is not None and it.get("status") in QUOTE_OK:
                r = S.locate_quote(doc, it.get("quote", ""), allow_ellipsis=True)
                check(r.get("status") in QUOTE_OK, f"evidence {it.get('evidence_id')}: re-resolves in source")
    for f in findings:
        for eid in f.get("evidence_ids", []):
            check(eid in ev_ids, f"{f.get('id')}: evidence {eid} present in evidence.json")

    # ---- facets / checklist ----
    facets = fd.get("facets") or []
    facet_ids = [fa.get("id") for fa in facets]
    for sid, _ in STANDARD_FACETS:
        check(sid in facet_ids, f"facets include standard facet {sid}")
    for fa in facets:
        check(fa.get("status") in FACET_STATUSES, f"facet {fa.get('id')}: status valid")
        if fa.get("status") == "checked_with_findings":
            check(bool(fa.get("finding_ids")), f"facet {fa.get('id')}: checked_with_findings has finding ids")
        for x in fa.get("finding_ids", []):
            check(x in fids, f"facet {fa.get('id')}: finding id {x} exists")
    case = S.read_json(work / "case.pretty.json", {}) or {}
    for ff in extract_focus_facets(case):
        blob = " ".join(f"{fa.get('id')} {fa.get('label')}" for fa in facets).lower()
        clblob = " ".join(f"{c.get('facet')} {c.get('item')}" for c in (fd.get("checklist") or [])).lower()
        covered = ff.lower() in blob or ff.lower() in clblob or any(
            fa.get("id", "").lower() in ff.lower() for fa in facets)
        check(covered, f"input focus facet {ff!r} covered")

    checklist = fd.get("checklist") or []
    check(bool(checklist), "checklist non-empty")
    cl_facets = set()
    for c in checklist:
        check(c.get("result") in CHECK_RESULTS, f"checklist {c.get('id')}: result valid ({c.get('result')!r})")
        check(bool(str(c.get("item") or "").strip()) and bool(str(c.get("facet") or "").strip()),
              f"checklist {c.get('id')}: facet+item non-empty")
        cl_facets.add(c.get("facet"))
        if c.get("result") == "issue":
            check(bool(c.get("finding_ids")), f"checklist {c.get('id')}: issue has finding_ids")
        for x in c.get("finding_ids", []):
            check(x in fids, f"checklist {c.get('id')}: finding id {x} exists")
    for sid, _ in STANDARD_FACETS:
        check(sid in cl_facets, f"checklist covers standard facet {sid}")

    # ---- pending / not checked / limits ----
    pending = fd.get("pending_review") or []
    for f in findings:
        if f.get("verification") != "verified":
            check(any(p.get("finding_id") == f.get("id") for p in pending),
                  f"{f.get('id')}: non-verified finding has a pending_review entry")
    for p in pending:
        check(bool(str(p.get("reason") or "").strip()) and bool(str(p.get("needed") or "").strip()),
              f"pending {p.get('id')}: reason+needed non-empty")
    nc = fd.get("not_checked") or []
    for fa in facets:
        if fa.get("status") in ("partially_checked", "not_checked"):
            check(any(n.get("facet") == fa.get("id") for n in nc),
                  f"facet {fa.get('id')}: partial/not_checked has not_checked entry")
    for n in nc:
        check(bool(str(n.get("reason") or "").strip()), "not_checked entry has reason")
    lims = fd.get("limits") or []
    check(isinstance(lims, list) and bool(lims), "findings.limits non-empty")

    # ---- rule dispositions ----
    disps = fd.get("rule_dispositions") or []
    disp_ids = {d.get("candidate_id") for d in disps}
    for cid in rc_ids:
        check(cid in disp_ids, f"rule candidate {cid} dispositioned in output")
    for d in disps:
        check(d.get("disposition") in DISPOSITIONS, f"disposition {d.get('candidate_id')} valid")
        if d.get("disposition") != "finding":
            check(len(str(d.get("reason") or "").strip()) >= 4, f"disposition {d.get('candidate_id')} has reason")
        if d.get("disposition") == "finding":
            target = d.get("finding_id")
            match = next((f for f in findings if f.get("id") == target), None)
            check(match is not None and match.get("rule_candidate_id") == d.get("candidate_id"),
                  f"disposition {d.get('candidate_id')}: finding {target} links back to the candidate")

    # ---- boundaries.json ----
    bd = S.read_json(out / "boundaries.json", None)
    check(isinstance(bd, dict), "boundaries.json exists and is valid JSON")
    bd = bd or {}
    check(isinstance(bd.get("pending_review"), list) and isinstance(bd.get("not_checked"), list),
          "boundaries has pending_review and not_checked lists")
    check(bool(bd.get("limits")), "boundaries.limits non-empty")
    check(bool(bd.get("disclaimer")), "boundaries.disclaimer present")

    # ---- checklist.json ----
    ck = S.read_json(out / "checklist.json", None)
    check(isinstance(ck, dict) and ck.get("case_id") == manifest.get("case_id"),
          "checklist.json exists with case_id")
    check(isinstance((ck or {}).get("facets"), list) and isinstance((ck or {}).get("checklist"), list),
          "checklist.json has facets and checklist")

    # ---- report ----
    rep = out / "audit_report.md"
    check(rep.exists(), "audit_report.md exists")
    text = rep.read_text(encoding="utf-8", errors="replace") if rep.exists() else ""
    if manifest.get("case_id"):
        check(manifest["case_id"] in text, "report mentions case_id")
    for f in findings:
        check(f.get("id", "") in text, f"report mentions finding {f.get('id')}")
    for heading in ("审查覆盖与结果状态", "问题清单", "问题详情", "检查清单", "待复核项", "未检查项"):
        check(heading in text, f"report has section {heading}")
    check("修改建议" in text, "report contains concrete revision suggestions")

    passed = sum(1 for c in checks if c)
    for e in errors:
        print("FAIL:", e)
    print(f"CHECKS: {passed}/{len(checks)} passed")
    print("RESULT:", "PASS" if not errors else "FAIL")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
