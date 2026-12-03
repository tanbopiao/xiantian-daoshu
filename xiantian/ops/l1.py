"""甲 · 枢机层 —— 真值过滤与深度蒸馏（角、亢、氐 三席）"""
from __future__ import annotations

import re

from ..core.base import (
    EFFECT, AnchorLevel, Ctx, Operator, TruthRecord, sha,
)
from ..core.registry import seat

_SPLIT = re.compile(r"[。！？；\n]+")
_EVID = re.compile(r"(https?://|\d|“|”|《)")
_OPINION = ("我认为", "我觉得", "显然", "更好", "建议", "不值得", "应该", "我判断")
_HYP = ("可能", "或许", "大概", "预计", "推测", "推断", "估计", "有望", "倾向于")

_STRONG = (".gov", "rdap", "propublica", "eintax", "sec.gov", "official")
_FIRST = ("prlog", "/about", "profile", "himalayas", "bio", "自述")
_AGG = ("dnb", "buzzfile", "trustburn", "glassdoor", "crunchbase", "zoominfo", "企查查")


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in _SPLIT.split(text or "") if s.strip()]


def classify(sentence: str) -> tuple[str, bool]:
    if any(k in sentence for k in _OPINION):
        return "OPINION", False
    if any(k in sentence for k in _HYP):
        return "HYPOTHESIS", False
    if _EVID.search(sentence):
        return "FACT", True
    return "HYPOTHESIS", False


def judge_level(source: str) -> tuple[AnchorLevel, float]:
    """按信源形态判定锚点级别。这是启发式，不是权威判据。"""
    s = (source or "").lower()
    if not s:
        return AnchorLevel.A3, 0.30
    if any(k in s for k in _STRONG):
        return AnchorLevel.A0, 0.95
    if any(k in s for k in _FIRST):
        return AnchorLevel.A1, 0.80
    if any(k in s for k in _AGG):
        return AnchorLevel.A2, 0.55
    if "." in s:
        return AnchorLevel.A2, 0.50
    return AnchorLevel.A3, 0.30


@seat("OP-01", "甲", "角", "真值粗对账 P4", 1, "full")
class P4Reconcile(Operator):
    def _run(self, ctx: Ctx):
        text = ctx.kv.get("input_text", "")
        sents = split_sentences(text)
        frags = []
        for i, s in enumerate(sents):
            tag, ev = classify(s)
            frags.append({"i": i, "text": s[:160], "tag": tag, "evidence": ev,
                          "digest": sha(s)[:12]})
        ctx.kv["p4_fragments"] = frags
        counts = {t: sum(1 for f in frags if f["tag"] == t) for t in ("FACT", "HYPOTHESIS", "OPINION")}
        notes = [f"共 {len(frags)} 条碎片：FACT {counts['FACT']} / HYP {counts['HYPOTHESIS']} / OPINION {counts['OPINION']}"]
        if counts["FACT"] == 0:
            notes.append("无带证据碎片，整段不可作为 A0 来源")
        return ({"fragments": frags, "counts": counts, "total": len(frags)}, notes, "")


@seat("OP-02", "甲", "亢", "外部锚定 P7", 1, "full")
class P7Anchor(Operator):
    def _run(self, ctx: Ctx):
        frags = ctx.kv.get("p4_fragments", [])
        default_src = ctx.kv.get("source", "")
        anchored = []
        for f in frags:
            url = re.search(r"https?://[^\s，。]+", f["text"])
            src = url.group(0) if url else default_src
            lvl, conf = judge_level(src)
            if f["tag"] == "HYPOTHESIS" and lvl <= AnchorLevel.A1:
                lvl, conf = AnchorLevel.A3, 0.35     # 猜想不得借信源升格
            rec = TruthRecord(
                rid=f"T-{f['i']:03d}", content=f["text"], level=lvl,
                source=src or "(未标注)", locator=f"frag#{f['i']}",
                confidence=conf, tags=[f["tag"]],
            )
            ctx.truths.put(rec)
            anchored.append({"rid": rec.rid, "level": rec.level.label,
                             "conf": conf, "tag": f["tag"]})
        dist = {}
        for a in anchored:
            dist[a["level"]] = dist.get(a["level"], 0) + 1
        notes = [f"锚定完成，级别分布 {dist}"]
        if dist.get("A0", 0) == 0:
            notes.append("无 A0 锚点：本段所有结论上限为 A1")
        return ({"anchored": anchored, "distribution": dist,
                 "purity_after": ctx.truths.purity()}, notes, "")


@seat("OP-03", "甲", "氐", "真值提炼蒸馏", 1, "lite")
class Distill(Operator):
    def _run(self, ctx: Ctx):
        hard = ctx.truths.hard()
        seen: dict[str, TruthRecord] = {}
        for r in hard:
            key = re.sub(r"\W+", "", r.content)[:18]
            cur = seen.get(key)
            if cur is None or EFFECT[r.level] * r.confidence > EFFECT[cur.level] * cur.confidence:
                seen[key] = r
        distilled = []
        for r in seen.values():
            distilled.append({"rid": r.rid, "level": r.level.label,
                              "content": r.content[:120],
                              "source": r.source, "conf": round(r.confidence, 2)})
        total = len(hard) or 1
        keep = len(distilled)
        purity = ctx.truths.purity()
        notes = [f"硬锚点 {len(hard)} 条，去重后 {keep} 条，压缩比 {keep}/{total}"]
        degraded = ""
        if ctx.mode == "lite":
            degraded = "distill→rule-based"
            notes.append("轻量模式：未调用模型，仅按效力权重去重")
        if purity < 40:
            notes.append(f"纯度 {purity} < 40，本批结论不得进入结论层")
        return ({"distilled": distilled, "purity": purity,
                 "compression": {"in": len(hard), "out": keep},
                 "conflicts": ctx.truths.conflicts()}, notes, degraded)
