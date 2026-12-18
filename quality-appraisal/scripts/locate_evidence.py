#!/usr/bin/env python3
"""Resolve quoted evidence to verbatim spans in the indexed sources.

Evidence items come from one of:
  work/quotes.json     [{"evidence_id": "...", "doc": "D1", "quote": "..."}]
  work/appraisal.json  each document's "evidence" list
  work/findings.json   each finding's "location"/"evidence" quotes

Quote items must resolve to status in {verbatim, verbatim_with_ellipsis,
case_insensitive}. Absence items ({"not_reported": true, "search_terms": [...]})
must find none of the terms in the document (status verified_absence).
Everything is written to work/evidence.json; failures are reported, never hidden.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sourcelib as S  # noqa: E402

OK_STATUSES = {"verbatim", "verbatim_with_ellipsis", "case_insensitive"}
ABSENCE_OK = {"verified_absence"}


def resolve_item(raw: dict, docs: dict, source_note: str):
    eid = str(raw.get("evidence_id") or raw.get("id") or raw.get("eid") or "").strip()
    item = {
        "evidence_id": eid, "source": source_note,
        "note": raw.get("note") or raw.get("rationale") or "",
        "kind": "quote", "status": "unresolved", "doc_id": raw.get("doc") or raw.get("doc_id") or "",
        "quote": raw.get("quote") or raw.get("verbatim") or "",
    }
    if raw.get("not_reported") or raw.get("absence") or raw.get("kind") == "absence":
        item["kind"] = "absence"
        terms = raw.get("search_terms") or raw.get("terms") or raw.get("queries") or []
        if isinstance(terms, str):
            terms = [terms]
        item["search_terms"] = [str(t) for t in terms]
        doc = docs.get(item["doc_id"])
        if doc is None:
            item["status"] = "doc_not_found"
            return item
        if not item["search_terms"]:
            item["status"] = "absence_not_searched"
            item["reason"] = "absence claims require non-empty search_terms"
            return item
        ok, matched = S.verify_absence(doc, item["search_terms"])
        item["matched_terms"] = matched
        item["status"] = "verified_absence" if ok else "absence_contradicted"
        if not ok:
            item["reason"] = f"search_terms occur in the document: {matched}"
        item["locator"] = {"note": "searched full indexed text of " + item["doc_id"],
                           "blocks_searched": len(doc.get("blocks", []))}
        return item

    quote = item["quote"]
    if not quote or not str(quote).strip():
        item["status"] = "empty"
        item["reason"] = "no quote text supplied"
        return item
    doc = docs.get(item["doc_id"])
    if doc is None:
        # try every document; report if ambiguous
        hits = []
        for did, d in docs.items():
            loc = S.locate_quote(d, quote, allow_ellipsis=True)
            if loc.get("status") in OK_STATUSES:
                hits.append((did, loc))
        if not hits:
            item["status"] = "not_found"
            item["reason"] = "quote not found in any indexed document"
            return item
        item["doc_id"], loc = hits[0]
        item["candidates"] = [h[0] for h in hits]
        doc = docs[item["doc_id"]]
    else:
        loc = S.locate_quote(doc, quote, allow_ellipsis=True)
    item["status"] = loc.get("status", "not_found")
    if item["status"] in OK_STATUSES:
        item["spans"] = loc["spans"]
        first = loc["first"]
        item["locator"] = {
            "doc": item["doc_id"], "block_id": first.get("block_id"),
            "page": first.get("page"), "section": first.get("section"),
            "char_start": first.get("char_start"), "char_end": first.get("char_end"),
        }
        if len(loc["spans"]) > 1:
            item["locator"]["span_count"] = len(loc["spans"])
            item["locator"]["all_blocks"] = [s.get("block_id") for s in loc["spans"]]
    else:
        item["reason"] = loc.get("reason") or loc.get("status")
    return item


def collect(work: Path):
    """Return (raw_items, source_label)."""
    q = work / "quotes.json"
    if q.exists():
        data = S.read_json(q, [])
        if isinstance(data, dict):
            data = data.get("quotes") or data.get("items") or []
        items = []
        for i, it in enumerate(data or [], 1):
            if isinstance(it, dict):
                it = dict(it)
                it.setdefault("evidence_id", f"Q{i:03d}")
                items.append(it)
        return items, "quotes.json"
    appr = work / "appraisal.json"
    if appr.exists():
        data = S.read_json(appr, {}) or {}
        items = []
        for d in data.get("documents", []) or []:
            doc_id = d.get("doc") or d.get("doc_id") or d.get("id")
            for ev in d.get("evidence", []) or []:
                if not isinstance(ev, dict):
                    continue
                ev = dict(ev)
                ev.setdefault("doc", doc_id)
                items.append(ev)
        if items:
            return items, "appraisal.json"
    fnd = work / "findings.json"
    if fnd.exists():
        data = S.read_json(fnd, {}) or {}
        items = []
        for f in data.get("findings", []) or []:
            loc = f.get("location") or {}
            if isinstance(loc, dict) and loc.get("quote"):
                items.append({"evidence_id": (f.get("id") or "F") + ":loc",
                              "doc": loc.get("doc") or loc.get("doc_id"),
                              "quote": loc.get("quote"), "note": f.get("title", "")})
            for j, ev in enumerate(f.get("evidence", []) or [], 1):
                if isinstance(ev, dict):
                    ev = dict(ev)
                    ev.setdefault("evidence_id", f"{f.get('id', 'F')}:e{j}")
                    ev.setdefault("doc", (loc.get("doc") if isinstance(loc, dict) else None)
                                  or f.get("doc"))
                    items.append(ev)
        if items:
            return items, "findings.json"
    return [], "none"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--out", default=None)
    ap.add_argument("--source", default=None)
    a = ap.parse_args()
    work = Path(a.work)
    idx = S.read_json(work / "source_index.json", {}) or {}
    docs = {d["id"]: d for d in idx.get("documents", [])}
    raw_items, label = collect(work)
    if label == "none":
        print("No evidence items found (looked for quotes.json, appraisal.json, findings.json).")
        print("RESULT: EMPTY")
        return 0
    resolved = []
    seen = {}
    for it in raw_items:
        eid = str(it.get("evidence_id") or "").strip()
        if not eid:
            eid = f"E{len(resolved) + 1:03d}"
        if eid in seen:
            eid = f"{eid}#{len(resolved) + 1}"
        it["evidence_id"] = eid
        seen[eid] = True
        resolved.append(resolve_item(it, docs, label))
    counts = {}
    for r in resolved:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    out = {"generated_at": S.now_iso(), "source": label,
           "items": resolved, "by_id": {r["evidence_id"]: r for r in resolved},
           "counts": counts}
    out_path = Path(a.out) if a.out else work / "evidence.json"
    S.write_json(out_path, out)
    print(f"EVIDENCE_ITEMS: {len(resolved)} from {label}")
    for k, v in sorted(counts.items()):
        print(f"  {k}: {v}")
    bad = [r for r in resolved if (r["kind"] == "quote" and r["status"] not in OK_STATUSES)
           or (r["kind"] == "absence" and r["status"] not in ABSENCE_OK)]
    for r in bad[:20]:
        print(f"  UNRESOLVED {r['evidence_id']}: {r['status']} — {r.get('reason', '')[:160]}")
    print("WROTE:", out_path)
    print("RESULT:", "PASS" if not bad else "CHECK_UNRESOLVED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
