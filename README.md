# cavegs-audit

> [!NOTE]
> **📌 仓库状态** · 🟢 活跃 · `Python` · 最近推送 2026-12-24 · 提交历史见 [commits](https://github.com/YIMENGLAOSHI/cavegs-audit/commits/main) · **research-os 方法与执行线**
> 🏠 [账户主页](https://github.com/YIMENGLAOSHI) ｜ 🗂 [全目录 garden-index](https://github.com/YIMENGLAOSHI/garden-index) ｜ 📜 [运营登记 garden-registry](https://github.com/YIMENGLAOSHI/garden-registry)

**3DGS/NeRF 洞穴重建几何审计器** · scouting 04 执行仓 · G2 集成缺口

把「3DGS 与 LiDAR 配准误差 < 10 cm」这类主张变成**可机判**：输入两份点云
（重建 vs LiDAR 参考），输出 Chamfer / p95 / 阈值内点率 + 预注册判据判定。

## 预注册判据（不许事后挪）

| 编号 | 判据 | 阈值 |
|---|---|---|
| J1 | 双向 Chamfer 均值 | < 0.10 m |
| J2 | p95 最近邻距离 | < 0.15 m |
| J3 | 0.10 m 内点率（双向最小） | ≥ 0.85 |

## 负对照（`tools/synth_cloud.py` 合成洞穴）

| 模式 | 结果 | 含义 |
|---|---|---|
| noise（σ=2 cm） | **PASS** | 0.032 / 0.057 / 1.00 |
| drift（径向 0.30 m） | **FAIL** | 审计器非空洞（轴向平移在圆柱上无效，不能当负对照） |
| dust（丢 50%） | **FAIL** | J3=0.50——覆盖不全，不是几何错 |
| outlier（10% 伪影） | **FAIL** | p95=2.81 m |

## 用法

```bash
python tools/geometry_audit.py --selftest
python tools/synth_cloud.py --mode clean --out ref.csv
python tools/synth_cloud.py --mode drift --out recon.csv
python tools/geometry_audit.py --recon recon.csv --ref ref.csv --out audit.json
python -m unittest discover tests -v
```

## Cave-in-a-Box 端到端蓝图

见 [`docs/PROTOCOL.md`](docs/PROTOCOL.md)：LiDAR 参考 → 3DGS/NeRF 重建 →
本审计器 → 台账。任何一环缺数据 = E0 不入榜，与 ai-compute-audit 同口径。

## 目录

| 路径 | 内容 |
|---|---|
| `tools/geometry_audit.py` | 审计器（网格哈希 NN + 三判据） |
| `tools/synth_cloud.py` | 合成洞穴 + 四种退化（负对照） |
| `docs/PROTOCOL.md` | 外协/Cave-in-a-Box 协议 |
| `docs/RESULTS.md` | 负对照结果表 |
| `tests/test_audit.py` | 单元测试 |
