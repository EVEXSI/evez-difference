"""DIACRITIC - Boolean error-correction decoder: noisy evidence -> law.

The inherited EVEZ engine, rebuilt standalone (stdlib only). It reconstructs a
Boolean law from noisy labeled observations by majority vote per input state;
unobserved states fall back to a default label.

SPDX-License-Identifier: MIT
"""
from __future__ import annotations


def decode(evidence, n_bits: int, default: bool = False) -> dict:
    """evidence: iterable of (x:int, label:bool). Returns a full truth table."""
    votes = {}
    for x, label in evidence:
        v = votes.setdefault(x, [0, 0])
        v[1 if label else 0] += 1
    table = {}
    for x in range(1 << n_bits):
        if x in votes:
            z, o = votes[x]
            table[x] = o > z
        else:
            table[x] = default
    return table


def residual_error(table: dict, evidence) -> float:
    """Fraction of evidence the reconstructed law gets wrong. Zero proves
    agreement with the evidence - not authenticity of the underlying system."""
    bad = sum(1 for x, label in evidence if table[x] != label)
    return bad / max(1, len(evidence))
