# Third hardware series: does the noise-weighted cost matter on a real device?

> **Superseded on 27 December 2026.** Sections 1 to 9 describe a comparison of β = 10 with β = 0. It was never submitted. The plan that counts starts at **section 10**, which gives the reason. The old text is kept unchanged.

**Written and committed on 25 December 2026, before the circuit list was generated and before anything was
submitted.** Nothing in this file is a result. No job may be sent without the owner's approval of that job.

## 1. The question

CANDOR prices a SWAP at 1 + β × (error of its coupler). Does β = 10 give higher **measured** fidelity than β = 0,
which only minimises SWAPs?

In simulation the answer is "barely" (`docs/COST_FUNCTION_EXPERIMENT.md`). The median gain in estimated success
probability (ESP) was +0.0019 [+0.0007, +0.0039] on QAOA circuits where both searches finished, and there was no
detectable gain over all circuits. ESP is a calculation from reported error rates. This run replaces it with a
measurement.

**A null result is the expected outcome, and it is reportable.** Section 6 explains why.

## 2. What is compared

| | Noise-weighted | SWAPs only |
|---|---|---|
| β | 10 | 0 |
| Registry entry | `A*-noise+comm` | `A*-hop+comm` |

Everything else is the same: the frozen router of `docs/FREEZE_v0.2.md`, the starting layout, the circuit, the
translation to native gates, the job and the shots. The layout does look at error rates, so both sides start from a
noise-aware placement. **The test is about the routing cost only.** SABRE is not part of it.

## 3. Circuits

- **QAOA is the primary family**, because it is the only one where simulation showed an effect. The candidates are
  the 60 QAOA circuits of the 212-circuit sample, on 8 and 10 qubits. They are 16 distinct graphs. The first circuit
  of each graph comes first, one 8-qubit graph for every three 10-qubit graphs, and further copies of the same graphs
  come after all 16.
- **Random circuits are a smaller contrast.** The candidates are the sample's random circuits with 7 or 8 qubits
  and 12 to 20 two-qubit gates, in seed-list order, the first 20.
- **Calibration-independent rule:** a circuit whose ideal output is nearly uniform cannot show a difference. It is
  left out if the uniform distribution scores 0.90 or more against its ideal output (the rule of D-33).
- The list, its order and its seeds go to `results/hardware_v3/circuits.json` and are committed. No simulated
  result is used to choose or order them.

**On the day,** both lists are walked in order on that day's calibration. The first 4 QAOA circuits and the first 2
random circuits that pass these four checks are used, and each circuit is used in one job only:

1. Both searches finish. A fallback row would measure the greedy routine, not the cost.
2. The two routed circuits differ. If they are identical, the cost changed nothing, and there is nothing to measure.
3. Both start from the same layout, and both routes pass every correctness check.
4. The two native circuits can be told apart from their gate counts, depth, measured qubits and couplers.

Every circuit passed over is recorded with its reason. **The number passed over because the two routes were identical
is part of the result.**

Couplers with a reported error of 0.5 or more are treated as absent for both sides. On 21 December `ibm_fez` had
three such entries, which look like placeholders.

## 4. Jobs

- `ibm_fez`, three jobs, one per day. If only two can be run, the analysis is the same on two.
- 12 circuits per job (6 circuits × 2 costs), 4,000 shots each. The two versions of a circuit run next to each
  other. The order of the pairs, and the order inside each pair, is random with seed 20270100 + day.
- A job of this size was charged 15 QPU-seconds on each of the three earlier days. Three jobs are about 45 of the 552
  seconds that remained on 21 December.

## 5. Metrics

**Primary:** Hellinger fidelity F of the measured counts against the exact ideal distribution, as β = 10 minus
β = 0 on the same circuit in the same job.

- **For each circuit:** the difference with a shot-noise interval, ±1.96 bootstrap standard errors from 2,000
  resamples of the counts (the method of D-32).
- **For the family:** the mean difference over all QAOA pairs with a 95% interval. The interval is the wider of the
  paired t-interval and a bootstrap over distinct graphs (2,000 resamples, seed 20270101).

**Secondary:** SWAP count; predicted ESP; and, for each cost, the gap between predicted ESP and measured F. ESP and
Hellinger fidelity are different quantities, so the gap is a description and not an error. Also: whether the sign of
the predicted difference matches the sign of the measured one.

**Random circuits** are reported beside QAOA and are not pooled with it. With about 6 pairs they cannot settle anything.

**Checks before any score.** For every pub, from the circuit that was actually executed: which circuit and cost it is,
by gate counts, depth, measured qubits and couplers; that each measurement reads the right qubit; and that the
executed circuit reproduces the ideal output when simulated without noise. A failed check stops the analysis.

## 6. What we expect

- **The predicted effect is small.** Two-qubit errors on `ibm_fez` have a median near 0.0025, about a quarter of the
  synthetic calibration's. The cost then mostly chooses between routes of equal length.
- **The run cannot resolve an effect of +0.002.** On the earlier days the shot-noise standard error of one QAOA-8
  difference was about 0.006. With 12 pairs, the interval for the mean cannot be narrower than about ±0.004, and
  run-to-run changes will make it wider.
- What the run **can** do is put a measured limit on how large the effect could be.
- One case could give a visible effect: if β = 0 routes through a coupler that is much worse than its neighbours.
  The worst coupler used by each circuit is therefore recorded.

## 7. Outcomes, fixed before the run

They are read from the 95% interval of the mean QAOA difference in measured fidelity.

| Outcome | Rule | What will be reported |
|---|---|---|
| **The cost helps on hardware** | Interval entirely above 0 | A measured benefit, with its size |
| **It hurts** | Interval entirely below 0 | A measured loss |
| **Null, with a limit** | Interval contains 0 and lies inside ±0.02 | No detectable difference, and any effect is smaller than 0.02 |
| **Inconclusive** | Interval contains 0 and reaches beyond ±0.02 | The run could not answer the question |

