# SABRE comparison matrix — results

> **ERRATUM, 25 December 2026.** SABRE's SWAP counts in this file are too high for 13 of the 34 circuits.
> The text and numbers below are left as published. Corrected figures are in the erratum at the end.

Run 22–23 December 2026 against the pre-registered design in
`docs/SABRE_COMPARISON_PLAN.md`. The plan was written and committed (`67ba0f1`) before
any configuration ran, and was not changed afterwards.

**Verdict on the plan's §7 success criterion: FAILED.** The criterion is applied exactly
as written in §10 below, including the clause that fires. §10.4 records why the
inference that clause licenses is contradicted by the data, without altering the plan.

---

## 1. Environment

| | |
|---|---|
| qiskit | **2.6.1** |
| qiskit-aer | 0.18.2 |
| qiskit-ibm-runtime | 0.51.0 |
| Routing pass behind every SABRE column | `SabreSwap`, which in this version **is** LightSABRE (arXiv:2409.08368) |
| Device | 68-qubit synthetic heavy-hex, `heavy_hex(3, 3)`, calibration samples seed 0 and seed 1 |
| QRoute settings | β = 10.0, w = 1.0, node budget 20,000, no time limit, `region=False` |

Per-level pass configuration, read from the live pass managers
(`results/sabre_matrix/pass_config_check.txt`):

| Level | Routing pass | `heuristic` | `trials` | Layout |
|---|---|---|---:|---|
| 0 | `SabreSwap` | `basic` | 5 | `TrivialLayout` |
| 1 | `SabreSwap` | `decay` | 5 | `SabreLayout`, `VF2Layout`, `TrivialLayout` |

**Calibrations are synthetic.** Nothing here is hardware. **ESP is a model prediction** —
a product of reported per-gate error rates — and never a measured fidelity.

---

## 2. Configurations

| ID | Column | What it is |
|---|---|---|
| (a) | `Qiskit-Sabre-L1` | SABRE default, optimization level 1, Qiskit's own layout |
| (b) | `Qiskit-Sabre` | SABRE level 0, QRoute's placement, heuristic `basic` (the existing fair column) |
| (b-decay) | `Qiskit-Sabre-L0-decay` | SABRE level 0, QRoute's placement, heuristic `decay` |
| (c) | `Qiskit-Sabre-L0-ownlayout` | SABRE level 0, SABRE's own reverse-traversal layout |
| (d) | `A*-noise+comm` | QRoute using the layout from (c) |
| (qroute) | `A*-noise+comm` | QRoute with its own greedy interaction-graph placement |

**(e) LightSABRE was not run as a separate configuration**, because `SabreSwap` is
LightSABRE in Qiskit 2.6.1, so every SABRE column above already is it (plan §1).

**(qroute) is not one of the plan's lettered configurations.** It was added because four
of the six comparison pairs in plan §2.1 are measured against QRoute, so the matrix
cannot be analysed without it. Its settings are identical to the Week 3 benchmark set,
and **all 68 of its rows reproduce `results/week3/benchmark_set.csv` exactly** — same
SWAP count, ESP, depth, two-qubit depth and fallback flag on every pair. No other
configuration or result file was altered.

---

## 3. Coverage and verification

| | |
|---|---|
| Rows | 6 configurations × 68 circuit–device pairs = **408** |
| Errored pairs | **0** |
| Pairs dropped | **0** |
| Non-trivial pairs analysed | **66** (2 of the 68 carry no two-qubit gates) |
| — of which QRoute's A\* search completed | **29** |
| — of which QRoute fell back to greedy | **37** |
| Verification | **388 passed, 20 skipped, 0 failed** |

Every routed output passed `check_physical_circuit`. Unitary equivalence was checked
wherever the circuit sits under the operator-comparison ceiling; the 20 "skipped" rows
are above it, not failures. No configuration came near the plan's 10% stop rule.

**Completed and fallback subsets are reported separately throughout.** A fallback row is
never counted as an A\* result (K-3), and pooling the two reverses the direction of
almost every comparison.

---

## 4. Totals, completed-A\* subset (n = 29)

