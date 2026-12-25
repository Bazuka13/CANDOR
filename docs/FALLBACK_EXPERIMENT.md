# Can the greedy fallback be improved cheaply? A pre-registered test

**Sections 1 to 7 were written and committed on 25 December 2026, before any run. Results are added below them
and do not change them.** Everything here is simulation on synthetic calibration data.

This is engineering on one part of the router. **Neither intervention is a contribution of this project, and
nothing here is claimed to be new.**

## 1. The problem

On the 212-circuit sample (418 pairs with at least one two-qubit gate), against SABRE and t|ket⟩ from the same
starting placement (`docs/FALLBACK_ANALYSIS.md`):

| Rows | Pairs | Mean SWAPs vs SABRE | Share of excess | vs t\|ket⟩ | Share of excess |
|---|---|---|---|---|---|
| Search finished | 252 | −1.69 | −28% | −2.02 | −48% |
| Fallback | 166 | +11.81 | 128% | +9.44 | 148% |
| All | 418 | **+3.67** [+1.91, +5.77] | | **+2.53** [+0.87, +4.43] | |

- On fallback rows the greedy completion adds 71% of the SWAPs, at 1.32 per gate against SABRE's 0.75.
- The search hands greedy a state with 35% of the two-qubit gates done. The same open list holds one with 69%.
- All of the excess is on random circuits, and the 10-qubit ones contribute most.

So the poor overall number comes from the greedy completion and from what it is given, not from the A\* search.

## 2. Intervention A: which state is handed over

When the budget of 20,000 states runs out, one state from the open list is completed greedily. Only the choice of
that state changes. The search and the greedy routine stay as they are.

| Policy | Name in the code | State chosen |
|---|---|---|
| (a) | `lowest-h` | Lowest h, then lowest g. **The current rule** |
| (b) | `most-gates` | Most two-qubit gates completed, then lowest g |
| (c) | `lowest-f` | Lowest g + h, with h the **largest** (distance − 1) over all remaining two-qubit gates |
| (c-sum) | `lowest-f-sum` | Lowest g + h, with h the **sum** of (distance − 1) over all remaining two-qubit gates |
| (d) | `best-finish` | Complete the top k states of (b)'s ranking greedily and keep the cheapest whole route |

- **(c) is run in two forms** because "h over the whole remaining circuit" can mean the largest term or the sum.
  Both were fixed here, before the run, and both are reported.
- **"Cheapest" in (d)** is the search's own cost, the sum of 1 + β × error over all SWAPs of the route.
- **k = 100.** One greedy completion should take a few milliseconds, so 100 of them should stay well below the few
  seconds the search takes. This is a guess about running time. It was not chosen by looking at route quality, no
  other k is tried, and its real cost is measured.
- Remaining ties go to the state that was generated first.

## 3. Intervention B: a tighter bound for the search

The current h is the largest (distance − 1) over the gates that are **ready now**. B takes it over **all remaining**
two-qubit gates (`heuristic="remaining"`). The current h stays the default and stays available.

**This idea is TOQM's, not ours** (Zhang et al., ASPLOS '21, DOI 10.1145/3445814.3446706, [R6]). It is attributed in
`docs/REFERENCES.md` and in the related-work notes whether or not it is adopted.

**Why it should be valid.** Every remaining gate has to run, and it needs at least (distance − 1) more SWAPs, each
costing at least 1. The largest of these is a lower bound. It is never below the current h, because the ready gates
are among the remaining ones.

**Checked first, before B is run on the sample:**

1. Every reachable state of 400 small instances whose true remaining cost is computed exactly.
2. Every state along the route found, for each of the 212-circuit rows where the default search finishes.

One state with h above the true remaining cost stops B.

## 4. What is run

| Run | Search | Hand-over |
|---|---|---|
| Current | current h | (a) |
| A alone | current h | (b), (c), (c-sum), (d) |
| B alone | all remaining gates | (a) |
| Combined | all remaining gates | the best A policy |

