#!/usr/bin/env python3
"""Deterministic candidate extraction for academic-compliance review.

Scans the indexed full text(s) and emits *candidate observations* with exact quotes
or verified-absence search terms. It never decides violations: every candidate
must be disposed of by the agent in work/findings.json (`rule_dispositions`),
either as a typed finding or as no_issue / unverifiable / not_applicable / not_checked.

Writes work/rule_candidates.json, work/rule_candidates.txt
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sourcelib as S  # noqa: E402


def sentence_quote(text: str, pos: int, max_len: int = 280):
    start = 0
    for d in (".", "!", "?", "。", "！", "？", "\n"):
        i = text.rfind(d, 0, pos)
        if i > start:
            start = i + 1
    end = len(text)
    for d in (".", "!", "?", "。", "！", "？", "\n"):
        i = text.find(d, pos)
        if i != -1 and i + 1 < end:
            end = i + 1
    q = text[start:end].strip()
    if len(q) > max_len:
        lo = max(0, pos - 110)
        hi = min(len(text), pos + 150)
        q = text[lo:hi].strip()
    return q


def find_quote_around(text: str, needle: str, max_len: int = 280):
    m = re.search(re.escape(needle), text, flags=re.I)
    if not m:
        return None, None
    q = sentence_quote(text, m.start(), max_len=max_len)
    loc = None
    return q, m.start()


class Emitter:
    def __init__(self, docs):
        self.docs = {d["id"]: d for d in docs}
        self.cands = []
        self.checks = []
        self.stats = {}

    def add_quote(self, doc_id, quote, rule_code, facet, type_hint, severity_hint, basis_id,
                  rationale, rule="text_pattern", extra=None):
        if not quote:
            return
        doc = self.docs[doc_id]
        loc = S.locate_quote(doc, quote, allow_ellipsis=False)
        if loc.get("status") not in ("verbatim", "case_insensitive"):
            return
        c = {
            "candidate_id": f"RC-{len(self.cands) + 1:03d}",
            "rule_code": rule_code, "rule": rule, "facet": facet,
            "type_hint": type_hint, "severity_hint": severity_hint,
            "doc": doc_id, "quote": quote, "anchor": "text",
            "locator": {"block_id": loc["first"].get("block_id"), "page": loc["first"].get("page"),
                        "section": loc["first"].get("section")},
            "rationale": rationale, "basis_id": basis_id,
            "needs_agent_verification": True,
        }
        if extra:
            c.update(extra)
        self.cands.append(c)

    def add_absence(self, doc_id, rule_code, facet, type_hint, severity_hint, basis_id,
                    search_terms, rationale, rule="required_statement_absent", extra=None):
        doc = self.docs[doc_id]
        ok, matched = S.verify_absence(doc, search_terms)
        if not ok:
            return
        c = {
            "candidate_id": f"RC-{len(self.cands) + 1:03d}",
            "rule_code": rule_code, "rule": rule, "facet": facet,
            "type_hint": type_hint, "severity_hint": severity_hint,
            "doc": doc_id, "quote": None, "anchor": "full_text_search",
            "search_terms": search_terms, "rationale": rationale,
            "basis_id": basis_id, "needs_agent_verification": True,
        }
        if extra:
            c.update(extra)
        self.cands.append(c)


STATEMENTS = [
    # code, facet, type_hint, severity, basis, searches, human_only?, animal_only?, trial_only?
    ("MISSING-ETHICS", "ethics", "norm_violation", "major", "NORM-ETH-01",
     ["ethic", "irb", "institutional review board", "ethics committee", "ethics approval",
      "ethical approval", "伦理", "伦理委员会", "伦理审查"], {"human": True}),
    ("MISSING-CONSENT", "ethics", "norm_violation", "major", "NORM-ETH-02",
     ["informed consent", "written consent", "consent was obtained", "知情同意", "consent"], {"human": True}),
    ("MISSING-ANIMAL-ETHICS", "ethics", "norm_violation", "major", "NORM-ETH-03",
     ["animal ethics", "animal welfare", "ethical approval for animal", "iacuc", "动物伦理", "animal care and use"],
     {"animal": True}),
    ("MISSING-REGISTRATION", "ethics", "norm_violation", "major", "NORM-REG-01",
     ["clinicaltrials.gov", "isrctn", "chictr", "trial registration", "registration number",
      "registered at", "注册号", "临床试验注册"],
     {"trial": True}),
    ("MISSING-COI", "academic_integrity", "norm_violation", "major", "NORM-COI-01",
     ["conflict of interest", "competing interests", "conflicts of interest", "competing interest",
      "declare no conflict", "利益冲突", "利益声明"]),
    ("MISSING-FUNDING", "academic_integrity", "norm_violation", "minor", "NORM-FUND-01",
     ["funding", "funded by", "this work was supported", "grant", "资助", "基金项目"]),
    ("MISSING-DATA-AVAILABILITY", "privacy_data", "norm_violation", "minor", "NORM-DATA-01",
     ["data availability", "data are available", "data availability statement", "data can be obtained",
      "data are deposited", "数据可用性", "数据获取"]),
    ("MISSING-AUTHOR-CONTRIB", "academic_integrity", "suggestion", "info", "NORM-AUTH-01",
     ["author contributions", "author contribution", "credit", "作者贡献"]),
    ("MISSING-LIMITATIONS", "methods", "suggestion", "info", "NORM-STR-01",
     ["limitation", "limitations", "局限性"]),
    ("MISSING-REPORTING-GUIDELINE", "methods", "suggestion", "info", "NORM-STR-01",
     ["consort", "strobe", "prisma", "stard", "arrive", "care checklist", "coreq", "reporting guideline",
      "报告规范"]),
]


def detect_design(text_l: str):
    human = bool(re.search(r"\b(participants?|patients?|subjects?|volunteers?|adults?|children|cohort|human)\b", text_l))
    trial = bool(re.search(r"\b(randomi[sz]ed|randomly assigned|randomi[sz]ation|clinical trial|controlled trial)\b", text_l))
    animal = bool(re.search(r"\b(mice|mouse|rats?|murine|animals?|zebrafish|pig|pigs|rabbits?)\b", text_l)) and not re.search(
        r"\bno (animals|animal experiments)\b", text_l)
    systematic = bool(re.search(r"\b(systematic review|meta-analysis|meta analysis)\b", text_l))
    return {"human": human, "trial": trial, "animal": animal, "systematic_review": systematic}


def split_references(doc):
    """Return (body_text, ref_text, ref_block_start)."""
    text = doc["text"]
    ref_start = None
    for b in doc["blocks"]:
        sec = (b.get("section") or "").strip().lower()
        first = b["text"].strip().split("\n")[0].strip().lower()
        if re.fullmatch(r"(references?|reference list|bibliography|literature cited|参考文献)", sec) or \
                re.fullmatch(r"(references?|reference list|bibliography|参考文献)[:：]?", first):
            ref_start = b["char_start"]
            break
    if ref_start is None:
        return text, "", None
    return text[:ref_start], text[ref_start:], ref_start


def expand_nums(spec: str):
    out = []
    for part in re.split(r"[,;\s]+", spec.strip()):
        part = part.strip()
        if not part:
            continue
        m = re.fullmatch(r"(\d+)\s*[-–—]\s*(\d+)", part)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if 0 < a <= b <= 200 and b - a <= 40:
                out.extend(range(a, b + 1))
        elif part.isdigit():
            n = int(part)
            if n <= 300:
                out.append(n)
    return out


def check_doc(em: Emitter, doc):
    did = doc["id"]
    text = doc["text"]
    tl = text.lower()
    secs = " ".join((b.get("section") or "") for b in doc["blocks"]).lower()
    is_full = len(text) > 2500 or bool(re.search(r"\b(methods?|results?|discussion|introduction|references?)\b", secs + " " + tl[:3000]))
    design = detect_design(tl)
    stats = em.stats.setdefault(did, {"chars": len(text), "full_text_like": is_full, "design": design})
    if not is_full:
        stats["skipped"] = "short/abstract-like text: statement-level checks skipped"
        return

    # ---- required statements ----
    for item in STATEMENTS:
        code, facet, type_hint, sev, basis, terms = item[:6]
        cond = item[6] if len(item) > 6 else {}
        if cond:
            if cond.get("human") and not design["human"]:
                continue
            if cond.get("animal") and not design["animal"]:
                continue
            if cond.get("trial") and not design["trial"]:
                continue
        # a broad keyword "consent"/"funding" may appear in an unrelated sentence; verify with
        # multiple specific terms: absence only if ALL terms are missing
        ok, matched = S.verify_absence(doc, terms)
        if ok:
            em.add_absence(did, code, facet, type_hint, sev, basis, terms,
                           f"no statement matching any of {terms} was found in the full text; "
                           f"confirm whether the statement exists in a title page/cover letter or is genuinely missing")

    # ---- citations ----
    body, ref_text, ref_start = split_references(doc)
    stats["has_references_section"] = bool(ref_text)
    ref_nums = set()
    ref_lines = {}
    for m in re.finditer(r"(?m)^\s*\[?(\d{1,3})[\]\.]\s+(.*)$", ref_text):
        n = int(m.group(1))
        ref_nums.add(n)
        ref_lines[n] = m.group(0).strip()
    # numbered in-text citations in body
    cit_nums = set()
    cit_specs = []
    for m in re.finditer(r"\[([0-9][0-9,\-\u2013\s]*)\]", body):
        nums = expand_nums(m.group(1))
        if nums:
            cit_nums.update(nums)
            cit_specs.append((m.start(), m.group(0), nums))
    stats["reference_numbers"] = sorted(ref_nums)
    stats["cited_numbers"] = sorted(cit_nums)
    if ref_nums and cit_nums:
        for n in sorted(cit_nums - ref_nums)[:5]:
            # find first in-text occurrence of [n]
            pat = re.compile(r"\[[^\]]*\b" + str(n) + r"\b[^\]]*\]")
            m = pat.search(body)
            if m:
                q = sentence_quote(text, m.start())
                em.add_quote(did, q, "CITATION-WITHOUT-REFERENCE", "citation", "norm_violation", "minor",
                             "NORM-CITE-01",
                             f"in-text citation [{n}] has no matching numbered entry in the reference list "
                             f"(reference numbers present: {sorted(ref_nums)})", rule="citation_mapping")
    if ref_nums and cit_nums:
        for n in sorted(ref_nums - cit_nums)[:5]:
            line = ref_lines.get(n)
            if not line:
                continue
            q = sentence_quote(text, text.find(line) if text.find(line) >= 0 else ref_start, max_len=240)
            em.add_quote(did, q, "REFERENCE-NEVER-CITED", "citation", "suggestion", "info", "NORM-CITE-01",
                         f"reference [{n}] appears in the reference list but no in-text citation of [{n}] was found",
                         rule="reference_cited")
    # author-year citations (only if no numbered list detected)
    if not ref_nums and ref_text:
        body_l = body
        surnames = set()
        for m in re.finditer(r"\(([A-Z][A-Za-z\-']+(?:\s+et al\.?)?(?:,\s*|\s+)(?:19|20)\d{2}[a-z]?(?:;\s*[A-Z][A-Za-z\-']+(?:\s+et al\.?)?(?:,\s*|\s+)(?:19|20)\d{2}[a-z]?)*)\)", body_l):
            for part in m.group(1).split(";"):
                mm = re.match(r"\s*([A-Z][A-Za-z\-']+)", part)
                if mm:
                    surnames.add(mm.group(1))
        for m in re.finditer(r"([A-Z][A-Za-z\-']+)\s+(?:et al\.?)?\s*\((?:19|20)\d{2}\)", body_l):
            surnames.add(m.group(1))
        stats["cited_surnames"] = sorted(surnames)
        for sn in sorted(surnames):
            if sn.lower() not in ref_text.lower():
                q, pos = find_quote_around(text, sn)
                if q and pos is not None:
                    em.add_quote(did, q, "CITATION-WITHOUT-REFERENCE", "citation", "norm_violation", "minor",
                                 "NORM-CITE-01",
                                 f"author-year citation '{sn}' not found in the reference list",
                                 rule="citation_mapping")
        ref_surnames = set()
        for m in re.finditer(r"(?m)^\s*([A-Z][A-Za-z\-']+)[,.\s]", ref_text):
            ref_surnames.add(m.group(1))
        for sn in sorted(ref_surnames - surnames):
            m = re.search(re.escape(sn), ref_text)
            if m and sn.lower() not in body_l.lower():
                start = ref_start + m.start() if ref_start is not None else m.start()
                q = sentence_quote(text, start, max_len=240)
                em.add_quote(did, q, "REFERENCE-NEVER-CITED", "citation", "suggestion", "info", "NORM-CITE-01",
                             f"reference entry starting with '{sn}' was not matched to any in-text author-year citation",
                             rule="reference_cited")
    if cit_nums and not ref_text:
        first = cit_specs[0][0]
        q = sentence_quote(text, first)
        em.add_quote(did, q, "NO-REFERENCES-SECTION", "citation", "evidence_insufficient", "major",
                     "NORM-CITE-01",
                     "in-text numbered citations exist but no references section was found in the text "
                     "(may be in a separate file/supplement: check before concluding)",
                     rule="citation_mapping")

    # ---- reference metadata verification (external) ----
    dois = re.findall(r"10\.\d{4,9}/[^\s,;\]\)]+", ref_text or text)
    stats["doi_like_count"] = len(dois)
    if dois:
        first_doi = dois[0].rstrip(".")
        q, pos = find_quote_around(text, first_doi, max_len=240)
        if q:
            em.add_quote(did, q, "REFERENCE-METADATA-NEEDS-EXTERNAL-CHECK", "citation", "pending_review", "info",
                         "NORM-CITE-03",
                         f"found {len(dois)} DOI-like identifiers (first: {first_doi}); external metadata/DOI "
                         "resolution is not possible offline — verify or mark pending review",
                         rule="reference_metadata_external")

    # ---- sample size consistency (abstract vs methods) ----
    def n_nums(blocks):
        out = []
        for b in blocks:
            for m in re.finditer(r"(?:^|[^A-Za-z])(?:N|n)\s*=\s*(\d{1,6})\b|(\d{1,6})\s+(?:participants?|patients?|subjects?|adults?|children|volunteers?|mice|rats?)\b",
                                 b["text"], flags=re.I):
                num = int(m.group(1) or m.group(2))
                if num > 0:
                    out.append((num, m.start() + b["char_start"], b["text"]))
        return out

    abs_blocks = [b for b in doc["blocks"] if "abstract" in (b.get("section") or "").lower() or
                  re.match(r"(?i)^abstract\b", b["text"].strip())]
    if not abs_blocks:
        abs_blocks = doc["blocks"][:1]
    meth_blocks = [b for b in doc["blocks"] if re.search(r"method|material|participant|patients|study design|population",
                                                          (b.get("section") or "").lower())]
    abs_nums = n_nums(abs_blocks)
    meth_nums = n_nums(meth_blocks) if meth_blocks else []
    stats["abstract_n"] = sorted({n for n, _, _ in abs_nums})
    stats["methods_n"] = sorted({n for n, _, _ in meth_nums})
    if abs_nums and meth_nums:
        meth_set = {n for n, _, _ in meth_nums}
        # only compare the largest abstract number (normally the total sample size) to the
        # methods/participant numbers; group sizes in the abstract are not expected to match
        n = max(n for n, _, _ in abs_nums)
        if n not in meth_set:
            # exact quote containing the number in the abstract
            m = re.search(r"(?:N|n)\s*=\s*" + str(n) + r"\b|" + str(n) + r"\s+(?:participants?|patients?|subjects?|adults?|children|volunteers?)",
                          text, flags=re.I)
            q = sentence_quote(text, m.start()) if m else None
            if q:
                em.add_quote(did, q, "SAMPLE-SIZE-INCONSISTENT", "facts", "factual_error", "major",
                             "NORM-FACT-01",
                             f"abstract reports n={n} but the methods/participant section reports "
                             f"{sorted(meth_set)}; confirm whether these refer to different denominators",
                             rule="numeric_consistency", extra={"related_numbers": sorted(meth_set)})

    # ---- p-value vs confidence interval consistency ----
    for sent in re.split(r"(?<=[.!?。！？])\s+", text):
        if len(sent) > 1200:
            continue
        pm = re.search(r"\bp\s*([<>=])\s*(0?\.\d+)", sent)
        cim = re.search(r"(?:95\s*%|95%)?\s*CI[:\s]*[\[(]?\s*(-?\d+(?:\.\d+)?)\s*(?:,|to|–|-|至)\s*(-?\d+(?:\.\d+)?)", sent)
        if not (pm and cim):
            continue
        pval = float(pm.group(2))
        p_op = pm.group(1)
        sig_p = (pval < 0.05) if p_op in ("<", "=") else (pval < 0.05)
        if p_op == ">":
            sig_p = False
        lo, hi = float(cim.group(1)), float(cim.group(2))
        excludes0 = lo > 0 or hi < 0
        if (sig_p and not excludes0) or ((not sig_p) and excludes0):
            q = sent.strip()
            if q and S.locate_quote(doc, q, allow_ellipsis=False).get("status") in ("verbatim", "case_insensitive"):
                em.add_quote(did, q, "P_VALUE_CI_MISMATCH", "statistics", "factual_error", "major",
                             "NORM-STAT-01",
                             f"p value {pm.group(0)} and CI [{lo}, {hi}] are inconsistent about statistical "
                             "significance (approximate check; confirm exact test/CI type)",
                             rule="numeric_consistency")

    # ---- possible duplicate text ----
    long_blocks = [b for b in doc["blocks"] if len(b["text"].strip()) >= 150]
    seen_norm = {}
    for b in long_blocks:
        key = re.sub(r"\s+", " ", b["text"].strip().lower())
        if key in seen_norm:
            q = b["text"].strip()[:240]
            em.add_quote(did, q, "DUPLICATE-TEXT-INTERNAL", "academic_integrity", "pending_review", "minor",
                         "NORM-DUP-01",
                         f"paragraph text is repeated within the same document (first occurrence block "
                         f"{seen_norm[key]}); check whether this is intentional (e.g., abstract/Significance) "
                         "or duplicated content", rule="duplicate_text")
            break
        seen_norm[key] = b["block_id"]

    # ---- figure/table attribution ----
    captions = []
    for m in re.finditer(r"(?im)^\s*(Figure|Fig\.?|Table|图|表)\s*\d+\s*[.:：]?.{0,240}", text):
        captions.append((m.start(1), m.group(0).strip()))
    stats["caption_count"] = len(captions)
    if captions:
        attr_terms = re.compile(r"(adapted|reproduced|modified from|permission|copyright|©|cc by|creative commons|licen[cs]e|来源|授权|许可|转载|from .{0,40}(et al\.?|20\d\d))", re.I)
        attributed = [c for _, c in captions if attr_terms.search(c)]
        if not attributed:
            pos = captions[0][0]
            q = sentence_quote(text, pos, max_len=240)
            em.add_quote(did, q, "FIGURE-ATTRIBUTION-CHECK", "copyright", "pending_review", "minor",
                         "NORM-COPY-01",
                         "figure/table captions contain no source/permission/licence statement; verify whether "
                         "any asset is third-party (if original, this is a no-issue)", rule="asset_attribution")

    # ---- PII / emails ----
    emails = sorted(set(re.findall(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", text)))
    stats["emails"] = emails[:5]
    for eml in emails[:3]:
        q, pos = find_quote_around(text, eml, max_len=240)
        if q:
            is_corr = bool(re.search(r"(corresponding|correspondence|通讯作者|联系人)", text[max(0, pos - 200):pos + 50], flags=re.I))
            em.add_quote(did, q, "PII-EMAIL-CHECK", "privacy_data", "suggestion", "info", "NORM-PRIV-01",
                         "email address found in the manuscript"
                         + (" (corresponding-author contact — normal practice, not a privacy violation by itself)"
                            if is_corr else " (verify it is an author contact and not a participant identifier)"),
                         rule="pii_scan")
    for m in re.finditer(r"(?i)\b(patient|subject|participant)\s+(?:id|identifier|number)\s*[:=]\s*([A-Za-z0-9\-]{3,})", text):
        q = sentence_quote(text, m.start())
        em.add_quote(did, q, "PII-PARTICIPANT-ID-CHECK", "privacy_data", "pending_review", "major",
                     "NORM-PRIV-01", "participant identifier appears in the text; confirm consent and whether "
                     "it must be removed/pseudonymised", rule="pii_scan")

    # ---- placeholder text ----
    ph = re.search(r"\b(TODO|TBD|FIXME)\b|\[insert[^\]]*\]|待补|XXX", text)
    if ph:
        q = sentence_quote(text, ph.start())
        em.add_quote(did, q, "PLACEHOLDER-TEXT", "submission", "pending_review", "major", "NORM-ITAL-01",
                     "placeholder/unfinished text found in the manuscript", rule="placeholder")

    # ---- overclaim language (suggestion only) ----
    abs_concl = " ".join(b["text"] for b in doc["blocks"]
                         if re.search(r"abstract|conclusion|discussion", (b.get("section") or "").lower())) or text[:1200]
    oc = re.search(r"\b(proves?|proven|unprecedented|first ever|first time|breakthrough|cures?|revolutionary)\b|首次|突破性|证明了",
                   abs_concl, flags=re.I)
    if oc:
        txt_pos = text.find(oc.group(0))
        if txt_pos >= 0:
            q = sentence_quote(text, txt_pos)
            em.add_quote(did, q, "OVERCLAIM-LANGUAGE", "facts", "suggestion", "info", "NORM-FACT-01",
                         "strong/overclaiming wording found in abstract/conclusion; consider hedging to match "
                         "the evidence (suggestion, not misconduct)", rule="overclaim")

    # ---- word count stats ----
    stats["words"] = len(re.findall(r"[A-Za-z0-9]+|[\u4e00-\u9fff]", text))
    stats["references"] = len(ref_nums) if ref_nums else (len(re.findall(r"(?m)^\s*\S", ref_text)) if ref_text else 0)


def cross_doc_duplicates(em: Emitter):
    docs = list(em.docs.values())
    if len(docs) < 2:
        return
    seen = {}
    for d in docs:
        for b in d["blocks"]:
            if len(b["text"].strip()) < 200:
                continue
            key = re.sub(r"\s+", " ", b["text"].strip().lower())
            if key in seen and seen[key] != d["id"]:
                other_doc, other_block = seen[key]
                q = b["text"].strip()[:240]
                em.add_quote(d["id"], q, "POSSIBLE-DUPLICATE-ACROSS-DOCUMENTS", "academic_integrity",
                             "pending_review", "major", "NORM-DUP-01",
                             f"the same paragraph text also appears in {other_doc} {other_block}; check for "
                             "duplicate submission/reused text and whether it is disclosed",
                             rule="cross_document_duplicate")
                return
            seen.setdefault(key, (d["id"], b["block_id"]))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--docs", default="", help="comma-separated doc ids to limit scanning")
    a = ap.parse_args()
    work = Path(a.work)
    idx = S.read_json(work / "source_index.json", None)
    if idx is None:
        print("RESULT: FAIL — work/source_index.json not found; run extract_docs.py first")
        return 1
    docs = idx.get("documents", [])
    if a.docs:
        keep = {x.strip() for x in a.docs.split(",") if x.strip()}
        docs = [d for d in docs if d["id"] in keep]
    em = Emitter(docs)
    for d in docs:
        if len((d.get("text") or "").strip()) < 80:
            continue
        try:
            check_doc(em, d)
        except Exception as e:  # noqa: BLE001
            em.checks.append({"doc": d["id"], "error": f"{type(e).__name__}: {e}"})
    cross_doc_duplicates(em)

    counts = {}
    for c in em.cands:
        counts[c["rule_code"]] = counts.get(c["rule_code"], 0) + 1
    out = {
        "generated_at": S.now_iso(),
        "note": "Candidates only. Every candidate must be dispositioned in work/findings.json "
                "(`rule_dispositions`); do not treat a candidate as a confirmed violation without reading the text.",
        "documents_scanned": [d["id"] for d in docs],
        "stats": em.stats,
        "checks_executed": [
            "required_statement_absence (human/trial/animal conditional)",
            "numbered + author-year citation/reference mapping",
            "reference metadata external verification (flag only)",
            "sample-size numeric consistency abstract vs methods",
            "p-value vs CI approximate consistency",
            "internal & cross-document duplicate text",
            "figure/table attribution presence",
            "email/participant-identifier PII scan",
            "placeholder text, overclaim language",
        ],
        "candidate_counts": counts,
        "candidates": em.cands,
    }
    S.write_json(work / "rule_candidates.json", out)

    lines = ["# rule candidates (machine-generated; verify before classifying)", ""]
    lines.append(f"docs scanned: {out['documents_scanned']}")
    lines.append(f"candidates: {len(em.cands)}  counts: {counts}")
    lines.append("")
    for c in em.cands:
        lines.append(f"## {c['candidate_id']} [{c['rule_code']}] doc={c['doc']} facet={c['facet']} "
                     f"type_hint={c['type_hint']} severity_hint={c['severity_hint']} basis={c['basis_id']}")
        if c.get("quote"):
            lines.append(f"quote: {c['quote']}")
            lines.append(f"locator: {c.get('locator')}")
        else:
            lines.append(f"absence search_terms: {c.get('search_terms')}")
        lines.append(f"rationale: {c['rationale']}")
        lines.append("")
    (work / "rule_candidates.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("DOCS_SCANNED:", out["documents_scanned"])
    print("CANDIDATES:", len(em.cands), counts)
    for c in em.cands:
        print(f"  {c['candidate_id']} {c['rule_code']} [{c['doc']}] {c['facet']} "
              f"{('quote=' + c['quote'][:70]) if c.get('quote') else ('terms=' + ','.join(c.get('search_terms', [])[:4]))}")
    if em.checks:
        print("CHECK_ERRORS:", em.checks)
    print("WROTE:", work / "rule_candidates.json", "|", work / "rule_candidates.txt")
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
