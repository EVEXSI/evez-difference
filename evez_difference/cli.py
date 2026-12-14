"""evez-difference CLI - diff two engines, or run the exomartyric benchmark.

SPDX-License-Identifier: MIT
"""
from __future__ import annotations

import argparse
import json

from . import __version__, court, difference, exomartyric, receipts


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

    c = sub.add_parser("court", help="witness independence audit + certificate")
    c.add_argument("--witness", action="append", required=True,
                   help="name=module:function or name=path/to/stream.jsonl (repeatable)")
    c.add_argument("--domain", required=True)
    c.add_argument("--out", default=".")
    c.add_argument("--threshold", type=float, default=0.999)

    an = sub.add_parser("anchor", help="seal the receipt chain into an on-chain anchor packet")
    an.add_argument("--ledger", default="receipts.jsonl")
    an.add_argument("--out", default=".")
    an.add_argument("--evm", default="TARGET_EVM_ADDRESS")
    an.add_argument("--btc", default="TARGET_BTC_ADDRESS")

    b = sub.add_parser("benchmark", help="run the exomartyric experiment")
    b.add_argument("--seed", type=int, default=exomartyric.SEED)
    b.add_argument("--systems", type=int, default=300)
    b.add_argument("--controls", type=int, default=20000)
    b.add_argument("--out", default=None)

    a = ap.parse_args(argv)
    if a.cmd == "diff":
        res = difference.compile_diff(a.legacy, a.candidate, a.domain,
                                      out_dir=a.out, top=a.top)
        # value rail: seal the report into the receipt chain
        from pathlib import Path as _P
        import hashlib as _h
        payload = (_P(a.out) / "difference.json").read_bytes()
        rec = receipts.append_receipt(_P(a.out) / "receipts.jsonl", "difference",
                                      _h.sha256(payload).hexdigest(),
                                      {"legacy": a.legacy, "candidate": a.candidate})
        res["receipt"] = rec["receipt_hash"]
        print(json.dumps(res, indent=2, default=str))
        return 0
    if a.cmd == "court":
        witnesses = {}
        for w in a.witness:
            name, _, spec = w.partition("=")
            witnesses[name] = spec
        domain = difference.parse_domain(a.domain)
        res = court.audit(witnesses, domain, cluster_threshold=a.threshold)
        from pathlib import Path as _P
        out = _P(a.out)
        out.mkdir(parents=True, exist_ok=True)
        cert = court.certificate(res, a.domain, out / "COURT_CERTIFICATE.md")
        res["certificate"] = str(cert)
        print(json.dumps(res, indent=2, default=str))
        return 0
    if a.cmd == "anchor":
        from pathlib import Path as _P
        res = receipts.anchor(_P(a.ledger), _P(a.out), evm_address=a.evm, btc_address=a.btc)
        print(json.dumps(res, indent=2))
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
