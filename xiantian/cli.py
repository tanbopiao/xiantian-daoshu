"""命令行入口。席位表、整链运行、单算子运行。"""
from __future__ import annotations

import argparse
import json
import os
import sys

from .core import Ctx, run_pipeline, seat_table
from .core.base import AnchorLevel, TruthRecord

DEFAULT: dict = {
    "input_text": (
        "截至2026年11月，备案号 41-3124270 有效。\n"
        "“验收标准未量化”是本次争议的核心。\n"
        "合同条款约定了 30 天交付期。首批交付 120 套（截至 Q3）。\n"
        "供应商导致交付延期。预算属于成本。交付延期依赖人力。接口调用数据库。"
        "投诉属于声誉风险。\n"
        "可能还需要二次验收。"
    ),
    "source": "https://example.gov/registry/record",
    "snapshot_a": "供应商导致交付延期，预算属于成本。",
    "snapshot_b": "供应商导致交付延期，预算属于沉没成本，接口调用数据库。",
    "target_event": "人力",
    "do_var": "交付延期",
    "ledger_left": {"a": "h1", "b": "h2", "c": "h3"},
    "ledger_right": {"a": "h1", "b": "h2x", "d": "h4"},
    "sim_snapshot": {"主体甲": {"位阶": "上", "阵营": "东"}, "主体乙": {"位阶": "下", "阵营": "西"}},
    "role_baseline": {"主体甲": {"位阶": "上", "阵营": "东"}, "主体乙": {"位阶": "下", "阵营": "西"}},
    "frames": [
        {"id": "F1", "weapons": [], "persona": "甲", "persona_canon": "甲",
         "plane": "人间", "allowed_planes": ["人间"]},
        {"id": "F2", "weapons": ["长枪"], "persona": "甲", "persona_canon": "甲",
         "plane": "人间", "allowed_planes": ["人间"], "weapon_allowed": False},
    ],
    "keyframes": [
        {"id": "K1", "color": [20, 28, 46], "style": ["暗色", "赤金", "国风"]},
        {"id": "K2", "color": [24, 30, 48], "style": ["暗色", "赤金", "国风"]},
        {"id": "K3", "color": [26, 32, 50], "style": ["暗色", "赤金"]},
    ],
    "sensitive": {"patient": "redacted", "study": "S-001"},
    "strategy": {"targets": ["交付延期", "供应商"]},
}


def build_ctx(payload: dict, mode: str) -> Ctx:
    ctx = Ctx(mode=mode)
    ctx.kv.update(payload)
    print(f"[seed] 输入 {len(payload.get('input_text',''))} 字，模式 {mode}")
    return ctx


def cmd_run(args) -> int:
    payload = DEFAULT
    if args.input:
        with open(args.input, encoding="utf-8") as f:
            payload = {**DEFAULT, **json.load(f)}
    elif args.text:
        payload = {**DEFAULT, "input_text": args.text}

    ctx = build_ctx(payload, args.mode)
    results = run_pipeline(ctx, layer=args.layer, op=args.op)

    print(f"\n{'席':<8}{'算子':<22}{'状态':<8}{'耗时ms':<10}{'降级'}")
    print("-" * 70)
    for r in results:
        st = "OK" if r.ok else "FAIL"
        print(f"{r.gan+'·'+r.xiu:<8}{r.name:<22}{st:<8}{r.data.get('_ms', 0):<10}{r.degraded or '-'}")

    print(f"\n真值纯度 {ctx.truths.purity()} ｜ 记录 {len(ctx.truths.records)} 条"
          f" ｜ 矛盾组 {len(ctx.truths.conflicts())}")
    dag = ctx.kv.get("dag")
    if dag is not None:
        print(f"Merkle 主链 {len(dag.blocks)} 块 ｜ root {dag.root[:20]}…")

    os.makedirs(args.outdir, exist_ok=True)
    path = os.path.join(args.outdir, "xiantian-run.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({
            "anchor": "Ω₀⊂⊙∞⊂Ω", "did": "DID-BR-000002", "mode": args.mode,
            "purity": ctx.truths.purity(),
            "records": [r.to_dict() for r in ctx.truths.records.values()],
            "revisions": [r.__dict__ for r in ctx.truths.revisions],
            "results": ctx.results, "trace": ctx.trace,
            "merkle": {"length": len(dag.blocks), "root": dag.root} if dag else None,
        }, f, ensure_ascii=False, indent=2)
    print(f"\n卷宗 → {path}")
    return 0 if all(r.ok for r in results) else 1


def cmd_inspect(_args) -> int:
    rows = seat_table()
    print(f"{'OP':<7}{'席':<8}{'层':<10}{'枢':<24}{'模式'}")
    print("-" * 66)
    for r in rows:
        print(f"{r['op']:<7}{r['seat']:<8}{r['layer_name']:<10}{r['name']:<24}{r['cost']}")
    print(f"\n共 {len(rows)} 席 ｜ 二十八宿已占满，末席轸宿（OP-28）闭环")
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="xiantian", description="先天道枢 · 元极恒一算子阵")
    sub = p.add_subparsers(dest="cmd", required=False)

    r = sub.add_parser("run", help="运行整链或单席")
    r.add_argument("--layer", type=int, default=None)
    r.add_argument("--op", default=None)
    r.add_argument("--mode", choices=["lite", "deep"], default="lite")
    r.add_argument("--text", default=None)
    r.add_argument("--input", default=None)
    r.add_argument("--outdir", default="out")
    r.set_defaults(func=cmd_run)

    i = sub.add_parser("inspect", help="打印席位表")
    i.set_defaults(func=cmd_inspect)

    args = p.parse_args(argv)
    if not getattr(args, "cmd", None):
        args.cmd, args.func = "inspect", cmd_inspect
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
