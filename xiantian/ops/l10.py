"""癸 · 造化层 —— 业务实体约束（星、张、翼 三席）"""
from __future__ import annotations

from ..core.base import Ctx, Operator
from ..core.registry import seat


@seat("OP-25", "癸", "星", "Lv6 多主体仿真约束", 10, "full")
class SimConstraint(Operator):
    def _run(self, ctx: Ctx):
        snap = ctx.kv.get("sim_snapshot") or {}
        base = ctx.kv.get("role_baseline") or {}
        if not snap or not base:
            return ({"skipped": "缺快照或基线"}, ["需 sim_snapshot 与 role_baseline"], "")
        rows, changed = [], 0
        for role, attrs in snap.items():
            b = base.get(role, {})
            diff = [k for k, v in attrs.items() if k in b and b[k] != v]
            if diff:
                changed += 1
            rows.append({"role": role, "drift_keys": diff,
                         "drift": round(len(diff) / max(1, len(b)), 3)})
        worst = max((r["drift"] for r in rows), default=0.0)
        notes = [f"漂移角色 {changed}/{len(rows)}，最大漂移 {worst}（阈 0.3）"]
        if worst > 0.3:
            notes.append("角色属性越界：该快照不得写入 L8-MDAG，须回滚")
        return ({"roles": rows, "max_drift": worst,
                 "writable": worst <= 0.3}, notes, "")


@seat("OP-26", "癸", "张", "角色元规则隔离", 10, "full")
class RoleIsolation(Operator):
    def _run(self, ctx: Ctx):
        frames = ctx.kv.get("frames") or []
        if not frames:
            return ({"skipped": "无帧输入"}, ["需 frames 列表"], "")
        rules = {
            "武器形变": lambda f: bool(f.get("weapons")) and not f.get("weapon_allowed", False),
            "人设崩坏": lambda f: f.get("persona") != f.get("persona_canon"),
            "跨位面泄露": lambda f: f.get("plane") and f.get("plane") not in f.get("allowed_planes", []) and f.get("allowed_planes"),
        }
        viol = []
        for f in frames:
            for name, fn in rules.items():
                try:
                    if fn(f):
                        viol.append({"frame": f.get("id"), "rule": name})
                except Exception:
                    continue
        notes = [f"违规 {len(viol)} 项 / {len(frames)} 帧"]
        if viol:
            notes.append("含违规帧不得入库：先修后审")
        return ({"violations": viol, "checked": len(frames),
                 "clean": not viol}, notes, "")


@seat("OP-27", "癸", "翼", "9:16 关键帧一致性", 10, "full")
class Keyframe(Operator):
    def _run(self, ctx: Ctx):
        frames = ctx.kv.get("keyframes") or []
        if len(frames) < 2:
            return ({"skipped": "帧数不足"}, ["需 ≥2 帧"], "")
        def dist(a, b):
            return round((sum((x - y) ** 2 for x, y in zip(a, b)) / 3) ** 0.5 / 255 * 100, 2)
        base = frames[0]
        rows = []
        for f in frames[1:]:
            c1, c2 = base.get("color", [0, 0, 0]), f.get("color", [0, 0, 0])
            s1, s2 = set(base.get("style", [])), set(f.get("style", []))
            jac = len(s1 & s2) / max(1, len(s1 | s2))
            rows.append({"frame": f.get("id"), "color_drift": dist(c1, c2),
                         "style_overlap": round(jac, 3)})
        worst_c = max(r["color_drift"] for r in rows)
        worst_s = min(r["style_overlap"] for r in rows)
        ok = worst_c <= 12 and worst_s >= 0.6
        notes = [f"最大色调漂移 {worst_c}（阈12），最小风格重合 {worst_s}（阈0.6）"]
        if not ok:
            notes.append("一致性不达标：末帧不得作为首帧续接")
        return ({"rows": rows, "max_color_drift": worst_c,
                 "min_style_overlap": worst_s, "consistent": ok}, notes, "")