- **Success** means that one of the first three applies, because the question is then answered. **Failure** is
  the fourth, or a failed check in section 5.
- The limit of 0.02 is smaller than most of the CANDOR-SABRE differences measured on QAOA-8 on days 1 to 3
  (+0.0136 to +0.0555).
- Per-circuit intervals cover shot noise only. A single circuit whose interval excludes 0 is not a finding.
- No circuit is dropped, repeated or replaced after its counts are seen, and nothing is added to reach an outcome.
- If the two-qubit calibration changes between submission and execution, the job is kept and labelled, as on day 2.

## 8. What this run cannot show

- Nothing about CANDOR against SABRE or t|ket⟩.
- Nothing about searches that do not finish, other devices, or larger circuits.
- Three days are not three independent devices. The pairs share one processor.

---

## 9. Preparation and dry run (added 26 December 2026)

Sections 1 to 8 are unchanged since `eb0c093`. **Nothing has been sent to IBM.** Everything in this section is
simulation.

**What is ready**

| Piece | File |
|---|---|
| Circuit list, order and seeds: 60 QAOA candidates on 16 graphs, 18 random | `results/hardware_v3/circuits.json` |
| Preparation and submission, a dry run unless told otherwise | `scripts/hw3_run.py` |
| Analysis with the checks of section 5 and the outcomes of section 7 | `scripts/hw3_analyse.py` |
| Tests | `tests/test_hardware_v3.py`, `tests/test_ibm_job_script.py` |

The random list has 18 circuits and not 20, because only 18 in the sample fit the rule. No circuit was left out for a
nearly uniform output.

**One clarification of section 3.** Treating a coupler as absent can cut a qubit off from the rest of the device. Qubits
that are cut off are now left out as well, for both sides. Without this the router can place a circuit on an isolated
qubit and fail, which happened in the first try. The rule uses only the calibration.

**Dry run.** Three days on a simulator of `ibm_fez` (`FakeFez`, calibration of 26 February 2025), 12 circuits a day,
4,000 shots:

- All 36 executed circuits were identified by gate counts, depth, measured qubits and couplers. Bit order and
  noiseless output were checked for each.
- The analysis wrote its three files, `pubs.csv`, `pairs.csv` and `summary.json`.
- QAOA, β = 10 minus β = 0: mean **+0.0000 [−0.0026, +0.0026]** over 12 pairs. Random: +0.0021 [−0.0015, +0.0057] over 6.
  The rule of section 7 gives "null, with a limit", which is what section 6 expects.
- **In all 18 pairs both costs add the same number of SWAPs.** They differ only in which couplers they use.
- To find those 18, 48 candidates were passed over: 29 because both costs gave the same route, 19 because a search
  did not finish.

**A simulator fault, found and avoided.** In the first dry run, four circuits of day 3 came back as all zeros and scored
near 0. The same circuits are right when each is simulated alone, so the dry run now sends one circuit per call. The
cause inside the simulator was not found. A real job still holds all 12 circuits. The analysis now prints a warning if
a circuit scores below random output.

**Added 26 December 2026, later the same day: the cause was found.** It is a fault of the simulator only, when a large
circuit comes before a smaller one in one call and the noise has T2 above T1 (`docs/KNOWN_ISSUES.md` K-33). Real jobs do
not use this simulator, so the plan of 12 circuits per job stands. The warning is now an error: the script stops if a
circuit has more than half its shots on one outcome. Nothing else in this document changed.

**What the owner must approve, in this order**

1. The freeze tag `v0.2-results` (`docs/FREEZE_v0.2.md`, section 6). The script refuses to send without it.
2. A look at the day's plan on the live calibration. This reads the calibration and sends nothing:
   `python scripts/hw3_run.py --day 1 --backend ibm_fez`
3. **Each job separately, one per day:**
   `python scripts/hw3_run.py --day 1 --backend ibm_fez --owner-approves-submission`
4. After it has run: `python scripts/hw3_run.py --fetch JOB_ID`, then `python scripts/hw3_analyse.py`

Expected use: about 15 QPU-seconds a job, 45 in all, of the 552 that remained on 21 December.

---

# The plan in force (written 27 December 2026, before anything was submitted)

## 10. Why the first plan was dropped

- **The effect it looked for is too small to see.** On the snapshots of two real devices the gain of β = 10 over β = 0 is +0.0005 [−0.0011, +0.0019] in simulated fidelity ([`REAL_CALIBRATION.md`](REAL_CALIBRATION.md)). Its dry run gave
  +0.0000, and both costs added the same number of SWAPs in all 18 pairs. Section 11 has the number of circuits it would need.
- **The project's main claim changed.** It is now that error rates help at the placement and hardly in the routing (`DECISIONS.md` D-83). The run tests the half of it that could be visible.
- **No hardware result was seen in between.** No job of this series has been sent. The old circuit list and its dry run are in `results/hardware_v3/superseded_beta_design/`.

## 11. Power calculation, done first

`scripts/hw3_power.py`, output `results/hardware_v3/power.json`. **Simulation,** with the calibrations of 20 to 27 December 2026. What goes in:

- The predicted difference of each circuit, from a density-matrix simulation with coupler errors, T1, T2 and readout errors, scored as in section 15.
- Shot noise at 4,000 shots, by resampling.
- **The scatter from job to job,** from the counts of the three earlier hardware days on `ibm_fez`: a standard deviation of 0.0141 for one Hellinger difference. One circuit is left out of this number, `rand_7_s1006`, which collapsed for both routers on day 3. With it the
  value is 0.0548, and the last row of the first table uses that.
- The spread between circuits, which neither more shots nor repeats can reduce.
- The share of the prediction that is lost because the circuits are chosen for it (section 14).

**Test:** two-sided, 5%, over circuits. "Detectable" means found with 80% power.

**The first design, and the one in this plan.** Hellinger fidelity, scored minus greedy placement, `ibm_fez`, circuits with a predicted ESP gain of 0.05 or more:

