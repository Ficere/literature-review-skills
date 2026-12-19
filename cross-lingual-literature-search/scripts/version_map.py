#!/usr/bin/env python3
"""Deterministic version/dedupe mapping: group bibliographic views into works.

Grouping evidence (never fuzzy across languages without an explicit field):
  * identical normalised DOI
  * explicit duplicate_of / translation_of / version_of links (view id or DOI)
  * identical normalised title within the same language (duplicate record)
  * identical text hash (same language)
Writes work/version_map.json.
"""
from __future__ import annotations

import argparse
import itertools
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sourcelib as S  # noqa: E402
import xling_lib as X  # noqa: E402


def norm_title(t: str) -> str:
    t = X.strip_accents(str(t or "").lower())
    t = re.sub(r"[^a-z0-9]+", " ", t).strip()
    return t


class UF:
    def __init__(self, ids):
        self.p = {i: i for i in ids}
        self.why = {i: [] for i in ids}

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b, reason):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            if reason not in self.why[ra]:
                self.why[ra].append(reason)
            return
        self.p[rb] = ra
        self.why[ra].extend([r for r in self.why[rb] if r not in self.why[ra]])
        self.why[ra].append(reason)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    a = ap.parse_args()
    work = Path(a.work)
    views_doc = S.read_json(work / "views.json", None)
    if views_doc is None:
        print("RESULT: FAIL — work/views.json missing; run build_views.py first")
        return 1
    views = views_doc.get("views", [])
    idx = S.read_json(work / "source_index.json", {}) or {}
    doc_text = {d["id"]: d.get("text") or "" for d in idx.get("documents", [])}
    by_id = {v["view_id"]: v for v in views}
    uf = UF([v["view_id"] for v in views])

    def declared_lang(v):
        return (v.get("body_language_declared") or "").lower()

    # 1) same DOI
    doi_groups = {}
    for v in views:
        nd = X.normalize_doi(v.get("doi"))
        if nd:
            doi_groups.setdefault(nd, []).append(v["view_id"])
    for nd, ids in doi_groups.items():
        for other in ids[1:]:
            uf.union(ids[0], other, f"same DOI {nd}")

    # 2) explicit links
    def resolve_ref(ref):
        ref = str(ref or "").strip()
        if not ref:
            return []
        if ref in by_id:
            return [ref]
        low = ref.lower()
        for vid in by_id:
            if vid.lower() == low:
                return [vid]
        nd = X.normalize_doi(ref)
        if nd and nd in doi_groups:
            return doi_groups[nd]
        return []

    for v in views:
        for field in ("duplicate_of", "translation_of", "version_of"):
            targets = resolve_ref(v.get(field))
            for t in targets:
                if t != v["view_id"]:
                    uf.union(v["view_id"], t, f"explicit {field}: {v[field]}")
        if v.get("is_duplicate_declared") and not v.get("duplicate_of"):
            # explicit flag without a target: mark as duplicate candidate, link by title/DOI below
            pass

    # 3) identical normalised title within same language
    title_groups = {}
    for v in views:
        nt = norm_title(v.get("title"))
        lang = declared_lang(v) or (v.get("title_language_inferred") or {}).get("lang", "")
        if len(nt) >= 12 and lang not in ("", "unknown"):
            title_groups.setdefault((nt, lang), []).append(v["view_id"])
    for key, ids in title_groups.items():
        for other in ids[1:]:
            uf.union(ids[0], other, f"same normalised title+language ({key[1]})")

    # 4) identical text hash (same language)
    hash_groups = {}
    for v in views:
        t = doc_text.get(v.get("doc_id") or "", "")
        if len(t.strip()) >= 200:
            lang = declared_lang(v) or (v.get("body_language_inferred") or {}).get("lang", "")
            hash_groups.setdefault((S.sha256_text(t), lang), []).append(v["view_id"])
    for key, ids in hash_groups.items():
        for other in ids[1:]:
            uf.union(ids[0], other, "identical indexed text hash (same language)")

    # collect groups in view order
    groups = {}
    order = []
    for v in views:
        r = uf.find(v["view_id"])
        if r not in groups:
            groups[r] = []
            order.append(r)
        groups[r].append(v["view_id"])

    def canonical_score(vid):
        v = by_id[vid]
        ver = (v.get("version_declared") or "").lower()
        score = 0
        if ver.startswith("original"):
            score += 3
        elif ver.startswith("translation"):
            score += 2
        elif ver.startswith("published") or ver.startswith("accepted"):
            score += 2
        elif ver.startswith("preprint"):
            score += 1
        if v.get("abstract_only_declared"):
            score -= 2
        if v.get("is_duplicate_declared"):
            score -= 3
        if (v.get("text_chars") or 0) > 800:
            score += 2
        elif (v.get("text_chars") or 0) > 200:
            score += 1
        if ver == "duplicate":
            score -= 3
        return score

    works = []
    for wi, r in enumerate(order, 1):
        ids = groups[r]
        canon = sorted(ids, key=lambda x: (-canonical_score(x), ids.index(x)))[0]
        basis = list(dict.fromkeys(uf.why[r]))
        explicit = any(b.startswith("explicit") or b.startswith("same DOI") or
                       b.startswith("identical indexed text") for b in basis)
        title_only = any(b.startswith("same normalised title") for b in basis)
        conf = "high" if explicit else ("medium" if title_only else "low")
        langs = sorted({(by_id[i].get("body_language_declared") or
                         (by_id[i].get("body_language_inferred") or {}).get("lang", "unknown")) for i in ids})
        vers = sorted({(by_id[i].get("version_declared") or "unknown") for i in ids})
        works.append({
            "work_id": f"W{wi}", "views": ids, "canonical_view": canon,
            "basis": basis or ["singleton (no linking evidence found)"], "confidence": conf,
            "languages": langs, "versions": vers,
            "titles": {i: by_id[i].get("title", "") for i in ids},
            "dois": {i: by_id[i].get("doi", "") for i in ids},
        })
    # possible links across works: shared title tokens with different language & no link evidence
    possible = []
    for w1, w2 in itertools.combinations(works, 2):
        toks = {}
        for w in (w1, w2):
            t = norm_title(w["titles"].get(w["canonical_view"], ""))
            toks[w["work_id"]] = set(x for x in t.split() if len(x) > 3)
        a, b = toks[w1["work_id"]], toks[w2["work_id"]]
        if len(a) >= 4 and len(b) >= 4:
            j = len(a & b) / len(a | b)
            if j >= 0.45:
                possible.append({"works": [w1["work_id"], w2["work_id"]], "title_jaccard": round(j, 3),
                                 "note": "cross-language/untagged title similarity only — NOT linked automatically; "
                                         "check for translation/duplicate evidence before merging"})
        if len(possible) >= 10:
            break

    dup_views = [v["view_id"] for v in views if v.get("is_duplicate_declared") or
                 (v.get("version_declared") or "").lower() == "duplicate"]
    out = {
        "generated_at": S.now_iso(),
        "counts": {"views": len(views), "works": len(works),
                   "multi_view_works": sum(1 for w in works if len(w["views"]) > 1),
                   "duplicate_views": len(dup_views), "unique_works": len(works),
                   "views_in_multi_view_works": sum(len(w["views"]) for w in works if len(w["views"]) > 1)},
        "works": works, "possible_links": possible,
        "counting_rule": "works are counted once (unique works = len(works)); views of the same work "
                         "(original/translation/abstract-only/duplicate) are not counted as separate works",
    }
    S.write_json(work / "version_map.json", out)
    print("VIEWS:", len(views), "-> UNIQUE_WORKS:", len(works),
          "| multi-view works:", out["counts"]["multi_view_works"],
          "| duplicate views:", len(dup_views))
    for w in works:
        print(f"  {w['work_id']}: views={w['views']} canonical={w['canonical_view']} "
              f"langs={w['languages']} versions={w['versions']} conf={w['confidence']} basis={w['basis'][:2]}")
    if possible:
        print("POSSIBLE_LINKS (not merged):", len(possible))
    print("WROTE:", work / "version_map.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
