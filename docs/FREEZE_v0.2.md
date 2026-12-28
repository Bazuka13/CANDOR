# Freeze v0.2: the configuration of the paper

**Status: prepared on 26 December 2026, numbers updated on 27 December 2026, NOT TAGGED.** The tag is the owner's decision. Section 6 has the exact command.

All numbers here are simulation. Section 2 says for each table whether the calibrations are real or synthetic.

## 1. The configuration

These are the defaults of `candor.route()`. They are stored as `FROZEN_V0_2` in `candor/pipeline.py`, and
`tests/test_fallback_policies.py` fails if a default moves away from them.

| Setting | Value | Why |
|---|---|---|
| Method | `A*-noise+comm` | Noise-weighted SWAP cost, commutation-relaxed order |
| Heuristic (`heuristic`) | `"hop"`: largest (distance − 1) over the gates that are ready | The tighter bounds are valid but bring nothing on top of the new fallback |
| Fallback selection (`handover`) | `"best-finish"`: complete the 100 open states with the most two-qubit gates done, keep the cheapest route | Best of five pre-registered rules ([`FALLBACK_EXPERIMENT.md`](FALLBACK_EXPERIMENT.md)) |
| k for that rule (`BEST_FINISH_K`) | 100 | Fixed before the fallback experiment. The effort grid later measured 1, 5 and 20 as well, and nothing was chosen from it |
| `beta` | 10 | The owner's decision. Chosen by a rule written before the run, on ESP with synthetic calibrations: +0.0060 [+0.0038, +0.0085] on the development set, +0.0076 [+0.0049, +0.0104] on the independent one. **On real calibrations the gain in simulated fidelity cannot be told from zero** (+0.0005 [−0.0011, +0.0019]) |
| `weight` | 1.0 | Above 1 the search loses its guarantee |
| `restrict_swaps` | `True` | Only SWAPs that touch a waiting gate are considered |
| `max_nodes` | 20,000 | The only bound on the search. No time limit |
| `merge_blocks` | `False` | Detection of CX, RZ, CX blocks, added on 28 December 2026 as an option. The routes of the frozen configuration do not change |
| `placement`, `region` | `"greedy"`, `False` | The owner kept this placement on 27 December 2026 (section 5). Full 68-qubit device |

**Seeds.** The 212 development circuits and their seeds are in `results/expanded_matrix/seed_list.csv`, routed on
calibration seeds 0 and 1 of `heavy_hex(3, 3)`. The 212 circuits of the first test set are in `results/fresh_set/seed_list.csv`, routed on calibration seeds 2 and 3. The 210 held-out circuits and the 5 deterministic ones of the independent
test set are in `results/independent_set/seed_list.csv`, routed on calibration seeds 4 and 5 and on the snapshots of `ibm_fez` and `ibm_kingston`.
The scripts refuse to run if a circuit no longer matches its hash in those lists. Bootstrap seed: 20261222, 2,000 resamples. SABRE seed 42, 5 trials.

**Environment.** `requirements.lock.txt` on Python 3.12. The t|ket⟩ rows also need `pytket` 2.18.6, which is not in
the lock file.

## 2. Final headline numbers

**Quote these together or not at all.** The configuration was fixed on the development set and then run once on the independent test set ([`INDEPENDENT_TEST_SET.md`](INDEPENDENT_TEST_SET.md)).
The first test set (26 December, −1.33 SWAPs) is no longer the headline, because 53 of its 60 QAOA graphs repeat development graphs.

**2.1 The central claim, in two parts.** In the **routing**, commuting gates pay and error rates do not. In the **placement**, error rates pay.

- **Routing:** commutation saves 2.81 SWAPs per circuit [−3.66, −2.06]. Without it CANDOR is behind SABRE by 1.15 [+0.72, +1.63], on QAOA by 1.75 [+0.72, +2.88]. β = 10 brings +0.0005 [−0.0011, +0.0019] in simulated fidelity.
- **Placement:** +0.0351 [+0.0288, +0.0424] in simulated fidelity.
- **Independent test set:** the QAOA lead over SABRE is −6.87 [−8.18, −5.60], against −5.11 in development.