| Design | Circuits × days × shots | Predicted difference | Smallest detectable difference | Power | Circuits needed for 80% | QPU-seconds, estimate |
|---|---:|---:|---:|---:|---:|---:|
| Same circuits every day | 14 × 3 × 4,000 | +0.0093 | 0.0104 | 71% | 17 | 105 |
| The same, four times the shots | 14 × 3 × 16,000 | +0.0093 | 0.0101 | 73% | 17 | 420 |
| The same, six days | 14 × 6 × 4,000 | +0.0093 | 0.0090 | 82% | 14 | 210 |
| **Different circuits every day** | 54 × 1 × 4,000 | +0.0093 | 0.0070 | 96% | 32 | 135 |
| The same, if only half of the circuits are found | 27 × 1 × 4,000 | +0.0093 | 0.0100 | 74% | 32 | 68 |
| The same, if the full prediction held | 54 × 1 × 4,000 | +0.0111 | 0.0070 | 99% | 23 | 135 |
| The same, if only half of the prediction held | 54 × 1 × 4,000 | +0.0056 | 0.0070 | 61% | 84 | 135 |
| The same, if jobs vary as much as on day 3 | 54 × 1 × 4,000 | +0.0093 | 0.0217 | 22% | 285 | 135 |

**What this says:**

- **The first design, 14 circuits on each of three days, is underpowered.** It has 71% power, and the smallest difference it can detect (0.0104) is larger than the one predicted (0.0093). It must not be run as it was.
- **More shots do not repair it.** Four times the shots give 73%, because the limits are the scatter from job to job and the spread between circuits. Six days instead of three give 82%, for 210 QPU-seconds.
- **Different circuits every day do repair it,** for the 135 QPU-seconds that three full jobs cost: 54 circuits, each measured once, give 96%. They can detect 0.0070, and 32 circuits would be enough for 80%. **This is the plan.**
- **Where it is still weak.** If only half of the prediction held, the power would be 61%. If jobs scatter as much as on day 3, it would be 22%. If only 27 circuits qualify in three days, it would be 74%, and that will be said next to the result.
- **An earlier estimate from 10 circuits gave the first design 40%.** The present one rests on the 101 candidates that meet the rule on the calibration of 27 December. It is one calibration, and other days will differ.
- The linear score needs fewer circuits. It stays secondary (section 15).

**Shot noise by width,** `ibm_fez`, one job, 4,000 shots. "Smallest difference" is what one circuit could show on its own, with 80% power, if shot noise were the only noise:

| Width | Circuits | Hellinger: shot noise of one score | Hellinger: smallest difference for one circuit | Linear: shot noise of one score | Linear: smallest difference for one circuit |
|---:|---:|---:|---:|---:|---:|
| 7 | 9 | 0.0023 | 0.0090 | 0.0205 | 0.0811 |
| 8 | 193 | 0.0028 | 0.0110 | 0.0202 | 0.0801 |
| 9 | 195 | 0.0035 | 0.0137 | 0.0203 | 0.0803 |
| 10 | 202 | 0.0047 | 0.0186 | 0.0203 | 0.0805 |

**All candidates without the rule,** and **the dropped comparison** β = 10 minus β = 0:

| Device | Comparison | Circuits simulated | Predicted Hellinger difference | Circuits needed for 80% power, each measured once |
|---|---|---:|---:|---:|
| `ibm_fez` | Scored minus greedy placement | 599 | +0.0031 | 223 |
| `ibm_fez` | β = 10 minus β = 0 | 59 | −0.0003 | 14,971 |
| `ibm_kingston` | Scored minus greedy placement | 599 | +0.0016 | 766 |
| `ibm_kingston` | β = 10 minus β = 0 | 59 | −0.0003 | 14,510 |

## 12. The question, and the device

**Does a placement scored by expected fidelity give a higher measured fidelity than the greedy placement, WHERE THE MODEL PREDICTS A CLEAR GAIN?**

- **This is a conditional claim.** Circuits enter only if the predicted gain in ESP is at least 0.05 on that day's calibration. The run says nothing about the average circuit, and **every document that quotes the result must carry this condition.**
- **Hypothesis:** the mean difference in Hellinger fidelity over the QAOA circuits is above 0.
- **What is compared:** the same circuit, the same frozen router (`A*-noise+comm`, β = 10, `docs/FREEZE_v0.2.md`), the same job and the same shots. Only the starting placement differs: `greedy_placement`, the frozen one, against `scored_placement`.
  Both see the error rates of the day. The greedy one uses them only to settle ties between equally good positions. The scored one compares whole placements by expected fidelity.
- **The idea of scoring placements by fidelity is not ours.** It is in t|ket⟩ (Sivarajah et al. [R28]) and Murali et al. [R7].

**The device is `ibm_fez`.** The instance offered two devices on 27 December 2026 (`results/hardware_v3/devices.json`):

| Device | Operational | Jobs waiting | Median CZ error | Median readout error | Circuits with a clear predicted gain, per day, 20 to 27 December | The same, among all candidates, 27 December |
|---|---|---:|---:|---:|---:|---:|
| `ibm_fez` | yes | 0 | 0.25% | 1.04% | 4 to 15 of 59 | 101 of 599 |
| `ibm_kingston` | yes | 0 | 0.20% | 1.03% | 0 to 1 of 59 | 0 of 599 |

- **`ibm_kingston` was expected to be the better choice and is not.** An early version of this calculation used a stored snapshot of April 2026. On the calibrations of this week almost no circuit reaches the rule there, because the greedy placement leaves little to gain.
  The question of this section cannot be asked on that device now.
- **Days 1 to 3 also used `ibm_fez`** (`docs/HARDWARE_LOG.md`), but they compared CANDOR with SABRE. This is a different experiment. The two series are not pooled and not compared.
- The script refuses to submit to any other device.

## 13. The circuits

