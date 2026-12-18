#!/usr/bin/env python3
"""Resolve evidence, enforce evidence rules and compute quality grades deterministically.

Reads  work/appraisal.json + work/source_index.json
Writes work/evidence.json + work/appraisal.graded.json
Exit 0 only when every rule passes (RESULT: PASS); otherwise lists errors and exits 1.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sourcelib as S  # noqa: E402
import locate_evidence as L  # noqa: E402

CORE = ("design_conduct", "sample_sampling", "measurement_outcomes", "statistical_reporting")
JUDGMENTS = ("low_concern", "some_concerns", "high_concern", "unclear", "not_applicable")
STUDY_TYPES = ("rct", "cohort", "case_control", "cross_sectional", "diagnostic",
               "systematic_review", "meta_analysis", "qualitative", "preclinical",
               "case_report", "modeling", "other", "unclear")
SCOPES = ("full_text", "partial_text", "abstract_only", "unknown")
ABSENCE_OK = {"verified_absence"}
QUOTE_OK = {"verbatim", "verbatim_with_ellipsis", "case_insensitive"}
REPORTING = ("reported", "not_reported", "unclear", "not_applicable")

STUDY_ALIASES = {
    "randomized controlled trial": "rct", "randomised controlled trial": "rct",
    "randomized_trial": "rct", "controlled_trial": "rct", "trial": "rct",
    "observational": "cohort", "longitudinal": "cohort", "prospective_cohort": "cohort",
    "retrospective_cohort": "cohort", "case-control": "case_control",
    "casecontrol": "case_control", "cross-sectional": "cross_sectional",
    "survey": "cross_sectional", "diagnostic_accuracy": "diagnostic",
    "diagnostic_study": "diagnostic", "systematic review": "systematic_review",
    "review": "systematic_review", "meta-analysis": "meta_analysis",
    "metaanalysis": "meta_analysis", "animal": "preclinical", "in_vivo": "preclinical",
    "in_vitro": "preclinical", "preclinical_study": "preclinical",
    "case report": "case_report", "case_report_study": "case_report",
    "simulation": "modeling", "model": "modeling", "other": "other", "unknown": "unclear",
}


def norm_study_type(v):
    s = str(v or "").strip().lower().replace(" ", "_").replace("-", "_")
    if s in STUDY_TYPES:
        return s
    s2 = str(v or "").strip().lower()
    if s2 in STUDY_ALIASES:
        return STUDY_ALIASES[s2]
    s3 = s.replace("_", " ")
    if s3 in STUDY_ALIASES:
        return STUDY_ALIASES[s3]
    return None


def evidence_usable(item: dict, require_quote: bool = False):
    """Whether a resolved evidence item can support a judgment."""
    if item is None:
        return False
    if item["kind"] == "absence":
        if require_quote:
            return False
        return item["status"] in ABSENCE_OK
    return item["status"] in QUOTE_OK


def has_quote(items):
    return any(i and i["kind"] == "quote" and i["status"] in QUOTE_OK for i in items)


def grade_doc(doc: dict, resolved: dict, errors: list, warnings: list):
    """Validate one document and return (graded_dict, evidence_index)."""
    did = str(doc.get("doc") or doc.get("doc_id") or doc.get("id") or "").strip()
    if not did:
        errors.append("document without doc/doc_id")
        return None, {}
    ev_index = {}
    for ev in doc.get("evidence", []) or []:
        if not isinstance(ev, dict):
            errors.append(f"{did}: evidence entry is not an object")
            continue
        eid = str(ev.get("evidence_id") or ev.get("id") or "").strip()
        if not eid:
            errors.append(f"{did}: evidence entry without id")
            continue
        if eid in ev_index:
            errors.append(f"{did}: duplicate evidence id {eid}")
            continue
        raw = dict(ev)
        raw["evidence_id"] = f"{did}:{eid}"
        raw.setdefault("doc", did)
        item = L.resolve_item(raw, resolved["docs"], "appraisal.json")
        item["local_id"] = eid
        ev_index[eid] = item
        resolved["global"][f"{did}:{eid}"] = item

    scope = str(doc.get("scope") or "").strip()
    if scope not in SCOPES:
        errors.append(f"{did}: scope must be one of {SCOPES}, got {scope!r}")
        scope = "unknown"
    st_raw = doc.get("study_type")
    st = norm_study_type(st_raw)
    if st is None:
        errors.append(f"{did}: study_type {st_raw!r} not recognised; use one of {STUDY_TYPES}")
        st = "other"
    elif st != str(st_raw or "").strip().lower().replace("-", "_"):
        pass

    def check_refs(refs, label, require_any=None):
        out = []
        for r in refs or []:
            r = str(r)
            if r not in ev_index:
                errors.append(f"{did}: {label} references unknown evidence id {r}")
            else:
                out.append(ev_index[r])
        return out

    def check_judgment(j: object, items: list, label: str):
        j = str(j or "").strip()
        if j not in JUDGMENTS:
            errors.append(f"{did}: {label} judgment {j!r} invalid")
            return "unclear"
        quotes = [i for i in items if i and i["kind"] == "quote" and i["status"] in QUOTE_OK]
        usable = [i for i in items if evidence_usable(i)]
        if j == "low_concern" and not quotes:
            errors.append(f"{did}: {label} low_concern requires at least one verbatim quote")
        if j == "high_concern" and not quotes:
            errors.append(f"{did}: {label} high_concern requires at least one verbatim quote "
                          f"(absence alone can only support some_concerns/unclear)")
        if j == "some_concerns" and not usable:
            errors.append(f"{did}: {label} some_concerns requires a verified quote or verified absence")
        if scope == "abstract_only" and j == "low_concern":
            errors.append(f"{did}: {label} cannot be low_concern with abstract_only text")
        if scope == "unknown" and j not in ("unclear", "not_applicable"):
            errors.append(f"{did}: {label} must be unclear/not_applicable when scope=unknown")
        return j

    domains_out = {}
    domains = doc.get("domains") or {}
    if not isinstance(domains, dict):
        errors.append(f"{did}: 'domains' must be an object with the four core domains")
        domains = {}
    for key in domains:
        if key not in CORE:
            errors.append(f"{did}: unknown core domain {key!r} (must be one of {CORE})")
    for key in CORE:
        d = domains.get(key)
        if not isinstance(d, dict):
            errors.append(f"{did}: missing core domain {key}")
            domains_out[key] = {"judgment": "unclear", "rationale": "", "evidence": []}
            continue
        j = check_judgment(d.get("judgment"), check_refs(d.get("evidence"), key), f"{key}")
        rationale = str(d.get("rationale") or "").strip()
        if not rationale:
            errors.append(f"{did}: {key} requires a non-empty rationale")
        if j == "not_applicable" and len(rationale) < 8:
            errors.append(f"{did}: {key} not_applicable requires a rationale explaining why")
        domains_out[key] = {"judgment": j, "rationale": rationale,
                            "evidence": [str(x) for x in (d.get("evidence") or [])]}

    cps_out = []
    raw_cps = doc.get("type_checkpoints") or []
    if not isinstance(raw_cps, list):
        errors.append(f"{did}: type_checkpoints must be a list")
        raw_cps = []
    seen_cp = set()
    for i, cp in enumerate(raw_cps):
        if not isinstance(cp, dict):
            errors.append(f"{did}: type_checkpoints[{i}] must be an object")
            continue
        cid = str(cp.get("id") or f"CP{i + 1}")
        if cid in seen_cp:
            errors.append(f"{did}: duplicate type checkpoint id {cid}")
        seen_cp.add(cid)
        name = str(cp.get("name") or "").strip()
        if not name:
            errors.append(f"{did}: type checkpoint {cid} requires a name")
        items = check_refs(cp.get("evidence"), f"checkpoint {cid}")
        j = check_judgment(cp.get("judgment"), items, f"checkpoint {cid}")
        rationale = str(cp.get("rationale") or "").strip()
        if not rationale:
            errors.append(f"{did}: type checkpoint {cid} requires a rationale")
        cps_out.append({"id": cid, "name": name, "judgment": j,
                        "rationale": rationale,
                        "evidence": [str(x) for x in (cp.get("evidence") or [])]})

    rep_out = []
    for i, r in enumerate(doc.get("reporting") or []):
        if not isinstance(r, dict):
            errors.append(f"{did}: reporting[{i}] must be an object")
            continue
        item_name = str(r.get("item") or "").strip()
        status = str(r.get("status") or "").strip()
        if not item_name:
            errors.append(f"{did}: reporting[{i}] requires item")
        if status not in REPORTING:
            errors.append(f"{did}: reporting[{i}] status {status!r} invalid")
            continue
        items = check_refs(r.get("evidence"), f"reporting {item_name}")
        if status == "reported" and not has_quote(items):
            errors.append(f"{did}: reporting {item_name} reported requires a verbatim quote")
        if status == "not_reported":
            if not any(i and i["kind"] == "absence" and i["status"] in ABSENCE_OK for i in items):
                errors.append(f"{did}: reporting {item_name} not_reported requires a verified absence")
        rep_out.append({"item": item_name, "status": status,
                        "evidence": [str(x) for x in (r.get("evidence") or [])],
                        "note": str(r.get("note") or "")})

    # ---------------- deterministic aggregation ----------------
    core_applicable = [k for k in CORE if domains_out[k]["judgment"] != "not_applicable"]
    core_judgments = {k: domains_out[k]["judgment"] for k in CORE}
    cp_judgments = [c["judgment"] for c in cps_out]
    all_j = [core_judgments[k] for k in CORE] + cp_judgments
    high_drivers = [f"core:{k}" for k in CORE if core_judgments[k] == "high_concern"] + \
                   [f"checkpoint:{c['id']}" for c in cps_out if c["judgment"] == "high_concern"]
    some_drivers = [f"core:{k}" for k in CORE if core_judgments[k] == "some_concerns"] + \
                   [f"checkpoint:{c['id']}" for c in cps_out if c["judgment"] == "some_concerns"]
    unclear_drivers = [f"core:{k}" for k in CORE if core_judgments[k] == "unclear"] + \
                      [f"checkpoint:{c['id']}" for c in cps_out if c["judgment"] == "unclear"]

    if high_drivers:
        overall = "high_concern"
    elif some_drivers:
        overall = "some_concerns"
    elif unclear_drivers or not core_applicable:
        overall = "unclear"
    else:
        overall = "low_concern"
    rule = "any high -> high; else any some -> some_concerns; else any unclear/NA -> unclear; else low"
    if scope == "abstract_only":
        if overall == "low_concern":
            overall = "unclear"
            rule += "; abstract_only forbids low -> unclear"
        warnings.append(f"{did}: abstract_only — conduct domains cannot be low; confidence low")
    if scope == "unknown":
        overall = "unclear"
        rule += "; scope=unknown forces unclear"

    core_quotes = 0
    core_usable = 0
    for k in core_applicable:
        items = [ev_index.get(str(x)) for x in domains_out[k]["evidence"]]
        if has_quote(items):
            core_quotes += 1
        if any(evidence_usable(i) for i in items):
            core_usable += 1
    evidence_coverage = round(core_usable / len(core_applicable), 3) if core_applicable else 0.0

    if scope == "abstract_only" or scope == "unknown":
        confidence = "low"
    elif scope == "full_text":
        confidence = "high" if core_quotes == 4 else ("medium" if core_quotes >= 2 else "low")
    else:  # partial_text
        confidence = "medium" if core_quotes >= 2 else "low"

    rep_rated = [r for r in rep_out if r["status"] in ("reported", "not_reported", "unclear")]
    reporting_completeness = (round(sum(1 for r in rep_rated if r["status"] == "reported") / len(rep_rated), 3)
                              if rep_rated else None)

    eligible = (scope in ("full_text", "partial_text") and overall in ("low_concern", "some_concerns"))
    graded = {
        "doc": did,
        "label": str(doc.get("label") or "").strip(),
        "title": str(doc.get("title") or "").strip(),
        "study_type_raw": st_raw,
        "study_type": st,
        "scope": scope,
        "domains": domains_out,
        "type_checkpoints": cps_out,
        "reporting": rep_out,
        "grade": {
            "overall_risk": overall,
            "confidence": confidence,
            "evidence_coverage": evidence_coverage,
            "reporting_completeness": reporting_completeness,
            "core_domain_judgments": core_judgments,
            "high_risk_drivers": high_drivers,
            "some_concern_drivers": some_drivers,
            "unclear_drivers": unclear_drivers,
            "threshold_rule": rule,
            "applicable_core_domains": len(core_applicable),
            "synthesis_eligible": eligible,
        },
        "notes": str(doc.get("notes") or "").strip(),
        "limitations": [str(x) for x in (doc.get("limitations") or [])],
    }
    return graded, ev_index


def evaluate(appraisal: dict, source_index: dict):
    """Return (graded_documents, evidence_registry, errors, warnings)."""
    errors, warnings = [], []
    docs = {d["id"]: d for d in source_index.get("documents", [])}
    resolved = {"docs": docs, "global": {}}
    graded_docs = []
    seen_doc_ids = set()
    for doc in appraisal.get("documents", []) or []:
        did = str(doc.get("doc") or doc.get("doc_id") or doc.get("id") or "").strip()
        if not did:
            continue
        if did in seen_doc_ids:
            errors.append(f"duplicate document entry {did}")
            continue
        seen_doc_ids.add(did)
        if did not in docs:
            errors.append(f"{did}: doc id not in source_index (existing: {sorted(docs)[:12]})")
            continue
        g, _ = grade_doc(doc, resolved, errors, warnings)
        if g:
            graded_docs.append(g)
    if not appraisal.get("documents"):
        errors.append("appraisal.json has no documents")
    ev_items = list(resolved["global"].values())
    counts = {}
    for it in ev_items:
        counts[it["status"]] = counts.get(it["status"], 0) + 1
    evidence = {"generated_at": S.now_iso(), "source": "appraisal.json",
                "items": ev_items, "counts": counts}
    return graded_docs, evidence, errors, warnings


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    a = ap.parse_args()
    work = Path(a.work)
    appraisal = S.read_json(work / "appraisal.json", None)
    idx = S.read_json(work / "source_index.json", None)
    if appraisal is None:
        print("RESULT: FAIL")
        print("ERROR: work/appraisal.json not found — write it first (see templates/appraisal.template.json)")
        return 1
    if idx is None:
        print("RESULT: FAIL")
        print("ERROR: work/source_index.json not found — run extract_docs.py first")
        return 1
    graded_docs, evidence, errors, warnings = evaluate(appraisal, idx)
    S.write_json(work / "evidence.json", evidence)

    # unresolved evidence details
    for it in evidence["items"]:
        if it["kind"] == "quote" and it["status"] not in QUOTE_OK:
            errors.append(f"{it['evidence_id']}: evidence unresolved ({it['status']}: {it.get('reason', '')})")
        if it["kind"] == "absence" and it["status"] not in ABSENCE_OK:
            errors.append(f"{it['evidence_id']}: absence check failed ({it['status']}: {it.get('reason', '')})")

    manifest = S.read_json(work / "input_manifest.json", {}) or {}
    summary = {
        "generated_at": S.now_iso(),
        "case_id": manifest.get("case_id") or appraisal.get("case_id") or "",
        "research_question": str(appraisal.get("research_question") or "").strip(),
        "n_documents": len(graded_docs),
        "overall_risk_counts": {},
        "scope_counts": {},
        "study_type_counts": {},
        "confidence_counts": {},
        "synthesis_eligible": sum(1 for d in graded_docs if d["grade"]["synthesis_eligible"]),
        "evidence_counts": evidence["counts"],
        "warnings": warnings,
        "errors": errors,
        "input_state_hints": manifest.get("state_hints", []),
        "limitations": [str(x) for x in (appraisal.get("limitations") or [])],
        "rubric_version": "quality-appraisal-v1",
    }
    for d in graded_docs:
        g = d["grade"]
        summary["overall_risk_counts"][g["overall_risk"]] = summary["overall_risk_counts"].get(g["overall_risk"], 0) + 1
        summary["scope_counts"][d["scope"]] = summary["scope_counts"].get(d["scope"], 0) + 1
        summary["study_type_counts"][d["study_type"]] = summary["study_type_counts"].get(d["study_type"], 0) + 1
        summary["confidence_counts"][g["confidence"]] = summary["confidence_counts"].get(g["confidence"], 0) + 1
    graded = {"generated_at": S.now_iso(), "case_id": summary["case_id"],
              "research_question": summary["research_question"],
              "documents": graded_docs, "summary": summary}
    S.write_json(work / "appraisal.graded.json", graded)
    print("DOCUMENTS_GRADED:", len(graded_docs))
    for d in graded_docs:
        g = d["grade"]
        print(f"  [{d['doc']}] {d['study_type']} scope={d['scope']} "
              f"overall={g['overall_risk']} confidence={g['confidence']} "
              f"coverage={g['evidence_coverage']} reporting={g['reporting_completeness']}")
    print("EVIDENCE:", evidence["counts"])
    for w in warnings:
        print("WARN:", w)
    if errors:
        print("RESULT: FAIL")
        for e in errors[:60]:
            print("ERROR:", e)
        if len(errors) > 60:
            print(f"... {len(errors) - 60} more errors")
        return 1
    print("WROTE:", work / "appraisal.graded.json", "|", work / "evidence.json")
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
