#!/usr/bin/env python3
"""Shared, stdlib-only helpers for source-bound appraisal skills.

Provides:
  * robust text extraction (txt/md/json/csv/html/xml/tex/bib + PDF + DOCX)
  * block-level source indexing (page/section/char offsets)
  * verbatim quote location with a documented normalisation fallback
  * verified-absence checking ("not reported" must be searched, not assumed)
  * small JSON / hashing utilities

Nothing here hard-codes a case; every value comes from the files under --input.
"""
from __future__ import annotations

import hashlib
import html as html_mod
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import zipfile
from datetime import datetime, timezone
from pathlib import Path

TEXT_EXTS = {
    ".txt", ".md", ".markdown", ".rst", ".json", ".jsonl", ".csv", ".tsv",
    ".html", ".htm", ".xml", ".yaml", ".yml", ".tex", ".bib", ".log",
}
BINARY_NOTE_EXTS = {
    ".pdf": "pdf", ".docx": "docx", ".doc": "legacy_doc",
    ".png": "image", ".jpg": "image", ".jpeg": "image", ".tif": "image",
    ".tiff": "image", ".gif": "image", ".svg": "image_text", ".xlsx": "spreadsheet",
    ".xls": "spreadsheet", ".pptx": "slides", ".zip": "archive",
}
# file extensions that are always refused inside the *submission* outputs/ tree
SUBMISSION_BINARY_EXTS = {
    ".pdf", ".docx", ".doc", ".pptx", ".ppt", ".xlsx", ".xls", ".png", ".jpg",
    ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".zip", ".gz", ".tar", ".7z",
    ".woff", ".woff2", ".ttf", ".otf", ".mp3", ".mp4", ".wav", ".bin", ".exe",
}

SENT_SPLIT = re.compile(r"(?<=[.!?。！？])\s+(?=[A-Z\u00c0-\u024f\u4e00-\u9fff])")


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    with p.open("r", encoding="utf-8", errors="replace") as f:
        return json.load(f)


def write_json(path, obj):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# --------------------------------------------------------------------------
# extraction
# --------------------------------------------------------------------------
def _pages_from_formfeed(text: str):
    """pdftotext separates pages with form feed; return list[str]."""
    pages = text.split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    return pages


def extract_pdf(path: Path):
    meta = {"extractor": None, "pages": 0, "notes": []}
    text = ""
    # 1) pdftotext -layout (poppler)
    exe = shutil.which("pdftotext")
    if exe:
        try:
            r = subprocess.run([exe, "-layout", "-enc", "UTF-8", str(path), "-"],
                               capture_output=True, timeout=120)
            if r.returncode == 0 and r.stdout.strip():
                text = r.stdout.decode("utf-8", "replace")
                meta["extractor"] = "pdftotext"
        except Exception as e:  # noqa: BLE001
            meta["notes"].append(f"pdftotext failed: {type(e).__name__}")
    # 2) PyMuPDF (fitz)
    if not text.strip():
        try:
            import fitz  # type: ignore
            doc = fitz.open(str(path))
            pages = [page.get_text() or "" for page in doc]
            text = "\f".join(pages)
            if text.strip():
                meta["extractor"] = "pymupdf"
        except Exception as e:  # noqa: BLE001
            meta["notes"].append(f"pymupdf unavailable/failed: {type(e).__name__}")
    # 3) pypdf / PyPDF2
    if not text.strip():
        for modname in ("pypdf", "PyPDF2"):
            try:
                mod = __import__(modname)
                reader = mod.PdfReader(str(path))
                pages = [(pg.extract_text() or "") for pg in reader.pages]
                text = "\f".join(pages)
                if text.strip():
                    meta["extractor"] = modname
                    break
            except Exception as e:  # noqa: BLE001
                meta["notes"].append(f"{modname} unavailable/failed: {type(e).__name__}")
    # 4) pdfplumber
    if not text.strip():
        try:
            import pdfplumber  # type: ignore
            with pdfplumber.open(str(path)) as pdf:
                pages = [(pg.extract_text() or "") for pg in pdf.pages]
            text = "\f".join(pages)
            if text.strip():
                meta["extractor"] = "pdfplumber"
        except Exception as e:  # noqa: BLE001
            meta["notes"].append(f"pdfplumber unavailable/failed: {type(e).__name__}")
    # 5) naive fallback: pull literal strings out of uncompressed streams
    if not text.strip():
        try:
            raw = path.read_bytes()
            chunks = re.findall(rb"\((?:\\.|[^\\()])*\)", raw)
            out = []
            for c in chunks[:200000]:
                s = c[1:-1].decode("latin-1", "ignore")
                s = s.replace("\\(", "(").replace("\\)", ")").replace("\\\\", "\\")
                if len(s) >= 2 and sum(ch.isprintable() for ch in s) / len(s) > 0.85:
                    out.append(s)
            text = " ".join(out)
            if text.strip():
                meta["extractor"] = "naive_pdf_strings"
                meta["notes"].append("naive extractor: layout/order lost, verify quotes in the real PDF")
        except Exception as e:  # noqa: BLE001
            meta["notes"].append(f"naive fallback failed: {type(e).__name__}")
    meta["pages"] = len(_pages_from_formfeed(text)) if text.strip() else 0
    return text, meta