- **One family, QAOA.** 599 candidates on 7 to 10 qubits, each on a different graph: 59 circuits of the independent test set ([`INDEPENDENT_TEST_SET.md`](INDEPENDENT_TEST_SET.md)) and 540 new ones on random graphs. No graph was used by an earlier
  experiment of the project, also not with renamed vertices.
- **Random circuits are left out.** A few of them could not settle anything (the first plan said so too), and their places are worth more to QAOA.
- **Order:** the test-set circuits first, one of each kind of graph in turn, then the new ones, in turn over density and width. Order, seeds and edges are in `results/hardware_v3/circuits.json`, committed before the first job.
- **Left out beforehand,** from the ideal output only: circuits for which uniform noise would score 0.90 or more, and circuits with one outcome above 0.25. This applies to `qaoa_8_barbell_s6000`.
- **On the day** the list is walked in order on that day's calibration. The first 18 circuits are taken that meet all of these: the two placements differ; both routes pass the equivalence check; the predicted ESP gain is at least 0.05; the two native circuits can be told apart;
  and **the circuit was not measured on another day.** Each circuit passed over is recorded with its reason. If fewer than 18 qualify, the job runs with those that do.
- **A search that does not finish does not exclude a circuit.** The routing is the same on both sides and is not what is tested. The number of such routes is reported.
- Couplers with a reported error of 0.5 or more are left out for both sides, with the qubits this cuts off.

## 14. Regression to the mean

**Circuits are chosen because the prediction is high, so the measured gain is expected to fall below the prediction even if the model is right.** Part of a high prediction is a calibration value that happened to be extreme that day.

**How much, estimated beforehand:** the routes planned on one day were scored again with the next calibration. Days on which IBM kept every coupler error unchanged are left out, because they cannot show a loss.

| Device | Circuits | Pairs of days and circuits | Gain on the day of planning | Same routes, next day's calibration | Share kept | Lowest and highest day | Still positive |
|---|---|---:|---:|---:|---:|---:|---:|
| `ibm_fez` | Chosen by the rule | 44 | +0.2485 | +0.2069 | 83% | 52% to 104% | 98% |
| `ibm_fez` | All circuits | 295 | +0.0456 | +0.0360 | 79% | 47% to 99% | 63% |
| `ibm_kingston` | Chosen by the rule | 1 | +0.0560 | +0.0216 | 39% | 39% to 39% | 100% |
| `ibm_kingston` | All circuits | 354 | +0.0046 | +0.0066 | 142% | 82% to 323% | 53% |

- **The fair reference is 83% of the raw prediction** on `ibm_fez`. The number is fixed now, in `power.json`, and the analysis reads it from there.
- **What this covers:** error rates that change from one calibration to the next. **What it does not cover:** errors that the calibration never contains, such as crosstalk, and errors of the model itself. The real loss can therefore be larger. The table in section 11 has a row for a loss of one half.

**How a shortfall will be read,** from the 95% interval of the measured gain:

| Result | Reading |
|---|---|
| The interval contains the raw prediction | Consistent with the model |
| It lies below the raw prediction and contains the fair reference | Consistent with the model once the choice of circuits is allowed for. **Not evidence against the model** |
| It lies below the fair reference | The model promises more than the device gives, by more than the choice of circuits explains |
| It lies above the fair reference | The device gives more than the model promises |

This reading is separate from the outcome of section 16. A gain can be real and still fall short.

## 15. Metrics and checks

- **Primary: Hellinger fidelity** of the measured counts against the exact ideal distribution, scored minus greedy, on the same circuit in the same job.
  - For one circuit: the difference with a shot-noise interval, ±1.96 bootstrap standard errors, 2,000 resamples.
  - For the series: the mean over circuits with the wider of a t-interval and a bootstrap over circuits (2,000 resamples, seed 20270101).
- **Secondary: the linear score,** (2ⁿ Σ q·p − 1) / (2ⁿ Σ p² − 1), with ideal probabilities p and measured shares q. It is 1 for the ideal output and 0 for uniform noise.
- **The rule for the secondary score:** an effect that shows only in the linear score is reported as a secondary observation. **It never becomes the headline, and it does not change the outcome of section 16.**
- **Also reported:** the mean difference of each day on its own, SWAPs, predicted ESP, predicted Hellinger and linear scores (stored before submission), and whether the signs agree. ESP is too optimistic ([`ESP_VALIDATION.md`](ESP_VALIDATION.md)); here it only chooses circuits, and it does support this comparison.
- **Checks before any score:** each executed circuit is identified by gate counts, depth, measured qubits and couplers; each measurement reads the right qubit; without noise the executed circuit gives the ideal output; no single outcome holds more than half of the shots. A failed check stops the analysis.

## 16. Outcomes, fixed before the run

They are read from the 95% interval of the mean difference in Hellinger fidelity, over all circuits of all days.

| Outcome | Rule | What will be reported |
|---|---|---|
| **The scored placement helps** | Interval entirely above 0 | A measured gain with its size, where the model predicts a clear gain |
| **It hurts** | Interval entirely below 0 | A measured loss. The project's claim about placement would then not hold on this device |
| **Null, with a limit** | Interval contains 0 and lies inside ±0.01 | No detectable difference, and any effect is smaller than 0.01 |
| **Inconclusive** | Interval contains 0 and reaches beyond ±0.01 | The run could not answer the question |

- **A null result is reportable and will be reported,** in the README and the report, with the same prominence as a gain.
- **Success** means that one of the first three applies. **Failure** is the fourth, or a failed check.
- No circuit is dropped, repeated or replaced after its counts are seen. No day is added to reach an outcome.
- If fewer than three jobs can run, the analysis is the same on those that ran, and the lower power is stated.
- If the calibration changes between submission and execution, the job is kept and labelled.

## 17. Jobs and quota

- Three jobs on three days, 36 pubs each: 18 circuits in both placements, 4,000 shots. 54 different circuits in all.
- The two versions of a circuit run next to each other. The order of the pairs, and inside each pair, is random with seed 20270100 + day.
- **Estimated use: about 45 QPU-seconds a job, 135 in all,** of the 552 that remained of 600 on 27 December 2026. The estimate scales the 15 seconds of the earlier 12-circuit jobs. After day 1 the real use is known, and days 2 and 3 go ahead
  only if it leaves enough for them.
