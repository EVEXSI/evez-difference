"""Acceptance tests: a product exists only after these pass."""
from __future__ import annotations

import io
import json
import random
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from evez_difference import cli, court, diacritic, difference, exomartyric, receipts, genesis


class TestDiacritic(unittest.TestCase):
    def test_majority_decodes_noisy_evidence(self):
        rng = random.Random(1)
        evidence = [(x, x % 3 == 0 if rng.random() > 0.1 else not (x % 3 == 0))
                    for x in range(256)]
        t = diacritic.decode(evidence, 8)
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
            (pkg / "migr_a.py").write_text("def price(x):\n    return x * 2\n")
            (pkg / "migr_b.py").write_text(
                "def price(x):\n    return x * 2 if x < 10 else x * 3\n")
            sys.path.insert(0, td)
            try:
                res = difference.compile_diff("migr_a:price", "migr_b:price",
                                              "int:0:19", out_dir=str(pkg / "out"))
            finally:
                sys.path.remove(td)
            self.assertEqual(res["domain_size"], 20)
            self.assertEqual(res["disagreements"], 10)
            self.assertTrue(Path(res["report"]).exists())
            self.assertTrue(Path(res["suite"]).exists())
            r = subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", str(pkg / "out"),
                 "-t", str(pkg / "out"), "-q"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr[-500:])


class TestCourt(unittest.TestCase):
    def test_shared_source_is_one_witness_not_two(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = Path(td)
            (pkg / "w1.py").write_text("def obs(x):\n    return x % 7 == 0\n")
            # w2 claims to be an independent witness but IS w1's stream
            (pkg / "w2.py").write_text("from w1 import obs as witness\n")
            (pkg / "w3.py").write_text("def witness(x):\n    return x % 5 == 0\n")
            sys.path.insert(0, td)
            try:
                res = court.audit(
                    {"alpha": "w1:obs", "bravo": "w2:witness", "charlie": "w3:witness"},
                    list(range(70)))
            finally:
                sys.path.remove(td)
            self.assertEqual(res["witnesses_presented"], 3)
            self.assertEqual(res["effective_independent_witnesses"], 2)
            self.assertIn("CONTAMINATED", res["verdict"])
            cert = court.certificate(res, "int:0:69", Path(td) / "cert.md")
            self.assertIn("badges", cert.read_text())

    def test_all_distinct_is_independent(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = Path(td)
            (pkg / "a.py").write_text("def f(x):\n    return x % 2 == 0\n")
            (pkg / "b.py").write_text("def f(x):\n    return x % 3 == 0\n")
            sys.path.insert(0, td)
            try:
                res = court.audit({"a": "a:f", "b": "b:f"}, list(range(12)))
            finally:
                sys.path.remove(td)
            self.assertEqual(res["effective_independent_witnesses"], 2)
            self.assertEqual(res["verdict"], "INDEPENDENT")


class TestReceipts(unittest.TestCase):
    def test_chain_is_tamper_evident(self):
        with tempfile.TemporaryDirectory() as td:
            led = Path(td) / "receipts.jsonl"
            receipts.append_receipt(led, "difference", "a" * 64)
            receipts.append_receipt(led, "difference", "b" * 64)
            self.assertTrue(receipts.verify_chain(led)["valid"])
            lines = led.read_text().splitlines()
            r0 = json.loads(lines[0])
            r0["payload_hash"] = "c" * 64  # tamper
            lines[0] = json.dumps(r0, sort_keys=True)
            led.write_text("\n".join(lines) + "\n")
            v = receipts.verify_chain(led)
            self.assertFalse(v["valid"])
            self.assertEqual(v["broken_at"], 0)

    def test_anchor_packet_is_unsigned_with_placeholders(self):
        with tempfile.TemporaryDirectory() as td:
            led = Path(td) / "receipts.jsonl"
            receipts.append_receipt(led, "difference", "a" * 64)
            res = receipts.anchor(led, Path(td) / "anchor")
            self.assertTrue(Path(res["files"][2]).exists())
            txt = (Path(td) / "anchor" / "anchor_eip1559_unsigned.json").read_text()
            self.assertIn("UNSIGNED", txt)
            self.assertIn("TARGET_EVM_ADDRESS", txt)


class TestCli(unittest.TestCase):
    def test_benchmark_entry(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli.main(["benchmark", "--systems", "3", "--controls", "6"])
        self.assertEqual(rc, 0)
        self.assertIn("counterfeits_accepted_by_verification", buf.getvalue())

    def test_diff_seals_a_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = Path(td)
            (pkg / "cli_a.py").write_text("def price(x):\n    return x\n")
            (pkg / "cli_b.py").write_text("def price(x):\n    return x + 1\n")
            buf = io.StringIO()
            with redirect_stdout(buf):
                sys.path.insert(0, td)
                try:
                    rc = cli.main(["diff", "--legacy", "cli_a:price",
                                   "--candidate", "cli_b:price",
                                   "--domain", "int:0:9", "--out", str(pkg / "out")])
                finally:
                    sys.path.remove(td)
            self.assertEqual(rc, 0)
            out = json.loads(buf.getvalue())
            self.assertIn("receipt", out)
            self.assertTrue((pkg / "out" / "receipts.jsonl").exists())


if __name__ == "__main__":
    unittest.main()


class TestGenesis(unittest.TestCase):
    def test_antithetic_genesis_finds_the_one_question(self):
        import random as _r
        rng = _r.Random(42)
        truth = {x: rng.random() < 0.5 for x in range(64)}
        poisoned = dict(truth)
        poisoned[13] = not truth[13]; poisoned[41] = not truth[41]; poisoned[57] = not truth[57]
        evidence = [(x, poisoned[x]) for x in range(64) if x not in (13, 41, 57)]
        res = genesis.falsify(evidence, truth, 6)
        self.assertEqual(res["disagreement_set_size"], 3)
        self.assertIn(res["adjudication"]["verdict"], ("RIVAL PREVAILS", "RECONVICTED"))
        self.assertIsNotNone(res["adjudication"]["question"])

    def test_genesis_requires_evidence(self):
        with self.assertRaises(Exception):
            genesis.genesis([], 4)
