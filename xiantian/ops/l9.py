"""壬 · 裁断层 —— 决策与法律护盾（井、鬼、柳 三席）"""
from __future__ import annotations

from ..core.base import Ctx, Operator
from ..core.registry import seat

_W = {"benefit": 0.40, "risk": 0.35, "cost": 0.25}

_RISK_CATS = {
    "法律": ("合同", "条款", "法律", "知识产权", "合规", "授权"),
    "财务": ("成本", "预算", "付款", "现金流", "结算", "价格"),
    "运营": ("交付", "人力", "周期", "排期", "依赖", "资源"),
    "声誉": ("公开", "传播", "口碑", "舆论", "品牌"),
    "技术": ("架构", "接口", "性能", "兼容", "安全", "部署"),
    "合规": ("数据", "隐私", "跨境", "备案", "审计", "监管"),
}


@seat("OP-22", "壬", "井", "方案生成评估", 9, "lite")
class Plans(Operator):
    def _run(self, ctx: Ctx):
        text = ctx.kv.get("input_text", "")
        base = [
            {"name": "保守型·守成", "benefit": 60, "risk": 20, "cost": 40,
             "action": "只做已验证部分，边界内交付"},
            {"name": "均衡型·渐进", "benefit": 80, "risk": 45, "cost": 65,
             "action": "分两期推进，先交付可验证子集"},
            {"name": "激进型·全覆盖", "benefit": 95, "risk": 75, "cost": 90,
             "action": "一次铺开，抢占窗口"},
        ]
        extra = 10 if len(text) > 800 else 0
        rows = []
        for p in base:
            cost = min(100, p["cost"] + extra)
            score = round(_W["benefit"] * p["benefit"]
                          + _W["risk"] * (100 - p["risk"])
                          + _W["cost"] * (100 - cost), 1)
            rows.append({**p, "cost": cost, "score": score})
        rows.sort(key=lambda r: -r["score"])
        notes = [f"推荐：{rows[0]['name']}（{rows[0]['score']} 分）",
                 "三维权重 利益40/风险35/成本25；各分项为启发式估计，非实测"]
        return ({"plans": rows, "weights": _W,
                 "recommended": rows[0]["name"]}, notes, "plan→heuristic")


@seat("OP-23", "壬", "鬼", "风险识别分级", 9, "full")
class Risks(Operator):
    def _run(self, ctx: Ctx):
        text = ctx.kv.get("input_text", "")
        rows = []
        for cat, kws in _RISK_CATS.items():
            hits = sum(text.count(k) for k in kws)
            prob = min(90, 30 + hits * 8)
            impact = min(95, 40 + hits * 6)
            score = round(prob * impact / 100, 1)
            lvl = "极高" if score >= 70 else "高" if score >= 50 else "中" if score >= 30 else "低"
            rows.append({"cat": cat, "hits": hits, "prob": prob,
                         "impact": impact, "score": score, "level": lvl})
        rows.sort(key=lambda r: -r["score"])
        top = [r for r in rows if r["level"] in ("极高", "高")]
        notes = [f"高风险项 {len(top)} 个；Top1 = {rows[0]['cat']}（{rows[0]['score']}）"]
        if top:
            notes.append("高/极高风险须逐条溯源到具体条款或节点，不得只报类别")
        return ({"matrix": rows, "top": top}, notes, "")


@seat("OP-24", "壬", "柳", "法律意见书", 9, "lite")
class LegalOpinion(Operator):
    def _run(self, ctx: Ctx):
        text = ctx.kv.get("input_text", "")
        risks = (ctx.results.get("OP-23", {}) or {}).get("data", {}).get("matrix", [])
        doc = {
            "事实陈述": text[:200] or "（无事实输入）",
            "争议焦点": ["主体资格与签约能力", "交付边界与验收标准", "知识产权归属"],
            "法律分析": "【待检索：seed_legal_search —— 未检索前不得填写具体法条】",
            "风险评级": [{"cat": r["cat"], "level": r["level"]} for r in risks[:3]],
            "建议措施": ["书面固定主体与授权", "验收标准量化并写入附件",
                         "IP 归属与数据流向分条约定"],
        }
        notes = ["法条依据一律留占位：不伪造法条编号",
                 "本件为讨论稿，不构成法律意见"]
        return ({"opinion": doc, "citations": [],
                 "status": "draft-awaiting-statute-search"}, notes, "legal→skeleton")
