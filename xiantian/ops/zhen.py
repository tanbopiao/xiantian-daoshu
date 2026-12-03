"""轸 · 自愈闭环（OP-28）

轸为二十八宿末宿，古义是车后横木——收束整车、承载全重。它的职责不是“再算一遍”，
而是把前二十七席留下的缺陷收齐、分级，能自己处理的自己处理，处理不了的升给人，
并把全过程写进链。

    detect ──▶ triage ──▶ repair（白名单） ──▶ verify ──▶ record

自愈不是变魔术。白名单里只有两类动作：
  annotate（登记入台账）：缺口从“无人知道”变“可追踪”，风险减半，不是消除；
  guardrail（收紧判据）：提高后续告警灵敏度，防复发，不修旧账。
Merkle 链断、eFuse 熔断一律不自修，直接升 P0——修复链的“修复”本身就是造伪。
"""
from __future__ import annotations

from ..core.base import AnchorLevel, Ctx, Operator, TruthRecord
from ..core.registry import seat

_THETA = {"review_threshold": 0.60, "min_anchor": 2, "source_penalty": 0.0}
_W = {"P0": 35, "P1": 12, "P2": 4}
_RESIDUAL = 0.5   # 已登记/已加闸仍存风险，扣半分


def _reach(edges: list[dict], roots: list[str]) -> set[str]:
    out: dict[str, list[str]] = {}
    for e in edges:
        out.setdefault(e["src"], []).append(e["dst"])
    stack = list(roots)
    seen = set(roots)
    while stack:
        cur = stack.pop()
        for nxt in out.get(cur, []):
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return seen