| Config | Total SWAPs | Median SWAPs | Total 2Q gates | Median depth | Median ESP |
|---|---:|---:|---:|---:|---:|
| (a) SABRE L1 | 178 | 7.0 | 694 | 23.0 | 0.4808 |
| (b) SABRE L0 basic | 239 | 9.0 | 755 | 37.0 | 0.5195 |
| (b-decay) SABRE L0 decay | 233 | 8.0 | 749 | 37.0 | 0.5233 |
| (c) SABRE L0 own layout | 193 | 8.0 | 709 | 38.0 | 0.5201 |
| (d) QRoute, SABRE's layout | 175 | 7.0 | 703 | 37.0 | 0.5611 |
| (qroute) QRoute, own placement | **183** | **6.0** | 711 | 37.0 | **0.5877** |

## 5. Totals, fallback subset (n = 37)

| Config | Total SWAPs | Median SWAPs | Total 2Q gates | Median depth | Median ESP |
|---|---:|---:|---:|---:|---:|
| (a) SABRE L1 | 544 | 13.0 | 1580 | 29.0 | 0.2599 |
| (b) SABRE L0 basic | 826 | 23.0 | 1874 | 47.0 | 0.2212 |
| (b-decay) SABRE L0 decay | 753 | 21.0 | 1801 | 47.0 | 0.2339 |
| (c) SABRE L0 own layout | 607 | 15.0 | 1655 | 41.0 | 0.2713 |
| (d) QRoute, SABRE's layout | 1098 | 28.0 | 2172 | 58.0 | 0.1300 |
| (qroute) QRoute, own placement | 1332 | 34.0 | 2406 | 63.0 | 0.0856 |

Where the search does not finish, QRoute's greedy completion is far worse than any SABRE
configuration. This was already known and is unchanged by this run.

---

## 6. Paired comparisons — SWAP count, completed-A\* subset (n = 29)

Differences are **left minus right**; negative favours the left configuration. Intervals
are cluster bootstrap, 2,000 resamples, resampling whole circuits so both calibration
samples of a circuit move together; seed 20261222.

| Pair | Median | 95% CI | Mean | 95% CI | W/T/L (left) |
|---|---:|---|---:|---|---|
| (qroute) vs (b) | −1.00 | [−3.00, 0.00] | −1.93 | [−3.10, −0.93] | **20 / 9 / 0** |
| (qroute) vs (a) | 0.00 | [−0.50, +0.50] | +0.17 | [−0.50, +0.97] | 9 / 11 / 9 |
| (b) vs (b-decay) | 0.00 | [0.00, 0.00] | +0.21 | [+0.07, +0.37] | 1 / 22 / 6 |
| (b-decay) vs (c) | +1.00 | [0.00, +2.00] | +1.38 | [+0.40, +2.52] | 5 / 9 / 15 |
| (c) vs (a) | 0.00 | [0.00, +1.00] | +0.52 | [+0.17, +0.93] | 0 / 18 / 11 |
| (qroute) vs (d) | 0.00 | [0.00, +1.00] | +0.28 | [−0.93, +1.30] | 6 / 10 / 13 |

### 6.1 What the three-way split shows

Decomposing the gap between the fair column (b) and default-settings SABRE (a), by mean
paired SWAP difference:

| Factor | Mean SWAPs | Share of the (b) → (a) gap |
|---|---:|---:|
| Routing heuristic, `basic` → `decay` | +0.21 | ~10% |
| **Initial layout, QRoute's → SABRE's own** | **+1.38** | **~65%** |
| Qiskit's optimization passes | +0.52 | ~25% |

**The layout is the dominant factor; the heuristic is the smallest of the three.** The
answer to the question the plan was written to settle — "how much of the fair column is
the `basic` heuristic?" — is: about a tenth of it, mean +0.21 SWAPs, 95% CI
[+0.07, +0.37], and the median difference is exactly zero with 22 of 29 pairs tied.

## 7. Other metrics, completed-A\* subset (n = 29)

