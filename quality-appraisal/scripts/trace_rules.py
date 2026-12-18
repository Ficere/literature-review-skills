#!/usr/bin/env python3
"""Validation rules for work/retrieval_trace.json (search + screening + gaps)."""
from __future__ import annotations

import json
import re

DECISIONS = {"include", "exclude", "borderline"}
VERSIONS = {"original", "translation", "abstract_only", "duplicate", "preprint",
            "published", "accepted_manuscript", "unknown"}
PARTIAL_WORDS = ("partial", "incomplete", "not_imported", "not imported", "未完成",
                 "部分", "增量", "pending", "only imported", "not yet")


def _norm_doi(s: str) -> str:
    s = str(s or "").strip().lower()
    s = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", s)
    return s.strip().rstrip("/")


def _collect_dois(cand: dict):
    out = []
    for k in ("doi", "DOI", "dois"):
        v = cand.get(k)
        if isinstance(v, str) and v.strip():
            out.append(v)
        elif isinstance(v, list):
            out.extend([x for x in v if isinstance(x, str) and x.strip()])
    ids = cand.get("identifiers")
    if isinstance(ids, dict) and isinstance(ids.get("doi"), str):
        out.append(ids["doi"])
    return out


def hints_indicate_partial(hints) -> bool:
    """Interpret state_hints conservatively: only explicit incomplete states count."""
    for h in hints or []:
        if not isinstance(h, dict):
            continue
        path = str(h.get("path", "")).lower()
        leaf = path.split(".")[-1].split("[")[0]
        val = str(h.get("value", "")).strip().lower()
        if leaf in ("partial", "incomplete", "not_imported", "notimported", "pending"):
            if val in ("true", "yes", "1") or val not in ("false", "no", "0", "none", ""):
                if val not in ("false", "no", "0", "none", ""):
                    return True
        elif leaf in ("import_state", "import_states", "importstatus", "import_status",
                      "incremental", "coverage", "status", "state"):
            if any(w in val for w in ("partial", "incomplete", "in_progress", "pending",
                                      "not_imported", "not imported", "incremental", "failed",
                                      "error", "missing")):
                return True
        elif leaf == "errors":
            if val not in ("none", "0", "", "false", "no", "[]", "{}"):
                return True
    return False


def normalise_candidates(trace: dict):
    cands = trace.get("candidates")
    if cands is None:
        cands = trace.get("candidate_set") or trace.get("results") or []
    if not isinstance(cands, list):
        return []
    out = []
    for i, c in enumerate(cands):
        if not isinstance(c, dict):
            continue
        c = dict(c)
        c.setdefault("candidate_id", c.get("id") or c.get("record_id") or f"C{i + 1:03d}")
        out.append(c)
    return out


