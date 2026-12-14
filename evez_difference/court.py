"""EVEZ COURT - challenge evidential independence.

The intelligence-grade instrument: given N witnesses claiming to observe the
same domain, determine whether they are actually independent. N instruments
displaying one source is one witness, not N. Output: an independence
certificate - the artifact an audit firm, OSINT shop or analysis unit actually
buys before it buys the testimony.

SPDX-License-Identifier: MIT
"""
from __future__ import annotations

import json
from pathlib import Path


def _witness_stream(witness, domain: list) -> list:
    """witness: callable, 'module:function' spec, or a JSONL file of
    {input, value} records."""
    if callable(witness):
        return [witness(x) for x in domain]
    if isinstance(witness, str) and ":" in witness and not Path(witness).exists():
        from .difference import load_callable
        fn = load_callable(witness)
        return [fn(x) for x in domain]
    recs = {}
    for line in Path(witness).read_text().splitlines():
        if line.strip():
            d = json.loads(line)
            recs[d["input"]] = d["value"]
    return [recs.get(x) for x in domain]


def agreement(a: list, b: list) -> float:
    """Fraction of positions where two witness streams agree (None = abstain)."""
    n = 0
    same = 0
    for x, y in zip(a, b):
        if x is None or y is None:
            continue
        n += 1
        same += (x == y)
    return same / n if n else 0.0


def audit(witnesses: dict, domain: list, cluster_threshold: float = 0.999) -> dict:
    """witnesses: {name: callable_or_jsonl}. Returns the independence audit.

    A cluster is a set of witnesses whose streams agree on >= threshold of the
    domain - under the model, that is one witness wearing N badges.
    """
    names = list(witnesses)
    streams = {k: _witness_stream(witnesses[k], domain) for k in names}
    pair = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            pair[f"{a}|{b}"] = round(agreement(streams[a], streams[b]), 4)
    parent = {k: k for k in names}
    def find(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k
    for pairkey, val in pair.items():
        if val >= cluster_threshold:
            a, b = pairkey.split("|")
            parent[find(a)] = find(b)
    clusters: dict[str, list] = {}
    for k in names:
        clusters.setdefault(find(k), []).append(k)
    effective = len(clusters)
    return {
        "witnesses_presented": len(names),
        "effective_independent_witnesses": effective,
        "contamination_clusters": sorted(sorted(v) for v in clusters.values()),
        "pairwise_agreement": pair,
        "verdict": ("INDEPENDENT" if effective == len(names)
                    else "CONTAMINATED: N badges, fewer witnesses"),
    }


def certificate(audit_result: dict, domain_spec: str, path: Path,
                chain_hash: str | None = None) -> Path:
    lines = [
        "# EVEZ COURT - WITNESS INDEPENDENCE CERTIFICATE",
        "",
        f"- domain: {domain_spec}",
        f"- witnesses presented: {audit_result['witnesses_presented']}",
        f"- effective independent witnesses: {audit_result['effective_independent_witnesses']}",
        f"- verdict: **{audit_result['verdict']}**",
        "",
        "## Contamination clusters (badges worn by one witness)",
        "",
    ]
    for c in audit_result["contamination_clusters"]:
        lines.append(f"- {' + '.join(c)}" if len(c) > 1 else f"- {c[0]} (independent)")
    lines += [
        "",
        "## Pairwise agreement",
        "",
        "| pair | agreement |",
        "|---|---|",
    ]
    for k, v in audit_result["pairwise_agreement"].items():
        flag = " <-- identical stream" if v >= 0.999 else ""
        lines.append(f"| {k} | {v}{flag} |")
    lines += [
        "",
        "Rule applied: independence is a property of evidence generation, not",
        "of the number of instruments displaying the evidence. A thousand",
        "agents querying the same defective source cannot corroborate each",
        "other.",
        "",
    ]
    if chain_hash:
        lines.append(f"receipt chain hash: `{chain_hash}`")
    path.write_text("\n".join(lines) + "\n")
    return path
