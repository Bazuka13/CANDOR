# What the SABRE result rests on: finished searches and greedy fallbacks

Written 25 December 2026. **All results are simulation, on synthetic calibration data.**

CANDOR's A\* search has a budget of 20,000 states. When it runs out, a greedy routine finishes the
route. That row is then a *fallback* and carries no A\* guarantee. This document measures how often
that happens and which kind of row the headline comes from.

> **Extended the same day.** This document covers the original 34 circuits. On 212 circuits the fallback rate
> is 39.2%, there is one loss to SABRE among 252 finished pairs, and CANDOR wins on QAOA even on fallback
> rows. See [`EXPANDED_SAMPLE.md`](EXPANDED_SAMPLE.md).

## Conclusion

1. **Where CANDOR beats SABRE, the A\* search is doing the work.** All 13 of its wins over
   `Qiskit-Sabre-L0-decay` are on finished searches; none is on a fallback row. On those same
   circuits, CANDOR's greedy router without the search loses to SABRE.
2. **The headline holds only where the search finishes, which is 29 of 66 pairs.** Over all 66,
   CANDOR inserts **more** SWAPs than SABRE: 13 wins, 19 ties, 34 losses, mean +8.59.
3. **The published headline numbers were wrong.** A scoring bug (K-32) counted SWAP gates already in
   the circuit against SABRE. The result is **13 wins, 16 ties, 0 losses, median 0.00**, not
   18 / 11 / 0 with median −1.00.
4. **The advantage depends on SABRE being given CANDOR's placement.** When SABRE chooses its own, the
   finished searches split 10 / 10 / 9 and the mean difference is +0.07.

## The headline, split

SWAP count, CANDOR (`A*-noise+comm`) minus `Qiskit-Sabre-L0-decay`: SABRE at optimization level 0, on
CANDOR's placement, with Qiskit's `decay` heuristic. Negative favours CANDOR. Corrected for K-32.

| Rows | Pairs (circuits) | Win / tie / loss | Median [95% CI] | Mean [95% CI] |
|---|---|---|---|---|
| **Search finished** | 29 (15) | **13 / 16 / 0** | **0.00** [−2.00, 0.00] | **−1.31** [−2.41, −0.48] |
| **Greedy fallback** | 37 (19) | **0 / 3 / 34** | **+17.00** [+14.00, +20.00] | **+16.35** [+13.35, +19.37] |
| All non-trivial | 66 (33) | 13 / 19 / 34 | +4.50 [0.00, +14.00] | +8.59 [+5.26, +12.18] |

Each circuit is run on two calibration samples, so pairs are not independent; intervals resample whole
circuits. The circuit counts sum to 34, not 33, because one circuit finished on one sample and fell
back on the other.

The published 18 / 11 / 0 was already restricted to finished searches, so it could not itself be split.
That condition is in `docs/WEEK3_FINDINGS.md`, `docs/PROJECT_REPORT.md` §7.2 and
`results/sabre_matrix/VERDICT_V2.md`. It must travel with the number wherever the number is quoted.

Against the other SABRE configurations, finished searches only:

| SABRE configuration | Win / tie / loss | Median [95% CI] | Mean [95% CI] |
|---|---|---|---|
| Level 0, CANDOR's placement, `basic` heuristic | 15 / 14 / 0 | −1.00 [−2.00, 0.00] | −1.52 [−2.73, −0.59] |
| Level 0, **SABRE's own placement** | **10 / 10 / 9** | 0.00 [−1.00, +0.50] | +0.07 [−0.62, +0.86] |
| Level 1, Qiskit's defaults | 6 / 12 / 11 | 0.00 [0.00, +1.50] | +0.59 [−0.07, +1.31] |

On fallback rows CANDOR loses at least 34 of 37 pairs to every configuration. Depth and predicted
success probability are in `headline_split.csv`.

## Is it the search, or just easier circuits?

Finished searches are the easier circuits: the SABRE median is 8 SWAPs on them against 20 on fallback
rows. So the split alone does not show that the *search* earns the wins. `scripts/greedy_alone.py`
tests that directly by routing the same pairs with the search switched off and everything else equal:
the same placement, dependency graph and noise cost.

