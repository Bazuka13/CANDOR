# Hardware results: DRAFT section for the report

Status: **draft, not final, not merged**. Branch `week3-experiments`. Every number below is generated
from the files named under each table; none is typed by hand. All fidelities are HARDWARE results
(measured counts from `ibm_fez`) scored against the exact ideal output distribution. Predicted ESP
values are model predictions and are labelled as such. Wording rule for this section: nothing
stronger than the headline paragraph.

## Headline (agreed wording, 21 December 2026)

Across three runs of six routed circuits on ibm_fez, under two calibrations and different qubit layouts, CANDOR's circuits scored higher than SABRE's on 15 of 18 circuit-run pairs. The qaoa_8 advantage was present in all three runs. On rand_7_s1006, the one large reversal, SABRE scored higher in the third run, and this is not yet explained.

(`rand_7` is `rand_7_s1006`. "Higher" in the headline counts point estimates; which of those
differences are larger than shot noise is given per circuit below.)

> **Superseded wording.** The earlier two-run headline ("...on two of six circuits (qaoa_8 and
> rand_7) in both of two repeated runs, under similar two-qubit error conditions") and the flag
> attached to it are replaced by the paragraph above. The flag's objection stands and is now
> stated directly in "What was run": run 2 was *routed* on run 1's two-qubit data but *executed*
> after a recalibration, so "similar two-qubit error conditions" was only partly accurate.

## What was run

- Device `ibm_fez` (156 qubits). Three runs, one job each:

| Run | Job ID | Submitted (UTC) | Executed (UTC) | Calibration at submission vs execution |
|---|---|---|---|---|
| 1 | `dcing41kg2os73eju370` | 2026-12-18 18:14:39 | 2026-12-18 18:14:42 – 18:15:00 | identical (0 of 352 changed) |
| 2 | `dcj6uue3bgfs73dols90` | 2026-12-19 11:50:16 | 2026-12-19 12:02:24 – 12:02:42 | **338 of 352 two-qubit values changed** |
| 3 | `dckkn6hkg2os73emh2v0` | 2026-12-21 15:53:58 | 2026-12-21 15:54:03 – 15:54:21 | identical (0 of 352 changed) |

Calibration comparisons: `results/hardware/calibration_compare_day1_submit_vs_day1_execution.json`,
`calibration_compare_day2_submit_vs_day2_execution.json`,
`calibration_compare_day3_submit_vs_day3_execution.json`.

- Six circuits of 6 to 8 qubits, chosen by rules fixed before any candidate was evaluated (D-33):
  `qaoa_6`, `qaoa_8`, `rand_8`, `rand_6_s1000`, `rand_6_s1005`, `rand_7_s1006`.
- Each circuit routed by CANDOR (`A*-noise+comm`) and by SABRE from the **same initial layout**,
  translated to native gates the same way, 4,000 shots each, both routers in the same job.
- On all three runs the two routers' circuits used exactly the same physical qubits and couplers as
  each other; they differ in how many two-qubit gates they place there and in what order.
- Every executed circuit passed three checks against IBM's own copy of what ran: router identity,
  bit-order mapping, and a noiseless replay reproducing the ideal distribution (F = 1.0).

### The three runs are not three samples of one condition

| | Run 1 → run 2 | Run 2 → run 3 |
|---|---|---|
| Two-qubit data used for **routing** | identical, so routing identical | **342 of 352 changed**, so routing changed |
| Layout | same | **moved** |
| What the pair can show | repeatability of the same routed circuits | nothing attributable to one cause |

Runs 1 and 2 are a repeat of the **same routed circuits**: the reported two-qubit errors at
submission were identical, so routing was identical
(`results/hardware/calibration_compare_day1_vs_day2.json`). `ibm_fez` published a two-qubit
recalibration between run 2's submission and its execution, so run 2 *executed* under re-measured
two-qubit errors (`calibration_compare_day2_submit_vs_day2_execution.json`). Run 2 is therefore not
a re-routing on new calibration (D-34).

**Run 3 is a new calibration and a new layout, not a repeat.** Against run 2's execution values, 342
of 352 reported CZ errors changed, including all ten couplers run 2's circuits used
(`calibration_compare_day2_execution_vs_day3_execution.json`). Routing responded: eight of the twelve
routings changed in SWAP count or depth, and the greedy placement moved the whole job from around
qubits 103-108 to around 100-124:

| Run | Physical qubits used (union over the six circuits) |
|---|---|
| 1 and 2 | 80, 87, 97, 103, 104, 105, 106, 107, 108, 117, 124, 125, 140 |
| 3 | 100, 101, 102, 103, 116, 120, 121, 122, 123, 124, 136, 140, 141 |

Only qubits 103, 124 and 140 are common. **Run 3 changed the two-qubit calibration and the layout at
the same time, so no run 2 to run 3 difference can be attributed to either one alone** (D-37). Unlike
run 2, run 3 was routed and executed on identical two-qubit data, so within run 3 the routing inputs
and the execution conditions agree.