- All 212 circuits on both calibration samples: 424 rows, 418 non-trivial. β = 10, 20,000 states, same placement.
- The best A policy is the one with the lowest all-rows mean SWAP count. If two are within 0.05, the faster one.
- One search serves every policy, because the policy acts only after the search has stopped. The other policies
  under B therefore cost nothing extra. They are reported, but they are not candidates.
- Every route must pass `check_physical_circuit` and `check_unitary_transpiled`. Where a circuit touches more than
  10 device qubits, that check does not run and `check_states_transpiled` is used, as in the earlier runs.

## 5. Metrics

1. **Primary:** mean and median SWAP difference against SABRE (level 0, `decay`, CANDOR's placement) and against
   t|ket⟩ (SWAPs only, CANDOR's placement), over **all 418 pairs**, with 95% intervals. The baselines do not
   change, so the improvement is the paired change in CANDOR's own SWAP count.
2. **Secondary:** completion rate; the same differences on fallback rows; SWAPs per gate added by greedy; routing
   time. By family and width, with random circuits at 10 qubits always shown.
3. **Guard:** the 252 rows the current search finishes. Reported every time.

Intervals are the cluster bootstrap used so far: 2,000 resamples, seed 20261222, by circuit and by distinct
problem, the wider one quoted. Routing time is measured in a separate pass, one process at a time, on every tenth
circuit of the seed list and calibration sample 0. It covers search, hand-over and completion.

## 6. Criteria, fixed before the run

**An intervention is worth keeping if all four hold:**

1. The all-rows mean falls by **at least 1.0 SWAP per pair**, and the interval of the change is entirely below 0.
   That is about a quarter of the +3.67 gap to SABRE.
2. Total routing time rises by **no more than 50%**. A router that is 50% slower could have searched 50% more
   states instead.
3. The guard holds: none of the 252 rows stops finishing, and their mean SWAP count does not rise.
4. Every route is verified.

**B is added on top of the best A policy** only if that lowers the all-rows mean by at least a further 0.25, with
the interval below 0, and points 2 to 4 hold against the best A policy alone.

**If an intervention improves the mean and breaks the guard or the time limit,** the trade-off is reported and no
winner is chosen silently.

**How the result will be worded**, separately for SABRE and t|ket⟩:

| All-rows mean difference of the recommended configuration | Wording |
|---|---|
| Interval entirely below 0 | CANDOR adds fewer SWAPs on average |
| Interval contains 0 | The overall gap is closed: no detectable difference |
| Interval entirely above 0 | The gap is narrowed, not closed |

**Failure:** no A policy and no combination passes point 1. Then the fallback cannot be fixed cheaply, nothing is
changed, and the paper reports the boundary as measured.

Nothing is re-run with another k, β, budget, seed or metric after the results are seen.

## 7. What we expect, and what we already know

**Prediction: (d) wins, with (b) close behind.** (d) cannot cost more than (b), because (b)'s choice is among its 100.
From the 69% state, 8.7 SWAPs are spent and about 8 gates remain. At greedy's 1.32 SWAPs per gate the route would
have about 19.5 SWAPs, against 31.5 now and 19.7 for SABRE. The real gain should be smaller, because the gates left
over are the hard ones. We expect (c) to do little, since a single largest term says almost nothing about how
much circuit is left, and (c-sum) to fall between (c) and (b).

**B on its own should do little for the all-rows mean.** It may finish a few more searches, and each state costs
more to evaluate.

**This is not a blind test:**

- The numbers in section 1 come from the same 212 circuits, and they are why these interventions were chosen.
- How far the furthest open state had got was measured. What greedy makes of it was not.
- Plain greedy from the start averages 29.2 SWAPs on the fallback rows.
- The best of five policies on one sample looks slightly better than it is. The result is therefore also shown for
  each calibration sample on its own.

---

# Results, added 26 December 2026

Everything above this line is as committed on 25 December, before the run.

## 8.1 A change to the timing measurement, decided before measuring again

One timing pass was planned. In that pass, `hop` + `best-finish` took **1.96 times** as long as the current router,
which would break the 1.5 limit of section 6. One cell is responsible: `rand_7_s1016` took 17.0 s there, and between
1.7 and 4.3 s in the other nine configurations. The same policy took 1.8 s on that circuit with the other search,
where it does the same extra work. This looks like a stall of the laptop, but dropping the value would favour the
policy with the best routes.

**So the whole pass is repeated twice, over all ten configurations, and the median of the three passes is used for
every circuit and configuration.** This was committed before the second pass was run. The first pass stays in
`timing.csv`, and its ratio is reported next to the final one. Nothing else in sections 1 to 7 changes.

**What the repeats showed.** The stalled cell took 2.0 s and 1.6 s in the second and third pass. The ratio for
`hop` + `best-finish` was 1.96, 1.16 and 1.10 in the three passes, and is **1.10** with the medians.

## 8.2 Every configuration

All 418 pairs, same placement, simulation. SWAPs added, CANDOR minus the baseline, mean [95% interval]. Negative
favours CANDOR. "Current" is what every earlier result used.

| Search | Hand-over | Mean SWAPs | vs SABRE | vs t\|ket⟩ | Change against current | Time | Criteria |
|---|---|---|---|---|---|---|---|
| current h | (a) `lowest-h`, **current** | 15.62 | +3.67 [+1.91, +5.77] | +2.53 [+0.87, +4.43] | | 1.00 | |
| current h | (b) `most-gates` | 12.02 | +0.06 [−0.97, +1.27] | −1.08 [−2.02, −0.01] | −3.61 [−4.65, −2.67] | 0.98 | met |
| current h | (c) `lowest-f` | 17.92 | +5.96 [+3.84, +8.34] | +4.82 [+2.83, +7.09] | **+2.29** [+1.46, +3.16] | 1.14 | **not met: worse** |
| current h | (c-sum) `lowest-f-sum` | 12.44 | +0.48 [−0.72, +1.87] | −0.66 [−1.78, +0.58] | −3.19 [−4.12, −2.35] | 1.14 | met |
| current h | **(d) `best-finish`** | **10.65** | **−1.31 [−2.08, −0.41]** | **−2.45 [−3.16, −1.67]** | **−4.98 [−6.37, −3.78]** | 1.10 | **met, best** |
| all remaining gates | (a), **B alone** | 14.13 | +2.17 [+0.69, +3.95] | +1.03 [−0.34, +2.65] | −1.50 [−2.26, −0.85] | 1.07 | met |
| all remaining gates | (b) | 12.05 | +0.09 [−0.94, +1.30] | −1.05 [−1.99, +0.01] | −3.58 [−4.63, −2.68] | 1.13 | not a candidate |
| all remaining gates | (c) | 17.02 | +5.07 [+3.07, +7.32] | +3.93 [+2.07, +6.12] | +1.40 [+0.52, +2.36] | 1.22 | not a candidate |
| all remaining gates | (c-sum) | 12.66 | +0.70 [−0.57, +2.16] | −0.44 [−1.62, +0.86] | −2.97 [−3.85, −2.17] | 1.23 | not a candidate |
| all remaining gates | (d), **combined** | 10.66 | −1.30 [−2.06, −0.44] | −2.44 [−3.16, −1.65] | −4.97 [−6.33, −3.79] | 1.18 | met, see 8.4 |

The median difference is 0 for every configuration except the two with (d), where it is −1.00 [−1.00, 0.00] against
SABRE and −1.00 [−2.00, −0.50] against t|ket⟩.

**Correctness.** All 424 rows of all ten configurations passed `check_physical_circuit`, and all passed
`check_unitary_transpiled` or, above 10 device qubits, `check_states_transpiled`. The rows of the current router are
identical to the published ones.

**Guard.** On the 252 rows the current search finishes, no configuration stops finishing and the mean SWAP count does
not change. The differences there stay at −1.69 against SABRE and −2.02 against t|ket⟩. So no configuration trades
finished rows for a better average.

## 8.3 Where the change is

Fallback rows (166), and random circuits at 10 qubits (60 pairs, 49 of them fallback):

| Search, hand-over | Fallback vs SABRE | Fallback vs t\|ket⟩ | Random 10q vs SABRE | Random 10q vs t\|ket⟩ | Gates done at hand-over | Greedy SWAPs per gate |
|---|---|---|---|---|---|---|
| current, (a) | +11.81 [+8.73, +15.13] | +9.44 [+6.62, +12.50] | +15.18 [+11.55, +18.57] | +12.10 [+8.87, +15.17] | 35% | 1.32 |
| current, (b) | +2.73 [+0.96, +4.83] | +0.36 [−1.12, +2.02] | +6.85 [+4.22, +9.52] | +3.77 [+1.77, +5.82] | 69% | 1.68 |
| current, (c) | +17.58 [+14.71, +20.87] | +15.21 [+12.52, +18.24] | +18.50 [+14.30, +22.25] | +15.42 [+11.62, +19.12] | 29% | 1.66 |
| current, (c-sum) | +3.79 [+1.52, +6.37] | +1.42 [−0.54, +3.64] | +9.32 [+6.18, +12.42] | +6.23 [+3.82, +8.63] | 56% | 1.31 |
| **current, (d)** | **−0.72 [−2.00, +0.70]** | **−3.10 [−4.15, −1.93]** | **+2.58 [+1.12, +4.17]** | **−0.50 [−1.57, +0.65]** | 64% | 1.07 |
| remaining, (a) | +8.05 [+5.37, +11.03] | +5.67 [+3.27, +8.32] | +13.42 [+9.38, +17.47] | +10.33 [+7.02, +13.75] | 43% | 1.31 |
| remaining, (d) | −0.70 [−2.01, +0.75] | −3.07 [−4.17, −1.88] | +2.57 [+1.32, +3.90] | −0.52 [−1.63, +0.65] | 61% | 1.09 |

The last two columns cover the rows each search leaves unfinished: 166 with the current h, 155 with the other.

`best-finish` with the current search, all pairs, by family and width:

| | Pairs | vs SABRE: before | after | W / T / L | vs t\|ket⟩: before | after | W / T / L |
|---|---|---|---|---|---|---|---|
| QAOA, 8 qubits | 60 | −4.48 | −4.48 [−5.07, −3.88] | 60 / 0 / 0 | −5.33 | −5.33 [−6.05, −4.63] | 59 / 1 / 0 |
| QAOA, 10 qubits | 60 | −3.17 | −5.73 [−6.59, −4.58] | 57 / 3 / 0 | −4.13 | −6.70 [−7.67, −5.43] | 59 / 1 / 0 |
| QFT | 4 | −2.25 | −2.25 [−3.50, −1.00] | 4 / 0 / 0 | −2.50 | −2.50 [−4.00, −1.00] | 4 / 0 / 0 |
| Random, 6 qubits | 60 | +0.88 | −0.60 [−0.93, −0.32] | 20 / 40 / 0 | +0.70 | −0.78 [−1.23, −0.40] | 24 / 34 / 2 |
| Random, 7 qubits | 58 | +2.52 | −0.53 [−0.86, −0.28] | 19 / 38 / 1 | +2.48 | −0.57 [−0.98, −0.21] | 19 / 37 / 2 |
| Random, 8 qubits | 58 | +6.91 | −0.33 [−0.69, +0.02] | 19 / 33 / 6 | +5.98 | −1.26 [−2.26, −0.53] | 27 / 29 / 2 |
| Random, 9 qubits | 58 | +8.47 | +0.10 [−0.78, +1.10] | 19 / 25 / 14 | +6.48 | −1.88 [−2.97, −0.88] | 29 / 22 / 7 |
| **Random, 10 qubits** | 60 | +15.18 | **+2.58 [+1.12, +4.17]** | 14 / 11 / 35 | +12.10 | −0.50 [−1.57, +0.65] | 31 / 15 / 14 |
| All random | 294 | +6.81 | +0.26 [−0.16, +0.71] | 91 / 147 / 56 | +5.56 | −0.99 [−1.38, −0.63] | 130 / 137 / 27 |
| **All** | 418 | +3.67 | **−1.31 [−2.08, −0.41]** | 212 / 150 / 56 | +2.53 | **−2.45 [−3.16, −1.67]** | 252 / 139 / 27 |

**The average against SABRE is carried by QAOA.** On random circuits as a group there is no detectable difference,
and at 10 qubits CANDOR is still clearly behind.

**On its own calibration sample,** `best-finish` gives −1.27 [−2.06, −0.37] and −1.34 [−2.12, −0.47] against SABRE, and
−2.43 [−3.15, −1.59] and −2.47 [−3.20, −1.65] against t|ket⟩. It has the lowest mean on both.

**Depth falls too, on average.** On the 166 fallback rows `best-finish` gives 8.5 fewer layers than the current rule
[−10.4, −6.8] and 7.7 fewer two-qubit layers [−9.1, −6.4]. It is deeper on 24 of them, including `qaoa_10` in the
README's table (17 → 22 layers, 15 → 12 SWAPs), because the rule compares routes by SWAP cost and not by depth.

## 8.4 Verdict against section 6

1. **The success criterion is met.** `best-finish` lowers the all-rows mean by 4.98 SWAPs (at least 1.0 was needed, with
   an interval below 0), costs 10% more time (50% allowed), holds the guard, and every route is verified.
2. **Bound B is valid, but it is not added.** On top of `best-finish` it changes the mean by +0.01 [−0.11, +0.13], where a
   further −0.25 was needed. It finishes more searches (263 of 418 against 252), but `best-finish` already repairs
   those rows.
3. **The wording that applies, against both SABRE and t|ket⟩: "CANDOR adds fewer SWAPs on average".** Before, the loss
   on average was +3.67 and +2.53.

**Recommendation: freeze the current search (`heuristic="hop"`) with `handover="best-finish"`, k = 100.** This is an
engineering fix. It is not a contribution and is not claimed as new.

## 8.5 How the prediction did

- **Right:** (d) won, and (c-sum) fell between (c) and (b).
- **Wrong about (b):** it is not close behind. It leaves 1.37 more SWAPs per pair than (d).
- **Wrong about (c):** we expected little change, and it made routes worse.
- **Wrong about B alone:** we expected little. It lowered the mean by 1.50 and meets the criteria on its own.
- **The estimate of 19.5 SWAPs on fallback rows** was close for (d), which averages 19.0. SABRE averages 19.7.

## 8.6 Limits

- **Effort is not equal.** `best-finish` completes up to 100 routes and keeps the best, after a search of seconds.
  SABRE runs here with 5 trials and t|ket⟩ once. The comparison is between routers at these settings, not at
  equal running time.
- **The winner of five policies was chosen on the circuits it is reported on.** No fresh circuits were used. A margin
  of 1.37 SWAPs over the runner-up, on both calibration samples, makes a lucky pick unlikely but does not exclude it.
- **The result holds for CANDOR's placement, which all routers were given.** Against SABRE on its *own* placement,
  `best-finish` averages **+0.90 SWAPs [−0.03, +1.93]** over all pairs: no detectable difference, leaning towards
  SABRE. On random circuits SABRE is clearly ahead there (+2.62 [+1.98, +3.32]). Before the change the average was
  +5.88. This comparison was not pre-registered (`results/freeze_v0.2/headline.csv`).
- **A fallback row is still a fallback row.** It has no A\* guarantee, and the search still does not finish on 166 of
  418 pairs.
- Simulation only, on one synthetic 68-qubit device, up to 10 qubits.

Data: `summary.csv`, `comparisons.csv`, `adding_b.csv`, `timing.csv`, `admissibility.csv` and `config_*.csv` in
`results/fallback_experiment/`, from `scripts/run_fallback_experiment.py` and `scripts/analyse_fallback_experiment.py`.
