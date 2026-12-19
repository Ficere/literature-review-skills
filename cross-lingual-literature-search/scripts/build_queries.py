#!/usr/bin/env python3
"""Validate work/term_table.json and derive per-language queries (glossary-driven).

Writes work/term_table.validated.json + work/queries.json.
No live machine translation is performed or claimed: every translated term must carry
its provenance (provided glossary / parallel text / dictionary / agent knowledge /
mt_service + service+version), confidence and — where semantically risky — a
back-translation. False friends are recorded and excluded from queries.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sourcelib as S  # noqa: E402
import xling_lib as X  # noqa: E402

TYPES = ("exact", "near_synonym", "abbreviation", "transliteration", "broader", "narrower",
         "literal", "other")
PROVENANCE = ("provided_glossary", "provided_parallel_text", "dictionary", "agent_knowledge", "mt_service")
CONFIDENCE = ("high", "medium", "low")
RISKY_TYPES = ("literal", "broader", "narrower")


def quote_term(t: str) -> str:
    t = t.strip()
    if not t:
        return t
    if (" " in t or "-" in t) and t[0] not in "\"‘“":
        return f'"{t}"'
    return t


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    a = ap.parse_args()
    work = Path(a.work)
    tt = S.read_json(work / "term_table.json", None)
    case = S.read_json(work / "case.pretty.json", {}) or {}
    manifest = S.read_json(work / "input_manifest.json", {}) or {}
    errors, warnings = [], []
    if tt is None:
        print("RESULT: FAIL")
        print("ERROR: work/term_table.json not found — write it first (see templates/term_table.template.json)")
        return 1
    if not isinstance(tt, dict):
        print("RESULT: FAIL\nERROR: term_table.json must be an object")
        return 1
    case_questions = X.extract_case_questions(case)
    case_by_id = {q["question_id"]: q for q in case_questions}
    raw_qs = tt.get("questions")
    if not isinstance(raw_qs, list) or not raw_qs:
        errors.append("term_table.questions must be a non-empty list (question_id/question/source_language/target_languages)")
        raw_qs = []
    questions = []
    seen_q = set()
    for i, q in enumerate(raw_qs):
        if not isinstance(q, dict):
            errors.append(f"questions[{i}] must be an object")
            continue
        qid = str(q.get("question_id") or q.get("id") or f"Q{i + 1}")
        if qid in seen_q:
            errors.append(f"duplicate question_id {qid}")
        seen_q.add(qid)
        text = str(q.get("question") or q.get("text") or "").strip()
        src = str(q.get("source_language") or q.get("source_lang") or "").strip().lower()
        targets = q.get("target_languages") or q.get("target_langs") or []
        if isinstance(targets, str):
            targets = [x.strip().lower() for x in targets.split(",") if x.strip()]
        targets = [str(x).strip().lower() for x in targets if str(x).strip()]
        hints = q.get("known_item_hints") or q.get("known_item") or {}
        # fill from case question if identifiable
        match = case_by_id.get(qid)
        if match is None and case_questions:
            for cq in case_questions:
                if text and (cq["question"].strip().lower() == text.lower() or
                             (len(text) >= 15 and text.lower() in cq["question"].lower())):
                    match = cq
                    break
        if match:
            if not text:
                text = match["question"]
            if not src and match.get("source_language"):
                src = match["source_language"]
            if not targets and match.get("target_languages"):
                targets = list(match["target_languages"])
            if not hints and match.get("known_item_hints"):
                hints = match["known_item_hints"]
        if len(text) < 8:
            errors.append(f"question {qid}: question text required (>=8 chars)")
        if not src:
            errors.append(f"question {qid}: source_language required (ISO code, e.g. pt/en)")
        if not targets:
            errors.append(f"question {qid}: target_languages required (list of ISO codes)")
        if targets and all(t == src for t in targets):
            warnings.append(f"question {qid}: target_languages equals source_language; a cross-language target is recommended")
        questions.append({"question_id": qid, "question": text, "source_language": src,
                          "target_languages": targets, "known_item_hints": hints,
                          "schema_path": q.get("schema_path") or (match or {}).get("schema_path", ""),
                          "interpretation": str(q.get("interpretation") or "").strip()})
    for cq in case_questions:
        matched = any(q["question_id"] == cq["question_id"] or
                      (q["question"].strip().lower() == cq["question"].strip().lower()) for q in questions)
        if not matched:
            errors.append(f"case research question not covered in term_table.questions: "
                          f"{cq['question_id']} {cq['question'][:80]!r}")

    concepts = tt.get("concepts")
    if not isinstance(concepts, list) or not concepts:
        errors.append("term_table.concepts must be a non-empty list")
        concepts = []
    concepts_out = []
    seen_c = set()
    for i, c in enumerate(concepts):
        if not isinstance(c, dict):
            errors.append(f"concepts[{i}] must be an object")
            continue
        cid = str(c.get("concept_id") or c.get("id") or f"C{i + 1}")
        if cid in seen_c:
            errors.append(f"duplicate concept_id {cid}")
        seen_c.add(cid)
        src_term = str(c.get("source_term") or c.get("term") or "").strip()
        src_lang = str(c.get("source_language") or c.get("lang") or "").strip().lower()
        if not src_term:
            errors.append(f"concept {cid}: source_term required")
        if not src_lang:
            errors.append(f"concept {cid}: source_language required")
        aliases = [str(x).strip() for x in (c.get("aliases") or []) if str(x).strip()]
        translations_raw = c.get("translations") or {}
        if not isinstance(translations_raw, dict):
            errors.append(f"concept {cid}: translations must be an object {lang: [term objects]}")
            translations_raw = {}
        translations = {}
        for lang, arr in translations_raw.items():
            lang = str(lang).strip().lower()
            if isinstance(arr, str):
                arr = [{"term": arr}]
            if not isinstance(arr, list):
                errors.append(f"concept {cid}: translations[{lang}] must be a list")
                continue
            norm = []
            for j, t in enumerate(arr):
                if isinstance(t, str):
                    t = {"term": t}
                if not isinstance(t, dict):
                    errors.append(f"concept {cid}: translations[{lang}][{j}] must be an object")
                    continue
                term = str(t.get("term") or "").strip()
                if not term:
                    errors.append(f"concept {cid}: translations[{lang}][{j}] missing term")
                    continue
                typ = str(t.get("type") or "exact").strip()
                if typ not in TYPES:
                    errors.append(f"concept {cid}: translation {term!r} type {typ!r} not in {TYPES}")
                prov = str(t.get("provenance") or "").strip()
                if prov not in PROVENANCE:
                    errors.append(f"concept {cid}: translation {term!r} provenance must be one of {PROVENANCE}")
                conf = str(t.get("confidence") or "").strip()
                if conf not in CONFIDENCE:
                    errors.append(f"concept {cid}: translation {term!r} confidence must be one of {CONFIDENCE}")
                bt = str(t.get("back_translation") or "").strip()
                risk = str(t.get("semantic_risk") or "").strip().lower()
                service = str(t.get("translation_service") or "").strip()
                version = str(t.get("translation_version") or t.get("service_version") or "").strip()
                if prov == "mt_service":
                    if not service or not version:
                        errors.append(f"concept {cid}: translation {term!r} uses mt_service and must record "
                                      "translation_service + translation_version")
                if typ in RISKY_TYPES or risk == "high" or conf == "low":
                    if not bt or bt.lower() in ("n/a", "na", "none", "-"):
                        errors.append(f"concept {cid}: translation {term!r} (type={typ}, confidence={conf}, "
                                      "semantic_risk=" + (risk or "n/a") + ") requires a concrete back_translation")
                norm.append({"term": term, "type": typ, "provenance": prov, "confidence": conf,
                             "back_translation": bt, "semantic_risk": risk or "low",
                             "translation_service": service, "translation_version": version,
                             "note": str(t.get("note") or t.get("source_note") or "").strip()})
            translations[lang] = norm
        false_friends = []
        for j, ff in enumerate(c.get("false_friends") or []):
            if isinstance(ff, str):
                ff = {"term": ff, "why_not": "false friend"}
            if not isinstance(ff, dict) or not str(ff.get("term") or "").strip():
                errors.append(f"concept {cid}: false_friends[{j}] needs term")
                continue
            if not str(ff.get("why_not") or ff.get("reason") or "").strip():
                errors.append(f"concept {cid}: false friend {ff.get('term')!r} needs why_not (why it is not a translation)")
            false_friends.append({"term": str(ff.get("term")).strip(),
                                  "language": str(ff.get("language") or ff.get("lang") or "").strip().lower(),
                                  "why_not": str(ff.get("why_not") or ff.get("reason") or "").strip()})
        concepts_out.append({"concept_id": cid, "source_term": src_term, "source_language": src_lang,
                             "aliases": aliases, "translations": translations,
                             "false_friends": false_friends,
                             "note": str(c.get("note") or "").strip()})

    gaps = []
    raw_gaps = tt.get("gaps") or []
    if not isinstance(raw_gaps, list):
        errors.append("term_table.gaps must be a list")
        raw_gaps = []
    for i, g in enumerate(raw_gaps):
        if not isinstance(g, dict):
            errors.append(f"gaps[{i}] must be an object")
            continue
        if not str(g.get("language") or "").strip() or not str(g.get("reason") or "").strip():
            errors.append(f"gaps[{i}] needs language + reason")
            continue
        gaps.append({"question_id": str(g.get("question_id") or ""), "language": str(g.get("language")).strip().lower(),
                     "concept_id": str(g.get("concept_id") or ""), "reason": str(g.get("reason")).strip()})
    gap_langs = {(g["question_id"], g["language"]) for g in gaps if g["concept_id"] == ""}

    # ---- query generation ----
    queries = []
    missing = []
    for q in questions:
        qid = q["question_id"]
        src = q["source_language"]
        langs = [src] + [t for t in q["target_languages"] if t != src]
        for lang in langs:
            terms = []
            for c in concepts_out:
                pool = []
                if lang == c["source_language"]:
                    pool.append(c["source_term"])
                    pool.extend(c["aliases"])
                pool.extend(t["term"] for t in c["translations"].get(lang, []))
                for t in pool:
                    if t and t not in terms:
                        terms.append(t)
            if not terms:
                if (qid, lang) in gap_langs or any(g["language"] == lang for g in gaps):
                    missing.append({"question_id": qid, "language": lang, "reason": "declared gap"})
                else:
                    errors.append(f"question {qid}: no term-table terms available for target language {lang!r} "
                                  "(add translations or declare a gap {question_id, language, reason})")
                continue
            ff = []
            for c in concepts_out:
                for f in c["false_friends"]:
                    if not f["language"] or f["language"] == lang:
                        if f["term"] not in ff:
                            ff.append(f["term"])
            parts = []
            for t in terms:
                qt = quote_term(t)
                if qt not in parts:
                    parts.append(qt)
            query = " OR ".join(parts)
            names = {"pt": "Portuguese", "en": "English", "es": "Spanish", "fr": "French",
                     "de": "German", "it": "Italian", "nl": "Dutch", "zh": "Chinese", "ja": "Japanese",
                     "ko": "Korean", "ru": "Russian"}
            queries.append({
                "query_id": f"{qid}-{lang}", "question_id": qid, "language": lang,
                "language_name": names.get(lang, lang),
                "query": query, "terms": terms, "excluded_false_friends": ff,
                "source_language": src,
                "provenance": "glossary-derived from term_table.json (no live machine translation; "
                              "per-term provenance/confidence/back-translation recorded)",
                "strategy": "OR-expanded terminology query; false friends excluded; version/language "
                            "labels checked after retrieval",
                "known_item_hints": q.get("known_item_hints") or {},
            })
    if not queries:
        errors.append("no queries could be generated (check term_table translations)")

    validated = {"generated_at": S.now_iso(), "case_id": manifest.get("case_id") or tt.get("case_id") or "",
                 "questions": questions, "concepts": concepts_out, "gaps": gaps,
                 "notes": str(tt.get("notes") or "").strip()}
    qdoc = {"generated_at": S.now_iso(), "case_id": validated["case_id"],
            "questions": questions, "queries": queries, "missing_language_queries": missing,
            "gaps": gaps,
            "note": "Queries are derived from the validated term table. They are not live searches; "
                    "the corpus_search.py step searches only the indexed input views."}
    S.write_json(work / "term_table.validated.json", validated)
    S.write_json(work / "queries.json", qdoc)
    print("QUESTIONS:", len(questions), [q["question_id"] for q in questions])
    print("CONCEPTS:", len(concepts_out), "| translations per lang:",
          {lang: sum(1 for c in concepts_out if c["translations"].get(lang)) for lang in
           sorted({l for c in concepts_out for l in c["translations"]})})
    print("QUERIES:", len(queries))
    for qq in queries:
        print(f"  {qq['query_id']} [{qq['language']}]: {qq['query'][:150]}")
    if gaps:
        print("GAPS:", gaps)
    for w in warnings:
        print("WARN:", w)
    if errors:
        print("RESULT: FAIL")
        for e in errors[:60]:
            print("ERROR:", e)
        return 1
    print("WROTE:", work / "term_table.validated.json", "|", work / "queries.json")
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
