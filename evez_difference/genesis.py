"""ANTITHETIC GENESIS — automatic construction of consequential competitors.

The prophecy, fulfilled: the engine no longer needs a supplied rival. Given only
EVIDENCE (labeled observations whose provenance may be poisoned), it:
  1. reconstructs the strongest law the evidence supports (DIACRITIC decode),
  2. measures which input states the evidence never tested,
  3. inverts the untested states to forge the strongest alternative that agrees
     with ALL supplied evidence yet diverges on the consequential frontier,
  4. emits the single targeted question that would collapse the two worlds.

This is the active search for the boundaries of justified certainty.

SPDX-License-Identifier: MIT
"""
from __future__ import annotations

import random

from . import diacritic


def genesis(evidence: list[tuple[int, bool]], n_bits: int,
            strategy: str = "invert_untested", seed: int = 20261215) -> dict:
    """Construct the strongest antithesis from evidence alone.

    Returns the rival law, the disagreement set with the reconstruction, and
    the ONE targeted question that discriminates them.
    """
    if not evidence:
        raise ValueError("no evidence supplied: an antithesis from nothing is unfalsifiable")
    rng = random.Random(seed)
    n_states = 1 << n_bits
    seen = {x for x, _ in evidence}
    base = diacritic.decode(evidence, n_bits)  # the world the evidence supports
    untested = [x for x in range(n_states) if x not in seen]
    if strategy == "invert_untested":
        rival = dict(base)
        for x in untested:
            rival[x] = not base[x]        # maximal consequential divergence
    else:
        raise ValueError(strategy)
    delta = sorted(x for x in range(n_states) if base[x] != rival[x])
    question = rng.choice(delta) if delta else None
    return {
        "reconstructed_law": base,
        "antithetic_law": rival,
        "evidence_coverage_pct": round(100 * len(seen) / n_states, 2),
        "untested_states": len(untested),
        "disagreement_set_size": len(delta),
        "the_one_question": question,
        "verdict_rule": "observe the authentic system at the_one_question; "
                        "agreement with the reconstruction convicts the rival, "
                        "agreement with the rival convicts the reconstruction.",
    }


def falsify(evidence: list[tuple[int, bool]], observation_source: dict,
            n_bits: int, seed: int = 20261215) -> dict:
    """Run genesis, then let ONE independent observation adjudicate."""
    g = genesis(evidence, n_bits, seed=seed)
    q = g["the_one_question"]
    observed = observation_source[q]
    recon = g["reconstructed_law"][q]
    rival = g["antithetic_law"][q]
    if observed == recon == rival:
        verdict = "NON-DISCRIMINATING"   # cannot happen: q is chosen from delta
    elif observed == recon:
        verdict = "RECONVICTED"          # the reconstruction survives; rival dies
    elif observed == rival:
        verdict = "RIVAL PREVAILS"       # the evidence-supported world was the counterfeit
    else:
        verdict = "OBSERVATION ANOMALY"  # noisy channel
    g["adjudication"] = {"question": q, "observed": observed,
                         "reconstruction_predicted": recon, "rival_predicted": rival,
                         "verdict": verdict}
    return g