def extract_docx(path: Path):
    meta = {"extractor": "docx_zip", "pages": 0, "notes": []}
    try:
        with zipfile.ZipFile(path) as z:
            names = [n for n in z.namelist() if n == "word/document.xml" or n.startswith("word/header") or n.startswith("word/footer")]
            parts = []
            for n in sorted(names):
                xml = z.read(n).decode("utf-8", "replace")
                xml = re.sub(r"</w:p>", "\n", xml)
                xml = re.sub(r"<w:tab[^>]*/>", "\t", xml)
                xml = re.sub(r"<w:br[^>]*/>", "\n", xml)
                text = "".join(re.findall(r"<w:t[^>]*>(.*?)</w:t>", xml, flags=re.S))
                text = html_mod.unescape(text)
                if text.strip():
                    parts.append(text)
            text = "\n".join(parts)
            return text, meta
    except Exception as e:  # noqa: BLE001
        meta["notes"].append(f"docx extraction failed: {type(e).__name__}: {e}")
        return "", meta


def strip_html(s: str) -> str:
    s = re.sub(r"(?is)<(script|style|head)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"(?i)<br\s*/?>", "\n", s)
    s = re.sub(r"(?i)</(p|div|li|tr|h[1-6]|section|article|td|th)>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html_mod.unescape(s)
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n\n", s)
    return s.strip()


def extract_text_file(path: Path):
    meta = {"extractor": None, "pages": 0, "notes": []}
    ext = path.suffix.lower()
    raw = path.read_text(encoding="utf-8", errors="replace")
    if ext in {".html", ".htm", ".xml"}:
        text = strip_html(raw) if ext in {".html", ".htm"} else raw
        meta["extractor"] = "text"
    else:
        text = raw
        meta["extractor"] = "text"
    return text, meta


def extract_any(path: Path):
    """Return (text, meta). Binary types are converted; images return '' + note."""
    ext = path.suffix.lower()
    if ext == ".pdf":
        return extract_pdf(path)
    if ext == ".docx":
        return extract_docx(path)
    if ext in TEXT_EXTS or ext == "":
        return extract_text_file(path)
    if ext in BINARY_NOTE_EXTS:
        return "", {"extractor": None, "pages": 0, "notes": [f"non-text resource ({BINARY_NOTE_EXTS[ext]})"]}
    return extract_text_file(path)


# --------------------------------------------------------------------------
# block indexing
# --------------------------------------------------------------------------
HEADING_RE = re.compile(
    r"^\s*(?:#{1,6}\s+\S|(?:\d+(?:\.\d+)*\.?\s+)[A-Z\u4e00-\u9fff][^.!?]{0,80}$|"
    r"(?:Abstract|Introduction|Background|Methods?|Materials and Methods|Results?|"
    r"Discussion|Conclusions?|References|Acknowledg(?:e)?ments?|Funding|"
    r"Conflict of Interest|Competing Interests?|Data Availability|Ethics(?: Statement| Approval)?|"
    r"Author Contributions?|Limitations?|Supplementary(?: Material)?|摘要|引言|方法|结果|讨论|结论|参考文献)\b\s*[:：]?\s*)$"
)


def _heading_of(par: str):
    p = par.strip()
    if not p or len(p) > 100:
        return None
    if p.startswith("#"):
        return p.lstrip("#").strip()
    m = HEADING_RE.match(p)
    if m:
        return p.rstrip(":：").strip()
    return None


def build_blocks(text: str, max_chars: int = 1400):
    """Split text into blocks, preserving page (form feed) and section headings."""
    blocks = []
    pages = text.split("\f")
    global_page = 0
    section = ""
    for pi, page_text in enumerate(pages, 1):
        # keep page numbering absolute; empty pages still advance numbering
        paras = re.split(r"\n\s*\n+", page_text)
        buf = []
        buf_len = 0
        para_list = []
        for raw_par in paras:
            par = raw_par.strip("\n")
            if not par.strip():
                continue
            h = _heading_of(par)
            if h is not None:
                if buf:
                    para_list.append("\n\n".join(buf))
                    buf, buf_len = [], 0
                para_list.append(("HEADING", par.strip(), h))
                continue
            # split oversized paragraph by lines then sentences
            if len(par) > max_chars:
                if buf:
                    para_list.append("\n\n".join(buf))
                    buf, buf_len = [], 0
                step = max(400, max_chars)
                for i in range(0, len(par), step):
                    piece = par[i:i + step]
                    if piece.strip():
                        para_list.append(piece.strip())
            else:
                if buf_len + len(par) > max_chars and buf:
                    para_list.append("\n\n".join(buf))
                    buf, buf_len = [], 0
                buf.append(par.strip())
                buf_len += len(par)
        if buf:
            para_list.append("\n\n".join(buf))
        for item in para_list:
            if isinstance(item, tuple):
                section = item[2]
                blocks.append({"text": item[1], "page": pi, "section": section,
                               "kind": "heading"})
            else:
                blocks.append({"text": item, "page": pi, "section": section,
                               "kind": "paragraph"})
    # assign ids and char offsets
    full = []
    cursor = 0
    out = []
    for i, b in enumerate(blocks, 1):
        txt = b["text"].strip()
        if not txt:
            continue
        start = cursor
        end = start + len(txt)
        full.append(txt)
        out.append({
            "block_id": f"b{i:04d}", "text": txt, "page": b["page"],
            "section": b["section"] or "", "kind": b["kind"],
            "char_start": start, "char_end": end,
        })
        cursor = end + 1  # separator "\n"
    return "\n".join(full), out


def detect_lang_simple(text: str) -> str:
    """Cheap script-based hint only (not authoritative)."""
    sample = text[:20000]
    counts = {
        "zh": len(re.findall(r"[\u4e00-\u9fff]", sample)),
        "ja": len(re.findall(r"[\u3040-\u30ff]", sample)),
        "ko": len(re.findall(r"[\uac00-\ud7af]", sample)),
        "ru": len(re.findall(r"[\u0400-\u04ff]", sample)),
        "ar": len(re.findall(r"[\u0600-\u06ff]", sample)),
        "latin": len(re.findall(r"[A-Za-z\u00c0-\u024f]", sample)),
    }
    if counts["ja"] >= 10:
        return "ja"
    if counts["ko"] >= 10:
        return "ko"
    if counts["zh"] >= max(10, counts["latin"] // 2):
        return "zh"
    if counts["ru"] > 20:
        return "ru"
    if counts["ar"] > 20:
        return "ar"
    return "latin-script" if counts["latin"] > 20 else "unknown"


# --------------------------------------------------------------------------
# quote normalisation / location
# --------------------------------------------------------------------------
_CURLY = {
    "\u2018": "'", "\u2019": "'", "\u201b": "'", "\u2032": "'",
    "\u201c": '"', "\u201d": '"', "\u201f": '"', "\u2033": '"',
    "\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-",
    "\u2014": "-", "\u2212": "-", "\u00ad": "",
}


def norm_with_map(s: str, lower: bool = False):
    """Unicode/whitespace/quote/dash normalisation with a map back to original offsets.

    Returns (normalised, orig_index_per_normalised_char). Whitespace runs collapse
    to one space, curly quotes/dashes become ASCII, NFKC is applied; if lower=True
    each char is lowercased (per-char so mapping stays valid).
    """
    out = []
    idx = []
    for i, ch in enumerate(s):
        n = unicodedata.normalize("NFKC", ch)
        for c in n:
            if c in _CURLY:
                c = _CURLY[c]
            if c.isspace():
                if not out or out[-1] != " ":
                    out.append(" ")
                    idx.append(i)
                continue
            if lower:
                low = c.lower()
                for lc in low:
                    out.append(lc)
                    idx.append(i)
            else:
                out.append(c)
                idx.append(i)
    return "".join(out), idx


def norm_text(s: str, lower: bool = False) -> str:
    return norm_with_map(s, lower=lower)[0].strip()


ELLIPSIS_RE = re.compile(r"\[\s*(?:\.\.\.|…)\s*\]|\.\.\.|…")


def split_ellipsis(q: str):
    parts = [p.strip() for p in ELLIPSIS_RE.split(q)]
    return [p for p in parts if p]


def locate_quote(doc: dict, quote: str, allow_ellipsis: bool = True):
    """Locate a verbatim quote inside an indexed document.

    Returns dict with status in {verbatim, verbatim_with_ellipsis, case_insensitive,
    not_found, empty} plus spans (char_start/char_end/block/page/section).
    """
    if not quote or not quote.strip():
        return {"status": "empty"}
    text = doc.get("text") or ""
    if not text:
        return {"status": "not_found", "reason": "empty document text"}
    segs = split_ellipsis(quote) if (allow_ellipsis and ELLIPSIS_RE.search(quote)) else [quote]
    if not segs:
        return {"status": "empty"}
    ntext, nmap = norm_with_map(text, lower=False)
    ltext, lmap = norm_with_map(text, lower=True)
    pos = 0
    spans = []
    match_types = []
    for seg in segs:
        nseg = norm_text(seg)
        lseg = norm_text(seg, lower=True)
        if not nseg:
            continue
        i = ntext.find(nseg, pos)
        used_map = nmap
        mt = "verbatim"
        if i < 0:
            i = ltext.find(lseg, pos)
            used_map = lmap
            mt = "case_insensitive"
        if i < 0:
            return {"status": "not_found", "segment": seg[:120], "reason": "segment not found verbatim"}
        # map normalised end back to original
        j = i + len(nseg) - 1
        o_start = used_map[i]
        o_end = used_map[min(j, len(used_map) - 1)] + 1
        block = _block_for_offset(doc, o_start)
        spans.append({
            "char_start": o_start, "char_end": o_end,
            "block_id": block.get("block_id") if block else None,
            "page": block.get("page") if block else None,
            "section": block.get("section") if block else None,
            "match_type": mt,
        })
        match_types.append(mt)
        pos = j + 1
    if not spans:
        return {"status": "empty"}
    if len(spans) == 1 and match_types[0] == "verbatim":
        status = "verbatim"
    elif len(spans) > 1 and all(m == "verbatim" for m in match_types):
        status = "verbatim_with_ellipsis"
    elif any(m == "verbatim" for m in match_types):
        status = "verbatim_with_ellipsis" if len(spans) > 1 else "case_insensitive"
    else:
        status = "case_insensitive"
    return {"status": status, "spans": spans,
            "first": spans[0], "match_types": match_types}


def _block_for_offset(doc: dict, offset: int):
    for b in doc.get("blocks", []):
        if b["char_start"] <= offset < b["char_end"]:
            return b
    # fall back: nearest block before offset
    prev = None
    for b in doc.get("blocks", []):
        if b["char_start"] <= offset:
            prev = b
    return prev


def verify_absence(doc: dict, search_terms):
    """Return (verified, matched_terms). verified=True only if none of the terms occur."""
    text = doc.get("text") or ""
    ltext = norm_text(text, lower=True)
    matched = []
    for t in search_terms or []:
        nt = norm_text(str(t), lower=True)
        if nt and nt in ltext:
            matched.append(str(t))
    return (not matched) if search_terms else False, matched


def find_snippets(doc: dict, needle: str, limit: int = 3):
    """Return up to `limit` short context snippets around an exact/normalised needle."""
    text = doc.get("text") or ""
    ntext, nmap = norm_with_map(text, lower=True)
    nn = norm_text(needle, lower=True)
    out = []
    if not nn:
        return out
    pos = 0
    while len(out) < limit:
        i = ntext.find(nn, pos)
        if i < 0:
            break
        o_start = nmap[i]
        o_end = nmap[min(i + len(nn) - 1, len(nmap) - 1)] + 1
        out.append({"char_start": o_start, "char_end": o_end,
                    "context": text[max(0, o_start - 160):min(len(text), o_end + 160)]})
        pos = i + len(nn)
    return out


# --------------------------------------------------------------------------
# input discovery
# --------------------------------------------------------------------------
def list_input_files(input_dir: Path):
    files = []
    for p in sorted(input_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(input_dir).as_posix()
        if any(part.startswith(".") for part in p.parts) or "__pycache__" in rel:
            continue
        files.append({"path": rel, "bytes": p.stat().st_size,
                      "ext": p.suffix.lower()})
    return files


def find_case_file(input_dir: Path):
    """Pick the most likely case file: /input/case.json, else top-level *.json with case_id."""
    p = input_dir / "case.json"
    if p.exists():
        return p
    cands = []
    for f in sorted(input_dir.glob("*.json")):
        try:
            d = read_json(f, {})
        except Exception:  # noqa: BLE001
            continue
        if isinstance(d, dict) and any(k in d for k in ("case_id", "caseId", "output_contract", "task_id")):
            cands.append((f.stat().st_size, f))
    if cands:
        return sorted(cands)[-1][1]
    return None


def extract_case_id(case: dict) -> str:
    if not isinstance(case, dict):
        return ""
    for k in ("case_id", "caseId", "task_id", "taskId", "id"):
        v = case.get(k)
        if isinstance(v, (str, int)) and str(v).strip():
            return str(v)
    meta = case.get("meta") or case.get("metadata")
    if isinstance(meta, dict):
        for k in ("case_id", "id", "task_id"):
            if meta.get(k):
                return str(meta[k])
    return ""


CONTRACT_KEYS = (
    "output_contract", "outputContract", "output_contracts", "required_outputs",
    "requiredOutputs", "deliverables", "outputs", "output_fields", "expected_artifacts",
)


def find_output_contract(case, path="$"):
    """Recursively look for known output-contract keys; return (contract, found_path)."""
    if isinstance(case, dict):
        for k in CONTRACT_KEYS:
            if k in case and case[k]:
                v = case[k]
                # avoid treating e.g. {"outputs": [...]} of arbitrary data as contract only if
                # it looks like field names or file names
                return v, f"{path}.{k}"
        for k, v in case.items():
            r = find_output_contract(v, f"{path}.{k}")
            if r[0] is not None:
                return r
    elif isinstance(case, list):
        for i, v in enumerate(case):
            r = find_output_contract(v, f"{path}[{i}]")
            if r[0] is not None:
                return r
    return None, None


def flatten_leaves(obj, prefix="", out=None):
    if out is None:
        out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            flatten_leaves(v, f"{prefix}.{k}" if prefix else k, out)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            flatten_leaves(v, f"{prefix}[{i}]", out)
    else:
        out.append((prefix, obj))
    return out


def collect_tables(obj, prefix="", out=None):
    """Find lists of dicts (tables) for human-readable expansion."""
    if out is None:
        out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            collect_tables(v, f"{prefix}.{k}" if prefix else k, out)
    elif isinstance(obj, list):
        if obj and all(isinstance(x, dict) for x in obj[:20]):
            cols = []
            for x in obj[:50]:
                for k in x:
                    if k not in cols:
                        cols.append(k)
            out.append({"path": prefix, "rows": len(obj), "columns": cols})
        for i, v in enumerate(obj[:200]):
            if isinstance(v, (dict, list)):
                collect_tables(v, f"{prefix}[{i}]", out)
    return out


def relevant_state_hints(case):
    """Collect honest state/coverage fields (import states, partial flags, errors)."""
    hints = []
    keys = ("import_state", "import_states", "importStatus", "import_status",
            "incremental", "partial", "complete", "completed", "not_imported",
            "pending", "errors", "status", "coverage", "available", "unavailable",
            "locale", "scope", "snapshot", "retrieved_at", "fetched_at")
    for p, v in flatten_leaves(case):
        leaf = p.split(".")[-1].split("[")[0]
        if leaf in keys and not isinstance(v, (dict, list)):
            s = str(v)
            if len(s) <= 160:
                hints.append({"path": "$." + p, "value": s})
    # cap
    return hints[:80]


# --------------------------------------------------------------------------
# output contract normalisation
# --------------------------------------------------------------------------
def normalize_contract(raw):
    """Return (mapping field -> hinted filename or '', notes list).

    Accepts dicts like {"quality_appraisal": "quality_appraisal.json"} or
    {"quality_appraisal": {"type": "file", "description": ...}} or lists of
    strings/dicts. Unknown shapes are preserved as best effort and noted.
    """
    notes = []
    mapping = {}
    if raw is None:
        return mapping, ["no output_contract found in case.json"]

    def spec_name(v):
        if isinstance(v, str):
            s = v.strip()
            if re.search(r"\.(json|md|txt|csv|html|xml|ya?ml)$", s, re.I) and len(s) < 120:
                return s
            return ""
        if isinstance(v, dict):
            for k in ("file", "filename", "path", "file_name", "artifact", "relpath"):
                if isinstance(v.get(k), str) and v[k].strip():
                    return v[k].strip()
            return ""
        return ""

    if isinstance(raw, dict):
        # possible wrapper like {"fields": {...}} / {"files": [...]}
        for wrap in ("fields", "files", "artifacts", "outputs", "contract"):
            if wrap in raw and isinstance(raw[wrap], (dict, list)) and len(raw) == 1:
                return normalize_contract(raw[wrap])
        for k, v in raw.items():
            mapping[str(k)] = spec_name(v)
    elif isinstance(raw, list):
        for i, item in enumerate(raw):
            if isinstance(item, str):
                s = item.strip()
                if re.search(r"\.(json|md|txt|csv|html|xml|ya?ml)$", s, re.I):
                    field = Path(s).stem
                    mapping[field] = s
                else:
                    mapping[s] = ""
            elif isinstance(item, dict):
                field = None
                for k in ("field", "name", "key", "id", "output", "artifact"):
                    if isinstance(item.get(k), str) and item[k].strip():
                        field = item[k].strip()
                        break
                path = spec_name(item)
                if field:
                    mapping[field] = path
                elif path:
                    mapping[Path(path).stem] = path
                else:
                    notes.append(f"output_contract[{i}] not understood: {str(item)[:100]}")
            else:
                notes.append(f"output_contract[{i}] has unsupported type {type(item).__name__}")
    else:
        notes.append(f"output_contract has unsupported type {type(raw).__name__}")
    return mapping, notes


def contract_field_for_file(field: str, mapping: dict, index: int):
    """Pick a filename for a contract field: use hinted filename or `<field>.json`."""
    hint = mapping.get(field) or ""
    if hint:
        hint = hint.replace("\\", "/").lstrip("./")
        if hint and not Path(hint).is_absolute() and ".." not in Path(hint).parts:
            return hint
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", field).strip("_") or f"output_{index}"
    if not re.search(r"\.[A-Za-z0-9]{1,5}$", safe):
        safe += ".json"
    return safe
