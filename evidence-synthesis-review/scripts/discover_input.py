#!/usr/bin/env python3
"""Inventory /input and normalise case.json into case_info.json + input_manifest.json.

Handles any shape of `output_contract` (dict / list / string) and records, for
each contract field, the filenames that would satisfy it, so assemble_outputs.py
can always fill `result.json` with the required fields.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import drslib as L  # noqa: E402

TEXT_LIKE = L.TEXT_EXTS | {".py", ".sh", ".css", ".js", ".toml", ".svg"}
FILENAME_RE = re.compile(r"^[\w./\-]+\.(md|markdown|json|jsonl|csv|tsv|txt|md|html|xml|yaml|yml|svg|bib|ris|sqlite|db)$", re.I)


def looks_like_file(s) -> bool:
    return isinstance(s, str) and bool(FILENAME_RE.match(s.strip()))


def find_case_files(inp: Path):
    out = []
    for name in ("case.json", "input.json", "metadata.json"):
        p = inp / name
        if p.is_file():
            out.append(p)
    if not out:
        for p in sorted(inp.rglob("*case*.json")):
            if p.is_file():
                out.append(p)
    return out


def walk_files(inp: Path):
    files = []
    for p in sorted(inp.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(inp).as_posix()
        files.append({
            "path": rel,
            "bytes": p.stat().st_size,
            "ext": p.suffix.lower(),
            "sha256": L.sha256_file(p),
            "text_like": p.suffix.lower() in (TEXT_LIKE | L.BINARY_DOC_EXTS),
        })
    return files


def add_contract_entry(entries, field, spec, files):
    cands = []

    def scan(v):
        if isinstance(v, str) and looks_like_file(v):
            cands.append(v.strip().lstrip("./"))
        elif isinstance(v, list):
            for x in v:
                scan(x)
        elif isinstance(v, dict):
            for k in ("file", "filename", "path", "output", "name", "files", "required_files"):
                if k in v:
                    scan(v[k])

    scan(spec)
    if not field and cands:
        field = Path(cands[0]).stem
    entries.append({"field": field, "spec": spec, "candidate_files": sorted(set(cands))})


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    a = ap.parse_args()
    inp, work = Path(a.input), Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    files = walk_files(inp)
    case_paths = find_case_files(inp)
    case = {}
    for p in case_paths:
        d = L.read_json(p)
        if isinstance(d, dict):
            case = {**case, **d}
    case_id = str(case.get("case_id") or case.get("id") or case.get("caseId") or "")
    if not case_id:
        # fall back to a deterministic id from the manifest
        case_id = L.sha256_file(case_paths[0])[:12] if case_paths else "unknown-case"
    contract = case.get("output_contract") or case.get("outputContract") or case.get("outputs") or {}
    entries = []
    if isinstance(contract, dict):
        for k, v in contract.items():
            add_contract_entry(entries, str(k), v, files)
    elif isinstance(contract, list):
        for i, v in enumerate(contract):
            add_contract_entry(entries, (v if isinstance(v, str) and not looks_like_file(v) else ""), v, files)
    elif isinstance(contract, str):
        add_contract_entry(entries, "", contract, files)
    if not entries:
        entries = [
            {"field": "review", "spec": "auto", "candidate_files": ["review.md"]},
            {"field": "evidence_matrix", "spec": "auto", "candidate_files": ["evidence_matrix.csv"]},
        ]
    questions = []
    for k in ("research_question", "research_questions", "questions", "queries",
              "search_requests", "tasks", "objectives"):
        v = case.get(k)
        if isinstance(v, str):
            questions.append(v)
        elif isinstance(v, list):
            for x in v:
                questions.append(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False))
    task_md = inp / "task.md"
    task_text = task_md.read_text(encoding="utf-8", errors="replace") if task_md.is_file() else ""
    info = {
        "case_id": case_id,
        "case_json_paths": [p.relative_to(inp).as_posix() for p in case_paths],
        "case_keys": sorted(case.keys()),
        "research_question": case.get("research_question") or case.get("question") or case.get("topic") or "",
        "questions": questions,
        "output_contract": contract,
        "contract_fields": entries,
        "task_md": task_text[:20000],
        "materials": [f["path"] for f in files if f["path"] not in ("task.md", "case.json")],
    }
    L.write_json(work / "case_info.json", info)
    L.write_json(work / "input_manifest.json", {"input": str(inp), "files": files})
    print("case_id     :", case_id)
    print("case json   :", ", ".join(info["case_json_paths"]) or "-")
    print("files       :", len(files), "| text-like:", sum(1 for f in files if f["text_like"]))
    print("contract    :", ", ".join(f"{e['field']}<-{e['candidate_files'] or 'auto'}" for e in entries))
    print("questions   :", len(questions))
    for f in files:
        print(f"  - {f['path']} ({f['bytes']} B, {f['ext'] or 'no-ext'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
