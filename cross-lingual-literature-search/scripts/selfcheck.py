#!/usr/bin/env python3
"""End-to-end self-check on a synthetic cross-lingual known-item case.

Runs probe_env -> discover_input -> extract_docs -> build_views -> version_map ->
build_queries -> corpus_search -> (agent writes candidates.json) -> validate_results ->
assemble_outputs -> validate_outputs, then negative tests.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import sourcelib as S  # noqa: E402

FAILS = []
CHECKS = 0


def check(cond, msg):
    global CHECKS
    CHECKS += 1
    if not cond:
        FAILS.append(msg)
        print("  FAIL:", msg)
    else:
        print("  ok:", msg)


def run(cmd, expect=0):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([sys.executable] + [str(x) for x in cmd], capture_output=True, text=True, env=env)
    if p.returncode != expect:
        print("---- command failed:", " ".join(str(x) for x in cmd))
        print(p.stdout[-5000:])
        print(p.stderr[-2000:])
    return p


def read(path, default=None):
    return S.read_json(path, default)


def write(path, obj):
    S.write_json(path, obj)


def make_term_table():
    return {
        "case_id": "SELF-XLING-01",
        "questions": [
            {"question_id": "Q1", "source_language": "pt", "target_languages": ["en"]},
            {"question_id": "Q2", "source_language": "en", "target_languages": ["pt"]},
            {"question_id": "Q3", "source_language": "pt", "target_languages": ["en"]},
        ],
        "concepts": [
            {
                "concept_id": "C1", "source_term": "inativação fotodinâmica", "source_language": "pt",
                "aliases": ["fotodinâmica"],
                "translations": {"en": [
                    {"term": "photodynamic inactivation", "type": "exact", "provenance": "provided_parallel_text",
                     "confidence": "high", "back_translation": "inativação fotodinâmica",
                     "note": "parallel title/abstract of the publisher translation V2"},
                    {"term": "photodynamic therapy", "type": "broader", "provenance": "dictionary",
                     "confidence": "medium", "semantic_risk": "medium",
                     "back_translation": "terapia fotodinâmica",
                     "note": "broader umbrella term; used only as an expansion and checked by back-translation"}
                ]},
                "false_friends": [
                    {"term": "inactivation photodynamic", "language": "en",
                     "why_not": "word-for-word calque; English literature uses 'photodynamic inactivation'"}
                ]
            },
            {
                "concept_id": "C2", "source_term": "biofilme", "source_language": "pt",
                "aliases": ["biofilmes"],
                "translations": {"en": [
                    {"term": "biofilm", "type": "exact", "provenance": "provided_parallel_text",
                     "confidence": "high", "back_translation": "biofilme"},
                    {"term": "biofilms", "type": "exact", "provenance": "provided_parallel_text",
                     "confidence": "high", "back_translation": "biofilmes"}
                ]},
                "false_friends": []
            },
            {
                "concept_id": "C3", "source_term": "Candida albicans", "source_language": "pt",
                "aliases": ["C. albicans"],
                "translations": {"en": [
                    {"term": "Candida albicans", "type": "exact", "provenance": "provided_parallel_text",
                     "confidence": "high", "back_translation": "Candida albicans",
                     "note": "binomial name is unchanged across languages"},
                    {"term": "C. albicans", "type": "abbreviation", "provenance": "provided_parallel_text",
                     "confidence": "high", "back_translation": "Candida albicans"}
                ]},
                "false_friends": []
            },
            {
                "concept_id": "C4", "source_term": "azul de metileno", "source_language": "pt",
                "aliases": [],
                "translations": {"en": [
                    {"term": "methylene blue", "type": "exact", "provenance": "provided_parallel_text",
                     "confidence": "high", "back_translation": "azul de metileno"},
                    {"term": "methylthioninium chloride", "type": "near_synonym", "provenance": "dictionary",
                     "confidence": "medium", "semantic_risk": "medium",
                     "back_translation": "cloreto de metiltionínio"}
                ]},
                "false_friends": [
                    {"term": "methyl blue", "language": "en",
                     "why_not": "different dye (acid blue 93), not methylene blue; would cause false positives"}
                ]
            },
            {
                "concept_id": "C5", "source_term": "terapia fotodinâmica antimicrobiana", "source_language": "pt",
                "aliases": ["terapia fotodinâmica"],
                "translations": {"en": [
                    {"term": "antimicrobial photodynamic therapy", "type": "exact",
                     "provenance": "provided_parallel_text", "confidence": "high",
                     "back_translation": "terapia fotodinâmica antimicrobiana"},
                    {"term": "aPDT", "type": "abbreviation", "provenance": "provided_parallel_text",
                     "confidence": "high", "back_translation": "terapia fotodinâmica antimicrobiana"},
                    {"term": "antimicrobial photodynamic inactivation", "type": "near_synonym",
                     "provenance": "dictionary", "confidence": "medium", "semantic_risk": "medium",
                     "back_translation": "inativação fotodinâmica antimicrobiana"}
                ]},
                "false_friends": []
            },
            {
                "concept_id": "C6", "source_term": "fotossensibilizador", "source_language": "pt",
                "aliases": ["fotossensibilizadores"],
                "translations": {"en": [
                    {"term": "photosensitizer", "type": "exact", "provenance": "provided_parallel_text",
                     "confidence": "high", "back_translation": "fotossensibilizador"},
                    {"term": "photosensitiser", "type": "exact", "provenance": "dictionary",
                     "confidence": "medium", "back_translation": "fotossensibilizador",
                     "note": "British spelling variant"}
                ]},
                "false_friends": [
                    {"term": "photosynthesis", "language": "en",
                     "why_not": "look-alike of 'fotossíntese'; unrelated process, would retrieve plant papers"}
                ]
            },
            {
                "concept_id": "C7", "source_term": "biofilmes orais", "source_language": "pt",
                "aliases": ["biofilme oral", "biofilme oral multiespécies"],
                "translations": {"en": [
                    {"term": "oral biofilms", "type": "exact", "provenance": "provided_parallel_text",
                     "confidence": "high", "back_translation": "biofilmes orais"},
                    {"term": "oral biofilm", "type": "exact", "provenance": "provided_parallel_text",
                     "confidence": "high", "back_translation": "biofilme oral"},
                    {"term": "multispecies oral biofilms", "type": "near_synonym",
                     "provenance": "provided_parallel_text", "confidence": "medium",
                     "semantic_risk": "low", "back_translation": "biofilmes orais multiespécies"}
                ]},
                "false_friends": []
            },
        ],
        "gaps": [],
        "notes": "Synthetic term table for self-check; translations are taken from the synthetic parallel views or declared dictionary knowledge."
    }


def make_candidates():
    scope = {
        "corpus": "organizer-local snapshot: 6 views of 3 works provided in case.json (no live remote coverage)",
        "sources": ["case.json views (organizer-local corpus)"],
        "languages": ["pt", "en"],
        "date_range": "2020-2022 (as provided)",
        "inclusion_criteria": ["view belongs to the known work asked about", "requested language/version view"],
        "exclusion_criteria": ["duplicate views (merged, not counted as a separate answer)",
                               "lexical-overlap hits from a different work"],
    }
    results = [
        {"result_id": "R1", "question_id": "Q1", "view_id": "V1", "work_id": "W1",
         "title": "Inativação fotodinâmica de biofilmes de Candida albicans com azul de metileno: um estudo in vitro sintético",
         "title_translation": "Photodynamic inactivation of Candida albicans biofilms with methylene blue: a synthetic English translation of Silva & Costa (2022)",
         "authors": "Silva A, Costa B", "year": 2022, "doi": "10.5555/synth.pt.0001",
         "source": "Revista Sintética de Microbiologia", "source_locator": "case.json#views[0]",
         "url": "https://example.org/synth/pt/0001",
         "language_of_metadata": "pt", "language_of_body": "pt", "version": "original", "is_original": True,
         "attribution": "Artigo original, Revista Sintética de Microbiologia (Silva & Costa, 2022)",
         "match_terms": [
             {"term": "inativação fotodinâmica", "lang": "pt", "where": "title",
              "quote": "Inativação fotodinâmica de biofilmes de Candida albicans com azul de metileno"},
             {"term": "biofilme", "lang": "pt", "where": "body",
              "quote": "biofilmes de Candida albicans"}
         ],
         "relevance": "high", "score": 1.0, "decision": "include",
         "rationale": "Portuguese original full text: title/DOI match the known-item hint and all Portuguese query terms occur in title/body; work W1.",
         "back_translation": {"performed": False, "back_translation": "", "verdict": "not_needed",
                              "note": "No low/medium-confidence or risky term used for this match."},
         "missing_fields": [], "notes": ""},
        {"result_id": "R2", "question_id": "Q1", "view_id": "V2", "work_id": "W1",
         "title": "Photodynamic inactivation of Candida albicans biofilms with methylene blue: a synthetic English translation of Silva & Costa (2022)",
         "title_translation": "（原文为葡萄牙语；标题译文为已发表英文译本题名）",
         "authors": "Silva A, Costa B", "year": 2022, "doi": "10.5555/synth.en.0001",
         "source": "Synthetic Journal of Photobiology (publisher translation)", "source_locator": "case.json#views[1]",
         "url": "https://example.org/synth/en/0001",
         "language_of_metadata": "en", "language_of_body": "en", "version": "translation", "is_original": False,
         "attribution": "Publisher full translation of Silva & Costa (2022), Revista Sintética de Microbiologia",
         "match_terms": [
             {"term": "photodynamic inactivation", "lang": "en", "where": "title",
              "quote": "Photodynamic inactivation of Candida albicans biofilms with methylene blue"},
             {"term": "methylene blue", "lang": "en", "where": "title", "quote": "with methylene blue"}
         ],
         "relevance": "high", "score": 0.95, "decision": "include",
         "rationale": "Published full English translation of the Portuguese original (explicit translation_of=V1); attribution preserved; counted within the same work W1, not as a new work.",
         "back_translation": {"performed": False, "back_translation": "", "verdict": "not_needed",
                              "note": "Matched terms are high-confidence parallel-text equivalents."},
         "missing_fields": [], "notes": ""},
        {"result_id": "R3", "question_id": "Q2", "view_id": "V3", "work_id": "W2",
         "title": "Antimicrobial photodynamic therapy of oral biofilms: a synthetic in vitro study",
         "title_translation": "Terapia fotodinâmica antimicrobiana de biofilmes orais: um estudo in vitro sintético",
         "authors": "Nguyen C, Patel D", "year": 2021, "doi": "10.5555/synth.en.0002",
         "source": "Synthetic Journal of Oral Microbiology", "source_locator": "case.json#views[2]",
         "url": "https://example.org/synth/en/0002",
         "language_of_metadata": "en", "language_of_body": "en", "version": "original", "is_original": True,
         "attribution": "Original article, Synthetic Journal of Oral Microbiology (Nguyen & Patel, 2021)",
         "match_terms": [
             {"term": "antimicrobial photodynamic therapy", "lang": "en", "where": "title",
              "quote": "Antimicrobial photodynamic therapy of oral biofilms"},
             {"term": "oral biofilms", "lang": "en", "where": "title", "quote": "oral biofilms"},
             {"term": "photodynamic therapy", "lang": "en", "where": "title", "quote": "photodynamic therapy"}
         ],
         "relevance": "high", "score": 1.0, "decision": "include",
         "rationale": "English original full text; known-item title/DOI match; the broader query term 'photodynamic therapy' is documented and back-translation-checked.",
         "back_translation": {
             "performed": True, "back_translation": "terapia fotodinâmica",
             "verdict": "same_meaning",
             "note": "Broader term 'photodynamic therapy' back-translates to 'terapia fotodinâmica'; same domain meaning confirmed; the result is anchored by the exact title match 'Antimicrobial photodynamic therapy of oral biofilms'."
         },
         "missing_fields": [], "notes": ""},
        {"result_id": "R4", "question_id": "Q2", "view_id": "V4", "work_id": "W2",
         "title": "Terapia fotodinâmica antimicrobiana de biofilmes orais: um estudo in vitro sintético (resumo em português)",
         "title_translation": "Antimicrobial photodynamic therapy of oral biofilms: a synthetic in vitro study (Portuguese abstract)",
         "authors": "Nguyen C, Patel D", "year": 2021, "doi": "10.5555/synth.pt.0002",
         "source": "Synthetic Journal of Oral Microbiology (resumo traduzido)", "source_locator": "case.json#views[3]",
         "url": "https://example.org/synth/pt/0002",
         "language_of_metadata": "pt", "language_of_body": "pt", "version": "abstract_only", "is_original": False,
         "attribution": "Resumo traduzido do artigo original de Nguyen & Patel (2021)",
         "match_terms": [
             {"term": "terapia fotodinâmica antimicrobiana", "lang": "pt", "where": "title",
              "quote": "Terapia fotodinâmica antimicrobiana de biofilmes orais"},
             {"term": "azul de metileno", "lang": "pt", "where": "abstract",
              "quote": "O azul de metileno foi usado como fotossensibilizador"}
         ],
         "relevance": "high", "score": 0.9, "decision": "include",
         "rationale": "Portuguese abstract-only translation of the English original (explicit translation_of=V3 and abstract_only flag); included as the requested Portuguese view but evidence is limited to the abstract.",
         "back_translation": {"performed": False, "back_translation": "", "verdict": "not_needed",
                              "note": "Source-language Portuguese terms matched directly."},
         "missing_fields": ["full_text"], "notes": "abstract-only view; conduct/design details not available here."},
        {"result_id": "R5", "question_id": "Q3", "view_id": "V5", "work_id": "W3",
         "title": "Methylene blue-mediated photodynamic inactivation of multispecies oral biofilms (synthetic example)",
         "title_translation": "Inativação fotodinâmica mediada por azul de metileno de biofilmes orais multiespécies (exemplo sintético)",
         "authors": "Garcia E, Kim F", "year": 2020, "doi": "10.5555/synth.en.0003",
         "source": "Synthetic Biofilm Letters", "source_locator": "case.json#views[4]",
         "url": "https://example.org/synth/en/0003",
         "language_of_metadata": "en", "language_of_body": "en", "version": "original", "is_original": True,
         "attribution": "Original article, Synthetic Biofilm Letters (Garcia & Kim, 2020)",
         "match_terms": [
             {"term": "photodynamic inactivation", "lang": "en", "where": "title",
              "quote": "Methylene blue-mediated photodynamic inactivation of multispecies oral biofilms"},
             {"term": "methylene blue", "lang": "en", "where": "title",
              "quote": "Methylene blue-mediated photodynamic inactivation"}
         ],
         "relevance": "high", "score": 1.0, "decision": "include",
         "rationale": "English original full text; title/DOI match the known-item hint; duplicate view V6 belongs to the same work and is merged.",
         "back_translation": {"performed": False, "back_translation": "", "verdict": "not_needed",
                              "note": "High-confidence parallel-text equivalents matched in the title."},
         "missing_fields": [], "notes": ""},
        {"result_id": "R6", "question_id": "Q3", "view_id": "V6", "work_id": "W3",
         "title": "Methylene blue-mediated photodynamic inactivation of multispecies oral biofilms (synthetic example)",
         "title_translation": "",
         "authors": "Garcia E, Kim F", "year": 2020, "doi": "10.5555/synth.en.0003",
         "source": "Synthetic Biofilm Letters (duplicate record in aggregator)", "source_locator": "case.json#views[5]",
         "url": "https://example.org/synth/en/0003",
         "language_of_metadata": "en", "language_of_body": "en", "version": "duplicate", "is_original": False,
         "attribution": "Original article, Synthetic Biofilm Letters (Garcia & Kim, 2020); duplicate record",
         "match_terms": [],
         "relevance": "low", "score": 1.0, "decision": "exclude",
         "rationale": "Explicit duplicate record of V5 (same DOI 10.5555/synth.en.0003, is_duplicate=true, duplicate_of=V5); merged into work W3 and not counted as a separate answer.",
         "back_translation": {"performed": False, "back_translation": "", "verdict": "not_needed", "note": ""},
         "missing_fields": [], "notes": ""},
        {"result_id": "R7", "question_id": "Q1", "view_id": "V4", "work_id": "W2",
         "title": "Terapia fotodinâmica antimicrobiana de biofilmes orais: um estudo in vitro sintético (resumo em português)",
         "title_translation": "",
         "authors": "Nguyen C, Patel D", "year": 2021, "doi": "10.5555/synth.pt.0002",
         "source": "Synthetic Journal of Oral Microbiology (resumo traduzido)", "source_locator": "case.json#views[3]",
         "url": "https://example.org/synth/pt/0002",
         "language_of_metadata": "pt", "language_of_body": "pt", "version": "abstract_only", "is_original": False,
         "attribution": "Resumo traduzido do artigo original de Nguyen & Patel (2021)",
         "match_terms": [
             {"term": "terapia fotodinâmica antimicrobiana", "lang": "pt", "where": "title",
              "quote": "Terapia fotodinâmica antimicrobiana de biofilmes orais"}
         ],
         "relevance": "low", "score": 0.55, "decision": "exclude",
         "rationale": "Lexical overlap on Portuguese query terms but this is the Portuguese abstract of a different work (W2, oral biofilms, Nguyen & Patel), not the Candida albicans known item asked in Q1; excluded as query-drift false positive.",
         "back_translation": {"performed": False, "back_translation": "", "verdict": "not_needed", "note": ""},
         "missing_fields": ["full_text"], "notes": ""},
    ]
    return {
        "case_id": "SELF-XLING-01",
        "search_scope": scope,
        "questions": [
            {"question_id": "Q1", "status": "answered",
             "interpretation": "Known-item, pt->en: locate the Portuguese original (V1/W1) and its published English full translation (V2/W1) on photodynamic inactivation of Candida albicans biofilms with methylene blue; reject the lexically similar Portuguese abstract of another work (V4/W2).",
             "query_ids": ["Q1-pt", "Q1-en"], "result_ids": ["R1", "R2", "R7"], "notes": ""},
            {"question_id": "Q2", "status": "answered",
             "interpretation": "Known-item, en->pt: locate the English original (V3/W2) and its Portuguese abstract-only version (V4/W2) on antimicrobial photodynamic therapy of oral biofilms.",
             "query_ids": ["Q2-en", "Q2-pt"], "result_ids": ["R3", "R4"], "notes": ""},
            {"question_id": "Q3", "status": "answered",
             "interpretation": "Known-item, pt->en: locate the English original (V5/W3) and identify the explicit duplicate record (V6/W3); the duplicate is merged into W3 and excluded from the answer.",
             "query_ids": ["Q3-pt", "Q3-en"], "result_ids": ["R5", "R6"], "notes": ""},
        ],
        "results": results,
        "coverage": {"complete": True, "views_total": 6, "unique_works": 3, "duplicate_views": 1},
        "gaps": [],
        "limits": [
            "Only the organizer-local corpus of 6 views (3 works) was searched; no live remote coverage, no unseen-language coverage, and no claim of latest publication or global novelty.",
            "Language/version labels rely on provided metadata plus heuristic detection; spot-check before external reuse.",
            "Synthetic self-check example; not a formal case result.",
        ],
        "notes": "Synthetic example run; all identifiers, titles and texts are fictional.",
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    a = ap.parse_args()
    base = Path(a.work) / "_selfcheck"
    if base.exists():
        shutil.rmtree(base)
    base.mkdir(parents=True)
    case = base / "case"
    shutil.copytree(ROOT / "examples" / "synthetic_case", case)
    work = base / "work"
    out = base / "output"

    p = run([HERE / "probe_env.py", "--work", work, "--input", case])
    check(p.returncode == 0 and (work / "env.json").exists(), "probe_env writes env.json")
    p = run([HERE / "discover_input.py", "--input", case, "--work", work])
    man = read(work / "input_manifest.json", {})
    check(man.get("case_id") == "SELF-XLING-01", "discover_input finds case_id")
    check("term_table" in (man.get("output_contract") or {}), "discover_input extracts output_contract")
    p = run([HERE / "extract_docs.py", "--input", case, "--work", work])
    mats = read(work / "materials.json", {})
    ids = [d["id"] for d in mats.get("documents", [])]
    check(p.returncode == 0 and ids == ["D1", "D2", "D3", "D4", "D5", "D6"], f"extract_docs indexes 6 view docs (got {ids})")
    recs = read(work / "records.json", {}).get("records", [])
    check(len(recs) == 6, f"records.json harvests 6 records (got {len(recs)})")
    p = run([HERE / "build_views.py", "--work", work])
    vdoc = read(work / "views.json", {})
    check(p.returncode == 0 and len(vdoc.get("views", [])) == 6 and vdoc["counts"]["with_doc"] == 6,
          "build_views joins 6 views to their docs")
    vids = [v["view_id"] for v in vdoc.get("views", [])]
    check(vids == ["V1", "V2", "V3", "V4", "V5", "V6"], f"view ids as expected (got {vids})")
    vmap = {v["view_id"]: v for v in vdoc.get("views", [])}
    check(vmap["V1"]["body_language_inferred"]["lang"] == "pt", "V1 language inferred as Portuguese")
    check(vmap["V2"]["body_language_inferred"]["lang"] == "en", "V2 language inferred as English")
    check(vmap["V4"]["abstract_only_declared"] and vmap["V6"]["is_duplicate_declared"],
          "abstract-only and duplicate declarations carried into views")

    p = run([HERE / "version_map.py", "--work", work])
    vm = read(work / "version_map.json", {})
    works = {w["work_id"]: w for w in vm.get("works", [])}
    check(p.returncode == 0 and len(works) == 3, f"version_map groups 6 views into 3 works (got {len(works)})")
    check(works["W1"]["views"] == ["V1", "V2"], f"W1 = V1+V2 via translation_of (got {works.get('W1', {}).get('views')})")
    check(works["W2"]["views"] == ["V3", "V4"], f"W2 = V3+V4 (got {works.get('W2', {}).get('views')})")
    check(works["W3"]["views"] == ["V5", "V6"], f"W3 = V5+V6 via duplicate_of/DOI (got {works.get('W3', {}).get('views')})")
    check(vm["counts"]["duplicate_views"] == 1 and vm["counts"]["unique_works"] == 3,
          f"counts: unique_works=3, duplicate_views=1 (got {vm['counts']})")
    check(works["W1"]["canonical_view"] == "V1", "canonical view for W1 is the original V1")
    check(works["W2"]["canonical_view"] == "V3", "canonical view for W2 is the original V3")
    check(works["W3"]["canonical_view"] == "V5", "canonical view for W3 is the original V5, not the duplicate V6")

    write(work / "term_table.json", make_term_table())
    p = run([HERE / "build_queries.py", "--work", work])
    qdoc = read(work / "queries.json", {})
    qids = [q["query_id"] for q in qdoc.get("queries", [])]
    check(p.returncode == 0 and len(qids) == 6, f"build_queries generates 6 per-language queries (got {qids})")
    check(set(qids) == {"Q1-pt", "Q1-en", "Q2-en", "Q2-pt", "Q3-pt", "Q3-en"}, "query ids cover source+target languages")
    q1en = next((q for q in qdoc["queries"] if q["query_id"] == "Q1-en"), {})
    check("photodynamic inactivation" in q1en.get("query", "") and "methylene blue" in q1en.get("query", ""),
          "Q1-en query expands to English equivalents")
    check("inactivation photodynamic" in (q1en.get("excluded_false_friends") or []),
          "false friend excluded from the English query")
    check(all(q.get("provenance") for q in qdoc["queries"]), "queries record translation provenance")

    p = run([HERE / "corpus_search.py", "--work", work])
    hits = read(work / "search_hits.json", {})
    hit_by_q = {}
    for h in hits.get("hits", []):
        hit_by_q.setdefault(h["query_id"], []).append(h["view_id"])
    check(p.returncode == 0 and hits.get("hits"), f"corpus_search produces hits ({len(hits.get('hits', []))})")
    check("V1" in hit_by_q.get("Q1-pt", []), "Q1-pt retrieves V1")
    check("V2" in hit_by_q.get("Q1-en", []), "Q1-en retrieves V2")
    check("V3" in hit_by_q.get("Q2-en", []), "Q2-en retrieves V3")
    check("V4" in hit_by_q.get("Q2-pt", []), "Q2-pt retrieves V4")
    check("V5" in hit_by_q.get("Q3-en", []), "Q3-en retrieves V5")
    ki = {x["question_id"]: x for x in hits.get("known_item", [])}
    check(any(m["view_id"] == "V1" and m["known_item_score"] == 1.0 for m in ki.get("Q1", {}).get("matched_views", [])),
          "known-item DOI hint matches V1 with score 1.0")

    write(work / "candidates.json", make_candidates())
    p = run([HERE / "validate_results.py", "--work", work, "--input", case])
    check(p.returncode == 0 and "RESULT: PASS" in p.stdout, "validate_results passes on valid candidates")
    cv = read(work / "candidates.validated.json", {})
    comp = cv.get("computed_coverage", {})
    check(len(cv.get("results", [])) == 7 and comp.get("results_included") == 5,
          f"7 results, 5 included (got {len(cv.get('results', []))}/{comp.get('results_included')})")
    check(comp.get("unique_works") == 3 and comp.get("included_unique_works") == 3,
          f"3 unique works, 3 included works (got {comp.get('unique_works')}/{comp.get('included_unique_works')})")
    check(comp.get("duplicate_views") == 1, "duplicate_views computed = 1")
    check(all(not i["missing_languages"] for i in comp["questions"].values()), "all target languages covered")
    ev = read(work / "evidence.json", {})
    check(ev.get("counts", {}).get("verbatim", 0) == 12, f"12 matched-term quotes resolved (got {ev.get('counts')})")
    r3 = next((r for r in cv["results"] if r["result_id"] == "R3"), {})
    check(r3.get("risk_terms") and r3["back_translation"].get("verdict") == "same_meaning",
          "R3 records risky term + back-translation same_meaning")

    p = run([HERE / "assemble_outputs.py", "--input", case, "--work", work, "--output", out])
    check(p.returncode == 0 and "RESULT: PASS" in p.stdout, "assemble_outputs passes and prints RESULT: PASS")
    res = read(out / "result.json", {})
    check(res.get("case_id") == "SELF-XLING-01" and res.get("status") == "ok",
          f"result.json case_id and status=ok (got {res.get('status')})")
    for fn in ("term_table.json", "queries.json", "version_map.json", "candidates.json",
               "backtranslation_checks.json", "evidence.json", "search_report.md"):
        check((out / fn).exists(), f"output {fn} written")
    bts = read(out / "backtranslation_checks.json", {})
    check(bts.get("counts", {}).get("performed") == 1 and bts["counts"].get("same_meaning") == 1,
          f"backtranslation_checks records 1 performed/same_meaning (got {bts.get('counts')})")
    cd = read(out / "candidates.json", {})
    check(cd.get("summary", {}).get("included_unique_works") == 3, "summary counts included unique works = 3")
    rep = (out / "search_report.md").read_text() if (out / "search_report.md").exists() else ""
    for heading in ("研究问题与答案摘要", "术语表", "逐语言查询式", "语种、版本与去重归并", "候选结果", "回译", "缺口、覆盖与限制", "方法"):
        check(heading in rep, f"report has section {heading}")
    check("W1" in rep and "W2" in rep and "W3" in rep and "duplicate" in rep, "report shows work groups and duplicate handling")
    p = run([HERE / "validate_outputs.py", "--input", case, "--work", work, "--output", out])
    check(p.returncode == 0 and "RESULT: PASS" in p.stdout, "validate_outputs passes on assembled output")

    print("-- negative tests --")

    def neg(name):
        w = base / f"work_{name}"
        shutil.copytree(work, w)
        return w

    def mut_cand(name, fn, expect=1):
        w = neg(name)
        d = read(w / "candidates.json")
        fn(d)
        write(w / "candidates.json", d)
        return run([HERE / "validate_results.py", "--work", w, "--input", case], expect=expect)

    # 1 fabricated quote
    def m1(d):
        for r in d["results"]:
            if r["result_id"] == "R1":
                r["match_terms"][0]["quote"] = "This quote is not in the view text at all."
    p = mut_cand("badquote", m1)
    check(p.returncode == 1 and "does not resolve" in p.stdout, "rejects a quote that does not resolve verbatim")

    # 2 fabricated DOI
    def m2(d):
        for r in d["results"]:
            if r["result_id"] == "R1":
                r["doi"] = "10.9999/fake.0001"
    p = mut_cand("fakedoi", m2)
    check(p.returncode == 1 and "not found anywhere in the inputs" in p.stdout, "rejects a DOI absent from the inputs")

    # 3 duplicate view included
    def m3(d):
        for r in d["results"]:
            if r["result_id"] == "R6":
                r["decision"] = "include"
    p = mut_cand("dupincl", m3)
    check(p.returncode == 1 and "decision=exclude" in p.stdout, "rejects an explicitly duplicate view marked include")

    # 4 duplicate view relabelled as original
    def m4(d):
        for r in d["results"]:
            if r["result_id"] == "R6":
                r["version"] = "original"
                r["decision"] = "include"
    p = mut_cand("duporig", m4)
    check(p.returncode == 1 and "version must be 'duplicate'" in p.stdout, "rejects relabelling a duplicate view as original")

    # 5 missing target language without a gap
    def drop_r4(d):
        d["results"] = [r for r in d["results"] if r["result_id"] != "R4"]
        for q in d["questions"]:
            if q["question_id"] == "Q2":
                q["result_ids"] = [x for x in q["result_ids"] if x != "R4"]
    p = mut_cand("nolang", drop_r4)
    check(p.returncode == 1 and "missing target language" in p.stdout or "target language" in p.stdout,
          "rejects a missing target language without an explaining gap")

    # 6 same gap added -> accepted, status partial
    w = neg("withgap")
    d = read(w / "candidates.json")
    drop_r4(d)
    d["gaps"] = [{"type": "language_gap", "question_id": "Q2", "language": "pt",
                  "detail": "No Portuguese abstract-only view for Q2 is present in the provided corpus.",
                  "impact": "Portuguese view of W2 not returned"}]
    d["coverage"]["complete"] = False
    d["limits"].append("One target language (pt, Q2) has no included result in the provided corpus; see gaps.")
    write(w / "candidates.json", d)
    p = run([HERE / "validate_results.py", "--work", w, "--input", case])
    check(p.returncode == 0 and "RESULT: PASS" in p.stdout, "accepts a missing language that is explained by a gap")
    p = run([HERE / "assemble_outputs.py", "--input", case, "--work", w, "--output", base / "out_gap"])
    r = read(base / "out_gap" / "result.json", {}) if (base / "out_gap" / "result.json").exists() else {}
    check(p.returncode == 0 and r.get("status") == "partial", "assembled status is partial when a language gap exists")

    # 7 risky term without back-translation
    def m7(d):
        for r in d["results"]:
            if r["result_id"] == "R3":
                r.pop("back_translation", None)
    p = mut_cand("nobt", m7)
    check(p.returncode == 1 and "back_translation" in p.stdout, "rejects a risky-term hit without back-translation")

    # 8 different_meaning still included
    def m8(d):
        for r in d["results"]:
            if r["result_id"] == "R3":
                r["back_translation"]["verdict"] = "different_meaning"
    p = mut_cand("diffmean", m8)
    check(p.returncode == 1 and "different_meaning" in p.stdout, "rejects different_meaning back-translation with include")

    # 9 work_id mismatch
    def m9(d):
        for r in d["results"]:
            if r["result_id"] == "R1":
                r["work_id"] = "W2"
    p = mut_cand("badwork", m9)
    check(p.returncode == 1 and "version_map" in p.stdout, "rejects a work_id that contradicts the version map")

    # 10 coverage.complete=true with missing language
    p = mut_cand("overclaim", lambda d: (drop_r4(d), d["gaps"].append(
        {"type": "language_gap", "question_id": "Q2", "language": "pt", "detail": "missing pt view"})))
    check(p.returncode == 1, "rejects coverage.complete=true when a target language is missing")

    # ---- term table negatives (build_queries) ----
    def neg_tt(name, fn):
        w = neg(name)
        d = read(w / "term_table.json")
        fn(d)
        write(w / "term_table.json", d)
        return run([HERE / "build_queries.py", "--work", w], expect=1)

    def t1(d):
        d["concepts"][1]["translations"]["en"][0]["confidence"] = "low"
        d["concepts"][1]["translations"]["en"][0].pop("back_translation", None)
    p = neg_tt("lowconf", t1)
    check(p.returncode == 1 and "back_translation" in p.stdout, "rejects a low-confidence term without back-translation")

    def t2(d):
        t = d["concepts"][3]["translations"]["en"][0]
        t["provenance"] = "mt_service"
        t.pop("translation_service", None)
        t.pop("translation_version", None)
    p = neg_tt("mtservice", t2)
    check(p.returncode == 1 and "translation_service" in p.stdout, "rejects mt_service provenance without service+version")

    def t3(d):
        d["concepts"][0]["false_friends"][0].pop("why_not", None)
    p = neg_tt("falsefriend", t3)
    check(p.returncode == 1 and "why_not" in p.stdout, "rejects a false friend without explanation")

    def t4(d):
        d["questions"] = [q for q in d["questions"] if q["question_id"] != "Q3"]
    p = neg_tt("noq3", t4)
    check(p.returncode == 1 and "not covered" in p.stdout, "rejects a term table that omits a case question")

    # ---- output-level negatives ----
    outneg = base / "output_binary"
    shutil.copytree(out, outneg)
    (outneg / "figure.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 24)
    p = run([HERE / "validate_outputs.py", "--input", case, "--work", work, "--output", outneg], expect=1)
    check(p.returncode == 1 and "text-only" in p.stdout, "validate rejects binary files in outputs")

    outneg = base / "output_contract"
    shutil.copytree(out, outneg)
    resd = read(outneg / "result.json")
    resd.pop("report", None)
    resd["output_files"].pop("report", None)
    write(outneg / "result.json", resd)
    p = run([HERE / "validate_outputs.py", "--input", case, "--work", work, "--output", outneg], expect=1)
    check(p.returncode == 1 and "report" in p.stdout, "validate rejects a missing output_contract field")

    print(f"RESULT: {'PASS' if not FAILS else 'FAIL'} ({CHECKS - len(FAILS)}/{CHECKS} checks)")
    if not FAILS:
        print("SELFCHECK_OUTPUT:", out)
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
