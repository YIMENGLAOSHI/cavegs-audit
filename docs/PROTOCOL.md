# C-T2 协议 · Cave-in-a-Box 端到端几何验收

## 流程（五环，缺一环 = E0 不入榜）

1. **LiDAR 参考**：臂式/站式扫描，点距 ≤2 cm，存 `ref.csv`（x,y,z）
2. **场景采集**：RGB（+深度可选），弱光/粉尘条件分档登记
3. **重建**：3DGS / NeRF / 任意方法，导出表面采样 `recon.csv`（≥5k 点）
4. **审计**：`geometry_audit.py --recon recon.csv --ref ref.csv`
5. **台账**：`audit.json` + 条件元数据入 `ledger/`（append-only，FAIL 也入）

## 判据（预注册，不许事后挪）

J1 Chamfer < 0.10 m · J2 p95 < 0.15 m · J3 内点率 ≥ 0.85

## 分档要求

| 条件档 | 要求 |
|---|---|
| 正常光照 | 三判据全过 |
| 弱光（≤50 lux） | 允许 J3 ≥ 0.70（降档登记，不得与正常档同列） |
| 粉尘（能见度 <5 m） | 只报 E1 观察，不入榜（遮挡致覆盖不可比） |

## 负对照（每批必须跑）

- `synth_cloud.py --mode drift` → FAIL（审计器在线）
- `synth_cloud.py --mode outlier` → FAIL（伪影识别）

## 与主张的映射

厂商说「配准误差 < 10 cm」→ 对应 J1/J2/J3 同时成立。
只报单向距离、只报均值不报 p95、不给点云 = **E0 不入榜**。
