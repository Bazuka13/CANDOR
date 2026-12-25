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
