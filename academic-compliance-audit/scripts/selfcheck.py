#!/usr/bin/env python3
"""End-to-end self-check on a synthetic, self-authored audit case.

Runs probe_env -> discover_input -> extract_docs -> rule_checks -> validate_findings ->
assemble_outputs -> validate_outputs, then negative tests proving the gates reject
fabricated quotes/norms, mis-typed findings, unverified assertions and missing coverage.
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


Q_RECRUIT = "Adults with type 2 diabetes were recruited from a single outpatient clinic by convenience sampling."
Q_ABS = "We randomly assigned 64 adults with type 2 diabetes to a daily 30-minute walking programme (n=32) or usual care (n=32) for 12 weeks."
Q_MET = "60 participants were randomised (30 per group) to daily walking or usual care for 12 weeks."
Q_P = "The between-group difference in HbA1c was -0.5% (p = 0.03)."
Q_CIT = "Previous trials have reported modest effects [2,5]."
Q_OVER = "These findings prove that walking is the first time an effective lifestyle intervention for type 2 diabetes."
Q_FIG = "Figure 1. HbA1c at baseline and 12 weeks in the walking and usual care groups."
Q_DOI = "doi:10.5555/synthetic.ref.0001"
Q_UNC3 = "[3] Example D."
Q_UNC4 = "[4] Example E."


def build_findings(rc):
    cands = rc["candidates"]
    by_rule = {}
    for c in cands:
        by_rule.setdefault(c["rule_code"], []).append(c)

    def one(rule, contains=None):
        for c in by_rule.get(rule, []):
            if contains is None or contains in (c.get("quote") or ""):
                return c
        raise SystemExit(f"missing rule candidate {rule} contains={contains}")

    c_eth = one("MISSING-ETHICS")
    c_cons = one("MISSING-CONSENT")
    c_reg = one("MISSING-REGISTRATION")
    c_coi = one("MISSING-COI")
    c_fund = one("MISSING-FUNDING")
    c_data = one("MISSING-DATA-AVAILABILITY")
    c_auth = one("MISSING-AUTHOR-CONTRIB")
    c_rep = one("MISSING-REPORTING-GUIDELINE")
    c_cit = one("CITATION-WITHOUT-REFERENCE")
    c_unc3 = one("REFERENCE-NEVER-CITED", "[3]")
    c_unc4 = one("REFERENCE-NEVER-CITED", "[4]")
    c_meta = one("REFERENCE-METADATA-NEEDS-EXTERNAL-CHECK")
    c_n = one("SAMPLE-SIZE-INCONSISTENT")
    c_fig = one("FIGURE-ATTRIBUTION-CHECK")
    c_email = one("PII-EMAIL-CHECK")
    c_over = one("OVERCLAIM-LANGUAGE")

    def absence(cid, local="E1"):
        return {"id": local, "not_reported": True, "search_terms": cid["search_terms"]}

    findings = [
        {"id": "F01", "facet": "facts", "type": "factual_error", "severity": "major",
         "title": "摘要样本量与 Methods 不一致（64 vs 60）",
         "location": {"doc": "D1", "section": "Abstract", "quote": Q_ABS},
         "supporting_evidence": [{"id": "E1", "quote": Q_MET}],
         "basis": {"kind": "manuscript_internal", "ref": "Abstract vs Methods",
                   "explanation": "Abstract reports 64 randomised participants; Methods reports 60 randomised participants; the two totals cannot both be correct without an explanation."},
         "why": "同一试验的随机化总人数在摘要（64）与方法（60）不一致，读者无法判断真实样本量。",
         "revision": "核对实际随机化人数并统一 Abstract 与 Methods 的样本量（正文已写两组各 30 人，合计应为 60）；若 64 与 60 属不同分析集（ITT vs 完成者），必须在摘要与流程中分别标注分母。",
         "verification": "verified", "confidence": "high", "rule_candidate_id": c_n["candidate_id"]},
        {"id": "F02", "facet": "ethics", "type": "norm_violation", "severity": "major",
         "title": "缺少伦理批准声明",
         "location": {"doc": "D1", "section": "Methods", "quote": Q_RECRUIT},
         "supporting_evidence": [absence(c_eth)],
         "basis": {"kind": "input_guideline", "ref": "JG-ETH-1", "source": "case.json#journal_guidelines.requirements[0]",
                   "explanation": "Target journal v3.2 requires an ethics approval statement for human-subjects research; the manuscript reports recruiting adults but full-text search finds no ethics/IRB statement."},
         "why": "涉及人类参与者的研究必须报告伦理审查/豁免，缺失使研究合规性无法核验。",
         "revision": "在 Methods 或声明部分补充伦理批准：批准委员会名称、批准号（或豁免说明）；如实际未申请，需按期刊要求说明豁免依据与替代审查安排。",
         "verification": "verified", "confidence": "high", "rule_candidate_id": c_eth["candidate_id"]},
        {"id": "F03", "facet": "ethics", "type": "norm_violation", "severity": "major",
         "title": "缺少知情同意声明",
         "location": {"doc": "D1", "section": "Methods", "quote": Q_RECRUIT},
         "supporting_evidence": [absence(c_cons)],
         "basis": {"kind": "input_guideline", "ref": "JG-ETH-2", "source": "case.json#journal_guidelines.requirements[1]",
                   "explanation": "Target journal v3.2 requires an informed-consent statement for human research; no consent wording was found."},
         "why": "人类研究需说明知情同意（或豁免），当前稿件无法核验参与者是否知情同意。",
         "revision": "在 Methods 补充知情同意声明（如 'All participants provided written informed consent'），或说明伦理委员会批准的知情同意豁免及理由。",
         "verification": "verified", "confidence": "high", "rule_candidate_id": c_cons["candidate_id"]},
        {"id": "F04", "facet": "academic_integrity", "type": "norm_violation", "severity": "major",
         "title": "缺少利益冲突声明",
         "location": {"doc": "D1", "section": "Methods", "quote": Q_RECRUIT},
         "supporting_evidence": [absence(c_coi)],
         "basis": {"kind": "input_guideline", "ref": "JG-COI-1", "source": "case.json#journal_guidelines.requirements[3]",
                   "explanation": "Target journal v3.2 requires a conflict-of-interest statement; none is present in the full text."},
         "why": "无利益冲突声明，无法判断作者是否存在可能影响研究结论的利益关系。",
         "revision": "补充利益冲突声明（如 'The authors declare no competing interests'）；若存在任何财务或非财务利益，逐一如实披露。",
         "verification": "verified", "confidence": "high", "rule_candidate_id": c_coi["candidate_id"]},
        {"id": "F05", "facet": "ethics", "type": "norm_violation", "severity": "major",
         "title": "缺少临床试验注册信息",
         "location": {"doc": "D1", "section": "Methods", "quote": Q_RECRUIT},
         "supporting_evidence": [absence(c_reg)],
         "basis": {"kind": "input_guideline", "ref": "JG-REG-1", "source": "case.json#journal_guidelines.requirements[2]",
                   "explanation": "The manuscript describes a randomised trial but reports no registry/registration number."},
         "why": "随机对照试验不报告注册信息，无法核验预设结局与事后改动，是期刊强制项。",
         "revision": "在 Methods 或摘要末尾补充试验注册机构与注册号（如 ClinicalTrials.gov NCTxxxxxxxx / ISRCTNxxxxxxxx），并说明主要结局是否与注册一致；若未注册，说明原因。",
         "verification": "verified", "confidence": "high", "rule_candidate_id": c_reg["candidate_id"]},
        {"id": "F06", "facet": "citation", "type": "norm_violation", "severity": "minor",
         "title": "正文引用 [5] 在参考文献表中缺失",
         "location": {"doc": "D1", "section": "Introduction", "quote": Q_CIT},
         "basis": {"kind": "general_norm", "ref": "NORM-CITE-01",
                   "explanation": "In-text citation [5] has no matching numbered entry in the reference list (only [1]-[4] are present)."},
         "why": "正文引用的文献在参考文献表中不存在，读者无法核对论断来源。",
         "revision": "为 [5] 补充完整参考文献条目（作者、题名、期刊、年、卷、页、DOI），或修正正文引用编号使之与现有条目对应；随后按正文引用顺序重排全部编号。",
         "verification": "verified", "confidence": "high", "rule_candidate_id": c_cit["candidate_id"]},
        {"id": "F07", "facet": "citation", "type": "suggestion", "severity": "info",
         "title": "参考文献 [3] 未在正文引用",
         "location": {"doc": "D1", "section": "References", "quote": Q_UNC3},
         "basis": {"kind": "general_norm", "ref": "NORM-CITE-01",
                   "explanation": "Reference [3] appears in the reference list but no in-text citation [3] was found."},
         "why": "未被正文引用的条目不符合编号制参考文献表与正文一一对应的惯例（属建议性清理项）。",
         "revision": "在正文相应位置引用 [3]，或从参考文献表中删除该条目；若保留为补充阅读，请按期刊格式单独标注。",
         "verification": "verified", "confidence": "medium", "rule_candidate_id": c_unc3["candidate_id"]},
        {"id": "F08", "facet": "citation", "type": "suggestion", "severity": "info",
         "title": "参考文献 [4] 未在正文引用",
         "location": {"doc": "D1", "section": "References", "quote": Q_UNC4},
         "basis": {"kind": "general_norm", "ref": "NORM-CITE-01",
                   "explanation": "Reference [4] appears in the reference list but no in-text citation [4] was found."},
         "why": "未被正文引用的条目不符合编号制参考文献表与正文一一对应的惯例（属建议性清理项）。",
         "revision": "在正文相应位置引用 [4]，或从参考文献表中删除该条目；若保留为补充阅读，请按期刊格式单独标注。",
         "verification": "verified", "confidence": "medium", "rule_candidate_id": c_unc4["candidate_id"]},
        {"id": "F09", "facet": "statistics", "type": "evidence_insufficient", "severity": "minor",
         "title": "主要比较仅报告 p 值，缺少效应量与置信区间",
         "location": {"doc": "D1", "section": "Results", "quote": Q_P},
         "supporting_evidence": [{"id": "E1", "not_reported": True,
                                  "search_terms": ["95% confidence interval", "95% CI", "confidence interval"]}],
         "basis": {"kind": "general_norm", "ref": "NORM-STAT-01",
                   "explanation": "Results report p = 0.03 only; no confidence interval or standard error for the between-group difference is reported."},
         "why": "仅报告 p 值无法判断效应大小与估计精度，读者不能评估临床意义。",
         "revision": "在 Results 报告组间差的 95% 置信区间或标准误（如 '-0.5% (95% CI ...)'，数值以实际数据为准）及 t 检验的自由度/假设检验信息。",
         "verification": "verified", "confidence": "high"},
        {"id": "F10", "facet": "privacy_data", "type": "norm_violation", "severity": "minor",
         "title": "缺少数据可用性声明（期刊强制项）",
         "location": {"doc": "D1", "section": "Methods", "quote": Q_RECRUIT},
         "supporting_evidence": [absence(c_data)],
         "basis": {"kind": "input_guideline", "ref": "JG-DATA-1", "source": "case.json#journal_guidelines.requirements[4]",
                   "explanation": "Target journal v3.2 requires a data availability statement; none is present."},
         "why": "缺少数据可用性声明违反目标期刊强制要求，也影响结果可复核性。",
         "revision": "补充数据可用性声明：说明数据是否公开、存放位置/访问条件，或因隐私/伦理限制的具体受限原因。",
         "verification": "verified", "confidence": "high", "rule_candidate_id": c_data["candidate_id"]},
        {"id": "F11", "facet": "academic_integrity", "type": "suggestion", "severity": "info",
         "title": "未说明资助来源",
         "location": {"doc": "D1", "section": "Methods", "quote": Q_RECRUIT},
         "supporting_evidence": [absence(c_fund)],
         "basis": {"kind": "general_norm", "ref": "NORM-FUND-01",
                   "explanation": "No funding statement or 'no specific funding' declaration was found."},
         "why": "资助信息缺失使读者无法判断资助方是否影响研究设计与结论（一般规范，非期刊强制项）。",
         "revision": "补充资助声明（如 'This research received no specific grant...' 或列明基金号），并说明资助方在研究设计、分析与投稿中的角色。",
         "verification": "verified", "confidence": " medium".strip(), "rule_candidate_id": c_fund["candidate_id"]},
        {"id": "F12", "facet": "facts", "type": "suggestion", "severity": "info",
         "title": "讨论使用 'prove/first time' 过度表述",
         "location": {"doc": "D1", "section": "Discussion", "quote": Q_OVER},
         "basis": {"kind": "general_norm", "ref": "NORM-FACT-01",
                   "explanation": "'prove' and 'first time' overstate what a single small single-centre trial can establish."},
         "why": "单中心小样本试验不足以证明因果或'首次'，过度表述会误导读者。",
         "revision": "将 'prove/first time' 改为与证据强度相称的表述（如 'was associated with a modest reduction in this single-centre trial'），并补充与既往研究的比较。",
         "verification": "verified", "confidence": "medium", "rule_candidate_id": c_over["candidate_id"]},
        {"id": "F13", "facet": "copyright", "type": "pending_review", "severity": "minor",
         "title": "Figure 1 来源/许可无法从文本确认",
         "location": {"doc": "D1", "section": "Results", "quote": Q_FIG},
         "basis": {"kind": "general_norm", "ref": "NORM-COPY-01",
                   "explanation": "The Figure 1 caption carries no source/permission/licence statement; whether the figure is original or third-party cannot be decided from the input."},
         "why": "若 Figure 1 为改编/复用第三方图片，缺少来源与许可标注会构成版权风险；仅凭文本无法判定。",
         "revision": "请作者确认 Figure 1 是否原创；若改编或复用，在图注注明来源、许可类型（如 CC BY 4.0）与许可范围，并核对是否需替换为原创图。",
         "verification": "needs_external_check", "confidence": "low", "rule_candidate_id": c_fig["candidate_id"]},
        {"id": "F14", "facet": "citation", "type": "pending_review", "severity": "info",
         "title": "参考文献 [1] DOI/元数据待外部核验",
         "location": {"doc": "D1", "section": "References", "quote": Q_DOI},
         "basis": {"kind": "general_norm", "ref": "NORM-CITE-03",
                   "explanation": "DOI metadata cannot be resolved in this offline run; the identifier should be checked before production."},
         "why": "离线无法解析 DOI，不能确认 [1] 的作者/题名/期刊/年卷页与 DOI 一致。",
         "revision": "在联网环境解析 doi:10.5555/synthetic.ref.0001 并逐项核对作者、题名、期刊、年卷页；无法解析时按稿约要求补全或删除不可核验的 DOI。",
         "verification": "needs_external_check", "confidence": "low", "rule_candidate_id": c_meta["candidate_id"]},
    ]

    def disp(cid, disposition, finding_id="", reason=""):
        return {"candidate_id": cid, "disposition": disposition, "finding_id": finding_id, "reason": reason}

    dispositions = [
        disp(c_eth["candidate_id"], "finding", "F02"),
        disp(c_cons["candidate_id"], "finding", "F03"),
        disp(c_reg["candidate_id"], "finding", "F05"),
        disp(c_coi["candidate_id"], "finding", "F04"),
        disp(c_fund["candidate_id"], "finding", "F11"),
        disp(c_data["candidate_id"], "finding", "F10"),
        disp(c_auth["candidate_id"], "no_issue",
             reason="目标期刊投稿指南 v3.2 未要求作者贡献声明；不构成投稿违规，仅可选建议"),
        disp(c_rep["candidate_id"], "no_issue",
             reason="投稿指南未要求在正文写明报告规范名称；CONSORT 条目属于另行核查，不作为稿件问题"),
        disp(c_cit["candidate_id"], "finding", "F06"),
        disp(c_unc3["candidate_id"], "finding", "F07"),
        disp(c_unc4["candidate_id"], "finding", "F08"),
        disp(c_meta["candidate_id"], "finding", "F14"),
        disp(c_n["candidate_id"], "finding", "F01"),
        disp(c_fig["candidate_id"], "finding", "F13"),
        disp(c_email["candidate_id"], "no_issue",
             reason="通讯作者邮箱属于正常出版信息；未发现患者/参与者可识别信息，不构成隐私问题"),
        disp(c_over["candidate_id"], "finding", "F12"),
    ]

    facets = [
        {"id": "academic_integrity", "label": "学术诚信", "status": "checked_with_findings",
         "finding_ids": ["F04", "F11"], "notes": "COI 缺失；资助未披露（建议）"},
        {"id": "citation", "label": "引用规范", "status": "checked_with_findings",
         "finding_ids": ["F06", "F07", "F08"], "notes": "正文—文献对应、未引用条目；外部元数据待核验（F14）"},
        {"id": "privacy_data", "label": "隐私与数据合规", "status": "checked_with_findings",
         "finding_ids": ["F10"], "notes": "无患者标识符；数据可用性声明缺失"},
        {"id": "copyright", "label": "版权与许可", "status": "partially_checked", "finding_ids": [],
         "notes": "Figure 1 来源/许可无法仅凭文本确认，见 F13/P1 与 not_checked"},
        {"id": "ethics", "label": "伦理审查", "status": "checked_with_findings",
         "finding_ids": ["F02", "F03", "F05"], "notes": "伦理批准、知情同意、试验注册均缺失"},
        {"id": "submission", "label": "投稿要求", "status": "checked_with_findings",
         "finding_ids": ["F10"], "notes": "目标期刊 v3.2 强制声明类条目映射；字数/图数/编号风格通过"},
        {"id": "facts", "label": "事实一致性", "status": "checked_with_findings",
         "finding_ids": ["F01"], "notes": "摘要与方法样本量矛盾；过度表述（建议）"},
        {"id": "statistics", "label": "统计报告", "status": "checked_with_findings",
         "finding_ids": ["F09"], "notes": "主要比较缺效应量与置信区间"},
    ]

    checklist = [
        {"id": "CHK-01", "facet": "academic_integrity", "item": "利益冲突声明是否齐全", "result": "issue",
         "finding_ids": ["F04"], "note": ""},
        {"id": "CHK-02", "facet": "academic_integrity", "item": "重复文本/重复发表迹象", "result": "no_issue",
         "finding_ids": [], "note": "rule_checks 未检出 ≥150 字符的重复段落；外部查重与图像重复不在文本审查范围"},
        {"id": "CHK-03", "facet": "academic_integrity", "item": "资助来源披露", "result": "no_issue",
         "finding_ids": [], "note": "作为建议 F11 列出；投稿指南 v3.2 未强制"},
        {"id": "CHK-04", "facet": "citation", "item": "正文引用与参考文献表一一对应", "result": "issue",
         "finding_ids": ["F06"], "note": "[5] 无对应条目"},
        {"id": "CHK-05", "facet": "citation", "item": "参考文献条目均被正文引用", "result": "issue",
         "finding_ids": ["F07", "F08"], "note": "[3][4] 未被引用"},
        {"id": "CHK-06", "facet": "citation", "item": "外部 DOI/元数据核验", "result": "unverifiable",
         "finding_ids": [], "note": "离线无法解析 DOI；见 F14 与 P2"},
        {"id": "CHK-07", "facet": "privacy_data", "item": "参与者可识别信息", "result": "no_issue",
         "finding_ids": [], "note": "仅发现通讯作者邮箱；无患者标识符；PII 候选已判 no_issue"},
        {"id": "CHK-08", "facet": "privacy_data", "item": "数据可用性声明", "result": "issue",
         "finding_ids": ["F10"], "note": ""},
        {"id": "CHK-09", "facet": "copyright", "item": "图表来源与许可标注", "result": "unverifiable",
         "finding_ids": [], "note": "Figure 1 是否原创未知；见 F13 与 P1"},
        {"id": "CHK-10", "facet": "ethics", "item": "伦理批准声明", "result": "issue",
         "finding_ids": ["F02"], "note": ""},
        {"id": "CHK-11", "facet": "ethics", "item": "知情同意声明", "result": "issue",
         "finding_ids": ["F03"], "note": ""},
        {"id": "CHK-12", "facet": "ethics", "item": "临床试验注册", "result": "issue",
         "finding_ids": ["F05"], "note": ""},
        {"id": "CHK-13", "facet": "submission", "item": "指南强制声明类条目（伦理/COI/数据）", "result": "issue",
         "finding_ids": ["F02", "F04", "F10"], "note": "对应 JG-ETH-1/JG-COI-1/JG-DATA-1"},
        {"id": "CHK-14", "facet": "submission", "item": "摘要字数 ≤250", "result": "no_issue",
         "finding_ids": [], "note": "摘要约 65 词（程序统计，JG-ABS-1）"},
        {"id": "CHK-15", "facet": "submission", "item": "图表数量 ≤5", "result": "no_issue",
         "finding_ids": [], "note": "仅检测到 1 个 Figure 标题（JG-FIG-1）"},
        {"id": "CHK-16", "facet": "submission", "item": "参考文献编号格式（Vancouver）", "result": "no_issue",
         "finding_ids": [], "note": "方括号编号风格符合 JG-REF-1；编号缺失在 F06 报告"},
        {"id": "CHK-17", "facet": "facts", "item": "摘要与方法样本量一致", "result": "issue",
         "finding_ids": ["F01"], "note": ""},
        {"id": "CHK-18", "facet": "statistics", "item": "效应量与不确定性报告", "result": "issue",
         "finding_ids": ["F09"], "note": ""},
        {"id": "CHK-19", "facet": "methods", "item": "报告规范（CONSORT）条目", "result": "no_issue",
         "finding_ids": [], "note": "投稿指南未要求正文声明报告规范；不构成投稿违规"},
    ]

    pending = [
        {"id": "P1", "facet": "copyright", "reason": "Figure 1 来源/许可未知（可能为作者原创）",
         "needed": "作者确认是否原创；若为第三方素材，提供来源与许可（如 CC BY）",
         "finding_id": "F13", "rule_candidate_id": c_fig["candidate_id"]},
        {"id": "P2", "facet": "citation", "reason": "离线无法解析 DOI，不能确认 [1] 元数据一致",
         "needed": "联网解析 doi:10.5555/synthetic.ref.0001 并核对作者/题名/期刊/年卷页",
         "finding_id": "F14"},
    ]
    not_checked = [
        {"facet": "copyright", "item": "Figure 1 是否第三方素材及其许可范围",
         "reason": "输入未说明图片来源；需作者确认或提供许可信息",
         "rule_candidate_id": c_fig["candidate_id"]},
    ]
    return {
        "case_id": "SELF-AUDIT-01",
        "scope": "Synthetic manuscript (D1) checked against the synthetic journal guideline v3.2 and the six compliance facets plus facts/statistics; no external DOI/reference verification or image-data checks possible offline.",
        "facets": facets,
        "findings": findings,
        "checklist": checklist,
        "pending_review": pending,
        "not_checked": not_checked,
        "rule_dispositions": dispositions,
        "limits": [
            "仅依据 case 内 manuscript.md 与合成投稿指南 v3.2 审查；未联网核验 DOI/文献元数据，未做图像重复/原始数据分析。",
            "合成自检示例，非正式案例结果。",
        ],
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
    check(man.get("case_id") == "SELF-AUDIT-01", "discover_input finds case_id")
    check("findings" in (man.get("output_contract") or {}), "discover_input extracts output_contract")
    p = run([HERE / "extract_docs.py", "--input", case, "--work", work])
    mats = read(work / "materials.json", {})
    ids = [d["id"] for d in mats.get("documents", [])]
    check(p.returncode == 0 and ids == ["D1"], f"extract_docs indexes manuscript as D1 (got {ids})")

    p = run([HERE / "rule_checks.py", "--work", work])
    rc = read(work / "rule_candidates.json", {})
    codes = sorted(rc.get("candidate_counts", {}).keys())
    check(p.returncode == 0 and len(rc.get("candidates", [])) >= 12,
          f"rule_checks emits candidates ({len(rc.get('candidates', []))}): {codes}")
    for code in ("MISSING-ETHICS", "MISSING-CONSENT", "MISSING-REGISTRATION", "MISSING-COI",
                 "CITATION-WITHOUT-REFERENCE", "REFERENCE-NEVER-CITED", "REFERENCE-METADATA-NEEDS-EXTERNAL-CHECK",
                 "SAMPLE-SIZE-INCONSISTENT", "FIGURE-ATTRIBUTION-CHECK", "PII-EMAIL-CHECK", "OVERCLAIM-LANGUAGE"):
        check(code in rc.get("candidate_counts", {}), f"rule candidate {code} emitted")
    stats = rc.get("stats", {}).get("D1", {})
    check(stats.get("abstract_n") == [32, 64] and stats.get("methods_n") == [30, 60] or
          (64 in stats.get("abstract_n", []) and 60 in stats.get("methods_n", [])),
          f"sample-size stats captured abstract={stats.get('abstract_n')} methods={stats.get('methods_n')}")

    write(work / "findings.json", build_findings(rc))
    p = run([HERE / "validate_findings.py", "--work", work, "--input", case])
    check(p.returncode == 0 and "RESULT: PASS" in p.stdout, "validate_findings passes on valid findings")
    v = read(work / "findings.validated.json", {})
    s = v.get("summary", {})
    check(s.get("n_findings") == 14, f"14 findings validated (got {s.get('n_findings')})")
    check(s.get("by_type") == {"factual_error": 1, "norm_violation": 6, "suggestion": 4,
                               "evidence_insufficient": 1, "pending_review": 2},
          f"finding types as expected (got {s.get('by_type')})")
    check(s.get("by_severity") == {"major": 5, "minor": 4, "info": 5},
          f"severity counts as expected (got {s.get('by_severity')})")
    ev = read(work / "evidence.json", {})
    check(ev.get("counts", {}).get("verbatim", 0) == 15 and ev.get("counts", {}).get("verified_absence", 0) == 7,
          f"evidence resolved verbatim=15 / absence=7 (got {ev.get('counts')})")
    check(len(v.get("basis_sources", [])) >= 7, f"basis sources collected ({len(v.get('basis_sources', []))})")
    check(all(d.get("disposition") for d in v.get("rule_dispositions", [])),
          "all rule candidates dispositioned")

    p = run([HERE / "assemble_outputs.py", "--input", case, "--work", work, "--output", out])
    check(p.returncode == 0 and "RESULT: PASS" in p.stdout, "assemble_outputs passes and prints RESULT: PASS")
    res = read(out / "result.json", {})
    check(res.get("case_id") == "SELF-AUDIT-01" and res.get("status") == "partial",
          f"result.json honest status=partial (got {res.get('status')})")
    for fn in ("findings.json", "checklist.json", "evidence.json", "boundaries.json", "audit_report.md"):
        check((out / fn).exists(), f"output {fn} written")
    rep = (out / "audit_report.md").read_text() if (out / "audit_report.md").exists() else ""
    for heading in ("审查覆盖与结果状态", "问题清单", "问题详情", "检查清单", "待复核项", "未检查项"):
        check(heading in rep, f"report has section {heading}")
    check("F01" in rep and "F14" in rep and "修改建议" in rep, "report lists findings and revisions")
    p = run([HERE / "validate_outputs.py", "--input", case, "--work", work, "--output", out])
    check(p.returncode == 0 and "RESULT: PASS" in p.stdout, "validate_outputs passes on assembled output")

    print("-- negative tests --")

    def neg(name):
        w = base / f"work_{name}"
        shutil.copytree(work, w)
        return w

    def mut(name, fn):
        w = neg(name)
        d = read(w / "findings.json")
        fn(d)
        write(w / "findings.json", d)
        return run([HERE / "validate_findings.py", "--work", w, "--input", case], expect=1)

    # 1 fabricated quote
    def m1(d):
        d["findings"][0]["location"]["quote"] = "This sentence does not exist in the manuscript."
    p = mut("badquote", m1)
    check(p.returncode == 1 and "does not resolve" in p.stdout, "rejects a fabricated quote")

    # 2 invented general norm
    def m2(d):
        for f in d["findings"]:
            if f["id"] == "F06":
                f["basis"]["ref"] = "NORM-MADE-UP-99"
    p = mut("badnorm", m2)
    check(p.returncode == 1 and "not in reference/norm_catalogue.json" in p.stdout, "rejects an invented norm id")

    # 3 factual_error with only one quote
    def m3(d):
        for f in d["findings"]:
            if f["id"] == "F01":
                f["supporting_evidence"] = []
    p = mut("onequote", m3)
    check(p.returncode == 1 and "at least 2 verbatim quotes" in p.stdout, "rejects factual_error with fewer than 2 quotes")

    # 4 critical severity from a general norm
    def m4(d):
        for f in d["findings"]:
            if f["id"] == "F11":
                f["severity"] = "critical"
    p = mut("critical", m4)
    check(p.returncode == 1 and "critical severity requires" in p.stdout, "rejects critical severity from a general norm")

    # 5 misconduct allegation asserted
    def m5(d):
        for f in d["findings"]:
            if f["id"] == "F04":
                f["title"] = "作者存在学术不端/造假"
    p = mut("misconduct", m5)
    check(p.returncode == 1 and "misconduct" in p.stdout.lower(), "rejects asserted misconduct terminology")

    # 6 generic filler revision
    def m6(d):
        for f in d["findings"]:
            if f["id"] == "F04":
                f["revision"] = "建议进一步检查完善"
    p = mut("generic", m6)
    check(p.returncode == 1 and "concrete" in p.stdout, "rejects generic filler revision")

    # 7 a rule candidate left un-dispositioned
    def m7(d):
        d["rule_dispositions"] = d["rule_dispositions"][:-1]
    p = mut("nodisp", m7)
    check(p.returncode == 1 and "not dispositioned" in p.stdout, "rejects an un-dispositioned rule candidate")

    # 8 non-verified finding without pending review entry
    def m8(d):
        d["pending_review"] = [x for x in d["pending_review"] if x.get("finding_id") != "F13"]
    p = mut("nopending", m8)
    check(p.returncode == 1 and "pending_review" in p.stdout, "rejects a non-verified finding without pending review")

    # 9 partially checked facet without not_checked entry
    def m9(d):
        d["not_checked"] = []
        for x in d["rule_dispositions"]:
            if x.get("disposition") == "not_checked":
                x["disposition"] = "no_issue"
    p = mut("nonotchecked", m9)
    check(p.returncode == 1 and "not_checked" in p.stdout, "rejects partially_checked facet without not_checked entry")

    # 10 issue checklist item without finding ids
    def m10(d):
        d["checklist"][0]["finding_ids"] = []
    p = mut("badcheck", m10)
    check(p.returncode == 1 and "requires finding_ids" in p.stdout, "rejects issue checklist item without finding ids")

    # 11 binary file in outputs
    outneg = base / "output_binary"
    shutil.copytree(out, outneg)
    (outneg / "figure.png").write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 24)
    p = run([HERE / "validate_outputs.py", "--input", case, "--work", work, "--output", outneg], expect=1)
    check(p.returncode == 1 and "text-only" in p.stdout, "validate rejects binary files in outputs")

    # 12 missing contract field
    outneg = base / "output_contract"
    shutil.copytree(out, outneg)
    resd = read(outneg / "result.json")
    resd.pop("report", None)
    resd["output_files"].pop("report", None)
    write(outneg / "result.json", resd)
    p = run([HERE / "validate_outputs.py", "--input", case, "--work", work, "--output", outneg], expect=1)
    check(p.returncode == 1 and "report" in p.stdout, "validate rejects a missing output_contract field")

    # 13 tampered general norm in delivered findings.json
    outneg = base / "output_norm"
    shutil.copytree(out, outneg)
    fdd = read(outneg / "findings.json")
    for f in fdd["findings"]:
        if f["id"] == "F06":
            f["basis"]["ref"] = "NORM-MADE-UP-99"
    write(outneg / "findings.json", fdd)
    p = run([HERE / "validate_outputs.py", "--input", case, "--work", work, "--output", outneg], expect=1)
    check(p.returncode == 1 and "catalogue" in p.stdout, "validate rejects an invented norm in delivered findings")

    print(f"RESULT: {'PASS' if not FAILS else 'FAIL'} ({CHECKS - len(FAILS)}/{CHECKS} checks)")
    if not FAILS:
        print("SELFCHECK_OUTPUT:", out)
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
