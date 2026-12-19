#!/usr/bin/env python3
"""Validate work/findings.json: typed findings, verbatim evidence, norm catalogue,
dispositions for every rule candidate, pending/unchecked coverage and boundaries.

Writes work/evidence.json + work/findings.validated.json. Exit 0 only on PASS.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sourcelib as S  # noqa: E402
import locate_evidence as L  # noqa: E402

TYPES = ("norm_violation", "factual_error", "evidence_insufficient", "suggestion", "pending_review")
SEVERITIES = ("critical", "major", "minor", "info")
VERIFICATIONS = ("verified", "needs_external_check", "unverifiable")
CONFIDENCES = ("high", "medium", "low")
FACET_STATUSES = ("checked_with_findings", "checked_no_issue", "partially_checked", "not_checked", "not_applicable")
CHECK_RESULTS = ("issue", "no_issue", "unverifiable", "not_applicable", "not_checked")
DISPOSITIONS = ("finding", "no_issue", "unverifiable", "not_applicable", "not_checked")
BASIS_KINDS = ("input_guideline", "manuscript_internal", "general_norm", "external_unverified")
STANDARD_FACETS = [
    ("academic_integrity", "学术诚信（数据/图像复用、重复发表、署名、利益冲突、致谢与基金）"),
    ("citation", "引用规范（被引文献真实存在、元数据一致、正文—文献对应、格式）"),
    ("privacy_data", "隐私与数据合规（可识别信息、受限数据、授权/伦理依据、脱敏）"),
    ("copyright", "版权与许可（图表/代码/数据来源、许可、复用条件）"),
    ("ethics", "伦理审查（知情同意、伦理批件、动物实验、风险获益）"),
    ("submission", "投稿要求（目标期刊/会议指南拆条映射、缺失/超限/冲突）"),
]
QUOTE_OK = {"verbatim", "verbatim_with_ellipsis", "case_insensitive"}
ABSENCE_OK = {"verified_absence"}
MISCONDUCT_RE = re.compile(
    r"(学术不端|造假|伪造|篡改|抄袭|剽窃|misconduct|fabricat|falsif|plagiar|forger)", re.I)
GENERIC_TOKENS = set("""建议 请 作者 进一步 检查 完善 核实 修改 补充 确认 相关 内容 问题 方面 需要
should please check improve revise review further suggest consider the and of for to this is be a an
authors author manuscript paper it that with by on in as""".split())


def load_catalogue():
    p = HERE.parent / "reference" / "norm_catalogue.json"
    data = S.read_json(p, {}) or {}
    return {n["id"]: n for n in data.get("norms", [])}


def extract_focus_facets(case):
    out = []

    def walk(o, keypath=""):
        if isinstance(o, dict):
            for k, v in o.items():
                kl = str(k).lower()
                if any(t in kl for t in ("facet", "focus_area", "focus_dimension", "review_dimension",
                                         "review_item")):
                    if isinstance(v, list):
                        for it in v:
                            if isinstance(it, str) and it.strip():
                                out.append(it.strip())
                            elif isinstance(it, dict):
                                for kk in ("name", "id", "label", "title"):
                                    if isinstance(it.get(kk), str) and it[kk].strip():
                                        out.append(it[kk].strip())
                                        break
                    elif isinstance(v, str) and v.strip():
                        out.append(v.strip())
                else:
                    walk(v, f"{keypath}.{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o[:100]):
                walk(v, f"{keypath}[{i}]")

    if isinstance(case, (dict, list)):
        walk(case)
    seen, res = set(), []
    for x in out:
        xl = x.lower()
        if xl not in seen and len(x) <= 120:
            seen.add(xl)
            res.append(x)
    return res[:20]


def concrete_enough(text: str, min_chars: int = 6) -> bool:
    """Reject revisions that are only generic filler ('建议进一步检查完善')."""
    t = str(text or "")
    # remove generic phrases / words; English tokens only as whole words
    rest = t
    for tok in sorted(GENERIC_TOKENS, key=len, reverse=True):
        if re.fullmatch(r"[A-Za-z]+", tok):
            rest = re.sub(r"\b" + re.escape(tok) + r"\b", " ", rest, flags=re.I)
        else:
            rest = rest.replace(tok, " ")
    rest = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff]+", "", rest)
    return len(rest) >= min_chars


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--input", default="/input")
    a = ap.parse_args()
    work, inp = Path(a.work), Path(a.input)
    errors, warnings = [], []

    fdata = S.read_json(work / "findings.json", None)
    idx = S.read_json(work / "source_index.json", None)
    rc = S.read_json(work / "rule_candidates.json", None)
    if fdata is None:
        print("RESULT: FAIL")
        print("ERROR: work/findings.json not found — write it first (see templates/findings.template.json)")
        return 1
    if idx is None:
        print("RESULT: FAIL")
        print("ERROR: work/source_index.json not found — run extract_docs.py first")
        return 1
    docs = {d["id"]: d for d in idx.get("documents", [])}
    catalogue = load_catalogue()
    case = S.read_json(work / "case.pretty.json", {}) or {}
    focus_facets = extract_focus_facets(case)
    raw_input_text = ""
    if (work / "case.pretty.json").exists():
        raw_input_text += (work / "case.pretty.json").read_text(encoding="utf-8", errors="replace")

    def add_error(msg):
        errors.append(msg)

    if not isinstance(fdata, dict):
        print("RESULT: FAIL\nERROR: findings.json must be an object")
        return 1
    if not str(fdata.get("scope") or "").strip():
        add_error("findings.scope is required (what was reviewed, which documents/facets, boundaries)")
    findings = fdata.get("findings")
    if not isinstance(findings, list):
        add_error("findings.findings must be a list")
        findings = []
    evidence_items = []
    validated_findings = []
    seen_ids = set()

    for i, f in enumerate(findings):
        if not isinstance(f, dict):
            add_error(f"findings[{i}] must be an object")
            continue
        fid = str(f.get("id") or f"F{i + 1:02d}")
        if fid in seen_ids:
            add_error(f"duplicate finding id {fid}")
        seen_ids.add(fid)
        label = f"finding {fid}"
        for key in ("title", "why", "revision"):
            if not str(f.get(key) or "").strip():
                add_error(f"{label}: {key} is required")
        if len(str(f.get("title") or "").strip()) > 240:
            add_error(f"{label}: title too long (>240 chars)")
        if len(str(f.get("why") or "").strip()) < 12:
            add_error(f"{label}: why must explain the basis (>=12 chars)")
        if not concrete_enough(f.get("revision"), 6):
            add_error(f"{label}: revision must be concrete/actionable, not generic filler: {f.get('revision')!r}")
        facet = str(f.get("facet") or "").strip()
        if not facet:
            add_error(f"{label}: facet is required")
        ftype = str(f.get("type") or "").strip()
        if ftype not in TYPES:
            add_error(f"{label}: type must be one of {TYPES}, got {ftype!r}")
        sev = str(f.get("severity") or "").strip()
        if sev not in SEVERITIES:
            add_error(f"{label}: severity must be one of {SEVERITIES}, got {sev!r}")
        ver = str(f.get("verification") or "").strip()
        if ver not in VERIFICATIONS:
            add_error(f"{label}: verification must be one of {VERIFICATIONS}, got {ver!r}")
        conf = str(f.get("confidence") or "").strip()
        if conf and conf not in CONFIDENCES:
            add_error(f"{label}: confidence must be one of {CONFIDENCES}, got {conf!r}")

        loc = f.get("location")
        if not isinstance(loc, dict):
            add_error(f"{label}: location must be an object (doc + quote or anchor)")
            loc = {}
        doc_id = str(loc.get("doc") or loc.get("doc_id") or f.get("doc") or "").strip()
        if doc_id not in docs:
            add_error(f"{label}: location.doc {doc_id!r} not in source_index {sorted(docs)}")
            doc = None
        else:
            doc = docs[doc_id]
        ev_ids, quote_ev, absence_ev = [], [], []

        def resolve_ev(raw, local_id):
            if doc is None:
                return None
            raw = dict(raw)
            raw["evidence_id"] = f"{fid}:{local_id}"
            if not raw.get("doc") and not raw.get("doc_id"):
                raw["doc"] = doc_id
            item = L.resolve_item(raw, docs, "findings.json")
            item["finding_id"] = fid
            item["local_id"] = local_id
            evidence_items.append(item)
            ev_ids.append(item["evidence_id"])
            if item["kind"] == "quote" and item["status"] in QUOTE_OK:
                quote_ev.append(item)
            if item["kind"] == "absence" and item["status"] in ABSENCE_OK:
                absence_ev.append(item)
            if item["kind"] == "quote" and item["status"] not in QUOTE_OK:
                add_error(f"{label}: {local_id} quote does not resolve verbatim ({item['status']})")
            if item["kind"] == "absence" and item["status"] not in ABSENCE_OK:
                add_error(f"{label}: {local_id} absence check failed ({item['status']}: {item.get('reason')})")
            return item

        if str(loc.get("quote") or "").strip():
            resolve_ev({"quote": loc.get("quote"), "doc": doc_id,
                        "note": loc.get("note") or loc.get("section") or ""}, "loc")
        for j, ev in enumerate(f.get("supporting_evidence") or [], 1):
            if not isinstance(ev, dict):
                add_error(f"{label}: supporting_evidence[{j - 1}] must be an object")
                continue
            if not ev.get("quote") and not ev.get("not_reported") and not ev.get("absence"):
                add_error(f"{label}: supporting_evidence[{j - 1}] needs quote or not_reported+search_terms")
                continue
            resolve_ev(ev, f"s{j}")
        if not str(loc.get("quote") or "").strip() and not quote_ev and not absence_ev:
            add_error(f"{label}: needs at least one anchor (location.quote or verified absence evidence)")

        basis = f.get("basis")
        if not isinstance(basis, dict):
            add_error(f"{label}: basis must be an object {kind, ref, explanation}")
            basis = {}
        bkind = str(basis.get("kind") or "").strip()
        bref = str(basis.get("ref") or "").strip()
        bexp = str(basis.get("explanation") or "").strip()
        if bkind not in BASIS_KINDS:
            add_error(f"{label}: basis.kind must be one of {BASIS_KINDS}, got {bkind!r}")
        if not bref:
            add_error(f"{label}: basis.ref is required (catalogue id / guideline id / internal comparison)")
        if not bexp:
            add_error(f"{label}: basis.explanation is required")
        if bkind == "general_norm" and bref not in catalogue:
            add_error(f"{label}: basis.ref {bref!r} is not in reference/norm_catalogue.json "
                      f"(do not invent norms; available ids e.g. {list(catalogue)[:6]})")
        if bkind == "input_guideline":
            if not str(basis.get("source") or "").strip():
                add_error(f"{label}: input_guideline basis requires basis.source (where in the input the rule lives)")
            else:
                src = str(basis.get("source")).split("#")[0].strip()
                if src and (inp / src).exists() is False and not src.startswith(("case.json", "task.md", "$")):
                    warnings.append(f"{label}: basis.source {src!r} is not an input file (check the path)")

        # type / basis / verification interactions
        if ftype == "factual_error":
            if ver != "verified":
                add_error(f"{label}: factual_error must be verified; use pending_review if it cannot be verified")
            if bkind not in ("manuscript_internal", "input_guideline"):
                add_error(f"{label}: factual_error needs manuscript_internal (>=2 quotes) or input_guideline basis")
            if bkind == "manuscript_internal" and len(quote_ev) < 2:
                add_error(f"{label}: manuscript_internal factual_error needs at least 2 verbatim quotes "
                          "(e.g., location + contradicting supporting evidence)")
        if ftype == "norm_violation":
            if ver != "verified":
                add_error(f"{label}: norm_violation must be verified; use pending_review if it cannot be verified")
            if bkind not in ("manuscript_internal", "input_guideline", "general_norm"):
                add_error(f"{label}: norm_violation needs a norm/guideline/manuscript basis")
        if ftype == "evidence_insufficient" and ver != "verified":
            add_error(f"{label}: evidence_insufficient must be verified (absence evidence); "
                      "use pending_review if not verifiable")
        if ftype == "pending_review" and ver not in ("needs_external_check", "unverifiable"):
            add_error(f"{label}: pending_review requires verification needs_external_check/unverifiable")
        if bkind == "external_unverified":
            if ftype not in ("pending_review", "suggestion"):
                add_error(f"{label}: external_unverified basis may only support pending_review/suggestion")
            if ver == "verified":
                add_error(f"{label}: external_unverified cannot be verification=verified")
        if sev == "critical":
            if ver != "verified":
                add_error(f"{label}: critical severity requires verification=verified")
            if bkind not in ("manuscript_internal", "input_guideline"):
                add_error(f"{label}: critical severity requires manuscript_internal/input_guideline basis "
                          "(a general norm alone cannot justify critical severity)")
        text_for_guard = " ".join(str(f.get(k) or "") for k in ("title", "why", "revision"))
        if MISCONDUCT_RE.search(text_for_guard):
            if ftype != "pending_review" or ver not in ("needs_external_check", "unverifiable"):
                add_error(f"{label}: allegation wording (misconduct/fabrication/plagiarism) requires "
                          "type=pending_review and verification=needs_external_check|unverifiable; "
                          "do not assert misconduct without external verification")
        validated_findings.append({
            "id": fid, "facet": facet, "type": ftype, "severity": sev,
            "title": str(f.get("title") or "").strip(),
            "location": {"doc": doc_id, "section": loc.get("section") or loc.get("page") or "",
                         "quote": loc.get("quote") or ""},
            "why": str(f.get("why") or "").strip(),
            "revision": str(f.get("revision") or "").strip(),
            "basis": {"kind": bkind, "ref": bref, "source": str(basis.get("source") or "").strip(),
                      "explanation": bexp},
            "verification": ver, "confidence": conf or "medium",
            "evidence_ids": ev_ids,
            "quote_evidence_count": len(quote_ev),
            "absence_evidence_count": len(absence_ev),
            "rule_candidate_id": f.get("rule_candidate_id") or "",
            "related_finding_ids": f.get("related_finding_ids") or [],
        })

    finding_by_id = {f["id"]: f for f in validated_findings}

    # ---------------- facets ----------------
    facets = fdata.get("facets")
    if not isinstance(facets, list) or not facets:
        add_error("findings.facets must be a non-empty list covering the review facets")
        facets = []
    facet_map = {}
    for i, fa in enumerate(facets):
        if not isinstance(fa, dict):
            add_error(f"facets[{i}] must be an object")
            continue
        fid_ = str(fa.get("id") or fa.get("facet") or "").strip()
        if not fid_:
            add_error(f"facets[{i}] needs id")
            continue
        if fid_ in facet_map:
            add_error(f"duplicate facet id {fid_}")
        status = str(fa.get("status") or "").strip()
        if status not in FACET_STATUSES:
            add_error(f"facet {fid_}: status must be one of {FACET_STATUSES}, got {status!r}")
        fids = [str(x) for x in (fa.get("finding_ids") or [])]
        for x in fids:
            if x not in finding_by_id:
                add_error(f"facet {fid_}: unknown finding id {x}")
        if status == "checked_with_findings" and not fids:
            add_error(f"facet {fid_}: checked_with_findings requires finding_ids")
        if status == "checked_no_issue" and fids:
            add_error(f"facet {fid_}: checked_no_issue must not list finding_ids")
        if status == "not_applicable" and len(str(fa.get("notes") or "").strip()) < 8:
            add_error(f"facet {fid_}: not_applicable requires notes explaining why")
        facet_map[fid_] = {"id": fid_, "label": str(fa.get("label") or "").strip(),
                           "status": status, "finding_ids": fids,
                           "notes": str(fa.get("notes") or "").strip()}

    def facet_covered(name: str) -> bool:
        nl = name.lower().strip()
        for fid_, fa in facet_map.items():
            if fid_.lower() == nl or nl in fid_.lower() or fid_.lower() in nl:
                return True
            if fa["label"] and (nl in fa["label"].lower() or fa["label"].lower() in nl):
                return True
        # also allow coverage via checklist item text
        for c in fdata.get("checklist") or []:
            if isinstance(c, dict):
                blob = (str(c.get("facet") or "") + " " + str(c.get("item") or "")).lower()
                if nl in blob or any(tok in blob for tok in nl.split() if len(tok) > 3):
                    return True
        return False

    for sid, _label in STANDARD_FACETS:
        if sid not in facet_map:
            add_error(f"facets must include the six standard facets; missing {sid}")
    for ff in focus_facets:
        if not facet_covered(ff):
            add_error(f"input-specified review facet {ff!r} is not covered in facets/checklist")

    # ---------------- checklist ----------------
    checklist = fdata.get("checklist")
    if not isinstance(checklist, list) or not checklist:
        add_error("findings.checklist must be a non-empty list of checked items")
        checklist = []
    cl_out = []
    checked_facets = set()
    for i, c in enumerate(checklist):
        if not isinstance(c, dict):
            add_error(f"checklist[{i}] must be an object")
            continue
        cid = str(c.get("id") or f"CHK-{i + 1:02d}")
        facet = str(c.get("facet") or "").strip()
        item = str(c.get("item") or "").strip()
        result = str(c.get("result") or "").strip()
        if not facet:
            add_error(f"checklist {cid}: facet required")
        if not item:
            add_error(f"checklist {cid}: item required")
        if result not in CHECK_RESULTS:
            add_error(f"checklist {cid}: result must be one of {CHECK_RESULTS}, got {result!r}")
        fids = [str(x) for x in (c.get("finding_ids") or [])]
        for x in fids:
            if x not in finding_by_id:
                add_error(f"checklist {cid}: unknown finding_id {x}")
        if result == "issue" and not fids:
            add_error(f"checklist {cid}: result=issue requires finding_ids")
        if result in ("no_issue", "unverifiable", "not_applicable") and fids:
            warnings.append(f"checklist {cid}: result={result} should not reference findings "
                            "(unverifiable items belong in pending_review, findings in result=issue)")
        if result in ("not_checked", "unverifiable") and not str(c.get("note") or "").strip():
            add_error(f"checklist {cid}: result={result} requires a note (what was checked / why not)")
        checked_facets.add(facet)
        cl_out.append({"id": cid, "facet": facet, "item": item, "result": result,
                       "finding_ids": fids, "note": str(c.get("note") or "").strip()})
    for sid, _ in STANDARD_FACETS:
        if sid not in checked_facets:
            add_error(f"checklist has no item for standard facet {sid}")

    # ---------------- pending review & not checked ----------------
    pending = fdata.get("pending_review")
    if pending is None:
        pending = []
    if not isinstance(pending, list):
        add_error("pending_review must be a list")
        pending = []
    p_out = []
    for i, p in enumerate(pending):
        if not isinstance(p, dict):
            add_error(f"pending_review[{i}] must be an object")
            continue
        pid = str(p.get("id") or f"P{i + 1}")
        if not str(p.get("reason") or "").strip() or not str(p.get("needed") or "").strip():
            add_error(f"pending_review {pid}: reason and needed are required")
        if p.get("finding_id") and p["finding_id"] not in finding_by_id:
            add_error(f"pending_review {pid}: finding_id {p['finding_id']!r} not found")
        p_out.append({"id": pid, "facet": str(p.get("facet") or ""), "reason": str(p.get("reason") or ""),
                      "needed": str(p.get("needed") or ""), "finding_id": p.get("finding_id") or "",
                      "rule_candidate_id": p.get("rule_candidate_id") or ""})
    for f in validated_findings:
        if f["verification"] != "verified":
            if not any(p["finding_id"] == f["id"] for p in p_out):
                add_error(f"finding {f['id']}: verification={f['verification']} requires a pending_review entry "
                          "with finding_id pointing to it")

    not_checked = fdata.get("not_checked")
    if not_checked is None:
        not_checked = []
    if not isinstance(not_checked, list):
        add_error("not_checked must be a list")
        not_checked = []
    nc_out = []
    for i, n in enumerate(not_checked):
        if not isinstance(n, dict):
            add_error(f"not_checked[{i}] must be an object")
            continue
        if not str(n.get("facet") or "").strip() or not str(n.get("item") or "").strip() or \
                not str(n.get("reason") or "").strip():
            add_error(f"not_checked[{i}]: facet, item and reason are required")
        nc_out.append({"facet": str(n.get("facet") or ""), "item": str(n.get("item") or ""),
                       "reason": str(n.get("reason") or ""),
                       "rule_candidate_id": n.get("rule_candidate_id") or ""})
    for fid_, fa in facet_map.items():
        if fa["status"] in ("partially_checked", "not_checked"):
            if not any(n["facet"] == fid_ for n in nc_out):
                add_error(f"facet {fid_}: status={fa['status']} requires a not_checked entry for that facet")

    # ---------------- rule dispositions ----------------
    rc_cands = (rc or {}).get("candidates", []) if isinstance(rc, dict) else []
    rc_ids = [c["candidate_id"] for c in rc_cands]
    rc_by_id = {c["candidate_id"]: c for c in rc_cands}
    if rc is None:
        add_error("work/rule_candidates.json not found — run rule_checks.py before validate_findings.py")
    disps = fdata.get("rule_dispositions")
    if disps is None:
        disps = []
    if isinstance(disps, dict):  # allow {candidate_id: {...}} shorthand
        tmp = []
        for k, v in disps.items():
            if isinstance(v, str):
                tmp.append({"candidate_id": k, "disposition": v, "reason": "see findings"})
            elif isinstance(v, dict):
                v = dict(v)
                v.setdefault("candidate_id", k)
                tmp.append(v)
        disps = tmp
    if not isinstance(disps, list):
        add_error("rule_dispositions must be a list")
        disps = []
    disp_by_cand = {}
    for i, d in enumerate(disps):
        if not isinstance(d, dict):
            add_error(f"rule_dispositions[{i}] must be an object")
            continue
        cid = str(d.get("candidate_id") or "").strip()
        if not cid:
            add_error(f"rule_dispositions[{i}]: candidate_id required")
            continue
        if cid in disp_by_cand:
            add_error(f"rule_dispositions: duplicate candidate_id {cid}")
        disp = str(d.get("disposition") or "").strip()
        if disp not in DISPOSITIONS:
            add_error(f"rule_dispositions {cid}: disposition must be one of {DISPOSITIONS}, got {disp!r}")
        if disp != "finding" and len(str(d.get("reason") or d.get("rationale") or "").strip()) < 4:
            add_error(f"rule_dispositions {cid}: disposition={disp} requires a reason (>=4 chars)")
        if cid not in rc_by_id:
            warnings.append(f"rule_dispositions {cid}: not a current rule candidate")
        if disp == "finding":
            target = str(d.get("finding_id") or "").strip()
            if target not in finding_by_id:
                add_error(f"rule_dispositions {cid}: disposition=finding requires an existing finding_id")
            elif finding_by_id[target].get("rule_candidate_id") != cid:
                add_error(f"rule_dispositions {cid}: finding {target} must set rule_candidate_id={cid}")
        if disp == "unverifiable":
            if not any(p.get("rule_candidate_id") == cid for p in p_out):
                add_error(f"rule_dispositions {cid}: disposition=unverifiable requires a pending_review entry "
                          "with rule_candidate_id")
        if disp == "not_checked":
            if not any(n.get("rule_candidate_id") == cid for n in nc_out):
                add_error(f"rule_dispositions {cid}: disposition=not_checked requires a not_checked entry "
                          "with rule_candidate_id")
        disp_by_cand[cid] = {"candidate_id": cid, "disposition": disp,
                             "finding_id": d.get("finding_id") or "",
                             "reason": str(d.get("reason") or d.get("rationale") or "").strip()}
    for cid in rc_ids:
        if cid not in disp_by_cand:
            c = rc_by_id[cid]
            add_error(f"rule candidate {cid} [{c['rule_code']}] was not dispositioned in rule_dispositions")

    limits = fdata.get("limits")
    if not isinstance(limits, list) or not limits or all(not str(x).strip() for x in limits):
        add_error("findings.limits must be a non-empty list (scope, unverified items, offline limits)")

    # ---------------- basis sources ----------------
    basis_sources = {}
    for f in validated_findings:
        b = f["basis"]
        key = (b["kind"], b["ref"])
        if key in basis_sources:
            basis_sources[key]["used_by"].append(f["id"])
            continue
        entry = {"id": b["ref"], "kind": b["kind"], "explanation": b["explanation"],
                 "source": b["source"], "used_by": [f["id"]]}
        if b["kind"] == "general_norm" and b["ref"] in catalogue:
            c = catalogue[b["ref"]]
            entry.update({"title": c["title"], "text": c["text"], "scope": c["scope"],
                          "false_positive_note": c["false_positive_note"],
                          "source": "reference/norm_catalogue.json"})
        basis_sources[key] = entry
    basis_list = list(basis_sources.values())

    # ---------------- summary ----------------
    def count(key):
        out = {}
        for f in validated_findings:
            out[f[key]] = out.get(f[key], 0) + 1
        return out

    summary = {
        "generated_at": S.now_iso(),
        "case_id": (S.read_json(work / "input_manifest.json", {}) or {}).get("case_id") or fdata.get("case_id") or "",
        "n_findings": len(validated_findings),
        "by_severity": count("severity"), "by_type": count("type"), "by_facet": count("facet"),
        "n_pending": len(p_out), "n_not_checked": len(nc_out),
        "n_rule_candidates": len(rc_cands), "n_rule_dispositions": len(disps),
        "n_facets": len(facet_map), "n_checklist_items": len(cl_out),
        "review_scope": fdata.get("scope"),
        "limits": [str(x) for x in limits] if isinstance(limits, list) else [],
        "focus_facets_from_input": focus_facets,
    }
    validated = {
        "generated_at": S.now_iso(), "case_id": summary["case_id"],
        "scope": fdata.get("scope"),
        "findings": validated_findings,
        "facets": list(facet_map.values()),
        "checklist": cl_out,
        "pending_review": p_out,
        "not_checked": nc_out,
        "rule_dispositions": [disp_by_cand[k] for k in disp_by_cand],
        "rule_candidate_counts": (rc or {}).get("candidate_counts", {}),
        "rule_stats": (rc or {}).get("stats", {}),
        "basis_sources": basis_list,
        "limits": summary["limits"],
        "summary": summary,
        "warnings": warnings,
    }
    ev_doc = {"generated_at": S.now_iso(), "source": "findings.json",
              "items": evidence_items,
              "counts": {k: sum(1 for i in evidence_items if i["status"] == k)
                         for k in sorted({i["status"] for i in evidence_items})}}
    S.write_json(work / "evidence.json", ev_doc)
    S.write_json(work / "findings.validated.json", validated)

    print("FINDINGS:", len(validated_findings), summary["by_type"], summary["by_severity"])
    print("FACETS:", {k: v["status"] for k, v in facet_map.items()})
    print("CHECKLIST_ITEMS:", len(cl_out), "PENDING:", len(p_out), "NOT_CHECKED:", len(nc_out))
    print("RULE_CANDIDATES:", len(rc_cands), "DISPOSITIONS:", len(disp_by_cand),
          (rc or {}).get("candidate_counts", {}))
    print("EVIDENCE:", ev_doc["counts"])
    for w in warnings:
        print("WARN:", w)
    if errors:
        print("RESULT: FAIL")
        for e in errors[:80]:
            print("ERROR:", e)
        if len(errors) > 80:
            print(f"... {len(errors) - 80} more errors")
        return 1
    print("WROTE:", work / "findings.validated.json", "|", work / "evidence.json")
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
