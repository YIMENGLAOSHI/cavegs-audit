#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
合成洞穴点云生成器（负对照/校准用）。
====================================
解析曲面（不独立探索）：
  - 主隧道：沿 x 轴的圆柱面（半径 R）+ 两个球形溶蚀龛
  - 采样：均匀网格参数化 + 微噪声

退化模式（对应审计器负对照）：
  clean     —— 干净参考
  noise     —— 测距噪声 σ=2 cm
  drift     —— 径向平移 0.30 m（C1，必须 FAIL；轴向平移在圆柱上无效）
  dust      —— 随机丢 50% 点（粉尘遮挡 → J3 FAIL，覆盖不全）
  outlier   —— 10% 离群点（伪影，必须拖差 J1/J2/J3）
"""
import argparse
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geometry_audit import save_xyz, NEG_CONTROL_OFFSET_M  # noqa: E402

R_TUNNEL = 2.0
X0, X1 = 0.0, 10.0
N_THETA = 36
N_X = 40
SEED = 20261222


def cave_surface(rng, noise=0.0, n_theta=N_THETA, n_x=N_X):
    """圆柱隧道 + 两个球形龛的表面采样。"""
    pts = []
    # 柱面
    for i in range(n_x):
        x = X0 + (X1 - X0) * i / (n_x - 1)
        for j in range(n_theta):
            th = 2 * math.pi * j / n_theta
            r = R_TUNNEL
            # 球形龛（半径 0.6，中心在柱面上）
            for (cx, cth) in ((3.0, 0.0), (7.0, math.pi)):
                cy = R_TUNNEL * math.cos(cth)
                cz = R_TUNNEL * math.sin(cth)
                d2 = (x - cx) ** 2 + (R_TUNNEL * math.cos(th) - cy) ** 2 \
                    + (R_TUNNEL * math.sin(th) - cz) ** 2
                if d2 < 0.36:
                    r = R_TUNNEL - 0.6 + math.sqrt(max(0.36 - d2, 0.0)) * 0.3
            y = r * math.cos(th)
            z = r * math.sin(th)
            if noise > 0:
                y += rng.gauss(0, noise)
                z += rng.gauss(0, noise)
            pts.append((x, y, z))
    return pts


def degrade(pts, mode, rng):
    if mode == 'clean':
        return list(pts)
    if mode == 'noise':
        return [(x + rng.gauss(0, 0.02), y + rng.gauss(0, 0.02), z + rng.gauss(0, 0.02))
                for (x, y, z) in pts]
    if mode == 'drift':
        return [(x, y + NEG_CONTROL_OFFSET_M, z) for (x, y, z) in pts]
    if mode == 'dust':
        return [p for p in pts if rng.random() > 0.5]
    if mode == 'outlier':
        out = list(pts)
        n = max(1, len(pts) // 10)
        for _ in range(n):
            # 放在柱面外 2–4 m（贴近柱面的随机点会伪装成有效几何）
            th = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(4.0, 6.0)
            out.append((rng.uniform(X0, X1), r * math.cos(th), r * math.sin(th)))
        return out
    raise ValueError('unknown mode: %s' % mode)


def main(argv=None):
    p = argparse.ArgumentParser(description='合成洞穴点云 + 退化模式')
    p.add_argument('--mode', default='clean',
                   choices=['clean', 'noise', 'drift', 'dust', 'outlier'])
    p.add_argument('--out', default=None)
    p.add_argument('--seed', type=int, default=SEED)
    args = p.parse_args(argv)

    rng = random.Random(args.seed)
    ref = cave_surface(random.Random(args.seed), noise=0.0)
    # 「重建」= 参考 + 退化；「参考」= 干净面
    pts = degrade(ref, args.mode, random.Random(args.seed + 1))
    out = args.out or ('cloud_%s.csv' % args.mode)
    save_xyz(out, pts)
    print('%s: %d pts -> %s' % (args.mode, len(pts), out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
