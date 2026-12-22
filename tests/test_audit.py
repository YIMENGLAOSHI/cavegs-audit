# -*- coding: utf-8 -*-
"""cavegs-audit 单元测试。"""
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import geometry_audit as ga  # noqa: E402
import synth_cloud as sc  # noqa: E402


class TestAudit(unittest.TestCase):
    def test_identical_pass(self):
        pts = [(float(i), 0.5 * i, 0.1 * i) for i in range(20)]
        r = ga.audit(pts, list(pts))
        self.assertEqual(r['verdict'], 'PASS')
        self.assertTrue(all(r['checks'].values()))

    def test_radial_shift_fail(self):
        pts = [(float(i), 2.0, 0.0) for i in range(30)]
        shifted = [(x, y + 0.3, z) for (x, y, z) in pts]
        r = ga.audit(shifted, pts)
        self.assertEqual(r['verdict'], 'FAIL')
        self.assertFalse(r['checks']['J1'])

    def test_selftest(self):
        self.assertEqual(ga.selftest(), 0)

    def test_outlier_not_silently_dropped(self):
        ref = [(float(i), 0.0, 0.0) for i in range(50)]
        bad = list(ref) + [(100.0, 100.0, 100.0)] * 5
        r = ga.audit(bad, ref)
        self.assertEqual(r['verdict'], 'FAIL')
        self.assertGreater(r['p95_m'], 1.0)


class TestSynth(unittest.TestCase):
    def test_clean_cloud_on_surface(self):
        pts = sc.cave_surface(random.Random(1), noise=0.0)
        self.assertGreater(len(pts), 500)
        for (x, y, z) in pts[::80]:
            r = (y * y + z * z) ** 0.5
            self.assertLessEqual(r, sc.R_TUNNEL + 0.75)

    def test_drift_mode_fail(self):
        rng = random.Random(2)
        ref = sc.cave_surface(random.Random(2), noise=0.0)
        drift = sc.degrade(ref, 'drift', rng)
        r = ga.audit(drift, ref)
        self.assertEqual(r['verdict'], 'FAIL')


if __name__ == '__main__':
    unittest.main()
