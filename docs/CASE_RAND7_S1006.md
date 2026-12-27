# Case study: `rand_7_s1006`, the one large reversal

Status: **draft, not merged.** Branch `week3-experiments`. Every number below comes from a committed
file in `results/hardware/`, named at the point it is used. Fidelities are HARDWARE results from
`ibm_fez`; predicted ESP values are model predictions and are labelled as such.

`rand_7_s1006` is a 7-qubit random two-qubit circuit, one of the six circuits selected for hardware
by the rules fixed in D-33. Across three runs it is the only circuit whose verdict reversed, and the
reversal is large. This file records what is known and what is not.

## 1. What the model predicted

The predictor is the noise-model predicted ESP of CANDOR's routed circuit minus SABRE's, recorded in
`results/hardware/jobs.jsonl` at submission, before any hardware result existed. It is a calibration-based
model prediction (D-31), not an Aer simulation and not a measurement.

| Run | Predicted ESP, CANDOR | Predicted ESP, SABRE | Predicted advantage | Direction predicted |
|---|---|---|---|---|
| 1 | 0.864103 | 0.854683 | +0.009420 | CANDOR |
| 2 | 0.864103 | 0.854683 | +0.009420 | CANDOR |
| 3 | 0.354596 | 0.309404 | +0.045192 | CANDOR |

The model predicted CANDOR ahead in every run, and predicted the **largest** advantage of the three on
run 3 — the run where the hardware reversed. Averaged over the runs the predicted advantage is
+0.021344 against a hardware difference of −0.017926, which is why `rand_7_s1006` is the single
circuit with `predicted_sign_matches_hardware = false` in `results/hardware/prediction_check.csv`.

The model did register that something had changed: it dropped both routers' predicted ESP from about
0.86 to about 0.33 between runs 2 and 3. What it got wrong was the ordering of the two routers in that
new regime.

## 2. What the three runs showed

HARDWARE Hellinger fidelity against the exact ideal distribution, 4,000 shots per pub. Intervals cover
**shot noise only**, within one job.

| Run | CANDOR F | SABRE F | CANDOR − SABRE [95% CI, shot noise only] | Verdict |
|---|---|---|---|---|
| 1 | 0.870781 | 0.840030 | +0.030751 [+0.015237, +0.046265] | CANDOR higher |
| 2 | 0.871517 | 0.786001 | +0.085516 [+0.068543, +0.102489] | CANDOR higher |
| 3 | 0.437859 | 0.607903 | **−0.170044 [−0.190897, −0.149191]** | SABRE higher |

Change between consecutive runs (`results/hardware/day1_vs_day2_hardware.csv`,
`results/hardware/day2_vs_day3_hardware.csv`):

| Quantity | Run 2 − run 1 | Run 3 − run 2 |
|---|---|---|
| CANDOR − SABRE difference | +0.054765 [+0.031770, +0.077760] | **−0.255560 [−0.282447, −0.228673]** |
| CANDOR fidelity | +0.000736 (within shot noise) | **−0.433658 [−0.451991, −0.415325]** |
| SABRE fidelity | −0.054029 (beyond shot noise) | **−0.178098 [−0.198202, −0.157994]** |

Both routers lost fidelity on run 3, but CANDOR lost about 2.4 times as much. Sources:
`dcing41kg2os73eju370_fidelity.csv`, `dcj6uue3bgfs73dols90_fidelity.csv`,
`dckkn6hkg2os73emh2v0_fidelity.csv`.

## 3. The coupler data

Run 3 was routed on a new calibration and landed on a different region of the device (D-37). The
circuit's physical qubits, from the `_resources.json` files:

| Run | Qubits used (both routers, identical) |
|---|---|
| 1 and 2 | 87, 97, 105, 106, 107, 108, 117 |
| 3 | 100, 101, 102, 103, 116, 120, 121 |

