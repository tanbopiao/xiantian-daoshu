"""戊 · 流转层 —— CTE 三位一体适配（室、壁、奎 三席）

三域之间只走这三个适配器，不允许直接跨域写。
"""
from __future__ import annotations

from ..core.base import AnchorLevel, Ctx, Operator, TruthRecord
from ..core.registry import seat


@seat("OP-13", "戊", "室", "CausalToTruth", 5, "lite")
class CausalToTruth(Operator):
    def _run(self, ctx: Ctx):
        paths = ctx.kv.get("causal_paths", [])
        nodes = (ctx.results.get("OP-11", {}) or {}).get("data", {}).get("nodes", [])
        cf = ctx.kv.get("counterfactuals", [])
        made = []
        for p in paths[:5]:
            chain = " → ".join(p["chain"])
            rec = TruthRecord(rid=f"CT-{len(made):02d}", content=f"因果链：{chain}",
                              level=AnchorLevel.A3, source="OP-10 因果回溯",
                              locator="causal-path", confidence=round(p["strength"], 2),
                              tags=["causal"])
            ctx.truths.put(rec)
            made.append({"rid": rec.rid, "type": "edge", "level": "A3"})
        for n in nodes[:5]:
            rec = TruthRecord(rid=f"CT-P-{n['node']}", content=f"{n['node']} 奇点概率 {n['p']}",
                              level=AnchorLevel.A3, source="OP-11 奇点预测",
                              locator=n["node"], confidence=n["p"], tags=["singularity"])
            ctx.truths.put(rec)
            made.append({"rid": rec.rid, "type": "prob", "level": "A3"})
        for i, c in enumerate(cf):
            rec = TruthRecord(rid=f"CT-CF-{i}", content=c["text"], level=AnchorLevel.A3,
                              source="OP-12 反事实", locator="counterfactual",
                              confidence=0.3, counterfactual=True, tags=["counterfactual"])
            ctx.truths.put(rec)
            made.append({"rid": rec.rid, "type": "counterfactual", "level": "A3"})
        src = len(paths) + len(nodes) + len(cf)
        adapt = round(len(made) / src, 3) if src else 0.0
        notes = [f"转换 {len(made)} 条，适配度 {adapt}",
                 "因果域产出全部落在 A3：推演不得升格为锚点"]
        return ({"converted": made, "adaptation": adapt,
                 "by_type": {"edge": len(paths), "prob": len(nodes), "cf": len(cf)}}, notes,
                "c2t→rule-based")


@seat("OP-14", "戊", "壁", "TruthToEvolution", 5, "lite")
class TruthToEvolution(Operator):
    def _run(self, ctx: Ctx):
        purity = ctx.truths.purity()
        conflicts = ctx.truths.conflicts()
        drift = (ctx.results.get("OP-06", {}) or {}).get("data", {}).get("drift_rate", 0.0)
        fitness = round(purity / 100, 3)
        goals = [f"消解冲突组 {k}({len(v)}条)" for k, v in conflicts.items()]
        pressure = round(min(1.0, drift / 20), 3)
        vec_signal = {"fitness": fitness, "conflict_load": len(conflicts),
                      "drift_pressure": pressure}
        prio = sorted([{"goal": g, "priority": i + 1} for i, g in enumerate(goals)],
                      key=lambda x: x["priority"])
        notes = [f"适应度 Φ={fitness}，进化压力 {pressure}，待解冲突 {len(conflicts)} 组"]
        return ({"signal": vec_signal, "goals": prio}, notes, "t2e→rule-based")


@seat("OP-15", "戊", "奎", "EvolutionToCausal", 5, "lite")
class EvolutionToCausal(Operator):
    def _run(self, ctx: Ctx):
        strat = ctx.kv.get("strategy", {})
        targets = strat.get("targets") or ctx.graph.get("nodes", [])[:3]
        design = {"cut": [], "set": [], "vars": list(targets)}
        for t in targets:
            design["set"].append({"var": t, "to": "按进化策略调整"})
        notes = ["进化域未唤醒：本算子仅输出预激活信号，不执行干预",
                 "奎宿交付后由轸宿（虚位）承接闭环"]
        return ({"do_design": design, "pre_activated": True,
                 "closure_target": "轸", "closed": False}, notes, "e2c→pre-activated")
