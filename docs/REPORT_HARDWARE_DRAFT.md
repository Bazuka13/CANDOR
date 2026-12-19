# Hardware results: DRAFT section for the report

Status: **draft, not final, not merged**. Branch `week3-experiments`. Every number below is generated
from the files named under each table; none is typed by hand. All fidelities are HARDWARE results
(measured counts from `ibm_fez`) scored against the exact ideal output distribution. Predicted ESP
values are model predictions and are labelled as such. Wording rule for this section: nothing
stronger than the headline paragraph.

## Headline (agreed wording)

On ibm_fez, QRoute's circuits scored higher than SABRE's on two of six circuits (qaoa_8 and rand_7) in both of two repeated runs, under similar two-qubit error conditions. On the other four circuits there was no consistent difference, and two verdicts changed between runs.

(`rand_7` is `rand_7_s1006`.)

> **FLAG FOR THE AUTHOR, wording not yet agreed (19 Dec).** "Under similar two-qubit error conditions"
> is only partly accurate. Both runs were *routed* on identical two-qubit data, but run 2 *executed*
> after `ibm_fez` published a two-qubit recalibration (338 of 352 values changed). On the couplers used,
> most changed by under 8%, but 106-107 rose by 52% and 87-97 fell by 34%
> (`results/hardware/calibration_compare_day1_execution_vs_day2_execution.json`). A possible
> replacement: "...in both of two repeated runs of the same routed circuits, executed under two
> different two-qubit calibrations." The headline above is left as agreed until the author decides.

## What was run

- Device `ibm_fez` (156 qubits). Two runs, one job each: run 1 `dcing41kg2os73eju370` (submitted 2026-12-18 18:14 UTC),
  run 2 `dcj6uue3bgfs73dols90` (submitted 2026-12-19 11:50 UTC).
- Six circuits of 6 to 8 qubits, chosen by rules fixed before any candidate was evaluated (D-33):
  `qaoa_6`, `qaoa_8`, `rand_8`, `rand_6_s1000`, `rand_6_s1005`, `rand_7_s1006`.
- Each circuit routed by QRoute (`A*-noise+comm`) and by SABRE from the **same initial layout**,
  translated to native gates the same way, 4,000 shots each, both routers in the same job.
- On both runs the two routers' circuits used exactly the same physical qubits and couplers; they
  differ in how many two-qubit gates they place there and in what order.
- **Same routed circuits, two calibrations.** At submission the reported two-qubit errors were identical
  for both runs (`results/hardware/calibration_compare_day1_vs_day2.json`), so routing was identical.
  But `ibm_fez` published a two-qubit recalibration between run 2's submission and its execution, so
  run 2 executed under re-measured two-qubit errors
  (`results/hardware/calibration_compare_day2_submit_vs_day2_execution.json`). Run 2 is a repeat of the
  same circuits, not a re-routing on new calibration; this section makes no claim about how routing
  would respond to calibration drift.
- Every executed circuit passed three checks against IBM's own copy of what ran: router identity,
  bit-order mapping, and a noiseless replay reproducing the ideal distribution (F = 1.0).

## Per-circuit results with day-to-day spread

