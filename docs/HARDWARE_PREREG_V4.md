# Hardware experiment 2: CANDOR against SABRE from the same placement

**Written on 30 December 2026, before any job of this experiment was sent.** It is separate from experiment 1 ([`HARDWARE_PREREG_V3.md`](HARDWARE_PREREG_V3.md)), and the two are not pooled. Before each job: [`HARDWARE_CHECKLIST.md`](HARDWARE_CHECKLIST.md). State of the campaign: [`HARDWARE_SCHEDULE.md`](HARDWARE_SCHEDULE.md).

**What was known when this was written:** the result of experiment 1, job 1 (a gain 4.2 times the predicted one), and the three hardware days of 18 to 21 December, which compared earlier versions of CANDOR with SABRE on six circuits. The scatter between jobs comes from those three days.

## 1. The question

**Do the routes of CANDOR give a higher measured fidelity than those of SABRE when both start from the same placement?**

- **The claim behind it** is the main one of the paper: 6.88 fewer SWAPs than SABRE on QAOA circuits with each RZZ written as CX, RZ, CX, with block detection on. That is a count in software. Nothing on hardware supports it yet.
- **This tests routing only, and not the whole system.** Both versions start on the same qubits, chosen by CANDOR's greedy placement. A user of Qiskit would get SABRE's own placement as well, and a user of CANDOR could choose the scored one. The run says nothing about which complete compiler is better.
- **Hypothesis:** the mean difference in Hellinger fidelity, CANDOR minus SABRE, is above 0.

## 2. The two comparisons

| | Main comparison | Unselected circuits |
|---|---|---|
| **Jobs** | A, B, C | U |
| **Circuits** | 54 QAOA circuits on random graphs, 8 to 10 qubits, 18 a job, each measured once | 12, drawn at random with seed 20261230: two QAOA and two random circuits on each of 8, 9 and 10 qubits |
| **Purpose** | Answers the question of section 1 | Reports the difference on a small mixed set, with its interval |
| **Power** | 97% | **8%. It is underpowered on its own, and this is known** |

- **CANDOR:** the frozen router v0.2, block detection on. Its search is cut off at 20,000 states and handed over as frozen. This happens on 42 of the 90 circuits of the power calculation. Such routes are kept and counted.
- **SABRE:** Qiskit's, heuristic `decay`, 5 trials, seed 42. This is the setting behind the 6.88. Qiskit's default level uses 20 trials ([`DECISIONS.md`](DECISIONS.md), D-102), so the setting is weaker than the default.
- **Both:** the same circuit, the same placement on the day's calibration, the same translation to native gates at level 0, no gates cancelled for either side, 4,000 shots, the same job, next to each other. The order of the pairs and inside each pair is random with a fixed seed.
- **No circuit of either set is chosen for its predicted gain.** The main list is the last 180 entries of the list that experiment 1 committed on 28 December, taken in order. Only circuits whose ideal output is too flat or too peaked to measure were left out beforehand. There is therefore no loss from selection to allow for, unlike in experiment 1.
- The same circuit is measured once. A pair is left out only if the two native circuits cannot be told apart, and this is recorded. Leaving out identical circuits raises the mean a little, because their true difference is 0. So the mean with every such circuit counted as 0 is reported as well.
- Seeds, circuits and their fingerprints: `results/hardware_v4/circuits.json`. Device: `ibm_fez`.

**How the unselected circuits will be read, fixed now.** An interval that contains 0 is the expected result. **It is no evidence against the main result,** and it will not be called a null. The set is never pooled with the main one, and it gets no verdict: the mean, its interval, and the same for its QAOA and its random half are reported, whatever they are.

## 3. Power, computed before the design

`scripts/hw4_power.py`, `results/hardware_v4/power.json`. **Simulation** on the calibration of 30 December 2026, 90 circuits of the main list and the 12 unselected ones.

**The model.** Both routes run as they are, with three two-qubit gates to a SWAP. Every two-qubit gate adds depolarizing noise with the reported error of its coupler. Qubits relax with the median T1 and T2 for the whole length of the circuit. Every measured bit flips with the readout error of its qubit. One-qubit gates are free of errors, and there is no crosstalk.

**By hand, as a check:** 6.88 SWAPs are 20.6 two-qubit gates. At the median error of 0.248% they cost 5.0% of the chance that no gate fails. In the simulation one SWAP costs 0.0013 in Hellinger fidelity, so 6.88 of them cost about 0.009.