**Limits, to be quoted with it:**

- **It depends on how the circuit is written.** The lead above needs every RZZ interaction as one gate. Written as CX, RZ, CX, the QAOA lead falls from −6.87 [−8.18, −5.60] to −0.89 [−1.54, −0.17]: 13% [2%, 24%] of it is left. From SABRE's placement CANDOR is then behind on QAOA (+1.00 [+0.38, +1.69]), and with own placements as well (+2.79 [+1.76, +3.92]).
- **An option that recognises the CX, RZ, CX block brings the lead back** (−6.88 [−8.21, −5.59], 100% [99%, 102%] of it). The idea is Shi et al.'s [R48] and Itoko et al.'s [R2, R3]. It is off by default and not part of the frozen configuration. Other ways of writing the interaction are still missed.
- **Random circuits lose:** +0.43 [+0.03, +0.86] SWAPs against SABRE from the same placement (synthetic calibrations; level on the two real ones).
- **44% of the searches hit the budget** (185 of 420). Those routes have no optimality guarantee.
- **Routing takes 243 times SABRE's median time.**
- **ESP is too optimistic in 94% of the cases,** though it ranks circuits well (rank correlation 0.94).

Error rates on the calibrations of `ibm_fez` and `ibm_kingston`:

| Where error rates are used (420 pairs, real calibrations, simulation) | Predicted success (ESP) | Simulated fidelity |
|---|---:|---:|
| **In the placement:** scored by expected fidelity, against the greedy placement in use | **+0.0359 [+0.0296, +0.0432]** | **+0.0351 [+0.0288, +0.0424]** |
| **In the routing cost:** β = 10 against β = 0 | +0.0015 [+0.0006, +0.0025] | +0.0005 [−0.0011, +0.0019] |

- **The ratio** is 23.7 [14.2, 62.7] in ESP. In simulated fidelity there is no number, because the routing gain may be zero; the placement gain is at least 18 times larger.
- **The size of the placement gain depends on the device and on the day.** The two calibrations above are stored snapshots. On the eight daily calibrations from 20 to 27 December 2026, the gain in ESP on 59 QAOA circuits was +0.0095 to +0.1080 on `ibm_fez` and only +0.0020 to +0.0071 on `ibm_kingston`.
- **The frozen router uses the greedy placement,** so it does not contain the first gain. The idea is t|ket⟩'s [R28] and Murali et al.'s [R7].
- On synthetic calibrations ESP gives +0.1050 [+0.0854, +0.1252] and +0.0076 [+0.0049, +0.0104], a ratio of 13.8 [9.9, 21.3]. The two ratios cannot be told apart, because the intervals overlap. Those couplers are several times worse ([`REAL_CALIBRATION.md`](REAL_CALIBRATION.md), section 9).
- How far ESP can be trusted: [`ESP_VALIDATION.md`](ESP_VALIDATION.md). It is too optimistic, it ranks well, and it does not support the β gain.

**2.2 CANDOR against SABRE, every condition.** Added SWAPs per circuit, CANDOR minus SABRE, mean [95% CI]. Negative favours CANDOR. **Synthetic calibrations.**

| CANDOR minus SABRE, added SWAPs per circuit | Independent test set, 420 pairs | Development set, 414 pairs |
|---|---:|---:|
| Same placement, SABRE at its 5 trials (**headline**) | −1.66 [−2.33, −1.00] | −1.30 [−2.06, −0.40] |
| Same placement, same time per circuit | −1.26 [−1.92, −0.61] | −1.04 [−1.82, −0.08] |
| Same placement, 5 candidates each | −0.90 [−1.62, −0.18] | −0.70 [−1.54, +0.33] |
| **Each from its own placement** | +1.68 [+0.90, +2.44] | +2.03 [+1.24, +3.00] |
| Each from its own placement, SABRE with Qiskit's level-0 heuristic | +0.53 [−0.29, +1.32] | +0.92 [+0.00, +2.04] |
| Both from SABRE's placement | +0.03 [−0.40, +0.46] | +0.21 [−0.20, +0.73] |
| Random circuits, same placement | +0.43 [+0.03, +0.86] | +0.26 [−0.16, +0.71] |
| Random circuits with 10 qubits, same placement | +2.75 [+1.38, +4.15] | +2.58 [+1.12, +4.17] |