- **This costs the same as the first design,** 14 QAOA and 4 random circuits a day. Only the choice of circuits is different.

## 18. β is not part of the run

It was allowed as a second arm only if the power is there. It is not: see the last table of section 11.

## 19. What this run cannot show

- Nothing about circuits where the model predicts a small gain or none, and so nothing about the average circuit.
- Nothing about CANDOR against SABRE or t|ket⟩, about β, about random circuits, or about other devices.
- **The circuits of one day share a place on the device.** The greedy placement used only 18 to 28 qubits of `ibm_fez` for all 59 test-set circuits of a day, and 4 to 6 of them in at least 80% of the circuits. The interval over circuits treats them as independent. It answers "did it help on these
  days, in these places", and not "does it help on any day". Three days are three places at most. This is why the mean of each day is reported as well.
- A gain would confirm that placing by expected fidelity works here. The idea is not ours.


## 20. Dry run, and what the owner must approve (added 28 December 2026)

Sections 10 to 19 are unchanged since `3eabb3e`, which was committed before this dry run. **Nothing has been sent to IBM.** Everything here is **simulation**.

**Dry run.** Three days on a simulator of `ibm_fez` (`FakeFez`, stored calibration of 26 February 2025), 18 circuits a day in both placements, 4,000 shots, one circuit per simulator call. Output: `results/hardware_v3/dry_run/`.

| Check | Result |
|---|---|
| Circuits found by the rule | 18 on each day, **54 different ones** |
| Passed over in the three walks | 167 for a small predicted gain, 61 because both placements were the same, 54 because they were measured on another day |
| Executed circuits identified; bit order and noiseless output | 108 of 108 |
| Circuits with more than half of the shots on one outcome (the script would stop) | none |
| Analysis files | `pubs.csv`, `pairs.csv`, `summary.json` |

| Scored minus greedy placement, 54 pairs | Value |
|---|---:|
| Hellinger fidelity, primary | +0.0118 [+0.0093, +0.0142] |
| By day | +0.0111, +0.0100, +0.0142 |
| Predicted, raw | +0.0128 |
| Predicted, fair reference (83%) | +0.0107 |
| Linear score, secondary | +0.0699 [+0.0546, +0.0852] |

- **This is not evidence for the placement.** The simulator uses the same calibration that chose the circuits, so it has to confirm the prediction. The run shows that the preparation, the checks and the analysis work.
- **All three simulated days use one calibration.** Real days will differ, and so will the number of circuits that qualify.

**What the owner must approve, in this order**

1. The freeze tag `v0.2-results` ([`FREEZE_v0.2.md`](FREEZE_v0.2.md), section 6). The script refuses to send without it.
2. A look at the day's plan on the live calibration. This reads the calibration and sends nothing:
   `python scripts/hw3_run.py --day 1 --backend ibm_fez`
3. **Each job separately, one per day:**
   `python scripts/hw3_run.py --day 1 --backend ibm_fez --owner-approves-submission`
4. After it has run: `python scripts/hw3_run.py --fetch JOB_ID`, and the real QPU-seconds before day 2. After the last day: `python scripts/hw3_analyse.py`

---

## 21. Pairs, worst case, and how a small gain is read (added 28 December 2026, before anything was submitted)

Sections 10 to 20 are unchanged. This section adds to them. Where it is more specific, it is the rule.

### 21.1 The design is adopted

**54 different circuits, each measured once in both placements, in three jobs of 18 pairs on `ibm_fez`.** Power 96% for about 135 of the 552 QPU-seconds left. The first design, 14 circuits on three days, has 71% and is dropped (section 11).

**`ibm_kingston` stays out, on evidence:** on its calibration of 27 December 2026 **none of the 599 candidate circuits** reached the predicted gain of 0.05, and on the days from 20 December at most 1 of the 59 test-set circuits did (section 12, `power_circuits.csv`, `power_daily.csv`).

### 21.2 Both placements of a circuit run in one job, next to each other

The plan had this already (section 17). It is now enforced. `require_pairs` in `scripts/hw3_run.py` stops the script before anything is sent if a pair is split, repeated or incomplete, and the analysis applies the same check to the job that ran. Which placement comes first is random.

### 21.3 What the pairs gain, and the worst case

| Scatter between jobs | Both placements in one job (**the plan**): scatter of one difference | Power | In different jobs: scatter | Power |
|---|---:|---:|---:|---:|
| As on the three hardware days, without the circuit that collapsed | 0.0141 | **96%** | 0.0309 | 53% |
| With that circuit (worst case) | 0.0548 | **22%** | 0.1003 | 10% |

- **The worst case stays at 22%.** That number already assumed pairs in one job: it comes from the three earlier days, on which both versions of a circuit ran in the same job. So making sure of the pairs protects the 96%. It does not raise the 22%.
- **What pairing prevents:** split pairs would have 53% power in the normal case and 10% in the worst one.
- **What pairing cannot cancel:** the two placements use different qubits. Drift that hits the whole device acts on both. A fault on one coupler acts on one of them. In the worst case the two versions did not fall together: on day 3 `rand_7_s1006` lost 0.43 with CANDOR and 0.18 with SABRE, in one job. The cause was not established ([`CASE_RAND7_S1006.md`](CASE_RAND7_S1006.md)).

**Variation inside a job is a separate risk, and pairing does not remove it.**

- It was never measured on its own: no circuit ran twice in one job. The scatter of 0.0141 contains it, so it is at most that large on those days. In those jobs the two versions of a circuit stood up to 10 places apart. Here they are neighbours, which leaves less time for drift between them.
- It is therefore part of the 96% already, and not an extra loss on top.
- **One fault can hit a whole arm.** The greedy placement puts most circuits of a day on the same few qubits (section 19). If one of their couplers degrades, all 18 greedy versions of that day suffer together, and the interval over circuits does not show it. The mean of each day is reported for this reason.

