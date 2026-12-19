#!/usr/bin/env python3
"""Cross-lingual retrieval helpers (stdlib only): tokenisation with offsets,
accent-insensitive matching, language detection, DOI normalisation, question extraction."""
from __future__ import annotations

import re
import unicodedata

TOKEN_RE = re.compile(r"[A-Za-z\u00c0-\u024f\u1e00-\u1eff]+|\d+|[\u4e00-\u9fff]|[\u3040-\u30ff\uac00-\ud7af]")

STOPWORDS = {
    "pt": """de que não em para com uma os no se na por mais as dos como mas foi ao ele das tem à seu sua ou ser quando muito há nos já está eu também só pelo pela até isso ela entre era depois sem mesmo aos ter seus quem nas me esse eles estão você tinha foram essa num nem suas meu às minha têm numa pelos elas havia seja qual será nós tenho lhe deles essas esses pelas este fosse dele tu te vocês vos outros outras outro outra""",
    "en": """the of and to in is that for it as was with be by on not he i this are or his from at which but have an they you were one all we can her has there been if more when will would who so no their its our than then them these those such may also into over under between through during about against""",
    "es": """de la que el en y a los del se las por un para con no una su al lo como más pero sus le ya o este sí porque esta entre cuando muy sin sobre también me hasta hay donde quien desde todo nos durante todos uno les ni contra otros ese eso ante ellos e esto mí antes algunos qué unos yo otro él tanto esa estos mucho quienes nada muchos cual poco ella estar algunas algo nosotros""",
    "fr": """le de un être et à il avoir ne se que pour dans ce son une sur au avec eux du en pas qui par plus ne vous ou la nous comme leur mais si cette sans aussi aux des les est sont été ont fait par leur""",
    "de": """der die und in den von zu das mit sich des auf für ist im dem nicht ein eine als auch es an werden aus er hat dass sie nach wird bei einer um am sind noch wie einem über einen so zum war haben nur oder aber vor zur bis mehr durch man sein wurde sei""",
    "it": """di che e la il un a per in una è non con si da come più del della al le dei gli ma anche lo nel se ne alla agli delle dei suoi loro questo questa essere sono stato""",
    "nl": """de het een van en in is dat op te zijn met voor niet aan er ook als maar om bij door naar uit over onder tussen na sinds tot""",
}

SCRIPT_RANGES = [
    ("zh", r"[\u4e00-\u9fff]"),
    ("ja", r"[\u3040-\u30ff]"),
    ("ko", r"[\uac00-\ud7af]"),
    ("ru", r"[\u0400-\u04ff]"),
    ("ar", r"[\u0600-\u06ff]"),
    ("el", r"[\u0370-\u03ff]"),
    ("he", r"[\u0590-\u05ff]"),
    ("hi", r"[\u0900-\u097f]"),
    ("th", r"[\u0e00-\u0e7f]"),
]

LANG_NAMES = {
    "pt": "Portuguese", "en": "English", "es": "Spanish", "fr": "French", "de": "German",
    "it": "Italian", "nl": "Dutch", "zh": "Chinese", "ja": "Japanese", "ko": "Korean",
    "ru": "Russian", "ar": "Arabic", "el": "Greek", "he": "Hebrew", "hi": "Hindi",
    "th": "Thai", "sv": "Swedish", "da": "Danish", "no": "Norwegian", "fi": "Finnish",
    "pl": "Polish", "tr": "Turkish", "unknown": "unknown",
}


def strip_accents(s: str) -> str:
    n = unicodedata.normalize("NFD", s)
    return "".join(c for c in n if unicodedata.category(c) != "Mn")


def norm_token(s: str) -> str:
    s = strip_accents(s).lower()
    return s


def tokens_with_spans(text: str):
    out = []
    for m in TOKEN_RE.finditer(text or ""):
        out.append((norm_token(m.group(0)), m.group(0), m.start(), m.end()))
    return out


def tokens(text: str):
    return [t[0] for t in tokens_with_spans(text)]


def token_match(a: str, b: str) -> bool:
    if not a or not b:
        return False
    if a == b:
        return True
    if len(a) >= 5 and len(b) >= 5 and (a.startswith(b) or b.startswith(a)):
        return True
    # CJK single characters match exactly only
    return False


def find_phrase(text: str, phrase: str):
    """Find a phrase in text (accent/case/plural tolerant via token prefix matching).
    Returns dict {found, quote, char_start, char_end, matched_tokens} or {found: False}."""
    ptoks = tokens(phrase)
    if not ptoks:
        return {"found": False}
    tt = tokens_with_spans(text)
    nt = [t[0] for t in tt]
    for i in range(0, len(nt) - len(ptoks) + 1):
        ok = True
        for j, p in enumerate(ptoks):
            if not token_match(nt[i + j], p):
                ok = False
                break
        if ok:
            start = tt[i][2]
            end = tt[i + len(ptoks) - 1][3]
            return {"found": True, "quote": text[start:end], "char_start": start,
                    "char_end": end, "matched_tokens": [tt[i + j][1] for j in range(len(ptoks))]}
    return {"found": False}


