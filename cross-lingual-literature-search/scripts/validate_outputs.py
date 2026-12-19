#!/usr/bin/env python3
"""Final gate on /app/output for the cross-lingual retrieval skill."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sourcelib as S  # noqa: E402
import xling_lib as X  # noqa: E402
from validate_results import (VERSIONS, DECISIONS, RELEVANCE, QSTATUS, GAP_TYPES, RISKY_TYPES,
                              map_version, lang_code, BOUNDARY_WORDS, VERSION_MAP)  # noqa: E402

QUOTE_OK = {"verbatim", "verbatim_with_ellipsis", "case_insensitive"}
PROVENANCE = ("provided_glossary", "provided_parallel_text", "dictionary", "agent_knowledge", "mt_service")


def norm_title(t):
    import re
    t = X.strip_accents(str(t or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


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
    case = S.read_json(work / "case.pretty.json", {}) or {}

    files = sorted(p for p in out.rglob("*") if p.is_file())
    check(bool(files), "output directory has files")
    bad_ext = [p.name for p in files if p.suffix.lower() in S.SUBMISSION_BINARY_EXTS]
    check(not bad_ext, f"outputs are text-only (no binary files); found {bad_ext}")

    res = S.read_json(out / "result.json", None)
    check(isinstance(res, dict), "result.json exists and is valid JSON")
    res = res or {}
    check(res.get("case_id") == manifest.get("case_id"),
          f"result.case_id matches input ({res.get('case_id')!r})")
    check(res.get("status") in ("ok", "partial", "failed"), f"result.status valid ({res.get('status')!r})")
    contract = manifest.get("output_contract") or {}
    for field in contract:
        val = res.get(field) if field not in ("case_id", "status") else None
        if val is None:
            val = (res.get("output_files") or {}).get(field)
        check(isinstance(val, str) and val and (out / val).exists(),
              f"contract field {field!r} maps to an existing output file ({val!r})")
        if isinstance(val, str):
            check(".." not in Path(val).parts and not Path(val).is_absolute(),
                  f"contract field {field!r} path is relative and inside outputs")

    # ---- term table ----
    tt = S.read_json(out / "term_table.json", None)
    check(isinstance(tt, dict), "term_table.json exists and is valid JSON")
    tt = tt or {}
    questions = tt.get("questions") or []
    check(bool(questions), "term table has questions")
    concepts = tt.get("concepts") or []
    check(bool(concepts), "term table has concepts")
    term_meta = {}
    for c in concepts:
        for lang, arr in (c.get("translations") or {}).items():
            for t in arr:
                check(t.get("term") and t.get("provenance") in PROVENANCE,
                      f"term {c.get('concept_id')}:{t.get('term')} has valid provenance")
                check(t.get("confidence") in ("high", "medium", "low"),
                      f"term {c.get('concept_id')}:{t.get('term')} has confidence")
                if t.get("provenance") == "mt_service":
                    check(bool(t.get("translation_service")) and bool(t.get("translation_version")),
                          f"term {t.get('term')}: mt_service has service+version")
                if t.get("type") in RISKY_TYPES or t.get("semantic_risk") == "high" or t.get("confidence") == "low":
                    check(bool(str(t.get("back_translation") or "").strip()),
                          f"term {t.get('term')}: risky/low-confidence translation has back_translation")
                term_meta.setdefault((lang_code(lang), t["term"].lower()), []).append(t)
        t = {"term": c.get("source_term", ""), "type": "exact", "provenance": "source_language",
             "confidence": "high", "semantic_risk": "low", "back_translation": "", "is_source": True}
        term_meta.setdefault((lang_code(c.get("source_language")), str(c.get("source_term", "")).lower()), []).append(t)
    for c in concepts:
        for ff in c.get("false_friends") or []:
            check(bool(str(ff.get("why_not") or "").strip()),
                  f"false friend {ff.get('term')!r} explains why it is not a translation")
    case_qs = X.extract_case_questions(case)
    for cq in case_qs:
        matched = any(q.get("question_id") == cq["question_id"] or
                      str(q.get("question", "")).strip().lower() == cq["question"].strip().lower() for q in questions)
        check(matched, f"case question {cq['question_id']} covered in term_table")
    q_by_id = {q["question_id"]: q for q in questions}

    # ---- queries ----
    qdoc = S.read_json(out / "queries.json", None)
    check(isinstance(qdoc, dict), "queries.json exists and is valid JSON")
    qdoc = qdoc or {}
    queries = {q["query_id"]: q for q in (qdoc.get("queries") or [])}
    check(bool(queries), "queries.json has queries")
    for q in qdoc.get("queries") or []:
        check(bool(str(q.get("query") or "").strip()), f"query {q.get('query_id')} non-empty")
        check(bool(str(q.get("provenance") or "").strip()), f"query {q.get('query_id')} has provenance")
        check(q.get("question_id") in q_by_id, f"query {q.get('query_id')} references a known question")
    for q in questions:
        qid = q["question_id"]
        langs = [lang_code(q.get("source_language"))] + [lang_code(x) for x in (q.get("target_languages") or [])]
        for lang in dict.fromkeys(langs):
            check(any(qq.get("question_id") == qid and lang_code(qq.get("language")) == lang
                      for qq in qdoc.get("queries") or []),
                  f"question {qid} has a query in language {lang}")

    # ---- version map ----
    vm = S.read_json(out / "version_map.json", None)
    check(isinstance(vm, dict), "version_map.json exists and is valid JSON")
    vm = vm or {}
    works = vm.get("works") or []
    check(bool(works), "version_map has works")
    seen_views = []
    for w in works:
        vs = w.get("views") or []
        check(len(vs) >= 1, f"work {w.get('work_id')} has views")
        check(w.get("canonical_view") in vs, f"work {w.get('work_id')} canonical view is in its views")
        check(bool(w.get("basis")), f"work {w.get('work_id')} has a grouping basis")
        seen_views.extend(vs)
    check(len(seen_views) == len(set(seen_views)), "each view appears in exactly one work")
    view_work = {v: w["work_id"] for w in works for v in w["views"]}
    check(len(seen_views) == vm.get("counts", {}).get("views", len(seen_views)),
          "every view from views.json is mapped")
    check(isinstance(vm.get("selected_works"), list), "version_map has selected_works")

    # ---- candidates ----
    cd = S.read_json(out / "candidates.json", None)
    check(isinstance(cd, dict), "candidates.json exists and is valid JSON")
    cd = cd or {}
    check(cd.get("case_id") == manifest.get("case_id"), "candidates.case_id matches input")
    scope = cd.get("search_scope") or {}
    check(isinstance(scope, dict) and bool(scope), "search_scope non-empty")
    results = cd.get("results") or []
    cq = cd.get("questions") or []
    check(bool(cq), "candidates has questions")
    for q in cq:
        qid = q.get("question_id")
        check(q.get("status") in QSTATUS, f"question {qid} status valid ({q.get('status')!r})")
        check(len(str(q.get("interpretation") or "").strip()) >= 6, f"question {qid} has interpretation")
        check(bool(q.get("query_ids")), f"question {qid} lists query ids")
        for x in q.get("query_ids") or []:
            check(x in queries, f"question {qid} query {x} exists")
        for rid in q.get("result_ids") or []:
            check(any(r.get("result_id") == rid for r in results), f"question {qid} result {rid} exists")
    check({q["question_id"] for q in cq} == set(q_by_id), "candidate questions match term-table questions")

    eval_of = {}
    for r in results:
        rid = r.get("result_id")
        eval_of[rid] = r
        check(r.get("question_id") in q_by_id, f"result {rid}: known question")
        check(r.get("view_id") in view_work, f"result {rid}: view is mapped in version_map")
        check(r.get("work_id") == view_work.get(r.get("view_id")), f"result {rid}: work_id matches version_map")
        check(r.get("decision") in DECISIONS, f"result {rid}: decision valid")
        rel = r.get("relevance")
        check((isinstance(rel, (int, float)) and 0 <= rel <= 1) or rel in RELEVANCE,
              f"result {rid}: relevance valid")
        check(len(str(r.get("rationale") or "").strip()) >= 8, f"result {rid}: rationale present")
        check(r.get("version") in VERSIONS, f"result {rid}: version valid ({r.get('version')!r})")
        for key in ("title", "language_of_body", "language_of_metadata", "source", "source_locator", "attribution"):
            check(bool(str(r.get(key) or "").strip()), f"result {rid}: {key} non-empty")
        # duplicate/abstract/translation declarations must be reflected
        vmeta = None
        # look up view declared labels from work views.json if available
        vdoc = S.read_json(work / "views.json", {}) or {}
        vmeta = next((v for v in vdoc.get("views", []) if v["view_id"] == r.get("view_id")), None)
        if vmeta:
            vv = map_version(vmeta.get("version_declared"))
            if vv in VERSIONS and r.get("version") != vv:
                allowed = (vv == "translation" and r.get("version") in ("abstract_only", "duplicate")) or \
                          (vv == "abstract_only" and r.get("version") == "duplicate")
                check(allowed, f"result {rid}: version {r.get('version')!r} != declared {vv!r}")
            if vmeta.get("is_duplicate_declared") or vv == "duplicate":
                check(r.get("version") == "duplicate" and r.get("decision") == "exclude",
                      f"result {rid}: explicit duplicate must be version=duplicate + decision=exclude")
        # identifiers exist in input
        hay = "\n".join([(work / "case.pretty.json").read_text(encoding="utf-8", errors="replace")
                         if (work / "case.pretty.json").exists() else ""] +
                        [d.get("text", "") for d in idx.get("documents", [])]).lower()
        for key in ("doi", "pmid", "arxiv"):
            val = str(r.get(key) or "").strip()
            if val:
                nval = X.normalize_doi(val) if key == "doi" else val.lower()
                check(nval in hay, f"result {rid}: {key} {val!r} occurs in the inputs")
        # match terms + evidence resolution
        mts = r.get("match_terms") or []
        if r.get("decision") == "include":
            check(bool(mts), f"result {rid}: included result has matched-term evidence")
        for m in mts:
            doc_id = next((v.get("doc_id") for v in (vdoc.get("views") or []) if v["view_id"] == r.get("view_id")), None)
            doc = docs.get(doc_id or "")
            check(doc is not None, f"result {rid}: matched quote has an indexed document ({doc_id})")
            if doc is not None:
                loc = S.locate_quote(doc, m.get("quote", ""), allow_ellipsis=True)
                check(loc.get("status") in QUOTE_OK,
                      f"result {rid}: match quote re-resolves in source (status={loc.get('status')})")
        # risky terms require back-translation
        risk = r.get("risk_terms") or []
        bt = r.get("back_translation") or {}
        if r.get("decision") == "include" and risk:
            check(bool(bt.get("performed")), f"result {rid}: risky term hit has performed back-translation")
            check(bt.get("verdict") in ("same_meaning", "different_meaning"),
                  f"result {rid}: back-translation verdict recorded")
            check(bool(str(bt.get("back_translation") or "").strip()) and bool(str(bt.get("note") or "").strip()),
                  f"result {rid}: back-translation text+note present")
            check(bt.get("verdict") != "different_meaning", f"result {rid}: different_meaning not included")
        if bt.get("verdict") == "different_meaning":
            check(r.get("decision") != "include", f"result {rid}: different_meaning not included")

    # question result consistency
    included_by_q = {}
    for r in results:
        if r.get("decision") == "include":
            included_by_q.setdefault(r.get("question_id"), []).append(r)
    for q in cq:
        qid = q["question_id"]
        inc = included_by_q.get(qid, [])
        if q.get("status") == "answered":
            check(bool(inc), f"question {qid}: answered has included results")
        if q.get("status") == "no_result":
            check(not inc, f"question {qid}: no_result has no included results")

    # coverage / gaps consistency
    tt_q = {q["question_id"]: q for q in questions}
    gaps = cd.get("gaps") or []
    for g in gaps:
        check(g.get("type") in GAP_TYPES, f"gap type valid ({g.get('type')!r})")
        check(bool(str(g.get("detail") or "").strip()), "gap has detail")

    def has_gap(qid, lang):
        for g in gaps:
            if g.get("question_id") and g["question_id"] != qid:
                continue
            if g.get("language") and lang_code(g["language"]) != lang:
                continue
            if (not g.get("question_id") or g["question_id"] == qid) and \
                    (not g.get("language") or lang_code(g["language"]) == lang) and \
                    lang in (str(g.get("detail", "")).lower() + " " + lang_code(g.get("language"))):
                return True
        return False

    for qid, tq in tt_q.items():
        targets = [lang_code(x) for x in (tq.get("target_languages") or [])] or [lang_code(tq.get("source_language"))]
        inc = included_by_q.get(qid, [])
        langs_with = {lang_code(r.get("language_of_body")) for r in inc}
        for lang in targets:
            if lang not in langs_with:
                check(has_gap(qid, lang),
                      f"question {qid}: missing target language {lang} explained by a gap entry")
        if not inc:
            check(any(g.get("question_id") == qid or g.get("type") == "no_result" for g in gaps),
                  f"question {qid}: empty answer explained by a gap entry")

    comp = cd.get("computed_coverage") or {}
    check(comp.get("unique_works") == len(works), "computed unique_works equals version_map works")
    check(comp.get("views_total") == len(seen_views), "computed views_total equals mapped views")
    cov = cd.get("coverage") or {}
    if cov.get("complete") is True:
        for qid, tq in tt_q.items():
            targets = [lang_code(x) for x in (tq.get("target_languages") or [])] or [lang_code(tq.get("source_language"))]
            langs_with = {lang_code(r.get("language_of_body")) for r in included_by_q.get(qid, [])}
            check(all(l in langs_with for l in targets),
                  f"coverage.complete=true but question {qid} lacks a target language")
        check(all(q.get("status") == "answered" for q in cq),
              "coverage.complete=true but some question is not answered")
    lims = cd.get("limits") or []
    check(bool(lims), "limits non-empty")
    if lims:
        blob = " ".join(str(x) for x in lims).lower()
        check(any(w in blob for w in BOUNDARY_WORDS),
              "limits state the coverage boundary (provided corpus/snapshot, no live coverage)")

    # ---- backtranslation_checks.json ----
    bts = S.read_json(out / "backtranslation_checks.json", None)
    check(isinstance(bts, dict), "backtranslation_checks.json exists and is valid JSON")
    bts = bts or {}
    check(isinstance(bts.get("items"), list), "backtranslation_checks has items")
    for b in bts.get("items", []):
        if b.get("decision") == "include" and b.get("risk_terms"):
            check(b.get("performed") and b.get("verdict") in ("same_meaning", "different_meaning"),
                  f"backtranslation check for {b.get('result_id')} recorded")
            check(b.get("verdict") != "different_meaning", f"different_meaning not included ({b.get('result_id')})")

    # ---- evidence.json ----
    ev = S.read_json(out / "evidence.json", None)
    check(isinstance(ev, dict), "evidence.json exists and is valid JSON")
    ev = ev or {}
    ev_ids = set()
    for it in ev.get("items", []):
        ev_ids.add(it.get("evidence_id"))
        check(it.get("status") in QUOTE_OK, f"evidence {it.get('evidence_id')} resolved verbatim")
        doc = docs.get(it.get("doc_id"))
        if doc is not None:
            loc = S.locate_quote(doc, it.get("quote", ""), allow_ellipsis=True)
            check(loc.get("status") in QUOTE_OK, f"evidence {it.get('evidence_id')}: re-resolves in source")
    for r in results:
        for m in r.get("match_terms") or []:
            check(m.get("evidence_id") in ev_ids, f"result {r.get('result_id')}: evidence {m.get('evidence_id')} registered")

    # ---- report ----
    rep = out / "search_report.md"
    check(rep.exists(), "search_report.md exists")
    text = rep.read_text(encoding="utf-8", errors="replace") if rep.exists() else ""
    if manifest.get("case_id"):
        check(manifest["case_id"] in text, "report mentions case_id")
    for heading in ("研究问题与答案摘要", "术语表", "逐语言查询式", "语种、版本与去重归并", "候选结果",
                    "回译", "缺口、覆盖与限制", "方法"):
        check(heading in text, f"report has section {heading}")
    for q in cq:
        check(q.get("question_id", "") in text, f"report mentions question {q.get('question_id')}")
    for r in results:
        if r.get("decision") == "include":
            check(r.get("result_id", "") in text, f"report mentions included result {r.get('result_id')}")

    passed = sum(1 for c in checks if c)
    for e in errors:
        print("FAIL:", e)
    print(f"CHECKS: {passed}/{len(checks)} passed")
    print("RESULT:", "PASS" if not errors else "FAIL")
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
