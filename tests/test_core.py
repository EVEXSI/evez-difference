"""Acceptance tests: a product exists only after these pass."""
from __future__ import annotations

import importlib
import io
import json
import random
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from evez_difference import diacritic, difference, exomartyric


class TestDiacritic(unittest.TestCase):
    def test_majority_decodes_noisy_evidence(self):
        rng = random.Random(1)
        evidence = [(x, x % 3 == 0 if rng.random() > 0.1 else not (x % 3 == 0))
                    for x in range(256)]
        t = diacritic.decode(evidence, 8)
        # zero residual on the evidence is verification, not authentication
        self.assertEqual(diacritic.residual_error(t, evidence), 0.0)


class TestExomartyric(unittest.TestCase):
    def test_small_benchmark_shape(self):
        res = exomartyric.run_benchmark(seed=7, n_systems=5, controls=20)
        self.assertEqual(res["counterfeits_accepted_by_verification"], 5)
        self.assertEqual(res["detection"]["shared"]["T1"], 0)
        self.assertEqual(res["detection"]["clean"]["T1"], 5)

    def test_counterfeit_differs_in_exactly_delta(self):
        rng = random.Random(3)
        f = exomartyric.make_system(10, rng)
        g = exomartyric.make_counterfeit(f, 128, rng)
        self.assertEqual(sum(1 for x in f if f[x] != g[x]), 128)

    def test_savings_example(self):
        s = exomartyric.compile_savings(0.125, 0.99, 1.0)
        self.assertEqual(s["random_observations"], 35)
        self.assertEqual(s["targeted_observations"], 1)
        self.assertAlmostEqual(s["savings_pct"], 97.14, places=2)


class TestDifference(unittest.TestCase):
    def test_compile_diff_on_known_pair(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = Path(td)
            (pkg / "eng_a.py").write_text(
                "def price(x):\n    return x * 2\n")
            (pkg / "eng_b.py").write_text(
                "def price(x):\n    return x * 2 if x < 10 else x * 3\n")
            sys.path.insert(0, td)
            try:
                res = difference.compile_diff("eng_a:price", "eng_b:price",
                                              "int:0:19", out_dir=str(pkg / "out"))
            finally:
                sys.path.remove(td)
            self.assertEqual(res["domain_size"], 20)
            self.assertEqual(res["disagreements"], 10)
            self.assertTrue(Path(res["report"]).exists())
            self.assertTrue(Path(res["suite"]).exists())
            # generated suite runs green: every test fires inside Delta
            r = __import__("subprocess").run(
                [sys.executable, "-m", "unittest", "discover", "-s", str(pkg / "out"),
                 "-t", str(pkg / "out"), "-q"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr[-500:])


class TestCli(unittest.TestCase):
    def test_benchmark_entry(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            from evez_difference import cli
            rc = cli.main(["benchmark", "--systems", "3", "--controls", "6"])
        self.assertEqual(rc, 0)
        self.assertIn("counterfeits_accepted_by_verification", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
