#!/usr/bin/env python3
"""Assemble the final cross-lingual retrieval deliverables.

Reads  work/candidates.validated.json, evidence.json, term_table.validated.json,
       queries.json, version_map.json, views.json, source_index.json, input_manifest.json
Writes term_table.json, queries.json, version_map.json, candidates.json,
       backtranslation_checks.json, evidence.json, search_report.md, result.json.
Exit 0 only on PASS.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sourcelib as S  # noqa: E402
import xling_lib as X  # noqa: E402

RESERVED = {"case_id", "status", "sources", "uncertainty", "change_records", "run",
            "output_files", "summary", "report_path"}
CONTRACT_ALIASES = {
    "candidates": "candidates.json", "results": "candidates.json", "result_list": "candidates.json",
    "search_results": "candidates.json", "candidate_set": "candidates.json",
    "term_table": "term_table.json", "terminology": "term_table.json", "terms": "term_table.json",
    "glossary": "term_table.json", "term_map": "term_table.json",
    "queries": "queries.json", "query_log": "queries.json", "query": "queries.json",
    "version_map": "version_map.json", "versions": "version_map.json", "dedupe": "version_map.json",
    "dedup": "version_map.json", "version_groups": "version_map.json",
    "backtranslation": "backtranslation_checks.json", "backtranslation_checks": "backtranslation_checks.json",
    "back_translation_checks": "backtranslation_checks.json", "mis translation": "backtranslation_checks.json",
    "evidence": "evidence.json", "evidence_registry": "evidence.json",
    "report": "search_report.md", "report_md": "search_report.md", "search_report": "search_report.md",
    "markdown": "search_report.md", "result": "result.json", "result_json": "result.json",
}


def md(s):
    return str(s if s is not None else "").replace("|", "\\|").replace("\n", " ").strip()


def render_report(case_id, tt, qdoc, vm, vdoc, cv, ev, bts, manifest, status):
    results = cv["results"]
    inc = [r for r in results if r["decision"] == "include"]
    computed = cv["computed_coverage"]
    L = []
    L.append(f"# 跨语言文献检索报告 — {case_id or '(unknown case)'}")
    L.append("")
    L.append(f"- 检索范围：{md(cv['search_scope'].get('corpus') or cv['search_scope'].get('sources') or cv['search_scope'])}")
    L.append(f"- 生成时间：{cv.get('generated_at')}；状态：`{status}`")
    L.append(f"- 视图 {computed['views_total']} 个 → 归并后独立作品 {computed['unique_works']} 篇；"
             f"候选结果 {computed['results_total']} 条（纳入 {computed['results_included']} 条，涉及 "
             f"{computed['included_unique_works']} 篇作品）；重复视图 {computed['duplicate_views']} 个已合并；"
             f"缺口 {len(cv['gaps'])} 项")
    L.append("- 说明：本报告只基于输入提供的本地语料/快照与查询日志，不声称实时覆盖、未见语种或全球新颖性；"
             "语种/版本/归并依据逐条列出，供人工复核。")
    L.append("")

    L.append("## 1. 研究问题与答案摘要")
    L.append("")
    for q in cv["questions"]:
        tq = next((x for x in tt["questions"] if x["question_id"] == q["question_id"]), {})
        info = computed["questions"].get(q["question_id"], {})
        L.append(f"### {q['question_id']} [{q['status']}] {md(tq.get('question', ''))}")
        L.append("")
        L.append(f"- 源语言：{tq.get('source_language')}；目标语言：{tq.get('target_languages')}；"
                 f"解释：{md(q.get('interpretation'))}")
        L.append(f"- 使用查询：{', '.join(q['query_ids'])}；有纳入结果的语言：{info.get('languages_with_included_results')}；"
                 f"缺失目标语言：{info.get('missing_languages')}")
        qres = [r for r in results if r["question_id"] == q["question_id"]]
        if qres:
            L.append("")
            L.append("| 结果 | 作品 | 标题 | 年份 | 正文语种 | 元数据语种 | 版本 | 决定 | 相关性 | 来源 |")
            L.append("|---|---|---|---|---|---|---|---|---|---|")
            for r in qres:
                L.append(f"| {r['result_id']} | {r['work_id']} | {md(r['title'])[:70]} | {md(r.get('year'))} | "
                         f"{r['language_of_body']} | {r['language_of_metadata']} | {r['version']} | "
                         f"{r['decision']} | {r['relevance']} | {md(r['source'])} |")
        if q.get("notes"):
            L.append("")
            L.append(f"备注：{md(q['notes'])}")
        L.append("")

    L.append("## 2. 术语表（术语扩展、翻译出处与回译）")
    L.append("")
    L.append("| 概念 | 源术语（语言） | 各语言译法（类型/出处/置信度） | 假朋友（不用于检索） |")
    L.append("|---|---|---|---|")
    for c in tt["concepts"]:
        tr = []
        for lang, arr in c["translations"].items():
            for t in arr:
                s = f"{lang}:{t['term']} [{t['type']}/{t['provenance']}/{t['confidence']}]"
                if t.get("back_translation"):
                    s += f" (回译: {md(t['back_translation'])[:60]})"
                if t.get("translation_service"):
                    s += f" (MT:{t['translation_service']} {t.get('translation_version', '')})"
                tr.append(s)
        ff = "; ".join(f"{f['term']} ({f.get('language') or '*'}) — {md(f['why_not'])}" for f in c["false_friends"])
        L.append(f"| {c['concept_id']} | {md(c['source_term'])} ({c['source_language']}) | {'; '.join(tr) or '—'} | {ff or '—'} |")
    L.append("")

    L.append("## 3. 逐语言查询式")
    L.append("")
    L.append("| 查询 | 问题 | 语种 | 查询式 | 排除的假朋友 | 出处 |")
    L.append("|---|---|---|---|---|---|")
    for q in qdoc.get("queries", []):
        L.append(f"| {q['query_id']} | {q['question_id']} | {q['language']} | {md(q['query'])[:160]} | "
                 f"{', '.join(q.get('excluded_false_friends') or []) or '—'} | {md(q.get('provenance'))[:80]} |")
    L.append("")

    L.append("## 4. 语种、版本与去重归并")
    L.append("")
    L.append("| 作品 | 视图 | 规范视图 | 语言 | 版本 | 归并依据 | 置信度 |")
    L.append("|---|---|---|---|---|---|---|")
    for w in vm["works"]:
        wres = [r for r in results if r["work_id"] == w["work_id"]]
        used = ", ".join(f"{r['result_id']}({r['decision']})" for r in wres) or "—"
        L.append(f"| {w['work_id']} | {', '.join(w['views'])} | {w['canonical_view']} | {', '.join(w['languages'])} | "
                 f"{', '.join(w['versions'])} | {md('; '.join(w['basis']))} | {w['confidence']} |")
    L.append("")
    L.append(f"- 计数规则：{vm['counting_rule']}")
    for w in vm.get("works", []):
        wres = [r for r in results if r["work_id"] == w["work_id"]]
        if len(w["views"]) > 1:
            inc_works = {r["work_id"] for r in results if r["decision"] == "include"}
            L.append(f"- {w['work_id']}：{len(w['views'])} 个视图（{', '.join(w['views'])}）合并为 1 篇作品；"
                     f"{'纳入结果引用该作品 ✓' if w['work_id'] in inc_works else '未纳入（如仅检索到重复/摘要视图）'}")
    if vm.get("possible_links"):
        L.append("")
        L.append("**可能的跨作品关联（未自动合并，需人工核对）**：")
        for p in vm["possible_links"]:
            L.append(f"- {p['works']} 标题 Jaccard={p['title_jaccard']}：{p['note']}")
    L.append("")

    L.append("## 5. 候选结果、命中证据与回译复核")
    L.append("")
    ev_by_id = {i["evidence_id"]: i for i in ev["items"]}
    for r in results:
        L.append(f"### {r['result_id']} [{r['decision']}] {md(r['title'])}")
        L.append("")
        L.append(f"- 作品/视图：{r['work_id']} / {r['view_id']}（问题 {r['question_id']}）；"
                 f"正文语种={r['language_of_body']}，元数据语种={r['language_of_metadata']}，版本={r['version']}；"
                 f"相关性={r['relevance']}；分数={r.get('score')}")
        if r.get("title_translation"):
            L.append(f"- 标题译文（非原文，标注供检索对照）：{md(r['title_translation'])}")
        L.append(f"- 来源：{md(r['source'])}；定位：{md(r['source_locator'])}；URL：{md(r.get('url'))}")
        L.append(f"- 署名/归属（attribution）：{md(r['attribution'])}")
        L.append(f"- 决定理由：{md(r['rationale'])}")
        if r.get("risk_terms"):
            L.append(f"- 风险术语（低/中置信度或语义风险）：{r['risk_terms']}")
        bt = r.get("back_translation") or {}
        if bt:
            L.append(f"- 回译复核：performed={bt.get('performed')}；verdict={bt.get('verdict')}；"
                     f"回译={md(bt.get('back_translation'))}；说明={md(bt.get('note'))}")
        if r["match_terms"]:
            L.append("- 命中证据（逐字引文 + 定位）：")
            for m in r["match_terms"]:
                it = ev_by_id.get(m["evidence_id"], {})
                loc = it.get("locator") or {}
                L.append(f"  - `{m['evidence_id']}` 术语“{md(m['term'])}”（{m['lang']}，where={m['where']}）："
                         f"“{md(m['quote'])[:220]}” — {it.get('doc_id')} {loc.get('block_id')} "
                         f"p{loc.get('page')} §{loc.get('section')}")
        L.append("")

    L.append("## 6. 回译/误译复核记录")
    L.append("")
    if bts["items"]:
        L.append("| 结果 | 问题 | 视图 | 风险术语 | 是否回译 | 结论 | 说明 |")
        L.append("|---|---|---|---|---|---|---|")
        for b in bts["items"]:
            L.append(f"| {b['result_id']} | {b['question_id']} | {b['view_id']} | "
                     f"{md(', '.join(b.get('risk_terms') or [])) or '—'} | {b['performed']} | {b['verdict']} | {md(b.get('note'))} |")
    else:
        L.append("无回译复核记录。")
    L.append("")

    L.append("## 7. 缺口、覆盖与限制")
    L.append("")
    if cv["gaps"]:
        L.append("| 类型 | 问题 | 语种 | 说明 | 影响 |")
        L.append("|---|---|---|---|---|")
        for g in cv["gaps"]:
            L.append(f"| {g['type']} | {g.get('question_id') or '—'} | {g.get('language') or '—'} | "
                     f"{md(g['detail'])} | {md(g.get('impact'))} |")
    else:
        L.append("本次输入范围内未记录缺口（不代表不存在，见限制）。")
    L.append("")
    L.append("**覆盖声明**：")
    for qid, info in computed["questions"].items():
        L.append(f"- {qid}：目标语言 {info['target_languages']}；有纳入结果 {info['languages_with_included_results']}；"
                 f"缺失 {info['missing_languages']}")
    L.append("")
    L.append("**限制：**")
    for x in cv["limits"]:
        L.append(f"- {x}")
    L.append("")

    L.append("## 8. 方法、语种判断与免责")
    L.append("")
    L.append("- 流程：`probe_env` → `discover_input` → `extract_docs` → `build_views`（记录+全文→视图，"
             "语种启发式判断）→ `version_map`（DOI/显式字段/同语种标题/文本哈希归并）→ Agent 写 "
             "`work/term_table.json` → `build_queries`（术语表→逐语种查询）→ `corpus_search`（仅在输入语料上检索）→ "
             "Agent 写 `work/candidates.json` → `validate_results` → `assemble_outputs` → `validate_outputs`。")
    L.append("- 语种判断：以输入声明的 body/metadata language 为准；无声明时使用脚本/停用词启发式并标注"
             "置信度；置信度低时在结果中写明依据并可能列为待复核。")
    L.append("- 版本判断：original / translation / abstract_only / duplicate / preprint 等；同一作品的"
             "多视图只计 1 篇（unique works），重复视图不单独计为答案。")
    L.append("- 翻译/回译：查询由术语表生成，不声称实时机器翻译；每个译法记录出处、置信度与（必要时的）"
             "回译；低/中置信度或语义风险高的术语命中时必须回译复核，`different_meaning` 不得纳入。")
    L.append("- 未做：实时数据库/网络检索、未见语种覆盖、全球新颖性或最新发表声明、整篇翻译。")
    L.append("")
    return "\n".join(L)


def pick_artifact(field, artifacts):
    fl = field.lower().strip()
    if fl in CONTRACT_ALIASES:
        return CONTRACT_ALIASES[fl]
    for key in artifacts:
        if key.lower().replace("_", "") in fl.replace("_", ""):
            return key
    if any(w in fl for w in ("term", "glossary", "translat", "synonym")):
        return "term_table.json"
    if any(w in fl for w in ("quer", "search_strategy")):
        return "queries.json"
    if any(w in fl for w in ("version", "dedup", "dedupe", "work")):
        return "version_map.json"
    if any(w in fl for w in ("backtrans", "back_trans", "mis")):
        return "backtranslation_checks.json"
    if "evidence" in fl:
        return "evidence.json"
    if any(w in fl for w in ("candidate", "result", "finding", "answer")):
        return "candidates.json"
    if any(w in fl for w in ("report", "markdown", "md")):
        return "search_report.md"
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--output", default="/app/output")
    a = ap.parse_args()
    inp, work, out = Path(a.input), Path(a.work), Path(a.output)
    out.mkdir(parents=True, exist_ok=True)
    errors = []
    manifest = S.read_json(work / "input_manifest.json", {}) or {}
    cv = S.read_json(work / "candidates.validated.json", None)
    ev = S.read_json(work / "evidence.json", None)
    tt = S.read_json(work / "term_table.validated.json", None)
    qdoc = S.read_json(work / "queries.json", None)
    vm = S.read_json(work / "version_map.json", None)
    vdoc = S.read_json(work / "views.json", {}) or {}
    idx = S.read_json(work / "source_index.json", {}) or {}
    if cv is None or ev is None or tt is None or qdoc is None or vm is None:
        print("RESULT: FAIL")
        print("ERROR: missing validated work artifacts — run validate_results.py first "
              "(needs candidates.validated.json, evidence.json, term_table.validated.json, queries.json, version_map.json)")
        return 1
    case_id = manifest.get("case_id") or cv.get("case_id") or ""
    if not case_id:
        errors.append("case_id missing")
    if errors:
        print("RESULT: FAIL")
        for e in errors:
            print("ERROR:", e)
        return 1

    # ---- version map enrichment ----
    results = cv["results"]
    inc_works = {r["work_id"]: [x["result_id"] for x in results if x["work_id"] == r["work_id"] and x["decision"] == "include"]
                 for r in results}
    vm_out = dict(vm)
    vm_out["generated_at"] = S.now_iso()
    vm_out["case_id"] = case_id
    vm_out["selected_works"] = []
    for w in vm["works"]:
        w2 = dict(w)
        w2["included_result_ids"] = inc_works.get(w["work_id"], [])
        w2["returned"] = bool(w2["included_result_ids"])
        w2["counted_once"] = True
        vm_out["selected_works"].append(w2)

    # ---- back-translation checks ----
    bt_items = []
    for r in results:
        bt = r.get("back_translation") or {}
        risk = r.get("risk_terms") or []
        if bt or risk or r["decision"] == "include":
            performed = bool(bt.get("performed"))
            verdict = bt.get("verdict") or ("not_required" if not risk else "not_recorded")
            bt_items.append({
                "result_id": r["result_id"], "question_id": r["question_id"], "view_id": r["view_id"],
                "decision": r["decision"], "risk_terms": [t.get("term") for t in risk],
                "risk_detail": risk, "performed": performed,
                "back_translation": bt.get("back_translation", ""),
                "verdict": verdict, "note": bt.get("note", ""),
            })
    bts = {"generated_at": S.now_iso(), "case_id": case_id,
           "rule": "included results matching low/medium-confidence or semantically risky terms require "
                   "back_translation (performed=true, verdict same_meaning|different_meaning); "
                   "different_meaning is never included",
           "counts": {"results_checked": len(bt_items),
                      "performed": sum(1 for b in bt_items if b["performed"]),
                      "same_meaning": sum(1 for b in bt_items if b["verdict"] == "same_meaning"),
                      "different_meaning": sum(1 for b in bt_items if b["verdict"] == "different_meaning"),
                      "not_required": sum(1 for b in bt_items if b["verdict"] == "not_required")},
           "items": bt_items}

    # ---- status ----
    computed = cv["computed_coverage"]
    any_missing = any(info["missing_languages"] for info in computed["questions"].values())
    cov_complete = cv.get("coverage", {}).get("complete")
    if not results and not cv["questions"]:
        status = "failed"
    elif any_missing or cov_complete is False or any(q["status"] != "answered" for q in cv["questions"]) or cv["gaps"]:
        status = "partial"
    else:
        status = "ok"

    report_md = render_report(case_id, tt, qdoc, vm_out, vdoc, cv, ev, bts, manifest, status)

    lam = [{"id": d["id"], "path": d.get("path"), "role": d.get("role"), "chars": d.get("chars"),
            "sha256": d.get("sha256") or d.get("text_hash")} for d in idx.get("documents", [])]
    tt_doc = dict(tt)
    tt_doc["generated_at"] = S.now_iso()
    tt_doc["case_id"] = case_id
    q_doc = dict(qdoc)
    q_doc["generated_at"] = S.now_iso()
    q_doc["case_id"] = case_id
    candidates_doc = {
        "generated_at": S.now_iso(), "case_id": case_id, "skill": "cross-lingual-literature-search",
        "skill_version": "1.0.0",
        "search_scope": cv["search_scope"], "questions": cv["questions"], "results": cv["results"],
        "coverage": cv["coverage"], "computed_coverage": computed,
        "gaps": cv["gaps"], "limits": cv["limits"], "notes": cv.get("notes", ""),
        "summary": {
            "views_total": computed["views_total"], "unique_works": computed["unique_works"],
            "results_total": computed["results_total"], "results_included": computed["results_included"],
            "included_unique_works": computed["included_unique_works"],
            "duplicate_views_merged": computed["duplicate_views"],
            "questions": {q["question_id"]: q["status"] for q in cv["questions"]},
            "missing_target_languages": {q: i["missing_languages"] for q, i in computed["questions"].items()
                                         if i["missing_languages"]},
            "gaps": len(cv["gaps"]),
            "backtranslation_performed": bts["counts"]["performed"],
            "backtranslation_different_meaning": bts["counts"]["different_meaning"],
        },
        "sources": lam,
        "version_map_ref": "version_map.json",
        "evidence_ref": "evidence.json",
    }

    artifacts = {
        "term_table.json": S.json.dumps(tt_doc, ensure_ascii=False, indent=2) + "\n",
        "queries.json": S.json.dumps(q_doc, ensure_ascii=False, indent=2) + "\n",
        "version_map.json": S.json.dumps(vm_out, ensure_ascii=False, indent=2) + "\n",
        "candidates.json": S.json.dumps(candidates_doc, ensure_ascii=False, indent=2) + "\n",
        "backtranslation_checks.json": S.json.dumps(bts, ensure_ascii=False, indent=2) + "\n",
        "evidence.json": S.json.dumps(ev, ensure_ascii=False, indent=2) + "\n",
        "search_report.md": report_md + "\n",
    }
    for name, content in artifacts.items():
        (out / name).write_text(content, encoding="utf-8")

    contract = manifest.get("output_contract") or {}
    output_files = {}
    for i, (field, hint) in enumerate(contract.items(), 1):
        fl = str(field).lower()
        if fl in ("result", "result_json", "result.json"):
            output_files[str(field)] = "result.json"
            continue
        artifact = pick_artifact(str(field), artifacts)
        if hint and re.search(r"\.(json|md|txt)$", str(hint), re.I):
            fname = str(hint).replace("\\", "/").lstrip("./")
            if Path(fname).name == "result.json":
                fname = f"contract_{i}_{Path(fname).name}"
            content = artifacts[artifact] if artifact else S.json.dumps(
                {"field": field, "note": "no dedicated artifact", "artifacts": sorted(artifacts)},
                ensure_ascii=False, indent=2) + "\n"
            (out / fname).parent.mkdir(parents=True, exist_ok=True)
            (out / fname).write_text(content, encoding="utf-8")
            output_files[str(field)] = fname
        elif artifact:
            output_files[str(field)] = artifact
        else:
            fname = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(field)).strip("_") or f"output_{i}"
            if not fname.endswith(".json"):
                fname += ".json"
            (out / fname).write_text(S.json.dumps(
                {"field": field, "note": "generic contract slot", "summary": candidates_doc["summary"],
                 "artifacts": sorted(artifacts)}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            output_files[str(field)] = fname

    result = {
        "case_id": case_id, "status": status, "skill": "cross-lingual-literature-search",
        "skill_version": "1.0.0",
        "output_files": output_files,
        "summary": candidates_doc["summary"],
        "sources": lam,
        "uncertainty": list(cv["limits"]) + [f"gap[{g['type']}]: {g['detail']}" for g in cv["gaps"]],
        "change_records": [{"at": S.now_iso(), "change": "initial assembly",
                            "reason": "assembled from work/candidates.validated.json + term_table + queries + version_map"}],
        "run": {"generated_at": S.now_iso(), "python": sys.version.split()[0],
                "input_dir": str(inp), "work_dir": str(work), "output_dir": str(out),
                "scripts": ["probe_env.py", "discover_input.py", "extract_docs.py", "build_views.py",
                            "version_map.py", "build_queries.py", "corpus_search.py",
                            "validate_results.py", "assemble_outputs.py", "validate_outputs.py"]},
    }
    for field, rel in output_files.items():
        if field in RESERVED or field in ("case_id", "status"):
            continue
        result[field] = rel
    (out / "result.json").write_text(S.json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("WROTE:", ", ".join(sorted(p.name for p in out.iterdir() if p.is_file())))
    print("CASE_ID:", case_id, "| STATUS:", status, "| UNIQUE_WORKS:", computed["unique_works"],
          "| INCLUDED:", computed["results_included"], "| GAPS:", len(cv["gaps"]))
    print("OUTPUT_CONTRACT_FIELDS:", output_files if output_files else "(no contract found)")
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
