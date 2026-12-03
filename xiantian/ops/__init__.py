"""算子包。导入即注册席位，顺序由 registry 的 OP 编号决定。"""
from . import l1, l2, l3, l4, l5, l6, l7, l8, l9, l10, zhen  # noqa: F401

__all__ = ["l1", "l2", "l3", "l4", "l5", "l6", "l7", "l8", "l9", "l10", "zhen"]
