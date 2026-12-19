#!/usr/bin/env python3
"""Assemble the final audit deliverables from validated work artifacts.

Reads  work/findings.validated.json, work/evidence.json, work/source_index.json,
       work/input_manifest.json, work/rule_candidates.json, work/case.pretty.json
Writes findings.json, checklist.json, evidence.json, boundaries.json, audit_report.md,
       result.json (+ output_contract filenames). Exit 0 only on PASS.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sourcelib as S  # noqa: E402

RESERVED = {"case_id", "status", "sources", "uncertainty", "change_records", "run",
            "output_files", "summary", "report_path"}
CONTRACT_ALIASES = {
    "findings": "findings.json", "findings_json": "findings.json",
    "issues": "findings.json", "audit_findings": "findings.json",
    "checklist": "checklist.json", "coverage": "checklist.json",
    "evidence": "evidence.json", "evidence_registry": "evidence.json",
    "report": "audit_report.md", "report_md": "audit_report.md",
    "audit_report": "audit_report.md", "markdown": "audit_report.md",
    "boundaries": "boundaries.json", "basis_and_boundaries": "boundaries.json",
    "basis": "boundaries.json", "pending_review": "boundaries.json",
    "result": "result.json", "result_json": "result.json",
}


def md(s):
    return str(s if s is not None else "").replace("|", "\\|").replace("\n", " ").strip()


def render_report(case_id, v, ev_by_id, manifest, status):
    s = v["summary"]
    L = []
    L.append(f"# 学术规范与合规审查报告 — {case_id or '(unknown case)'}")
    L.append("")
    L.append(f"- 审查范围：{v.get('scope')}")
    L.append(f"- 生成时间：{v.get('generated_at')}；状态：`{status}`")
    L.append(f"- 问题 {s['n_findings']} 条（严重度 {s['by_severity']}；类型 {s['by_type']}）；"
             f"待复核 {s['n_pending']} 项；未检查 {s['n_not_checked']} 项；"
             f"规则候选 {s['n_rule_candidates']} 个（已处置 {s['n_rule_dispositions']}）")
    L.append("- 说明：本报告是稿件/材料层面的规范与证据审查，不是法务意见或伦理委员会的正式意见；"
             "外部事实（文献元数据、是否重复发表等）未核验时只列待复核，不认定学术不端。")
    L.append("")

    L.append("## 1. 审查覆盖与结果状态")
    L.append("")
    L.append("| 检查面 | 状态 | 相关问题 | 备注 |")
    L.append("|---|---|---|---|")
    for fa in v["facets"]:
        L.append(f"| {md(fa['id'] + (' ' + fa['label'] if fa.get('label') else ''))} | {fa['status']} | "
                 f"{', '.join(fa['finding_ids']) or '—'} | {md(fa.get('notes'))} |")
    L.append("")
    L.append(f"- 结果状态：发现问题 {s['n_findings']} 条；待复核 {s['n_pending']} 项；未检查 {s['n_not_checked']} 项。"
             "未检查/无法核验的范围见第 5、6 节；不对未核实内容作结论。")
    L.append("")

    L.append("## 2. 问题清单（位置—类型—严重度—建议）")
    L.append("")
    if v["findings"]:
        L.append("| ID | 检查面 | 类型 | 严重度 | 问题 | 位置 | 核验状态 |")
        L.append("|---|---|---|---|---|---|---|")
        for f in v["findings"]:
            loc = f["location"]
            L.append(f"| {f['id']} | {md(f['facet'])} | {f['type']} | **{f['severity']}** | {md(f['title'])} | "
                     f"{md(loc.get('doc'))} {md(loc.get('section'))} | {f['verification']} |")
    else:
        L.append("未发现需要报告的问题（范围与限制见后文；这不等于材料没有问题）。")
    L.append("")

    L.append("## 3. 问题详情（原文位置、依据、修改建议）")
    for f in v["findings"]:
        L.append("")
        L.append(f"### {f['id']} [{f['severity']}] {f['title']}")
        L.append("")
        L.append(f"- 检查面 / 类型：`{f['facet']}` / `{f['type']}`；核验：`{f['verification']}`；置信度：{f.get('confidence', 'medium')}")
        L.append(f"- 位置：`{f['location'].get('doc')}` {md(f['location'].get('section'))}")
        if f["location"].get("quote"):
            L.append(f"- 原文：> {md(f['location']['quote'])}")
        for eid in f.get("evidence_ids", []):
            it = ev_by_id.get(eid)
            if not it:
                continue
            if it["kind"] == "absence":
                L.append(f"  - 证据 `{eid}`（未报告；全文检索词={it.get('search_terms')}）→ {it['status']}")
            else:
                loc = it.get("locator") or {}
                L.append(f"  - 证据 `{eid}`：“{md(it['quote'])[:280]}” — {it['doc_id']} {loc.get('block_id')} "
                         f"p{loc.get('page')} §{loc.get('section')}")
        b = f["basis"]
        L.append(f"- 依据：`{b['kind']}` `{b['ref']}`" + (f"（source: {b['source']}）" if b.get("source") else "")
                 + f" — {md(b['explanation'])}")
        L.append(f"- 为什么是问题：{md(f['why'])}")
        L.append(f"- 修改建议：{md(f['revision'])}")
        if f.get("rule_candidate_id"):
            L.append(f"- 来源规则候选：`{f['rule_candidate_id']}`")
    L.append("")

    L.append("## 4. 检查清单（逐项）")
    L.append("")
    L.append("| 检查项 | 检查面 | 结果 | 关联问题 | 说明 |")
    L.append("|---|---|---|---|---|")
    for c in v["checklist"]:
        L.append(f"| {c['id']} {md(c['item'])} | {md(c['facet'])} | {c['result']} | "
                 f"{', '.join(c['finding_ids']) or '—'} | {md(c.get('note'))} |")
    L.append("")

    L.append("## 5. 待复核项（不凭空下结论）")
    L.append("")
    if v["pending_review"]:
        L.append("| ID | 检查面 | 原因 | 还需要什么 | 关联 |")
        L.append("|---|---|---|---|---|")
        for p in v["pending_review"]:
            rel = p.get("finding_id") or p.get("rule_candidate_id") or ""
            L.append(f"| {p['id']} | {md(p['facet'])} | {md(p['reason'])} | {md(p['needed'])} | {rel} |")
    else:
        L.append("无待复核项。")
    L.append("")

    L.append("## 6. 未检查项与适用范围")
    L.append("")
    if v["not_checked"]:
        L.append("| 检查面 | 项目 | 未检查原因 |")
        L.append("|---|---|---|")
        for n in v["not_checked"]:
            L.append(f"| {md(n['facet'])} | {md(n['item'])} | {md(n['reason'])} |")
    else:
        L.append("无未检查项（所有列入清单的项目均已检查）。")
    L.append("")
    if v.get("limits"):
        L.append("**本次审查的限制：**")
        for x in v["limits"]:
            L.append(f"- {x}")
    L.append("")

    L.append("## 7. 规则候选处置（避免漏报与误报）")
    L.append("")
    rc_counts = v.get("rule_candidate_counts") or {}
    L.append(f"- 规则候选计数：{rc_counts if rc_counts else '无'}")
    disps = v.get("rule_dispositions") or []
    if disps:
        L.append("")
        L.append("| 候选 | 处置 | 关联问题 | 理由 |")
        L.append("|---|---|---|---|")
        for d in disps:
            L.append(f"| {d['candidate_id']} | {d['disposition']} | {d.get('finding_id') or '—'} | {md(d.get('reason'))} |")
    L.append("")

    L.append("## 8. 方法、依据来源与边界")
    L.append("")
    L.append("- 流程：`probe_env` → `discover_input` → `extract_docs` → `rule_checks`（确定性候选）→ "
             "Agent 通读全文写 `work/findings.json`（逐条核验、定类型/严重度/建议、处置每个候选）→ "
             "`validate_findings`（证据落地 + 规则门禁）→ `assemble_outputs` → `validate_outputs`。")
    L.append("- 判断分类：`factual_error`（稿件内部/指南可证的事实错误）｜`norm_violation`（规范/指南违反）｜"
             "`evidence_insufficient`（证据/报告不足）｜`suggestion`（建议性意见）｜`pending_review`（待复核）。"
             "严重度：critical/major/minor/info；`critical` 仅限已核验的内部矛盾或输入明确指南要求。")
    L.append("- 依据来源：")
    for b in v.get("basis_sources") or []:
        L.append(f"  - `{b['id']}`（{b['kind']}）{md(b.get('title') or b.get('explanation'))} "
                 f"[used by {', '.join(b.get('used_by') or [])}]" + (f" — {b.get('source')}" if b.get('source') else ""))
    if not v.get("basis_sources"):
        L.append("  - （无问题条目，因而无引用依据；规则库见 `reference/norm_catalogue.json`）")
    L.append("- 学术不端（造假/抄袭/伪造/重复发表等）需要外部证据与正式调查：文本中只作为 `pending_review` 或"
             "提示列出，不在本报告中认定；风格差异不作为违规。")
    L.append("")
    return "\n".join(L)


def pick_artifact(field, artifacts):
    fl = field.lower().strip()
    if fl in CONTRACT_ALIASES:
        return CONTRACT_ALIASES[fl]
    for key in artifacts:
        if key.lower().replace("_", "") in fl.replace("_", ""):
            return key
    if any(w in fl for w in ("finding", "issue", "problem")):
        return "findings.json"
    if any(w in fl for w in ("check", "coverage", "facet", "matrix")):
        return "checklist.json"
    if "evidence" in fl:
        return "evidence.json"
    if any(w in fl for w in ("bound", "basis", "pending", "limit")):
        return "boundaries.json"
    if any(w in fl for w in ("report", "markdown", "md")):
        return "audit_report.md"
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
    v = S.read_json(work / "findings.validated.json", None)
    ev = S.read_json(work / "evidence.json", None)
    idx = S.read_json(work / "source_index.json", {}) or {}
    if v is None or ev is None:
        print("RESULT: FAIL")
        print("ERROR: work/findings.validated.json and/or work/evidence.json missing — run validate_findings.py first")
        return 1
    if not v.get("findings") and not v.get("facets"):
        errors.append("validated findings have no facets/findings")
    case_id = v.get("case_id") or manifest.get("case_id") or ""
    if not case_id:
        errors.append("case_id missing (input_manifest / validated findings)")
    contract = manifest.get("output_contract") or {}
    if errors:
        print("RESULT: FAIL")
        for e in errors:
            print("ERROR:", e)
        return 1

    # status
    statuses = {fa["status"] for fa in v["facets"]}
    extraction_errors = (idx.get("errors") or [])
    if not v["findings"] and not v["checklist"]:
        status = "failed"
    elif statuses & {"partially_checked", "not_checked"} or v.get("not_checked") or extraction_errors:
        status = "partial"
    else:
        status = "ok"

    docs = idx.get("documents", [])
    ev_by_id = {it["evidence_id"]: it for it in ev.get("items", [])}
    report_md = render_report(case_id, v, ev_by_id, manifest, status)

    findings_doc = {
        "generated_at": S.now_iso(), "case_id": case_id, "skill": "academic-compliance-audit",
        "skill_version": "1.0.0",
        "scope": v.get("scope"),
        "outcome": {
            "verdict": ("issues_found" if v["findings"] else
                        ("passed_with_limits" if (v.get("pending_review") or v.get("not_checked") or
                                                  status in ("partial", "failed")) else "passed")),
            "issue_count": len(v["findings"]),
            "issues_by_severity": v["summary"]["by_severity"],
            "issues_by_type": v["summary"]["by_type"],
            "issues_by_facet": v["summary"]["by_facet"],
            "pending_review_ids": [p["id"] for p in v["pending_review"]],
            "not_checked_count": len(v["not_checked"]),
            "facets_with_issues": [fa["id"] for fa in v["facets"] if fa["status"] == "checked_with_findings"],
            "facets_clear": [fa["id"] for fa in v["facets"] if fa["status"] == "checked_no_issue"],
            "facets_partial": [fa["id"] for fa in v["facets"] if fa["status"] in ("partially_checked", "not_checked")],
        },
        "facets": v["facets"],
        "findings": v["findings"],
        "checklist": v["checklist"],
        "pending_review": v["pending_review"],
        "not_checked": v["not_checked"],
        "rule_dispositions": v["rule_dispositions"],
        "rule_candidate_counts": v["rule_candidate_counts"],
        "basis_sources": v["basis_sources"],
        "limits": v["limits"],
        "summary": v["summary"],
        "sources": [{"id": d["id"], "path": d.get("path"), "role": d.get("role"), "chars": d.get("chars"),
                     "sha256": d.get("sha256") or d.get("text_hash")} for d in docs],
    }
    checklist_doc = {
        "generated_at": S.now_iso(), "case_id": case_id,
        "status": status, "facets": v["facets"], "checklist": v["checklist"],
        "pending_review": v["pending_review"], "not_checked": v["not_checked"],
        "rule_candidate_counts": v["rule_candidate_counts"],
        "rule_dispositions": v["rule_dispositions"],
        "summary": v["summary"],
    }
    boundaries_doc = {
        "generated_at": S.now_iso(), "case_id": case_id,
        "scope": v.get("scope"),
        "basis_sources": v["basis_sources"],
        "pending_review": v["pending_review"],
        "not_checked": v["not_checked"],
        "limits": v["limits"],
        "verification_policy": {
            "factual_error": "requires verification=verified and manuscript_internal (>=2 quotes) or input_guideline basis",
            "norm_violation": "requires verified basis: general_norm catalogue id, input_guideline with source, or manuscript_internal",
            "evidence_insufficient": "requires verified absence evidence",
            "pending_review": "used when external verification is needed; not an assertion of error/misconduct",
            "misconduct_allegations": "only as pending_review, never asserted from style or missing statements",
        },
        "disclaimer": "Not legal advice and not a formal ethics-committee opinion; external fact/plagiarism/duplicate-publication checks require authoritative verification.",
    }

    artifacts = {
        "findings.json": S.json.dumps(findings_doc, ensure_ascii=False, indent=2) + "\n",
        "checklist.json": S.json.dumps(checklist_doc, ensure_ascii=False, indent=2) + "\n",
        "evidence.json": S.json.dumps(ev, ensure_ascii=False, indent=2) + "\n",
        "boundaries.json": S.json.dumps(boundaries_doc, ensure_ascii=False, indent=2) + "\n",
        "audit_report.md": report_md + "\n",
    }
    for name, content in artifacts.items():
        (out / name).write_text(content, encoding="utf-8")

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
            if artifact:
                content = artifacts[artifact]
            else:
                content = S.json.dumps({"field": field, "note": "no dedicated artifact",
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
                {"field": field, "note": "generic contract slot", "summary": v.get("summary"),
                 "artifacts": sorted(artifacts)}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            output_files[str(field)] = fname

    result = {
        "case_id": case_id, "status": status, "skill": "academic-compliance-audit",
        "skill_version": "1.0.0",
        "output_files": output_files,
        "summary": {
            "n_findings": len(v["findings"]),
            "by_severity": v["summary"]["by_severity"],
            "by_type": v["summary"]["by_type"],
            "by_facet": v["summary"]["by_facet"],
            "n_pending": len(v["pending_review"]), "n_not_checked": len(v["not_checked"]),
            "n_rule_candidates": v["summary"]["n_rule_candidates"],
            "facets": {fa["id"]: fa["status"] for fa in v["facets"]},
            "verdict": findings_doc["outcome"]["verdict"],
        },
        "sources": findings_doc["sources"],
        "uncertainty": list(v.get("limits") or []) + [
            f"pending review: {p['id']} ({p.get('facet', '')})" for p in v.get("pending_review", [])],
        "change_records": [{"at": S.now_iso(), "change": "initial assembly",
                            "reason": "assembled from work/findings.validated.json + evidence.json"}],
        "run": {"generated_at": S.now_iso(), "python": sys.version.split()[0],
                "input_dir": str(inp), "work_dir": str(work), "output_dir": str(out),
                "scripts": ["probe_env.py", "discover_input.py", "extract_docs.py", "rule_checks.py",
                            "validate_findings.py", "assemble_outputs.py", "validate_outputs.py"]},
    }
    for field, rel in output_files.items():
        if field in RESERVED or field in ("case_id", "status"):
            continue
        result[field] = rel
    (out / "result.json").write_text(S.json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("WROTE:", ", ".join(sorted(p.name for p in out.iterdir() if p.is_file())))
    print("CASE_ID:", case_id, "| STATUS:", status,
          "| FINDINGS:", len(v["findings"]), v["summary"]["by_severity"])
    print("OUTPUT_CONTRACT_FIELDS:", output_files if output_files else "(no contract found)")
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