The two sets are disjoint. Among run 3's couplers is **102-103**, whose reported two-qubit error at
run 3's calibration is **0.122049** — about 50 times the median of 0.002461 over the 348 re-measured values listed in that file
(`results/hardware/calibration_compare_day2_execution_vs_day3_execution.json`). It was already the
worst coupler in that neighbourhood at run-2 execution, 0.103201, and rose a further +18.3%. Runs 1
and 2 did not touch it.

Reported two-qubit errors at run 3's calibration for the couplers this circuit used:

| Coupler | Reported error, run 3 |
|---|---|
| 102-103 | 0.122049 |
| 101-102 | 0.003296 |
| 100-101 | 0.003079 |
| 101-116 | 0.002029 |
| 120-121 | 0.001697 |
| 116-121 | 0.001596 |

Every coupler but 102-103 is within a factor of about 1.4 of the device median.

## 4. Crossing counts for each router

From `results/hardware/dckkn6hkg2os73emh2v0_resources.json`, run 3, two-qubit gates per coupler:

| Coupler | CANDOR | SABRE |
|---|---|---|
| **102-103** | **7** | **8** |
| 101-102 | 12 | 12 |
| 100-101 | 11 | 13 |
| 101-116 | 11 | 11 |
| 120-121 | 10 | 10 |
| 116-121 | 8 | 8 |
| Total two-qubit gates | 59 | 62 |

For comparison, runs 1 and 2 (identical routings, `dcing41kg2os73eju370_resources.json` and
`dcj6uue3bgfs73dols90_resources.json`): CANDOR 87-97 7, 97-107 12, 105-106 8, 105-117 10, 106-107 11,
107-108 11; SABRE the same except 87-97 8 and 107-108 13.

**CANDOR crosses the bad coupler fewer times than SABRE, places fewer two-qubit gates in total, and
has the shallower circuit (245 against 264 native depth) — and still scored lower.** Any explanation
resting on the number of crossings of 102-103 therefore predicts the wrong router.

## 5. What remains unexplained

The reversal is **not explained**. Coupler 102-103 is a *possible contributor*: it is the one
grossly atypical element of run 3's layout, and both routers' absolute fidelity collapsed on the run
that first used it. But the crossing counts rule it out as a complete explanation, because CANDOR
crosses it less often and scored worse.

What blocks a cleaner answer:

1. **Run 3 changed two things at once.** The two-qubit calibration and the layout both changed between
   runs 2 and 3 (D-37), so the circuit's change cannot be split into a calibration effect and a layout
   effect.
2. **One run in the new regime.** The reversal rests on a single job. Its interval covers shot noise
   only and says nothing about run-to-run variation, which for this circuit was already large between
   runs 1 and 2 (+0.054765 on the difference, beyond shot noise).
3. **Crossing counts are not the whole cost.** Reported per-coupler error is a static number. It does
   not capture gate ordering, idle time on the other qubits, crosstalk, or whether the 0.122049 value
   is itself a stale or partly failed measurement. None of these was measured.
4. **The model's failure is itself unexplained.** The predicted ESP tracked the overall collapse but
   inverted the ordering. Which term of the model is responsible has not been isolated.

This is consistent with `K-15`: predicted ESP and measured Hellinger fidelity are different
quantities and must not be mixed in one claim. This case is the clearest instance so far of the two
disagreeing in direction, not only in size.

## 6. What would settle it, as future work

Not run, and not planned before the 4 January freeze:

- Repeat run 3's exact routed circuits on a later calibration, to separate the one-run effect from the
  regime.
- Route the same circuit onto run 1's layout under run 3's calibration, which would change calibration
  without changing layout.
- Measure the 102-103 coupler directly rather than reading its reported value.

Until then `rand_7_s1006` stays in every table with the reversal stated and the cause open. It is not
excluded: dropping a circuit after seeing its result would be selection on the outcome (D-38).

---

**Added on 27 December 2026.** The ESP values in this document were later checked against density-matrix simulation. ESP is too optimistic, it ranks circuits correctly, and it overstates the gain from error rates in
the routing cost (β). See [`ESP_VALIDATION.md`](ESP_VALIDATION.md). Nothing above was changed.
