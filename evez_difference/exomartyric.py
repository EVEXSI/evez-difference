"""EXOMARTYRIC AUTHENTICATION - distinguishing perfect counterfeits.

Rebuilt to the written spec: authentic Boolean systems over 10 inputs, perfect
counterfeits that agree with all supplied evidence yet differ in exactly 128 of
1,024 states, four challenge strategies (R1, R5-majority, T1, T5-majority),
three observation sources (clean / noisy / shared), noise controls, and the
discriminating-evidence cost compiler. Stdlib only, seed-controlled.

The principle: verification asks whether an answer matches the data;
authentication asks whether an independent observation can distinguish the
data's law from a competing one. Independence is a property of evidence
generation, not of the number of instruments displaying the evidence.

SPDX-License-Identifier: MIT
"""
from __future__ import annotations

import json
import math
import random

from . import diacritic

SEED = 20261213


def make_system(n_bits: int, rng: random.Random) -> dict:
    """An authentic law: full truth table over n_bits inputs."""
    return {x: rng.random() < 0.5 for x in range(1 << n_bits)}


def make_counterfeit(f: dict, delta_size: int, rng: random.Random) -> dict:
    """A perfect counterfeit: agrees on the evidence region, differs in exactly
    delta_size states (the consequential untested region)."""
    delta = rng.sample(sorted(f), delta_size)
    g = dict(f)
    for x in delta:
        g[x] = not f[x]
    return g


def observe(source: dict, x: int, rng: random.Random, noise: float = 0.0) -> bool:
    """One observation from a source that (in)dependently knows `source`."""
    y = source[x]
    if rng.random() < noise:
        return not y
    return y


def challenge(f: dict, g: dict, delta: set, strategy: str, source: dict,
              noise: float, rng: random.Random) -> bool:
    """Run one challenge; True = the counterfeit was detected.

    R1: one random state. R5: five random states, majority disagreement.
    T1: one targeted state from the disagreement set. T5: five targeted, majority.
    """
    n = len(f)
    if strategy == "R1":
        x = rng.randrange(n)
        return observe(source, x, rng, noise) != g[x]
    if strategy == "R5":
        xs = [rng.randrange(n) for _ in range(5)]
        votes = [observe(source, x, rng, noise) != g[x] for x in xs]
        return sum(votes) >= 3
    if strategy == "T1":
        x = rng.choice(sorted(delta))
        return observe(source, x, rng, noise) != g[x]
    if strategy == "T5":
        xs = [rng.choice(sorted(delta)) for _ in range(5)]
        votes = [observe(source, x, rng, noise) != g[x] for x in xs]
        return sum(votes) >= 3
    raise ValueError(strategy)


def run_benchmark(seed: int = SEED, n_systems: int = 300, n_bits: int = 10,
                  delta_size: int = 128, noise: float = 0.10,
                  controls: int = 20000) -> dict:
    """The executed experiment. Returns measured counts, not assertions."""
    n_states = 1 << n_bits
    rng = random.Random(seed)
    strategies = ("R1", "R5", "T1", "T5")
    sources = ("clean", "noisy", "shared")
    hits = {s: {st: 0 for st in strategies} for s in sources}
    accepted = 0
    for _ in range(n_systems):
        f = make_system(n_bits, rng)
        g = make_counterfeit(f, delta_size, rng)
        delta = {x for x in f if f[x] != g[x]}
        # verification step: the DIACRITIC decoder accepts the counterfeit with
        # zero residual error on the evidence region (agreement != authenticity)
        evidence = [(x, g[x]) for x in range(n_states) if x not in delta]
        reconstructed = diacritic.decode(evidence, n_bits)
        if diacritic.residual_error(reconstructed, evidence) == 0.0:
            accepted += 1
        for s in sources:
            src = {"clean": f, "noisy": f, "shared": g}[s]
            nz = noise if s == "noisy" else 0.0
            for st in strategies:
                if challenge(f, g, delta, st, src, nz, rng):
                    hits[s][st] += 1
    # noise controls on clean authentic systems: false accusations
    n_single = controls // 2
    n_five = controls - n_single
    fa1 = fa5 = 0
    for _ in range(n_single):
        f = make_system(n_bits, rng)
        x = rng.randrange(n_states)
        if observe(f, x, rng, noise) != f[x]:
            fa1 += 1
    for _ in range(n_five):
        f = make_system(n_bits, rng)
        xs = [rng.randrange(n_states) for _ in range(5)]
        votes = [observe(f, x, rng, noise) != f[x] for x in xs]
        if sum(votes) >= 3:
            fa5 += 1
    p_false = sum(math.comb(5, k) * noise ** k * (1 - noise) ** (5 - k)
                  for k in range(3, 6))
    return {
        "seed": seed, "n_systems": n_systems, "n_bits": n_bits,
        "delta_size": delta_size, "disagreement_rate": delta_size / n_states,
        "noise": noise,
        "counterfeits_accepted_by_verification": accepted,
        "detection": {s: dict(hits[s]) for s in sources},
        "controls": {"n_single": n_single, "false_alarms_single": fa1,
                     "n_five": n_five, "false_alarms_five": fa5,
                     "theoretical_five": round(p_false, 5)},
    }


def compile_savings(disagreement_fraction: float, confidence: float = 0.99,
                    cost_per_observation: float = 1.0) -> dict:
    """Random vs targeted observations to reach a detection probability.

    Random with replacement, detection on any disagreement: P = 1-(1-p)^N.
    Targeted: one reliable observation inside the disagreement set. Assumes a
    known competing law, noiseless observations, zero selection overhead.
    """
    p = disagreement_fraction
    n_rand = math.inf if p <= 0 else math.ceil(math.log(1 - confidence) / math.log(1 - p))
    n_targ = 1 if p > 0 else math.inf
    c_rand = n_rand * cost_per_observation
    c_targ = n_targ * cost_per_observation
    return {"random_observations": n_rand, "random_cost": c_rand,
            "targeted_observations": n_targ, "targeted_cost": c_targ,
            "savings_pct": round(100 * (1 - c_targ / c_rand), 2) if c_rand else 0.0}


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="evez-difference")
    ap.add_argument("--benchmark", action="store_true", help="run the full experiment")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--systems", type=int, default=300)
    ap.add_argument("--controls", type=int, default=20000)
    ap.add_argument("--out", default=None, help="write a markdown receipt here")
    a = ap.parse_args()
    res = run_benchmark(seed=a.seed, n_systems=a.systems, controls=a.controls)
    res["savings_example"] = compile_savings(0.125, 0.99, 1.0)
    txt = json.dumps(res, indent=2)
    print(txt)
    if a.out:
        with open(a.out, "w") as fh:
            fh.write("# EXOMARTYRIC MEASURED RECEIPT\n\n```json\n" + txt + "\n```\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
