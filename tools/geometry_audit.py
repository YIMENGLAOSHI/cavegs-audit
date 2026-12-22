#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cavegs-audit · 3DGS/NeRF 洞穴重建几何审计器（scouting 04）
=========================================================
G2 缺口：「3DGS vs LiDAR 配准误差 <10 cm」类主张目前只能听厂商说。
本工具把它变成可机判：

  输入两份点云 CSV（x,y,z）：recon.csv（重建）+ ref.csv（LiDAR 参考）
  输出 audit.json：Chamfer / p95 / 阈值内点率 + 对预注册判据的判定

预注册判据（跑之前定死）：
  J1  双向 Chamfer 均值 < 0.10 m
  J2  p95 最近邻距离 < 0.15 m
  J3  0.10 m 内点率 ≥ 0.85
负对照（synth_cloud.py 可生成）：
  C1  径向平移 0.30 m → 必须 FAIL（轴向平移在圆柱隧道上表面距不变，
      不能当负对照——早期 bug）
  C2  50% 随机丢点（粉尘遮挡）→ J3 必须 FAIL（覆盖不全），
      但 recon→ref 的几何仍准——区分「缺数据」与「几何错」

零第三方依赖。网格哈希最近邻，5k×5k 点 < 10 s。
"""
import argparse
import csv
import json
import math
import os
import sys

# ---- 预注册阈值（不许事后挪）----
J1_CHAMFER_M = 0.10
J2_P95_M = 0.15
J3_INLIER_RATE = 0.85
INLIER_RADIUS = 0.10
NEG_CONTROL_OFFSET_M = 0.30


def load_xyz(path):
    pts = []
    with open(path, encoding='utf-8-sig', newline='') as f:
        reader = csv.reader(f)
        for row in reader:
            if not row or row[0].startswith('#'):
                continue
            try:
                pts.append((float(row[0]), float(row[1]), float(row[2])))
            except (ValueError, IndexError):
                continue   # 表头行
    return pts


def save_xyz(path, pts):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['x', 'y', 'z'])
        for p in pts:
            w.writerow([round(p[0], 6), round(p[1], 6), round(p[2], 6)])


class _Grid:
    """体素哈希最近邻。"""
    def __init__(self, pts, cell=0.25):
        self.cell = cell
        self.g = {}
        for i, p in enumerate(pts):
            k = self._key(p)
            self.g.setdefault(k, []).append(i)
        self.pts = pts

    def _key(self, p):
        c = self.cell
        return (int(math.floor(p[0] / c)),
                int(math.floor(p[1] / c)),
                int(math.floor(p[2] / c)))

    def nearest(self, p):
        """最近邻：3×3×3 无命中则扩圈，仍无则全量兜底
        （离群点不得被静默丢弃——早期 bug，会把 p95 刷成 0）。"""
        ix, iy, iz = self._key(p)
        best = 1e18
        for rad in (1, 2, 4):
            for dx in range(-rad, rad + 1):
                for dy in range(-rad, rad + 1):
                    for dz in range(-rad, rad + 1):
                        if rad > 1 and max(abs(dx), abs(dy), abs(dz)) <= rad - 1:
                            continue   # 只扫新壳
                        for i in self.g.get((ix + dx, iy + dy, iz + dz), ()):
                            q = self.pts[i]
                            d2 = (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2
                            if d2 < best:
                                best = d2
            if best < 1e18:
                break
        if best >= 1e18:
            for q in self.pts:
                d2 = (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2
                if d2 < best:
                    best = d2
        return math.sqrt(best) if best < 1e18 else float('inf')


def _nn_dists(src, dst):
    grid = _Grid(dst)
    return [grid.nearest(p) for p in src]


def audit(recon, ref):
    """双向几何审计 → dict。"""
    if not recon or not ref:
        return {"status": "E0", "reason": "empty point cloud",
                "n_recon": len(recon), "n_ref": len(ref)}
    d_r2f = _nn_dists(recon, ref)   # recon → ref
    d_f2r = _nn_dists(ref, recon)   # ref → recon

    def stats(ds):
        ds = sorted(d for d in ds if d < float('inf'))
        n = len(ds)
        if n == 0:
            return {"mean": float('inf'), "p95": float('inf'),
                    "inlier_rate": 0.0, "n": 0}
        mean = sum(ds) / n
        p95 = ds[min(n - 1, int(0.95 * n))]
        inl = sum(1 for d in ds if d <= INLIER_RADIUS) / n
        return {"mean": round(mean, 4), "p95": round(p95, 4),
                "inlier_rate": round(inl, 4), "n": n}

    s1, s2 = stats(d_r2f), stats(d_f2r)
    chamfer = 0.5 * (s1['mean'] + s2['mean'])
    p95 = max(s1['p95'], s2['p95'])
    inlier = min(s1['inlier_rate'], s2['inlier_rate'])

    j1 = chamfer < J1_CHAMFER_M
    j2 = p95 < J2_P95_M
    j3 = inlier >= J3_INLIER_RATE
    verdict = "PASS" if (j1 and j2 and j3) else "FAIL"

    return {
        "status": "OK",
        "verdict": verdict,
        "n_recon": len(recon),
        "n_ref": len(ref),
        "chamfer_mean_m": round(chamfer, 4),
        "p95_m": round(p95, 4),
        "inlier_rate_at_10cm": round(inlier, 4),
        "recon_to_ref": s1,
        "ref_to_recon": s2,
        "preregistered": {
            "J1_chamfer_m": J1_CHAMFER_M,
            "J2_p95_m": J2_P95_M,
            "J3_inlier_rate": J3_INLIER_RATE,
            "inlier_radius_m": INLIER_RADIUS,
        },
        "checks": {"J1": j1, "J2": j2, "J3": j3},
    }


def selftest():
    """负对照：径向平移 0.30 m 必须 FAIL；恒等必须 PASS。"""
    base = [(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0),
            (0.0, 0.0, 1.0), (1.0, 1.0, 1.0), (2.0, 0.5, 0.3)]
    same = audit(base, list(base))
    assert same['verdict'] == 'PASS', same
    shifted = [(x, y + NEG_CONTROL_OFFSET_M, z) for (x, y, z) in base]
    bad = audit(shifted, base)
    assert bad['verdict'] == 'FAIL', bad
    print('selftest PASS')
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description='3DGS/NeRF 洞穴重建几何审计')
    p.add_argument('--recon', help='重建点云 CSV (x,y,z)')
    p.add_argument('--ref', help='参考点云 CSV (x,y,z)')
    p.add_argument('--out', default='audit.json', help='输出 JSON')
    p.add_argument('--selftest', action='store_true')
    args = p.parse_args(argv)

    if args.selftest:
        return selftest()
    if not args.recon or not args.ref:
        p.error('需要 --recon 与 --ref')
    result = audit(load_xyz(args.recon), load_xyz(args.ref))
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: result[k] for k in
                      ('verdict', 'chamfer_mean_m', 'p95_m', 'inlier_rate_at_10cm')
                      if k in result}, ensure_ascii=False))
    return 0 if result.get('verdict') == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
