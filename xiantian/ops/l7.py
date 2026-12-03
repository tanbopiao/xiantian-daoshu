"""庚 · 对账层 —— 资产对账治理（毕 一席）"""
from __future__ import annotations

from ..core.base import Ctx, Operator
from ..core.registry import seat


@seat("OP-19", "庚", "毕", "双向溯源对账", 7, "full")
class Reconcile(Operator):
    def _run(self, ctx: Ctx):
        left = ctx.kv.get("ledger_left") or {}
        right = ctx.kv.get("ledger_right") or {}
        if not left or not right:
            return ({"skipped": "缺少双侧账本"}, ["需 ledger_left / ledger_right 两本账"], "")
        lk, rk = set(left), set(right)
        added = sorted(rk - lk)
        removed = sorted(lk - rk)
        modified = sorted(k for k in lk & rk if left[k] != right[k])
        drift = round(100 * len(modified) / max(1, len(lk & rk)), 2)
        notes = [f"新增 {len(added)}、删除 {len(removed)}、修改 {len(modified)}，漂移 {drift}%"]
        if drift > 10:
            notes.append("修改率超 10%：存在人为编辑覆盖真值的风险，须逐条复核")
        return ({"added": added, "removed": removed, "modified": modified,
                 "drift_rate": drift}, notes, "")