| Pair | 2Q count median [CI] | W/T/L | Depth median [CI] | W/T/L | ESP median [CI] | W/T/L |
|---|---|---|---|---|---|---|
| (qroute) vs (b) | −1.0 [−2.0, 0.0] | 15/14/0 | −1.0 [−2.0, 0.0] | 15/7/7 | +0.0247 [+0.0113, +0.0538] | 22/7/0 |
| (qroute) vs (a) | 0.0 [0.0, +1.5] | 6/12/11 | **+12.0 [+6.0, +17.0]** | 2/0/27 | +0.0997 [+0.0377, +0.1837] | 22/0/7 |
| (b) vs (b-decay) | 0.0 [0.0, 0.0] | 1/22/6 | 0.0 [0.0, +1.0] | 2/16/11 | 0.0000 [−0.0021, 0.0000] | 4/13/12 |
| (b-decay) vs (c) | +1.0 [0.0, +2.0] | 5/9/15 | 0.0 [−1.5, +2.5] | 10/6/13 | +0.0527 [−0.0092, +0.1592] | 16/0/13 |
| (c) vs (a) | 0.0 [0.0, +1.0] | 0/18/11 | **+8.0 [+5.0, +18.0]** | 0/0/29 | 0.0000 [−0.0131, 0.0000] | 8/8/13 |
| (qroute) vs (d) | 0.0 [0.0, +1.0] | 6/10/13 | 0.0 [−1.0, +4.0] | 10/5/14 | **+0.0645 [+0.0020, +0.1713]** | **20/0/9** |

Two things stand out:

- **Depth is QRoute's weakest metric.** Against default-settings SABRE it is worse on 27
  of 29 pairs, median +12 layers, CI [+6, +17]. Almost all of that is Qiskit's
  optimization passes, not routing: (c) against (a) is worse on **29 of 29** pairs at
  level 0 with the same layout.
- **On ESP, QRoute's own placement beats SABRE's layout** (20 wins, 9 losses, median
  +0.0645, CI excludes zero) even though that layout gives slightly fewer SWAPs. QRoute's
  placement is noise-aware and SABRE's is not, so it trades SWAP count for better
  couplers. ESP is a model prediction, so this is a statement about the error model, not
  about hardware.

## 8. Supplementary comparisons

Not in plan §2.1, computed afterwards, and therefore **not** part of the §7 verdict.
Reported because they bear directly on what the verdict means.

| Pair | SWAP median [CI] | W/T/L | ESP median [CI] | W/T/L |
|---|---|---|---|---|
| (d) vs (b-decay) | −2.00 [−3.50, 0.00] | 20/6/3 | −0.0350 [−0.1693, +0.0314] | 13/0/16 |
| **(d) vs (c)** | **−1.00 [−2.00, 0.00]** | **17/11/1** | +0.0029 [0.0000, +0.0195] | 16/8/5 |
| (d) vs (a) | 0.00 [−1.00, 0.00] | 12/16/1 | +0.0015 [−0.0114, +0.0081] | 15/4/10 |

**(d) against (c) is the cleanest routing comparison in this matrix**: both use SABRE's
reverse-traversal layout, both run without Qiskit's optimization passes, so the layout
confound is removed entirely rather than merely matched. QRoute's search wins 17, ties
11, loses 1.

## 9. Fallback subset, SWAP count (n = 37)

| Pair | Median | 95% CI | W/T/L (left) |
|---|---:|---|---|
| (qroute) vs (b-decay) | +16.00 | [+14.00, +19.00] | 2 / 1 / 34 |
| (qroute) vs (a) | +21.00 | [+16.00, +25.50] | 0 / 0 / 37 |
| (qroute) vs (d) | +5.00 | [0.00, +12.00] | 11 / 1 / 25 |

---

## 10. The §7 success criterion, applied as written

The headline claim is judged against **(b-decay)**, not (b), as the plan requires.

### 10.1 Conditions for the claim to be upheld

| # | Condition | Observed | Result |
|---|---|---|---|
| 1 | QRoute's SWAP count ≤ (b-decay) on ≥80% of pairs, no pair losing by more than 2 | **29/29 = 100%** at least as good; worst loss 0 SWAPs | **PASS** |
| 2 | Median paired SWAP difference ≤ 0, bootstrap 95% CI upper bound ≤ +1 | median −1.00, CI [−3.00, 0.00] | **PASS** |
| 3 | QRoute's advantage against (d) has a 95% interval that includes the (b-decay) point estimate | QRoute vs (d) median 0.00, CI [0.00, +1.00]; (b-decay) point estimate −1.00 → not contained | **FAIL** |

