# Hardware job log

One entry per IBM Quantum job. These are the only **hardware** results in the project;
everything else is simulation. Machine-readable records, written by `scripts/ibm_test_job.py`
at submission, are in `results/hardware/jobs.jsonl`. Results are added here only after they
are retrieved and matched to their job record.

---

## Job 1: test job

| Field | Value | Source |
|---|---|---|
| **Job ID** | `dcimrksf4m3s73cdnik0` | `jobs.jsonl`; IBM console |
| **Device** | `ibm_fez` (156 qubits) | `jobs.jsonl`; script output |
| **Submitted** | 18 December 2026, 17:30:58 UTC (23:00:58 IST) | `jobs.jsonl` `submitted_utc` |
| **Shots** | 1,000 per circuit | `jobs.jsonl` |
| Calibration timestamp | 18 December 2026, 21:49:37 IST (16:19:37 UTC), about 1 h 11 min before submission | `jobs.jsonl` |
| Status | Completed | IBM console, as seen by the user |
| Usage | 0.04 RUs, open instance | IBM console, as seen by the user |
| Kind | Test job (the plan's "one small test job first") | `jobs.jsonl` |
| Code | commit `f1b5c0f` | `jobs.jsonl` `git_commit` |

**What was submitted:** QAOA-6 routed twice from the **same initial layout**, as two circuits in
one SamplerV2 job, in this order:

| Pub | Router | SWAPs | Native depth | Unitary check | **Predicted** ESP (model) | **Measured on hardware** |
|:---:|---|:---:|:---:|---|:---:|:---:|
| 0 | `A*-noise+comm` | 5 | 101 | passed | 0.9444 *(prediction)* | Hellinger F = 0.9551 *(see below)* |
| 1 | `Qiskit-Sabre` (level 0) | 8 | 135 | passed | 0.9314 *(prediction)* | Hellinger F = 0.9472 *(see below)* |

The two right-hand columns are **different quantities**: predicted ESP is the model's estimate
of the chance a run is error-free; Hellinger fidelity compares a measured output distribution
with the ideal one. Do not subtract one from the other or rank routers by mixing them.

**The predicted ESP is not a result.** It is the product of (1 - reported gate error) over
the routed circuit, computed from `ibm_fez`'s calibration data at submission time
(field `esp_model` in `jobs.jsonl`). It says what the error model expects, nothing about what
happened. **The result is whatever the hardware returns** when the counts are retrieved, and it
goes in the "Measured on hardware" column. The two will differ: the model ignores crosstalk,
readout error, coherent errors and calibration drift. If they disagree, the hardware number
stands and the gap is reported.

### Results (HARDWARE), retrieved 18 December 2026

Retrieved and checked by `scripts/analyse_ibm_job.py`, which submits nothing. Files in
`results/hardware/`:

| File | Contents | Source label |
|---|---|---|
| `dcimrksf4m3s73cdnik0_counts.json` | raw counts per pub, as returned | **HARDWARE** |
| `qaoa_6_ideal.json` | exact noiseless output distribution of QAOA-6, 64 outcomes | IDEAL (computed) |
| `dcimrksf4m3s73cdnik0_fidelity.csv` | Hellinger fidelity per pub, interval, ceiling | **HARDWARE** (ceiling row: COMPUTED) |
| `dcimrksf4m3s73cdnik0_mapping.json` | router identity and bit mapping per pub | checks |

The device executed both circuits at 17:31:11-17:31:12 UTC (execution span in the counts file).

**Which router's circuit ran: both, one per pub.** Identified from IBM's own copy of the executed
circuits (`job.inputs`), not from the submission order alone: pub 0's native gates
(111 rz, 84 sx, 33 cz, 6 measure) match only the recorded `A*-noise+comm` circuit, and pub 1's
(111 rz, 102 sx, 42 cz, 6 measure) match only `Qiskit-Sabre`. Both agree with `pub_order`.

**Bit-order mapping: confirmed, three ways.**

1. Every measurement in each executed circuit reads physical qubit `l2p_final[i]` into classical
   bit i, for all six logical qubits:

   | Classical bit | 0 | 1 | 2 | 3 | 4 | 5 |
   |---|:---:|:---:|:---:|:---:|:---:|:---:|
   | pub 0 (CANDOR) physical qubit | 117 | 104 | 105 | 106 | 124 | 125 |
   | pub 1 (SABRE) physical qubit | 124 | 106 | 105 | 104 | 125 | 117 |

2. Convention: Qiskit little-endian. In a key such as `100101` the **rightmost** character is
   classical bit 0, which holds logical qubit 0. The ideal distribution uses the same convention.
3. End to end: each executed circuit, reduced to its active qubits and simulated **without
   noise**, reproduces the ideal distribution with Hellinger fidelity 1.0. This shows that both
   the hardware keys and the ideal keys mean "logical qubit i in bit i".

As a plain sanity check, the two most frequent hardware outcomes for both pubs, `100101` and
`011010`, are the two most likely ideal outcomes (the complementary Max-Cut pair, 0.1088 each).

**Hellinger fidelity against the ideal distribution: HARDWARE, not simulation.**

| | Hellinger F | 95% interval (shot noise only) |
|---|:---:|:---:|
| `A*-noise+comm` (pub 0) | **0.9551** | 0.9412-0.9690 |
| `Qiskit-Sabre` (pub 1) | **0.9472** | 0.9329-0.9615 |
| Difference, CANDOR minus SABRE | +0.0080 | **-0.0116 to +0.0275** |
| *Perfect device, 1,000 shots (computed, not hardware)* | *0.9815* | *0.9753-0.9861* |

**What this does and does not show.**

- **No detectable difference between the routers.** The interval for the difference includes zero.
  CANDOR's higher point estimate, like its higher predicted ESP, is not supported by this job.
- **The interval covers shot noise only.** It comes from one job, in one calibration window, on
  one circuit. Day-to-day drift and circuit-to-circuit variation are not in it; the real runs
  over 2-3 days are what can measure those.
- **1.0 is not reachable.** With 1,000 shots a noiseless device scores about 0.98 because of
  sampling alone, so 0.955 and 0.947 should be read against 0.98, not 1.0.
- **Hellinger fidelity and predicted ESP measure different things** and are not compared here.

**Interval method.** Observed value plus or minus 1.96 bootstrap standard errors (2,000
multinomial resamples of the counts). The percentile bootstrap was tried first and rejected:
it gave CANDOR [0.9267, 0.9541] around an observed 0.9551, excluding its own point estimate,
because resampling an already-sampled distribution adds shot noise twice and Hellinger
fidelity falls as noise rises. See D-32.

**Purpose and limits.** This job checks that the hardware path works end to end: live backend,
both routers, shared native translation, submission and record-keeping. With one circuit, 1,000
shots and one calibration window, it is not evidence that either router performs better on
hardware. The real runs (4-6 circuits, at least 4,000 shots, repeated over 2-3 days) are still
to be submitted, by 2 January.

## Plan for the remaining runs (NOT SUBMITTED, awaiting approval)

Produced by `scripts/plan_hardware_runs.py` (read-only, cannot submit) on `ibm_fez` calibration
2026-12-18T23:03:06+05:30. Source files: `results/hardware/plan_candidates.csv`,
`results/hardware/plan_summary.json`. Rules: D-33.

**Selection.** 37 candidates, 12 eligible, 6 selected in fixed listed order: `qaoa_6`, `qaoa_8`,
`rand_8`, `rand_6_s1000`, `rand_6_s1005`, `rand_7_s1006`. Exclusions: 19 A\* fallbacks, 4 with
identical routed circuits (zero SWAPs for both routers), 1 too close to uniform (`qft_6`), and
`qft_5` outside 6-10 qubits.

**Protocol.** One job per day on 3 different days, all before 2 January. Each job holds 12 circuits
(6 circuits × both routers, same initial layout) at 4,000 shots. Every circuit is rerouted on that
day's calibration; a circuit whose A\* run falls back that day is skipped and recorded, not replaced.

**Budget.** 144,000 shots in total. Scaled linearly from the test job (3 QPU s, 0.043773 RU for
2,000 shots): 216 QPU s / 3.152 RU; upper estimate 327 QPU s / 4.771 RU. Quota at planning time:
597 of 600 QPU s remaining; the console showed 10.00 RU per cycle. The cycle on record ended
2026-12-18 (UTC) and must be rechecked before the first submission.

**Power.** 18 paired comparisons (circuit × day). A two-sided sign test needs 14 or more pairs in
the same direction for p < 0.05. Days are not independent replicates of circuits, so this is an
upper bound on the evidence, not a guarantee.

**Known bias.** Eligibility requires A\* to complete, the regime most favourable to CANDOR (D-33).

**Predicted ESP is a model prediction, not a hardware result (D-31).**

## Day 1 of the plan: job `dcing41kg2os73eju370` (HARDWARE, submitted with the user's approval)

| Field | Value |
|---|---|
| Backend | `ibm_fez` |
| Submitted (UTC) | 2026-12-18T18:14:39 |
| Calibration timestamp | 2026-12-18T23:03:06+05:30 (same calibration the plan was made on) |
| Shots | 4,000 per pub, 12 pubs (6 circuits × 2 routers), 48,000 in total |
| Skipped circuits | none (no A\* fallback on this calibration) |
| Pub order seed | 20261219 (order recorded in `results/hardware/jobs.jsonl`) |
| Code | `scripts/ibm_day_run.py` at commit `26df926` |
| Status | DONE; ran 18:14:42–18:15:00 UTC |
| Charge | 15 QPU s, 0.245102 RU (plan estimated 72–109 s: linear scaling overestimates) |
| Quota after | 582 of 600 QPU s remaining |

Quota was checked before submission: 597 of 600 QPU s remaining. The usage window rolls (its end moves
to the query time), so no cycle reset was involved. Results not yet retrieved or analysed.

### Day 1 results (HARDWARE, job `dcing41kg2os73eju370`)

Source: `results/hardware/dcing41kg2os73eju370_fidelity.csv`; counts, mapping and ideal
distributions in the same folder. All 12 pubs passed router identity, bit mapping and the
noiseless end-to-end check (F = 1.0). Router identity now uses native gate counts + native depth +
measured qubits: on `rand_8` both routers had identical gate counts (5 SWAPs each), so counts alone
could not tell them apart, and the check refused to proceed until this was fixed.

| Circuit | CANDOR F | SABRE F | Difference (95% CI, shot noise only) | Perfect-device ceiling |
|---|---|---|---|---|
| qaoa_6 | 0.9531 | 0.9563 | −0.0032 [−0.0127, +0.0062] | 0.9954 |
| qaoa_8 | 0.9462 | 0.9190 | +0.0271 [+0.0154, +0.0389] | 0.9818 |
| rand_8 | 0.8857 | 0.8955 | −0.0098 [−0.0232, +0.0036] | 0.9926 |
| rand_6_s1000 | 0.9155 | 0.8682 | +0.0474 [+0.0337, +0.0611] | 0.9985 |
| rand_6_s1005 | 0.7057 | 0.6975 | +0.0081 [−0.0122, +0.0285] | 0.9989 |
| rand_7_s1006 | 0.8708 | 0.8400 | +0.0308 [+0.0152, +0.0463] | 0.9956 |

Hellinger fidelity of HARDWARE counts against the exact ideal distribution, 4,000 shots each.
The intervals cover shot noise within this one job only. They say nothing about day-to-day or
calibration variation. (Corrected 19 Dec: days 2 and 3 were meant to cover that, but the reported
two-qubit errors did not change between day 1 and day 2; see "Calibration between day 1 and day 2".) Day 1 alone is not the planned test
(18 pairs, D-33); no significance claim is made from it.

## Calibration between day 1 and day 2 (checked before day 2 was submitted)

Source: `results/hardware/calibration_compare_day1_vs_day2.json`, from `ibm_fez` backend properties
at the day-1 submission time (2026-12-18T18:14:39Z) and on 19 Dec before submission
(`scripts/compare_calibrations.py`, read-only).

| Reported property | Day 1 | Day 2 | Differs? |
|---|---|---|---|
| Calibration timestamp | 2026-12-18T23:03:06+05:30 | 2026-12-19T16:44:09+05:30 | yes |
| Two-qubit (CZ) gate errors, 352 entries | | | **0 changed** |
| Single-qubit gate errors (sx, x) | | | 298 of 312 changed |
| Readout error / T1 / T2 | | | 152 of 156 / 152 of 156 / 153 of 155 changed |

The CZ error values were not re-measured between the two days. 340 of the 352 entries carry the
same measurement date on both days (346 on day 1 were dated 18 Dec, mostly 19:14-19:23 IST, about
four hours before the day-1 submission). The only 6 entries with a new date belong to three couplers
(32-33, 71-72, 72-73) whose reported error is 1.0 on both days; the value did not change.

**What this means for the report.** The calibration was refreshed but the reported two-qubit errors
didn't change, so day 2 is a repeat under similar conditions, not an independent calibration.
CANDOR routes on the two-qubit errors only, so it produced the same circuits on both days (identical
SWAP counts, depths and predicted ESP in the dry runs). The report must not describe day 2 as a test
of day-to-day calibration drift. What day 2 can show is run-to-run repeatability of the same circuits
on the same device about a day apart, during which single-qubit, readout and coherence properties were
reported to have changed. Day 1 and day 2 results for the same circuit are therefore not independent
replicates of the routing decision; the planned 18-pair count (D-33) overstates the independent
evidence.

## Day 2 of the plan: job `dcj6uue3bgfs73dols90` (HARDWARE; a REPEAT under similar conditions, D-34)

| Field | Value |
|---|---|
| Backend | `ibm_fez` (156 qubits, operational, checked before submission) |
| Submitted (UTC) | 2026-12-19T11:50:16 |
| Calibration timestamp | 2026-12-19T16:44:09+05:30 (refreshed, but two-qubit errors identical to day 1) |
| Circuits | qaoa_6, qaoa_8, rand_8, rand_6_s1000, rand_6_s1005, rand_7_s1006; both routers each |
| Shots | 4,000 per pub, 12 pubs, 48,000 in total |
| Skipped circuits | none |
| Pub order seed | 20261220 (order recorded in `results/hardware/jobs.jsonl`) |
| Code | `scripts/ibm_day_run.py` unchanged, at commit `85c7a9c` |
| Quota before | 582 of 600 QPU s remaining |
| Ran (UTC) | 2026-12-19T12:02:24 – 12:02:42 |
| Charge | 15 QPU s, 0.245102 RU (same as day 1) |
| Quota after | 567 of 600 QPU s remaining |
| Label | **Repeat under similar conditions**: the two-qubit error values were identical on both days (D-34) |

Routing is identical to day 1 because the two-qubit errors did not change. Day 2 therefore tests
whether the hardware gives the same results when the same circuits run again, under single-qubit,
readout and coherence properties that were reported to have changed. It is not a new calibration.

### Day 2 results (HARDWARE, job `dcj6uue3bgfs73dols90`; a REPEAT under similar conditions, D-34)

Ran 2026-12-19 12:02:24-12:02:42 UTC after about 12 minutes in the queue. Charge 15 QPU s, 0.245102 RU
(the same as day 1); 567 of 600 QPU s remain. All 12 pubs passed router identity, bit mapping and the
noiseless end-to-end check (F = 1.0), with the same checks and settings as day 1.
Source: `results/hardware/dcj6uue3bgfs73dols90_fidelity.csv`.

| Circuit | CANDOR F | SABRE F | Difference (95% CI, shot noise only) | Verdict |
|---|---|---|---|---|
| qaoa_6 | 0.9550 | 0.9494 | +0.0056 [−0.0038, +0.0151] | no detectable difference |
| qaoa_8 | 0.9476 | 0.8921 | +0.0555 [+0.0429, +0.0681] | CANDOR higher |
| rand_8 | 0.8849 | 0.8808 | +0.0041 [−0.0101, +0.0183] | no detectable difference |
| rand_6_s1000 | 0.9079 | 0.8974 | +0.0105 [−0.0026, +0.0236] | no detectable difference |
| rand_6_s1005 | 0.6981 | 0.6655 | +0.0326 [+0.0121, +0.0532] | CANDOR higher |
| rand_7_s1006 | 0.8715 | 0.7860 | +0.0855 [+0.0685, +0.1025] | CANDOR higher |

### Day 1 vs day 2 (HARDWARE, same circuits, same reported two-qubit errors)

Source: `results/hardware/day1_vs_day2_hardware.csv` (`scripts/compare_hardware_days.py`). A change is
"within shot noise" when the 95% interval of (day 2 − day 1), SEs combined in quadrature, includes 0.

Generated from the CSV, not typed by hand. **Every interval is shot noise only** (one job per day); none includes run-to-run or calibration variation.

| Circuit | CANDOR F, day 1 → day 2 | SABRE F, day 1 → day 2 | CANDOR − SABRE, day 1 → day 2 | Verdict day 1 → day 2 |
|---|---|---|---|---|
| qaoa_6 | 0.9531 → 0.9550; change +0.0020 [−0.0074, +0.0114], within shot noise | 0.9563 → 0.9494; change −0.0069 [−0.0162, +0.0024], within shot noise | −0.0032 → +0.0056; change +0.0089 [−0.0045, +0.0222] | no detectable difference → no detectable difference |
| qaoa_8 | 0.9462 → 0.9476; change +0.0014 [−0.0093, +0.0122], within shot noise | 0.9190 → 0.8921; change −0.0269 [−0.0403, −0.0136], **beyond shot noise** | +0.0271 → +0.0555; change +0.0284 [+0.0111, +0.0456] | CANDOR higher → CANDOR higher |
| rand_8 | 0.8857 → 0.8849; change −0.0008 [−0.0148, +0.0131], within shot noise | 0.8955 → 0.8808; change −0.0147 [−0.0288, −0.0006], **beyond shot noise** | −0.0098 → +0.0041; change +0.0139 [−0.0056, +0.0335] | no detectable difference → no detectable difference |
| rand_6_s1000 | 0.9155 → 0.9079; change −0.0076 [−0.0200, +0.0048], within shot noise | 0.8682 → 0.8974; change +0.0293 [+0.0148, +0.0437], **beyond shot noise** | +0.0474 → +0.0105; change −0.0369 [−0.0558, −0.0180] | CANDOR higher → no detectable difference |
| rand_6_s1005 | 0.7057 → 0.6981; change −0.0075 [−0.0277, +0.0127], within shot noise | 0.6975 → 0.6655; change −0.0320 [−0.0523, −0.0117], **beyond shot noise** | +0.0081 → +0.0326; change +0.0245 [−0.0044, +0.0534] | no detectable difference → CANDOR higher |
| rand_7_s1006 | 0.8708 → 0.8715; change +0.0007 [−0.0140, +0.0154], within shot noise | 0.8400 → 0.7860; change −0.0540 [−0.0714, −0.0366], **beyond shot noise** | +0.0308 → +0.0855; change +0.0548 [+0.0318, +0.0778] | CANDOR higher → CANDOR higher |

Counts (summary rows of the same CSV):
- Router verdict the same on both days: 4 of 6. CANDOR higher on both days: 2 of 6 (`qaoa_8`,
  `rand_7_s1006`). SABRE higher on either day: 0 of 6.
- Fidelity change within shot noise: CANDOR 6 of 6, SABRE 1 of 6.

**Reading, with limits.** Repeatability is mixed: two circuits keep a clear CANDOR lead, two flip
between "CANDOR higher" and "no detectable difference", and two show no difference on either day.
The day-to-day changes are mostly larger than shot noise, so single-job intervals understate the real
uncertainty, and any per-circuit claim needs the run-to-run spread, not the shot-noise CI.
The asymmetry (CANDOR's fidelities stable, SABRE's moving) is an OBSERVATION from two runs of six
circuits, not an explained effect. The two-qubit errors were identical on both days, so it cannot be
attributed to two-qubit calibration. Nor can it be attributed to different hardware: on both days
the two routers' executed circuits used exactly the same physical qubits and the same couplers for
every circuit (`results/hardware/<job>_resources.json`, `scripts/router_resources.py`; corrected
19 Dec, an earlier draft of this paragraph wrongly said they used partly different qubits). The
routers differ only in how many two-qubit gates they place on those couplers and in what order:
SABRE's circuit has more two-qubit gates on 5 of 6 circuits (equal on `rand_8`) and is deeper on
5 of 6 (shallower on `rand_6_s1005`). One possible explanation is that longer, gate-heavier circuits
are more exposed to the single-qubit, readout and coherence changes between the days, but this is a
hypothesis; two runs of six circuits cannot establish it, and it is not claimed here.

### Prediction check: simulated advantage vs hardware difference (HYPOTHESIS, weak test)

Source: `results/hardware/prediction_check.csv` (`scripts/prediction_check.py`, local files only).

- **Predictor (simulation side):** noise-model predicted ESP of CANDOR's circuit minus SABRE's, as
  recorded at submission time. A model prediction, not a hardware result and not an Aer simulation.
  It is identical on both days because the two-qubit errors were identical.
- **Outcome (hardware):** Hellinger-fidelity difference, CANDOR minus SABRE, averaged over day 1 and
  day 2.
- **Result:** Spearman ρ = +0.2571 over n = 6 circuits; bootstrap 95% interval [−1.0, +1.0]
  (2,000 resamples of whole circuits, seed 20261219, 3 undefined resamples dropped); exact
  permutation p = 0.6583 (two-sided).

n = 6 makes this a weak test: the interval spans every possible value, so the data neither support
nor rule out that the model's predicted advantage tracks the hardware advantage. This is a
hypothesis to test with more circuits, not a finding. Example of the mismatch: `rand_7_s1006` has
the second-smallest predicted ESP advantage (+0.0094) but the largest mean hardware advantage
(+0.0581).

## CORRECTION (19 Dec): day 2 was ROUTED on day-1 two-qubit data but EXECUTED after a two-qubit refresh

Found while running the pre-day-3 calibration check (`scripts/compare_calibrations.py`). Sources:
`results/hardware/calibration_compare_day2_submit_vs_day2_execution.json`,
`results/hardware/calibration_compare_day1_execution_vs_day2_execution.json`,
`results/hardware/calibration_compare_day2_vs_now.json`.

| Moment | UTC | Reported calibration | Two-qubit errors vs day 1 |
|---|---|---|---|
| Day 1 executed | 2026-12-18 18:14:42 | 2026-12-18T23:03:06+05:30 | (reference) |
| Day 2 routed and submitted | 2026-12-19 11:50:16 | 2026-12-19T16:44:09+05:30 | identical (0 of 352 changed) |
| New calibration published | 2026-12-19 11:52:30 | 2026-12-19T17:22:30+05:30 | 338 of 352 changed |
| Day 2 executed | 2026-12-19 12:02:24 | 2026-12-19T17:22:30+05:30 | 338 of 352 changed |

The earlier statement "the two-qubit error values were identical on both days" is true of the data the
routers saw at submission (so routing was identical), and **not** true of the device as it ran: at
execution `ibm_fez` reported freshly measured two-qubit errors (344 of 352 dated 19 Dec). On the
couplers the six circuits actually used, the reported error changed between day-1 execution and day-2
execution by less than 8% on most couplers, but by +52% on 106-107 (0.00184 to 0.00280; used by five of
the six circuits) and by −34% on 87-97 (used by `rand_7_s1006` only).

Corrected label: day 2 is a **repeat of the same routed circuits**, routed on the same two-qubit data as
day 1 and executed after a two-qubit recalibration. It is neither a clean "identical conditions" repeat
nor an independent re-routing on new calibration. Comparisons of day 1 and day 2 hardware results must
be read with that in mind. Statements above that call the two-qubit conditions identical refer to the
routing inputs only.

---

## Day 3 of the plan: job `dckkn6hkg2os73emh2v0` (HARDWARE; a NEW CALIBRATION and a NEW LAYOUT)

| Field | Value |
|---|---|
| Backend | `ibm_fez` (156 qubits, operational, 1 pending job, checked before submission) |
| Submitted (UTC) | 2026-12-21T15:53:58 |
| Ran (UTC) | 2026-12-21T15:54:03 – 15:54:21 |
| Calibration timestamp at submission | 2026-12-21T20:32:36+05:30 |
| Calibration timestamp at execution | 2026-12-21T20:32:36+05:30 (identical) |
| Circuits | qaoa_6, qaoa_8, rand_8, rand_6_s1000, rand_6_s1005, rand_7_s1006; both routers each |
| Shots | 4,000 per pub, 12 pubs, 48,000 in total |
| Skipped circuits | none (no A* routing fell back) |
| Pub order seed | 20261221 (order recorded in `results/hardware/jobs.jsonl`) |
| Code | `scripts/ibm_day_run.py` unchanged, at commit `c794403` |
| Quota before | 33 of 600 QPU s consumed, 567 remaining |
| Charge | 15 QPU s, 0.245051 RU |
| Quota after | 48 of 600 QPU s consumed, 552 remaining |
| Label | **New calibration and new layout**, not a repeat |

### Why day 3 is labelled a new calibration

Unlike day 2 (D-34), day 3 was routed and executed on the **same** two-qubit data: 0 of 352
reported CZ errors changed between submission and execution
(`results/hardware/calibration_compare_day3_submit_vs_day3_execution.json`).

Against day 2's execution values, 342 of 352 changed
(`results/hardware/calibration_compare_day2_execution_vs_day3_execution.json`, and the
start-of-day reading in `calibration_compare_day2_execution_vs_day3_start.json`). All ten
couplers the day-2 circuits used changed, the largest being 117-125 at +103.1%
(0.001552 to 0.003152) and 106-107 at -40.1% (0.002801 to 0.001677). Single-qubit errors
(304 of 312), readout (153 of 156), T1 (147 of 156) and T2 (154 of 155) also changed.

### Routing counts, day 3 against day 2

Day 3 re-routed on the new two-qubit data, so the SWAP counts are not day 2's:

| Circuit | CANDOR day 2 → day 3 | SABRE day 2 → day 3 |
|---|:---:|:---:|
| qaoa_6 | 5 → **4** | 8 → **7** |
| qaoa_8 | 8 → **7** | 14 → **12** |
| rand_8 | 5 → 5 | 5 → **6** |
| rand_6_s1000 | 5 → 5 | 8 → 8 |
| rand_6_s1005 | 7 → **8** | 12 → **13** |
| rand_7_s1006 | 8 → 8 | 9 → 9 |

Eight of the twelve routings changed in SWAP count or depth. This is the first day of the
three on which routing responded to fresh two-qubit calibration.

> **ERRATUM, 25 December 2026.** Two SABRE entries in the table above are too high. The table is left as
> published. The counter had included `swap` gates that were already in the circuit (`KNOWN_ISSUES` K-32).
>
> | Circuit | SABRE as published | SABRE corrected |
> |---|:---:|:---:|
> | rand_6_s1000 | 8 → 8 | **7 → 7** |
> | rand_6_s1005 | 12 → **13** | 10 → **11** |
>
> CANDOR's counts and the other four circuits are correct. "Eight of the twelve routings changed" still
> holds, because the error is the same on both days. **No fidelity, interval or verdict in this log uses a
> SWAP count, so none changes.** The same two circuits carry the error in the `swaps` field of
> `results/hardware/jobs.jsonl` on all three days (day 1: 8 and 12). That file is the submission record and
> is not edited. This project's own audit found the error.

### Layout: day 3 occupies a different region of the device

| Day | Physical qubits used (union over the six circuits) |
|---|---|
| Day 2 | 80, 87, 97, 103, 104, 105, 106, 107, 108, 117, 124, 125, 140 |
| Day 3 | 100, 101, 102, 103, 116, 120, 121, 122, 123, 124, 136, 140, 141 |

Day 3 sits around qubits 100-124; day 2 sat around 103-108 with 117 and 125. Only 103, 124
and 140 are common. The greedy interaction-graph placement chose a different low-noise region
once the calibration changed. **Day 3 therefore differs from day 2 in two ways at once**, new
two-qubit values and a new layout, so a day 2 to day 3 difference cannot be attributed to
either one alone.

### Routing identity within day 3

For every circuit, both routers received the identical initial layout and used the identical
physical qubits and couplers (`results/hardware/dckkn6hkg2os73emh2v0_resources.json`,
`same_qubits_and_couplers_for_every_circuit: true`). All 12 pubs passed the router-identity,
bit-mapping and noiseless end-to-end checks in `scripts/analyse_ibm_job.py`.

### Day 3 results (HARDWARE, job `dckkn6hkg2os73emh2v0`)

Hellinger fidelity against the exact ideal distribution, 4,000 shots. Intervals cover shot
noise only, from one job in one calibration window.

| Circuit | CANDOR F | SABRE F | CANDOR − SABRE (95% CI) | Verdict |
|---|:---:|:---:|:---:|---|
| qaoa_6 | 0.967223 | 0.962284 | +0.004939 [−0.003059, +0.012937] | within shot noise |
| qaoa_8 | 0.951561 | 0.937998 | **+0.013563 [+0.002509, +0.024617]** | CANDOR higher |
| rand_8 | 0.879259 | 0.868375 | +0.010884 [−0.004241, +0.026009] | within shot noise |
| rand_6_s1000 | 0.895464 | 0.884563 | +0.010901 [−0.002800, +0.024602] | within shot noise |
| rand_6_s1005 | 0.775298 | 0.756477 | +0.018821 [−0.000196, +0.037838] | within shot noise |
| rand_7_s1006 | 0.437859 | 0.607903 | **−0.170044 [−0.190897, −0.149191]** | SABRE higher |

CANDOR scored higher on five of six circuits, but only qaoa_8's interval excludes zero.
rand_7_s1006 is a clear loss and is discussed below.

### Note: rand_7_s1006 reversed, and the cause is not established

> **Wording corrected 21 December 2026.** This block first read "rand_7_s1006 is dominated by one bad
> coupler" and said its fidelity "is set by that coupler rather than by routing quality". That
> attributed the reversal to coupler 102-103 alone, which the crossing counts do not support: CANDOR
> crosses it 7 times and SABRE 8, so the router touching it less often is the one that scored lower.
> The coupler is recorded below as a possible contributor, not as the cause. Full treatment in
> `docs/CASE_RAND7_S1006.md`.

Both routings of rand_7_s1006 cross coupler **102-103, whose reported two-qubit error is
0.12205** at the day-3 calibration, about 50 times the median of 0.002461 over the 348 re-measured values listed in
`results/hardware/calibration_compare_day2_execution_vs_day3_execution.json`.
CANDOR crosses it 7 times and SABRE 8. No other circuit in the job touches it; their worst
coupler is about 0.003. That coupler was already bad at day-2 execution (0.103201) and grew a
further +18.3%.

That coupler is the one grossly atypical element of the day-3 layout and is a **possible
contributor** to both routers' collapse (CANDOR 0.871517 to 0.437859, SABRE 0.786001 to 0.607903).
It does not explain the reversal between them: CANDOR crosses it less often, places fewer two-qubit
gates in total (59 against 62) and has the shallower circuit (245 against 264), and still scored
lower. Day 3 also changed calibration and layout together, so the circuit's change cannot be split
between them. **The cause is unexplained.**

Separately, the **model predicted the opposite direction**: the
predicted ESP favoured CANDOR (0.354596 against 0.309404) while the hardware favoured SABRE
(0.437859 against 0.607903). This
is a worked case for `K-15`: predicted ESP and measured Hellinger fidelity are different
quantities and must not be mixed in one claim.

Nothing was changed to avoid the coupler. The circuits, routing code and script settings were
unchanged from days 1 and 2, so the job remains comparable.

### Note: three couplers report a placeholder-looking error

At the day-3 calibration, couplers **32-33, 71-72 and 72-73 each report a two-qubit error of
0.999**, which looks like a placeholder or a non-operational coupler rather than a measurement.
**None of the six circuits uses any of them** on either router. They are recorded here only so
that a later reader does not mistake them for an error in the noise model.

---

**Added on 27 December 2026.** The ESP values in this document were later checked against density-matrix simulation. ESP is too optimistic, it ranks circuits correctly, and it overstates the gain from error rates in
the routing cost (β). See [`ESP_VALIDATION.md`](ESP_VALIDATION.md). Nothing above was changed.

---

## Series 3, job 1 of 3: `dcpn19pfk25c73816kh0` (HARDWARE; counts checked, not scored yet)

Plan: [`HARDWARE_PREREG_V3.md`](HARDWARE_PREREG_V3.md), sections 10 to 20. Approved by the owner on 29 December 2026 for this job only.

| Field | Value | Source |
|---|---|---|
| **Job ID** | `dcpn19pfk25c73816kh0` | `results/hardware_v3/jobs.jsonl` |
| **Device** | `ibm_fez` | `jobs.jsonl`; IBM job record |
| **Submitted** | 29 December 2026, 08:34:47 UTC (14:04:47 IST) | IBM job record |
| **Ran** | 08:34:49 to 08:35:38 UTC | IBM job record |
| **Calibration at submission** | 29 December 2026, 12:55:28 IST | `jobs.jsonl` |
| **Circuits and shots** | 36 pubs, 4,000 shots each: 18 QAOA circuits, each from the greedy and the scored placement | `jobs.jsonl` |
| **Pairs** | 18 of 18 adjacent in the job. The greedy version runs first in 12 | `jobs.jsonl` |
| **Couplers left out** | 32-33, 71-72, 72-73 | `jobs.jsonl` |
| **Quantum time used** | 41 seconds, estimated 45 | IBM job record |
| **Code** | commit `c86b367`, tag `v0.2-results` | `jobs.jsonl` |

**Checks of the counts** (`scripts/hw3_check.py`), all passed:

| Check | Result |
|---|---|
| Counts returned | 36 pubs, 144,000 shots |
| Collapsed outputs | None. The all-zero outcome has at most 0.70% of the shots of a circuit, any single outcome at most 1.50%. The limit is 50% |
| Router identity | 36 of 36 executed circuits match the planned circuit and placement, by gate counts, depth, measured qubits and couplers |
| Bit order | Each bit reads the planned qubit in 36 of 36. The counts agree better with the ideal output in the recorded order than in the reversed one, in 36 of 36 |
| Output without noise | The executed circuit gives the ideal output in 36 of 36 |

**No fidelity has been computed.** The series is analysed after all jobs have run. Until then the decision about the next job cannot depend on a result.

### Interim result of job 1 (HARDWARE; added 29 December 2026, 1 of 3 jobs)

**Scored early, at the owner's request.** The table above was written first, when no fidelity had been computed. **From here on the decision about job 2 is made with the result of job 1 known.** The design, the circuits' selection rule and the analysis stay fixed, and the pre-registered outcome is read after the last job. Script: `scripts/hw3_analyse.py`, unchanged. Files: `results/hardware_v3/interim_after_job_1/`.

| 18 QAOA circuits, `ibm_fez` | Scored placement | Greedy placement | Difference |
|---|---:|---:|---:|
| Hellinger fidelity (primary) | 0.8606 | 0.8167 | **+0.0439 [+0.0305, +0.0574]** |
| Linear score (secondary) | 0.504 | 0.367 | +0.136 [+0.088, +0.185] |
| Added SWAPs | 13.8 | 16.2 | −2.3 |

- The scored placement is ahead on 17 of 18 circuits. For 15 of them the shot-noise interval excludes 0. For none does it exclude 0 the other way.
- **The gain is about four times the predicted one** (+0.0104 in Hellinger fidelity). The greedy routes kept 62% of the predicted signal and the scored routes 78%. The model, which knows only the reported calibration, does not explain this.
- **This is one day and one place on the chip.** All 18 greedy versions sit on the same 16 qubits, and 5 of these qubits are in every one. The scored versions use 37. A fault in the greedy region that the calibration does not show would hit all 18 together. So the interval over circuits is too narrow for a statement about other days (`HARDWARE_PREREG_V3.md`, sections 19 and 21.3).
- For scale: random output would score 0.767 on these circuits and a perfect device with 4,000 shots 0.934.

### Calibration check before job 2 (30 December 2026, 10:40 IST, nothing sent)

| `ibm_fez` | At job 1 (29 Dec, 14:04 IST) | 30 Dec, 10:40 IST |
|---|---|---|
| Calibration record | 29 Dec, 13:27:59 | 30 Dec, 09:28:49 |
| Two-qubit errors | median 0.245% | **the same on all 176 couplers** |
| T1 and T2 | medians 144 µs and 112 µs | the same on all 156 qubits |
| Readout errors | median 1.06% | new on 154 of 156 qubits, median 1.17% |

- **IBM dates almost all of these two-qubit errors to 26 December, about 20:00.** Only the readout has been renewed since then.
- **What this means for job 2.** The scored placement uses the error of every coupler. The greedy placement uses the mean error around a qubit. Neither uses readout errors. (Corrected on 30 December: this line first said that greedy uses no errors at all.) A job on this calibration would run other circuits, but probably in the same places on the chip as job 1. It would be a new day but not a new set of coupler errors.
- **The plan did not foresee this.** Its rule is one job per calendar day, on consecutive days as far as the queue allows (section 22). It says nothing about a day without new two-qubit errors.

### Why did the scored placement win in job 1? (30 December 2026, after the result was known)

**Exploratory, on the 18 circuits of one job.** None of this is the pre-registered analysis. `scripts/hw3_diagnostics.py`, `results/hardware_v3/job_1_diagnostics.json`.

**1. The prediction already contained the shorter circuits.** It was computed on the final routed circuits with their SWAPs (`build_pair` in `scripts/hw3_run.py`). So the 2.3 SWAPs that the scored placement saves do not explain why the measured gain is 4.2 times the predicted one. Something the model does not know is at work.

**2. Circuit length explains little of the gain.**

| Measured gain against the difference in SWAPs | Value |
|---|---:|
| Correlation, Pearson | −0.22, p = 0.37 |
| Correlation, Spearman | −0.21, p = 0.40 |
| Gain per SWAP saved | +0.0023 [−0.0030, +0.0076] |
| Share of the mean gain that this explains | 12% (+0.0053 of +0.0439) |
| **Gain at equal SWAP count (intercept)** | **+0.0386 [+0.0203, +0.0570]** |
| Gain on the 3 circuits with the same number of SWAPs | +0.0513 [−0.0381, +0.1406], all three above 0 |
| Gain on the 9 circuits at most 2 SWAPs apart | +0.0449 [+0.0205, +0.0693] |

The data support "the scored placement runs in a better place on the chip", and not "it only makes shorter circuits". They do not say what makes the place better.

**3. Greedy's place was average by the reported errors, and not a bad one.** 0 is the best, 50 is the middle of the chip:

| Percentile at job 1 | Scored, 35 couplers and 37 qubits | Greedy, 16 couplers and 16 qubits |
|---|---:|---:|
| Couplers by two-qubit error, weighted by the gates run | 21.0 | 32.9 |
| Couplers, each counted once | 27.0 | 47.1 |
| Qubits by the mean error of their couplers | 31.9 | 49.9 |
| Qubits by readout error | 47.4 | 44.8 |
| Mean error of a two-qubit gate that ran | 0.191% | 0.283% |
| Worst coupler used | 0.296% | 2.546% |

**4. The greedy versions fell further below their own prediction.**

| Mean over 18 circuits | Scored | Greedy |
|---|---:|---:|
| Predicted ESP | 0.8495 | 0.7698 |
| Measured Hellinger fidelity | 0.8606 | 0.8167 |
| Predicted Hellinger fidelity, same model with decoherence and readout | 0.9566 | 0.9462 |
| **Measured minus predicted Hellinger fidelity** | **−0.0959 [−0.1095, −0.0823]** | **−0.1295 [−0.1477, −0.1113]** |
| Share of the predicted signal kept (linear score) | 78% | 62% |

ESP and Hellinger fidelity are different scales: random output already scores 0.767 on these circuits in Hellinger fidelity. The difference between them is therefore not a shortfall, and both arms lie above their ESP (+0.0112 and +0.0469).

**Conclusion.** The gain of job 1 comes mostly from where the circuits ran. Part of that was in the calibration, and the larger part was not: the greedy versions lost more than their reported errors explain. That fits a weakness of the greedy place which the calibration does not report, and job 1 alone cannot tell this from a general advantage of the scored placement.

### Correction: greedy placement does use the errors, and it moves (30 December 2026)

The entry above first said that the greedy placement uses no errors at all. That was wrong. The greedy placement takes the best-connected qubit first and **breaks ties by the mean two-qubit error around a qubit** (`candor/placement.py`). Many qubits of the chip are equally well connected, so the errors decide where it starts.

`scripts/hw3_regions.py` placed the 18 circuits of job 1 again on each of the 16 earlier full calibrations from 9 to 25 December (`results/hardware_v3/regions.csv`). Nothing was routed or sent. Of the 14 qubits on which greedy started in job 1:

| Greedy would have used | Calibrations |
|---|---:|
| 12 to 14 of them, so the same place | 6 |
| 2 to 8 of them | 3 |
| **None of them, so another part of the chip** | **7** |

- **What this means.** On one two-qubit calibration greedy uses the same place in every job. After a new one it uses another place about as often as not. So replication on a new two-qubit calibration *can* help to separate "error-aware placement helps" from "greedy landed on a weak place", if greedy then moves. On the unchanged calibration it cannot.
- **What stays open.** Even then only a few places are sampled, on one device. A second device or a placement drawn at random as a third arm would settle it better. Neither is in this study.
- The rule for sending job 2 (V3, section 23) looks at the reported errors of job 1's *old* place. It does not ask whether greedy would move. The rule stays as it was fixed; whether greedy moved is reported next to it.

### For the limitations section (30 December 2026)

- **The overshoot had no rule about its size.** Job 1 came in at 4.2 times its prediction. The plan names the case ("the device gives more than the model promises", V3 section 14) and says nothing about what a gain several times the prediction should mean. None is added afterwards.
- **Greedy and place** as in the correction above.
- **The score behind the scored placement does not look at readout** (V3, section 23.2), although Hellinger fidelity depends on it directly. This is a limit of the scoring function and not only of this run.
- **The two-qubit errors were last measured on 26 December at about 20:27 IST.** Before that, IBM measured them about once a day: 16 updates, 20.7 to 41.8 hours apart, median 24.7. The design of three days counts on that rhythm.

## Experiment 2, job A: `dcqb1j8q40ec73fttt60` (HARDWARE; counts checked, not scored)

Plan: [`HARDWARE_PREREG_V4.md`](HARDWARE_PREREG_V4.md). CANDOR against SABRE from the same placement. Approved by the owner on 30 December 2026, on the condition that the dry run passes. It passed.

| Field | Value |
|---|---|
| **Device** | `ibm_fez` |
| **Submitted** | 30 December 2026, 07:20:45 UTC (12:50:45 IST) |
| **Ran** | 07:20:46 to 07:22:20 UTC |
| **Calibration record** | 30 December, 12:36:32 IST. Two-qubit errors of 26 December, about 20:27 IST |
| **Circuits and shots** | 36 pubs, 4,000 shots each: 18 QAOA circuits, each routed by CANDOR and by SABRE |
| **Couplers left out** | 32-33, 71-72, 72-73 |
| **Quantum time used** | 41 seconds. 130 of 600 used, 470 left |

**The questions of the checklist, answered before sending:**

| # | Answer |
|---:|---|
| 1 | Yes: fewer SWAPs than SABRE on QAOA circuits with RZZ written as CX, RZ, CX |
| 2 | Yes: SABRE, 5 trials, from the same placement |
| 3 | 97% for jobs A, B and C together, 57% for this job alone (`results/hardware_v4/power.json`) |
| 4 | Not needed: both versions start from the same qubits |
| 5 | 18 of 18 pairs, next to each other |
| 6 | Yes: `dcpn19pfk25c73816kh0` |
| 7 | Yes: V4, section 5 |
| 8 | 89 of 600 seconds used, 511 left |

**Checks of the counts** (`scripts/hw4_analyse.py --check`), all passed:

| Check | Result |
|---|---|
| Counts returned | 36 pubs, 144,000 shots |
| Collapsed outputs | None. The all-zero outcome has at most 2.95% of the shots of a circuit, any single outcome at most 4.03%. The limit is 50% |
| Router identity | 36 of 36 executed circuits match the planned circuit and router |
| Bit order | Each bit reads the planned qubit in 36 of 36. The recorded order agrees better with the ideal output than the reversed one in 36 of 36 |
| Output without noise | The ideal output in 36 of 36 |

**No fidelity has been computed.** Plan V4 scores the jobs after job C.

### New two-qubit errors, and greedy moves (30 December 2026, 14:18 IST, nothing sent)

IBM measured the two-qubit errors again at about 13:00 to 14:00 IST, for the first time since 26 December. **171 of 176 couplers have new values** (`results/hardware_v3/standing.csv`). This check was made earlier than the planned one at 20:00, because the plan of experiment 2's job B showed other predictions than job A.

| | Job 1 | 30 Dec, 14:18 |
|---|---:|---:|
| **The test of V3, section 23:** weighted percentile of greedy's old couplers | 32.9 | 35.5, so **not moved** (limit 10 points) |
| The same for the couplers of the scored placement | 21.0 | 41.3 |
| **Greedy's starting qubits if the 18 circuits of job 1 are placed today** | 14 | **16, none of them the same** |
| Starting qubits of the scored placement | 35 | 38, of which 21 are the same |

- **The two answers do not contradict each other.** The test asks whether greedy's *old* place looks different now. It does not. But greedy no longer goes there: with the new errors it starts on qubits 100 to 104, 116, 117, 120 to 126, 136 and 143.
- **So job 2 on this calibration would address the open question of job 1,** whether the gain came from a weak place under the greedy versions. By the letter of section 23 it would be held today. The owner decides (D-106).
- Experiment 2, job A ran at 12:50, on the old errors and in greedy's old place. Job B would run in the new place.

### What greedy placement takes from the calibration, and what this changes for job 1 (30 December 2026)

Checked in the code at the owner's request (`docs/DECISIONS.md`, D-108; `scripts/greedy_calibration_use.py`, `results/hardware_v3/greedy_use.json`).

- **Greedy uses the calibration in a coarse way.** The first qubit goes to the best-connected site with the lowest mean two-qubit error around it. 45 of the 155 usable qubits of `ibm_fez` are equally well connected, so the errors choose where it starts. All later ties are settled by the same mean. With equal errors, all 18 greedy placements of job 1 change. No region of the chip is cut out beforehand.
- **Why all 18 circuits of job 1 landed on the same qubits:** on one calibration the best starting site is the same for every circuit.
- **What experiment 1 compares** is therefore a coarse use of the calibration with a fine-grained one, and not "no calibration" with "calibration".
- **The confound of job 1 gets weaker, and does not disappear.** Greedy's place is chosen anew by every calibration, by the lowest mean error around a site. It is not one fixed weak patch. Within one job, however, all greedy versions still share one place, and a fault there that the calibration does not report would hit all of them. Jobs on different calibrations, in different places, are what can tell the two apart.

## Experiment 1, job 2 of 3: `dcqcoqe0csbc73fi3me0` (HARDWARE)

Approved by the owner on 30 December 2026, against the letter of the rule then in force (`HARDWARE_PREREG_V3.md`, section 24; `DECISIONS.md`, D-107).

**Written after the job was sent and before any count was read:**

| | Greedy placement | Scored placement |
|---|---:|---:|
| Qubits used, job 1 and job 2 | 16 and 15 | 37 and 53 |
| **Used by both jobs (the overlap test of section 24)** | **0** | 22 |
| Mean predicted ESP in job 2 | 0.583 | 0.884 |
| Mean predicted Hellinger fidelity in job 2 | 0.914 | 0.963 |
| Worst coupler used | 11.6% | 0.5% |

- **All 18 circuits qualified.** Passed over: 97 for a small predicted gain, 18 measured in job 1, 12 with the same placement twice.
- **Greedy's new place contains a coupler that IBM reports at 11.6% error,** and 15 of the 18 greedy versions use it. Greedy looks at the *mean* error around a qubit, and that does not keep it away from one bad coupler.
- **What this means for reading job 2.** The predicted gain is about five times that of job 1 (+0.050 against +0.010 in Hellinger fidelity), and one reported coupler carries much of it. A gain here shows that the scored placement avoids a coupler that is known to be bad. It says less about the small everyday differences, and it does not settle whether something unreported made greedy's place of job 1 worse.

**Ran** on 30 December, 09:18:34 to 09:19:20 UTC, 40 QPU-seconds. 170 of 600 used, 430 left. **Checks of the counts** (`scripts/hw3_check.py`), all passed: 36 pubs with 144,000 shots; the all-zero outcome has at most 5.1% of the shots of a circuit, and no single outcome has more; 36 of 36 executed circuits match the planned circuit and placement; the bit order is right in 36 of 36. **Not scored.**

## Experiment 2, job B: `dcqcrinqvvas73apqteg` (HARDWARE; counts checked, not scored)

Approved by the owner on 30 December 2026. Sent at 14:54:26 IST, ran 09:24:27 to 09:25:42 UTC, 41 QPU-seconds. 211 of 600 used, 389 left. `ibm_fez`, calibration record of 30 December, 14:21:29 IST, two-qubit errors of about 13:30 the same day. 18 pairs, 36 pubs, 4,000 shots each.

**Checks** (`scripts/hw4_analyse.py --check`):

| Check | Result |
|---|---|
| Collapsed outputs | None. The all-zero outcome has at most 1.03% of the shots, any single outcome at most 2.35% |
| Router identity, measured qubits, output without noise | Right in 36 of 36 |
| Counts agree better in the recorded bit order than in the reversed one | 35 of 36. **Pub 17 does not** |

- **Pub 17 is lost to noise and not read in the wrong order.** It is `qaoa_10_random-p0.75_s7042` by CANDOR, with 161 two-qubit gates, 11 of them on coupler 100-101 with a reported error of 11.6%. Its partner from SABRE, pub 16, has 242 gates, 17 on that coupler. In both, the two orders agree with the ideal output equally badly, within 0.4 standard errors. In the other 34 the recorded order
  is ahead by 7 standard errors or more. The measurement map is right in both circuits. **The pair stays in the analysis,** as the plan demands.
- **Job B ran in another place than job A:** the starting qubits of the two jobs share 0 of 13. In 4 of its 18 pairs both versions use the coupler with 11.6%. CANDOR's routing cost sees coupler errors and SABRE's does not, so on these pairs the difference can come from avoiding that coupler as well as from fewer gates. Section 6 of the plan is there to look for this.

**No fidelity has been computed.**

## Overlap test for experiment 1, job 3 (30 December 2026, about 21:00 IST; nothing sent)

Rule: `HARDWARE_PREREG_V3.md`, section 24. The 18 circuits of job 2 were placed again on the calibration record of 30 December, 19:55 IST, and their starting qubits compared with those of job 2. The circuits of job 3 are chosen only when it is planned, so this is an estimate, and the count is repeated for the real circuits before sending.

| | Greedy placement | Scored placement |
|---|---:|---:|
| Starting qubits now | 15 | 53 |
| **Shared with job 2** | **15** | 53 |

**A job sent now would run in the same place as job 2.** It would add circuits and no new place. The rule leaves the decision to the owner.

## Experiment 2, job C: `dcqjcj8q40ec73fu9ajg` (HARDWARE; counts checked)

Approved by the owner on 30 December 2026. Sent at 22:20:21 IST, ran 16:50:22 to 16:51:09 UTC, 41 QPU-seconds. 252 of 600 used, 348 left. `ibm_fez`, calibration record of 30 December, 21:53:50 IST. 18 pairs, 36 pubs, 4,000 shots each.

**Checks** (`scripts/hw4_analyse.py --check`), all passed: the all-zero outcome has at most 2.6% of the shots of a circuit, any single outcome at most 3.2%; router identity, measured qubits and output without noise are right in 36 of 36; the bit order is right in 36 of 36.

- **Job C ran in the same place as job B:** all 14 starting qubits are shared. Job A shares none with either. So the three jobs sample two places on the chip and not three.
- In 2 of its 18 pairs both versions use a coupler with a reported error above 5%.

## Experiment 2, unselected circuits (job U): `dcqjec8q40ec73fu9d1g` (HARDWARE; counts checked)

Approved by the owner on 30 December 2026. Sent at 22:24:09 IST, finished 16:59:13 UTC, 28 QPU-seconds. 280 of 600 used, 320 left. Calibration record of 30 December, 21:53:50 IST. 12 pairs, 24 pubs, 4,000 shots each.

**Checks,** all passed: the all-zero outcome has at most 1.5% of the shots of a circuit, any single outcome at most 8.7%; router identity, measured qubits and output without noise are right in 24 of 24; the bit order is right in 24 of 24.

The counts of all four jobs were committed before any fidelity of this experiment was computed.

## Result of experiment 2: CANDOR against SABRE from the same placement (HARDWARE, 30 December 2026)

Analysis: `scripts/hw4_analyse.py`, written and committed before job A was sent and not changed since. Files: `results/hardware_v4/summary.json`, `pairs.csv`, and `robustness.json` for the checks made afterwards (`scripts/hw4_robustness.py`).

**Outcome by section 5 of the plan: CANDOR's routes score higher. Reading: row 3, as predicted. Section 6: gate count is enough.**

| CANDOR minus SABRE, Hellinger fidelity (HARDWARE) | Circuits | Difference | Predicted |
|---|---:|---:|---:|
| **Main comparison, jobs A, B and C** | 54 | **+0.0126 [+0.0068, +0.0183]** | +0.0118 |
| Job A alone | 18 | +0.0058 [−0.0064, +0.0180] | |
| Jobs B and C, another place on the chip | 36 | +0.0160 [+0.0097, +0.0223] | |
| Unselected circuits, on their own | 12 | −0.0142 [−0.0480, +0.0196] | −0.0108 |
| of these, QAOA | 6 | +0.0171 [−0.0007, +0.0348] | |
| of these, random circuits | 6 | −0.0455 [−0.1084, +0.0174] | |

- **The routing result shows on the device.** From the same placement CANDOR adds 9.09 fewer SWAPs per circuit, which is 27.3 fewer two-qubit gates. Its measured Hellinger fidelity is higher on 38 of 54 circuits, 0.8744 against 0.8618 on average. By the plan this reads as "real, and as predicted".
- **The number of gates is enough to explain it.** In all 54 pairs both routers used exactly the same couplers, only a different number of times, so the choice of couplers plays no part. The difference grows by 0.00038 with every gate saved [0.00006, 0.00070]. At equal gate count +0.0023 is left [−0.0081, +0.0126], which cannot be told from zero.
- **It does not hang on a few circuits.** Without the six pairs that use a coupler with a reported error above 5% it is +0.0122 [+0.0060, +0.0184], and without the five largest gains +0.0080 [+0.0036, +0.0124]. **These two checks are post-hoc:** they were added after the result was known.
- **Limits.** This run is one device and one day, and only two places on the chip: jobs B and C share all their starting qubits. Job A alone does not show a difference. The interval covers the scatter between circuits and not that between places. The gain is small.
- **The unselected circuits decide nothing,** as the plan said beforehand: 12 circuits give 8% power. To see the predicted difference of −0.0108 with the scatter that was measured, 95 circuits would give an even chance (222 QPU-seconds), and 191 circuits a chance of 80% (446 seconds). After the repeat with 20 trials about 197 seconds of the quota are left. The set is therefore not extended. This is a limit of the quota and not a choice to stop looking. Their mean is negative, as predicted, and comes from the random circuits. That fits the simulation, in which CANDOR has no lead on random circuits.
- **It does not test calibration data in the routing,** SABRE's own placement, or a whole compiler. SABRE ran with 5 trials, fewer than Qiskit's default of 20.
- **Noise:** both routers lost more signal than the model says, by a factor of 1.33 (CANDOR) and 1.30 (SABRE). The ratio is 1.02 [0.97, 1.08], so the model is too optimistic for both alike.
- **Correction to the entry on job B:** it said that the difference could also come from avoiding the coupler with 11.6% error. It cannot, because both routers use the same couplers in every main pair.

## Result of experiment 1 on two jobs: greedy against scored placement (HARDWARE, 31 December 2026)

Analysis: `scripts/hw3_analyse.py`, committed on 28 December before job 1 was sent and not changed since. Files: `results/hardware_v3/summary.json`, `pairs.csv`, `pubs.csv`. The split and the comparison by place were made afterwards: `scripts/hw3_split.py`, `results/hardware_v3/split.json`.

Job 3 did not run and is blocked: greedy would start on the same 15 qubits as in job 2 (V3, section 24). The plan says that the analysis is then the same on the jobs that ran. All checks passed for the 72 circuits: version, measured qubits, bit order and output without noise.

**Outcome by the plan: the scored placement helps. Against the model: above the fair reference.**

| Scored minus greedy placement, Hellinger fidelity (HARDWARE) | Circuits | Difference | Predicted | Scored is higher on |
|---|---:|---:|---:|---:|
| **Both jobs, as planned** | 36 | **+0.0501 [+0.0328, +0.0675]** | +0.0300 | 31 |
| Job 1 | 18 | +0.0439 [+0.0305, +0.0574] | +0.0104 | 17 |
| Job 2 | 18 | +0.0563 [+0.0226, +0.0900] | +0.0496 | 14 |
| Job 2, greedy uses the coupler with 11.6% error | 15 | +0.0716 [+0.0363, +0.1069] | +0.0582 | 14 |
| Job 2, greedy does not use it | 3 | −0.0200 [−0.0472, +0.0072] | +0.0067 | 0 |
| Both jobs without the circuits on that coupler | 21 | +0.0348 [+0.0193, +0.0503] | +0.0099 | 17 |

- **The scored placement helps, by the rule of the plan.** The whole interval is above 0. The gain is larger than the model predicts.
- **Job 2 is mostly about one coupler.** In 15 of its 18 circuits the greedy placement uses coupler 102-103, with a reported error of 11.6% against a median of 0.245% on the device. A win there shows that one coupler, already known to be bad, was avoided. It does not show better placement in general.
- **Without that coupler the scored placement lost every time.** In the three circuits of job 2 that do not use it, the difference is −0.0200 [−0.0472, +0.0072], and scored was higher on 0 of 3. Three circuits settle nothing. It points the same way as the unselected circuits of experiment 2: outside the most favourable cases no gain shows. The two sets test different things, though, placement here and routing there.
- **Job 1 needs another explanation.** Only 12% of its gain comes from fewer SWAPs. No coupler was reported as very bad either: in 17 of the 18 circuits the worst one that greedy used had an error of at most 0.80%, and without the one circuit above that the gain is +0.0450 [+0.0308, +0.0592].
- **The most plausible reading of job 1: the greedy place was much noisier that day than reported.** Its circuits lost 1.94 times as much signal as the model says, on a logarithmic scale [1.78, 2.12]. A day later job A of the routing experiment ran in the same place, with the same reported two-qubit errors. 97% of the gates of job 1 were on couplers that job A used too. There the factor was 1.30 [1.19, 1.41]. The ratio is 1.50 [1.37, 1.65], and it is similar for circuits of similar size. Had the greedy circuits of job 1 lost as little as job A, the gain in the linear score would be −0.0111 instead of +0.1365. The scored circuits of job 1 also lost more than the model says, by a factor of 1.57 [1.48, 1.67], so the whole
  chip was probably worse that day, and greedy's place more than the rest. The reported errors did not show this, so part of the gain is luck.
- **Together: both gains come from avoiding one poor place, known in job 2 and not reported in job 1.** They do not show that the scored placement is broadly better. Which couplers were at fault in job 1, and why, the data cannot tell.
- **Limits.** The circuits were chosen for a predicted gain: 183 candidates were passed over because the prediction was too small and 36 because both placements were the same. The result says nothing about the average circuit. It is one device and two days, and greedy used one place on each day. The interval covers the scatter between circuits and not that between places. With two of three planned jobs the power is lower than planned.
- **Weak outputs:** 12 of the 72 outputs score no better than random output would, 10 of them from the greedy placement. In those pairs the size of the difference is not reliable.
- **What was planned and what was not.** The first three rows are the analysis of the plan. The split by the coupler and the reading of job 1 were made after the results were known.

## Experiment 2 with SABRE at 20 trials: counts of jobs A and B (HARDWARE, 31 December 2026; not scored)

| Job | ID | Finished (IST) | QPU s | Largest all-zero share | Version, measured qubits, output without noise |
|---|---|---|---:|---:|---|
| A | `dcqv5v0q40ec73fuvoq0` | 12:07 | 41 | 2.17% | Right in 36 of 36 |
| B | `dcqvi8nqvvas73aqq98g` | 12:12 | 41 | 1.00% | Right in 36 of 36 |

**Bit order.** In job A the counts agree better with the recorded order than with the reversed one in 36 of 36 circuits, in job B in 34 of 36. The two exceptions are both versions of `qaoa_10_random-p0.75_s7042`. **This is not a fault:** the exact output of that circuit looks almost the same when it is read backwards (0.874 of the linear score is kept, at most 0.300 for the other 17 circuits of the job), so the comparison cannot decide there. The check of the
plan, that each bit reads the planned qubit, passes in 36 of 36.

**Correction to the entry on the first job B (30 December).** It named coupler 100-101 as the one with 11.6% error. It is 102-103, which CANDOR's version of that circuit uses 7 times and SABRE's 21 times. It also said that the circuit is lost to noise and that this is why the two orders agree equally well. The real reason is the one above.

## Result of experiment 2 with SABRE at 20 trials (HARDWARE, 31 December 2026)

Job C, `dcqvkhnqvvas73aqqet0`, finished at 12:17 IST with 41 QPU-seconds. All checks passed: at most 2.57% of the shots read all zeros, and version, measured qubits, bit order and output without noise are right in 36 of 36. 403 of 600 seconds used, 197 left. The counts of all three jobs were committed before any score was computed.

Analysis: `scripts/hw4_analyse.py`, unchanged since before the first run, and `scripts/hw4_both_trials.py`, committed before the scoring. Files in `results/hardware_v4/trials_20/`. **Outcome by section 5 of the plan: CANDOR's routes score higher. Reading: row 3, as predicted. Section 6: not separated.**

**The same comparison with SABRE at 20 trials (HARDWARE, 31 December 2026).** The baseline is now at Qiskit's default. The circuits, placements, pairs and shots are those of the first run, and CANDOR's circuits were sent again unchanged. The plan was committed before the first job. The result with 5 trials stands beside it, and nothing is pooled.

| CANDOR minus SABRE, Hellinger fidelity (HARDWARE) | Circuits | Difference | Predicted | Higher on |
|---|---:|---:|---:|---:|
| SABRE with 5 trials, 30 December | 54 | +0.0126 [+0.0068, +0.0183] | +0.0118 | 38 |
| **SABRE with 20 trials, 31 December** | 54 | **+0.0106 [+0.0020, +0.0192]** | +0.0106 | 41 |
| 20 trials: SABRE's circuit changed | 15 | +0.0127 [+0.0018, +0.0237] | +0.0160 | 13 |
| 20 trials: SABRE's circuit unchanged, **a repeat measurement** | 39 | +0.0097 [−0.0017, +0.0211] | +0.0086 | 28 |
| 20 trials: job A | 18 | −0.0029 [−0.0272, +0.0214] | | |
| 20 trials: jobs B and C, another place on the chip | 36 | +0.0173 [+0.0125, +0.0221] | | |

- **The result holds at the default.** By the plan it reads as "real, and as predicted" again. CANDOR adds 8.56 fewer SWAPs than SABRE with 20 trials.
- **On most circuits the additional trials change nothing.** In 39 of 54 pairs SABRE finds the same circuit as with 5. These pairs repeat the first measurement: the difference moved by −0.0001 [−0.0088, +0.0086] from one day to the next. Where SABRE's circuit changed, the gain went down by 0.0070, and the interval of this change contains 0 [−0.0197, +0.0057]. The two runs were on different days, so this is not only the effect of the trials.
- **The interval is wider than in the first run,** mostly because of job A. Its place on the chip had become much worse overnight (below). Job A shows no difference in either run.
- **It is less robust than the first run.** Without the five largest gains it is +0.0048 [−0.0017, +0.0113], which contains 0. Without the six pairs on a coupler with a reported error above 5% it is +0.0097 [+0.0001, +0.0193]. The slope against the number of gates cannot be told from zero in this run. The two checks are post-hoc, and the same as for the first run.

### The place of job A got worse and the calibration did not show it (post-hoc)

`scripts/hw4_place.py`, `results/hardware_v4/trials_20/place.json`.

- **The clearest case: identical circuits on two days.** CANDOR's 18 circuits of job A ran on 30 December and again, unchanged and on the same qubits, on 31 December. Their mean Hellinger fidelity fell from 0.871 to 0.746. The calibration showed nothing: from it the model expected a slightly better result on the second day. The circuits lost 1.35 times as much signal as the model says on the first day [1.23, 1.49], on a logarithmic scale, and 3.39 times on the second [2.81, 4.05]. Jobs B and C ran in another place within ten minutes of it, and there the factor did not rise (1.25 and 1.18, 1.39 and 1.12).
- **Most of the loss is at one qubit.** Of the correlations between bits that end on qubit 1, 71% of the ideal size was left on the first day and nothing on the second. On its neighbour, qubit 0, it went from 66% to 22%. On the day of the failure IBM reported a readout error of 2.3% for qubit 1 and almost the same errors for its two couplers as before. The day before, when the qubit still worked, it had reported a readout error of 11.9%.

## The repeat at 20 trials looked at more closely (HARDWARE, 31 December 2026, post-hoc)

Asked by the owner after the result was known. `scripts/hw4_distribution.py` and `scripts/hw4_place.py`, files `distribution.json`, `distribution.png` and `place.json` in `results/hardware_v4/trials_20/`. The earlier sections of this log stay as they were written.

### How broad the gain is, and whether the saved gates explain it

- **The gain is broad across circuits, but not across places** (post-hoc). CANDOR scores higher on 41 circuits and lower on 13, with no ties. The median difference is +0.0110 [+0.0057, +0.0148], close to the mean. Of the 54 differences, 20 are above 0 by more than the shot noise and 5 below, all 5 in job A. 33 circuits favour CANDOR in both runs. By place it looks different: CANDOR is higher on 33 of 36 circuits in jobs B and C, and on 8 of 18 in job A.
- **The mean is less robust than in the first run, the median is not.** Without the five largest gains the mean is +0.0048 [−0.0017, +0.0113], which contains 0. This check removes one end only and lowers any mean. Without the five largest gains and the five largest losses it is +0.0103. Both extremes, +0.1590 and −0.0990, are in job A. Without the six pairs on a coupler with a reported error above 5% it is +0.0097 [+0.0001, +0.0193]. These checks are post-hoc.
- **At 20 trials the data do not show that the saved gates explain the gain.** CANDOR's routes have 25.7 fewer two-qubit gates, and both routers again used the same couplers in all 54 pairs. But neither part of the planned regression is clear of zero: 0.00049 per gate saved [−0.00003, 0.00100], and −0.0020 at equal gate count [−0.0177, +0.0137]. The reasons below are post-hoc.
  - **Too little variation in the gate counts is not the reason.** Where SABRE's circuit stayed the same, CANDOR's still differs from it, so the differences in gate count vary almost as much as before (standard deviation 16.4 against 17.3). What grew is the scatter around the line, from 0.020 to 0.031, most of it in job A (0.046). It cut the chance to see the slope that the model predicts from 99% to 55%.
  - **The 15 changed pairs alone show no slope.** CANDOR saves 34.4 gates there, and the slope is −0.00010 per gate saved [−0.00068, 0.00048]. The chance to see the predicted slope was 63%.
  - **Scatter is not the whole reason.** In jobs B and C it is small (0.014), and the chance was 99%. The gain is there, but it does not grow with the number of saved gates: 0.00014 per gate [−0.00015, 0.00043], where the model predicts 0.00063. At equal gate count +0.0136 [+0.0046, +0.0225] would be left. That is an extrapolation, since no pair in these jobs has equal gate counts. In the first run the slope in jobs B and C, 0.00032 [−0.00003, 0.00067], is also below the predicted 0.00077.
  - **So at Qiskit's default the gain is measured and its cause is not established.** This is a real limit of the stronger run. The design excludes the starting placement and the choice of couplers. It does not separate the number of gates from their order, the duration of the circuit, how often each coupler is used, and the qubit on which each bit is read.

### Every circuit

CANDOR minus SABRE, Hellinger fidelity, sorted by the run with 20 trials. The interval is shot noise only.

| Circuit | Job | 5 trials | 20 trials | Gates, CANDOR minus SABRE | SABRE's circuit |
|---|---|---:|---:|---:|---|
| `qaoa_8_random-p0.25_s7145` | A | −0.0001 | −0.0990 [−0.1188, −0.0792] | −6 | same |
| `qaoa_8_random-p0.5_s7044` | A | +0.0057 | −0.0351 [−0.0533, −0.0169] | −15 | same |
| `qaoa_9_random-p0.25_s7105` | A | −0.0162 | −0.0349 [−0.0563, −0.0135] | −9 | same |
| `qaoa_10_random-p0.5_s7042` | A | −0.0075 | −0.0261 [−0.0479, −0.0043] | −21 | changed |
| `qaoa_10_random-p0.75_s7040` | A | −0.0011 | −0.0244 [−0.0462, −0.0026] | −66 | changed |
| `qaoa_10_random-p0.25_s7094` | A | +0.0461 | −0.0175 [−0.0383, +0.0033] | −33 | same |
| `qaoa_8_random-p0.5_s7043` | A | +0.0116 | −0.0161 [−0.0352, +0.0030] | −27 | same |
| `qaoa_8_random-p0.5_s7045` | B | −0.0014 | −0.0114 [−0.0231, +0.0004] | −12 | same |
| `qaoa_10_random-p0.5_s7041` | A | +0.0003 | −0.0096 [−0.0268, +0.0077] | −24 | same |
| `qaoa_8_random-p0.25_s7142` | A | +0.0065 | −0.0090 [−0.0286, +0.0107] | −12 | same |
| `qaoa_9_random-p0.25_s7108` | A | −0.0218 | −0.0081 [−0.0271, +0.0108] | 0 | same |
| `qaoa_8_random-p0.5_s7048` | C | −0.0069 | −0.0038 [−0.0176, +0.0101] | −24 | same |
| `qaoa_9_random-p0.5_s7047` | C | −0.0036 | −0.0014 [−0.0193, +0.0165] | −18 | same |
| `qaoa_8_random-p0.75_s7050` | B | −0.0051 | +0.0003 [−0.0126, +0.0132] | −42 | same |
| `qaoa_9_random-p0.75_s7043` | A | −0.0154 | +0.0009 [−0.0204, +0.0221] | −36 | same |
| `qaoa_9_random-p0.5_s7046` | C | +0.0050 | +0.0019 [−0.0120, +0.0158] | −18 | same |
| `qaoa_9_random-p0.75_s7045` | B | +0.0177 | +0.0048 [−0.0120, +0.0216] | −30 | same |
| `qaoa_10_random-p0.75_s7043` | B | +0.0279 | +0.0049 [−0.0167, +0.0266] | −54 | changed |
| `qaoa_9_random-p0.5_s7041` | A | −0.0122 | +0.0057 [−0.0151, +0.0264] | −15 | same |
| `qaoa_9_random-p0.25_s7113` | C | +0.0130 | +0.0057 [−0.0087, +0.0201] | −12 | same |
| `qaoa_8_random-p0.75_s7046` | A | −0.0002 | +0.0073 [−0.0114, +0.0259] | −27 | same |
| `qaoa_10_random-p0.25_s7093` | A | −0.0042 | +0.0074 [−0.0136, +0.0284] | −15 | changed |
| `qaoa_9_random-p0.75_s7042` | A | +0.0157 | +0.0076 [−0.0140, +0.0293] | −24 | changed |
| `qaoa_8_random-p0.75_s7051` | C | +0.0154 | +0.0081 [−0.0036, +0.0198] | −24 | same |
| `qaoa_10_random-p0.75_s7041` | A | +0.0087 | +0.0093 [−0.0127, +0.0313] | −36 | changed |
| `qaoa_9_random-p0.25_s7112` | B | +0.0022 | +0.0102 [−0.0020, +0.0224] | −6 | same |
| `qaoa_9_random-p0.75_s7044` | B | +0.0470 | +0.0107 [−0.0066, +0.0279] | −51 | changed |
| `qaoa_9_random-p0.75_s7046` | C | +0.0004 | +0.0113 [−0.0055, +0.0281] | −42 | same |
| `qaoa_10_random-p0.5_s7045` | B | +0.0388 | +0.0115 [−0.0094, +0.0323] | −39 | changed |
| `qaoa_10_random-p0.25_s7095` | B | +0.0140 | +0.0123 [−0.0052, +0.0297] | −3 | changed |
| `qaoa_9_random-p0.25_s7114` | C | +0.0160 | +0.0128 [−0.0013, +0.0270] | −12 | same |
| `qaoa_10_random-p0.75_s7045` | C | +0.0101 | +0.0137 [−0.0067, +0.0341] | −42 | same |
| `qaoa_8_random-p0.75_s7049` | B | +0.0256 | +0.0138 [+0.0013, +0.0263] | −27 | same |
| `qaoa_9_random-p0.5_s7045` | B | −0.0064 | +0.0140 [−0.0013, +0.0293] | −21 | same |
| `qaoa_8_random-p0.25_s7146` | B | +0.0133 | +0.0148 [+0.0039, +0.0258] | −12 | same |
| `qaoa_10_random-p0.25_s7097` | B | −0.0139 | +0.0150 [−0.0029, +0.0329] | −6 | same |
| `qaoa_9_random-p0.25_s7109` | B | +0.0131 | +0.0154 [+0.0028, +0.0280] | −6 | same |
| `qaoa_8_random-p0.25_s7152` | C | +0.0263 | +0.0171 [+0.0063, +0.0279] | −9 | same |
| `qaoa_8_random-p0.5_s7047` | C | +0.0377 | +0.0179 [+0.0032, +0.0326] | −21 | changed |
| `qaoa_9_random-p0.75_s7047` | C | −0.0311 | +0.0202 [+0.0020, +0.0385] | −30 | changed |
| `qaoa_8_random-p0.25_s7154` | C | +0.0146 | +0.0216 [+0.0120, +0.0312] | −3 | same |
| `qaoa_10_random-p0.5_s7043` | B | +0.0229 | +0.0240 [+0.0041, +0.0439] | −27 | changed |
| `qaoa_8_random-p0.5_s7046` | B | +0.0127 | +0.0257 [+0.0142, +0.0372] | −21 | same |
| `qaoa_9_random-p0.5_s7043` | B | +0.0164 | +0.0266 [+0.0122, +0.0409] | −36 | same |
| `qaoa_10_random-p0.75_s7044` | C | +0.0169 | +0.0286 [+0.0075, +0.0496] | −54 | same |
| `qaoa_10_random-p0.75_s7042` | B | +0.0297 | +0.0298 [+0.0062, +0.0533] | −78 | changed |
| `qaoa_9_random-p0.5_s7042` | A | +0.0055 | +0.0308 [+0.0096, +0.0520] | −45 | same |
| `qaoa_8_random-p0.25_s7149` | B | +0.0181 | +0.0336 [+0.0216, +0.0455] | −15 | same |
| `qaoa_10_random-p0.25_s7100` | C | +0.0672 | +0.0359 [+0.0183, +0.0534] | −18 | changed |
| `qaoa_10_random-p0.5_s7047` | C | +0.0277 | +0.0369 [+0.0152, +0.0585] | −27 | same |
| `qaoa_10_random-p0.25_s7098` | C | +0.0207 | +0.0409 [+0.0237, +0.0581] | −24 | same |
| `qaoa_8_random-p0.75_s7052` | C | +0.0429 | +0.0487 [+0.0355, +0.0618] | −36 | same |
| `qaoa_10_random-p0.5_s7046` | C | +0.0300 | +0.0502 [+0.0314, +0.0690] | −33 | changed |
| `qaoa_8_random-p0.75_s7048` | A | +0.0829 | +0.1590 [+0.1381, +0.1799] | −42 | same |

### What a comparison across the two days would have said

- **Compare only within one job, and on the same qubits.** Our routing pairs share the job, the starting placement and the couplers, and run next to each other. Suppose the two routers had run on different days. For the 13 pairs of job A whose circuits are identical in both runs, that would have given −0.1285 [−0.1670, −0.0900] with CANDOR on the second day, and +0.1336 [+0.0940, +0.1733] with SABRE on the second day. Within one job the same pairs give +0.0071 [−0.0100, +0.0243] and −0.0020 [−0.0366, +0.0326]. The answer would have been decided by the day and not by the router.
- **The one circuit that avoids qubit 1 kept its score.** It went from 0.861 to 0.853. The other 17 circuits all use qubit 1, and each lost between 0.074 and 0.247.
- **Pairing removes the shift and not the scatter.** In job A the standard deviation of the difference doubled from one day to the next, from 0.024 to 0.049.
