#!/usr/bin/env python3
"""Probe the execution environment and write work/env.json. Read-only."""
from __future__ import annotations

import argparse
import importlib
import platform
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sourcelib as S  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--input", default="/input")
    a = ap.parse_args()
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    tools = {}
    for name in ("pdftotext", "pdfinfo", "tesseract", "pandoc", "libreoffice",
                 "soffice", "node", "git", "python3"):
        exe = shutil.which(name)
        tools[name] = exe or None
    libs = {}
    for mod in ("pypdf", "PyPDF2", "fitz", "pdfplumber", "pdfminer", "PIL",
                "docx", "openpyxl", "numpy", "pandas", "yaml"):
        try:
            importlib.import_module(mod)
            libs[mod] = True
        except Exception:  # noqa: BLE001
            libs[mod] = False
    inp = Path(a.input)
    files = S.list_input_files(inp) if inp.exists() else []
    env = {
        "checked_at": S.now_iso(),
        "python": sys.version.split()[0],
        "executable": sys.executable,
        "platform": platform.platform(),
        "tools": tools,
        "libs": libs,
        "input_dir": str(inp),
        "input_exists": inp.exists(),
        "input_files": len(files),
        "pdf_route": ("pdftotext" if tools.get("pdftotext") else
                      "pymupdf" if libs.get("fitz") else
                      "pypdf" if libs.get("pypdf") else
                      "pdfplumber" if libs.get("pdfplumber") else "naive_fallback"),
        "notes": [],
    }
    if not env["pdf_route"]:
        env["notes"].append("no PDF extractor detected")
    S.write_json(work / "env.json", env)
    print("ENV:", env["python"], "| platform:", env["platform"])
    print("PDF_ROUTE:", env["pdf_route"])
    print("TOOLS:", {k: bool(v) for k, v in tools.items()})
    print("LIBS:", {k: v for k, v in libs.items() if v})
    print("INPUT_FILES:", len(files), "in", inp)
    print("WROTE:", work / "env.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
