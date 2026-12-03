"""乙 · 度量层 —— 流形度量与双向稳态映射（房、心、尾 三席）"""
from __future__ import annotations

import statistics

from ..core.base import Ctx, Operator, cos, vec
from ..core.registry import seat

_DIM = 64
_BASIS_N = 8
_BASIS = [vec(f"basis-{i}", _DIM) for i in range(_BASIS_N)]


@seat("OP-04", "乙", "房", "黎曼流形度量", 2, "full")
class RiemannMetric(Operator):
    def _run(self, ctx: Ctx):
        frags = ctx.kv.get("p4_fragments", [])
        if len(frags) < 3:
            return ({"skipped": "碎片不足 3 条"}, ["上游碎片不足，跳过距离度量"], "")
        texts = [f["text"] for f in frags]
        vs = [vec(t, _DIM) for t in texts]
        ds = [round(1 - cos(vs[i], vs[i + 1]), 4) for i in range(len(vs) - 1)]
        mean = statistics.fmean(ds)
        std = statistics.pstdev(ds) or 0.0
        thr = mean + 2 * std
        jumps = [
            {"i": i, "d": ds[i], "from": texts[i][:40], "to": texts[i + 1][:40]}
            for i in range(len(ds)) if ds[i] > thr and ds[i] > 0.25
        ]
        notes = [f"句间距离均值 {mean:.3f}，σ {std:.3f}，阈值 {thr:.3f}"]
        if jumps:
            notes.append(f"检出 {len(jumps)} 处逻辑断层（硬拼点）")
        return ({"mean": round(mean, 4), "std": round(std, 4), "threshold": round(thr, 4),
                 "distances": ds, "jumps": jumps}, notes, "")


@seat("OP-05", "乙", "心", "SM-BS 双向稳态映射", 2, "lite")
class SMBiMap(Operator):
    def _run(self, ctx: Ctx):
        frags = ctx.kv.get("p4_fragments", [])
        if not frags:
            return ({"skipped": "无输入"}, ["无输入"], "")
        rows = []
        worst = 0.0
        for f in frags:
            v = vec(f["text"], _DIM)
            coords = [cos(v, b) for b in _BASIS]                    # 语义 → 流形坐标
            recon = [sum(coords[j] * _BASIS[j][k] for j in range(_BASIS_N)) for k in range(_DIM)]
            n = sum(x * x for x in recon) ** 0.5 or 1.0
            recon = [x / n for x in recon]                          # 流形坐标 → 语义
            drift = round(1 - cos(v, recon), 4)
            worst = max(worst, drift)
            rows.append({"rid": f"T-{f['i']:03d}", "coords": [round(c, 3) for c in coords],
                         "drift": drift})
        avg = round(statistics.fmean(r["drift"] for r in rows), 4)
        notes = [f"映射往返漂移均值 {avg}，最大 {worst}（阈值 0.25）"]
        if worst > 0.25:
            notes.append("存在超阈漂移：同一概念两次映射坐标不一致，需回看输入")
        return ({"rows": rows, "drift_avg": avg, "drift_max": worst,
                 "basis": _BASIS_N}, notes, "mapping→approximate-tensor")


@seat("OP-06", "乙", "尾", "漂移巡检量化", 2, "full")
class DriftPatrol(Operator):
    def _run(self, ctx: Ctx):
        a = ctx.kv.get("snapshot_a")
        b = ctx.kv.get("snapshot_b")
        if not a or not b:
            return ({"skipped": "缺少双快照"}, ["需 snapshot_a / snapshot_b 两版文本"], "")
        va, vb = vec(a, _DIM), vec(b, _DIM)
        rate = round((1 - cos(va, vb)) * 100, 2)
        level = "红" if rate > 20 else "橙" if rate > 10 else "黄" if rate > 5 else "绿"
        notes = [f"整体漂移率 {rate}% → {level}"]
        if level in ("橙", "红"):
            notes.append("漂移超阈：结论不可与前版混用，必须标注版本")
        return ({"drift_rate": rate, "level": level,
                 "top": [{"concept": "整体语义", "rate": rate}]}, notes, "")