### 21.4 Two numbers that seem to disagree

| Number | What it is about |
|---|---|
| **About 83% of the predicted gain should survive** (section 14) | A *difference* between two placements. It shrinks because circuits are chosen on a day when their prediction is high |
| **ESP is optimistic in 94% of the cases, with a rank correlation of 0.94** ([`ESP_VALIDATION.md`](ESP_VALIDATION.md)) | The *level* of one route. ESP leaves out decoherence, so it promises too much for almost every route, by 0.160 on average |

They fit together. The optimism is nearly the same for both placements and mostly cancels in the difference: on real calibrations the placement gains +0.0359 in ESP and +0.0351 in simulated fidelity ([`REAL_CALIBRATION.md`](REAL_CALIBRATION.md)). The prediction this run is
compared with is not ESP either. It is the Hellinger fidelity from a density-matrix simulation that includes decoherence and readout errors. ESP only chooses the circuits. What can still be optimistic is that simulation: it knows nothing of crosstalk or of errors that the calibration misses.

### 21.5 How a gain below the prediction is read

Three explanations are possible, and each leaves a different trace:

| Explanation | Trace |
|---|---|
| The placement effect is not real | The interval of the gain reaches 0 |
| Regression to the mean, from choosing circuits by a high prediction | The gain falls short by no more than the fair reference allows (83%). The same routes, scored with the next calibration, lose a similar share |
| The model is optimistic | Both placements keep less than the predicted signal, and **the same share** of it. If the scored placement keeps a smaller share, the model overrates that placement in particular |

*Share of the signal* is the measured linear score divided by the predicted one, summed over all circuits of one placement. The ratio of the two shares gets a 95% bootstrap interval over circuits.

**The rule. The rows are checked in this order, and the first that applies is the answer:**

| # | Result | Reading |
|---:|---|---|
| 1 | The interval of the gain contains 0 or lies below it | **The effect is not shown to be real.** Neither optimism nor the choice of circuits may be used to explain this away |
| 2 | It reaches the raw prediction | No shortfall |
| 3 | It reaches the fair reference | Regression to the mean is enough |
| 4 | It lies below the fair reference, and the ratio of the shares lies below 1 | The effect is real but smaller. The model overrates the scored placement |
| 5 | It lies below the fair reference, the ratio does not lie below 1, and both shares are below 1 | The effect is real but smaller. The model is optimistic for both placements |
| 6 | Anything else | Not explained, and reported as such |

- `explain` and `signal_kept` in `scripts/hw3_analyse.py` apply this rule. The outcome of section 16 does not depend on it.
- **Limits.** Rows 3 to 5 can hold at the same time in truth; the rule names the simplest one that is enough. Row 5 cannot tell crosstalk from calibration errors that are too low.
- After the last job the coupler errors of the following days are read once, with `python scripts/hw3_devices.py --after`. The analysis then scores the executed routes again. This is reported next to row 3 and does not change the answer.

### 21.6 The dry run, repeated under the final design

**Simulation. Nothing was sent to IBM.** The three days ran again on 28 December 2026 with the check on pairs in place. The simulated counts and the executed circuits are the same as in section 20, to the last shot, so its table still holds. New are the check on pairs and the reading of section 21.5.

| Check | Result |
|---|---|
| Pairs whose two placements are in the same job, next to each other | **54 of 54** (18 a day) |
| Pairs split between jobs | **0** |
| Different circuits | 54 |
| Greedy placement first in its pair | 12, 9 and 7 of 18 |
| Reading by section 21.5 | Row 2, no shortfall: +0.0118 [+0.0093, +0.0142] reaches the raw prediction of +0.0128 |
| Share of the predicted signal kept | scored 1.150, greedy 1.145, ratio 1.004 [0.988, 1.020] |

- **Both shares are above 1 because the simulator is too kind.** The prediction counts the decoherence of qubits that wait. The simulator adds noise to gates only. On the nine circuits with 8 qubits the counts are 1.132 times the prediction, and 0.963 times a prediction without decoherence
  (`scripts/hw3_signal_check.py`, `results/hardware_v3/dry_run/signal_check.csv`). A real device has this decoherence, so the rule keeps 1 as its reference.
- **The ratio of the shares is 1 within its interval,** as it should be when the model treats both placements alike. Row 4 depends on this ratio only.

**The work stops here.** The next step is the owner's: the tag, the plan on the live calibration, then one approval per job (section 20).

---

## 22. The frozen router with block detection, and when the three jobs run (added 28 December 2026, before anything was submitted)

Sections 10 to 21 are unchanged. **Nothing has been sent to IBM.**

### 22.1 What the new default changes here

Block detection is part of the frozen configuration since 28 December 2026 (`DECISIONS.md` D-95). It can change a route only if the circuit contains a CX, RZ, CX block.

**It changes nothing in this run.** `circuits.json` was generated again and is the same file. None of the 599 QAOA candidates contains such a block. The dry run was repeated once with the new configuration, on the simulator of `ibm_fez`:

| Check | Result |
|---|---|
| Pairs whose two placements are in the same job, next to each other in the pub list | **54 of 54** (18 a day) |
| Different circuits | 54 |
| Plans, executed circuits and simulated counts against section 21.6 | The same, to the last shot. Only the time, the commit and the recorded configuration differ |
| Scored minus greedy placement, Hellinger fidelity | +0.0118 [+0.0093, +0.0142], as before. **Simulation,** not evidence for the placement |

The run therefore says nothing about block detection. It compares two placements, not two routers.

### 22.2 One sitting or three days?

**Question (owner, 28 December 2026).** The rule "one job per day" comes from the first design, which repeated the same circuits on three calibrations. The final design measures 54 different circuits once. Does spreading the jobs only add drift?

**Answer: the three jobs stay on three separate calibrations, on consecutive days. No outside constraint forces them apart. It is a choice, and the numbers favour it slightly.**