| Also part of the headline | |
|---|---|
| **Fallback coverage** | The search does not finish on 185 of 420 pairs (44.0%). Those routes have no A\* guarantee |
| **Routing time** | CANDOR takes a median of 0.43 s per circuit and SABRE at 5 trials 1.8 ms: a factor of 243, and 523 for the means. CANDOR is Python and SABRE is compiled |
| **Commutation** | Without it the difference to SABRE is +1.15 [+0.72, +1.63], so it carries the whole lead |

**2.3 The three layout conditions,** synthetic calibrations:

| Starting placement | Circuits | Added SWAPs, CANDOR minus SABRE | Predicted success (ESP), CANDOR minus SABRE | SWAPs |
|---|---|---:|---:|---|
| Both from CANDOR's | **All** | −1.66 [−2.33, −1.00] | +0.0344 [+0.0270, +0.0417] | CANDOR adds fewer SWAPs |
| Both from CANDOR's | QAOA | −6.87 [−8.18, −5.60] | +0.0895 [+0.0776, +0.1008] | CANDOR adds fewer SWAPs |
| Both from CANDOR's | Random | +0.43 [+0.03, +0.86] | +0.0123 [+0.0063, +0.0183] | SABRE adds fewer SWAPs |
| Both from SABRE's | **All** | +0.03 [−0.40, +0.46] | +0.0100 [+0.0062, +0.0138] | no detectable difference |
| Both from SABRE's | QAOA | −2.06 [−2.82, −1.40] | +0.0276 [+0.0213, +0.0343] | CANDOR adds fewer SWAPs |
| Both from SABRE's | Random | +0.86 [+0.44, +1.35] | +0.0029 [−0.0012, +0.0071] | SABRE adds fewer SWAPs |
| Each from its own | **All** | +1.68 [+0.90, +2.44] | +0.0711 [+0.0448, +0.0971] | SABRE adds fewer SWAPs |
| Each from its own | QAOA | −3.19 [−4.20, −2.29] | +0.1696 [+0.1328, +0.2072] | CANDOR adds fewer SWAPs |
| Each from its own | Random | +3.63 [+2.89, +4.46] | +0.0317 [+0.0024, +0.0621] | SABRE adds fewer SWAPs |

The same on real calibrations:

| Added SWAPs, CANDOR minus SABRE (420 pairs, real calibrations, simulation) | All | QAOA | Random |
|---|---:|---:|---:|
| Both from CANDOR's placement | −2.08 [−2.73, −1.44] | −7.25 [−8.63, −5.97] | −0.01 [−0.34, +0.35] |
| Both from SABRE's placement | −0.11 [−0.54, +0.29] | −2.14 [−2.96, −1.47] | +0.70 [+0.33, +1.14] |
| Each from its own placement | +1.07 [+0.36, +1.76] | −3.71 [−4.75, −2.80] | +2.98 [+2.37, +3.64] |

**CANDOR leads on QAOA from all three placements. Random circuits drive the overall loss.** With RZZ written as CX, RZ, CX the QAOA values on synthetic calibrations are −0.89 [−1.54, −0.17], +1.00 [+0.38, +1.69] and +2.79 [+1.76, +3.92] ([`DECOMPOSED_RZZ.md`](DECOMPOSED_RZZ.md)).

**2.4 Both routers,** all from CANDOR's placement, independent test set, synthetic calibrations:

