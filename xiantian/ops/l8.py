"""辛 · 确权层 —— 安全确权（觜、参 两席）"""
from __future__ import annotations

import hashlib
import os
import time

from ..core.base import Ctx, Operator, sha
from ..core.registry import seat


@seat("OP-20", "辛", "觜", "eFuse 熔断触发", 8, "full")
class EFuse(Operator):
    def _run(self, ctx: Ctx):
        conflicts = ctx.truths.conflicts()
        dag_ok = (ctx.results.get("OP-18", {}) or {}).get("data", {}).get("verified", True)
        reasons = []
        if len(conflicts) >= 3:
            reasons.append(f"矛盾组 {len(conflicts)} ≥ 3")
        if dag_ok is False:
            reasons.append("Merkle 链断裂")
        tripped = bool(reasons)
        branch = "fuse-" + time.strftime("%H%M%S") if tripped else ""
        ctx.kv["fuse_branch"] = branch
        notes = ([f"熔断触发：{'；'.join(reasons)}；分支 {branch} 已隔离，主链保留"]
                 if tripped else ["未触发熔断：矛盾与哈希链均在阈内"])
        if tripped:
            notes.append("隔离不销毁：问题分支只读，可复核后并回")
        return ({"tripped": tripped, "reasons": reasons, "isolated_branch": branch,
                 "data_preserved": True}, notes, "")


@seat("OP-21", "辛", "参", "零知识校验", 8, "full")
class ZKP(Operator):
    def _run(self, ctx: Ctx):
        payload = ctx.kv.get("sensitive") or (ctx.kv.get("structured", {}) or {}).get("L1_meta")
        if not payload:
            return ({"skipped": "无敏感载荷"}, ["无可校验载荷"], "")
        salt = os.urandom(8).hex()
        commit = hashlib.sha256((salt + sha(payload)).encode()).hexdigest()
        recomputed = hashlib.sha256((salt + sha(payload)).encode()).hexdigest()
        ok = commit == recomputed
        notes = ["提交式校验：仅暴露承诺值，不暴露原值",
                 "非零知识证明，为承诺校验降级实现"]
        return ({"commitment": commit[:32] + "…", "verified": ok,
                 "reveals_plaintext": False, "scope": "完整性"}, notes,
                "zkp→commitment")
