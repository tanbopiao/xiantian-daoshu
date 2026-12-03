"""席位注册表。干定层、宿定位、枢定职，注册即锁定坐标。"""
from __future__ import annotations

from .base import Ctx, Operator, Result

REG: dict[str, Operator] = {}

GAN = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
LAYER_NAME = {
    1: "枢机层", 2: "度量层", 3: "图藏层", 4: "因果层", 5: "流转层",
    6: "归藏层", 7: "对账层", 8: "确权层", 9: "裁断层", 10: "造化层",
}
XIU = ["角", "亢", "氐", "房", "心", "尾", "箕",
       "斗", "牛", "女", "虚", "危",
       "室", "壁", "奎", "娄", "胃", "昴",
       "毕", "觜", "参", "井", "鬼", "柳",
       "星", "张", "翼", "轸"]
# 轸宿已于 OP-28（进化域闭环）正式入席，二十八宿占满，"虚位"概念退役。
XIU_VACANT = ""


def seat(op: str, gan: str, xiu: str, name: str, layer: int, cost: str = "lite"):
    """把算子钉到席位。参数错一位，坐标就错，故此处不做任何容错。"""
    def deco(cls: type[Operator]) -> type[Operator]:
        cls.op, cls.gan, cls.xiu = op, gan, xiu
        cls.name, cls.layer, cls.cost = name, layer, cost
        REG[op] = cls()
        return cls
    return deco


def ordered_ops(layer: int | None = None, op: str | None = None) -> list[Operator]:
    items = sorted(REG.values(), key=lambda o: o.op)
    if op:
        return [o for o in items if o.op == op]
    if layer:
        return [o for o in items if o.layer == layer]
    return items


def run_pipeline(ctx: Ctx, layer: int | None = None, op: str | None = None) -> list[Result]:
    """严格按席位顺序执行；上游输出即下游输入，不允许跳层。"""
    from .. import ops  # noqa: F401  触发各层注册
    out: list[Result] = []
    for o in ordered_ops(layer=layer, op=op):
        out.append(o.run(ctx))
    return out


def seat_table() -> list[dict]:
    from .. import ops  # noqa: F401
    rows = []
    for o in ordered_ops():
        rows.append({
            "op": o.op, "seat": f"{o.gan}·{o.xiu}", "xiu": o.xiu, "name": o.name,
            "layer": o.layer, "layer_name": LAYER_NAME[o.layer], "cost": o.cost,
        })
    return rows
