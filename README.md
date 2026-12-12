# 先天道枢 · 元极恒一算子阵

[中文](README.md) | English

![ci](https://github.com/tanbopiao/xiantian-daoshu/actions/workflows/ci.yml/badge.svg)

**十层拓扑 · 二十八宿列阵 · 三域闭环 · 末席自愈 · 四条铁律**

一套可运行、可校验、可自控的本地算子阵：把"真值—因果—进化"三域的推演锁在席位与权限里，让结论带坐标，让改口带锚点，让缺陷自己登记、自己复验。

```bash
pip install -e ".[dev]"
python -m xiantian inspect          # 28 席全表
python -m xiantian run              # 整链巡检 → out/xiantian-run.json
python -m xiantian run --layer 5     # 只跑流转层：OP-13/14/15/28
python -m pytest -q                 # 12 项契约测试
```

---

## 一、为什么叫"先天道枢"

不是修辞，是**坐标系**。三段落位：

| 段 | 取自 | 定什么 | 约束 |
|---|---|---|---|
| **干** | 十天干 甲→癸 | **层** | 层序不可倒置 |
| **宿** | 二十八宿 角→轸 | **席** | 席位不可重号 |
| **枢** | 职能本名 | **职** | 职名不可跨层借用 |

全称 `甲·角·真值粗对账`，机读 `JIA-JIAO`，序号 `OP-01`。

**干管顺序，宿管位置，枢管职责。** 三者缺一，算子就退化成没有坐标的孤点——这正是"信息变来变去"的根因：**有结论，无席位。**

二十八宿占满。末宿**轸**古义为车后横木，收束整车、承载全重，所以它干的不是"再算一遍"，而是**自愈闭环**：不开新干，寄席于戊（三域接口尽在戊），序在周天之末，因它必须读完前二十七席才动手。

---

## 二、十层全表

| 层 | 干 | 名 | 席数 | 职责 |
|---|---|---|---|---|
| L1 | 甲 | 枢机层 | 3 | 真值过滤与蒸馏 |
| L2 | 乙 | 度量层 | 3 | 流形度量与稳态映射 |
| L3 | 丙 | 图藏层 | 3 | 知识图谱秩序化 |
| L4 | 丁 | 因果层 | 3 | 因果级推理 |
| L5 | 戊 | 流转层 | 4 | CTE 三适配器 + 轸（自愈） |
| L6 | 己 | 归藏层 | 3 | 结构化归档 |
| L7 | 庚 | 对账层 | 1 | 资产对账 |
| L8 | 辛 | 确权层 | 2 | 安全确权 |
| L9 | 壬 | 裁断层 | 3 | 决策与法律 |
| L10 | 癸 | 造化层 | 3 | 业务实体约束 |

完整席位表见 [`ARCHITECTURE.md`](ARCHITECTURE.md)，或运行 `python -m xiantian inspect`。

---

## 三、三域闭环，末席自愈

```
真值域 T ──OP-13 C→T──▶ 因果域 C
   ▲                        │
   │ OP-28 执行 ◀──────┐      │ OP-14 T→E
   │                   │      ▼
   └── 回写 A3 ◀── 轸宿 ◀── 进化域 E ◀── OP-15 E→C（设计）
```

奎宿（OP-15）只**出设计**，不出手；轸宿（OP-28）接单执行，并对全链做自愈：

```
detect ──▶ triage ──▶ repair（白名单） ──▶ verify ──▶ record
```

白名单只有两类动作：`annotate`（缺口登记入台账）、`guardrail`（收紧复核阈/来源惩罚）。链断、熔断属 P0，一律不自修、直接升人工——**把假链"修"成好链，就是造伪。**

**三域之间只走三个适配器。** 因果推演改不了真值，进化策略改不了因果，除非显式过适配器。轸宿是第四道闸，拿到了执行权，但拿不到任何升格权。

---

## 四、四条铁律（代码内强制）

| 编号 | 铁律 | 落点 | 测试 |
|---|---|---|---|
| L-1 | A0 不可被推演修改 | `AnchorLedger.revise()` 抛 `AnchorViolation` | `test_a0_cannot_be_revised_by_inference` |
| L-2 | 改口必须挂锚点 | `anchor_ref` 为空即拒绝 | `test_revision_without_anchor_is_refused` |
| L-3 | A3 不得回写 A0/A1 | `TruthRecord.can_write_back()` | `test_a3_cannot_write_back` |
| L-4 | 数字必带限定语 | `numeric_guard()` 无限定语降 A3 | `test_numeric_without_qualifier_downgrades` |

外加 **L-Ω**：身份类事实以主体本人陈述为最高锚点 `A0-Ω`，效力高于 A0。

---

## 五、跑一次看什么

内置演示样本（合同交付争议）走完整链，输出：

- **席位表**：28 行，含降级标记（`distill→rule-based`、`zkp→commitment`、`selfheal→rule-based` 等）
- **真值纯度**：只统计来源层，因果/奇点/反事实/自愈提案均不入分母 → 仍为 **41.4**
- **Merkle 主链**：2 块（归档块 + 自愈审计块），可逐块复算
- **卷宗**：`out/xiantian-run.json`，含全部记录、改口链、trace

```
真值纯度 41.4 ｜ 记录 19 条 ｜ 矛盾组 0
Merkle 主链 2 块 ｜ root 18c574dc5c8fe534…
戊·轸   自愈闭环   OK   selfheal→rule-based   健康 64 → 82
```

三缺陷（缺口未登记 / 账本漂 50% / 语义漂 39.32%）全部被检出；前两类已治，第三类收紧来源惩罚。**82 不是"治好了"，是"风险已可追踪但仍存 18 分"**——已治项只回扣半分。

两宿同口径可交叉验证：`do(交付延期)` 后，危宿（OP-12）与轸宿（OP-28）的不可达汇点都是 `人力`——一个算反事实，一个真动手。

远端 `main` 挂了 CI：每次推送自动跑 12 项契约测试 + 整链巡检。文档里的席位表也有测试盯着——**文档与代码不允许两套说法。**

---

## 六、边界声明（必须先说清）

1. **不伪造法条**。`OP-24` 只出结构，法律依据留 `【待检索：seed_legal_search】`。
2. **不伪称零知识**。`OP-21` 是**盐值哈希承诺校验**，非 ZKP，标 `zkp→commitment`。
3. **不伪称模型能力**。`lite` 模式下蒸馏/映射/适配/方案/法律/自愈均为**规则化实现**。
4. **不跨域写**。A3 不得进 A0 存储区，轸宿输出 `write_back_blocked: true` 自证。
5. **不把登记当修复**。缺口登记只让问题可追踪，剩余风险分额绝不抹平。
6. **不下假断言**。向量化用 blake2b 而非带随机盐的 `hash()`，同输入跨进程逐位可复算。

---

## 七、目录

```
xiantian/
  core/  base.py(契约) merkle.py(主链) registry.py(席位)
  ops/   l1..l10.py 一干一文件；zhen.py(轸·自愈)
  cli.py  __main__.py
tests/   test_pipeline.py
.github/ workflows/ci.yml
examples/ sample.json
```

---

锚定：Ω₀⊂⊙∞⊂Ω ｜ DID-BR-000002 ｜ ZR-NODE-DC2E51C0

<!-- PORTAL:START (auto portal links, do not remove) -->

---

<p align="center">
  🌐 <a href="https://www.huodouai.com">火斗云智AIOS · 官网</a> ｜
  🧩 <a href="https://www.modelscope.cn/profile/zongyuanroot">魔搭 · ModelScope</a> ｜
  🧭 <a href="https://github.com/tanbopiao#从这里开始--start-here">更多作品 · 门面导航</a>
</p>

<p align="center"><sub>Portal links auto-appended · 只增不覆盖 · Powered by 火斗云智AIOS</sub></p>
<!-- PORTAL:END -->


## Contact / 联系

- Email: [195162494@qq.com](mailto:195162494@qq.com)
- Website / 官网: [huodouai.com](https://www.huodouai.com)


## FAQ

**What is xiantian-daoshu?**
先天道枢 xiantian-daoshu (xiantian-daoshu) — 可运行、可校验、可自控的本地算子阵：把「真值—因果—进化」三域推演锁在席位与权限里，结论带坐标，改口带锚点. It is an original work of the tanbopiao preservation network, aligned with the network's curation standard and actively maintained.

**Who maintains this repository?**
The [tanbopiao preservation network](https://github.com/tanbopiao) — maintainer site: [huodouai.com](https://huodouai.com).

**Is this part of a larger network?**
Yes. It belongs to the [tanbopiao preservation network](https://github.com/tanbopiao), whose curation standard this repository follows; see [huodouai.com](https://huodouai.com) for the maintainer site.
