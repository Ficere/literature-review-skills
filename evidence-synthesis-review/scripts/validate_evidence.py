#!/usr/bin/env python3
"""Hard gate for protocol.json / evidence.json / claims.json.

Every quote must occur verbatim (after drslib.normalize_text) in the cited
block; every material source must be screened (included record or explicit
screening_log); every number in a claim must be grounded in a cited block or
listed in `derived` with a formula. Writes <work>/validation.json.
Exit code 1 on any error.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import drslib as L  # noqa: E402


class Gate:
    def __init__(self):
        self.errors, self.warnings, self.checks = [], [], []

    def err(self, code, msg):
        self.errors.append({"code": code, "message": msg})

    def warn(self, code, msg):
        self.warnings.append({"code": code, "message": msg})

    def check(self, code, ok, msg=""):
        self.checks.append({"code": code, "ok": bool(ok), "message": "" if ok else msg})
        if not ok:
            self.err(code, msg)
        return ok


def as_list(x):
    if x is None:
        return []
    if isinstance(x, list):
        return x
    return [x]


def crit_list(x):
    out = []
    for c in as_list(x):
        if isinstance(c, str):
            out.append({"id": "", "criterion": c})
        elif isinstance(c, dict):
            out.append({"id": str(c.get("id", "")), "criterion": str(c.get("criterion") or c.get("text") or "")})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    a = ap.parse_args()
    work = Path(a.work)
    g = Gate()
    sources_doc = L.read_json(work / "sources.json", {}) or {}
    sources = sources_doc.get("sources", [])
    smap = {s["source_id"]: s for s in sources}
    bmap = {}
    for s in sources:
        for b in s.get("blocks", []):
            bmap[b["block_id"]] = (s, b)
    protocol = L.read_json(work / "protocol.json")
    evidence = L.read_json(work / "evidence.json")
    claims_doc = L.read_json(work / "claims.json")
    for name, obj in (("protocol.json", protocol), ("evidence.json", evidence), ("claims.json", claims_doc)):
        g.check("MISSING_" + name.split(".")[0].upper(), isinstance(obj, dict), f"{name} 缺失或不是 JSON 对象")

    # ------------------------------------------------------------------ protocol
    if isinstance(protocol, dict):
        q = str(protocol.get("research_question", "")).strip()
        g.check("P_QUESTION", len(q) >= 8, "protocol.research_question 为空或过短")
        scope = protocol.get("scope")
        if isinstance(scope, dict):
            g.check("P_SCOPE", any(str(v).strip() for v in scope.values() if not isinstance(v, (list, dict))) or
                    any(v for v in scope.values() if isinstance(v, list)),
                    "protocol.scope 至少填写一个维度（时间/语言/来源类型/领域）")
        else:
            g.err("P_SCOPE", "protocol.scope 缺失")
        scr = protocol.get("screening") or {}
        inc = crit_list(scr.get("inclusion_criteria"))
        exc = crit_list(scr.get("exclusion_criteria"))
        g.check("P_INCLUSION", len(inc) >= 1 and all(c["criterion"] for c in inc),
                "protocol.screening.inclusion_criteria 至少 1 条且含 criterion")
        g.check("P_EXCLUSION", len(exc) >= 1 and all(c["criterion"] for c in exc),
                "protocol.screening.exclusion_criteria 至少 1 条且含 criterion")
        g.check("P_DECISION_RULE", bool(str(scr.get("decision_rule", "")).strip()),
                "protocol.screening.decision_rule 缺失")
        ss = protocol.get("search_strategy") or {}
        has_strategy = bool(ss.get("queries") or ss.get("strategy") or ss.get("sources") or
                            ss.get("stages") or ss.get("screening_stages"))
        g.check("P_SEARCH", has_strategy, "protocol.search_strategy 需给出检索来源/查询/筛选阶段（prospective protocol）")
        ef = [x for x in as_list(protocol.get("evidence_fields")) if str(x).strip()]
        g.check("P_FIELDS", len(ef) >= 3, "protocol.evidence_fields 至少 3 个可比较字段")
        protocol["_inc_ids"] = [c["id"] for c in inc if c["id"]]
        protocol["_exc_ids"] = [c["id"] for c in exc if c["id"]]
    inc_ids = set(((protocol or {}).get("_inc_ids") or []) + [c["id"] for c in crit_list(((protocol or {}).get("screening") or {}).get("inclusion_criteria")) if c.get("id")])
    exc_ids = set(((protocol or {}).get("_exc_ids") or []) + [c["id"] for c in crit_list(((protocol or {}).get("screening") or {}).get("exclusion_criteria")) if c.get("id")])

    def verify_support(sup, where, require_quote=True):
        if not isinstance(sup, dict):
            g.err("SUPPORT_SHAPE", f"{where}: support 必须是对象")
            return False
        sid = str(sup.get("source_id", ""))
        bid = str(sup.get("block_id", ""))
        quote = str(sup.get("quote", ""))
        if bid not in bmap:
            g.err("BLOCK_UNKNOWN", f"{where}: block_id={bid!r} 不存在于 sources.json")
            return False
        src, blk = bmap[bid]
        if sid and sid != src["source_id"]:
            g.err("SOURCE_MISMATCH", f"{where}: source_id={sid} 与 block {bid} 所属 {src['source_id']} 不一致")
            return False
        if require_quote:
            if len(quote.strip()) < 4:
                g.err("QUOTE_EMPTY", f"{where}: quote 为空/过短")
                return False
            if not L.quote_in_text(quote, blk["text"]):
                g.err("QUOTE_NOT_FOUND", f"{where}: quote 未在 {bid} 中逐字找到: {quote[:80]!r}")
                return False
        return True

    # ------------------------------------------------------------------ evidence
    recs = []
    if isinstance(evidence, dict):
        recs = evidence.get("records") or []
        g.check("E_RECORDS_TYPE", isinstance(recs, list), "evidence.records 必须是列表")
        recs = recs if isinstance(recs, list) else []
        ids = set()
        covered = set()
        fields_needed = [x for x in as_list((protocol or {}).get("evidence_fields")) if str(x).strip()]
        for i, r in enumerate(recs):
            where = f"records[{i}]"
            if not isinstance(r, dict):
                g.err("RECORD_SHAPE", f"{where}: 必须是对象")
                continue
            rid = str(r.get("record_id") or "").strip()
            if not rid:
                g.err("RECORD_ID", f"{where}: 缺 record_id")
            elif rid in ids:
                g.err("RECORD_ID_DUP", f"{where}: record_id {rid} 重复")
            ids.add(rid)
            where = f"record {rid or i}"
            sid = str(r.get("source_id") or "")
            if sid not in smap:
                g.err("RECORD_SOURCE", f"{where}: source_id={sid!r} 不在 sources.json")
            else:
                covered.add(sid)
                if smap[sid].get("role") != "material":
                    g.err("RECORD_ROLE", f"{where}: {sid} 的 role={smap[sid].get('role')}，只能把材料文件作为证据记录")
            g.check("RECORD_CITATION_" + str(i), bool(str(r.get("citation") or "").strip()), f"{where}: 缺 citation（作者/年份/标题或来源标识）")
            filled = sum(1 for f in fields_needed if str(r.get(f, "")).strip())
            if fields_needed:
                g.check("RECORD_FIELDS_" + str(i), filled >= 2,
                        f"{where}: 至少 2 个 evidence_fields 非空（当前 {filled}/{len(fields_needed)}）")
            scr = r.get("screening") or {}
            dec = str(scr.get("decision") or "").lower()
            g.check("RECORD_DECISION_" + str(i), dec in ("include", "exclude", "unclear"),
                    f"{where}: screening.decision 必须是 include/exclude/unclear")
            g.check("RECORD_REASON_" + str(i), len(str(scr.get("reason") or "").strip()) >= 4,
                    f"{where}: screening.reason 缺失/过短")
            crits = [str(c) for c in as_list(scr.get("criterion_ids"))]
            for c in crits:
                if c and inc_ids and exc_ids and c not in (inc_ids | exc_ids):
                    g.err("RECORD_CRITERION_UNKNOWN", f"{where}: criterion_id {c} 不在 protocol 纳排条目中")
            if not crits:
                g.warn("RECORD_NO_CRITERION", f"{where}: 未标注 criterion_ids")
            if not (scr.get("block_id") and scr.get("quote")):
                g.err("RECORD_SCREEN_EVIDENCE", f"{where}: screening 需给 block_id + quote 作为纳排依据")
            else:
                verify_support({"source_id": sid, "block_id": scr.get("block_id"), "quote": scr.get("quote")}, where + " screening")
        log = evidence.get("screening_log") or []
        g.check("E_LOG_TYPE", isinstance(log, list), "evidence.screening_log 必须是列表")
        for i, e in enumerate(log if isinstance(log, list) else []):
            where = f"screening_log[{i}]"
            if not isinstance(e, dict):
                g.err("LOG_SHAPE", f"{where}: 必须是对象")
                continue
            sid = str(e.get("source_id") or "")
            if sid not in smap:
                g.err("LOG_SOURCE", f"{where}: source_id={sid!r} 不存在")
                continue
            covered.add(sid)
            if str(e.get("decision") or "").lower() not in ("exclude", "unclear"):
                g.err("LOG_DECISION", f"{where}: decision 必须是 exclude/unclear")
            if len(str(e.get("reason") or "").strip()) < 4:
                g.err("LOG_REASON", f"{where}: reason 缺失/过短")
            if e.get("block_id"):
                if not e.get("quote"):
                    g.err("LOG_QUOTE", f"{where}: 给了 block_id 但缺 quote")
                else:
                    verify_support({"source_id": sid, "block_id": e.get("block_id"), "quote": e.get("quote")}, where)
        materials = {s["source_id"] for s in sources if s.get("role") == "material"}
        missing = sorted(materials - covered)
        g.check("E_COVERAGE", not missing, f"以下材料未被筛选覆盖（需入 records 或 screening_log）: {missing}")
        # record-level decision consistency with protocol ids
        for i, r in enumerate(recs):
            if not isinstance(r, dict):
                continue
    else:
        recs = []

    # -------------------------------------------------------------------- claims
    claims = []
    conflicts, gaps, uncertainty = [], [], []
    if isinstance(claims_doc, dict):
        claims = claims_doc.get("claims") or []
        conflicts = claims_doc.get("conflicts") or []
        gaps = claims_doc.get("gaps") or []
        uncertainty = claims_doc.get("uncertainty") or []
        g.check("C_CLAIMS_TYPE", isinstance(claims, list) and len(claims) >= 1, "claims.claims 必须是非空列表")
        claims = claims if isinstance(claims, list) else []
        cids = set()
        for i, c in enumerate(claims):
            where = f"claim[{i}]"
            if not isinstance(c, dict):
                g.err("CLAIM_SHAPE", f"{where}: 必须是对象")
                continue
            cid = str(c.get("claim_id") or "").strip()
            if not cid:
                g.err("CLAIM_ID", f"{where}: 缺 claim_id")
            elif cid in cids:
                g.err("CLAIM_ID_DUP", f"{where}: claim_id {cid} 重复")
            cids.add(cid)
            where = f"claim {cid or i}"
            ctype = str(c.get("type") or "").lower()
            g.check("CLAIM_TYPE_" + str(i), ctype in ("fact", "inference", "unknown"),
                    f"{where}: type 必须是 fact/inference/unknown")
            stmt = str(c.get("statement") or "").strip()
            g.check("CLAIM_STATEMENT_" + str(i), len(stmt) >= 6, f"{where}: statement 缺失/过短")
            sup = c.get("support") or []
            ok_sup = [verify_support(s, where) for s in sup] if isinstance(sup, list) else []
            derived_pre = c.get("derived") or []
            has_derived = isinstance(derived_pre, list) and any(
                isinstance(d, dict) and len(str(d.get("formula") or "").strip()) >= 3 for d in derived_pre)
            if ctype == "fact":
                g.check("CLAIM_FACT_SUPPORT_" + str(i), (len(sup) >= 1 and any(ok_sup)) or has_derived,
                        f"{where}: fact 至少 1 条可验证 support（block_id+逐字 quote），或 derived 计数（value+formula）")
            elif ctype == "inference":
                premises = c.get("premises") or []
                g.check("CLAIM_INF_PREMISES_" + str(i), isinstance(premises, list) and len(premises) >= 1,
                        f"{where}: inference 必须给 premises（claim_id 或带 quote 的证据）")
                g.check("CLAIM_INF_REASONING_" + str(i), len(str(c.get("reasoning") or c.get("warrant") or "").strip()) >= 6,
                        f"{where}: inference 必须给 reasoning/warrant 说明推断规则")
                for p in premises if isinstance(premises, list) else []:
                    if isinstance(p, str):
                        if p not in cids and p not in (c.get("_all_ids") or []):
                            # allow forward reference within document
                            pass
                    elif isinstance(p, dict):
                        verify_support(p, where + " premise")
            elif ctype == "unknown":
                g.check("CLAIM_UNKNOWN_WHY_" + str(i),
                        len(str(c.get("why_unknown") or c.get("reason") or "").strip()) >= 6,
                        f"{where}: unknown 必须写 why_unknown（材料缺什么/为什么无法确定）")
            # numeric grounding
            text_for_nums = stmt + " " + str(c.get("confidence") or "")
            nums = L.numeric_tokens(text_for_nums)
            cited_text = ""
            for s in sup if isinstance(sup, list) else []:
                if isinstance(s, dict) and s.get("block_id") in bmap:
                    cited_text += " " + bmap[s["block_id"]][1]["text"]
            derived = c.get("derived") or []
            derived_vals = set()
            for d in derived if isinstance(derived, list) else []:
                if isinstance(d, dict):
                    if len(str(d.get("formula") or "").strip()) < 3:
                        g.err("DERIVED_FORMULA", f"{where}: derived 项需 formula")
                    dv = str(d.get("value", "")).replace(",", "")
                    if dv:
                        # formula must be grounded: either count()/n_ over records, or numbers in cited blocks
                        f = str(d.get("formula") or "")
                        f_tokens = L.numeric_tokens(f)
                        f_ok = all(L.number_in_text(t, cited_text) for t in f_tokens) or \
                            bool(re.search(r"(count|n_records|included|excluded|records|sources)\s*\(", f, re.I))
                        if not f_ok:
                            g.err("DERIVED_FORMULA_UNGROUNDED", f"{where}: derived formula 中的数字未在引用块出现且不是可核对计数: {f!r}")
                        derived_vals.add(dv)
            ungrounded = []
            if ctype == "unknown":
                nums = []
            for tok in nums:
                if L.number_in_text(tok, cited_text):
                    continue
                if tok in derived_vals:
                    continue
                ungrounded.append(tok)
            g.check("CLAIM_NUMBERS_" + str(i), not ungrounded,
                    f"{where}: 数字 {sorted(set(ungrounded))} 未在引用块中出现，也未列入 derived（值+formula）")
        # premise ids validated after collecting all ids
        for i, c in enumerate(claims):
            if not isinstance(c, dict) or str(c.get("type") or "").lower() != "inference":
                continue
            for p in c.get("premises") or []:
                if isinstance(p, str) and p and p not in cids and not p.startswith("S"):
                    g.err("PREMISE_UNKNOWN", f"claim {c.get('claim_id', i)}: premise {p!r} 不是已有 claim_id 或带 quote 的证据对象")
        g.check("C_CONFLICTS_TYPE", isinstance(conflicts, list), "claims.conflicts 必须是列表")
        g.check("C_GAPS_TYPE", isinstance(gaps, list), "claims.gaps 必须是列表")
        g.check("C_UNCERTAINTY", isinstance(uncertainty, list) and len(uncertainty) >= 1,
                "claims.uncertainty 至少 1 条（冲突/偏倚/空白/无法确定项，或明确写 none identified 及理由）")
        for i, u in enumerate(uncertainty if isinstance(uncertainty, list) else []):
            if not isinstance(u, dict) or len(str(u.get("item") or u.get("description") or "").strip()) < 4:
                g.err("UNCERTAINTY_SHAPE", f"uncertainty[{i}]: 需 item/description")
            else:
                if not str(u.get("handling") or u.get("treatment") or "").strip():
                    g.warn("UNCERTAINTY_HANDLING", f"uncertainty[{i}]: 缺 handling（如何在结论中处理）")
        for i, cf in enumerate(conflicts if isinstance(conflicts, list) else []):
            if not isinstance(cf, dict) or len(str(cf.get("statement") or cf.get("description") or "").strip()) < 6:
                g.err("CONFLICT_SHAPE", f"conflicts[{i}]: 需 statement/description")
            elif not str(cf.get("resolution") or cf.get("handling") or "").strip():
                g.err("CONFLICT_RESOLUTION", f"conflicts[{i}]: 需 resolution（如何解释/保留冲突）")
        for i, gp in enumerate(gaps if isinstance(gaps, list) else []):
            if not isinstance(gp, dict) or len(str(gp.get("statement") or gp.get("description") or "").strip()) < 6:
                g.err("GAP_SHAPE", f"gaps[{i}]: 需 statement/description")
        if not conflicts:
            g.warn("NO_CONFLICTS", "claims.conflicts 为空：若材料间无冲突请保留空列表，并在 review 的边界中说明")
        if not gaps:
            g.warn("NO_GAPS", "claims.gaps 为空：建议显式写出证据空白")
    else:
        g.err("MISSING_CLAIMS", "claims.json 缺失")

    val = {
        "ok": not g.errors,
        "errors": g.errors,
        "warnings": g.warnings,
        "checks": g.checks,
        "stats": {
            "sources": len(sources), "materials": sum(1 for s in sources if s.get("role") == "material"),
            "records": len(recs), "claims": len(claims), "conflicts": len(conflicts),
            "gaps": len(gaps), "uncertainty": len(uncertainty),
            "included": sum(1 for r in recs if isinstance(r, dict) and str((r.get("screening") or {}).get("decision")) == "include"),
        },
    }
    for c in protocol if False else []:
        pass
    val["stats"]["protocol_present"] = isinstance(protocol, dict)
    L.write_json(work / "validation.json", val)
    print(f"checks: {sum(1 for c in g.checks if c['ok'])}/{len(g.checks)} passed; "
          f"errors={len(g.errors)} warnings={len(g.warnings)}")
    for e in g.errors[:40]:
        print(f"  ERROR {e['code']}: {e['message']}")
    for w in g.warnings[:20]:
        print(f"  WARN  {w['code']}: {w['message']}")
    print("RESULT:", "PASS" if val["ok"] else "FAIL")
    return 0 if val["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
