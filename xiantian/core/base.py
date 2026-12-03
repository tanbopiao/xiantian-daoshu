"""先天道枢 · 核心契约

本模块定义全部算子共享的四件事：锚点级别、真值记录、运行上下文、算子基类。
任何算子都不得绕过这里的约束直接改数据。
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass, field, asdict
from enum import IntEnum
from typing import Any, Callable, Iterable


# ---------------------------------------------------------------- 锚点级别
class AnchorLevel(IntEnum):
    """锚点效力。数值越小越硬，越不可被推翻。"""

    A0_OMEGA = -1  # 主体本人陈述（最高锚点，仅身份类事实）
    A0 = 0         # 第一方自有页面 / 政府与注册数据库 / 实时实测
    A1 = 1         # 一手自述（通稿、个人档案、作者自述）
    A2 = 2         # 第三方聚合（工商库、评价站、行业媒体）
    A3 = 3         # 推演（模型推断、因果外推、经验阈值）

    @property
    def label(self) -> str:
        return {
            -1: "A0-Ω", 0: "A0", 1: "A1", 2: "A2", 3: "A3"
        }[int(self)]


EFFECT: dict[AnchorLevel, float] = {
    AnchorLevel.A0_OMEGA: 1.00,
    AnchorLevel.A0: 0.95,
    AnchorLevel.A1: 0.80,
    AnchorLevel.A2: 0.55,
    AnchorLevel.A3: 0.25,
}

# 数字出现但无限定语 → 降级为推演
_NUM_RE = re.compile(r"\d")
# 推演产物标签：因果/奇点/反事实/进化。带这些标签的记录不计入纯度分母
DERIVED_TAGS = {"causal", "singularity", "counterfactual", "evolution"}

_QUALIFIER_HINTS = ("约", "大约", "至少", "最多", "不超过", "低于", "高于", "门槛", "口径", "截至")


class AnchorViolation(Exception):
    """违反锚点铁律时抛出。宁可中断，不可污染。"""


@dataclass
class TruthRecord:
    """一条真值记录。四层字段：身份 / 内容 / 溯源 / 状态。"""

    rid: str
    content: str
    level: AnchorLevel = AnchorLevel.A3
    source: str = ""
    locator: str = ""
    confidence: float = 0.5
    qualifier: str = ""
    tags: list[str] = field(default_factory=list)
    conflict: str = ""
    counterfactual: bool = False

    def numeric_guard(self) -> "TruthRecord":
        """L-4：数字必带限定语。裸数字无法定级为 A0/A1。"""
        if _NUM_RE.search(self.content) and not self.qualifier:
            if not any(h in self.content for h in _QUALIFIER_HINTS):
                if self.level in (AnchorLevel.A0_OMEGA, AnchorLevel.A0, AnchorLevel.A1):
                    self.level = AnchorLevel.A3
                    self.tags.append("numeric-unqualified→A3")
        return self

    def can_write_back(self) -> bool:
        """L-3：A3 不得回写 A0/A1。"""
        return self.level != AnchorLevel.A3

    def digest(self) -> str:
        raw = json.dumps(
            {"c": self.content, "l": int(self.level), "s": self.source},
            ensure_ascii=False, sort_keys=True,
        )
        return hashlib.sha256(raw.encode()).hexdigest()

    def to_dict(self) -> dict:
        d = asdict(self)
        d["level"] = self.level.label
        return d


@dataclass
class Revision:
    """改口记录。无锚点的改口不允许存在。"""

    rid: str
    before: str
    after: str
    anchor_ref: str
    reason: str
    at: str


class AnchorLedger:
    """只追加的锚点台账。"""

    def __init__(self) -> None:
        self.records: dict[str, TruthRecord] = {}
        self.revisions: list[Revision] = []

    def put(self, rec: TruthRecord) -> TruthRecord:
        rec.numeric_guard()
        self.records[rec.rid] = rec
        return rec

    def get(self, rid: str) -> TruthRecord:
        return self.records[rid]

    def revise(self, rid: str, new_content: str, *, anchor_ref: str, reason: str = "",
               revoke: bool = False) -> Revision:
        """改口。两条铁律在此处硬拦：无锚点不写、A0 不许被推演改。"""
        if not anchor_ref:
            raise AnchorViolation(f"L-2 改口必须挂锚点：{rid}")
        if rid not in self.records:
            raise KeyError(rid)
        old = self.records[rid]
        if old.level in (AnchorLevel.A0, AnchorLevel.A0_OMEGA) and not revoke:
            raise AnchorViolation(f"L-1 A0 不可被推演直接修改：{rid}")
        rev = Revision(
            rid=rid, before=old.content, after=new_content,
            anchor_ref=anchor_ref, reason=reason,
            at=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        )
        self.revisions.append(rev)
        old.content = new_content
        if revoke:
            old.tags.append("revoked-by-principal")
        return rev

    def hard(self) -> list[TruthRecord]:
        """只返回 A0/A0-Ω/A1，供蒸馏使用。"""
        return [r for r in self.records.values()
                if r.level in (AnchorLevel.A0_OMEGA, AnchorLevel.A0, AnchorLevel.A1)]

    def purity(self) -> float:
        """真值纯度 0-100：按效力权重加权的覆盖度。

        只统计"来源层"记录：因果链、奇点概率、反事实、进化提案属推演产物，
        计入分母会稀释纯度，使读数失去意义，故排除。
        """
        if not self.records:
            return 0.0
        src = [r for r in self.records.values()
               if not (set(r.tags) & DERIVED_TAGS)]
        if not src:
            return 0.0
        total = sum(EFFECT[r.level] * r.confidence for r in src)
        return round(100 * total / len(src), 1)

    def conflicts(self) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for r in self.records.values():
            if r.conflict:
                out.setdefault(r.conflict, []).append(r.rid)
        return out


# ---------------------------------------------------------------- 运行上下文
@dataclass
class Ctx:
    """算子之间唯一的传递通道。上游写这里，下游从这里读。"""

    truths: AnchorLedger = field(default_factory=AnchorLedger)
    graph: dict = field(default_factory=lambda: {"nodes": [], "edges": []})
    kv: dict = field(default_factory=dict)
    trace: list[dict] = field(default_factory=list)
    mode: str = "lite"          # lite / deep
    results: dict[str, dict] = field(default_factory=dict)

    def log(self, **kw: Any) -> None:
        kw.setdefault("ts", time.strftime("%H:%M:%S"))
        self.trace.append(kw)

    def note(self, text: str) -> None:
        self.trace.append({"kind": "note", "text": text,
                           "ts": time.strftime("%H:%M:%S")})


# ---------------------------------------------------------------- 算子基类
@dataclass
class Result:
    op: str
    gan: str
    xiu: str
    name: str
    ok: bool = True
    data: dict = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    degraded: str = ""
    cost: str = "lite"

    def to_dict(self) -> dict:
        return asdict(self)


class Operator:
    """算子基类。子类只实现 `_run`，其余由基类兜住异常与记账。"""

    op: str = ""
    gan: str = ""
    xiu: str = ""
    name: str = ""
    layer: int = 0
    cost: str = "lite"

    def run(self, ctx: Ctx) -> Result:
        t0 = time.perf_counter()
        try:
            data, notes, degraded = self._run(ctx) or ({}, [], "")
        except Exception as exc:  # 单点失败不炸整条链，但必须留痕
            data, notes, degraded = {}, [f"ERROR {type(exc).__name__}: {exc}"], "op-failed"
        ms = round((time.perf_counter() - t0) * 1000, 2)
        res = Result(self.op, self.gan, self.xiu, self.name,
                     ok=not degraded.startswith("op-failed"),
                     data=data, notes=notes, degraded=degraded,
                     cost=self.cost)
        res.data["_ms"] = ms
        ctx.results[self.op] = res.to_dict()
        ctx.log(op=self.op, seat=f"{self.gan}·{self.xiu}", name=self.name,
                ok=res.ok, ms=ms, degraded=degraded or None)
        return res

    def _run(self, ctx: Ctx) -> tuple[dict, list[str], str]:
        raise NotImplementedError


# ---------------------------------------------------------------- 工具函数
def sha(obj: Any) -> str:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()


def vec(text: str, dim: int = 64) -> list[float]:
    """字符三元组哈希向量。确定性、无依赖、跨进程可复算。

    注意：不能用内置 hash()——字符串哈希带进程随机盐（PYTHONHASHSEED），
    同一段文本在不同进程会得出不同向量，漂移率就会"每次跑一个数"，
    那正是本体系最反对的东西。故改用 blake2b 稳定摘要。
    """
    v = [0.0] * dim
    t = re.sub(r"\s+", "", text or "")
    if not t:
        return v
    for i in range(len(t) - 2):
        g = t[i:i + 3]
        idx = int(hashlib.blake2b(g.encode("utf-8"), digest_size=8).hexdigest(), 16) % dim
        v[idx] += 1.0
    n = sum(x * x for x in v) ** 0.5 or 1.0
    return [x / n for x in v]


def cos(a: Iterable[float], b: Iterable[float]) -> float:
    aa, bb = list(a), list(b)
    num = sum(x * y for x, y in zip(aa, bb))
    na = sum(x * x for x in aa) ** 0.5 or 1.0
    nb = sum(y * y for y in bb) ** 0.5 or 1.0
    return num / (na * nb)


def sigmoid(x: float) -> float:
    return 1.0 / (1.0 + pow(2.718281828, -x))