| Comparison | Rows | Win / tie / loss | Mean SWAP difference [95% CI] |
|---|---|---|---|
| Greedy alone minus SABRE | search finished | 2 / 8 / 19 | +2.90 [+1.37, +4.39] |
| CANDOR minus greedy alone | search finished | 24 / 5 / 0 | −4.21 [−5.52, −2.87] |
| Greedy alone minus SABRE | fallback | 0 / 0 / 37 | +11.03 [+8.41, +13.76] |
| CANDOR minus greedy alone | fallback | 10 / 0 / 27 | **+5.32** [+2.03, +8.94] |

The first two rows settle it: on the circuits CANDOR wins, greedy alone loses to SABRE, and the search
turns that loss into a win.

The last row is a separate problem. **When the search runs out, stopping it makes the route worse than
never having searched**: plain greedy from the start uses fewer SWAPs on 27 of 37 pairs. The fallback
continues from the searched state that looks closest to done, and that is often a poor place to resume.
It is recorded here and not changed: the project allows no new algorithms in January.

## Fallback rates

`A*-noise+comm`, weight 1, 20,000 states. Per-row data is in `fallback_by_family.csv`; rates for every
file, method and family are in `fallback_rates.csv`.

| Run | QAOA | QFT | GHZ | Random | Other | **Overall** |
|---|---|---|---|---|---|---|
| SABRE comparison / benchmark set (68 qubits) | 2/4 | 0/4 | - | 35/60 | - | **37/68 (54.4%)** |
| README headline table | 1/3 | 0/2 | 0/1 | 0/1 | - | **1/7 (14.3%)** |
| Scaling sweep, 6-30 qubits | 34/48 | - | - | 38/48 | - | **72/96 (75.0%)** |
| Structure sweep, 8 qubits | - | - | - | - | 78/396 tunable | **78/396 (19.7%)** |
| Noisy simulation | 0/2 | 0/4 | - | 16/36 | - | **16/42 (38.1%)** |
| Hardware planning, `ibm_fez` | 1/3 | 0/1 | 0/1 | 18/31 | - | **19/36 (52.8%)** |

At weight 2 the scaling sweep fell back on 48 of 48. Two of the 68 benchmark rows have no two-qubit
gates and are excluded from comparisons, which leaves 37 of 66 (56.1%).

What decides it is size, not family. Finished searches by two-qubit gate count: 6 of 6 at 1-10, 10 of 12
at 11-20, 13 of 32 at 21-30, and **0 of 16 above 30** (`results/week3/benchmark_summary.csv`).

## What the paper can and cannot say

The current wording, from the larger sample, is in [`EXPANDED_SAMPLE.md`](EXPANDED_SAMPLE.md). For these 34
circuits alone:

- **Can:** on circuits small enough for the search to finish, and given the same placement, CANDOR never
  used more SWAPs than SABRE and used fewer on 13 of 29 pairs (15 circuits).
- **Must add:** the search finished on 29 of 66 pairs. On the rest CANDOR was far worse.
- **Cannot:** that CANDOR beats SABRE in general, or beats SABRE using its own placement.

## The counting bug (K-32)

Some random circuits contain `swap` gates of their own: 13 of the 34 benchmark circuits do. The Qiskit
scorer counted those as SWAPs the router had inserted; CANDOR's did not. The error favoured CANDOR.

- **Affected:** SABRE's SWAP counts on random circuits in `results/sabre_matrix/`,
  `results/week3/benchmark_set.csv`, `scaling.csv` and `noisy_simulation.csv`, and in the hardware
  planning table.
- **Not affected:** every CANDOR count, all depths, all predicted success probabilities, all hardware
  measurements, `results/results.csv`, and the controlled structure sweep.
- **Fixed** in `candor/qiskit_bench.py`, with `tests/test_program_swaps.py` failing before the fix.
  Re-routing all 272 SABRE rows with the fixed scorer lowered each count by exactly the circuit's own
  swaps, and left predicted success, depth and layout unchanged.
- **Frozen files were not edited.** Every published statistic is listed beside its corrected value in
  `results/sabre_swap_correction/corrections.csv`, from `scripts/correct_sabre_swaps.py`.

## Rule for future tables

Every results table that includes a CANDOR row must carry the **fallback rate per family** as a column,
and must report finished and fallback rows separately.
