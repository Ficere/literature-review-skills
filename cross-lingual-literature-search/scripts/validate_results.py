#!/usr/bin/env python3
"""Validate work/candidates.json against the validated term table, queries, views,
version map, evidence and honesty rules. Writes work/candidates.validated.json and
work/evidence.json. Exit 0 only on PASS.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sourcelib as S  # noqa: E402
import xling_lib as X  # noqa: E402

VERSIONS = ("original", "translation", "abstract_only", "duplicate", "preprint",
            "published", "accepted_manuscript", "unknown")
DECISIONS = ("include", "exclude", "borderline")
RELEVANCE = ("high", "medium", "low")
QSTATUS = ("answered", "partial", "no_result")
GAP_TYPES = ("language_gap", "no_result", "missing_translation", "missing_fulltext",
             "metadata_conflict", "not_imported", "permission", "api_error", "other")
RISKY_TYPES = ("literal", "broader", "narrower")
QUOTE_OK = {"verbatim", "verbatim_with_ellipsis", "case_insensitive"}
BOUNDARY_WORDS = ("live", "snapshot", "local", "offline", "provided", "corpus", "input",
                  "离线", "本地", "快照", "未联网", "不声称", "仅限", "仅基于", "仅使用")

VERSION_MAP = {
    "original": "original", "original_article": "original", "published_version": "published",
    "published": "published", "publisher_version": "published", "version_of_record": "published",
    "translation": "translation", "translated": "translation", "full_translation": "translation",
    "publisher_translation": "translation", "abstract_only": "abstract_only", "abstract-only": "abstract_only",
    "abstract only": "abstract_only", "abstract": "abstract_only", "duplicate": "duplicate",
    "duplicate_record": "duplicate", "preprint": "preprint", "accepted": "accepted_manuscript",
    "accepted_manuscript": "accepted_manuscript", "postprint": "accepted_manuscript",
}


def map_version(s):
    s = str(s or "").strip().lower()
    if not s:
        return ""
    return VERSION_MAP.get(s, s)


def lang_code(s):
    s = str(s or "").strip().lower().replace("_", "-")
    if not s:
        return ""
    rev = {v.lower(): k for k, v in X.LANG_NAMES.items()}
    if s in rev:
        return rev[s]
    if s in ("portuguese", "português", "portugues"):
        return "pt"
    if s in ("english", "inglês", "ingles"):
        return "en"
    if "-" in s:
        return s.split("-")[0]
    return s[:2] if len(s) > 2 else s


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--input", default="/input")
    a = ap.parse_args()
    work, inp = Path(a.work), Path(a.input)
    errors, warnings = [], []
    cand = S.read_json(work / "candidates.json", None)
    tt = S.read_json(work / "term_table.validated.json", None)
    qdoc = S.read_json(work / "queries.json", None)
    vdoc = S.read_json(work / "views.json", None)
    vm = S.read_json(work / "version_map.json", None)
    idx = S.read_json(work / "source_index.json", {}) or {}
    manifest = S.read_json(work / "input_manifest.json", {}) or {}
    if cand is None:
        print("RESULT: FAIL\nERROR: work/candidates.json not found — write it first (see templates/candidates.template.json)")
        return 1
    for name, obj in (("term_table.validated.json", tt), ("queries.json", qdoc),
                      ("views.json", vdoc), ("version_map.json", vm)):
        if obj is None:
            print(f"RESULT: FAIL\nERROR: work/{name} missing — run build_views/version_map/build_queries first")
            return 1
    if not isinstance(cand, dict):
        print("RESULT: FAIL\nERROR: candidates.json must be an object")
        return 1

    views = {v["view_id"]: v for v in vdoc.get("views", [])}
    doc_text = {d["id"]: d.get("text") or "" for d in idx.get("documents", [])}
    view_work = {}
    for w in vm.get("works", []):
        for vid in w["views"]:
            view_work[vid] = w["work_id"]
    queries = {q["query_id"]: q for q in qdoc.get("queries", [])}
    tt_questions = {q["question_id"]: q for q in tt.get("questions", [])}
    concepts = tt.get("concepts", [])
    # term metadata for back-translation risk checks
    term_meta = {}
    for c in concepts:
        for lang, arr in c["translations"].items():
            for t in arr:
                term_meta.setdefault((lang_code(lang), t["term"].lower()), []).append(t)
        term_meta.setdefault((lang_code(c["source_language"]), c["source_term"].lower()), []).append(
            {"term": c["source_term"], "type": "exact", "provenance": "source_language", "confidence": "high",
             "semantic_risk": "low", "back_translation": "", "is_source": True})

    raw_hay = []
    if (work / "case.pretty.json").exists():
        raw_hay.append((work / "case.pretty.json").read_text(encoding="utf-8", errors="replace"))
    for d in idx.get("documents", []):
        raw_hay.append(d.get("text") or "")
    if (work / "records.json").exists():
        raw_hay.append((work / "records.json").read_text(encoding="utf-8", errors="replace"))
    if (work / "facts.json").exists():
        raw_hay.append((work / "facts.json").read_text(encoding="utf-8", errors="replace"))
    hay = "\n".join(raw_hay).lower()

    case_id = manifest.get("case_id") or cand.get("case_id") or ""
    if cand.get("case_id") and manifest.get("case_id") and cand["case_id"] != manifest["case_id"]:
        warnings.append("candidates.case_id differs from input_manifest; using manifest value")

    # ---- search scope ----
    scope = cand.get("search_scope")
    if not isinstance(scope, dict) or not scope:
        errors.append("search_scope must be a non-empty object (corpus/sources/languages/criteria)")
    else:
        has_corpus = any(str(scope.get(k) or "").strip() for k in ("corpus", "sources", "snapshot", "notes"))
        if not has_corpus:
            errors.append("search_scope must state the corpus/sources searched (e.g. snapshot of provided views)")
        for k in ("languages",):
            if k in scope and not isinstance(scope[k], list):
                errors.append(f"search_scope.{k} must be a list")

    # ---- questions ----
    results = cand.get("results")
    if not isinstance(results, list):
        errors.append("candidates.results must be a list")
        results = []
    res_by_id = {}
    for i, r in enumerate(results):
        if not isinstance(r, dict):
            errors.append(f"results[{i}] must be an object")
            continue
        rid = str(r.get("result_id") or r.get("id") or f"R{i + 1}")
        if rid in res_by_id:
            errors.append(f"duplicate result_id {rid}")
        r = dict(r)
        r["result_id"] = rid
        results[i] = r
        res_by_id[rid] = r

    questions = cand.get("questions")
    if not isinstance(questions, list) or not questions:
        errors.append("candidates.questions must be a non-empty list")
        questions = []
    q_out = []
    seen_q = set()
    for i, q in enumerate(questions):
        if not isinstance(q, dict):
            errors.append(f"questions[{i}] must be an object")
            continue
        qid = str(q.get("question_id") or q.get("id") or "")
        if not qid:
            errors.append(f"questions[{i}] needs question_id")
            continue
        if qid in seen_q:
            errors.append(f"duplicate question_id {qid} in candidates")
        seen_q.add(qid)
        if qid not in tt_questions:
            errors.append(f"question {qid} is not in term_table.validated.questions")
        status = str(q.get("status") or "").strip()
        if status not in QSTATUS:
            errors.append(f"question {qid}: status must be one of {QSTATUS}, got {status!r}")
        interp = str(q.get("interpretation") or "").strip()
        if len(interp) < 6:
            errors.append(f"question {qid}: interpretation required (what the known-item/question asks)")
        qids = [str(x) for x in (q.get("query_ids") or [])]
        if not qids:
            errors.append(f"question {qid}: query_ids must list the queries used")
        for x in qids:
            if x not in queries:
                errors.append(f"question {qid}: query_id {x!r} not in queries.json")
        rids = [str(x) for x in (q.get("result_ids") or [])]
        for x in rids:
            if x not in res_by_id:
                errors.append(f"question {qid}: result_id {x!r} not in results")
            elif res_by_id[x].get("question_id") != qid:
                errors.append(f"question {qid}: result {x} has question_id {res_by_id[x].get('question_id')!r}")
        inc = [x for x in rids if x in res_by_id and str(res_by_id[x].get("decision")) == "include"]
        if status == "answered" and not inc:
            errors.append(f"question {qid}: status=answered requires at least one included result")
        if status == "no_result" and inc:
            errors.append(f"question {qid}: status=no_result but has included results")
        q_out.append({"question_id": qid, "status": status, "interpretation": interp,
                      "query_ids": qids, "result_ids": rids,
                      "notes": str(q.get("notes") or "").strip()})
    for qid in tt_questions:
        if qid not in seen_q:
            errors.append(f"question {qid} from term_table is missing in candidates.questions")

    # ---- results ----
    evidence_items = []
    result_out = []
    included_works = {}
    for r in results:
        rid = r["result_id"]
        qid = str(r.get("question_id") or "")
        if qid not in tt_questions:
            errors.append(f"result {rid}: question_id {qid!r} not in term_table questions")
        vid = str(r.get("view_id") or "")
        view = views.get(vid)
        if view is None:
            errors.append(f"result {rid}: view_id {vid!r} not in views.json")
            view = {}
        expected_work = view_work.get(vid, "")
        work_id = str(r.get("work_id") or "")
        if work_id and expected_work and work_id != expected_work:
            errors.append(f"result {rid}: work_id {work_id!r} != version_map work {expected_work!r} for view {vid}")
        if not work_id:
            work_id = expected_work
        decision = str(r.get("decision") or "").strip()
        if decision not in DECISIONS:
            errors.append(f"result {rid}: decision must be one of {DECISIONS}")
        rel = r.get("relevance")
        if isinstance(rel, (int, float)):
            if not (0 <= rel <= 1):
                errors.append(f"result {rid}: numeric relevance must be in [0,1]")
        elif str(rel) not in RELEVANCE:
            errors.append(f"result {rid}: relevance must be high/medium/low or 0-1, got {rel!r}")
        if len(str(r.get("rationale") or "").strip()) < 8:
            errors.append(f"result {rid}: rationale required (>=8 chars)")
        title = str(r.get("title") or "").strip()
        if not title:
            errors.append(f"result {rid}: title required")
        lang_body = lang_code(r.get("language_of_body") or r.get("language"))
        lang_meta = lang_code(r.get("language_of_metadata") or "")
        if not lang_body:
            errors.append(f"result {rid}: language_of_body required (ISO code or 'unknown')")
        if not lang_meta:
            errors.append(f"result {rid}: language_of_metadata required (ISO code or 'unknown')")
        ver = str(r.get("version") or "").strip()
        if ver not in VERSIONS:
            errors.append(f"result {rid}: version must be one of {VERSIONS}, got {ver!r}")
        for key in ("source", "source_locator", "attribution"):
            if not str(r.get(key) or "").strip():
                errors.append(f"result {rid}: {key} required (use 'not stated' for attribution if absent)")
        if str(r.get("source_locator") or "") and not any(
                tok in str(r.get("source_locator")).lower() for tok in
                ("case.json", "views", "json", "csv", "http", "doi", "record", "doc", "#", "file")):
            warnings.append(f"result {rid}: source_locator {r.get('source_locator')!r} does not look like a traceable location")

        # identifiers must exist in the input
        for key in ("doi", "pmid", "arxiv"):
            val = str(r.get(key) or "").strip()
            if val:
                nval = X.normalize_doi(val) if key == "doi" else val.lower()
                if nval not in hay:
                    errors.append(f"result {rid}: {key} {val!r} not found anywhere in the inputs "
                                  "(do not fabricate identifiers; use missing_fields instead)")

        # consistency with declared view labels
        v_ver = map_version(view.get("version_declared"))
        if v_ver and v_ver in VERSIONS and ver and ver != v_ver:
            if not (v_ver == "abstract_only" and ver == "abstract_only"):
                errors.append(f"result {rid}: version={ver!r} contradicts declared view version {v_ver!r} (view {vid})")
        if view.get("is_duplicate_declared") or v_ver == "duplicate":
            if ver != "duplicate":
                errors.append(f"result {rid}: view {vid} is an explicit duplicate; version must be 'duplicate'")
            if decision != "exclude":
                errors.append(f"result {rid}: explicit duplicate view {vid} must be decision=exclude "
                              "(merged into its work, not counted/returned as a separate answer)")
            if not re.search(r"duplicate|c[oó]pia|merge|重复|副本|合并|same work|same DOI|同一", str(r.get("rationale") or ""), re.I):
                errors.append(f"result {rid}: duplicate result rationale must state the merge/duplicate basis")
        if (view.get("abstract_only_declared") or v_ver == "abstract_only") and ver and ver != "abstract_only":
            if ver != "duplicate":
                errors.append(f"result {rid}: view {vid} is abstract-only; version must be 'abstract_only'")
        v_trans = bool(view.get("translation_of")) or v_ver == "translation"
        if v_trans and ver and ver not in ("translation", "abstract_only", "duplicate"):
            errors.append(f"result {rid}: view {vid} is a declared translation; version must be "
                          "translation/abstract_only/duplicate")
        v_decl_lang = lang_code(view.get("body_language_declared"))
        if v_decl_lang and lang_body and v_decl_lang != lang_body:
            errors.append(f"result {rid}: language_of_body {lang_body!r} contradicts declared view body language {v_decl_lang!r}")
        v_decl_mlang = lang_code(view.get("metadata_language_declared"))
        if v_decl_mlang and lang_meta and v_decl_mlang != lang_meta:
            errors.append(f"result {rid}: language_of_metadata {lang_meta!r} contradicts declared {v_decl_mlang!r}")
        if not v_decl_lang and view.get("body_language_inferred", {}).get("confidence") == "high" \
                and lang_body and lang_body != view["body_language_inferred"]["lang"]:
            warnings.append(f"result {rid}: language_of_body {lang_body!r} differs from high-confidence inferred "
                            f"{view['body_language_inferred']['lang']!r} — document your evidence")

        # evidence (matched terms with quotes)
        match_terms = r.get("match_terms")
        if match_terms is None:
            match_terms = []
        if not isinstance(match_terms, list):
            errors.append(f"result {rid}: match_terms must be a list")
            match_terms = []
        m_out = []
        for j, m in enumerate(match_terms, 1):
            if not isinstance(m, dict):
                errors.append(f"result {rid}: match_terms[{j - 1}] must be an object")
                continue
            term = str(m.get("term") or "").strip()
            quote = str(m.get("quote") or "").strip()
            if not term:
                errors.append(f"result {rid}: match_terms[{j - 1}] needs term")
            if not quote:
                errors.append(f"result {rid}: match_terms[{j - 1}] needs a verbatim quote from the view")
                continue
            doc_id = view.get("doc_id") or ""
            if not doc_id or doc_id not in doc_text:
                errors.append(f"result {rid}: view {vid} has no indexed text; cannot verify match quote "
                              "(match_terms require an indexed view/document)")
                continue
            doc = next((d for d in idx.get("documents", []) if d["id"] == doc_id), {})
            loc = S.locate_quote(doc, quote, allow_ellipsis=True)
            if loc.get("status") not in QUOTE_OK:
                errors.append(f"result {rid}: match_terms[{j - 1}] quote does not resolve verbatim in {doc_id} "
                              f"({loc.get('status')})")
                continue
            mterm = {"term": term, "lang": lang_code(m.get("lang") or lang_body),
                     "where": str(m.get("where") or "body"), "quote": quote,
                     "evidence_id": f"{rid}:m{j}",
                     "locator": {"doc": doc_id, "block_id": loc["first"].get("block_id"),
                                 "page": loc["first"].get("page"), "section": loc["first"].get("section"),
                                 "char_start": loc["first"].get("char_start"),
                                 "char_end": loc["first"].get("char_end")}}
            m_out.append(mterm)
            evidence_items.append({"evidence_id": f"{rid}:m{j}", "result_id": rid, "view_id": vid,
                                   "doc_id": doc_id, "kind": "quote", "term": term, "quote": quote,
                                   "status": loc["status"], "locator": mterm["locator"],
                                   "spans": loc.get("spans", [])})
        if decision == "include" and not m_out:
            errors.append(f"result {rid}: included result requires at least one resolved match_term quote")

        # back-translation requirement for risky matched terms
        risk_hits = []
        for mt in m_out:
            tm = term_meta.get((lang_code(mt["lang"]), mt["term"].lower())) or \
                term_meta.get((lang_body, mt["term"].lower())) or []
            for t in tm:
                risky = (t.get("type") in RISKY_TYPES or t.get("semantic_risk") == "high" or
                         t.get("confidence") in ("low", "medium")) and not t.get("is_source")
                if risky:
                    risk_hits.append({"term": mt["term"], "type": t.get("type"),
                                      "confidence": t.get("confidence"),
                                      "semantic_risk": t.get("semantic_risk")})
        bt = r.get("back_translation") if isinstance(r.get("back_translation"), dict) else {}
        if decision == "include" and risk_hits:
            if not bt.get("performed"):
                errors.append(f"result {rid}: included result matched risk-prone term(s) {risk_hits[:3]}; "
                              "back_translation with performed=true and a verdict is required")
            if str(bt.get("verdict") or "") not in ("same_meaning", "different_meaning"):
                errors.append(f"result {rid}: risky term needs back_translation.verdict = same_meaning|different_meaning")
            if not str(bt.get("back_translation") or "").strip() or not str(bt.get("note") or "").strip():
                errors.append(f"result {rid}: back_translation text and note are required for risky terms")
            if str(bt.get("verdict")) == "different_meaning":
                errors.append(f"result {rid}: verdict=different_meaning cannot be decision=include "
                              "(exclude it or mark borderline and explain)")
        if bt:
            if bt.get("performed") and str(bt.get("verdict") or "") not in ("same_meaning", "different_meaning"):
                errors.append(f"result {rid}: back_translation.performed=true needs verdict same_meaning|different_meaning")
            if bt.get("performed") and str(bt.get("verdict")) == "different_meaning" and decision == "include":
                errors.append(f"result {rid}: different_meaning back-translation with include decision")

        if decision == "include" and work_id:
            included_works.setdefault(work_id, set()).add(rid)

        result_out.append({
            "result_id": rid, "question_id": qid, "view_id": vid, "work_id": work_id,
            "title": title, "title_translation": str(r.get("title_translation") or "").strip(),
            "authors": str(r.get("authors") or "").strip(), "year": r.get("year") or "",
            "doi": str(r.get("doi") or "").strip(), "pmid": str(r.get("pmid") or "").strip(),
            "arxiv": str(r.get("arxiv") or "").strip(),
            "source": str(r.get("source") or "").strip(),
            "source_locator": str(r.get("source_locator") or "").strip(),
            "url": str(r.get("url") or "").strip(),
            "language_of_metadata": lang_meta, "language_of_body": lang_body,
            "version": ver, "is_original": r.get("is_original"),
            "attribution": str(r.get("attribution") or "").strip(),
            "match_terms": m_out, "relevance": rel, "score": r.get("score"),
            "decision": decision, "rationale": str(r.get("rationale") or "").strip(),
            "back_translation": bt, "risk_terms": risk_hits,
            "missing_fields": [str(x) for x in (r.get("missing_fields") or [])],
            "notes": str(r.get("notes") or "").strip(),
        })

    # ---- computed coverage ----
    inc_results = [r for r in result_out if r["decision"] == "include"]
    per_q = {}
    for qid, tq in tt_questions.items():
        targets = [lang_code(x) for x in tq.get("target_languages") or []]
        if not targets:
            targets = [lang_code(tq.get("source_language") or "unknown")]
        langs_with = sorted({r["language_of_body"] for r in inc_results if r["question_id"] == qid})
        missing = [l for l in targets if l not in langs_with]
        per_q[qid] = {"target_languages": targets, "languages_with_included_results": langs_with,
                      "missing_languages": missing}
    computed = {
        "views_total": len(vdoc.get("views", [])),
        "unique_works": len(vm.get("works", [])),
        "duplicate_views": len([v for v in vdoc.get("views", []) if v.get("is_duplicate_declared") or
                                map_version(v.get("version_declared")) == "duplicate"]),
        "results_total": len(result_out),
        "results_included": len(inc_results),
        "included_unique_works": len(included_works),
        "questions": per_q,
    }

    # ---- gaps / coverage / limits ----
    gaps = cand.get("gaps")
    if gaps is None:
        gaps = []
    if not isinstance(gaps, list):
        errors.append("candidates.gaps must be a list")
        gaps = []
    g_out = []
    for i, g in enumerate(gaps):
        if isinstance(g, str):
            g = {"type": "other", "detail": g}
        if not isinstance(g, dict):
            errors.append(f"gaps[{i}] must be an object")
            continue
        gt = str(g.get("type") or g.get("kind") or "").strip()
        if gt not in GAP_TYPES:
            errors.append(f"gaps[{i}]: type must be one of {GAP_TYPES}, got {gt!r}")
        if not str(g.get("detail") or g.get("description") or g.get("note") or "").strip():
            errors.append(f"gaps[{i}]: detail required")
        g_out.append({"type": gt, "question_id": str(g.get("question_id") or ""),
                      "language": lang_code(g.get("language") or ""),
                      "detail": str(g.get("detail") or g.get("description") or g.get("note") or "").strip(),
                      "impact": str(g.get("impact") or "").strip()})

    def has_gap(qid, lang):
        for g in g_out:
            if g["question_id"] and g["question_id"] != qid:
                continue
            if g["language"] and g["language"] != lang:
                continue
            if g["type"] in ("language_gap", "no_result", "missing_translation", "missing_fulltext",
                             "not_imported", "permission", "api_error", "other"):
                if (not g["question_id"] or g["question_id"] == qid) and \
                        (not g["language"] or g["language"] == lang) and lang in (g["detail"].lower() + " " + g["language"]):
                    return True
        return False

    for qid, info in per_q.items():
        for lang in info["missing_languages"]:
            if not has_gap(qid, lang):
                errors.append(f"question {qid}: no included result in target language {lang!r} and no gap "
                              "entry explains it (add {type:'language_gap', question_id, language, detail})")
        qstat = next((q["status"] for q in q_out if q["question_id"] == qid), "")
        if qstat in ("answered", "no_result", "partial"):
            inc_any = any(r["question_id"] == qid and r["decision"] == "include" for r in result_out)
            if not inc_any and not any(g["question_id"] == qid or g["type"] == "no_result" for g in g_out):
                errors.append(f"question {qid}: no included results and no gap entry explaining the empty answer")

    cov = cand.get("coverage")
    coverage_out = {"computed": computed}
    if cov is None:
        warnings.append("candidates.coverage missing — using computed coverage only")
        cov = {}
    if not isinstance(cov, dict):
        errors.append("candidates.coverage must be an object")
        cov = {}
    for k in ("views_total", "unique_works", "duplicate_views"):
        if k in cov and cov[k] != computed[k]:
            errors.append(f"coverage.{k}={cov[k]!r} contradicts computed {computed[k]!r}")
    if "complete" in cov:
        if not isinstance(cov["complete"], bool):
            errors.append("coverage.complete must be a boolean")
        if cov["complete"]:
            for qid, info in per_q.items():
                if info["missing_languages"]:
                    errors.append(f"coverage.complete=true but question {qid} lacks target language(s) "
                                  f"{info['missing_languages']}")
            for q in q_out:
                if q["status"] != "answered":
                    errors.append(f"coverage.complete=true but question {q['question_id']} status={q['status']}")
            # manifest partial hints
            hints = manifest.get("state_hints", [])
            for h in hints:
                leaf = str(h.get("path", "")).lower().split(".")[-1].split("[")[0]
                val = str(h.get("value", "")).strip().lower()
                if leaf in ("partial", "incomplete", "not_imported", "pending") and val not in ("false", "no", "0", "none", ""):
                    errors.append("coverage.complete=true contradicts input state hints indicating partial/incomplete data")
                if leaf in ("import_state", "import_status", "status", "coverage") and any(
                        w in val for w in ("partial", "incomplete", "pending", "not_imported", "missing")):
                    errors.append("coverage.complete=true contradicts input state hints indicating partial/incomplete data")
                    break
    coverage_out.update({k: v for k, v in cov.items() if k != "computed"})

    limits = cand.get("limits")
    if not isinstance(limits, list) or not limits or all(not str(x).strip() for x in limits):
        errors.append("candidates.limits must be a non-empty list (coverage boundary, local snapshot, unresolved items)")
    else:
        blob = " ".join(str(x) for x in limits).lower()
        if not any(w in blob for w in BOUNDARY_WORDS):
            errors.append("limits must state the coverage boundary (e.g. provided corpus/snapshot, no live coverage)")

    validated = {
        "generated_at": S.now_iso(), "case_id": case_id,
        "search_scope": scope if isinstance(scope, dict) else {},
        "questions": q_out, "results": result_out,
        "coverage": coverage_out, "computed_coverage": computed,
        "gaps": g_out, "limits": [str(x) for x in limits] if isinstance(limits, list) else [],
        "notes": str(cand.get("notes") or "").strip(),
        "warnings": warnings,
    }
    ev_doc = {"generated_at": S.now_iso(), "source": "candidates.json match_terms + positions",
              "items": evidence_items,
              "counts": {k: sum(1 for i in evidence_items if i["status"] == k)
                         for k in sorted({i["status"] for i in evidence_items})}}
    S.write_json(work / "candidates.validated.json", validated)
    S.write_json(work / "evidence.json", ev_doc)

    print("QUESTIONS:", len(q_out), {q["question_id"]: q["status"] for q in q_out})
    print("RESULTS:", len(result_out), "| included:", len(inc_results),
          "| included unique works:", len(included_works), "/", len(vm.get("works", [])))
    print("COVERAGE:", {q: {"missing": i["missing_languages"], "langs": i["languages_with_included_results"]}
                        for q, i in per_q.items()})
    print("EVIDENCE:", ev_doc["counts"], "| gaps:", len(g_out))
    for w in warnings:
        print("WARN:", w)
    if errors:
        print("RESULT: FAIL")
        for e in errors[:80]:
            print("ERROR:", e)
        if len(errors) > 80:
            print(f"... {len(errors) - 80} more errors")
        return 1
    print("WROTE:", work / "candidates.validated.json", "|", work / "evidence.json")
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