## Per-circuit results, all three runs

Hellinger fidelity difference, CANDOR minus SABRE, per run. **Every interval covers shot noise only**,
within one job: it excludes run-to-run variation, device drift and layout change. The spread columns
are the change between consecutive runs, also shot noise only.

| Circuit | Run 1 | Run 2 | Run 3 | Range over the three runs | Run 2 − run 1 | Run 3 − run 2 |
|---|---|---|---|---|---|---|
| `qaoa_8` | +0.027125 [+0.015357, +0.038893] | +0.055483 [+0.042869, +0.068097] | +0.013563 [+0.002509, +0.024617] | +0.013563 to +0.055483 | +0.028358 [+0.011108, +0.045608] | −0.041920 [−0.058691, −0.025149] |
| `rand_6_s1000` | +0.047386 [+0.033701, +0.061071] | +0.010499 [−0.002573, +0.023571] | +0.010901 [−0.002800, +0.024602] | +0.010499 to +0.047386 | −0.036887 [−0.055813, −0.017961] | +0.000402 [−0.018535, +0.019339] |
| `rand_6_s1005` | +0.008139 [−0.012188, +0.028466] | +0.032626 [+0.012095, +0.053157] | +0.018821 [−0.000196, +0.037838] | +0.008139 to +0.032626 | +0.024487 [−0.004404, +0.053378] | −0.013805 [−0.041791, +0.014181] |
| `qaoa_6` | −0.003245 [−0.012679, +0.006189] | +0.005634 [−0.003807, +0.015075] | +0.004939 [−0.003059, +0.012937] | −0.003245 to +0.005634 | +0.008879 [−0.004468, +0.022226] | −0.000695 [−0.013068, +0.011678] |
| `rand_8` | −0.009785 [−0.023218, +0.003648] | +0.004125 [−0.010081, +0.018331] | +0.010884 [−0.004241, +0.026009] | −0.009785 to +0.010884 | +0.013910 [−0.005642, +0.033462] | +0.006759 [−0.013992, +0.027510] |
| `rand_7_s1006` | +0.030751 [+0.015237, +0.046265] | +0.085516 [+0.068543, +0.102489] | **−0.170044 [−0.190897, −0.149191]** | −0.170044 to +0.085516 | +0.054765 [+0.031770, +0.077760] | **−0.255560 [−0.282447, −0.228673]** |

Sources: `results/hardware/dcing41kg2os73eju370_fidelity.csv`,
`results/hardware/dcj6uue3bgfs73dols90_fidelity.csv`,
`results/hardware/dckkn6hkg2os73emh2v0_fidelity.csv`,
`results/hardware/day1_vs_day2_hardware.csv`, `results/hardware/day2_vs_day3_hardware.csv`.

Per-router fidelity, run 1 → run 2 → run 3:

| Circuit | CANDOR | SABRE |
|---|---|---|
| `qaoa_6` | 0.953067 → 0.955037 → 0.967223 | 0.956312 → 0.949403 → 0.962284 |
| `qaoa_8` | 0.946163 → 0.947598 → 0.951561 | 0.919038 → 0.892115 → 0.937998 |
| `rand_8` | 0.885700 → 0.884892 → 0.879259 | 0.895485 → 0.880767 → 0.868375 |
| `rand_6_s1000` | 0.915546 → 0.907924 → 0.895464 | 0.868160 → 0.897425 → 0.884563 |
| `rand_6_s1005` | 0.705657 → 0.698147 → 0.775298 | 0.697518 → 0.665521 → 0.756477 |
| `rand_7_s1006` | 0.870781 → 0.871517 → **0.437859** | 0.840030 → 0.786001 → **0.607903** |

### Counts across the three runs

Counted from the three `_fidelity.csv` files:

- CANDOR's point estimate higher: **15 of 18** circuit-run pairs — run 1: 4 of 6, run 2: 6 of 6,
  run 3: 5 of 6. SABRE's higher in the other 3 (`qaoa_6` run 1, `rand_8` run 1, `rand_7_s1006` run 3).
- Shot-noise interval excluding zero in CANDOR's favour: **7 of 18** (`qaoa_8` all three runs,
  `rand_6_s1000` run 1, `rand_7_s1006` runs 1 and 2, `rand_6_s1005` run 2).
- Shot-noise interval excluding zero in SABRE's favour: **1 of 18** (`rand_7_s1006`, run 3).
- The remaining 10 pairs have intervals containing zero: no difference detectable above shot noise.

A point estimate being higher is not a measured difference. Of the 15, eight have intervals that
contain zero even before run-to-run variation is counted.

### `qaoa_8`: the one circuit with a consistent advantage

