# Xiantian Daoshu · Operator Array

![ci](https://github.com/tanbopiao/xiantian-daoshu/actions/workflows/ci.yml/badge.svg)

[中文](README.md) | English

**Ten layers · Twenty-eight stations · Three closed domains · Self-healing tail · Four iron rules**

A runnable, verifiable, self-governed local operator array: it locks the reasoning over "truth — causality — evolution" into stations and permissions, so every conclusion carries coordinates, every revision carries an anchor, and defects register and re-verify themselves.

```bash
pip install -e ".[dev]"
python -m xiantian inspect          # Full table of all 28 stations
python -m xiantian run              # Full-chain inspection → out/xiantian-run.json
python -m xiantian run --layer 5     # Run only the flow layer: OP-13/14/15/28
python -m pytest -q                 # 12 contract tests
```

---

## 1. Why the name "Xiantian Daoshu"

It is not rhetoric; it is a **coordinate system**. Three segments, three roles:

| Segment | Taken from | Fixes | Constraint |
|---|---|---|---|
| **Gan** (stem) | Ten heavenly stems, Jia → Gui | **Layer** | Layer order cannot be inverted |
| **Xiu** (station) | Twenty-eight lunar mansions, Jiao → Zhen | **Seat** | Seat numbers cannot collide |
| **Shu** (pivot) | The function's own name | **Duty** | Duty names cannot be borrowed across layers |

Full name `Jia·Jiao·Truth Reconciliation`, machine-readable `JIA-JIAO`, serial `OP-01`.

**Stems govern order, stations govern position, pivots govern duty.** Missing any one, an operator degenerates into an isolated point without coordinates — which is exactly the root cause of "information keeps shifting": **conclusions without seats.**

The twenty-eight mansions are fully occupied. The last mansion, **Zhen**, classically means the crossbar at the back of a chariot: it gathers the whole vehicle and carries its full weight. So instead of "computing it again", it runs the **self-healing loop**: it opens no new stem, sits within Wu (all three-domain interfaces live in Wu), and takes the last slot of the zodiac cycle because it must read all twenty-seven preceding stations before acting.

---

## 2. The ten layers

| Layer | Stem | Name | Seats | Duty |
|---|---|---|---|---|
| L1 | Jia | Pivot layer | 3 | Truth filtering and distillation |
| L2 | Yi | Measurement layer | 3 | Manifold measurement and steady-state mapping |
| L3 | Bing | Graph-vault layer | 3 | Knowledge-graph ordering |
| L4 | Ding | Causality layer | 3 | Causal-grade reasoning |
| L5 | Wu | Flow layer | 4 | Three CTE adapters + Zhen (self-healing) |
| L6 | Ji | Archive layer | 3 | Structured archiving |
| L7 | Geng | Reconciliation layer | 1 | Asset reconciliation |
| L8 | Xin | Title layer | 2 | Security titling |
| L9 | Ren | Adjudication layer | 3 | Decisions and legal |
| L10 | Gui | Creation layer | 3 | Business-entity constraints |

For the full station table see [`ARCHITECTURE.md`](ARCHITECTURE.md), or run `python -m xiantian inspect`.

---

## 3. Three closed domains, self-healing tail

```
Truth domain T ──OP-13 C→T──▶ Causality domain C
   ▲                        │
   │ OP-28 execute ◀──────┐      │ OP-14 T→E
   │                   │      ▼
   └── write-back A3 ◀── Zhen ◀── Evolution domain E ◀── OP-15 E→C (design)
```

The Kui station (OP-15) only **produces designs**, never acts; the Zhen station (OP-28) takes the order and executes, and also heals the whole chain:

```
detect ──▶ triage ──▶ repair (whitelist) ──▶ verify ──▶ record
```

The whitelist has exactly two actions: `annotate` (register the gap into the ledger) and `guardrail` (tighten the review threshold / source penalty). A broken chain or a blown fuse is P0 — never self-repaired, escalated to humans directly. **"Fixing" a false chain into a good one is forgery.**

**The three domains connect only through three adapters.** Causal reasoning cannot alter truth; evolution strategy cannot alter causality — unless it explicitly passes an adapter. Zhen is the fourth gate: it holds execution rights, but no escalation rights whatsoever.

---

## 4. Four iron rules (enforced in code)

| ID | Iron rule | Enforcement | Test |
|---|---|---|---|
| L-1 | A0 cannot be modified by inference | `AnchorLedger.revise()` raises `AnchorViolation` | `test_a0_cannot_be_revised_by_inference` |
| L-2 | A revision must carry an anchor | Empty `anchor_ref` is rejected | `test_revision_without_anchor_is_refused` |
| L-3 | A3 must not write back to A0/A1 | `TruthRecord.can_write_back()` | `test_a3_cannot_write_back` |
| L-4 | Numbers must carry qualifiers | `numeric_guard()` downgrades to A3 without one | `test_numeric_without_qualifier_downgrades` |

Plus **L-Ω**: identity-class facts take the subject's own statement as the highest anchor, `A0-Ω`, which outranks A0.

---

## 5. What one run shows

The built-in demo sample (a contract delivery dispute) walks the full chain and outputs:

- **Station table**: 28 rows with downgrade markers (`distill→rule-based`, `zkp→commitment`, `selfheal→rule-based`, etc.)
- **Truth purity**: counts only the source layer; causal / singularity / counterfactual / self-heal proposals never enter the denominator → stays at **41.4**
- **Merkle main chain**: 2 blocks (archive block + self-heal audit block), each block independently recomputable
- **Dossier**: `out/xiantian-run.json`, with all records, revision chains and traces

```
Truth purity 41.4 | Records 19 | Conflict groups 0
Merkle main chain 2 blocks | root 18c574dc5c8fe534…
Wu·Zhen  Self-heal loop  OK  selfheal→rule-based  Health 64 → 82
```

All three defects (unregistered gap / ledger drift 50% / semantic drift 39.32%) are detected; the first two are treated, the third tightens the source penalty. **82 does not mean "cured"; it means "risk is now trackable, with 18 points still outstanding"** — treated items only claw back half their score.

Two stations cross-validate on the same terms: after `do(delivery delay)`, both the Wei station (OP-12) and the Zhen station (OP-28) have `human effort` as their unreachable sink — one computes the counterfactual, the other actually acts.

Remote `main` runs CI: every push automatically runs the 12 contract tests + the full-chain inspection. The station table in the docs has tests watching it too — **docs and code are not allowed two versions of the truth.**

---

## 6. Boundary statement (read this first)

1. **No fabricated legal citations.** `OP-24` only produces structure; legal grounds are left as `【待检索：seed_legal_search】` (pending retrieval).
2. **No zero-knowledge claims.** `OP-21` is a **salted-hash commitment check**, not ZKP, and is labeled `zkp→commitment`.
3. **No model-capability claims.** In `lite` mode, distillation / mapping / adaptation / planning / legal / self-healing are all **rule-based implementations**.
4. **No cross-domain writes.** A3 must not enter the A0 storage area; the Zhen station outputs `write_back_blocked: true` as self-evidence.
5. **Registration is not repair.** Registering a gap only makes the problem trackable; the residual risk share is never smoothed away.
6. **No fake assertions.** Vectorization uses blake2b rather than a randomly salted `hash()`, so identical inputs recompute bit-for-bit across processes.

---

## 7. Layout

```
xiantian/
  core/  base.py(contracts) merkle.py(main chain) registry.py(stations)
  ops/   l1..l10.py one stem per file; zhen.py(Zhen·self-heal)
  cli.py  __main__.py
tests/   test_pipeline.py
.github/ workflows/ci.yml
examples/ sample.json
```

---

<!-- PORTAL:START (auto portal links, do not remove) -->

---

<p align="center">
  🌐 <a href="https://www.huodouai.com">Huodou Cloud AIOS · Official site</a> ｜
  🧩 <a href="https://www.modelscope.cn/profile/zongyuanroot">ModelScope</a> ｜
  🧭 <a href="https://github.com/tanbopiao#从这里开始--start-here">More works · Portal</a>
</p>

<p align="center"><sub>Portal links auto-appended · append-only · Powered by YUANSHU</sub></p>
<!-- PORTAL:END -->
