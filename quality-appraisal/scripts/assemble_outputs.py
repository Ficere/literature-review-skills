#!/usr/bin/env python3
"""Validate work artifacts and assemble the final /app/output deliverables.

Reads  work/appraisal.graded.json, work/evidence.json, work/retrieval_trace.json,
       work/review_log.json, work/source_index.json, work/input_manifest.json
Writes quality_appraisal.json, evidence.json, retrieval_trace.json, review_log.json,
       appraisal_report.md, result.json (+ any filenames required by output_contract)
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
import trace_rules as TR  # noqa: E402

REVIEW_STATUSES = {"not_human_reviewed", "single_reviewer_check", "human_reviewed"}
RULE_UPDATE_STATUSES = {"proposed", "adopted", "rejected"}
RESERVED = {"case_id", "status", "sources", "uncertainty", "change_records", "run",
            "output_files", "summary", "report_path"}


def validate_review_log(rl, errors, warnings):
    if not isinstance(rl, dict):
        errors.append("review_log.json must be an object")
        return
    status = str(rl.get("review_status") or "").strip()
    if status not in REVIEW_STATUSES:
        errors.append(f"review_log.review_status must be one of {sorted(REVIEW_STATUSES)}")
    entries = rl.get("entries")
    if entries is None:
        rl["entries"] = entries = []
    if not isinstance(entries, list):
        errors.append("review_log.entries must be a list")
        entries = []
    if status in ("single_reviewer_check", "human_reviewed") and not entries:
        errors.append(f"review_log.review_status={status} requires recorded entries")
    if status == "human_reviewed" and len(entries) < 2:
        warnings.append("review_log.review_status=human_reviewed with fewer than 2 entries")
    seen = set()
    for i, e in enumerate(entries):
        if not isinstance(e, dict):
            errors.append(f"review_log.entries[{i}] must be an object")
            continue
        eid = str(e.get("entry_id") or f"RL{i + 1}")
        if eid in seen:
            errors.append(f"review_log: duplicate entry_id {eid}")
        seen.add(eid)
        if not str(e.get("target") or e.get("doc") or "").strip():
            errors.append(f"review_log entry {eid}: target (doc:domain / finding) required")
        if not str(e.get("recorded_judgment") or e.get("judgment") or "").strip():
            errors.append(f"review_log entry {eid}: recorded_judgment required")
        if e.get("disagreement") in (True, "yes", "true", 1) or str(e.get("disagreement", "")).lower() in ("true", "yes"):
            if not str(e.get("adjudication") or "").strip():
                errors.append(f"review_log entry {eid}: disagreement requires adjudication")
        elif "adjudication" in e and not str(e.get("adjudication") or "").strip():
            errors.append(f"review_log entry {eid}: empty adjudication (remove or fill it)")
    open_d = rl.get("open_disagreements")
    if open_d is None:
        rl["open_disagreements"] = open_d = []
    if not isinstance(open_d, list):
        errors.append("review_log.open_disagreements must be a list")
    for i, d in enumerate(open_d):
        if not str(d).strip() if isinstance(d, str) else not isinstance(d, dict):
            errors.append(f"review_log.open_disagreements[{i}] must be a non-empty string/object")
    updates = rl.get("rule_updates")
    if updates is None:
        rl["rule_updates"] = updates = []
    if not isinstance(updates, list):
        errors.append("review_log.rule_updates must be a list")
    for i, u in enumerate(updates):
        if not isinstance(u, dict):
            errors.append(f"review_log.rule_updates[{i}] must be an object")
            continue
        if not str(u.get("change") or "").strip():
            errors.append(f"review_log.rule_updates[{i}]: change required")
        if not str(u.get("reason") or "").strip():
            errors.append(f"review_log.rule_updates[{i}]: reason required")
        if str(u.get("status") or "") not in RULE_UPDATE_STATUSES:
            errors.append(f"review_log.rule_updates[{i}]: status must be one of {sorted(RULE_UPDATE_STATUSES)}")
    lim = rl.get("limitations")
    if lim is None:
        rl["limitations"] = lim = []
    if status == "not_human_reviewed" and not (isinstance(lim, list) and lim):
        errors.append("review_log: status=not_human_reviewed must state that limitation in review_log.limitations")


def resolve_candidate_quotes(trace, cands, docs, evidence_items, errors):
    """Resolve optional per-candidate quotes and append them to the evidence registry."""
    by_id = {it["evidence_id"]: it for it in evidence_items}
    for c in cands:
        cid = c.get("candidate_id")
        loc = c.get("location") if isinstance(c.get("location"), dict) else {}
        quote = c.get("quote") or loc.get("quote")
        if not quote:
            continue
        doc_id = c.get("doc") or c.get("doc_id") or loc.get("doc") or loc.get("doc_id")
        raw = {"evidence_id": f"cand:{cid}", "doc": doc_id, "quote": quote,
               "note": c.get("title", "")}
        docs_map = {d["id"]: d for d in docs}
        item = __import__("locate_evidence").resolve_item(raw, docs_map, "retrieval_trace.json")
        if item["status"] not in ("verbatim", "verbatim_with_ellipsis", "case_insensitive"):
            errors.append(f"candidate {cid}: quote does not resolve verbatim ({item['status']})")
        evidence_items.append(item)
        by_id[item["evidence_id"]] = item
    return evidence_items


def md_escape(s):
    return str(s).replace("|", "\\|").replace("\n", " ").strip()


def render_report(case_id, graded, trace, review_log, evidence_items, cands, manifest, status):
    summary = graded["summary"]
    docs = graded["documents"]
    ev_by_global = {it["evidence_id"]: it for it in evidence_items}
    L = []
    L.append(f"# 文献研究质量评价报告 — {case_id or '(unknown case)'}")
    L.append("")
    L.append(f"- 研究问题：{summary.get('research_question') or '(未写明，见限制)'}")
    L.append(f"- 生成时间：{graded.get('generated_at')}")
    L.append(f"- 量表版本：`{summary.get('rubric_version')}`；总体状态：`{status}`")
    L.append(f"- 评价文献数：{summary.get('n_documents')}；风险分布：{summary.get('overall_risk_counts')}；"
             f"范围分布：{summary.get('scope_counts')}；可信度分布：{summary.get('confidence_counts')}")
    L.append("")
    L.append("## 1. 评价表总览")
    L.append("")
    L.append("| 文献 | 标题 | 研究类型 | 文本范围 | 总体风险 | 可信度 | 证据覆盖 | 报告完整性 | 可纳入综合 |")
    L.append("|---|---|---|---|---|---|--:|--:|:-:|")
    for d in docs:
        g = d["grade"]
        rep = "" if g["reporting_completeness"] is None else f"{g['reporting_completeness']:.2f}"
        L.append(f"| {d['doc']} | {md_escape(d.get('title') or d.get('label'))[:70]} | {d['study_type']} | "
                 f"{d['scope']} | **{g['overall_risk']}** | {g['confidence']} | {g['evidence_coverage']:.2f} | "
                 f"{rep} | {'yes' if g['synthesis_eligible'] else 'no'} |")
    L.append("")
    L.append("分级规则（确定性，由 `grade_appraisal.py` 重算）：任一核心维度或研究类型检查点 "
             "`high_concern` → 总体 high；否则任一 `some_concerns` → some_concerns；否则任一 "
             "`unclear`/核心维度全部 not_applicable → unclear；否则 low_concern。摘要-only 文本禁止 "
             "`low_concern`（降为 unclear）；scope=unknown 强制 unclear。证据覆盖 = 有可核验证据"
             "（逐字引文或经全文检索确认未报告）的适用核心维度 / 适用核心维度。")
    L.append("")

    L.append("## 2. 检索与筛选依据")
    L.append("")
    scope = trace.get("scope")
    if isinstance(scope, dict):
        for k, v in scope.items():
            L.append(f"- 范围 `{k}`：{json_similar(v)}")
    else:
        L.append(f"- 范围：{scope}")
    queries = trace.get("queries") or trace.get("search_queries") or []
    if queries:
        L.append("")
        L.append("| 查询 | 来源 | 查询式/说明 | 执行出处(provenance) | 结果数 |")
        L.append("|---|---|---|---|--:|")
        for q in queries:
            if not isinstance(q, dict):
                continue
            L.append(f"| {md_escape(q.get('id') or '')} | {md_escape(q.get('source') or q.get('database') or '')} | "
                     f"{md_escape(q.get('query') or q.get('text') or q.get('query_string') or '')[:160]} | "
                     f"{md_escape(q.get('provenance') or q.get('origin') or '')[:100]} | "
                     f"{q.get('n_results', q.get('result_count', ''))} |")
    iters = trace.get("iterations") or []
    if iters:
        L.append("")
        L.append("迭代记录：")
        for it in iters:
            if isinstance(it, dict):
                L.append(f"- 第 {it.get('round', '?')} 轮：{it.get('action', '')} → {it.get('outcome', '')} "
                         f"{('；下一步：' + str(it.get('next'))) if it.get('next') else ''}")
    if cands:
        L.append("")
        L.append("| 候选 | 标题 | 年份 | 语言 | 版本 | 来源 | 决定 | 相关性 | 理由 |")
        L.append("|---|---|---:|---|---|---|---|---|---|")
        for c in cands:
            L.append(f"| {md_escape(c.get('candidate_id'))} | {md_escape(c.get('title') or '')[:70]} | "
                     f"{md_escape(c.get('year') or '')} | {md_escape(c.get('language') or c.get('language_of_body') or '')} | "
                     f"{md_escape(c.get('version') or c.get('version_type') or '')} | "
                     f"{md_escape(c.get('source') or '')} | {md_escape(c.get('decision') or '')} | "
                     f"{md_escape(c.get('relevance') or '')} | {md_escape(c.get('rationale') or '')[:120]} |")
    dups = trace.get("duplicates") if isinstance(trace.get("duplicates"), list) else (
        trace.get("dedup") or trace.get("duplicate_groups") or [])
    if dups:
        L.append("")
        L.append("**同一作品的多版本/重复记录（计数时合并）：**")
        for g in dups:
            if isinstance(g, dict):
                L.append(f"- {g.get('work_id', '?')}：{g.get('views')}；规范视图={g.get('canonical') or g.get('canonical_view')}；"
                         f"依据：{g.get('basis') or g.get('reason')}")
    gaps = trace.get("gaps") if isinstance(trace.get("gaps"), list) else (
        trace.get("status_notes") or trace.get("missing") or [])
    L.append("")
    if gaps:
        L.append("**缺口 / 异常 / 缺失：**")
        for g in gaps:
            if isinstance(g, dict):
                L.append(f"- [{g.get('type') or g.get('kind')}] {g.get('detail') or g.get('description') or g.get('note')}"
                         + (f"（影响：{g.get('impact')}）" if g.get("impact") else ""))
            else:
                L.append(f"- {g}")
    else:
        L.append("**缺口 / 异常 / 缺失：** 本次记录未列出（不代表不存在；见限制）。")
    cov = trace.get("coverage")
    if isinstance(cov, dict):
        L.append("")
        L.append(f"- 覆盖声明：完成任务={cov.get('completed_sources') or cov.get('completed')}；"
                 f"未完成={cov.get('not_completed_sources') or cov.get('not_completed')}；"
                 f"complete={cov.get('complete')}")
    lims = trace.get("limits") or []
    L.append("")
    L.append("**检索局限：** " + ("；".join(str(x) for x in lims) if lims else "（未声明）"))
    L.append("")

    L.append("## 3. 逐篇质量评价（维度—判断—证据—等级）")
    for d in docs:
        g = d["grade"]
        L.append("")
        L.append(f"### [{d['doc']}] {d.get('title') or d.get('label') or ''}")
        L.append("")
        L.append(f"- 研究类型：`{d['study_type']}`；文本范围：`{d['scope']}`；总体风险：**{g['overall_risk']}**；"
                 f"可信度：{g['confidence']}；证据覆盖：{g['evidence_coverage']:.2f}；"
                 f"报告完整性：{'' if g['reporting_completeness'] is None else format(g['reporting_completeness'], '.2f')}")
        L.append(f"- 风险驱动项：high={g['high_risk_drivers']}；some={g['some_concern_drivers']}；unclear={g['unclear_drivers']}")
        L.append(f"- 分级规则执行：{g['threshold_rule']}")
        L.append("")
        L.append("| 核心维度 | 判断 | 理由 | 证据 |")
        L.append("|---|---|---|---|")
        for k in ("design_conduct", "sample_sampling", "measurement_outcomes", "statistical_reporting"):
            dm = d["domains"][k]
            L.append(f"| {k} | **{dm['judgment']}** | {md_escape(dm['rationale'])} | "
                     f"{', '.join(dm['evidence']) or '—'} |")
        if d["type_checkpoints"]:
            L.append("")
            L.append("| 研究类型检查点 | 判断 | 理由 | 证据 |")
            L.append("|---|---|---|---|")
            for cp in d["type_checkpoints"]:
                L.append(f"| {md_escape(cp['id'] + ' ' + cp['name'])} | **{cp['judgment']}** | "
                         f"{md_escape(cp['rationale'])} | {', '.join(cp['evidence']) or '—'} |")
        if d["reporting"]:
            L.append("")
            L.append("| 报告条目 | 状态 | 说明 | 证据 |")
            L.append("|---|---|---|---|")
            for r in d["reporting"]:
                L.append(f"| {md_escape(r['item'])} | {r['status']} | {md_escape(r['note'])} | "
                         f"{', '.join(r['evidence']) or '—'} |")
        # evidence details for this doc
        ev_ids = []
        for dm in d["domains"].values():
            ev_ids.extend(dm["evidence"])
        for cp in d["type_checkpoints"]:
            ev_ids.extend(cp["evidence"])
        for r in d["reporting"]:
            ev_ids.extend(r["evidence"])
        seen = []
        for x in ev_ids:
            if x not in seen:
                seen.append(x)
        if seen:
            L.append("")
            L.append("证据定位：")
            for eid in seen:
                item = ev_by_global.get(f"{d['doc']}:{eid}")
                if not item:
                    L.append(f"- `{eid}`：未在证据登记表中找到（不应发生）")
                    continue
                if item["kind"] == "absence":
                    L.append(f"- `{eid}`（未报告；全文检索词={item.get('search_terms')}）→ {item['status']}")
                else:
                    loc = item.get("locator") or {}
                    L.append(f"- `{eid}` “{md_escape(item['quote'])[:300]}” — {item['doc_id']} "
                             f"{loc.get('block_id')} p{loc.get('page')} §{loc.get('section')} [{item['status']}]")
        if d.get("notes"):
            L.append("")
            L.append(f"备注：{d['notes']}")
        if d.get("limitations"):
            L.append("")
            L.append("该篇局限：" + "；".join(str(x) for x in d["limitations"]))
    L.append("")

    L.append("## 4. 人工复核记录")
    L.append("")
    L.append(f"- 复核状态：`{review_log.get('review_status')}`；复核人：{review_log.get('reviewer') or '未记录'}")
    entries = review_log.get("entries") or []
    if entries:
        L.append("")
        L.append("| 条目 | 对象 | 记录判断 | 分歧 | 裁决 |")
        L.append("|---|---|---|---|---|")
        for e in entries:
            L.append(f"| {md_escape(e.get('entry_id') or '')} | {md_escape(e.get('target') or e.get('doc') or '')} | "
                     f"{md_escape(e.get('recorded_judgment') or e.get('judgment') or '')} | "
                     f"{md_escape(e.get('disagreement') or '')} | {md_escape(e.get('adjudication') or '')} |")
    od = review_log.get("open_disagreements") or []
    L.append("")
    L.append("未决分歧：" + ("；".join(str(x) for x in od) if od else "无（或未做独立复核，见复核状态）"))
    ru = review_log.get("rule_updates") or []
    if ru:
        L.append("")
        L.append("量表/判据改进记录：")
        for u in ru:
            if isinstance(u, dict):
                L.append(f"- [{u.get('status')}] {u.get('change')}（原因：{u.get('reason')}）")
    rlim = review_log.get("limitations") or []
    if rlim:
        L.append("")
        L.append("复核局限：" + "；".join(str(x) for x in rlim))
    L.append("")

    L.append("## 5. 方法、局限与可复现性")
    L.append("")
    L.append("- 流程：`probe_env` → `discover_input` → `extract_docs` →（通读材料，写 `work/appraisal.json`）→ "
             "`grade_appraisal`（证据落地 + 规则重算）→ `assemble_outputs` → `validate_outputs`。")
    L.append("- 所有判断均绑定证据：逐字引文（允许省略号分段，须逐段命中）或经全文检索确认的未报告项；"
             "证据不可解析时 `grade_appraisal.py` 拒绝通过。")
    L.append("- 未使用任何案例预置答案；等级由维度判断按固定阈值计算，不由模型直接给总评。")
    L.append("- 本包不替代同行评审、事实核验、临床/政策决策。")
    if summary.get("input_state_hints"):
        L.append("- 输入状态提示（由 case.json 原样摘录，需在限制中体现）：")
        for h in summary["input_state_hints"][:20]:
            L.append(f"  - `{h.get('path')}` = {h.get('value')}")
    if summary.get("limitations"):
        L.append("- 本次限制：")
        for x in summary["limitations"]:
            L.append(f"  - {x}")
    L.append("")
    return "\n".join(L)


def json_similar(v):
    import json
    try:
        return json.dumps(v, ensure_ascii=False)[:300]
    except Exception:  # noqa: BLE001
        return str(v)[:300]


CONTRACT_ALIASES = {
    "quality_appraisal": "quality_appraisal.json", "appraisal": "quality_appraisal.json",
    "quality_evaluation": "quality_appraisal.json", "evaluation": "quality_appraisal.json",
    "quality": "quality_appraisal.json", "scores": "quality_appraisal.json",
    "evidence": "evidence.json", "evidence_registry": "evidence.json",
    "retrieval_trace": "retrieval_trace.json", "search_trace": "retrieval_trace.json",
    "candidates": "retrieval_trace.json", "search": "retrieval_trace.json",
    "review_log": "review_log.json", "review": "review_log.json",
    "report": "appraisal_report.md", "report_md": "appraisal_report.md",
    "appraisal_report": "appraisal_report.md", "markdown": "appraisal_report.md",
}


def pick_artifact(field, artifacts):
    fl = field.lower().strip()
    if fl in CONTRACT_ALIASES:
        return CONTRACT_ALIASES[fl]
    for key, content in artifacts.items():
        if key.lower().replace("_", "") in fl.replace("_", ""):
            return key
    if any(w in fl for w in ("appraisal", "quality", "evaluat")):
        return "quality_appraisal.json"
    if "evidence" in fl:
        return "evidence.json"
    if any(w in fl for w in ("retriev", "search", "candidate", "quer", "screen")):
        return "retrieval_trace.json"
    if any(w in fl for w in ("review", "log")):
        return "review_log.json"
    if any(w in fl for w in ("report", "markdown", "md")):
        return "appraisal_report.md"
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--output", default="/app/output")
    a = ap.parse_args()
    inp, work, out = Path(a.input), Path(a.work), Path(a.output)
    out.mkdir(parents=True, exist_ok=True)
    errors, warnings = [], []

    manifest = S.read_json(work / "input_manifest.json", {}) or {}
    graded = S.read_json(work / "appraisal.graded.json", None)
    ev = S.read_json(work / "evidence.json", None)
    idx = S.read_json(work / "source_index.json", {}) or {}
    trace = S.read_json(work / "retrieval_trace.json", None)
    review_log = S.read_json(work / "review_log.json", None)
    for name, obj in (("appraisal.graded.json", graded), ("evidence.json", ev),
                      ("retrieval_trace.json", trace), ("review_log.json", review_log)):
        if obj is None:
            errors.append(f"work/{name} missing — run the earlier steps first")
    if errors:
        print("RESULT: FAIL")
        for e in errors:
            print("ERROR:", e)
        return 1

    case_id = manifest.get("case_id") or graded.get("case_id") or trace.get("case_id") or ""
    if not case_id:
        errors.append("case_id missing in input manifest/graded appraisal/retrieval trace")
    if graded.get("case_id") and manifest.get("case_id") and graded["case_id"] != manifest["case_id"]:
        warnings.append("appraisal case_id differs from input_manifest case_id; using manifest value")
    if graded.get("research_question") and str(trace.get("research_question") or "").strip() and \
            str(graded["research_question"]).strip() != str(trace["research_question"]).strip():
        warnings.append("research_question differs between appraisal and retrieval_trace")

    docs = idx.get("documents", [])
    hay = []
    if (work / "case.pretty.json").exists():
        hay.append((work / "case.pretty.json").read_text(encoding="utf-8", errors="replace"))
    for d in docs:
        hay.append(d.get("text", ""))
    raw_haystack = "\n".join(hay)

    trace = dict(trace)
    trace.setdefault("case_id", case_id)
    cands = TR.normalise_candidates(trace)
    for c in cands:
        c.setdefault("case_id", case_id)
    if "candidates" not in trace:
        trace["candidates"] = cands

    evidence_items = list(ev.get("items") or [])
    evidence_items = resolve_candidate_quotes(trace, cands, docs, evidence_items, errors)
    evidence_ids = {it["evidence_id"] for it in evidence_items}
    doc_ids = {d["id"] for d in docs}
    terrs, twarns, cands = TR.validate_retrieval_trace(trace, raw_haystack, doc_ids, evidence_ids, manifest)
    errors.extend(terrs)
    warnings.extend(twarns)

    validate_review_log(review_log, errors, warnings)

    # ---- status ----
    gdocs = graded.get("documents", []) or []
    scopes = {d.get("scope") for d in gdocs}
    cov = trace.get("coverage") if isinstance(trace.get("coverage"), dict) else {}
    if not gdocs:
        status = "failed"
    elif scopes & {"abstract_only", "unknown"} or cov.get("complete") is False or \
            manifest.get("state_hints") and TR.hints_indicate_partial(manifest.get("state_hints")):
        status = "partial"
    else:
        status = "ok"

    if errors:
        print("RESULT: FAIL")
        for e in errors[:80]:
            print("ERROR:", e)
        if len(errors) > 80:
            print(f"... {len(errors) - 80} more errors")
        return 1

    # ---- compose final artifacts ----
    ev_doc = {"generated_at": S.now_iso(), "case_id": case_id,
              "items": evidence_items,
              "counts": {k: sum(1 for i in evidence_items if i["status"] == k)
                         for k in sorted({i["status"] for i in evidence_items})}}
    trace_doc = dict(trace)
    trace_doc["case_id"] = case_id
    trace_doc["candidates"] = cands
    trace_doc["evidence_refs"] = sorted({str(x) for c in cands for x in (c.get("evidence") or [])})
    if not trace_doc.get("duplicates") and trace_doc.get("dedup"):
        trace_doc["duplicates"] = trace_doc["dedup"]

    review_doc = dict(review_log)
    review_doc["case_id"] = case_id
    review_doc["generated_at"] = S.now_iso()

    report_md = render_report(case_id, graded, trace_doc, review_doc, evidence_items, cands, manifest, status)

    quality_doc = {
        "generated_at": S.now_iso(), "case_id": case_id,
        "research_question": graded.get("research_question", ""),
        "rubric_version": graded.get("summary", {}).get("rubric_version", "quality-appraisal-v1"),
        "summary": graded.get("summary", {}),
        "documents": gdocs,
        "evidence_counts": ev_doc["counts"],
        "limitations": graded.get("summary", {}).get("limitations", []),
        "sources": [{"id": d["id"], "path": d.get("path"), "role": d.get("role"),
                     "chars": d.get("chars"), "sha256": d.get("sha256") or d.get("text_hash"),
                     "duplicate_of": d.get("duplicate_of")} for d in docs],
        "method": {
            "appraisal_dimensions": ["design_conduct", "sample_sampling", "measurement_outcomes",
                                     "statistical_reporting"],
            "judgment_scale": ["low_concern", "some_concerns", "high_concern", "unclear", "not_applicable"],
            "grade_rule": "any high -> high; else any some -> some_concerns; else any unclear/NA -> unclear; else low",
            "abstract_only_rule": "low_concern forbidden; overall capped to unclear when low",
        },
    }

    artifacts = {
        "quality_appraisal.json": S.json.dumps(quality_doc, ensure_ascii=False, indent=2) + "\n",
        "evidence.json": S.json.dumps(ev_doc, ensure_ascii=False, indent=2) + "\n",
        "retrieval_trace.json": S.json.dumps(trace_doc, ensure_ascii=False, indent=2) + "\n",
        "review_log.json": S.json.dumps(review_doc, ensure_ascii=False, indent=2) + "\n",
        "appraisal_report.md": report_md + "\n",
    }
    for name, content in artifacts.items():
        (out / name).write_text(content, encoding="utf-8")

    # ---- contract mapping ----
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
            if artifact:
                content = artifacts[artifact]
                if Path(fname).name == "result.json":
                    fname = f"contract_{i}_{Path(fname).name}"
            else:
                content = S.json.dumps({"field": field, "note": "no dedicated artifact; see result.json",
                                        "artifacts": sorted(artifacts)}, ensure_ascii=False, indent=2) + "\n"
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
                {"field": field, "note": "generic contract slot", "summary": graded.get("summary", {}),
                 "artifacts": sorted(artifacts)}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            output_files[str(field)] = fname

    result = {
        "case_id": case_id,
        "status": status,
        "skill": "literature-quality-appraisal",
        "skill_version": "1.0.0",
        "output_files": output_files,
        "summary": {
            "n_documents": graded.get("summary", {}).get("n_documents"),
            "overall_risk_counts": graded.get("summary", {}).get("overall_risk_counts"),
            "scope_counts": graded.get("summary", {}).get("scope_counts"),
            "confidence_counts": graded.get("summary", {}).get("confidence_counts"),
            "evidence_counts": ev_doc["counts"],
            "candidate_count": len(cands),
            "duplicate_groups": len(trace_doc.get("duplicates") or []),
            "gaps": len(trace_doc.get("gaps") or []),
        },
        "sources": quality_doc["sources"],
        "uncertainty": [str(x) for x in (graded.get("summary", {}).get("limitations") or [])] +
                       [str(x) for x in (trace_doc.get("limits") or [])],
        "change_records": [
            {"at": S.now_iso(), "change": "initial assembly",
             "reason": "assembled from work/appraisal.graded.json, retrieval_trace.json, review_log.json"},
        ],
        "run": {"generated_at": S.now_iso(), "python": sys.version.split()[0],
                "input_dir": str(inp), "work_dir": str(work), "output_dir": str(out),
                "scripts": ["probe_env.py", "discover_input.py", "extract_docs.py",
                            "grade_appraisal.py", "assemble_outputs.py", "validate_outputs.py"]},
    }
    for field, rel in output_files.items():
        if field in RESERVED or field in ("case_id", "status"):
            continue
        result[field] = rel
    (out / "result.json").write_text(S.json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("WROTE:", ", ".join(sorted(p.name for p in out.iterdir() if p.is_file())))
    print("CASE_ID:", case_id, "| STATUS:", status)
    print("OUTPUT_CONTRACT_FIELDS:", output_files if output_files else "(no contract found)")
    for w in warnings:
        print("WARN:", w)
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