**Drift between jobs is not what drives the 22% worst case.** The scatter used in the power calculation is that of the *difference* inside a pair. Both placements of a circuit run in one job, so a change that hits both cancels, whether the jobs are a minute or a day apart. The 22% comes from a single circuit, `rand_7_s1006`, whose two versions
fell by different amounts inside one job (section 21.3). One sitting would not have prevented it. Each day's circuits are also planned on that day's calibration, so spreading does not make a plan stale.

**What differs between the two schedules is the share of the prediction that a calibration keeps.** On five days on record it was 104%, 81%, 66%, 90% and 52% (`ibm_fez`, section 14). One sitting draws this share once for all 54 circuits. Three days draw it three times. `scripts/hw3_schedule.py` simulates both 20,000 times (`results/hardware_v3/schedule.json`):

| Hellinger fidelity, 54 circuits | One sitting | Three days |
|---|---:|---:|
| Power, scatter as on the earlier hardware days without the collapsed circuit | 92% | **95%** |
| Middle 95% of the measured gain | +0.0030 to +0.0149 | +0.0038 to +0.0139 |
| Chance to measure less than half of the prediction | 16% | 11% |
| Power, scatter as on day 3 (worst case) | 21% | 21% |

- **The difference is small,** and it rests on five days. In the worst case there is none.
- **Enough circuits.** One sitting needs 54 circuits with a clear predicted gain on one calibration, a day needs 18. On eight days between 4 and 15 of the 59 test-set circuits qualified. Scaled to the 599 candidates that is 41 to 152, and on 2 of the 8 days fewer than 54. All days leave more than 18.
- **What the result can say.** All circuits of one calibration share a few couplers (section 19), and the interval over circuits does not show that. One sitting could not tell a general gain from one bad coupler on that day. Three days give three means that can be compared.
- **One sitting would be better** if the device could be used only once, or if the last job would miss the deadline of 15 January 2027. If a day is lost, the run ends with the jobs it has; section 4 allows an analysis on two.

**The rule is therefore unchanged:** one job per calendar day, on consecutive days as far as the queue allows. `scripts/hw3_run.py` refuses a second job on the same date.

**Decided by the owner on 29 December 2026, before anything was submitted: three days** (`DECISIONS.md` D-98). This approves the schedule and no job.


## 23. When job 2 is sent (added 30 December 2026, before the check it governs)

**Decided by the owner on 30 December 2026.** Sections 10 to 22 are unchanged. **This rule was made after the result of job 1 was known** (`HARDWARE_LOG.md`). It changes when job 2 runs, and not which circuits it takes or how they are analysed.

**Why a rule is needed.** All 18 greedy versions of job 1 ran on the same 16 qubits. If job 2 finds the same two-qubit errors, it repeats the same places on the chip with other circuits.

**The test** (`scripts/hw3_standing.py`). Each coupler that the greedy versions of job 1 used gets its percentile among all usable couplers of the chip, by reported two-qubit error, 0 being the best. The test value is the mean over these 16 couplers, weighted by the two-qubit gates job 1 ran on each.

| | Weighted percentile of greedy's couplers | Not weighted | Percentile of the 16 qubits |
|---|---:|---:|---:|
| At job 1 | 32.9 | 47.1 | 49.9 |
| 30 December, 10:43 IST | 32.9 | 47.1 | 49.9 |

**It has moved materially if the weighted value differs from job 1 by at least 10 points,** so if it is 22.9 or lower, or 42.9 or higher. The other two columns are reported and do not decide. The limit was set from the past and before the check: over the 16 full updates from 10 to 26 December the value moved by 10 points or more from one update to the next in 6, by a median of 5.0
(`results/hardware_v3/standing_history.csv`).

| When (IST) | Moved | Not moved |
|---|---|---|
| 30 December, about 20:00 | Send job 2 | Hold |
| 31 December, about 10:00 | Send job 2 | **Send job 2 anyway,** with the limitation below |

- **The limitation in the last case:** jobs 1 and 2 ran on one two-qubit calibration, so together they show that the gain is stable across sets of circuits, and not across conditions of the device.
- **What the test cannot see.** It uses the *reported* errors. The suspicion after job 1 is a fault that the calibration does not report. A move in the percentile says that the device was measured again and looks different there. It does not say that a hidden fault is gone.
- This approves job 2 under this rule. Job 3 needs its own approval.

### 23.1 How often IBM measures the two-qubit errors

- **Until 26 December: about once a day.** 16 full updates in a row, 20.7 to 41.8 hours apart, median 24.7 hours.
- **Since then: none.** The last full measurement was on 26 December at about 20:27 IST, 86 hours before the check of 30 December. The calibration record itself was renewed several times in this gap, with new readout errors only. So its date does not show the age of the two-qubit errors.
- **What this means for the design.** Three days were chosen so that the calibration would differ between them (section 22). That was a fair description of the device until 26 December, and it did not hold for this gap.

### 23.2 The scored placement does not look at readout

- Readout errors changed on 154 of 156 qubits between job 1 and 30 December (median 1.06% and 1.17%), and the two-qubit errors on none.
- **This is a limit of the scoring function and not only of this run.** It uses two-qubit errors alone. It can put a circuit on qubits with poor readout and see no cost, although Hellinger fidelity is directly sensitive to readout errors.
- **It did happen in job 1.** The scored versions had the worse mean readout error on 13 of 18 circuits, 1.50% on average against 1.31% for the greedy versions (`results/hardware_v3/job_1_readout.csv`). So better readout is not what made the scored placement win, and a score that includes readout might do better. That was not tested.

---

*Added 30 December 2026: the questions before every submission are in [`HARDWARE_CHECKLIST.md`](HARDWARE_CHECKLIST.md), the state of the campaign in [`HARDWARE_SCHEDULE.md`](HARDWARE_SCHEDULE.md). Nothing above is changed.*

---

