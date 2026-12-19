#!/usr/bin/env python3
"""Extract every input material into an indexed, quotable source corpus.

Outputs (under --work):
  case.pretty.json   readable case.json
  facts.json         every JSON leaf (path -> value) for fast fact lookup
  case_tables.txt    lists of objects expanded as tables + all scalar leaves
  materials.txt      every document block anchored as [D# b#### p# §section]
  materials.json     document/block index without full text (for reports)
  source_index.json  same index *with* full text (used by locate/validate scripts)
  records.json       structured records harvested from case.json and JSON
                     materials (id/title/doi/language/version/text) for retrieval

No case-specific keys are hard-coded: field names are discovered and printed.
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

TEXT_KEY_HINTS = (
    "text", "full_text", "fulltext", "body", "content", "abstract", "markdown",
    "html", "plain", "snippet", "excerpt", "translation", "translated", "summary",
)
META_KEY_HINTS = (
    "title", "doi", "pmid", "pmcid", "arxiv", "year", "date", "journal", "venue",
    "authors", "author", "version", "language", "lang", "body_language",
    "metadata_language", "source", "url", "publisher", "license", "attribution",
    "work_id", "doc_id", "record_id", "id", "type", "kind", "status", "is_duplicate",
    "duplicate_of", "version_of", "translation_of", "abstract_only", "is_original",
    "is_translation", "is_duplicate", "identifier", "isbn", "issn", "volume", "issue",
    "pages", "access", "access_type", "license_type", "retrieved_at", "fetched_at",
)
DOC_MARKER_KEYS = ("title", "doi", "pmid", "doc_id", "document_id", "record_id",
                   "work_id", "paper_id", "id", "arxiv", "pmcid")


def _is_text_key(k: str) -> bool:
    kl = k.lower()
    return any(h in kl for h in TEXT_KEY_HINTS)


def _collect_doc_like(obj, path="$"):
    """Recursively find dicts that look like documents/records with inline text."""
    found = []
    if isinstance(obj, dict):
        keys_lower = {str(k).lower() for k in obj}
        has_marker = any(k in keys_lower for k in DOC_MARKER_KEYS)
        # direct text-like values or nested dict with long text
        direct_text = False
        for k, v in obj.items():
            if isinstance(v, str) and _is_text_key(str(k)) and len(v.strip()) >= 40:
                direct_text = True
        if has_marker and (direct_text or "abstract" in keys_lower or "full_text" in keys_lower
                           or "title" in keys_lower):
            found.append((path, obj))
            return found  # do not also capture nested sub-docs of the same record
        SKIP_KEYS = {"known_item_hints", "known_item", "hint", "hints", "target", "answer",
                     "expected", "target_item", "output_contract", "outputcontract"}
        for k, v in obj.items():
            if str(k).lower() in SKIP_KEYS:
                continue
            if isinstance(v, (dict, list)):
                found.extend(_collect_doc_like(v, f"{path}.{k}"))
    elif isinstance(obj, list):
        for i, v in enumerate(obj[:500]):
            if isinstance(v, (dict, list)):
                found.extend(_collect_doc_like(v, f"{path}[{i}]"))
    return found


def _scalar(v):
    return isinstance(v, (str, int, float, bool)) and v is not None


def compose_inline_doc(obj: dict, path: str):
    """Compose a quotable text for an inline record, preserving every text field."""
    meta_lines = []
    sections = []  # (label, text)
    meta = {}

    def walk(o, keypath, depth=0):
        if depth > 4:
            return
        if isinstance(o, dict):
            for k, v in o.items():
                kp = f"{keypath}.{k}" if keypath else str(k)
                walk(v, kp, depth + 1)
        elif isinstance(o, list):
            for i, v in enumerate(o[:100]):
                walk(v, f"{keypath}[{i}]", depth + 1)
        elif isinstance(o, str):
            leaf = keypath.split(".")[-1].split("[")[0].lower()
            if leaf in META_KEY_HINTS and len(o) <= 300 and leaf not in meta:
                meta[leaf] = o
                meta_lines.append(f"{leaf}: {o}")
            elif (len(o) >= 60 or _is_text_key(leaf)) and o.strip():
                sections.append((keypath, o.strip()))
            elif len(o) <= 300 and o.strip():
                meta_lines.append(f"{keypath}: {o}")

    walk(obj, "")
    # stable metadata ordering: marker keys first
    order = {k: i for i, k in enumerate(META_KEY_HINTS)}
    meta_sorted = sorted(meta.items(), key=lambda kv: (order.get(kv[0], 99), kv[0]))
    header = [f"{k}: {v}" for k, v in meta_sorted]
    # larger text first so full text/first text is the primary body
    sections_sorted = sorted(sections, key=lambda kv: -len(kv[1]))
    parts = []
    if header:
        parts.append("METADATA\n" + "\n".join(header))
    for label, text in sections_sorted:
        parts.append(f"SECTION: {label}\n{text}")
    text = "\n\n".join(parts)
    return text, meta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--max-chars", type=int, default=1400)
    a = ap.parse_args()
    inp = Path(a.input)
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)

    man = S.read_json(work / "input_manifest.json", {}) or {}
    case_file = (inp / man["case_file"]) if man.get("case_file") else S.find_case_file(inp)
    case = {}
    if case_file and case_file.exists():
        case = S.read_json(case_file, {})
    task_file = (inp / man["task_file"]) if man.get("task_file") else None
    skip_paths = set()
    if case_file:
        skip_paths.add(case_file.resolve())
    if task_file:
        skip_paths.add(task_file.resolve())

    # ---- case pretty / facts / tables ----
    S.write_json(work / "case.pretty.json", case)
    leaves = S.flatten_leaves(case)
    facts = {p: v for p, v in leaves if isinstance(v, (str, int, float, bool)) or v is None}
    S.write_json(work / "facts.json", facts)
    tables = S.collect_tables(case)
    tlines = ["# CASE TABLES (lists of objects in case.json)", ""]
    for t in tables:
        tlines.append(f"TABLE {t['path']}  rows={t['rows']}  columns={t['columns']}")
    tlines.append("")
    tlines.append("# SCALAR LEAVES (path = value)")
    for p, v in leaves:
        if isinstance(v, (str, int, float, bool)) or v is None:
            s = str(v).replace("\n", " ")
            tlines.append(f"{p} = {s[:400]}")
    (work / "case_tables.txt").write_text("\n".join(tlines) + "\n", encoding="utf-8")

    # ---- documents ----
    docs = []
    errors = []
    counter = 0
    seen_text_hash = {}

    def add_doc(path_label, role, text, meta, title="", extra=None):
        nonlocal counter
        counter += 1
        did = f"D{counter}"
        full, blocks = S.build_blocks(text, max_chars=a.max_chars)
        h = S.sha256_text(full)
        doc = {
            "id": did, "path": path_label, "role": role, "title": title,
            "chars": len(full), "pages": len(set(b["page"] for b in blocks)),
            "language_hint": S.detect_lang_simple(full), "text_hash": h,
            "text": full, "blocks": blocks, "meta": meta or {},
            "notes": [], "duplicate_of": seen_text_hash.get(h),
        }
        if h in seen_text_hash:
            doc["notes"].append(f"exact same text as {seen_text_hash[h]}")
        else:
            seen_text_hash[h] = did
        docs.append(doc)
        return doc

    if inp.exists():
        for p in sorted(inp.rglob("*")):
            if not p.is_file():
                continue
            if p.resolve() in skip_paths:
                continue
            rel = p.relative_to(inp).as_posix()
            if any(part.startswith(".") for part in p.parts) or "__pycache__" in rel:
                continue
            if p.suffix.lower() in (".py", ".pyc"):
                continue
            try:
                text, meta = S.extract_any(p)
            except Exception as e:  # noqa: BLE001
                errors.append({"path": rel, "error": f"{type(e).__name__}: {e}"})
                continue
            if not text or not text.strip():
                errors.append({"path": rel, "error": "no extractable text (" + ",".join(meta.get("notes", [])) + ")"})
                continue
            title = p.stem
            add_doc(rel, "material", text, {"extractor": meta.get("extractor"), "ext": p.suffix.lower()},
                    title=title,
                    extra={"extractor": meta.get("extractor"), "notes": meta.get("notes", [])})
            docs[-1]["extractor"] = meta.get("extractor")
            docs[-1]["notes"].extend(meta.get("notes", []))

    # inline documents from case.json
    inline_found = _collect_doc_like(case) if isinstance(case, (dict, list)) else []
    for path, obj in inline_found:
        text, meta = compose_inline_doc(obj, path)
        if not text.strip():
            continue
        title = str(meta.get("title") or meta.get("doi") or meta.get("id") or path)[:200]
        d = add_doc("case.json#" + path, "inline", text, meta, title=title)
        d["schema_path"] = path

    # per-record documents from JSON/JSONL material files (e.g. views/records/corpus files)
    for pj in sorted(inp.rglob("*.json")) + sorted(inp.rglob("*.jsonl")):
        if not pj.is_file() or pj.resolve() in skip_paths:
            continue
        rel = pj.relative_to(inp).as_posix()
        if any(part.startswith(".") for part in pj.parts) or "__pycache__" in rel:
            continue
        try:
            data = S.read_json(pj, None)
        except Exception:
            data = None
        if data is None:
            continue
        for path, obj in _collect_doc_like(data, f"file:{rel}$"):
            text, meta = compose_inline_doc(obj, path)
            if not text.strip():
                continue
            title = str(meta.get("title") or meta.get("doi") or meta.get("id") or path)[:200]
            d = add_doc(f"{rel}#" + path, "inline", text, meta, title=title)
            d["schema_path"] = path
            d["source_file"] = rel

    if not docs:
        errors.append({"path": "*", "error": "no documents could be indexed — inspect /input"})

    # ---- materials.json (no full text) ----
    slim_docs = []
    for d in docs:
        sd = {k: v for k, v in d.items() if k != "text"}
        sd["blocks"] = [{k: v for k, v in b.items() if k != "text"} for b in d["blocks"]]
        slim_docs.append(sd)
    materials = {
        "generated_at": S.now_iso(), "input_dir": str(inp),
        "documents": slim_docs, "errors": errors,
        "counts": {"documents": len(docs), "inline": sum(1 for d in docs if d["role"] == "inline"),
                   "material": sum(1 for d in docs if d["role"] == "material")},
    }
    S.write_json(work / "materials.json", materials)
    S.write_json(work / "source_index.json", {
        "generated_at": S.now_iso(), "input_dir": str(inp),
        "documents": docs, "errors": errors,
    })

    # ---- materials.txt ----
    lines = []
    for d in docs:
        lines.append("=" * 78)
        lines.append(f"[{d['id']}] {d['path']} | {d['title']} | chars={d['chars']} | lang_hint={d['language_hint']}")
        if d.get("meta"):
            lines.append("meta: " + json.dumps(d["meta"], ensure_ascii=False)[:600])
        lines.append("=" * 78)
        for b in d["blocks"]:
            sec = f" §{b['section']}" if b.get("section") else ""
            lines.append(f"[{d['id']} {b['block_id']} p{b['page']}{sec}]")
            lines.append(b["text"])
            lines.append("")
    (work / "materials.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # ---- records.json ----
    records = []
    seen_rec_ids = set()

    def rec_from_obj(obj, path):
        title = ""
        for k in ("title", "title_translated", "name"):
            if isinstance(obj.get(k), str) and obj[k].strip():
                title = obj[k].strip()
                break
        rec = {
            "record_id": "", "title": title, "schema_path": path,
            "doi": obj.get("doi") or obj.get("DOI") or "",
            "pmid": obj.get("pmid") or obj.get("PMID") or "",
            "arxiv": obj.get("arxiv") or obj.get("arxiv_id") or "",
            "language": obj.get("language") or obj.get("lang") or obj.get("body_language") or "",
            "metadata_language": obj.get("metadata_language") or "",
            "version": obj.get("version") or obj.get("version_type") or obj.get("type") or "",
            "source": obj.get("source") or obj.get("publisher") or obj.get("venue") or obj.get("journal") or "",
            "url": obj.get("url") or obj.get("link") or "",
            "year": obj.get("year") or obj.get("published") or obj.get("date") or "",
            "is_duplicate": obj.get("is_duplicate"),
            "duplicate_of": obj.get("duplicate_of") or obj.get("duplicateOf") or "",
            "version_of": obj.get("version_of") or "",
            "translation_of": obj.get("translation_of") or "",
            "abstract_only": obj.get("abstract_only"),
            "meta": {k: v for k, v in obj.items() if _scalar(v)},
        }
        rid = None
        for k in ("record_id", "doc_id", "document_id", "id", "work_id", "identifier"):
            if obj.get(k) not in (None, ""):
                rid = str(obj[k])
                break
        if not rid:
            rid = f"R{len(records) + 1:03d}"
        if rid in seen_rec_ids:
            rid = f"{rid}@{len(records) + 1}"
        rec["record_id"] = rid
        seen_rec_ids.add(rid)
        return rec

    if isinstance(case, (dict, list)):
        for path, obj in _collect_doc_like(case):
            records.append(rec_from_obj(obj, path))
    # also harvest records from JSON/JSONL material files
    for p in (sorted(inp.rglob("*.json")) + sorted(inp.rglob("*.jsonl"))) if inp.exists() else []:
        if not p.is_file() or p.resolve() in skip_paths:
            continue
        rel = p.relative_to(inp).as_posix()
        try:
            data = S.read_json(p, None)
        except Exception:  # noqa: BLE001
            data = None
        if data is None:
            continue
        for path, obj in _collect_doc_like(data, f"file:{rel}$"):
            r = rec_from_obj(obj, path)
            r["file"] = rel
            records.append(r)
    S.write_json(work / "records.json", {"generated_at": S.now_iso(), "records": records})

    # ---- summary ----
    print("DOCUMENTS:", len(docs))
    for d in docs:
        print(f"  [{d['id']}] {d['path']} chars={d['chars']} blocks={len(d['blocks'])} "
              f"pages={d['pages']} lang_hint={d['language_hint']}"
              + (f" extractor={d.get('extractor')}" if d.get("extractor") else "")
              + (f" NOTE={'; '.join(d['notes'])}" if d["notes"] else ""))
    if records:
        print(f"RECORDS: {len(records)} (work/records.json)")
    if errors:
        print("ERRORS:")
        for e in errors:
            print("  -", e["path"], "::", e["error"])
    print("WROTE:", work / "materials.txt", "|", work / "materials.json", "|", work / "source_index.json")
    print("NEXT: read work/materials.txt and work/case_tables.txt; write work/<structured>.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
