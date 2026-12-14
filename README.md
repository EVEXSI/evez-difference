# EVEZ DIFFERENCE

> Sell the smallest experiment capable of exposing a consequential software regression.

The commercial form of **exomartyric authentication**: verification asks whether an
answer matches the data; authentication asks whether the data represents the
intended system. A migration, refactor or provider swap can pass thousands of
representative tests and still be a perfect counterfeit — agreement with the
evidence is not authenticity.

## What it does

`evez-difference diff` takes two implementations of the same operation (legacy and
candidate), evaluates them over a declared domain, computes the **disagreement set**
`Delta(f,g) = {x : f(x) != g(x)}`, ranks consequential discrepancies, and emits:

- `DIFFERENCE_REPORT.md` — the offline migration discrepancy report
- `test_targeted_suite.py` — a generated acceptance suite where **every test fires
  inside the disagreement set** (random inputs distinguish the engines with
  probability p; each targeted test distinguishes with probability 1.0 under
  reliable observation)
- `difference.json` — machine-readable receipt

`evez-difference benchmark` runs the underlying exomartyric experiment
(300 authentic Boolean systems, perfect counterfeits differing in 128 of 1,024
states, four challenge strategies, three observation sources, 20,000 noise
controls, seed 20261213). See `RESULTS.md` for the measured receipt.

## Install

```bash
pip install evez-difference
evez-difference diff --legacy eng_a:price --candidate eng_b:price --domain int:0:4095 --top 100
```

## The result that matters

Both engines were observed directly by this tool. If the observation channel is
itself derived from one of the engines, every number in the report is void — the
benchmark's shared-source condition detects 0/300 counterfeits under exactly that
contamination. Independence is a property of evidence generation, not of the
number of instruments displaying the evidence.

## Standing limitations (carried from the research record)

- The targeted strategy receives both competing laws; it does not discover the
  alternative autonomously. This is conditional discrimination efficiency, not
  general authenticity detection.
- The 97.14% saving figure is a theoretical compiler output, not a measured
  commercial saving.
- Discovering the disagreement set when the authentic alternative is unknown is
  the open problem (ANTITHETIC GENESIS).

## Provenance

Direct successor to the DIACRITIC AUTOGENESIS engine (`evez_difference/diacritic.py`,
rebuilt standalone) and the EXOMARTYRIC AUTHENTICATION research record of
2026-12-12. Scientific priority is not claimed; see Barr, Harman, McMinn, Shahbaz
and Yoo (2015), *The Oracle Problem in Software Testing*, IEEE TSE.

MIT License. (c) 2026 Steven V. Crawford-Maggard / EvezArt.\n
## COURT — witness independence (the intelligence-grade surface)

`evez-difference court --witness alpha=w1:obs --witness bravo=w2:obs --witness charlie=w3:obs --domain int:0:69`

Three witnesses presented, two effective: streams agreeing on >=99.9% of the
domain are one witness wearing multiple badges. Emits `COURT_CERTIFICATE.md`.
This is the artifact for contested-evidence adjudication: audit firms, OSINT
shops, analysis units.

## Value rails

Every report is sealed into a local hash-chained receipt ledger
(`receipts.jsonl`, tamper-evident, `verify_chain`). `evez-difference anchor`
compiles the chain into a Merkle root plus **unsigned** EIP-1559 and OP_RETURN
templates — no keys, no signing, no broadcast. See `docs/SALES.md` for tiers
(fiat and crypto-denominated; settlement addresses are publisher-side).