@seat("OP-28", "戊", "轸", "自愈闭环", 5, "lite")
class SelfHeal(Operator):
    # ------------------------------------------------------------ detect
    def _detect(self, ctx: Ctx) -> list[dict]:
        d: list[dict] = []
        res = ctx.results

        # 自愈必须自己验，不抄上游结论：上游说好，也要当场复验
        dag = ctx.kv.get("dag")
        r18 = (res.get("OP-18") or {}).get("data") or {}
        ok_now, bad_idx = dag.verify() if dag is not None else (True, None)
        if not ok_now:
            d.append({"code": "CHAIN_BROKEN", "sev": "P0", "seat": "己·昴",
                      "evidence": f"Merkle 链断裂@块{bad_idx}（当场复验），不得自动重写"})
        elif r18.get("verified") is False:
            d.append({"code": "CHAIN_BROKEN", "sev": "P0", "seat": "己·昴",
                      "evidence": "上游报链断但当场复验通过，转人工核疑"})

        r20 = (res.get("OP-20") or {}).get("data") or {}
        if r20.get("tripped"):
            d.append({"code": "FUSE_TRIPPED", "sev": "P0", "seat": "辛·觜",
                      "evidence": "；".join(r20.get("reasons") or []) or "熔断已触发"})

        sinks: list[str] = []
        r12 = (res.get("OP-12") or {}).get("data") or {}
        sinks += r12.get("lost_sinks") or []
        e2c = (res.get("OP-15") or {}).get("data") or {}
        nodes = ctx.graph.get("nodes") or []
        edges = ctx.graph.get("edges") or []
        targets = [v for v in ((e2c.get("do_design") or {}).get("vars") or []) if v in nodes]
        if e2c.get("pre_activated") and targets:
            roots = [n for n in nodes if n not in {e["dst"] for e in edges}]
            kept = [e for e in edges if e["dst"] not in targets]
            lost = _reach(edges, roots) - _reach(kept, roots)
            out_e = {e["src"] for e in edges}
            sinks += [n for n in nodes if n in lost and n not in out_e]
        for s in sorted(set(sinks)):
            d.append({"code": "UNREACHABLE", "sev": "P1", "seat": "丁·危/戊·奎",
                      "subject": s, "evidence": f"{s} 在干预后不可达，缺口未登记"})

        r19 = (res.get("OP-19") or {}).get("data") or {}
        if float(r19.get("drift_rate") or 0) > 10:
            d.append({"code": "LEDGER_DRIFT", "sev": "P1", "seat": "庚·毕",
                      "evidence": f"账本修改率 {r19.get('drift_rate')}%，超 10% 黄阈"})

        r06 = (res.get("OP-06") or {}).get("data") or {}
        if float(r06.get("drift_rate") or 0) > 20:
            d.append({"code": "SEMANTIC_DRIFT", "sev": "P1", "seat": "乙·尾",
                      "evidence": f"语义漂移 {r06.get('drift_rate')}%，超 20% 红阈"})

        if ctx.truths.conflicts():
            d.append({"code": "CONFLICT", "sev": "P1", "seat": "甲·氐",
                      "evidence": f"矛盾组 {len(ctx.truths.conflicts())} 个未消解"})

        if ctx.truths.records and ctx.truths.purity() < 30:
            d.append({"code": "LOW_PURITY", "sev": "P1", "seat": "甲·角",
                      "evidence": f"纯度 {ctx.truths.purity()}，只能靠新 A0/A1 抬升，自愈无权伪造"})

        for o, r in res.items():
            if not r.get("ok", True):
                note = (r.get("notes") or [""])[0]
                d.append({"code": "OP_FAILED", "sev": "P1", "seat": o,
                          "evidence": f"{o} 运行失败：{note[:60]}"})
        return d

    # ------------------------------------------------------------ repair
    def _repair(self, ctx: Ctx, codes: set[str], sinks: list[str]):
        theta_b = dict(ctx.kv.get("evolution_theta") or _THETA)
        theta_a = dict(theta_b)
        applied: dict = {}
        if "UNREACHABLE" in codes and sinks:
            rids = []
            for s in sinks:
                rid = f"EV-GAP-{s}"
                if rid not in ctx.truths.records:
                    ctx.truths.put(TruthRecord(
                        rid=rid,
                        content=f"缺口登记：{s} 在干预后不可达，待补锚点或补路径",
                        level=AnchorLevel.A3, source="OP-28 自愈", locator="gap",
                        confidence=0.3, tags=["evolution", "selfheal", "gap"]))
                rids.append(rid)
            applied["gap"] = rids
        if {"LEDGER_DRIFT", "CONFLICT"} & codes:
            theta_a["review_threshold"] = round(min(0.90, theta_b["review_threshold"] + 0.10), 3)
            applied["tighten"] = theta_a["review_threshold"]
        if "SEMANTIC_DRIFT" in codes:
            theta_a["source_penalty"] = round(min(0.50, theta_b["source_penalty"] + 0.10), 3)
            applied["penalize"] = theta_a["source_penalty"]
        ctx.kv["evolution_theta"] = theta_a
        return theta_b, theta_a, applied

    # ------------------------------------------------------------ verify
    def _verify(self, ctx: Ctx, code: str, applied: dict) -> tuple[bool, str, str]:
        if code == "UNREACHABLE":
            rids = applied.get("gap") or []
            if not rids:
                return False, "未执行", "annotate"
            ok = all(r in ctx.truths.records and ctx.truths.records[r].level is AnchorLevel.A3
                     for r in rids)
            return ok, ("缺口已入台账（登记非修复）" if ok else "登记未落账"), "annotate"
        if code in ("LEDGER_DRIFT", "CONFLICT"):
            ok = "tighten" in applied
            return ok, ("复核阈已收紧" if ok else "未执行"), "guardrail"
        if code == "SEMANTIC_DRIFT":
            ok = "penalize" in applied
            return ok, ("来源惩罚已上调" if ok else "未执行"), "guardrail"
        return False, "白名单外", ""

    def _run(self, ctx: Ctx):
        defects = self._detect(ctx)
        healable = {"UNREACHABLE", "LEDGER_DRIFT", "CONFLICT", "SEMANTIC_DRIFT"}
        sinks = sorted({d["subject"] for d in defects if d["code"] == "UNREACHABLE"})
        codes = {d["code"] for d in defects if d["code"] in healable}
        theta_b, theta_a, applied = self._repair(ctx, codes, sinks)

        healed, pending, escalated = [], [], []
        for d in defects:
            if d["code"] in healable:
                ok, why, kind = self._verify(ctx, d["code"], applied)
                if ok:
                    healed.append({**d, "kind": kind, "verify": why})
                    continue
                pending.append({**d, "reason": why})
            elif d["sev"] == "P0":
                escalated.append({**d, "reason": "P0 一律不自动修，升人工"})
            else:
                pending.append({**d, "reason": "需外部输入（新锚点/重跑/人工确认）"})

        h_before = max(0, 100 - sum(_W[d["sev"]] for d in defects))
        residual = sum(_RESIDUAL * _W[d["sev"]] for d in healed)
        h_after = max(0, round(100 - residual - sum(_W[d["sev"]] for d in pending + escalated), 1))

        dag = ctx.kv.get("dag")
        audit = {"op": "OP-28", "defects": len(defects), "healed": len(healed),
                 "pending": len(pending), "escalated": len(escalated),
                 "health_before": h_before, "health_after": h_after, "theta": theta_a}
        chain_ok = bool(dag and dag.verify()[0])
        if chain_ok:
            dag.append({"selfheal": audit})
        merkle = ({"length": len(dag.blocks), "root": dag.root, "verified": True}
                  if chain_ok else {"verified": False, "note": "链断不追加，只升人工"})

        rid = "EV-HEAL"
        ctx.truths.put(TruthRecord(
            rid=rid,
            content=(f"自愈闭环：检 {len(defects)} 缺，已治 {len(healed)}，"
                     f"待办 {len(pending)}，升人工 {len(escalated)}，健康 {h_before}→{h_after}"),
            level=AnchorLevel.A3, source="OP-28 自愈", locator="selfheal",
            confidence=0.4, tags=["evolution", "selfheal"]))

        notes = [f"自愈：检 {len(defects)} → 治 {len(healed)} / 待办 {len(pending)} / 升 P0 {len(escalated)}",
                 f"健康分 {h_before}→{h_after}；已治项只扣半分，因为登记不等于修复",
                 "缺口登记≠缺口修复：它只让问题可追踪，补锚点仍待外部",
                 "链断与熔断一律不自修（P0 升人工），把假链“修”成好链是造伪"]
        return ({"closed": True, "stages": ["detect", "triage", "repair", "verify", "record"],
                 "iterations": 1,
                 "defects": defects, "healed": healed, "pending": pending, "escalated": escalated,
                 "health_before": h_before, "health_after": h_after,
                 "residual_risk": residual,
                 "theta_before": theta_b, "theta_after": theta_a,
                 "merkle": merkle, "audit_record": rid,
                 "write_back_blocked": True,
                 "open_items": [x["evidence"] for x in pending + escalated]},
                notes, "selfheal→rule-based")
