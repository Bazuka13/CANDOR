# What the SABRE result rests on: finished searches and greedy fallbacks

Written 25 December 2026. **All results are simulation, on synthetic calibration data.**

CANDOR's A\* search has a budget of 20,000 states. When it runs out, a greedy routine finishes the
route. That row is then a *fallback* and carries no A\* guarantee. This document measures how often
that happens and which kind of row the headline comes from.

> **Extended the same day.** This document covers the original 34 circuits. On 212 circuits the fallback rate
> is 39.2%, there is one loss to SABRE among 252 finished pairs, and CANDOR wins on QAOA even on fallback
> rows. See [`EXPANDED_SAMPLE.md`](EXPANDED_SAMPLE.md). The next section uses that larger sample to find where
> CANDOR's overall loss comes from.

> **The fallback was improved on 26 December 2026.** The numbers below describe the router **before** that change and
> are kept as measured. The next section puts the new numbers beside them.

## After the change: the same table with the new hand-over (26 December 2026)

When the search runs out, the router now completes the 100 most advanced open states greedily and keeps the
cheapest route (`handover="best-finish"`). It was chosen by a pre-registered test of five rules
([`FALLBACK_EXPERIMENT.md`](FALLBACK_EXPERIMENT.md)). It is an engineering fix, not a contribution. Same 212 circuits,
same placement for all routers, mean SWAPs added, CANDOR minus the baseline:

| Rows | Pairs | vs SABRE: before | after | vs t\|ket⟩: before | after |
|---|---|---|---|---|---|
| Search finished | 252 | −1.69 [−2.47, −0.83] | unchanged | −2.02 [−2.91, −1.01] | unchanged |
| Fallback | 166 | +11.81 [+8.73, +15.13] | **−0.72 [−2.00, +0.70]** | +9.44 [+6.62, +12.50] | **−3.10 [−4.15, −1.93]** |
| Fallback, QAOA 10 qubits | 43 | −2.40 [−3.92, −0.59] | −5.98 [−6.91, −4.57] | −3.51 [−5.12, −1.69] | −7.09 [−8.21, −5.71] |
| Fallback, random | 123 | +16.78 [+15.22, +18.42] | +1.11 [+0.19, +2.10] | +13.97 [+12.63, +15.48] | −1.70 [−2.52, −0.88] |
| Fallback, random 10 qubits | 49 | +18.67 [+15.90, +21.36] | +3.24 [+1.54, +5.08] | +15.10 [+12.60, +17.66] | −0.33 [−1.54, +0.98] |
| **All** | 418 | +3.67 [+1.91, +5.77] | **−1.31 [−2.08, −0.41]** | +2.53 [+0.87, +4.43] | **−2.45 [−3.16, −1.67]** |

| On fallback rows | Before | After |
|---|---|---|
| Gates done at the hand-over | 35% | 64% |
| SWAPs per gate added by greedy | 1.32 | 1.07 (SABRE, whole route: 0.75) |
| Mean SWAPs per route | 31.5 | 19.0 (SABRE: 19.7) |
| Routing time, all configurations timed on the same 22 circuits | 1.00 | 1.10 |

- **Both faults below mattered.** Handing over a more advanced state fixes most of the loss. Trying 100 of them
  and keeping the cheapest removes the rest on average.
- **Random circuits at 10 qubits still lose to SABRE**, and those are the largest random circuits here.
- **The fallback rate is unchanged at 39.2%.** The search does not finish more often.
- **With SABRE on its own placement the average is +0.90 [−0.03, +1.93],** so the gain above depends on all routers
  using CANDOR's placement.

Data: `results/fallback_experiment/summary.csv`, `comparisons.csv`, `timing.csv`; `results/freeze_v0.2/headline.csv`.

## Where the overall loss came from (212 circuits, before the change)

Over all 418 pairs CANDOR adds 3.67 more SWAPs than SABRE and 2.53 more than t|ket⟩ on average, although it
almost never loses when its search finishes.

**Conclusion: the whole excess is in the fallback rows, and most of it is added by the greedy completion, not
by the A\* search. Improving the fallback is the highest-leverage change available.** This section only measures.
The change itself is in the section above.

### By outcome of the search

SWAPs added, CANDOR minus the baseline, both from CANDOR's placement. Positive is worse for CANDOR.

| Rows | Pairs | vs SABRE: median | mean | Share of total excess | vs t\|ket⟩: median | mean | Share of total excess |
|---|---|---|---|---|---|---|---|
| Search finished | 252 | 0 [−1.5, 0] | −1.69 [−2.47, −0.83] | **−28%** | −0.5 [−2, 0] | −2.02 [−2.91, −1.01] | **−48%** |
| Fallback | 166 | +12 [+9, +15] | +11.81 [+8.73, +15.13] | **+128%** | +9 [+7, +12] | +9.44 [+6.62, +12.50] | **+148%** |
| All | 418 | 0 [0, 0] | +3.67 [+1.91, +5.77] | 100% | 0 [0, 0] | +2.53 [+0.87, +4.43] | 100% |

The finished rows pull the average down, so their share is negative. If CANDOR only matched the baseline on
fallback rows, the average over all pairs would be −1.02 against SABRE and −1.22 against t|ket⟩.

### Which fallback rows