| Group | Circuit | Run 1: QRoute − SABRE [95% CI, shot noise only] | Run 2: QRoute − SABRE [95% CI, shot noise only] | Day-to-day spread (run 2 − run 1) [95% CI, shot noise only] | Range of the two runs |
|---|---|---|---|---|---|
| QRoute higher in both runs | `qaoa_8` | +0.0271 [+0.0154, +0.0389] (QRoute higher) | +0.0555 [+0.0429, +0.0681] (QRoute higher) | +0.0284 [+0.0111, +0.0456] | +0.0271 to +0.0555 |
| QRoute higher in both runs | `rand_7_s1006` | +0.0308 [+0.0152, +0.0463] (QRoute higher) | +0.0855 [+0.0685, +0.1025] (QRoute higher) | +0.0548 [+0.0318, +0.0778] | +0.0308 to +0.0855 |
| Verdict changed between runs | `rand_6_s1000` | +0.0474 [+0.0337, +0.0611] (QRoute higher) | +0.0105 [−0.0026, +0.0236] (no detectable difference) | −0.0369 [−0.0558, −0.0180] | +0.0105 to +0.0474 |
| Verdict changed between runs | `rand_6_s1005` | +0.0081 [−0.0122, +0.0285] (no detectable difference) | +0.0326 [+0.0121, +0.0532] (QRoute higher) | +0.0245 [−0.0044, +0.0534] | +0.0081 to +0.0326 |
| No detectable difference in either run | `qaoa_6` | −0.0032 [−0.0127, +0.0062] (no detectable difference) | +0.0056 [−0.0038, +0.0151] (no detectable difference) | +0.0089 [−0.0045, +0.0222] | −0.0032 to +0.0056 |
| No detectable difference in either run | `rand_8` | −0.0098 [−0.0232, +0.0036] (no detectable difference) | +0.0041 [−0.0101, +0.0183] (no detectable difference) | +0.0139 [−0.0056, +0.0335] | −0.0098 to +0.0041 |

Sources: `results/hardware/dcing41kg2os73eju370_fidelity.csv`, `results/hardware/dcj6uue3bgfs73dols90_fidelity.csv`,
`results/hardware/day1_vs_day2_hardware.csv`. Hellinger fidelity difference, QRoute minus SABRE.
**All intervals cover shot noise only**, within one job; they do not include run-to-run variation.
The "day-to-day spread" column is the change between the two runs; where its interval excludes 0,
the runs differ by more than shot noise explains, so a single run's interval understates the real
uncertainty for that circuit.

Per-router fidelities:

| Circuit | QRoute F, run 1 → run 2 (change) | SABRE F, run 1 → run 2 (change) |
|---|---|---|
| `qaoa_6` | 0.9531 → 0.9550 (+0.0020) | 0.9563 → 0.9494 (−0.0069) |
| `qaoa_8` | 0.9462 → 0.9476 (+0.0014) | 0.9190 → 0.8921 (−0.0269, beyond shot noise) |
| `rand_8` | 0.8857 → 0.8849 (−0.0008) | 0.8955 → 0.8808 (−0.0147, beyond shot noise) |
| `rand_6_s1000` | 0.9155 → 0.9079 (−0.0076) | 0.8682 → 0.8974 (+0.0293, beyond shot noise) |
| `rand_6_s1005` | 0.7057 → 0.6981 (−0.0075) | 0.6975 → 0.6655 (−0.0320, beyond shot noise) |
| `rand_7_s1006` | 0.8708 → 0.8715 (+0.0007) | 0.8400 → 0.7860 (−0.0540, beyond shot noise) |

Counts from the summary rows of `results/hardware/day1_vs_day2_hardware.csv`:
- QRoute higher in both runs: 2 of 6.
  SABRE higher in either run: 0 of 6.
- Same verdict in both runs: 4 of 6.
- Per-router fidelity change within shot noise: QRoute 6 of 6,
  SABRE 1 of 6. This asymmetry is an observation from two
  runs, not an explained effect.

## Does the simulated advantage predict the hardware difference? (hypothesis)

Spearman ρ between the model-predicted ESP advantage (QRoute − SABRE, a model prediction) and the
hardware fidelity difference averaged over both runs: **+0.2571**, bootstrap 95% interval
[−1.0000, +1.0000], exact permutation p = 0.6583
(`results/hardware/prediction_check.csv`). With n = 6 this is a weak test: the interval spans every
possible value. It is reported as a hypothesis for future work, not as evidence either way.

## Limits

- Two runs, six circuits, one device. Not a significance test; the planned 18-pair test (D-33) is
  incomplete, and the two runs share the same two-qubit calibration data.
- Circuits were eligible only if QRoute's A* search completed (D-33): the regime most favourable to
  QRoute. The result says nothing about circuits where A* falls back.
- Shot-noise intervals understate total uncertainty: several fidelities changed between runs by more
  than shot noise explains.
- Hellinger fidelity against the ideal distribution is one figure of merit; ESP is a model quantity
  and is not compared with it directly except in the hypothesis check above.
