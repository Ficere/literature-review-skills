#!/usr/bin/env python3
"""Join harvested records with indexed documents into `views` (one bibliographic view
= one record: original, translation, abstract-only, duplicate ...) and infer languages.

Writes work/views.json. Language inference is a heuristic hint; declared fields win.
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

VERSION_CUES = [
    ("translation", r"\b(translat(?:ed|ion)|tradu(?:ção|zido|zida)|versão traduzida|übersetz|traduc)\b"),
    ("abstract_only", r"\b(abstract only|only the abstract|resumo apenas|apenas o resumo|abstract-only)\b"),
    ("duplicate", r"\b(duplicate copy|duplicate record|cópia duplicada|duplicado)\b"),
    ("preprint", r"\b(preprint|pre-print|posted on|medrxiv|biorxiv|arxiv)\b"),
    ("translation", r"\b(translated by|translation by|tradução de|traduzido por)\b"),
]


def infer_version_cues(text: str):
    out = []
    tl = text.lower()
    for label, pat in VERSION_CUES:
        m = re.search(pat, tl)
        if m:
            out.append({"cue": label, "match": m.group(0)})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    a = ap.parse_args()
    work = Path(a.work)
    recs = S.read_json(work / "records.json", {}) or {}
    idx = S.read_json(work / "source_index.json", {}) or {}
    manifest = S.read_json(work / "input_manifest.json", {}) or {}
    docs = idx.get("documents", [])
    doc_by_schema = {}
    for d in docs:
        if d.get("schema_path"):
            doc_by_schema[d["schema_path"]] = d["id"]
    records = recs.get("records", [])
    views = []
    used_docs = set()
    seen_view_ids = set()
    for i, r in enumerate(records):
        meta = r.get("meta") or {}
        rid = str(r.get("record_id") or f"R{i + 1:03d}")
        if rid in seen_view_ids:
            rid = f"{rid}@{i + 1}"
        seen_view_ids.add(rid)
        doc_id = doc_by_schema.get(r.get("schema_path") or "")
        if not doc_id:
            # fallback: title appears in a document
            title = str(r.get("title") or "")
            if len(title) >= 12:
                for d in docs:
                    if title in (d.get("text") or ""):
                        doc_id = d["id"]
                        break
        if doc_id:
            used_docs.add(doc_id)
        doc = next((d for d in docs if d["id"] == doc_id), None)
        text = (doc.get("text") if doc else "") or ""
        declared_body = str(meta.get("body_language") or meta.get("language") or meta.get("lang") or "").lower()
        declared_meta_lang = str(meta.get("metadata_language") or "").lower()
        lang_body = X.detect_language(text) if text else {"lang": "unknown", "confidence": "low",
                                                          "evidence": "no indexed text"}
        lang_title = X.detect_language(str(r.get("title") or "")) if r.get("title") else \
            {"lang": "unknown", "confidence": "low", "evidence": "no title"}
        version_declared = str(meta.get("version") or meta.get("version_type") or "").strip()
        abs_only = meta.get("abstract_only")
        if abs_only is None:
            abs_only = meta.get("is_abstract_only")
        dup = meta.get("is_duplicate")
        if dup is None:
            dup = meta.get("is_duplicate_record")
        view = {
            "view_id": rid,
            "record_id": rid,
            "doc_id": doc_id or "",
            "title": str(r.get("title") or "").strip(),
            "authors": str(r.get("authors") or meta.get("authors") or meta.get("author") or ""),
            "year": r.get("year") or "",
            "doi": str(r.get("doi") or ""),
            "pmid": str(r.get("pmid") or ""),
            "arxiv": str(r.get("arxiv") or ""),
            "source": str(r.get("source") or ""),
            "url": str(r.get("url") or ""),
            "attribution": str(meta.get("attribution") or meta.get("attribution_text") or ""),
            "body_language_declared": declared_body,
            "metadata_language_declared": declared_meta_lang,
            "body_language_inferred": lang_body,
            "title_language_inferred": lang_title,
            "version_declared": version_declared,
            "abstract_only_declared": bool(abs_only) if abs_only is not None else False,
            "is_duplicate_declared": bool(dup) if dup is not None else False,
            "duplicate_of": str(meta.get("duplicate_of") or meta.get("duplicateOf") or ""),
            "translation_of": str(meta.get("translation_of") or meta.get("translated_from") or
                                  meta.get("version_of") or ""),
            "has_abstract": bool(meta.get("abstract")),
            "has_text": bool(text.strip()),
            "text_chars": len(text),
            "version_cues": infer_version_cues((r.get("title") or "") + " " + text[:4000]),
            "schema_path": r.get("schema_path") or "",
            "meta": meta,
        }
        views.append(view)
    unattached = [{"doc_id": d["id"], "path": d.get("path"), "title": d.get("title"),
                   "chars": d.get("chars"), "duplicate_of": d.get("duplicate_of")}
                  for d in docs if d["id"] not in used_docs]
    out = {"generated_at": S.now_iso(), "case_id": manifest.get("case_id") or "",
           "counts": {"views": len(views), "with_doc": sum(1 for v in views if v["doc_id"]),
                      "unattached_docs": len(unattached)},
           "views": views, "unattached_docs": unattached}
    S.write_json(work / "views.json", out)
    print("VIEWS:", len(views), "| with indexed text:", out["counts"]["with_doc"],
          "| unattached docs:", len(unattached))
    for v in views:
        print(f"  {v['view_id']}: doc={v['doc_id'] or '-'} title={v['title'][:60]!r} "
              f"doi={v['doi']} declared={v['body_language_declared'] or '-'} "
              f"inferred={v['body_language_inferred']['lang']}({v['body_language_inferred']['confidence']}) "
              f"version={v['version_declared'] or '-'} dup={v['is_duplicate_declared']} "
              f"transl_of={v['translation_of'] or '-'} chars={v['text_chars']}")
    if unattached:
        print("UNATTACHED_DOCS:", [u["doc_id"] for u in unattached])
    print("WROTE:", work / "views.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