CANDOR was higher in **all three runs, and every run's interval excluded zero**: +0.027125
[+0.015357, +0.038893], +0.055483 [+0.042869, +0.068097] and +0.013563 [+0.002509, +0.024617]. It is
the only circuit of the six for which this holds. The advantage is not stable in size: run 2 to run 1
is +0.028358 [+0.011108, +0.045608] and run 3 to run 2 is −0.041920 [−0.058691, −0.025149], both
larger than shot noise, so the size varies between runs by more than one run's interval suggests. Run
3 is also the smallest of the three and was measured on a different layout. The direction held across
two calibrations and two layouts; the magnitude did not.

### `rand_7_s1006`: a large reversal that is not explained

CANDOR was higher in runs 1 and 2 (+0.030751 and +0.085516, both intervals excluding zero) and
**lower in run 3** (−0.170044 [−0.190897, −0.149191]). The change between runs 2 and 3 is −0.255560
[−0.282447, −0.228673]. Both routers' absolute fidelity fell: CANDOR 0.871517 → 0.437859 and SABRE
0.786001 → 0.607903.

**The cause is not established.** One possible contributor is coupler **102-103**, whose reported
two-qubit error at run 3's calibration is **0.122049**, about 50 times the median of 0.002461 over
the 348 re-measured values listed in
`results/hardware/calibration_compare_day2_execution_vs_day3_execution.json`. Run 3's layout crosses
it; runs 1 and 2 did not use it at all. But the coupler does not by
itself explain the reversal: on run 3, **CANDOR crosses 102-103 seven times and SABRE eight**
(`results/hardware/dckkn6hkg2os73emh2v0_resources.json`), so the router that touches the bad coupler
*less* is the one that scored *lower*. The model also predicted the opposite direction: predicted ESP
favoured CANDOR (0.354596 against SABRE's 0.309404) while the hardware favoured SABRE (0.437859
against 0.607903).

Because run 3 changed calibration and layout together, the circuit's own change cannot be separated
into a calibration effect and a layout effect either. This is recorded as an open question, with a
case study in `docs/CASE_RAND7_S1006.md`. It is not excluded from the tables: dropping a circuit
after seeing its result would be selection on the outcome (D-38).

### Device note: three couplers report a placeholder-looking error

At run 3's calibration, couplers **32-33, 71-72 and 72-73 each report a two-qubit error of 0.999**,
which looks like a placeholder or a non-operational coupler rather than a measurement. **None of the
six circuits uses any of them** on either router, in any of the three runs. Recorded so that a later
reader does not mistake the values for a fault in the noise model.

## Does the simulated advantage predict the hardware difference? (hypothesis, inconclusive)

Spearman ρ between the model-predicted ESP advantage (CANDOR − SABRE, a model prediction) and the
hardware fidelity difference averaged over the three runs: **ρ = 0.2571**, bootstrap 95% interval
**[−1.0000, +1.0000]**, exact permutation **p = 0.6583**
(`results/hardware/prediction_check.csv`; 2,000 whole-circuit resamples, seed 20261219, 3 dropped as
undefined). Both the predictor and the outcome are averaged over the three runs; runs 1 and 2
contribute the same predicted value because they routed on the same two-qubit data, while run 3
contributes its own.

**With n = 6 circuits this is inconclusive. It is not presented as support for the model.** The
interval spans every value the statistic can take, and the p-value is far from any threshold. It is
reported as a hypothesis for future work.

**`rand_7_s1006` is the one circuit predicted in the wrong direction** (`predicted_sign_matches_hardware`
is false for it and true for the other five): predicted ESP advantage +0.021344 averaged over the
runs, against a hardware difference of −0.017926. See `docs/CASE_RAND7_S1006.md`.

The three-run ρ happens to equal the earlier two-run value (0.2571, p = 0.6583). That is a
coincidence of a discrete statistic, not stability: the rank sum of squared differences is 26 in both
cases, while `rand_7_s1006`'s rank moved from the top of the outcome ordering to the bottom.

## Limits

- Three runs, six circuits, one device, 18 circuit-run pairs. Runs 1 and 2 are the same routed
  circuits, so the three runs are not three independent re-routings; only run 3 re-routed.
- Run 3 changed two things at once, calibration and layout, so differences involving it cannot be
  attributed to either.
- Circuits were eligible only if CANDOR's A* search completed (D-33): the regime most favourable to
  CANDOR. The result says nothing about circuits where A* falls back.
- Shot-noise intervals understate total uncertainty. Several fidelities changed between runs by more
  than shot noise explains, and `rand_7_s1006` changed by an order of magnitude more.
- Hellinger fidelity against the ideal distribution is one figure of merit; ESP is a model quantity
  and is not compared with it directly except in the hypothesis check above, where it predicted
  `rand_7_s1006` in the wrong direction.
- No significance test across circuits is reported. The planned 18-pair sign test (D-33) is not
  applied here because the pairs are not independent: 12 of the 18 come from two runs of the same
  routed circuits.

---

**Added on 27 December 2026.** The ESP values in this document were later checked against density-matrix simulation. ESP is too optimistic, it ranks circuits correctly, and it overstates the gain from error rates in
the routing cost (β). See [`ESP_VALIDATION.md`](ESP_VALIDATION.md). Nothing above was changed.
