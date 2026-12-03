"""丙 · 图藏层 —— 知识图谱秩序化（箕、斗、牛 三席）"""
from __future__ import annotations

import itertools
import re

from ..core.base import Ctx, Operator
from ..core.registry import seat

_PATTERNS = [
    (re.compile(r"([^\s，。：；]{2,20})属于([^\s，。：；]{2,20})"), "属于"),
    (re.compile(r"([^\s，。：；]{2,20})位于([^\s，。：；]{2,20})"), "位于"),
    (re.compile(r"([^\s，。：；]{2,20})依赖([^\s，。：；]{2,20})"), "依赖"),
    (re.compile(r"([^\s，。：；]{2,20})导致([^\s，。：；]{2,20})"), "导致"),
    (re.compile(r"([^\s，。：；]{2,20})调用([^\s，。：；]{2,20})"), "调用"),
]
_ALIAS = re.compile(r"([\u4e00-\u9fa5A-Za-z0-9_\-]{2,20})[（(]([^）)]{2,40})[）)]")
_EDGE_W = {"导致": 0.9, "依赖": 0.8, "调用": 0.8, "属于": 0.6, "位于": 0.5}


@seat("OP-07", "丙", "箕", "实体关系抽取", 3, "full")
class Extract(Operator):
    def _run(self, ctx: Ctx):
        text = ctx.kv.get("input_text", "")
        edges = []
        for pat, rel in _PATTERNS:
            for m in pat.finditer(text):
                s, d = m.group(1).strip(), m.group(2).strip()
                if s == d or len(s) < 2 or len(d) < 2:
                    continue
                edges.append({"src": s, "rel": rel, "dst": d,
                              "w": _EDGE_W.get(rel, 0.5)})
        aliases = [{"name": m.group(1), "alias": m.group(2)}
                   for m in _ALIAS.finditer(text)]
        nodes = sorted({e["src"] for e in edges} | {e["dst"] for e in edges})
        ctx.graph = {"nodes": nodes, "edges": edges}
        ctx.kv["aliases"] = aliases
        notes = [f"抽取节点 {len(nodes)}、三元组 {len(edges)}、别名 {len(aliases)}"]
        if not edges:
            notes.append("未抽到三元组：文本缺少明确关系句式，图谱层将空转")
        return ({"nodes": nodes, "edges": edges, "alias": aliases}, notes, "")


@seat("OP-08", "丙", "斗", "知识图谱补全", 3, "full")
class Complete(Operator):
    def _run(self, ctx: Ctx):
        g = ctx.graph
        nodes, edges = g["nodes"], g["edges"]
        if len(nodes) < 2:
            return ({"skipped": "节点不足"}, ["节点不足 2，跳过补全"], "")
        adj: dict[str, set] = {n: set() for n in nodes}
        for e in edges:
            adj[e["src"]].add(e["dst"])
            adj[e["dst"]].add(e["src"])
        existing = {(e["src"], e["dst"]) for e in edges} | {(e["dst"], e["src"]) for e in edges}
        preds = []
        for a, b in itertools.combinations(nodes, 2):
            if (a, b) in existing:
                continue
            na, nb = adj[a] - {b}, adj[b] - {a}
            if not na or not nb:
                continue
            jac = len(na & nb) / len(na | nb)
            if jac >= 0.3:
                preds.append({"src": a, "dst": b, "score": round(jac, 3), "basis": "共同邻居"})
        preds.sort(key=lambda x: -x["score"])
        deg = {n: len(adj[n]) for n in nodes}
        isolated = [n for n, d in deg.items() if d == 0]
        low = [n for n, d in deg.items() if d == 1]
        density = round(2 * len(edges) / max(1, len(nodes) * (len(nodes) - 1)), 4)
        notes = [f"图谱密度 {density}，低度节点 {len(low)}，候选补边 {len(preds[:10])}"]
        return ({"predicted_edges": preds[:10], "isolated": isolated,
                 "low_degree": low, "density": density,
                 "degree": deg}, notes, "")


@seat("OP-09", "丙", "牛", "跨文档实体链接", 3, "full")
class Link(Operator):
    def _run(self, ctx: Ctx):
        aliases = ctx.kv.get("aliases", [])
        mapping: dict[str, str] = {}
        conflicts = []
        for a in aliases:
            key = a["alias"].lower().replace(" ", "")
            if key in mapping and mapping[key] != a["name"]:
                conflicts.append({"alias": a["alias"], "candidates": [mapping[key], a["name"]]})
            mapping.setdefault(key, a["name"])
        ids = {name: f"E-{i:03d}" for i, name in enumerate(sorted(set(mapping.values())))}
        notes = [f"归一并名 {len(mapping)} 条，全局实体 {len(ids)} 个"]
        if conflicts:
            notes.append(f"检出 {len(conflicts)} 处属性冲突：同名指向不同实体，不得合并")
        return ({"alias_map": mapping, "entity_ids": ids,
                 "conflicts": conflicts}, notes, "")
