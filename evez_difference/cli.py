"""evez-difference CLI - diff two engines, or run the exomartyric benchmark.

SPDX-License-Identifier: MIT
"""
from __future__ import annotations

import argparse
import json

from . import __version__, difference, exomartyric


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="evez-difference")
    ap.add_argument("--version", action="version", version="evez-difference " + __version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("diff", help="compile a migration discrepancy report")
    d.add_argument("--legacy", required=True, help="pkg.mod:function")
    d.add_argument("--candidate", required=True, help="pkg.mod:function")
    d.add_argument("--domain", required=True, help="int:START:STOP or JSON file")
    d.add_argument("--top", type=int, default=50)
    d.add_argument("--out", default=".")

    b = sub.add_parser("benchmark", help="run the exomartyric experiment")
    b.add_argument("--seed", type=int, default=exomartyric.SEED)
    b.add_argument("--systems", type=int, default=300)
    b.add_argument("--controls", type=int, default=20000)
    b.add_argument("--out", default=None)

    a = ap.parse_args(argv)
    if a.cmd == "diff":
        res = difference.compile_diff(a.legacy, a.candidate, a.domain,
                                      out_dir=a.out, top=a.top)
        print(json.dumps(res, indent=2, default=str))
        return 0
    res = exomartyric.run_benchmark(seed=a.seed, n_systems=a.systems,
                                    controls=a.controls)
    res["savings_example"] = exomartyric.compile_savings(0.125, 0.99, 1.0)
    txt = json.dumps(res, indent=2)
    print(txt)
    if a.out:
        with open(a.out, "w") as fh:
            fh.write("# EXOMARTYRIC MEASURED RECEIPT\n\n```json\n" + txt + "\n```\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