### 10.2 Weakening test

| Test | Observed | Triggered |
|---|---|---|
| More than half of the fair-column advantage is attributable to the `basic` heuristic | QRoute vs (b) median −1.00; vs (b-decay) median −1.00; heuristic accounts for ~10% of the (b) margin by mean difference | **No** |

The headline does not need restating against (b-decay): it holds against both, with the
same median and with QRoute never losing a pair in either comparison.

### 10.3 Failure tests

| Test | Observed | Triggered |
|---|---|---|
| QRoute loses to (b-decay) on more pairs than it wins | wins 18, ties 11, **losses 0** | No |
| QRoute's advantage disappears when handed SABRE's layout in (d) | QRoute vs (d): wins 6, ties 10, **losses 13** | **YES** |

### 10.4 Verdict, and a defect in the criterion

**The criterion as written FAILED**, on condition 3 and on the second failure test.

The plan states the second failure test as "QRoute's advantage disappears when handed
SABRE's layout in (d), **meaning the result was a placement effect rather than a routing
effect**". That inference does not hold here, and the data say close to the opposite:

- QRoute's advantage over SABRE did **not** disappear. Against (b-decay) it wins 18,
  ties 11 and **loses 0** of 29 pairs.
- The test fires because **(d) is better than (qroute)**, not worse — giving QRoute
  SABRE's layout *improves* QRoute. The clause triggers on QRoute losing to (d) without
  distinguishing the two directions, and only one of them indicates a placement artefact.
- When the layout is held at SABRE's own for both routers, QRoute's routing wins 17,
  ties 11, loses 1 (§8). That is evidence the routing advantage is real, which is what
  the failed test was meant to probe.

So the honest statement is: **the pre-registered criterion failed, and it failed because
condition 3 and failure test 2 were mis-specified, not because QRoute's advantage was an
artefact.** The plan is not being edited to fit the result — it is left as written, and
this defect is recorded for a decision. Amending §7 after seeing the numbers would
destroy the point of pre-registering it; any replacement criterion has to be registered
before it is applied to new data.

What the criterion got right: conditions 1 and 2, and the first failure test, all
discriminated as intended, and the weakening test correctly did not fire.

**A corrected criterion, v2, was registered afterwards and is recorded separately in
[`VERDICT_V2.md`](VERDICT_V2.md); the v1 verdict above stands and is not withdrawn.** v2
fixes the direction defect, was written after this result was known, and says so. It
carries less evidential weight than a pre-registered criterion for exactly that reason.

---

## 11. What this result does and does not show

### It shows

1. **The heuristic confound is real but small.** Qiskit's level-0 preset does route with
   `heuristic="basic"` while level 1 uses `"decay"`, so the fair column differed from
   level 1 in three ways and not one. The heuristic accounts for about 10% of that gap
   (mean +0.21 SWAPs, CI [+0.07, +0.37]); the layout accounts for about 65%.
2. **The headline claim survives the correction.** Against (b-decay) — the fair column
   with the heuristic confound removed — QRoute's SWAP count is lower or equal on 29 of
   29 completed pairs, median −1.00, CI [−3.00, 0.00], and it loses no pair.
3. **The routing advantage is not a placement artefact.** With both routers on SABRE's
   own layout, QRoute wins 17 of 29 and loses 1.
4. **QRoute's placement is not its best component.** SABRE's reverse-traversal layout
   gives QRoute fewer SWAPs on 13 pairs against 6. QRoute's placement does better on
   predicted ESP (20 against 9), which is what a noise-aware placement is for.
5. **Against Qiskit as actually used, QRoute does not win on SWAPs** — 9 wins, 11 ties, 9
   losses, median 0.00 — and is clearly worse on depth, 27 losses of 29, median +12
   layers.

### It does not show

1. **Anything about hardware.** Every number here is simulation on a synthetic
   calibration. ESP is a model prediction.
2. **Anything beyond 29 completed pairs.** On the other 37 the A\* search exhausted its
   20,000-node budget and the greedy fallback is far worse than any SABRE configuration.
   The claim is conditional on the search completing, and it completes on 29 of 66.
