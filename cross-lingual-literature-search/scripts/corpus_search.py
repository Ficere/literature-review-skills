#!/usr/bin/env python3
"""Search the indexed input views with the glossary-derived queries.

Offline and local only: this searches the provided corpus/views, never the live web.
Writes work/search_hits.json (hits with matched terms, quotes and locators + known-item hints).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sourcelib as S  # noqa: E402
import xling_lib as X  # noqa: E402


def norm_title_tokens(t):
    return {x for x in X.tokens(t) if len(x) > 2}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--top", type=int, default=10)
    a = ap.parse_args()
    work = Path(a.work)
    qdoc = S.read_json(work / "queries.json", None)
    vdoc = S.read_json(work / "views.json", None)
    idx = S.read_json(work / "source_index.json", {}) or {}
    if qdoc is None or vdoc is None:
        print("RESULT: FAIL — work/queries.json or work/views.json missing; run build_queries.py / build_views.py first")
        return 1
    views = vdoc.get("views", [])
    doc_text = {d["id"]: d.get("text") or "" for d in idx.get("documents", [])}
    vm = S.read_json(work / "version_map.json", {}) or {}
    view_work = {}
    for w in vm.get("works", []):
        for v in w["views"]:
            view_work[v] = w["work_id"]

    def view_text(v):
        return doc_text.get(v.get("doc_id") or "", "") or v.get("title", "")

    def view_lang(v):
        return (v.get("body_language_declared") or
                (v.get("body_language_inferred") or {}).get("lang") or "unknown")

    queries = qdoc.get("queries", [])
    hits = []
    known_item = []
    for q in queries:
        qhits = []
        terms = q.get("terms", [])
        hints = q.get("known_item_hints") or {}
        for v in views:
            text = view_text(v)
            title = v.get("title", "")
            matched = []
            title_hits = 0
            for term in terms:
                fr = X.find_phrase(text, term)
                if not fr.get("found"):
                    continue
                # determine where the quote lives
                in_title = X.find_phrase(title, term).get("found", False)
                where = "title" if in_title else ("abstract" if "abstract" in text.lower()[:3000] and
                                                   fr.get("char_start", 10**9) < 3000 else "body")
                matched.append({"term": term, "quote": fr["quote"], "char_start": fr["char_start"],
                                "char_end": fr["char_end"], "where": where})
                if in_title:
                    title_hits += 1
            if not matched:
                continue
            lang_bonus = 0.15 if view_lang(v) == q["language"] else 0.0
            ver_bonus = 0.05 if (v.get("version_declared") or "").lower().startswith("original") else 0.0
            score = (title_hits * 3 + (len(matched) - title_hits)) / max(1, len(terms)) + lang_bonus + ver_bonus
            # known-item hints
            ki = 0.0
            doi = X.normalize_doi(v.get("doi"))
            if hints.get("doi") and doi and doi == X.normalize_doi(hints["doi"]):
                ki = max(ki, 1.0)
            if hints.get("title"):
                a_, b_ = norm_title_tokens(hints["title"]), norm_title_tokens(title)
                if a_ and b_:
                    j = len(a_ & b_) / len(a_ | b_)
                    ki = max(ki, round(j, 3))
            if hints.get("authors"):
                first = str(hints["authors"]).split(",")[0].strip().split()[0].lower()
                if first and first in (v.get("authors") or "").lower():
                    ki = max(ki, 0.5)
            if hints.get("year") and str(hints["year"]) == str(v.get("year") or ""):
                ki = max(ki, 0.25)
            qhits.append({"query_id": q["query_id"], "question_id": q["question_id"],
                          "language": q["language"], "view_id": v["view_id"],
                          "doc_id": v.get("doc_id") or "", "work_id": view_work.get(v["view_id"], ""),
                          "title": title, "score": round(score, 4),
                          "matched_terms": matched, "title_hits": title_hits,
                          "terms_total": len(terms), "language_match": view_lang(v) == q["language"],
                          "view_language": view_lang(v),
                          "version_declared": v.get("version_declared", ""),
                          "known_item_score": round(ki, 3)})
        qhits.sort(key=lambda h: (-h["score"], -h["known_item_score"]))
        for rank, h in enumerate(qhits[:a.top], 1):
            h["rank"] = rank
        hits.extend(qhits[:a.top])
        if qhits:
            best = qhits[0]
            print(f"{q['query_id']} [{q['language']}]: {len(qhits)} hit views; top={best['view_id']} "
                  f"score={best['score']} terms={[m['term'] for m in best['matched_terms']][:4]}")
        else:
            print(f"{q['query_id']} [{q['language']}]: NO hits in the indexed corpus")
        if hints:
            matches = sorted([h for h in qhits if h["known_item_score"] > 0],
                             key=lambda h: -h["known_item_score"])
            known_item.append({"question_id": q["question_id"], "hints": hints,
                               "matched_views": [{"view_id": h["view_id"],
                                                  "known_item_score": h["known_item_score"],
                                                  "doi": next((v.get("doi") for v in views if v["view_id"] == h["view_id"]), "")}
                                                 for h in matches[:5]]})
    out = {"generated_at": S.now_iso(), "queries": [{"query_id": q["query_id"], "question_id": q["question_id"],
                                                     "language": q["language"], "query": q["query"]} for q in queries],
           "views_searched": len(views), "hits": hits, "known_item": known_item,
           "note": "Local search over the provided views only; no live/remote coverage is claimed. "
                   "Hit scores are heuristic retrieval signals, NOT relevance verdicts — the agent must "
                   "verify language, version, attribution and matched terms before including a result."}
    S.write_json(work / "search_hits.json", out)
    print("HITS:", len(hits), "| queries:", len(queries), "| views:", len(views))
    print("WROTE:", work / "search_hits.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