def detect_language(text: str):
    """Return {lang, confidence, evidence}. Heuristic and explicit about uncertainty."""
    sample = text or ""
    counts = {}
    for lang, pat in SCRIPT_RANGES:
        counts[lang] = len(re.findall(pat, sample))
    # CJK: han characters may be Chinese or Japanese; kana presence disambiguates
    if counts["ja"] >= 5:
        return {"lang": "ja", "confidence": "high", "evidence": f"kana chars={counts['ja']}"}
    if counts["ko"] >= 5:
        return {"lang": "ko", "confidence": "high", "evidence": f"hangul chars={counts['ko']}"}
    if counts["zh"] >= max(8, counts["ja"] * 2):
        return {"lang": "zh", "confidence": "high", "evidence": f"han chars={counts['zh']}"}
    for lang in ("ru", "ar", "el", "he", "hi", "th"):
        if counts[lang] >= 8:
            return {"lang": lang, "confidence": "high", "evidence": f"script chars={counts[lang]}"}
    words = [w for w in tokens(sample) if len(w) >= 2]
    if len(words) < 5:
        return {"lang": "unknown", "confidence": "low",
                "evidence": f"too few words ({len(words)}) for reliable language detection"}
    scores = {}
    for lang, sw in STOPWORDS.items():
        sws = set(sw.split())
        hits = sum(1 for w in words if w in sws)
        scores[lang] = hits / len(words)
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    best, best_score = ranked[0]
    second, second_score = ranked[1]
    if best_score < 0.03:
        return {"lang": "unknown", "confidence": "low",
                "evidence": f"no stopword signal; scores={ {k: round(v, 3) for k, v in ranked[:3]} }"}
    margin = best_score - second_score
    conf = "high" if (margin >= 0.06 and best_score >= 0.10) else ("medium" if margin >= 0.02 else "low")
    return {"lang": best, "confidence": conf,
            "evidence": f"stopword_ratio {best}={best_score:.3f} vs {second}={second_score:.3f}; "
                        f"words={len(words)}"}


def normalize_doi(s: str) -> str:
    s = str(s or "").strip().lower()
    s = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", s)
    return s.strip().rstrip("/")


def extract_case_questions(case):
    """Best-effort discovery of research questions from arbitrary case.json shapes."""
    out = []

    def item(q, keypath):
        if isinstance(q, str) and q.strip():
            out.append({"question_id": f"Q{len(out) + 1}", "question": q.strip(),
                        "source_language": "", "target_languages": [], "known_item_hints": {},
                        "schema_path": keypath})
            return
        if not isinstance(q, dict):
            return
        text = ""
        for k in ("question", "question_text", "text", "query", "prompt", "research_question", "title"):
            if isinstance(q.get(k), str) and q[k].strip():
                text = q[k].strip()
                break
        if not text:
            return
        qid = ""
        for k in ("question_id", "id", "qid", "key", "name"):
            if q.get(k) not in (None, ""):
                qid = str(q[k])
                break
        src = ""
        for k in ("source_language", "source_lang", "language", "lang", "from_language"):
            if isinstance(q.get(k), str) and q[k].strip():
                src = q[k].strip().lower()
                break
        targets = []
        for k in ("target_languages", "target_langs", "targets", "to_languages", "languages"):
            v = q.get(k)
            if isinstance(v, list):
                targets = [str(x).strip().lower() for x in v if isinstance(x, (str, int))]
                break
            if isinstance(v, str) and v.strip():
                targets = [x.strip().lower() for x in re.split(r"[,;/]", v) if x.strip()]
                break
        hints = {}
        for k in ("known_item", "known_item_hints", "hint", "target", "answer", "expected", "target_item"):
            v = q.get(k)
            if isinstance(v, dict):
                hints.update({kk: vv for kk, vv in v.items() if isinstance(vv, (str, int, float))})
        for k in ("hint_title", "hint_doi", "hint_authors", "hint_year"):
            if q.get(k) not in (None, ""):
                hints[k.replace("hint_", "")] = q[k]
        out.append({"question_id": qid or f"Q{len(out) + 1}", "question": text,
                    "source_language": src, "target_languages": targets,
                    "known_item_hints": hints, "schema_path": keypath})

    def walk(o, path="$"):
        if isinstance(o, dict):
            for k, v in o.items():
                kl = str(k).lower()
                if kl in ("research_questions", "questions", "research_question_list") and isinstance(v, list):
                    for i, q in enumerate(v[:50]):
                        item(q, f"{path}.{k}[{i}]")
                elif kl == "research_question" and isinstance(v, str):
                    item(v, f"{path}.{k}")
                elif isinstance(v, (dict, list)):
                    walk(v, f"{path}.{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o[:100]):
                if isinstance(v, (dict, list)):
                    walk(v, f"{path}[{i}]")

    if isinstance(case, (dict, list)):
        walk(case)
    # de-duplicate by question text
    seen, res = set(), []
    for q in out:
        key = q["question"].strip().lower()
        if key not in seen:
            seen.add(key)
            res.append(q)
    return res
