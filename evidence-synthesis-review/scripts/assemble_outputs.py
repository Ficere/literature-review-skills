#!/usr/bin/env python3
"""Assemble the final deliverables in --output from validated work products.

Writes: review.md, evidence_matrix.csv, evidence_matrix.json, protocol.json,
claims.json, uncertainty.json, verification_report.json, sources_manifest.json,
(result.json). Then maps every `output_contract` field to a concrete file and
writes that file under the contract's filename when one is named.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import drslib as L  # noqa: E402

DEFAULTS = {
    "review": "review.md",
    "matrix_csv": "evidence_matrix.csv",
    "matrix_json": "evidence_matrix.json",
    "protocol": "protocol.json",
    "claims": "claims.json",
    "uncertainty": "uncertainty.json",
    "verification": "verification_report.json",
    "sources": "sources_manifest.json",
    "evidence": "evidence.json",
    "result": "result.json",
}


def md_escape(s) -> str:
    return str(s if s is not None else "").replace("|", "\\|").replace("\n", " ").strip()


def classify(field: str, candidate: str) -> str:
    t = (field + " " + candidate).lower()
    ext = candidate.rsplit(".", 1)[-1].lower() if "." in candidate else ""
    if ext == "csv" or any(k in t for k in ("matrix", "table", "csv", "screening_table", "extraction")):
        return "matrix_csv"
    if "protocol" in t or "screening_plan" in t or "method" in t or "criteria" in t:
        return "protocol"
    if "uncertaint" in t or "limitation" in t or "gap" in t:
        return "uncertainty"
    if "claim" in t or "finding" in t or "synthesis" in t or "conclusion" in t:
        if ext == "md":
            return "review"
        return "claims"
    if "evidence" in t:
        if ext == "csv":
            return "matrix_csv"
        if ext in ("md", ""):
            return "review"
        return "evidence"
    if "source" in t or "reference" in t or "bibliograph" in t:
        if ext in ("md", ""):
            return "review"
        return "sources"
    if "result" in t:
        return "result"
    if ext in ("md", "txt", ""):
        return "review"
    if ext == "json":
        return "claims"
    return "review"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--output", default="/app/output")
    a = ap.parse_args()
    work, out = Path(a.work), Path(a.output)
    out.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    info = L.read_json(work / "case_info.json", {}) or {}
    sources_doc = L.read_json(work / "sources.json", {}) or {}
    sources = sources_doc.get("sources", [])
    protocol = L.read_json(work / "protocol.json", {}) or {}
    evidence = L.read_json(work / "evidence.json", {}) or {}
    claims_doc = L.read_json(work / "claims.json", {}) or {}
    validation = L.read_json(work / "validation.json", {}) or {}
    records = evidence.get("records") or []
    log = evidence.get("screening_log") or []
    claims = claims_doc.get("claims") or []
    conflicts = claims_doc.get("conflicts") or []
    gaps = claims_doc.get("gaps") or []
    uncertainty = claims_doc.get("uncertainty") or []
    case_id = info.get("case_id") or "unknown-case"
    rq = protocol.get("research_question") or info.get("research_question") or ""
    bmap = {b["block_id"]: (s, b) for s in sources for b in s.get("blocks", [])}
    status = "ok" if validation.get("ok") else "partial"
    gate_errors = []
    status_notes = []
    if not validation.get("ok"):
        status_notes.append("validation.json 未通过：结果标记为 partial，见 verification_report.json")
    if not rq:
        status_notes.append("research_question 为空")

    # ------------------------------------------------------------ evidence matrix
    fields = [str(f) for f in (protocol.get("evidence_fields") or []) if str(f).strip()]
    base_cols = ["record_id", "source_id", "citation", "study_type", "population",
                 "intervention_or_exposure", "comparator", "outcome", "key_result", "limitations"]
    extra = [f for f in fields if f not in base_cols]
    cols = base_cols + extra + ["decision", "criterion_ids", "reason", "block_id", "locator", "quote", "source_path"]
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(cols)
    for r in records:
        scr = r.get("screening") or {}
        bid = str(scr.get("block_id") or "")
        loc = bmap[bid][1]["locator"] if bid in bmap else ""
        path = bmap[bid][0]["path"] if bid in bmap else ""
        row = [r.get("record_id", ""), r.get("source_id", ""), r.get("citation", ""),
               r.get("study_type", ""), r.get("population", ""), r.get("intervention_or_exposure", ""),
               r.get("comparator", ""), r.get("outcome", ""), r.get("key_result", ""), r.get("limitations", "")]
        row += [r.get(f, "") for f in extra]
        row += [scr.get("decision", ""), ";".join(str(c) for c in (scr.get("criterion_ids") or [])),
                scr.get("reason", ""), bid, loc, scr.get("quote", ""), path]
        w.writerow([("" if v is None else str(v)).replace("\n", " ") for v in row])
    matrix_csv = buf.getvalue()
    matrix_json = {
        "case_id": case_id, "fields": fields, "columns": cols,
        "records": [{**{c: r.get(c, "") for c in base_cols + extra},
                     "screening": r.get("screening") or {}} for r in records],
        "screening_log": log,
    }

    # ------------------------------------------------------------------ review.md
    L_ = []
    L_.append(f"# 深度研究综述：{rq}\n")
    L_.append(f"- **Case**：`{case_id}`  ")
    L_.append(f"- **状态**：`{status}`  ")
    L_.append(f"- **生成时间（UTC）**：{now}  ")
    L_.append(f"- **来源**：{len(sources)} 个文件（材料 {sum(1 for s in sources if s.get('role') == 'material')} 个），"
              f"证据记录 {len(records)} 条（纳入 {sum(1 for r in records if str((r.get('screening') or {}).get('decision')) == 'include')} 条）  ")
    L_.append(f"- **校验**：{'PASS' if validation.get('ok') else 'FAIL'}"
              f"（errors={len(validation.get('errors') or [])}, warnings={len(validation.get('warnings') or [])}）\n")
    L_.append("## 1. 研究问题与范围\n")
    L_.append(f"**研究问题**：{rq}\n")
    scope = protocol.get("scope") or {}
    if scope:
        L_.append("**范围**：\n")
        for k, v in scope.items():
            if isinstance(v, list):
                v = "；".join(str(x) for x in v)
            elif isinstance(v, dict):
                v = json.dumps(v, ensure_ascii=False)
            L_.append(f"- `{k}`：{v}")
        L_.append("")
    L_.append("## 2. 检索与纳排规则（prospective protocol）\n")
    ss = protocol.get("search_strategy") or {}
    if ss:
        for k, v in ss.items():
            if isinstance(v, list):
                L_.append(f"- **{k}**：")
                for x in v:
                    L_.append(f"  - {x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)}")
            else:
                L_.append(f"- **{k}**：{v}")
        L_.append("")
    scr = protocol.get("screening") or {}
    L_.append("**纳入标准**：")
    for c in scr.get("inclusion_criteria") or []:
        if isinstance(c, dict):
            L_.append(f"- [{c.get('id', '')}] {c.get('criterion', '')}")
        else:
            L_.append(f"- {c}")
    L_.append("\n**排除标准**：")
    for c in scr.get("exclusion_criteria") or []:
        if isinstance(c, dict):
            L_.append(f"- [{c.get('id', '')}] {c.get('criterion', '')}")
        else:
            L_.append(f"- {c}")
    if scr.get("decision_rule"):
        L_.append(f"\n**判定规则**：{scr.get('decision_rule')}\n")
    L_.append("## 3. 证据矩阵（摘要）\n")
    L_.append("| record | 来源 | 引用 | 设计/类型 | 关键结果 | 决策 | 定位 |")
    L_.append("|---|---|---|---|---|---|---|")
    for r in records:
        s2 = r.get("screening") or {}
        bid = str(s2.get("block_id") or "")
        ref = f"`{bid}`" + (f" ({bmap[bid][1]['locator']})" if bid in bmap else "")
        L_.append("| " + " | ".join(md_escape(x) for x in (
            r.get("record_id", ""), r.get("source_id", ""), r.get("citation", ""),
            r.get("study_type", ""), r.get("key_result", ""), s2.get("decision", ""), ref)) + " |")
    L_.append("")
    if log:
        L_.append("**未进入矩阵的来源（排除/不明确）**：\n")
        L_.append("| 来源 | 决策 | 理由 | 依据 |")
        L_.append("|---|---|---|---|")
        for e in log:
            bid = str(e.get("block_id") or "")
            L_.append("| " + " | ".join(md_escape(x) for x in (
                e.get("source_id", ""), e.get("decision", ""), e.get("reason", ""),
                (f"`{bid}`" if bid else ""))) + " |")
        L_.append("")
    L_.append("## 4. 综合发现（有来源定位）\n")
    if not claims:
        L_.append("_无 claims。_\n")
    for c in claims:
        cid = c.get("claim_id", "")
        ctype = c.get("type", "")
        stmt = c.get("statement", "")
        sups = c.get("support") or []
        refs = []
        for s2 in sups:
            if isinstance(s2, dict) and s2.get("block_id"):
                refs.append(f"[{s2['block_id']}]")
        if c.get("premises"):
            refs.append("premises: " + ", ".join(str(p) if isinstance(p, str) else f"[{p.get('block_id','')}]"
                                               for p in c["premises"]))
        tag = {"fact": "材料事实", "inference": "合理推断", "unknown": "无法确定"}.get(ctype, ctype)
        L_.append(f"- **{cid}（{tag}）** {stmt}"
                  + (f" — 依据：{' '.join(refs)}" if refs else ""))
        if ctype == "inference" and (c.get("reasoning") or c.get("warrant")):
            L_.append(f"  - 推断依据（warrant）：{c.get('reasoning') or c.get('warrant')}")
        if ctype == "unknown" and (c.get("why_unknown") or c.get("reason")):
            L_.append(f"  - 无法确定的原因：{c.get('why_unknown') or c.get('reason')}")
        if c.get("confidence"):
            L_.append(f"  - 置信度：{c.get('confidence')}")
    L_.append("")
    L_.append("## 5. 冲突、证据空白与不确定性\n")
    if conflicts:
        L_.append("**冲突**：")
        for cf in conflicts:
            L_.append(f"- {cf.get('id', '')}: {cf.get('statement') or cf.get('description', '')} → 处理：{cf.get('resolution') or cf.get('handling', '')}")
        L_.append("")
    if gaps:
        L_.append("**证据空白**：")
        for gp in gaps:
            L_.append(f"- {gp.get('id', '')}: {gp.get('statement') or gp.get('description', '')}")
        L_.append("")
    if uncertainty:
        L_.append("**不确定性清单**：")
        for u in uncertainty:
            L_.append(f"- {u.get('id', '')} [{u.get('kind', '')}] {u.get('item') or u.get('description', '')}"
                      + (f" → {u.get('handling') or u.get('treatment')}" if (u.get('handling') or u.get('treatment')) else ""))
        L_.append("")
    L_.append("## 6. 结论与边界\n")
    concl = claims_doc.get("conclusion") or protocol.get("conclusion_note") or ""
    if concl:
        L_.append(str(concl) + "\n")
    else:
        L_.append("结论仅限上述有来源定位的 claim 与证据矩阵；材料未覆盖的问题不作扩展判断，"
                  "推断与事实分开标注，无法确定项列于第 5 节。\n")
    L_.append("**局限与边界**：")
    lims = claims_doc.get("limitations") or protocol.get("limitations") or []
    if not lims:
        lims = ["本综述仅基于给定输入材料，未进行外部联网检索；结论不超出材料证据范围。"]
    for x in (lims if isinstance(lims, list) else [lims]):
        L_.append(f"- {x}")
    L_.append("")
    L_.append("## 7. 来源清单（可追溯）\n")
    for s in sources:
        L_.append(f"- `{s['source_id']}` {s['path']} — {s.get('title', '')}  "
                  f"(sha256 `{s['sha256'][:16]}…`, {s.get('n_blocks', 0)} blocks)")
    L_.append("")
    L_.append("## 8. 可复现与校验\n")
    L_.append("- 所有引文（`block_id`+`quote`）均由 `validate_evidence.py` 在抽取的原文块中逐字（规范化空白/引号/连字符后）核对。")
    L_.append("- claim 中的数字必须出现在所引用块的原文中，或列入 `derived` 并给出可核对公式。")
    L_.append("- 每个材料文件必须进入证据矩阵或 `screening_log`；未覆盖即校验失败。")
    L_.append(f"- 校验记录：`verification_report.json`（ok={validation.get('ok')}, "
              f"checks={len(validation.get('checks') or [])}, errors={len(validation.get('errors') or [])}）。\n")
    review_md = "\n".join(L_) + "\n"

    uncertainty_doc = {
        "case_id": case_id, "uncertainty": uncertainty, "conflicts": conflicts, "gaps": gaps,
        "limitations": claims_doc.get("limitations") or protocol.get("limitations") or [],
        "rules": "材料事实 / 合理推断 / 无法确定 三类分开标注；冲突保留并说明处理；空白不补造。",
    }

    # ---------------------------------------------------------- write base artifacts
    artifacts = {
        "review": review_md,
        "matrix_csv": matrix_csv,
        "matrix_json": matrix_json,
        "protocol": protocol,
        "claims": claims_doc,
        "uncertainty": uncertainty_doc,
        "verification": validation,
        "sources": {"case_id": case_id,
                    "sources": [{k: s.get(k) for k in ("source_id", "path", "role", "kind", "bytes",
                                                       "sha256", "title", "n_blocks")} for s in sources]},
        "evidence": evidence,
    }
    written = {}
    for key, fname in DEFAULTS.items():
        if key in ("result",) or key not in artifacts:
            continue
        content = artifacts[key]
        if isinstance(content, str):
            (out / fname).write_text(content, encoding="utf-8")
        else:
            L.write_json(out / fname, content)
        written[key] = fname

    # --------------------------------------------------------- contract mapping
    entries = info.get("contract_fields") or []
    contract_outputs = {}
    used_names = set(written.values())
    for e in entries:
        field = str(e.get("field") or "")
        cands = list(e.get("candidate_files") or [])
        cand = cands[0] if cands else ""
        kind = classify(field, cand or field)
        if kind == "result":
            contract_outputs[field] = "result.json"
            continue
        content = artifacts.get(kind)
        if content is None:
            kind, content = "review", review_md
        if cand and cand.lower() not in ("result.json",):
            fname = cand
        else:
            fname = DEFAULTS.get(kind, "review.md")
        p = out / fname
        if isinstance(content, str):
            p.write_text(content, encoding="utf-8")
        else:
            L.write_json(p, content)
        used_names.add(fname)
        contract_outputs[field] = fname

    summary = {
        "research_question": rq,
        "sources": len(sources), "materials": sum(1 for s in sources if s.get("role") == "material"),
        "records": len(records),
        "included_records": sum(1 for r in records if str((r.get("screening") or {}).get("decision")) == "include"),
        "excluded_sources": sum(1 for e in log if str(e.get("decision")) == "exclude"),
        "claims": {"total": len(claims),
                   "fact": sum(1 for c in claims if c.get("type") == "fact"),
                   "inference": sum(1 for c in claims if c.get("type") == "inference"),
                   "unknown": sum(1 for c in claims if c.get("type") == "unknown")},
        "conflicts": len(conflicts), "gaps": len(gaps), "uncertainty": len(uncertainty),
        "validation": {"ok": bool(validation.get("ok")),
                       "errors": len(validation.get("errors") or []),
                       "warnings": len(validation.get("warnings") or [])},
    }
    result = {
        "case_id": case_id,
        "status": status,
        "skill": "deep-research-evidence-synthesis",
        "generated_at": now,
        "research_question": rq,
        "summary": summary,
        "outputs": contract_outputs,
        "files": sorted(used_names | {"result.json"}),
        "claims": claims,
        "conflicts": conflicts,
        "gaps": gaps,
        "uncertainty": uncertainty,
        "evidence_matrix": {"file": written.get("matrix_csv"), "json": written.get("matrix_json"),
                            "n_records": len(records)},
        "protocol": {"file": "protocol.json"},
        "sources": [{k: s.get(k) for k in ("source_id", "path", "sha256", "title", "n_blocks")} for s in sources],
        "verification": {"ok": bool(validation.get("ok")), "file": "verification_report.json",
                         "checks": len(validation.get("checks") or []),
                         "errors": validation.get("errors") or [],
                         "warnings": validation.get("warnings") or []},
        "limitations": claims_doc.get("limitations") or protocol.get("limitations") or
                       ["仅基于给定输入材料；推断与无法确定项已分别标注。"],
        "changes": [{"step": "extract", "what": "sources.json 抽取全部输入为可定位文本块"},
                    {"step": "validate", "what": "引文/数字/来源覆盖硬门禁"},
                    {"step": "assemble", "what": "生成综述、证据矩阵与 result.json"}],
        "run": {"work_dir": str(work), "input": str(Path(a.input)), "task_md_present":
                bool(info.get("task_md"))},
    }
    for field, fname in contract_outputs.items():
        if field:
            result[field] = fname
    L.write_json(out / "result.json", result)
    # result self-check
    for field, fname in contract_outputs.items():
        p = out / fname
        if not p.exists() or p.stat().st_size == 0:
            gate_errors.append(f"contract output missing/empty: {field} -> {fname}")
    if not (out / "result.json").exists():
        gate_errors.append("result.json not written")
    L.write_text(out / "run_gate.json", json.dumps(
        {"ok": not gate_errors, "errors": gate_errors, "status_notes": status_notes,
         "outputs": contract_outputs,
         "files": sorted(p.name for p in out.iterdir() if p.is_file())}, ensure_ascii=False, indent=2) + "\n")
    print("STATUS:", status)
    print("CLAIMS:", summary["claims"], "RECORDS:", summary["records"],
          "INCLUDED:", summary["included_records"])
    print("CONTRACT:", contract_outputs or "(none; defaults written)")
    print("FILES:", sorted(p.name for p in out.iterdir() if p.is_file()))
    for e in gate_errors:
        print("GATE_ERROR:", e)
    for e in status_notes:
        print("STATUS_NOTE:", e)
    print("RESULT:", "PASS" if not gate_errors else "FAIL")
    return 0 if not gate_errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