3. **Optimality.** No configuration here establishes a lower bound.
4. **That QRoute is the better compiler.** It is better on SWAP count under a matched
   layout and worse on depth, and depth matters on hardware.
5. **Statistical independence across 66 pairs.** They are 33 circuits × 2 calibration
   samples. Every interval resamples whole circuits for that reason, and no test treating
   the pairs as 66 independent observations is reported.
6. **Generalisation beyond this topology and these two error maps.**

### Observations from a single circuit

Marked as observations, not results, because n = 1:

- On `qaoa_6` (not in this 66-pair set; from the headline suite) the four SABRE
  configurations gave 9, 8, 6 and 5 SWAPs for (b), (b-decay), (c) and (a). This was the
  early signal that the layout mattered more than the heuristic; the matrix confirms the
  direction on 29 pairs, so the single-circuit figure is no longer load-bearing.

---

## 12. Files

| File | Contents |
|---|---|
| `config_a.csv` … `config_qroute.csv` | One row per circuit–device pair per configuration, 68 each |
| `checkpoint.json` | Per-configuration progress, row counts, error counts, Qiskit version |
| `analysis.json` | Every paired comparison and the criterion evaluation, machine-readable |
| `pass_config_check.txt` | The pass-manager introspection behind §1 |

The run log (`run.log`) is **not** tracked: `.gitignore:38` excludes `*.log`. Re-running
the two commands below regenerates it.

Reproduce with:

```
python scripts/run_sabre_matrix.py --out results/sabre_matrix
python scripts/analyse_sabre_matrix.py --dir results/sabre_matrix
```

---

## ERRATUM, 25 December 2026

Everything above this block, except the pointer under the title, is as published on 23 December 2026.

**Cause.** The scorer counted every gate named `swap` in SABRE's output as one the router had inserted. Some
random circuits contain `swap` gates of their own, so those were charged to SABRE. CANDOR's counts never
included them, so **the error favoured CANDOR**. It affected 13 of the 34 circuits, by 1 to 3 SWAPs each
(`docs/KNOWN_ISSUES.md` K-32, `docs/DECISIONS.md` D-60).

**Who found it.** This project's own audit, on 25 December 2026. No reviewer or outside reader reported it.

**The v1 verdict in section 10 is still FAILED, on one ground instead of two.**

| v1 test | Published | Corrected |
|---|---|---|
| Condition 1 | 29 of 29 at least as good, pass | unchanged |
| Condition 2 | median −1.00 [−3.00, 0.00], pass | median **0.00** [−2.00, 0.00], pass |
| Condition 3 | (b-decay) estimate −1.00 is outside [0.00, +1.00], **fail** | estimate **0.00** is inside, at the very edge, **pass** |
| Weakening test | heuristic explains about 10% of the (b) margin, not triggered | about 14% by the mean, not triggered. The two medians no longer agree: −1.00 and 0.00 |
| Failure test 1 | 18 wins, 0 losses, not triggered | **13 wins, 0 losses**, not triggered |
| Failure test 2 | loses to (d) 6 / 10 / 13, **triggered** | unchanged, **triggered** |

**Other comparisons on finished searches.** Differences between two SABRE configurations do not change,
because both sides carry the same error.

| Pair | Published W / T / L, mean | Corrected W / T / L, mean |
|---|---|---|
| (qroute) vs (b-decay) | 18 / 11 / 0, −1.72 | **13 / 16 / 0, −1.31** |
| (qroute) vs (b) | 20 / 9 / 0, −1.93 | **15 / 14 / 0, −1.52** |
| (qroute) vs (c) | 13 / 9 / 7, −0.34 | **10 / 10 / 9, +0.07** |
| (qroute) vs (a) | 9 / 11 / 9, +0.17 | **6 / 12 / 11, +0.59** |
| (d) vs (c) | 17 / 11 / 1, −0.62 | **10 / 16 / 3, −0.21** |

SABRE's SWAP totals and medians in sections 4, 5 and 9 are too high as well. ESP and depth are not affected.
The CSV files in this directory are not edited. Published and corrected values are in
`results/sabre_swap_correction/corrections.csv`.