| CANDOR's placement for all | Pairs | vs SABRE: W / T / L | mean [95% CI] | vs t\|ket⟩: W / T / L | mean [95% CI] |
|---|:---:|:---:|:---:|:---:|:---:|
| All pairs | 420 | 199 / 145 / 76 | −1.66 [−2.33, −1.00] | 244 / 128 / 48 | −3.11 [−3.91, −2.38] |
| Search finished | 235 | 107 / 125 / 3 | −1.40 [−1.80, −1.04] | 117 / 116 / 2 | −1.91 [−2.41, −1.44] |
| Fallback | 185 | 92 / 20 / 73 | −1.98 [−3.40, −0.57] | 127 / 12 / 46 | −4.63 [−6.20, −3.21] |
| QAOA | 120 | 112 / 8 / 0 | −6.87 [−8.18, −5.60] | 112 / 8 / 0 | −8.64 [−10.34, −6.99] |
| Random | 300 | 87 / 137 / 76 | +0.43 [+0.03, +0.86] | 132 / 120 / 48 | −0.90 [−1.33, −0.48] |
| Random, 10 qubits | 60 | 9 / 21 / 30 | +2.75 [+1.38, +4.15] | 21 / 17 / 22 | +0.27 [−0.92, +1.43] |

Predicted success (ESP), all pairs, same placement: **+0.0344 [+0.0270, +0.0417]** against SABRE and **+0.0465 [+0.0389, +0.0549]** against t|ket⟩.

**What each number means:**

1. **Selection bias, QAOA: −1.76 [−3.19, −0.24] SWAPs,** test set minus development set. The lead did not shrink. It is larger because the graphs are denser: −42.1% here and −36.3% in development. Random circuits: +0.17 [−0.42, +0.79].
   **The check covers QAOA and random circuits only.** QFT and GHZ have no random seed and are development results.
2. **Effort.** At equal time per circuit the difference is −1.26 [−1.92, −0.61], and at 5 candidates each −0.90 [−1.62, −0.18]. The full effort grid is in [`INDEPENDENT_TABLES.md`](INDEPENDENT_TABLES.md), sections 4 and 5, and as a curve in
   `results/fairness/independent_effort_curve.png`.
3. **Placement.** Each from its own placement, SABRE adds 1.68 fewer SWAPs and CANDOR has the higher predicted success (+0.0711 [+0.0448, +0.0971]), because its placement looks at error rates.
4. **QAOA carries the lead over SABRE.** Random circuits are a small loss, and with 10 qubits a clear one.
5. The improved fallback is engineering and is not described as new. Scoring placements by fidelity is not part of this configuration.

**Development set,** from `results/freeze_v0.2/headline.csv` and equal to `results/fairness/development_comparisons.csv`:

| Development set | Pairs | vs SABRE: W / T / L | mean [95% CI] | vs t\|ket⟩: W / T / L | mean [95% CI] |
|---|:---:|:---:|:---:|:---:|:---:|
| All pairs | 418 | 212 / 150 / 56 | −1.31 [−2.08, −0.41] | 252 / 139 / 27 | −2.45 [−3.16, −1.67] |
| Search finished | 252 | 121 / 130 / 1 | −1.69 [−2.47, −0.83] | 126 / 123 / 3 | −2.02 [−2.91, −1.01] |
| Fallback | 166 | 91 / 20 / 55 | −0.72 [−2.00, +0.70] | 126 / 16 / 24 | −3.10 [−4.15, −1.93] |
| QAOA | 120 | 117 / 3 / 0 | −5.11 [−5.89, −4.46] | 118 / 2 / 0 | −6.02 [−6.93, −5.31] |
| Random | 294 | 91 / 147 / 56 | +0.26 [−0.16, +0.71] | 130 / 137 / 27 | −0.99 [−1.38, −0.63] |
| Random, 10 qubits | 60 | 14 / 11 / 35 | +2.58 [+1.12, +4.17] | 31 / 15 / 14 | −0.50 [−1.57, +0.65] |

