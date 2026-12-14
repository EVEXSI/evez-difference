"""Value rails: tamper-evident receipt chain + on-chain anchoring templates.

Every EVEZ DIFFERENCE report can be sealed into a local hash-chained receipt
ledger (each receipt commits to the previous one), and the whole chain can be
anchored on a public chain by publishing a Merkle root. This module produces
the root and the unsigned transaction templates - it never holds keys, never
signs, never broadcasts. Steven is publisher of record.

SPDX-License-Identifier: MIT
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

LEDGER_NAME = "receipts.jsonl"


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def append_receipt(ledger: Path, kind: str, payload_hash: str, meta: dict | None = None) -> dict:
    """Seal a receipt: commits to the previous receipt's hash + this payload."""
    ledger = Path(ledger)
    prev = "0" * 64
    if ledger.exists() and ledger.read_text().strip():
        prev = json.loads(ledger.read_text().splitlines()[-1])["receipt_hash"]
    body = {
        "index": prev if prev == "0" * 64 else None,
        "kind": kind,
        "payload_hash": payload_hash,
        "prev": prev,
        "ts": int(time.time()),
        "meta": meta or {},
    }
    lines = ledger.read_text().splitlines() if ledger.exists() else []
    body["index"] = len(lines)
    body["receipt_hash"] = _sha((prev + kind + payload_hash + json.dumps(body["meta"], sort_keys=True)).encode())
    with ledger.open("a") as fh:
        fh.write(json.dumps(body, sort_keys=True) + "\n")
    return body


def verify_chain(ledger: Path) -> dict:
    """Recompute every link. Returns {'valid': bool, 'n': int, 'broken_at': i|None}."""
    ledger = Path(ledger)
    if not ledger.exists():
        return {"valid": True, "n": 0, "broken_at": None}
    prev = "0" * 64
    for i, line in enumerate(ledger.read_text().splitlines()):
        if not line.strip():
            continue
        r = json.loads(line)
        expect = _sha((r["prev"] + r["kind"] + r["payload_hash"] + json.dumps(r["meta"], sort_keys=True)).encode())
        if r["prev"] != prev or r["receipt_hash"] != expect:
            return {"valid": False, "n": i, "broken_at": i}
        prev = r["receipt_hash"]
    return {"valid": True, "n": i + 1, "broken_at": None}


def _merkle_root(hashes: list[str]) -> str:
    if not hashes:
        return _sha(b"")
    layer = [bytes.fromhex(h) for h in hashes]
    while len(layer) > 1:
        if len(layer) % 2:
            layer.append(layer[-1])
        layer = [_sha(layer[i] + layer[i + 1]).encode() for i in range(0, len(layer), 2)]
        layer = [bytes.fromhex(h.decode() if isinstance(h, bytes) else h) for h in layer]
    return layer[0].hex()


def anchor(ledger: Path, out_dir: Path, evm_address: str = "TARGET_EVM_ADDRESS",
           btc_address: str = "TARGET_BTC_ADDRESS") -> dict:
    """Merkle root over the receipt chain + UNSIGNED broadcast templates.

    No keys, no signing, no broadcast. The publisher of record takes the root
    into any wallet or mempool tool they control.
    """
    ledger = Path(ledger)
    hashes = [json.loads(l)["receipt_hash"] for l in (ledger.read_text().splitlines() if ledger.exists() else []) if l.strip()]
    root = _merkle_root(hashes)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    eip1559 = {
        "note": "UNSIGNED template - sign in your own wallet. Do not paste keys anywhere.",
        "chainId": "TARGET_CHAIN_ID (e.g. 1, 8453, 137)",
        "type": "0x2",
        "to": evm_address,
        "value": "0",
        "data": "0x" + root,  # arbitrary data: the chain anchor lives in calldata
        "placeholder": True,
    }
    btc = "\n".join([
        "# UNSIGNED template - construct and sign with your own wallet/tooling.",
        f"# OP_RETURN data (hex of merkle root): {root}",
        f"# recipient for optional value transfer: {btc_address}",
        "# never paste private keys into any tool you do not control.",
    ])
    (out_dir / "anchor_eip1559_unsigned.json").write_text(json.dumps(eip1559, indent=2))
    (out_dir / "anchor_btc_unsigned.txt").write_text(btc + "\n")
    (out_dir / "ANCHOR.md").write_text(
        "# ON-CHAIN ANCHOR PACKET\n\n"
        f"- receipts sealed: {len(hashes)}\n"
        f"- merkle root: `{root}`\n"
        f"- verified chain: {verify_chain(ledger)}\n\n"
        "Publishing is a human act: sign the templates in a wallet you control.\n")
    return {"root": root, "receipts": len(hashes),
            "files": [str(out_dir / f) for f in
                      ("anchor_eip1559_unsigned.json", "anchor_btc_unsigned.txt", "ANCHOR.md")]}