def validate_retrieval_trace(trace, raw_haystack: str, doc_ids: set, evidence_ids: set,
                             manifest: dict | None = None):
    """Return (errors, warnings, candidates_normalised)."""
    errors, warnings = [], []
    if not isinstance(trace, dict):
        return ["retrieval_trace must be a JSON object"], warnings, []
    rq = str(trace.get("research_question") or trace.get("question") or "").strip()
    if len(rq) < 8:
        errors.append("retrieval_trace.research_question is required (and must state the question/scope)")
    scope = trace.get("scope")
    if not scope or (isinstance(scope, (list, dict, str)) and len(scope) == 0):
        errors.append("retrieval_trace.scope is required (sources/languages/date range/inclusion criteria)")
    queries = trace.get("queries") or trace.get("search_queries") or []
    if not isinstance(queries, list) or not queries:
        errors.append("retrieval_trace.queries must be a non-empty list (query text, source, provenance)")
    else:
        for i, q in enumerate(queries):
            if not isinstance(q, dict):
                errors.append(f"queries[{i}] must be an object")
                continue
            text = str(q.get("query") or q.get("text") or q.get("query_string") or "").strip()
            if not text:
                errors.append(f"queries[{i}] has no query text")
            if not str(q.get("source") or q.get("database") or "").strip():
                errors.append(f"queries[{i}] has no source/database")
            if not str(q.get("provenance") or q.get("executed_at") or q.get("origin") or "").strip():
                errors.append(f"queries[{i}] has no provenance (which input response / organizer-local source)")
            if q.get("executed") is False and not str(q.get("error") or q.get("status") or q.get("note") or "").strip():
                errors.append(f"queries[{i}] executed=false must record error/status/note")
    cands = normalise_candidates(trace)
    ids = [str(c.get("candidate_id")) for c in cands]
    if len(ids) != len(set(ids)):
        errors.append("candidate_id values must be unique")
    id_set = set(ids)
    hay = (raw_haystack or "").lower()
    for c in cands:
        cid = c.get("candidate_id")
        for key in ("source", "source_locator"):
            if not str(c.get(key) or "").strip():
                errors.append(f"candidate {cid}: missing {key}")
        if not str(c.get("title") or "").strip():
            mf = [str(x).lower() for x in (c.get("missing_fields") or [])]
            if "title" not in mf:
                errors.append(f"candidate {cid}: empty title must be declared in missing_fields")
        lang = str(c.get("language") or c.get("language_of_body") or "").strip()
        if not lang:
            errors.append(f"candidate {cid}: language/language_of_body is required (use 'unknown' if unidentified)")
        ver = str(c.get("version") or c.get("version_type") or "").strip()
        if not ver:
            errors.append(f"candidate {cid}: version is required (original/translation/abstract_only/duplicate/preprint/unknown)")
        elif ver not in VERSIONS:
            warnings.append(f"candidate {cid}: non-standard version {ver!r} (prefer one of {sorted(VERSIONS)})")
        dec = str(c.get("decision") or "").strip().lower()
        if dec not in DECISIONS:
            errors.append(f"candidate {cid}: decision must be one of {sorted(DECISIONS)}")
        if len(str(c.get("rationale") or "").strip()) < 8:
            errors.append(f"candidate {cid}: rationale (relevance/screening basis) is required (>=8 chars)")
        if c.get("relevance") in (None, ""):
            errors.append(f"candidate {cid}: relevance is required (high/medium/low or 0-1 score)")
        doc_hint = c.get("doc") or c.get("doc_id")
        if doc_hint and doc_hint not in doc_ids:
            errors.append(f"candidate {cid}: doc {doc_hint!r} not in source_index")
        for ev in c.get("evidence") or []:
            if str(ev) not in evidence_ids:
                errors.append(f"candidate {cid}: evidence ref {ev!r} not in evidence.json")
        for d in _collect_dois(c):
            nd = _norm_doi(d)
            if nd and nd not in hay:
                errors.append(f"candidate {cid}: DOI {d!r} does not occur anywhere in the input files "
                              f"(do not fabricate identifiers; add missing_fields instead)")
    dups = trace.get("duplicates")
    if dups is None:
        dups = trace.get("dedup") or trace.get("duplicate_groups") or []
    if not isinstance(dups, list):
        errors.append("retrieval_trace.duplicates must be a list")
        dups = []
    used_views = set()
    for i, g in enumerate(dups):
        if not isinstance(g, dict):
            errors.append(f"duplicates[{i}] must be an object")
            continue
        views = g.get("views") or g.get("records") or g.get("candidate_ids") or []
        if not isinstance(views, list) or len(views) < 2:
            errors.append(f"duplicates[{i}] needs >=2 views (candidate ids)")
            continue
        for v in views:
            if str(v) not in id_set:
                errors.append(f"duplicates[{i}]: view {v!r} not a candidate id")
            if str(v) in used_views:
                errors.append(f"duplicates[{i}]: view {v!r} appears in more than one duplicate group")
            used_views.add(str(v))
        canon = g.get("canonical") or g.get("canonical_view")
        if canon and str(canon) not in [str(v) for v in views]:
            errors.append(f"duplicates[{i}]: canonical {canon!r} must be one of its views")
        if not str(g.get("basis") or g.get("reason") or "").strip():
            errors.append(f"duplicates[{i}]: basis for merging views is required")
    gaps = trace.get("gaps")
    if gaps is None:
        gaps = trace.get("status_notes") or trace.get("missing") or []
    if not isinstance(gaps, list):
        errors.append("retrieval_trace.gaps must be a list (may be empty)")
        gaps = []
    if not cands and not gaps:
        errors.append("no candidates found: gaps must explain the empty result (no_result/permission/api_error/not_imported)")
    for i, g in enumerate(gaps):
        if isinstance(g, dict):
            if not str(g.get("type") or g.get("kind") or "").strip():
                errors.append(f"gaps[{i}] needs a type")
            if not str(g.get("detail") or g.get("description") or g.get("note") or "").strip():
                errors.append(f"gaps[{i}] needs a detail description")
        elif not str(g).strip():
            errors.append(f"gaps[{i}] is empty")
    limits = trace.get("limits")
    if not isinstance(limits, list) or not limits:
        errors.append("retrieval_trace.limits must be a non-empty list (scope/coverage/uncertainty)")
    cov = trace.get("coverage")
    if cov is None:
        warnings.append("retrieval_trace.coverage missing — add claimed_sources/completed_sources/complete")
    elif isinstance(cov, dict):
        claimed = cov.get("claimed_sources") or cov.get("sources") or []
        completed = cov.get("completed_sources") or cov.get("completed") or []
        not_comp = cov.get("not_completed_sources") or cov.get("not_completed") or []
        if claimed and isinstance(claimed, list):
            gaps_text = json.dumps(gaps, ensure_ascii=False).lower()
            missing = [s for s in claimed
                       if s not in completed and s not in not_comp
                       and not any(str(s).lower() in str(nc).lower() for nc in not_comp)
                       and str(s).lower() not in gaps_text]
            if missing:
                errors.append(f"coverage: claimed sources not accounted for: {missing}")
        if cov.get("claimed_languages"):
            for s in cov["claimed_languages"]:
                if s not in completed and s not in not_comp and not any(
                        isinstance(g, dict) and s in str(g.get("detail", "") + g.get("type", "")) for g in gaps):
                    warnings.append(f"coverage: claimed language {s!r} neither completed nor listed in gaps")
    else:
        errors.append("retrieval_trace.coverage must be an object")

    # honest partial-state handling from input hints
    partial_flag = hints_indicate_partial((manifest or {}).get("state_hints", []))
    if partial_flag:
        cov = cov if isinstance(cov, dict) else {}
        statement = json.dumps([trace.get("limits"), gaps, cov], ensure_ascii=False).lower()
        if cov.get("complete") is True:
            errors.append("input state hints indicate partial/incomplete data, but coverage.complete is true")
        if not any(w in statement for w in PARTIAL_WORDS):
            errors.append("input state hints indicate partial/incomplete data: state that limitation in "
                          "limits/gaps/coverage (do not claim complete coverage)")
    return errors, warnings, cands
