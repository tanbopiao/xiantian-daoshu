"""契约测试：席位不可错位、铁律不可绕过、主链不可篡改。"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from xiantian import Ctx, MerkleDAG, TruthRecord, run_pipeline, seat_table
from xiantian.core.base import AnchorLevel, AnchorLedger, AnchorViolation


def test_seat_table_is_twenty_eight_and_layers_ten():
    rows = seat_table()
    assert len(rows) == 28, "二十八宿必须占满"
    assert len({r["xiu"] for r in rows}) == 28, "席位不可重号"
    assert sorted({r["layer"] for r in rows}) == list(range(1, 11)), "仍是十层"
    assert rows[-1]["seat"] == "戊·轸" and rows[-1]["name"] == "自愈闭环"


def test_architecture_table_matches_registry():
    """文档与代码不能两套说法：28 行的干·宿·枢必须与 registry 一致。"""
    arch = Path(__file__).resolve().parents[1] / "ARCHITECTURE.md"
    if not arch.exists():
        pytest.skip("未附 ARCHITECTURE.md")
    doc = {}
    for line in arch.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and re.fullmatch(r"OP-\d{2}", cells[0]):
            doc[cells[0]] = (cells[1], cells[3], cells[4].replace("**", ""))
    rows = {r["op"]: r for r in seat_table()}
    assert len(doc) == len(rows) == 28
    for op, r in rows.items():
        assert f"{doc[op][0]}·{doc[op][1]}" == r["seat"], f"{op} 席位错位"
        assert doc[op][2] == r["name"], f"{op} 枢名不一致"


def test_pipeline_runs_end_to_end():
    ctx = Ctx()
    ctx.kv.update({"input_text": "供应商导致交付延期。截至2026年11月，备案号 41-3124270 有效。",
                   "source": "https://example.gov/x", "target_event": "交付延期", "do_var": "供应商"})
    res = run_pipeline(ctx)
    assert len(res) == 28
    assert all(r.ok for r in res), [r.op for r in res if not r.ok]
    assert ctx.kv["dag"].verify()[0]


def test_a0_cannot_be_revised_by_inference():
    led = AnchorLedger()
    led.put(TruthRecord(rid="T1", content="x", level=AnchorLevel.A0, confidence=1.0))
    with pytest.raises(AnchorViolation):
        led.revise("T1", "y", anchor_ref="model-guess")
    led.revise("T1", "y", anchor_ref="本人陈述", revoke=True)
    assert led.records["T1"].tags.count("revoked-by-principal") == 1


def test_revision_without_anchor_is_refused():
    led = AnchorLedger()
    led.put(TruthRecord(rid="T2", content="x", level=AnchorLevel.A3))
    with pytest.raises(AnchorViolation):
        led.revise("T2", "y", anchor_ref="")


def test_numeric_without_qualifier_downgrades():
    led = AnchorLedger()
    rec = led.put(TruthRecord(rid="T3", content="用户 87000 人", level=AnchorLevel.A0))
    assert rec.level is AnchorLevel.A3
    rec2 = led.put(TruthRecord(rid="T4", content="毛收入低于 5 万美元门槛",
                               level=AnchorLevel.A0, qualifier="门槛"))
    assert rec2.level is AnchorLevel.A0


def test_a3_cannot_write_back():
    assert TruthRecord(rid="a", content="x", level=AnchorLevel.A3).can_write_back() is False
    assert TruthRecord(rid="b", content="x", level=AnchorLevel.A1).can_write_back() is True


def test_merkle_tamper_detected():
    dag = MerkleDAG()
    dag.append({"a": 1})
    dag.append({"a": 2})
    assert dag.verify() == (True, None)
    dag.blocks[0]["event"] = "deadbeef"
    ok, bad = dag.verify()
    assert ok is False and bad == 1


def test_intervention_loses_sink():
    ctx = Ctx()
    ctx.kv.update({"input_text": "供应商导致交付延期。交付延期依赖人力。",
                   "source": "https://x.gov", "do_var": "交付延期"})
    run_pipeline(ctx, layer=3)
    run_pipeline(ctx, layer=4)
    assert ctx.results["OP-12"]["data"]["lost_sinks"] == ["人力"]
    assert ctx.kv["counterfactuals"][0]["level"] == "A3"


def test_purity_excludes_derived_records():
    led = AnchorLedger()
    led.put(TruthRecord(rid="s", content="有据事实", level=AnchorLevel.A0, confidence=1.0))
    led.put(TruthRecord(rid="d", content="推演", level=AnchorLevel.A3, tags=["causal"]))
    led.put(TruthRecord(rid="e", content="进化", level=AnchorLevel.A3, tags=["evolution"]))
    assert led.purity() == 95.0, "因果/自愈提案都不得稀释纯度"


def test_selfheal_loop_closes():
    """轸宿：检—分级—治—验—记，五阶段必须走完，且不得自称已修复。"""
    ctx = Ctx()
    ctx.kv.update({"input_text": "供应商导致交付延期。交付延期依赖人力。",
                   "source": "https://x.gov", "do_var": "交付延期"})
    run_pipeline(ctx)
    r = ctx.results["OP-28"]["data"]
    assert r["closed"] is True and r["iterations"] == 1
    assert r["stages"] == ["detect", "triage", "repair", "verify", "record"]
    assert "UNREACHABLE" in [x["code"] for x in r["healed"]]
    gap = ctx.truths.get("EV-GAP-人力")
    assert gap.level is AnchorLevel.A3 and gap.can_write_back() is False
    assert r["health_before"] < r["health_after"] < 100
    assert r["residual_risk"] > 0
    assert r["merkle"]["length"] == 2 and r["merkle"]["verified"] is True
    assert r["write_back_blocked"] is True


def test_selfheal_escalates_p0_and_never_rewrites_chain():
    """P0 不自修：链断了只升人工，不得往坏链里再追加一块“修好”的块。"""
    ctx = Ctx()
    ctx.kv.update({"input_text": "供应商导致交付延期。交付延期依赖人力。",
                   "source": "https://x.gov", "do_var": "交付延期"})
    run_pipeline(ctx, layer=6)
    dag = ctx.kv["dag"]
    dag.blocks[0]["event"] = "deadbeef"
    run_pipeline(ctx, layer=4)
    run_pipeline(ctx, layer=5)
    r = ctx.results["OP-28"]["data"]
    assert [x["code"] for x in r["escalated"]] == ["CHAIN_BROKEN"]
    assert r["merkle"]["verified"] is False
    assert len(dag.blocks) == 1, "链断时不得追加审计块"