## 24. Amendment: job 2 is sent on 30 December, and the rule changes for job 3 (added 30 December 2026, before job 2 was sent)

**Decided by the owner on 30 December 2026.** Sections 10 to 23 stay as they are above.

**The original rule, word for word (section 23):**

> **The test** (`scripts/hw3_standing.py`). Each coupler that the greedy versions of job 1 used gets its percentile among all usable couplers of the chip, by reported two-qubit error, 0 being the best. The test value is the mean over these 16 couplers, weighted by the two-qubit gates job 1 ran on each.

> **It has moved materially if the weighted value differs from job 1 by at least 10 points,** so if it is 22.9 or lower, or 42.9 or higher.

> | When (IST) | Moved | Not moved |
> |---|---|---|
> | 30 December, about 20:00 | Send job 2 | Hold |

**By its letter the rule said HOLD.** IBM measured the two-qubit errors again on 30 December. The value for greedy's old couplers went from 32.9 to 35.5, which is 2.6 points and under the limit of 10.

**The defect.** The rule measured the percentile of greedy's *previous* location. That answers "is the old place still bad". The question it was meant to answer is "will this job place circuits somewhere job 1 did not". With the new errors, greedy selects 16 starting qubits for the circuits of job 1, and none of them is among the 14 it started from in job 1. **So the purpose of the rule is met, while its wording is not.**

**What the decision rests on.** It was made from the state of the device only, before any outcome of job 2 was observed. It is the owner's recorded decision. The result of job 1 was known, as it was when section 23 was written.

**The rule for job 3 and any future run. It replaces the percentile test, which is no longer used:**

- **The test is whether the placement that each arm would select overlaps the previous job's.** Before a job is sent, the starting qubits of its planned circuits are compared with those of the previous job of this experiment, for each arm separately.
- **The overlap count is reported for both arms.** No overlap for greedy means that the job samples a new place under that arm. If there is overlap, the count goes to the owner, who decides.
- For job 2 on the calibration of 30 December, with the circuits of job 1: greedy shares 0 of 16 qubits with job 1, the scored placement 21 of 38. The counts for the circuits that were really sent are in [`HARDWARE_LOG.md`](HARDWARE_LOG.md).

**What the two arms use of the calibration** (`candor/placement.py`). Section 12 says that greedy uses the error rates only to settle ties. That is correct, and it understates the effect:

| | Greedy placement | Scored placement |
|---|---|---|
| **Data** | The mean two-qubit error of the couplers around a qubit | The two-qubit error of every single coupler |
| **Where it enters** | The first qubit goes to the best-connected site with the lowest mean error. 45 qubits of `ibm_fez` are equally well connected, so **the errors choose the start.** Later qubits go to the nearest free site, and equal distances are settled by the same mean | One candidate from every qubit of the device, plus the greedy placement. Each is charged the errors of the cheapest path and coupler for every gate. The lowest total wins |
| **Not used by either** | Readout errors, T1, T2, one-qubit errors | The same |

- With all errors set equal, greedy gives another placement for 18 of the 18 circuits of job 1.
- `best_region` in `candor/hardware.py`, which cuts out a low-noise part of the chip, plays no role. The frozen configuration has `region=False`, and this series hands the placements to the router.
- **So this experiment compares a coarse use of the calibration with a fine-grained one.** It does not compare "no calibration" with "calibration".

## 25. Outcome on two jobs (added 31 December 2026)

Job 3 is blocked and gets no date: greedy would start on the same 15 qubits as in job 2. By section 16 the analysis is the same on the jobs that ran, with lower power. The owner decided on 31 December to analyse the two jobs.

- **Outcome by section 16: the scored placement helps,** +0.0501 [+0.0328, +0.0675] over 36 circuits, +0.0300 predicted.
- **The gain comes from avoiding one poor place in each job** and does not show better placement in general. The split by the coupler with 11.6% error, the evidence and the limits are in [`HARDWARE_LOG.md`](HARDWARE_LOG.md), last section. They were not planned.

## 26. When job 3 is asked for (added 31 December 2026, before the first check)

**Decided by the owner on 31 December 2026, after the result of jobs 1 and 2 was known.** It replaces the rule for job 3 in section 24. Until 2 January the device is checked every day (`scripts/hw3_job3_check.py`). The owner is asked only if both conditions hold:

- **(a) A new place.** IBM measured the two-qubit errors again after job 2 (at least 100 of 176 couplers changed), and greedy starts on no qubit that it started on in jobs 1 or 2.
- **(b) A place that is clean by calibration.** No coupler that the 18 greedy circuits would use has a reported error above 0.80%.

If only (a) holds, greedy has moved onto another bad coupler. The job would repeat job 2, so the owner is not asked. If the conditions do not both hold by the end of 2 January, job 3 does not happen.

**Where the 0.80% comes from:** the worst coupler in 17 of the 18 greedy circuits of job 1. The 18th circuit used one with 2.5%, so job 1 as a whole would not have met condition (b).

**What to expect.** Circuits enter a job only with a predicted gain of at least 0.05 in ESP. On a clean place greedy leaves less to gain, so fewer circuits qualify. The check therefore also counts how many of the 18 circuits can be found. The rule for choosing circuits is not relaxed.

### Outcome (2 January 2027)

**Job 3 does not happen.** The conditions were checked on 31 December, 1 January and 2 January and never held together ([`HARDWARE_SCHEDULE.md`](HARDWARE_SCHEDULE.md), `results/hardware_v3/job_3_checks.csv`). On 2 January (a) held for the first time: greedy shared no starting qubit with jobs 1 and 2. But 12 of its 18 circuits would have used a coupler above 0.80%, the worst at 1.44%. The limit was not relaxed. The analysis stays on two jobs.

**A weakness of this rule.** Circuits enter a job only if the model predicts a gain, and the model predicts more when greedy uses a coupler that is reported as bad: in job 2 it was +0.0582 in Hellinger fidelity with such a coupler and +0.0067 without. So the choice of circuits works against condition (b).
