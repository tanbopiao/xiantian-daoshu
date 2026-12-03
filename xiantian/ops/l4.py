"""丁 · 因果层 —— 因果级推理（女、虚、危 三席）"""
from __future__ import annotations

from ..core.base import Ctx, Operator, sigmoid
from ..core.registry import seat


def _adj(edges):
    out, inn = {}, {}
    for e in edges:
        out.setdefault(e["src"], []).append(e)
        inn.setdefault(e["dst"], []).append(e)
    return out, inn


@seat("OP-10", "丁", "女", "因果链溯源回溯", 4, "full")
class TraceBack(Operator):
    def _run(self, ctx: Ctx):
        edges = ctx.graph.get("edges", [])
        target = ctx.kv.get("target_event")
        if not edges or not target:
            return ({"skipped": "缺少边集或目标事件"}, ["缺边集/目标事件，跳过回溯"], "")
        _, inn = _adj(edges)
        paths, seen = [], set()

        def walk(node, path, w, depth):
            if depth > 8:
                return
            parents = inn.get(node, [])
            if not parents:
                paths.append({"chain": list(reversed(path)), "strength": round(w, 3)})
                return
            for e in parents:
                if e["src"] in path:
                    continue
                walk(e["src"], path + [e["src"]], min(w, e["w"]), depth + 1)

        walk(target, [target], 1.0, 0)
        uniq = []
        for p in paths:
            key = tuple(p["chain"])
            if key not in seen:
                seen.add(key)
                uniq.append(p)
        uniq.sort(key=lambda p: -p["strength"])
        notes = [f"回溯出 {len(uniq)} 条因果链，最强链强度 {uniq[0]['strength'] if uniq else 0}"]
        notes.append("链强度取最小边权：最弱一环决定整链可信度")
        ctx.kv["causal_paths"] = uniq
        return ({"paths": uniq[:10], "count": len(uniq)}, notes, "")


@seat("OP-11", "丁", "虚", "奇点概率预测", 4, "full")
class Singularity(Operator):
    def _run(self, ctx: Ctx):
        edges = ctx.graph.get("edges", [])
        nodes = ctx.graph.get("nodes", [])
        if not nodes:
            return ({"skipped": "无节点"}, ["无节点，跳过奇点预测"], "")
        out, inn = _adj(edges)
        rows = []
        for n in nodes:
            deg = len(out.get(n, [])) + len(inn.get(n, []))
            ws = [e["w"] for e in out.get(n, [])] + [e["w"] for e in inn.get(n, [])]
            mw = sum(ws) / len(ws) if ws else 0.0
            p = sigmoid(0.5 * deg + 0.8 * mw - 2.0)
            lvl = "红" if p >= 0.6 else "橙" if p >= 0.4 else "黄" if p >= 0.2 else "蓝"
            rows.append({"node": n, "degree": deg, "mean_w": round(mw, 3),
                         "p": round(p, 3), "level": lvl})
        rows.sort(key=lambda r: -r["p"])
        red = [r for r in rows if r["level"] == "红"]
        notes = [f"红色预警 {len(red)} 个节点；Top1 = {rows[0]['node']} (p={rows[0]['p']})"]
        if red:
            notes.append("红级节点不得作为唯一结论依据，须双锚点复核")
        return ({"nodes": rows, "red": red}, notes, "")


@seat("OP-12", "丁", "危", "因果干预模拟", 4, "full")
class Intervene(Operator):
    def _run(self, ctx: Ctx):
        edges = ctx.graph.get("edges", [])
        nodes = ctx.graph.get("nodes", [])
        var = ctx.kv.get("do_var")
        if not edges or not var or var not in nodes:
            return ({"skipped": "缺少干预变量"}, ["缺 do_var 或变量不在图中，跳过干预"], "")
        out, inn = _adj(edges)
        sources = [n for n in nodes if not inn.get(n)]
        sinks = [n for n in nodes if not out.get(n)]

        def reach(edge_set):
            adj = {}
            for e in edge_set:
                adj.setdefault(e["src"], []).append(e["dst"])
            seen, stack = set(sources), list(sources)
            while stack:
                cur = stack.pop()
                for nxt in adj.get(cur, []):
                    if nxt not in seen:
                        seen.add(nxt)
                        stack.append(nxt)
            return seen

        base = reach(edges)
        cut = reach([e for e in edges if e["dst"] != var])
        lost = sorted(base - cut)
        lost_sinks = [s for s in sinks if s in lost]
        notes = [f"do({var}) 切断 {len(inn.get(var, []))} 条入边；{len(lost)} 个节点失去可达性"]
        if lost_sinks:
            notes.append(f"反事实：{lost_sinks} 在干预后无法从源点到达")
        cf = [{"text": f"若 {var} 被外部设定，{s} 不再可获得", "level": "A3"}
              for s in lost_sinks]
        ctx.kv["counterfactuals"] = cf
        return ({"var": var, "cut_edges": len(inn.get(var, [])),
                 "lost_nodes": lost, "lost_sinks": lost_sinks,
                 "counterfactual": cf}, notes, "")
