"""轸 · 进化域闭环（OP-28）

奎宿（OP-15）只出干预设计，不出手。轸接手：把进化域的干预第一次真正落到因果图上，
再把结果以 A3 提案回写真值域。三域由此成环：

    C ──OP-13──▶ T ──OP-14──▶ E ──OP-15──▶ C ──OP-28──▶ T

干位寄于戊（流转层）：轸不开新干，因三域接口均在戊；序号列于周天之末（28），
因它必须读完前二十七席的输出才动手。
"""
from __future__ import annotations

from ..core.base import AnchorLevel, Ctx, Operator, TruthRecord
from ..core.registry import seat

_DEFAULT_THETA = {"review_threshold": 0.60, "min_anchor": 2, "source_penalty": 0.0}


def _reach(edges: list[dict], roots: list[str]) -> set[str]:
    """从给定源点出发求可达集。源点必须由调用方固定在"未干预"的图上，
    否则切断入边后节点会冒充源点，把"失去可达"误计为 0。"""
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


@seat("OP-28", "戊", "轸", "进化域闭环", 5, "lite")
class EvolutionLoop(Operator):
    def _run(self, ctx: Ctx):
        e2c = (ctx.results.get("OP-15") or {}).get("data") or {}
        t2e = (ctx.results.get("OP-14") or {}).get("data") or {}
        if not e2c.get("pre_activated"):
            return ({"closed": False, "skipped": "OP-15 未就绪"},
                    ["奎宿未出设计：轸宿空转，环未闭合"], "")

        nodes = ctx.graph.get("nodes") or []
        edges = ctx.graph.get("edges") or []
        design = e2c.get("do_design") or {}
        targets = [v for v in (design.get("vars") or []) if v in nodes]

        signal = t2e.get("signal") or {}
        fitness = float(signal.get("fitness", 0.0))
        conflicts = int(signal.get("conflict_load", 0))
        drift = float(signal.get("drift_pressure", 0.0))

        theta = dict(ctx.kv.get("evolution_theta") or _DEFAULT_THETA)
        after = dict(theta)
        rules: list[str] = []
        if conflicts:
            step = round(min(0.25, 0.05 * conflicts), 3)
            after["review_threshold"] = round(min(0.90, theta["review_threshold"] + step), 3)
            rules.append(f"冲突 {conflicts} 组 → 复核阈 {theta['review_threshold']}→{after['review_threshold']}")
        if drift > 0.2:
            after["source_penalty"] = round(min(0.5, theta["source_penalty"] + 0.1), 3)
            rules.append(f"漂移压力 {drift} → 来源惩罚 →{after['source_penalty']}")
        if fitness < 0.6 and not conflicts:
            after["min_anchor"] = 1
            rules.append("适应度偏低且无冲突 → 准入放宽至 A2，用覆盖换口径")
        if not rules:
            rules.append("信号平稳：只记账，不改参数")

        roots = [n for n in nodes if n not in {e["dst"] for e in edges}]
        reach_b = _reach(edges, roots)
        kept = [e for e in edges if e["dst"] not in targets]
        reach_a = _reach(kept, roots)
        lost = sorted(n for n in nodes if n in reach_b and n not in reach_a)
        src_of_edge = {e["src"] for e in edges}
        lost_sinks = [n for n in lost if n not in src_of_edge]

        made: list[str] = []
        rec = TruthRecord(rid="EV-THETA", content="进化策略：" + "；".join(rules),
                          level=AnchorLevel.A3, source="OP-28 进化域", locator="theta",
                          confidence=0.4, tags=["evolution"])
        ctx.truths.put(rec)
        made.append(rec.rid)
        if lost_sinks:
            rec2 = TruthRecord(
                rid="EV-INTERVENE",
                content="干预后不可达：" + "、".join(lost_sinks) + "，需补锚点或补路径",
                level=AnchorLevel.A3, source="OP-28 干预执行", locator="intervention",
                confidence=0.3, tags=["evolution"])
            ctx.truths.put(rec2)
            made.append(rec2.rid)

        notes = [f"环闭合：奎出设计 → 轸执行 → A3 回写（{len(made)} 条）",
                 f"干预 {len(targets)} 个变量，断 {len(edges) - len(kept)} 条入边，{len(lost)} 节点失可达",
                 "Φ 前后相等是正确结果：干预不动真值，纯度只能被新锚点抬升",
                 "回写全为 A3，can_write_back=False，L-3 不放行"]
        return ({"closed": True, "iterations": 1, "converged": False,
                 "theta_before": theta, "theta_after": after, "rules": rules,
                 "intervention": {"targets": targets,
                                  "cut_edges": len(edges) - len(kept),
                                  "lost_nodes": lost, "lost_sinks": lost_sinks},
                 "feedback": made, "fitness_before": fitness, "fitness_after": fitness,
                 "write_back_blocked": True,
                 "next_round": {"mode": "deep", "iters": 3,
                                "stop": "Φ 连续两轮不升即停"}},
                notes, "evolution→rule-based")
