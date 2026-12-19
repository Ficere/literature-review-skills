#!/usr/bin/env python3
"""Extract every input file into addressable, verbatim source blocks.

Outputs (in --work):
  sources.json        {sources:[{source_id, path, role, kind, sha256, title,
                       blocks:[{block_id, locator, text}]}]}
  sources.txt         human-readable dump for the agent to read
  extraction_report.json  per-file method / status / characters

Anchor grammar used everywhere else: block_id = "S01.B003", locator = "p.3#b002"
(or "row 12", "jsonitem:3"). Quotes must match the block text after
drslib.normalize_text().
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import shutil
import subprocess
import sys
import zipfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import drslib as L  # noqa: E402

TEXT_EXTS = {".md", ".markdown", ".txt", ".text", ".rst", ".html", ".htm", ".xml",
             ".yaml", ".yml", ".tex", ".bib", ".ris", ".log"}


def strip_html(s: str) -> str:
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"(?i)<br\s*/?>", "\n", s)
    s = re.sub(r"(?i)</(p|div|li|h[1-6]|tr|section)>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    for a, b in (("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&#39;", "'"), ("&nbsp;", " ")):
        s = s.replace(a, b)
    return s


# --------------------------------------------------------------------------- PDF
def _pdf_unescape(s: str) -> str:
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c != "\\":
            out.append(c)
            i += 1
            continue
        i += 1
        if i >= len(s):
            break
        c = s[i]
        i += 1
        if c in "nrtbf":
            out.append({"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f"}[c])
        elif c.isdigit():
            oct_s = c
            while i < len(s) and len(oct_s) < 3 and s[i].isdigit():
                oct_s += s[i]
                i += 1
            try:
                out.append(chr(int(oct_s, 8)))
            except Exception:
                out.append(" ")
        elif c == "\n":
            pass
        else:
            out.append(c)
    return "".join(out)


def _pdf_strs(content: str) -> str:
    """Extract visible text from a PDF content stream (simple, uncompressed ops)."""
    out = []
    # token scanner: strings, arrays, operators
    i, n = 0, len(content)
    pending = []  # operands of current text operator
    while i < n:
        c = content[i]
        if c == "(":
            depth, j, buf = 1, i + 1, []
            while j < n and depth:
                ch = content[j]
                if ch == "\\":
                    buf.append(ch)
                    if j + 1 < n:
                        buf.append(content[j + 1])
                    j += 2
                    continue
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        break
                buf.append(ch)
                j += 1
            pending.append(_pdf_unescape("".join(buf)))
            i = j + 1
            continue
        if c == "<" and i + 1 < n and content[i + 1] != "<":
            j = content.find(">", i + 1)
            if j > i:
                hx = re.sub(r"\s+", "", content[i + 1:j])
                try:
                    raw = bytes.fromhex(hx) if len(hx) % 2 == 0 else b""
                    if raw.startswith(b"\xfe\xff"):
                        pending.append(raw[2:].decode("utf-16-be", "replace"))
                    else:
                        pending.append(raw.decode("latin-1", "replace"))
                except Exception:
                    pass
                i = j + 1
                continue
        if c == "[":
            pending.append("")  # array element separator marker
            i += 1
            continue
        if c == "]":
            i += 1
            continue
        if c.isalpha() or c in "*'\"":
            j = i
            while j < n and (content[j].isalpha() or content[j] in "*'\"0123456789-"):
                j += 1
            op = content[i:j]
            if op in ("Tj", "TJ", "'", '"'):
                if pending:
                    out.append("".join(pending))
                if op in ("'", '"'):
                    out.append("\n")
                pending = []
            elif op in ("Td", "TD", "T*", "ET", "Tm"):
                if pending:
                    out.append("".join(pending))
                    pending = []
                out.append("\n")
            elif op in ("Tf", "Tc", "Tw", "Tz", "Ts", "TL", "Tr", "rg", "RG", "g", "G", "k", "K", "cm"):
                pending = []
            i = j
            continue
        i += 1
    if pending:
        out.append("".join(pending))
    txt = "".join(out)
    txt = re.sub(r"[ \t]+\n", "\n", txt)
    txt = re.sub(r"\n{3,}", "\n\n", txt)
    return txt.strip()


def pdf_builtin(path: Path) -> list[str]:
    data = path.read_bytes()
    chunks = []
    for m in re.finditer(rb"stream\r?\n", data):
        start = m.end()
        end = data.find(b"endstream", start)
        if end < 0:
            continue
        raw = data[start:end]
        if raw.endswith(b"\r\n"):
            raw = raw[:-2]
        elif raw.endswith(b"\n"):
            raw = raw[:-1]
        content = None
        try:
            content = zlib.decompress(raw).decode("latin-1", "replace")
        except Exception:
            try:
                content = raw.decode("latin-1")
            except Exception:
                continue
        if "BT" in content and ("Tj" in content or "TJ" in content):
            t = _pdf_strs(content)
            if t:
                chunks.append(t)
    return chunks or [""]


def pdf_pages(path: Path) -> tuple[list[str], str]:
    pdftotext = shutil.which("pdftotext")
    if pdftotext:
        try:
            r = subprocess.run([pdftotext, "-layout", "-q", str(path), "-"],
                               capture_output=True, timeout=120)
            if r.returncode == 0 and r.stdout.strip():
                pages = r.stdout.decode("utf-8", "replace").split("\f")
                return [p for p in pages], "pdftotext"
        except Exception:
            pass
    try:
        from pypdf import PdfReader  # type: ignore
        rd = PdfReader(str(path))
        return [(pg.extract_text() or "") for pg in rd.pages], "pypdf"
    except Exception:
        pass
    try:
        import fitz  # type: ignore
        doc = fitz.open(str(path))
        return [pg.get_text("text") for pg in doc], "fitz"
    except Exception:
        pass
    try:
        import pdfplumber  # type: ignore
        with pdfplumber.open(str(path)) as pdf:
            return [(pg.extract_text() or "") for pg in pdf.pages], "pdfplumber"
    except Exception:
        pass
    return pdf_builtin(path), "builtin"


# -------------------------------------------------------------------------- DOCX
def docx_blocks(path: Path) -> tuple[list[str], str]:
    try:
        import docx  # type: ignore
        d = docx.Document(str(path))
        paras = [p.text for p in d.paragraphs if p.text.strip()]
        for t in d.tables:
            for row in t.rows:
                paras.append(" | ".join(c.text.strip() for c in row.cells))
        return paras, "python-docx"
    except Exception:
        pass
    try:
        with zipfile.ZipFile(str(path)) as z:
            xml = z.read("word/document.xml").decode("utf-8", "replace")
        paras = []
        for pm in re.finditer(r"<w:p[ >].*?</w:p>", xml, re.S):
            texts = re.findall(r"<w:t[^>]*>(.*?)</w:t>", pm.group(0), re.S)
            txt = "".join(texts)
            txt = txt.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
            if txt.strip():
                paras.append(txt)
        return paras, "builtin-docx"
    except Exception:
        return [], "failed"


def structured_blocks(path: Path) -> tuple[list[tuple[str, str]], str]:
    """Return [(locator, text)] for JSON/JSONL/CSV/TSV."""
    suf = path.suffix.lower()
    raw = path.read_text(encoding="utf-8", errors="replace")
    if suf in (".csv", ".tsv"):
        delim = "\t" if suf == ".tsv" else ","
        rows = list(csv.reader(io.StringIO(raw), delimiter=delim))
        out = []
        if not rows:
            return [], "csv"
        header = rows[0]
        out.append(("header", " | ".join(header)))
        for i, row in enumerate(rows[1:], start=1):
            if not any(x.strip() for x in row):
                continue
            pairs = []
            for k, v in zip(header, row):
                if v.strip():
                    pairs.append(f"{k.strip()}={v.strip()}")
            out.append((f"row {i}", " ; ".join(pairs)))
        return out, "csv"
    if suf == ".jsonl":
        out = []
        for i, line in enumerate(raw.splitlines(), start=1):
            if line.strip():
                try:
                    obj = json.loads(line)
                    out.append((f"line {i}", json.dumps(obj, ensure_ascii=False, indent=1)))
                except Exception:
                    out.append((f"line {i}", line))
        return out, "jsonl"
    try:
        obj = json.loads(raw)
    except Exception:
        return [("raw", raw)], "json-raw"
    out = []

    def emit_record(loc, rec):
        if isinstance(rec, (dict, list)):
            out.append((loc, json.dumps(rec, ensure_ascii=False, indent=1)))
        else:
            out.append((loc, str(rec)))

    if isinstance(obj, list):
        for i, rec in enumerate(obj, start=1):
            emit_record(f"item {i}", rec)
    elif isinstance(obj, dict):
        # find the biggest list of records
        list_keys = [(k, v) for k, v in obj.items() if isinstance(v, list) and v and
                     all(isinstance(x, (dict, list, str, int, float)) for x in v)]
        if list_keys:
            list_keys.sort(key=lambda kv: -len(kv[1]))
            for k, v in list_keys:
                if len(v) >= 2:
                    for i, rec in enumerate(v, start=1):
                        emit_record(f"{k}[{i}]", rec)
            for k, v in obj.items():
                if not any(k == lk and len(lv) >= 2 for lk, lv in list_keys):
                    emit_record(f"field:{k}", v)
        else:
            for k, v in obj.items():
                emit_record(f"field:{k}", v)
    else:
        out = [("raw", str(obj))]
    return out, "json"


def build_blocks(path: Path, sid: str) -> tuple[list[dict], str, str]:
    """Return (blocks, method, status)."""
    suf = path.suffix.lower()
    blocks: list[dict] = []

    def add(locator, text, kind="text"):
        if not str(text).strip():
            return
        blocks.append({"block_id": "", "locator": locator, "text": str(text).strip(), "kind": kind})

    method, status = "text", "ok"
    if suf == ".pdf":
        pages, method = pdf_pages(path)
        pages = [p for p in pages if p.strip()]
        if not pages:
            return [], method, "empty"
        for pi, ptxt in enumerate(pages, start=1):
            for bi, chunk in enumerate(L.chunk_text(ptxt), start=1):
                add(f"p.{pi}#b{bi:02d}", chunk)
    elif suf == ".docx":
        paras, method = docx_blocks(path)
        if not paras:
            return [], method, "empty"
        for bi, chunk in enumerate(L.chunk_text("\n\n".join(paras)), start=1):
            add(f"para#{bi:02d}", chunk)
    elif suf in (".json", ".jsonl", ".csv", ".tsv"):
        recs, method = structured_blocks(path)
        for loc, txt in recs:
            add(loc, txt)
    elif suf in (".html", ".htm", ".xml"):
        txt = strip_html(path.read_text(encoding="utf-8", errors="replace"))
        method = "html-strip"
        for bi, chunk in enumerate(L.chunk_text(txt), start=1):
            add(f"b{bi:02d}", chunk)
    elif suf in TEXT_EXTS or suf == "":
        txt = path.read_text(encoding="utf-8", errors="replace")
        for bi, chunk in enumerate(L.chunk_text(txt), start=1):
            add(f"b{bi:02d}", chunk)
    else:
        # last resort: decode raw bytes as text (never silently skip a file)
        try:
            txt = path.read_bytes().decode("utf-8", "replace")
        except Exception:
            txt = ""
        method = "raw-bytes"
        status = "ok" if txt.strip() else "unreadable"
        for bi, chunk in enumerate(L.chunk_text(txt), start=1):
            add(f"b{bi:02d}", chunk)
    for i, b in enumerate(blocks, start=1):
        b["block_id"] = f"{sid}.B{i:03d}"
    return blocks, method, status


def guess_title(path: Path, blocks: list[dict]) -> str:
    for b in blocks[:3]:
        for line in b["text"].splitlines():
            line = line.strip()
            if line.startswith("#"):
                return line.lstrip("#").strip()[:160]
    for b in blocks[:1]:
        first = b["text"].strip().splitlines()
        if first:
            return re.sub(r"\s+", " ", first[0])[:160]
    return path.stem


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--include-meta", action="store_true",
                    help="also index task.md/case.json as sources (role task/meta)")
    a = ap.parse_args()
    inp, work = Path(a.input), Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    files = [p for p in sorted(inp.rglob("*")) if p.is_file()]
    skip_names = {"case.json", "input.json", "metadata.json", "task.md"}
    sources, report = [], []
    n = 0
    for p in files:
        rel = p.relative_to(inp).as_posix()
        if rel in skip_names and not a.include_meta:
            continue
        if p.name.startswith("."):
            continue
        n += 1
        sid = f"S{n:02d}"
        blocks, method, status = build_blocks(p, sid)
        role = "task" if p.name == "task.md" else ("case_meta" if p.name in skip_names else "material")
        src = {
            "source_id": sid, "path": rel, "role": role, "kind": p.suffix.lower().lstrip(".") or "none",
            "bytes": p.stat().st_size, "sha256": L.sha256_file(p),
            "title": guess_title(p, blocks), "blocks": blocks, "n_blocks": len(blocks),
        }
        sources.append(src)
        report.append({"source_id": sid, "path": rel, "role": role, "method": method,
                       "status": status if blocks else "empty",
                       "blocks": len(blocks), "chars": sum(len(b["text"]) for b in blocks)})
    L.write_json(work / "sources.json", {"input": str(inp), "sources": sources,
                                         "counts": {"sources": len(sources),
                                                    "materials": sum(1 for s in sources if s["role"] == "material"),
                                                    "blocks": sum(s["n_blocks"] for s in sources)}})
    L.write_json(work / "extraction_report.json", {"files": report})
    lines = []
    for s in sources:
        lines.append(f"\n{'=' * 78}\n[{s['source_id']}] {s['path']}  ({s['kind']}, {s['n_blocks']} blocks, role={s['role']})\n"
                     f"title: {s['title']}\n{'=' * 78}")
        for b in s["blocks"]:
            lines.append(f"\n<{b['block_id']}> [{b['locator']}]\n{b['text']}")
    L.write_text(work / "sources.txt", "\n".join(lines) + "\n")
    print(f"sources={len(sources)} blocks={sum(s['n_blocks'] for s in sources)}")
    for r in report:
        print(f"  {r['source_id']} {r['path']}  method={r['method']} status={r['status']} blocks={r['blocks']} chars={r['chars']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
