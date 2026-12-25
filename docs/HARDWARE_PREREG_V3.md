# Third hardware series: does the noise-weighted cost matter on a real device?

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
