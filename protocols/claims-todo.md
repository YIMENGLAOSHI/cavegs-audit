YIMENGLAOSHI/cavegs-audit files= 3 candidates= 5

# claims 待登记清单（自动扫描，非结论）

本文件由 `frontier-watch/tools/claim_scan.py` 生成。
**它不是结论，也不判定真伪**——只是把带数字的表述摆出来，让作者决定哪些要登记。

## 为什么要有这一步

`protocols/claims.json` 为空时，CI 门禁必然通过。这意味着**接入不等于受约束**：
真正的约束从第一条 claim 登记开始。本清单是那个起点。

规则：**未登记进 `claims.json` 的量化表述，对外不构成结论。**

## 扫描结果

本仓共扫描 3 个 Markdown 文件，命中 5 条量化表述候选。

| 位置 | 建议 kind | 信号 | 摘录 |
|---|---|---|---|
| `README.md:26` | stat_test | pct | \| dust（丢 50%） \| **FAIL** \| J3=0.50——覆盖不全，不是几何错 \| |
| `README.md:27` | stat_test | pct | \| outlier（10% 伪影） \| **FAIL** \| p95=2.81 m \| |
| `docs/RESULTS.md:9` | stat_test | pct | \| dust 丢 50% \| **FAIL** \| 0.074 \| 0.433 \| 0.50 \| 覆盖不全（ref→recon），非几何错 \| |
| `docs/RESULTS.md:10` | stat_test | pct | \| outlier 10% 伪影 \| **FAIL** \| 0.136 \| 2.81 \| 0.91 \| 伪影把 p95 拖爆 \| |
| `docs/RESULTS.md:17` | stat_test | pct | \| 对 50% 遮挡稳健 \| **REFUTED**（J3 口径） \| dust J3=0.50；若要遮挡稳健须改「可见表面」口径（预注册未含） \| |


## 怎么处理每一条

三种处置，选一种写进 `protocols/claims.json`：

| 处置 | 含义 | 示例 |
|---|---|---|
| 登记为 claim | 这是对外结论，需满足协议字段 | `{"id": "...", "kind": "stat_test", "evidence": "docs/RESULTS.md", ...}` |
| 标 `kind: general` | 是描述性数字，不构成结论 | 阈值、预算、参数设定 |
| 从文档删除 | 既不是结论又不该保留 | 无来源的漂亮数字 |

字段要求见 [docs/90-unified-ci.md](https://github.com/YIMENGLAOSHI/frontier-watch/blob/main/docs/90-unified-ci.md)，
阈值依据见 [docs/91-field-calibration.md](https://github.com/YIMENGLAOSHI/frontier-watch/blob/main/docs/91-field-calibration.md)。

## 建议 kind 的局限

自动给出的 `agent_eval` / `stat_test` 只是按上下文词猜的：

- 猜成 `agent_eval` 但本仓没有 k 次重复试验 → 应改 `stat_test` 或 `general`
- 猜成 `stat_test` 但其实是预注册阈值 → 应改 `general`

## 扫描器的已知漏报与误报

- **漏**：中文数字（"三倍""一半"）、区间表述（"60 到 80"）、表格跨行的数值
- **误**：预注册判据表里的阈值、预算表里的金额、审计判据（如 `≥20%` 是判据不是结果）

清单里出现不等于有问题；清单里不出现也不等于没问题。

**位置带 ⚠ 前缀的**：该路径在仓库文件树里不存在。登记前必须换成仓库内真实路径，否则 `evidence` 会指向不存在的文件，门禁无法核对。

## 当前状态

5 条候选，**均未登记**。在登记之前，本仓的量化结论对外不成立。

## 本轮处置结论

| 项 | 内容 |
|---|---|
| 已登记 claim | noise-sigma2cm-p95-0057 · dust-drop50-j3-050 · outlier-10pct-p95-281（3 条 quant_claim）；occlusion-robust-refuted · axial-shift-not-negative-control（2 条 general） |
| 不登记及理由 | 算「审计器能区分几何对错」的二分类证据不必单列，已由 PASS(noise) vs FAIL(drift/outlier) 覆盖 |