| Fallback rows | Pairs | Mean vs SABRE | Share of total excess | Mean vs t\|ket⟩ | Share of total excess |
|---|---|---|---|---|---|
| QAOA, 10 qubits | 43 | **−2.40** [−3.92, −0.59] | −7% | **−3.51** [−5.12, −1.69] | −14% |
| Random, 6 qubits | 6 | +13.17 [+10.86, +15.50] | 5% | +13.33 [+10.00, +16.00] | 8% |
| Random, 7 qubits | 12 | +13.67 [+11.69, +15.75] | 11% | +13.00 [+10.62, +15.15] | 15% |
| Random, 8 qubits | 23 | +17.70 [+13.86, +22.14] | 27% | +15.39 [+12.09, +18.63] | 33% |
| Random, 9 qubits | 33 | +15.12 [+12.84, +17.56] | 33% | +11.76 [+9.89, +13.88] | 37% |
| **Random, 10 qubits** | 49 | **+18.67** [+15.90, +21.36] | **60%** | **+15.10** [+12.60, +17.66] | **70%** |

- **All of it is in the random circuits**, and the 10-qubit ones contribute most: they fall back most often and
  lose most per row.
- **QAOA still wins on fallback rows.** No 8-qubit QAOA circuit and no QFT circuit fell back.

### How far the search got

Every fallback row used the full 20,000 states. The table splits each route at the point where greedy took over.

| Fallback rows | Two-qubit gates done by A\* | by greedy | SWAPs from A\* | from greedy | SWAPs per gate: A\* part | greedy part | SABRE, whole route |
|---|---|---|---|---|---|---|---|
| All (166) | 35% | 65% | 9.0 | **22.5** | 0.97 | **1.32** | 0.75 |
| Random (123) | 29% | 71% | 9.3 | **27.9** | 1.07 | **1.29** | 0.67 |
| QAOA (43) | 73% | 27% | 8.3 | 6.9 | 0.76 | **1.72** | 1.17 |

Greedy adds 71% of the SWAPs on these rows. If a baseline's SWAPs are spread evenly over its gates, greedy's
part holds **87%** of the excess over SABRE (1,703 of 1,961) and **90%** of the excess over t|ket⟩ (1,418 of
1,567). The even spread is an assumption, so read those two as estimates.

### Two separate faults

1. **The wrong state is handed over.** When the budget runs out, the code picks the open state with the lowest
   heuristic value, and among those the one with the least cost so far (`candor/astar.py`). The heuristic only
   looks at gates that are ready now, so it says nothing about how much of the circuit is left, and "least cost
   so far" favours early states. The state chosen has **35%** of the two-qubit gates done after 9.0 SWAPs. The
   same open list held a state with **69%** done after 8.7 SWAPs.
2. **Greedy is an expensive finisher.** It adds 1.32 SWAPs per gate where SABRE needs 0.75.

A check on the first point: plain greedy from the start, with no search at all, averages 29.2 SWAPs on these
rows against CANDOR's 31.5, a difference of +2.28 [+0.70, +4.07]. On random circuits the 20,000 states make the
route worse (+4.08 [+2.44, +5.81]); on QAOA they help (−2.86 [−4.27, −1.64]).

A check on the second: plain greedy's 29.2 is still far above SABRE's 19.7. That suggests a better hand-over
alone would not be enough. It was not tested, because this work was to measure only.

On 3 of the 166 rows the search had already found a complete route and ran out of budget before confirming that
it was the cheapest. Greedy added nothing there.

Data: `excess_by_class.csv`, `handover_summary.csv` and `handover.csv` in `results/fallback_analysis/`, from
`scripts/analyse_excess.py`. The re-run matched the committed SWAP count on all 166 rows.

### The boundary, and how it compares with the nearest exact router

Finished searches on the 212 circuits, by number of two-qubit gates:

| Two-qubit gates | 1-10 | 11-15 | 16-20 | 21-25 | 26-30 | 31 or more |
|---|---|---|---|---|---|---|
| All | 58/58 | 119/162 | 38/42 | 24/54 | 13/50 | **0/52** |
| Random | 58/58 | 42/42 | 36/40 | 24/54 | 11/48 | 0/52 |
| QAOA | - | 77/120 | - | - | - | - |

**This is a result: it says where exact noise-aware search stops being practical on a 68-qubit device.** With
20,000 states, nearly every random circuit up to 20 two-qubit gates finishes and none above 30 does. QAOA is
harder at the same size, because its gates commute and the search has more orders to consider: 60 of 60 finish
at 8 qubits and 12 gates, but 17 of 60 at 10 qubits and 15 gates. (The smaller sample below suggested that only
size matters. That does not hold here.)

The nearest published exact A\* router, TOQM ([R6]), reports a comparable regime. Its exact mode reaches QFT-6
on a linear-nearest-neighbour device in under 1 second and QFT-8 on a 2×4 grid in under 30 seconds, and its
Table 1 covers 3-5 qubit benchmarks on a 5-qubit device. For larger circuits it ships an approximate mode,
stated to be not optimal: top-k pruning with k = 10, a queue threshold of 2,000 and a cut size of 1,000.

So CANDOR's **39.2% fallback rate on a 68-qubit device is consistent with the known scaling of exact search** in
this problem. The two are not a like-for-like comparison: TOQM minimises circuit time in cycles, on much smaller
devices, and reports run times rather than a completion rate.

## Conclusion on the original 34 circuits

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

On these circuits, size decides it and family does not. (On the 212 circuits QAOA is harder than random at
the same size; see above.) Finished searches by two-qubit gate count: 6 of 6 at 1-10, 10 of 12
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