| CANDOR minus SABRE, predicted | SWAPs | ESP | Hellinger fidelity | Linear score |
|---|---:|---:|---:|---:|
| Main list, 90 circuits | −8.17 [−9.32, −7.02] | +0.049 | **+0.0097 [+0.0076, +0.0118]** | +0.045 [+0.038, +0.053] |
| Unselected, 12 circuits | −5.08 [−7.97, −2.20] | +0.029 | +0.0032 [−0.0062, +0.0127] | +0.029 [+0.006, +0.051] |
| of these, 6 QAOA | −8.00 | +0.049 | +0.0109 [+0.0053, +0.0164] | |
| of these, 6 random | −2.17 | +0.008 | −0.0044 [−0.0231, +0.0144] | |

Two-sided test at 5% over circuits, 4,000 shots, each circuit measured once, Hellinger fidelity:

| Main comparison | Smallest detectable difference (80% power), 18 / 36 / 54 circuits | Power, 18 / 36 / 54 circuits | Circuits for 80% / 90% | Jobs of 18 for 90% | QPU-seconds for 90% |
|---|---|---|---:|---:|---:|
| **As predicted, scatter as on earlier days** | 0.0128 / 0.0088 / **0.0071** | 57% / 87% / **97%** | 30 / 40 | 3 | 91 |
| Half of the prediction | the same | 19% / 34% / 48% | 114 / 151 | 9 | 344 |
| Worst case: jobs scatter as on 21 December | 0.0392 / 0.0269 / 0.0217 | 11% / 17% / 24% | 260 / 348 | 20 | 793 |

- **The effect can be seen within the quota.** Three jobs give 97% power and cost about 123 QPU-seconds, with job U about 150. Experiment 1 used 41 seconds for 36 circuits, and the estimate uses this.
- **Where it is weak:** half of the predicted effect would be missed about every second time, and one job alone has 57%. **So no conclusion is drawn from job A alone.**
- **More shots would help little.** The spread between circuits (0.0101) and between jobs (0.0141) is larger than the shot noise of one difference (0.0059).

**Against the placement experiment:**

| Effect in Hellinger fidelity | Routing, this experiment | Placement, experiment 1 |
|---|---:|---:|
| Predicted, circuits not chosen for their gain | **+0.0097** | +0.0031 |
| Predicted, circuits chosen for a high predicted gain | not done | +0.0104 (job 1) |
| Measured | not yet | +0.0439 (job 1) |

**On circuits that are not selected, the routing effect is predicted to be about three times the placement effect.** It is about as large as the placement effect on selected circuits. **The measured placement effect of job 1 is about four times larger than either prediction,** and nothing predicts such a size for routing.

## 4. Metrics and checks

- **Primary:** Hellinger fidelity of the counts against the exact ideal output, CANDOR minus SABRE. For one circuit with a shot-noise interval (1.96 bootstrap standard errors, 2,000 resamples). For the comparison the mean over circuits with the wider of a t-interval and a bootstrap over circuits.
- **Secondary:** SWAP count and linear score. **An effect that shows only in a secondary metric never becomes the headline and does not change the outcome.**
- **Checks before any score** (`scripts/hw4_analyse.py --check`): no outcome above half of the shots, and all zeros above all; each executed circuit identified as CANDOR's or SABRE's by gate counts, depth, measured qubits and couplers; each bit reads the right qubit; without noise the executed circuit gives the ideal output; the pairs are complete and adjacent. One failed check stops the analysis.
- **After each job only these checks are run and reported. Scores are computed after the last job of the main comparison.** If the owner asks for them earlier, the log will say so.

## 5. Outcomes and readings, fixed before the run

**The outcome** is read from the 95% interval of the mean difference over all circuits of jobs A, B and C:

| Outcome | Rule | Reported as |
|---|---|---|
| **CANDOR's routes score higher** | Entirely above 0 | The routing claim has support on hardware, on this device, from the same placement |
| **They score lower** | Entirely below 0 | Fewer SWAPs did not give a better result. The paper says so next to its main claim |
| **Null, with a limit** | Contains 0, and excludes a gain or a loss as large as predicted | No detectable difference; the predicted one is excluded |
| **Inconclusive** | Contains 0 and reaches the predicted size | The run could not answer the question, and the routing claim stays a simulation result |

**Success** is one of the first three. **Failure** is the fourth, or a failed check. All four are reported with the same prominence.

**The size is read against two predictions,** both computed from the routes that are sent and stored before the job goes out:

- **P1:** the model of section 3.
- **P2:** the same model with every source of noise 1.94 times as strong. The greedy versions of experiment 1, job 1, lost that much more signal than the model said, and both versions here start from a greedy placement as well. The factor is ln(0.3673) / ln(0.5964), from `results/hardware_v3/job_1_diagnostics.json`. On the 90 circuits P2 is +0.0136 [+0.0107, +0.0165] in Hellinger fidelity.

