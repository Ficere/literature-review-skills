#!/usr/bin/env python3
"""Shared helpers for the deep-research evidence synthesis skill (stdlib only).

normalize_text() is the single implementation used both when storing source
blocks and when verifying a quote/claim against them, so line wraps, NBSP,
ligatures, curly quotes and soft hyphenation never cause false negatives.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from pathlib import Path

TEXT_EXTS = {".md", ".markdown", ".txt", ".text", ".rst", ".json", ".jsonl",
             ".csv", ".tsv", ".yaml", ".yml", ".xml", ".html", ".htm",
             ".bib", ".ris", ".tex", ".log"}
BINARY_DOC_EXTS = {".pdf", ".docx", ".doc", ".pptx", ".xlsx"}


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path, default=None):
    p = Path(path)
    if not p.is_file():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return default


def write_json(path, obj):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


def write_text(path, text):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def _fix_hyphenation(t: str) -> str:
    # "inter-\nvention" -> "intervention"; keep real hyphens followed by a space.
    t = re.sub(r"(?<=[A-Za-z])-\s*\n\s*(?=[a-z])", "", t)
    return t


def normalize_text(text: str, *, lower: bool = True) -> str:
    if not text:
        return ""
    t = str(text)
    t = unicodedata.normalize("NFKC", t)
    t = t.replace("\u00ad", "")
    t = _fix_hyphenation(t)
    for a, b in (("\u2018", "'"), ("\u2019", "'"), ("\u201c", '"'), ("\u201d", '"'),
                 ("\u2010", "-"), ("\u2011", "-"), ("\u2012", "-"), ("\u2013", "-"),
                 ("\u2014", "-"), ("\u2212", "-"), ("\u00a0", " "), ("\u202f", " "),
                 ("\u2009", " "), ("\u200b", ""), ("\ufeff", "")):
        t = t.replace(a, b)
    t = re.sub(r"\s+", " ", t).strip()
    return t.lower() if lower else t


def quote_in_text(quote: str, text: str) -> bool:
    q = normalize_text(quote)
    if not q or len(q) < 3:
        return False
    return q in normalize_text(text)


def fmt_locator(locator: str) -> str:
    return locator


NUMBER_RE = re.compile(r"(?<![\w.])(\d+(?:[.,]\d+)?)\s*(%|percent|fold|×|x\b)?", re.I)


def numeric_tokens(text: str) -> list[str]:
    """Extract numeric tokens (as written) for a lightweight grounding check."""
    out = []
    for m in NUMBER_RE.finditer(str(text)):
        tok = m.group(1).replace(",", "")
        out.append(tok)
    return out


def number_in_text(num: str, text: str) -> bool:
    n = num.replace(",", "").strip()
    if not n:
        return False
    t = normalize_text(text)
    # exact numeric token, allowing 1,234 style separators in source
    pat = r"(?<![\d.])" + re.escape(n) + r"(?![\d])"
    if re.search(pat, t):
        return True
    if re.search(r"(?<![\d.])" + re.escape(n) + r"0+(?![\d])", t):
        return True
    return False


def chunk_text(text: str, max_chars: int = 1100) -> list[str]:
    """Split text into paragraph-aligned blocks of at most ~max_chars."""
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    if not paras:
        paras = [ln.strip() for ln in text.splitlines() if ln.strip()]
    blocks, cur = [], ""
    for p in paras:
        if not cur:
            cur = p
        elif len(cur) + len(p) + 2 <= max_chars:
            cur = cur + "\n\n" + p
        else:
            blocks.append(cur)
            cur = p
    if cur:
        blocks.append(cur)
    # hard-split any oversized block on sentence boundaries
    final = []
    for b in blocks:
        while len(b) > max_chars:
            cut = b.rfind(". ", 0, max_chars - 200)
            if cut < 200:
                cut = max_chars - 200
            final.append(b[:cut + 1].strip())
            b = b[cut + 1:].strip()
        if b:
            final.append(b)
    return final


def slug(s: str, n: int = 48) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "-", str(s)).strip("-").lower()
    return s[:n] or "item"