## 3. What was made with the earlier configuration

These files were made before 26 December 2026 with `handover="lowest-h"`. They are records and were not re-run. Their
scripts pass `BEFORE_V0_2` explicitly, so they still reproduce.

- `results/sabre_matrix/`, `results/week3/`, `results/expanded_matrix/`, `results/fallback_analysis/`: **their fallback
  rows show the older, weaker fallback.** Finished rows are identical in both configurations.
- `results/cost_function/` and `results/c1/`: same remark. β = 10 against β = 0 was repeated with the new
  fallback on both sets (`COST_FUNCTION_EXPERIMENT.md`, sections 13 and 14).
- `results/hardware/`: no measurement is affected. All six circuits ever sent to a device were finished searches. The
  planning file `plan_candidates.csv` has 19 rows with the older fallback, and none of them was sent.
- `results/optimality_check/`, `results/restriction_gap.csv`: not affected, they hold no fallback row.
- `results/results.csv` **was** regenerated in the frozen configuration. Four of its 84 rows changed, all of them
  fallback rows of QAOA-10.

## 4. Reproduction

Checked on 28 December 2026 with a fresh clone from GitHub at `69f9811`, installed from `requirements.lock.txt`. Later commits change documents only:

| Check | Result |
|---|---|
| Environment | 76 of 76 packages match the lock file |
| Tests | 809 passed and 2 skipped, plain and under `python -O`. The skips are the t\|ket⟩ test file (9 tests) and one placement test, because `pytket` is not in the lock file |
| `results/results.csv` | 84 of 84 rows, **0 differing cells** outside `runtime_s` and `mem_kb` |
| `results/run-manifest.txt` | Same settings, versions and row count. Only the time, the commit fields and the list of uncommitted files differ |

It took 12.8 minutes: 323 s for the environment, then the tests (370 s, both modes) and the results (429 s) at the same time. An earlier clone at `f4998d2` on the same day gave the same result: 0 differing cells. In the working environment, which has `pytket`, all 819 tests pass,
plain and under `-O`. One of them, `test_tracing_measurably_inflates_runtime`, compares two run times and can fail when other jobs share the processor. It failed once that way, with four test runs side by side, and passed in every run since.

**`reproduce.sh` does not cover section 2.** The comparisons need `pytket` (`requirements-dev.txt`) and several hours. The commands are in
[`FAIRNESS_EXPERIMENTS.md`](FAIRNESS_EXPERIMENTS.md), section 18. They were not run from the clean clone. The development set was routed again for the
fairness checks and gave the same numbers as `python scripts/freeze_comparison.py`, on every row of the five published configurations.

## 5. The owner's decisions before tagging

1. **The placement: decided on 27 December 2026. The current one stays** (`DECISIONS.md` D-82). A placement scored by expected fidelity raises the simulated fidelity by +0.0351 [+0.0288, +0.0424] on real calibrations, and ESP by +0.1050 [+0.0854, +0.1252] on
   synthetic ones. It is reported as a measured variant and is not in this freeze. Adopting it would change every number in section 2 and would need another test set. The idea is t|ket⟩'s and Murali et al.'s.
   The prepared hardware series compares the two placements ([`HARDWARE_PREREG_V3.md`](HARDWARE_PREREG_V3.md)).
2. **Setting the tag: open.** The plan is `v0.2-results` on 4 January 2027 (`FUTURE_CHANGES.md`, update of 26 December 2026). It would be the first
   results tag. The owner sets it.

β stays 10, by the owner's decision of 27 December 2026.

## 6. The tag command

**Not run.** To freeze, the owner runs this on the tip of `experiments`:

```
git tag -a v0.2-results experiments -m "Frozen configuration v0.2: hop heuristic, best-finish hand-over (k=100), beta 10, 20000 states"
```

and then publishes it with:

```
git push origin v0.2-results
```

`scripts/hw3_run.py` refuses to submit a hardware job until this tag exists and while `candor/` differs from it.