The rows are read in this order, and the first that applies is the answer:

| # | Result | Reading |
|---:|---|---|
| 1 | The interval reaches 0 or lies below | The effect is not shown to be real. Optimism of the model may not be used to explain this away |
| 2 | Above 0 and below P1 | Real, smaller than predicted |
| 3 | Contains P1 | As predicted |
| 4 | Above P1 and not above P2 | **Larger than the calibration predicts,** and no larger than a noisier device explains |
| 5 | Above P2 as well | **Larger than both predictions, and not explained** |

**For a result above the prediction, rows 4 and 5:**

- The measured size is never given without P1 next to it, and it is not called a confirmation of the model.
- The claim is limited to the sign: CANDOR's routes scored higher. The size is described as a property of this place on this device at this time.
- **Row 5 triggers a check before the result enters the paper:** the difference again without each coupler in turn that only one of the two versions used, and job by job. If the sign depends on one coupler or one job, the outcome is reported as not robust.
- The noise factor of each router (ln of the measured over ln of the predicted signal) is reported with the interval of their ratio. If the ratio is clear of 1, one router's routes lost more than the model says for reasons other than their number of gates.

## 6. Gate count or something else

**The confound.** CANDOR and SABRE produce different numbers of two-qubit gates. That is the claim, and it is also the simplest reason for a difference in fidelity. Another reason would be *which* couplers a route uses, or how long qubits wait.

**Fixed now:** a linear regression over the circuits of the main comparison, difference in Hellinger fidelity on difference in two-qubit gates (CANDOR minus SABRE), with 95% intervals:

| Result | Reading |
|---|---|
| The rest at equal gate count is clear of 0, above | More than gate count: CANDOR's routes are better at equal length as well |
| It is clear of 0, below | Less than gate count: fewer gates hide a disadvantage |
| It contains 0, and the slope is clear of 0, below | **Gate count is enough.** This is what the claim expects |
| Neither is clear of 0 | Not separated |

- The same regression on the predicted differences is reported next to it. There the simulation already gives a slope of −0.0013 per SWAP and −0.0008 at equal SWAPs, so it expects "gate count is enough".
- **Limit:** few circuits have an equal gate count, so the rest at equal gate count is an extrapolation, with a wide interval. "Not separated" is a likely answer.

## 7. What this run cannot show

- Nothing about complete compilers, SABRE's own placement, t|ket⟩, other devices, or circuits outside these families and sizes.
- **All circuits of one calibration share a place on the chip.** The greedy placement uses few qubits, and the interval over circuits does not show that. Both versions of a pair share the place, so a weak place makes both worse. It can also make the difference larger, because each saved gate is then worth more. This is why P2 exists.
- **It does not need a new calibration between jobs,** because the place cannot favour one side at the start. But if the two-qubit errors stay as they were measured on 26 December, all jobs sample one place, and this will be stated.
- Greedy placement and both routers ignore readout errors.

## 8. Jobs, order and quota

| Job | Content | Pubs | QPU-seconds, estimate |
|---|---|---:|---:|
| A, B, C | 18 pairs each, the next unused circuits of the main list | 36 each | 41 each |
| U | The 12 unselected pairs | 24 | 27 |

- More than one job may run on one day. Each needs its own approval by the owner. Job A was approved on 30 December, on the condition that the dry run passes.
- No circuit is dropped, repeated or replaced after its counts are seen, and no job is added to reach an outcome. If fewer than three main jobs can run, the analysis is the same on those that ran, and the lower power is stated.
- If a circuit reads all zeros, nothing more is sent.

## 9. Dry run

**Simulation. Nothing was sent to IBM.** Job A on a simulator of `ibm_fez` (`FakeFez`, stored calibration of 26 February 2025), 30 December 2026, one circuit per simulator call, output in `results/hardware_v4/dry_run/`. The rules above were written before its result was read.

| Check, job A | Result |
|---|---|
| All-zero outcome | At most 2.3% of the shots of any circuit |
| Any single outcome | At most 4.2%, limit 50% |
| Executed circuits identified as CANDOR's or SABRE's | 36 of 36 |
| Bit order and output without noise | 36 of 36 |
| Pairs next to each other, from one placement | 18 of 18, CANDOR first in 9 |
| Left out because both circuits were the same | 1 |

