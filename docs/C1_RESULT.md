# C1: does a noise-weighted heuristic finish more searches?

**25 December 2026. Simulation only.** β = 10, budget 20,000 states, nothing tuned.

## Verdict

1. **Admissible.** 0 violations in every state checked.
2. **It barely changes the completion rate:** 252 to **255** of 418, or +0.7 points [0.0, +1.7]. The interval
   touches zero.
3. **C1 does not earn a place in the paper as a contribution.** One sentence is enough: a device-wide noise-weighted
   bound is valid, saves about 5% of the states, and does not move the completion boundary.

## What was changed

The search needs a lower bound on the cost still to pay. The existing one counts each SWAP still needed as 1:

- **Old (`"hop"`, still the default):** h = max distance − 1
- **New (`"noise"`):** h = (max distance − 1) × (1 + β × ε_min)

The maximum is over the gates that are ready now. ε_min is the lowest error over every coupler the search may use,
which here is the whole device. Both are available through `route(..., heuristic=...)`.

## Admissibility, checked first

The argument is short: at least (max distance − 1) more SWAPs are needed, and none can cost less than
1 + β × ε_min. `scripts/check_c1_admissibility.py` tested it by computation before anything else was run.

| Check | Instances | States | Above the true cost | Consistency violations |
|---|---|---|---|---|
| Every reachable state, 5-9 qubit devices, β = 5 and 10 | 400 | 523,662 | **0** | **0** |
| Every state along the route found, 212-circuit sample | 258 | 1,561 | **0** | not checked |

- The first check is exact: the true remaining cost was computed for every state, with all SWAPs allowed.
- The second covers every row whose default search finished, including 6 rows that need no routing. It compares
  with the least cost **for the restricted SWAP set** the search uses, so it is the weaker of the two.
- `tests/test_noise_heuristic.py` keeps a smaller version of the check in the test suite.

## Completion rate (primary metric)

| | Pairs | Finished, old | Finished, new | Change |
|---|---|---|---|---|
| **All** | 418 | 252 (60.3%) | **255 (61.0%)** | **+0.7 points [0.0, +1.7]** |
| QAOA, 8 qubits | 60 | 60 | 60 | 0 |
| QAOA, 10 qubits | 60 | 17 | 18 | +1.7 [0.0, +5.0] |
| Random, 6 qubits | 60 | 54 | 55 | +1.7 [0.0, +5.0] |
| Random, 7 qubits | 58 | 46 | 47 | +1.7 [0.0, +5.2] |
| Random, 8 qubits | 58 | 35 | 35 | 0 |
| Random, 9 qubits | 58 | 25 | 25 | 0 |
| Random, 10 qubits | 60 | 11 | 11 | 0 |
| QFT, 5 and 6 qubits | 4 | 4 | 4 | 0 |

No search that used to finish stopped finishing. That is expected: a higher valid bound can only rule out more
states.

## Search effort and route quality

| Rows | Measure | Result |
|---|---|---|
| Both finished (252) | States expanded | Fewer on 167, equal on 85, more on 0. Median ratio **0.95** |
| Both finished (252) | Route cost and SWAPs | **Identical on all 252**, as it must be |
| Both finished (252) | ESP | Higher on 3, equal on 249 (equal-cost routes with a different gate order) |
| Both fell back (163) | SWAPs | Fewer on 63, equal on 31, more on 69. Mean −0.09 [−1.39, +1.42] |

On fallback rows the bound changes which state greedy receives, and the result moves in both directions with no
average gain.

## The three rows that now finish

| Circuit | Calibration | SWAPs: old | new | SABRE | t\|ket⟩ | ESP: old | new | SABRE | t\|ket⟩ |
|---|---|---|---|---|---|---|---|---|---|
| `qaoa_10_s200` | 0 | 8 | **8** | 16 | 18 | 0.229 | **0.229** | 0.087 | 0.090 |
| `rand_6_s2019` | 1 | 28 | **10** | 13 | 14 | 0.137 | **0.584** | 0.507 | 0.490 |
| `rand_7_s2120` | 0 | 10 | **10** | 12 | 12 | 0.470 | **0.470** | 0.459 | 0.442 |

All three beat both baselines on SWAPs and ESP. **Only one of them is a new win.** On the other two the old search
had already found the same route and ran out of budget before confirming it. All three needed more than 18,000 of
the 20,000 states, so they were at the edge of the budget already.

This agrees with the reason for trying C1: rows that finish tend to be wins and not losses. There are only too few
of them.

## Why the effect is small

One good coupler anywhere on the device sets ε_min for every circuit:

| Calibration | Old bound counts a SWAP as | New bound counts it as | Median SWAP really costs |
|---|---|---|---|
| 0 | 1 | 1.031 | 1.114 |
| 1 | 1 | 1.026 | 1.107 |

The new bound closes about a quarter of that gap. It also leaves the larger gap alone: along finished routes the
bound averages 59% of the true remaining cost, up from 57%, because it only looks at the hardest gate that is
ready now and ignores every later gate.

## Follow-ups, none started

1. **A tighter ε_min.** Take the minimum over couplers near the qubits concerned, or price the cheapest path for each
   gate. This is the obvious next step for C1. Each version needs its own admissibility argument, because a route
   may leave a region to use a better coupler.
2. **A bound that sees the remaining gates.** The table above suggests this is the larger of the two gaps. TOQM's
   bound is a maximum over all remaining gates ([R6]).
3. **The fallback** is where the measured loss is (`docs/FALLBACK_ANALYSIS.md`), and it comes before either of these.

For scale, dropping the noise cost entirely (β = 0) finishes 273 of 418, because a SWAP then costs exactly what the
bound counts (`docs/COST_FUNCTION_EXPERIMENT.md`).

Data: `results/c1/`. Reproduce with `python scripts/check_c1_admissibility.py`,
`python scripts/run_search_variants.py c1` and `python scripts/analyse_c1.py`.

---

**Added on 27 December 2026.** The ESP values in this document were later checked against density-matrix simulation. ESP is too optimistic, it ranks circuits correctly, and it overstates the gain from error rates in
the routing cost (β). See [`ESP_VALIDATION.md`](ESP_VALIDATION.md). Nothing above was changed.
