"""己 · 归藏层 —— 结构化归档深化（娄、胃、昴 三席）"""
from __future__ import annotations

import re
import time

from ..core.base import Ctx, Operator, sha
from ..core.merkle import MerkleDAG
from ..core.registry import seat

_META = {
    "公理类": ("公理", "axiom", "基本假设", "不可证"),
    "定理类": ("定理", "theorem", "证明", "推导"),
    "方法类": ("方法", "步骤", "流程", "SOP", "算子", "做法"),
    "数据类": ("数据", "指标", "统计", "%", "条", "数量"),
    "案例类": ("案例", "实例", "复盘", "实测", "样本"),
    "决策类": ("决策", "方案", "选择", "取舍", "建议", "推荐"),
    "创意类": ("创意", "设想", "概念", "世界观", "设计"),
    "风险类": ("风险", "隐患", "缺陷", "失败", "告警", "异常"),
    "协议类": ("协议", "契约", "接口", "schema", "规范", "字段"),
}


@seat("OP-16", "己", "娄", "四层结构化拆分", 6, "full")
class FourLayer(Operator):
    def _run(self, ctx: Ctx):
        text = ctx.kv.get("input_text", "")
        rid = sha(text)[:16]
        code = re.findall(r"```[\s\S]*?```", text)
        quotes = re.findall(r"[“\"]([^”\"]{4,80})[”\"]", text)
        body = re.sub(r"```[\s\S]*?```", "", text).strip()
        obj = {
            "L1_meta": {"rid": rid, "sha": sha(text), "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                        "size": len(text), "source": ctx.kv.get("source", "")},
            "L2_content": {"body": body[:400], "code_blocks": len(code),
                           "quotes": quotes[:5], "chars": len(body)},
            "L3_relation": {"nodes": len(ctx.graph.get("nodes", [])),
                            "edges": len(ctx.graph.get("edges", []))},
            "L4_truth": {"purity": ctx.truths.purity(),
                         "conflicts": len(ctx.truths.conflicts()),
                         "levels": {lv: sum(1 for r in ctx.truths.records.values() if r.level.label == lv)
                                    for lv in ("A0-Ω", "A0", "A1", "A2", "A3")}},
        }
        ctx.kv["structured"] = obj
        notes = [f"四层拆分完成，rid={rid}"]
        return (obj, notes, "")


@seat("OP-17", "己", "胃", "九大元类归类", 6, "full")
class Metaclass(Operator):
    def _run(self, ctx: Ctx):
        text = ctx.kv.get("input_text", "")
        obj = ctx.kv.get("structured", {})
        scores = {}
        for cls, kws in _META.items():
            scores[cls] = sum(text.count(k) for k in kws)
        best = max(scores, key=scores.get) if scores else "未归类"
        total = sum(scores.values()) or 1
        conf = round(scores.get(best, 0) / total, 3)
        cls_conf = {k: round(v / total, 3) for k, v in scores.items()}
        notes = [f"主元类 {best}（置信 {conf}）"]
        if conf < 0.25:
            notes.append("主元类置信偏低：多类并存，归档时须打多标签")
        return ({"metaclass": best, "confidence": conf, "scores": cls_conf,
                 "multi_label": [k for k, v in scores.items() if v > 0]}, notes, "")


@seat("OP-18", "己", "昴", "Merkle-DAG 追加校验", 6, "full")
class MerkleAppend(Operator):
    def _run(self, ctx: Ctx):
        dag: MerkleDAG = ctx.kv.get("dag") or MerkleDAG()
        ctx.kv["dag"] = dag
        event = {"asset": (ctx.kv.get("structured", {}) or {}).get("L1_meta", {}).get("sha", ""),
                 "metaclass": (ctx.results.get("OP-17", {}) or {}).get("data", {}).get("metaclass", ""),
                 "purity": ctx.truths.purity()}
        blk = dag.append(event)
        ok, bad = dag.verify()
        notes = [f"主链长度 {len(dag.blocks)}，根 {dag.root[:16]}…，完整性 {'通过' if ok else f'断裂@{bad}'}"]
        return ({"seq": blk["seq"], "root": dag.root, "length": len(dag.blocks),
                 "verified": ok, "bad_index": bad, "tail": dag.tail(3)}, notes, "")