The analysis runs through and gives +0.0109 [+0.0063, +0.0155] in Hellinger fidelity, 17 of 18 circuits, with P1 at +0.0141 for these circuits: row 3, gate count is enough. **This is no evidence for the claim.** The simulator uses the same kind of model as the prediction, and an older calibration of the device.

---

*Added 30 December 2026, after job A was sent; no rule is changed: the ESP values in section 3 are for comparison only. ESP leaves out decoherence and is too optimistic ([`ESP_VALIDATION.md`](ESP_VALIDATION.md)).*

*Added 30 December 2026, before job B was sent; no rule is changed: "greedy placement" in this plan is not free of calibration data. It starts at the best-connected qubit with the lowest mean two-qubit error around it and settles equal distances the same way. So both routers start from a placement that uses the calibration in a coarse way, and after a new
calibration that placement can move. Job A ran on the two-qubit errors of 26 December, job B runs on those of 30 December and in another part of the chip. The comparison of the routers inside a pair is not affected. The last point of section 7 stays true: neither placement nor router looks at readout errors.*

*Added 30 December 2026, after all four jobs: the run followed the plan. Outcome: CANDOR's routes score higher, +0.0126 [+0.0068, +0.0183] in Hellinger fidelity over 54 circuits, against +0.0118 predicted for the routes that were sent (row 3). Gate count is enough. Unselected circuits: −0.0142 [−0.0480, +0.0196]. Section 7 foresaw that jobs can share a place: jobs B and C do. Everything else is in [`HARDWARE_LOG.md`](HARDWARE_LOG.md).*

---

## 10. Addendum: the same comparison with SABRE at 20 trials (31 December 2026, committed before any job of it was sent)

**What it is.** A repeat of the completed comparison with SABRE at the default of the compiler, 20 trials. The first run used 5. Where Qiskit states the default: [`DECOMPOSED_RZZ.md`](DECOMPOSED_RZZ.md), section 14. **The result with 5 trials stays on the record whatever comes out, and both are reported together.** If the result with 20 trials is smaller, it is the one for the abstract. Nothing is pooled.

**Why it is worth the quota.** By the rule fixed before the simulation (section 14 there), the predicted difference at 20 trials had to stay above 0 with its whole interval. It does: +0.0074 [+0.0056, +0.0091] in Hellinger fidelity on the QAOA circuits of the test set, and +0.0105 [+0.0072, +0.0137] on the 54 circuits.

**What stays the same** (`scripts/hw4_repeat.py`): the 54 circuits, the pairs, the order in each job, the starting qubits, 4,000 shots, seed 42 and the `decay` heuristic. CANDOR's circuits are the executed ones, sent again unchanged. The script also routes SABRE with 5 trials and refuses to go on unless that gives the executed circuit again.

**What changes:** SABRE's trials, and the state of the device. The two runs are on different days, so the difference between their results is not only the effect of the trials.

**Known beforehand:** on many circuits 20 trials find the same route as 5. For those the pair is measured a second time with nothing changed (13 of the 18 pairs of job A). Their number is reported, and the result is also given for the two groups apart, changed and unchanged. The result over all 54 circuits is the one that counts.

**Rules.** Jobs A, B and C again, up to 41 QPU-seconds each, approved by the owner in advance on 31 December. They may run on one day: both versions of a pair start on the same qubits, so a new calibration is not needed for a fair comparison. Checks after each job as in section 4; one failed check stops the series. Scores after the last job. Outcomes and readings are those of
sections 5 and 6, with P1 and P2 computed again for the circuits that are sent. Analysis: `scripts/hw4_analyse.py --dir results/hardware_v4/trials_20`, unchanged.

**Checklist.** Claim: CANDOR's routes of QAOA circuits beat SABRE's from the same placement. Baseline: SABRE at Qiskit's default. Power: 97% for 54 circuits at +0.0097 (section 3), and the prediction here is +0.0105. Calibration: a new one is not needed. Both versions stand next to each other. The counts of the last job, `dcqjec8q40ec73fu9d1g`, are checked. Rules for a result above the
prediction: section 5. Quota: 280 seconds used, 320 left.

### Outcome of the repeat (31 December 2026)

Jobs `dcqv5v0q40ec73fuvoq0`, `dcqvi8nqvvas73aqq98g` and `dcqvkhnqvvas73aqqet0`, 123 QPU-seconds. **CANDOR's routes score higher than those of SABRE with 20 trials: +0.0106 [+0.0020, +0.0192], predicted +0.0106.** Reading: row 3, as predicted. Section 6: not separated. SABRE's circuit changed in 15 of 54 pairs. Details and limits: [`HARDWARE_LOG.md`](HARDWARE_LOG.md), last section.
