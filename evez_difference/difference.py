"""EVEZ DIFFERENCE - sell the smallest experiment that exposes a regression.

Offline software-migration discrepancy compiler: point it at two
implementations of the same operation (legacy and candidate), it finds the
disagreement set Delta(f,g) = {x : f(x) != g(x)}, ranks the consequential
discrepancies, and emits a compact targeted acceptance-test suite plus a
markdown/JSON report. No paid inference, no hosting, stdlib only.

This is the commercial form of exomartyric authentication: verification asks
whether the candidate matches the legacy data; DIFFERENCE asks where an
independent observation can distinguish the two engines at all - and sells
exactly those observations.

SPDX-License-Identifier: MIT
"""
from __future__ import annotations

import importlib
import json
from pathlib import Path


def load_callable(spec: str):
    """Load 'package.module:function' or 'module:function' from sys.path."""
    mod_path, _, fn_name = spec.partition(":")
    if not fn_name:
        mod_path, _, fn_name = spec.rpartition(".")
    mod = importlib.import_module(mod_path)
    return getattr(mod, fn_name)


def parse_domain(spec: str) -> list:
    """Domain grammar: 'int:START:STOP' (inclusive range), 'int:0:1024',
    or a JSON file path containing a list of inputs."""
    if spec.startswith("int:"):
        _, a, b = spec.split(":")
        return list(range(int(a), int(b) + 1))
    path = Path(spec)
    if path.exists():
        return json.loads(path.read_text())
    raise ValueError(f"unparseable domain: {spec}")


def disagreement_set(f, g, domain: list) -> list:
    """Delta(f,g) restricted to the domain - the only inputs worth testing."""
    out = []
    for x in domain:
        fy, gy = f(x), g(x)
        if fy != gy:
            out.append({"input": x, "legacy": fy, "candidate": gy})
    return out


def rank(discrepancies: list, top: int = 50) -> list:
    """Rank consequential discrepancies. Numeric outputs: by magnitude of the
    difference; anything else: by input order. The point is to sell the
    smallest experiment that exposes a consequential regression."""
    def magnitude(d):
        a, b = d["legacy"], d["candidate"]
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            return abs(a - b)
        return 1
    ranked = sorted(discrepancies, key=magnitude, reverse=True)
    return ranked[:top]


def write_suite(discrepancies: list, fn_a: str, fn_b: str, path: Path,
                engine_dirs: list | None = None) -> Path:
    """A generated targeted acceptance suite: every test fires inside Delta."""
    lines = [
        '"""Generated targeted acceptance suite (EVEZ DIFFERENCE).',
        "",
        f"Legacy: {fn_a}  |  Candidate: {fn_b}",
        "Every assertion fires inside the disagreement set - the only inputs",
        "capable of distinguishing the two engines.",
        '"""',
        "import sys, unittest",
    ]
    for d in engine_dirs or []:
        lines.append(f"sys.path.insert(0, {str(d)!r})")
    lines += [
        "",
        f"from {fn_a.rsplit(':', 1)[0].rsplit('.', 1)[0]} import "
        f"{fn_a.split(':')[-1].split('.')[-1]} as legacy",
        f"from {fn_b.rsplit(':', 1)[0].rsplit('.', 1)[0]} import "
        f"{fn_b.split(':')[-1].split('.')[-1]} as candidate",
        "",
        "",
        "class TestDisagreement(unittest.TestCase):",
    ]
    for i, d in enumerate(discrepancies):
        lines.append(
            f"    def test_disagreement_{i}(self):"
        )
        lines.append(f"        self.assertNotEqual(legacy({d['input']!r}), candidate({d['input']!r}))")
    lines.append("")
    lines.append('if __name__ == "__main__":')
    lines.append("    unittest.main()")
    path.write_text("\n".join(lines) + "\n")
    return path


def write_report(discrepancies: list, ranked: list, fn_a: str, fn_b: str,
                 domain_size: int, path: Path) -> Path:
    rate = len(discrepancies) / domain_size if domain_size else 0.0
    lines = [
        "# EVEZ DIFFERENCE - migration discrepancy report",
        "",
        f"- legacy engine: `{fn_a}`",
        f"- candidate engine: `{fn_b}`",
        f"- domain size: {domain_size}",
        f"- disagreement set size: {len(discrepancies)} ({rate:.2%} of domain)",
        f"- targeted suite size: {len(ranked)} tests",
        "",
        "## Why this is cheaper than representative testing",
        "",
        f"A uniformly random input distinguishes the engines with probability "
        f"{rate:.2%}. The generated suite distinguishes them with probability "
        f"1.0 per test (under reliable observation).",
        "",
        "## Top discrepancies",
        "",
        "| input | legacy | candidate |",
        "|---|---|---|",
    ]
    for d in ranked[:25]:
        lines.append(f"| {d['input']} | {d['legacy']} | {d['candidate']} |")
    lines.append("")
    lines.append("Independence note: both engines were observed directly by this "
                 "tool. If the observation channel itself is derived from one "
                 "engine, every number above is void - see exomartyric.py, "
                 "shared-source condition.")
    path.write_text("\n".join(lines) + "\n")
    return path


def compile_diff(fn_a_spec: str, fn_b_spec: str, domain_spec: str,
                 out_dir: str = ".", top: int = 50) -> dict:
    import importlib as _il
    f = load_callable(fn_a_spec)
    g = load_callable(fn_b_spec)
    engine_dirs = []
    for spec in (fn_a_spec, fn_b_spec):
        try:
            m = _il.import_module(spec.partition(":")[0])
            if getattr(m, "__file__", None):
                engine_dirs.append(str(Path(m.__file__).parent))
        except Exception:
            pass
    domain = parse_domain(domain_spec)
    disc = disagreement_set(f, g, domain)
    ranked = rank(disc, top=top)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    suite = write_suite(ranked, fn_a_spec, fn_b_spec, out / "test_targeted_suite.py",
                        engine_dirs=engine_dirs)
    report = write_report(disc, ranked, fn_a_spec, fn_b_spec, len(domain), out / "DIFFERENCE_REPORT.md")
    payload = {"domain_size": len(domain), "disagreements": len(disc),
               "rate": len(disc) / len(domain) if domain else 0.0,
               "suite": str(suite), "report": str(report),
               "top": ranked[:min(top, 10)]}
    (out / "difference.json").write_text(json.dumps(payload, indent=2, default=str))
    return payload
