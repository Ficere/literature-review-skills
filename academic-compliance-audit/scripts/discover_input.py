#!/usr/bin/env python3
"""Discover case_id, output_contract, input files and honest-state hints."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sourcelib as S  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    a = ap.parse_args()
    inp = Path(a.input)
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)

    files = S.list_input_files(inp) if inp.exists() else []
    case_file = S.find_case_file(inp) if inp.exists() else None
    case = {}
    notes = []
    if case_file is None:
        notes.append("no case.json (or case-like JSON) found under input")
    else:
        try:
            case = S.read_json(case_file, {})
        except Exception as e:  # noqa: BLE001
            notes.append(f"case file unreadable: {type(e).__name__}: {e}")
            case = {}
    case_id = S.extract_case_id(case)
    raw_contract, contract_path = S.find_output_contract(case)
    contract, cnotes = S.normalize_contract(raw_contract)
    notes.extend(cnotes)

    task_file = None
    for name in ("task.md", "TASK.md", "task.txt"):
        if (inp / name).exists():
            task_file = inp / name
            break
    task_head = ""
    if task_file:
        task_head = task_file.read_text(encoding="utf-8", errors="replace")[:600]

    hints = S.relevant_state_hints(case) if isinstance(case, (dict, list)) else []
    manifest = {
        "generated_at": S.now_iso(),
        "input_dir": str(inp),
        "case_id": case_id,
        "case_file": case_file.relative_to(inp).as_posix() if case_file else None,
        "task_file": task_file.relative_to(inp).as_posix() if task_file else None,
        "task_head": task_head,
        "output_contract_path": contract_path,
        "output_contract": contract,
        "output_contract_raw": raw_contract,
        "files": files,
        "state_hints": hints,
        "notes": notes,
    }
    S.write_json(work / "input_manifest.json", manifest)
    print("CASE_ID:", case_id or "(missing — look for it in case.json/task.md)")
    print("CASE_FILE:", manifest["case_file"])
    print("TASK_FILE:", manifest["task_file"])
    print("OUTPUT_CONTRACT_PATH:", contract_path)
    print("OUTPUT_CONTRACT:", contract if contract else "(none found — read task.md for expected outputs)")
    print("INPUT_FILES:", len(files))
    for f in files[:40]:
        print(f"  - {f['path']} ({f['bytes']} bytes)")
    if len(files) > 40:
        print(f"  ... {len(files) - 40} more")
    if hints:
        print("STATE_HINTS:")
        for h in hints[:20]:
            print(f"  - {h['path']} = {h['value']}")
    if notes:
        print("NOTES:", "; ".join(notes))
    print("WROTE:", work / "input_manifest.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
