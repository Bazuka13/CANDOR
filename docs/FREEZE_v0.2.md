# Freeze v0.2: the configuration of the paper

**Status: prepared on 26 December 2026, NOT TAGGED.** The tag is the owner's decision. Section 6 has the exact command.

All numbers here are simulation on synthetic calibration data.

## 1. The configuration

These are the defaults of `candor.route()`. They are stored as `FROZEN_V0_2` in `candor/pipeline.py`, and
`tests/test_fallback_policies.py` fails if a default moves away from them.

| Setting | Value | Why |
|---|---|---|
| Method | `A*-noise+comm` | Noise-weighted SWAP cost, commutation-relaxed order |
| Heuristic (`heuristic`) | `"hop"`: largest (distance − 1) over the gates that are ready | The tighter bounds are valid but bring nothing on top of the new fallback |
| Fallback selection (`handover`) | `"best-finish"`: complete the 100 open states with the most two-qubit gates done, keep the cheapest route | Best of five pre-registered rules ([`FALLBACK_EXPERIMENT.md`](FALLBACK_EXPERIMENT.md)) |
| k for that rule (`BEST_FINISH_K`) | 100 | Fixed before the run, no other value tried |
| `beta` | 10 | The value every published result used. See section 5 |
| `weight` | 1.0 | Above 1 the search loses its guarantee |
| `restrict_swaps` | `True` | Only SWAPs that touch a waiting gate are considered |
| `max_nodes` | 20,000 | The only bound on the search. No time limit |
| `placement`, `region` | `"greedy"`, `False` | Full 68-qubit device |

**Seeds.** The 212 circuits and their seeds are in `results/expanded_matrix/seed_list.csv`. Each is routed on
calibration seeds 0 and 1 of `heavy_hex(3, 3)`. The script refuses to run if a circuit no longer matches its hash in
that list. Bootstrap seed: 20261222, 2,000 resamples. SABRE seed 42, 5 trials.

**Environment.** `requirements.lock.txt` on Python 3.12. The t|ket⟩ rows also need `pytket` 2.18.6, which is not in
the lock file.

## 2. Final headline numbers

212 circuits, 418 pairs with at least one two-qubit gate. SWAPs added, CANDOR minus the baseline. Negative favours
CANDOR. From `results/freeze_v0.2/headline.csv`, made by `scripts/freeze_comparison.py` with all three routers re-run.

| Rows | Pairs | Baseline (on CANDOR's placement) | W / T / L | Median [95% CI] | Mean [95% CI] |
|---|---|---|---|---|---|
| **All** | 418 | SABRE | 212 / 150 / 56 | −1.00 [−1.00, 0.00] | **−1.31 [−2.08, −0.41]** |
| **All** | 418 | t\|ket⟩ | 252 / 139 / 27 | −1.00 [−2.00, −0.50] | **−2.45 [−3.16, −1.67]** |
| Search finished | 252 | SABRE | 121 / 130 / 1 | 0.00 [−1.50, 0.00] | −1.69 [−2.47, −0.83] |
| Search finished | 252 | t\|ket⟩ | 126 / 123 / 3 | −0.50 [−2.00, 0.00] | −2.02 [−2.91, −1.01] |
| Fallback | 166 | SABRE | 91 / 20 / 55 | −1.00 [−2.00, 0.00] | −0.72 [−2.00, +0.70] |
| Fallback | 166 | t\|ket⟩ | 126 / 16 / 24 | −2.00 [−4.00, −1.00] | −3.10 [−4.15, −1.93] |

Predicted success probability (ESP, a model value), all pairs, CANDOR minus the baseline: **+0.0377 [+0.0251, +0.0487]**
against SABRE (279 / 77 / 62) and **+0.0490 [+0.0362, +0.0601]** against t|ket⟩ (305 / 78 / 35).

**What must be said next to these numbers:**

1. **All routers start from CANDOR's placement.** Against SABRE on its *own* placement the all-rows mean is **+0.90
   [−0.03, +1.93]** (153 / 83 / 182) and CANDOR's advantage in SWAPs is gone. On random circuits SABRE is then ahead by
   2.62 [+1.98, +3.32]. Predicted success still favours CANDOR there (+0.1043 [+0.0743, +0.1328]), because its placement
   looks at error rates and SABRE's does not.
2. **QAOA carries the gain over SABRE** (−5.11 [−5.89, −4.46]). On random circuits there is no detectable difference
   (+0.26 [−0.16, +0.71]), and at 10 qubits CANDOR needs 2.58 more SWAPs [+1.12, +4.17].
3. **The search does not finish on 166 of 418 pairs.** Those routes have no A\* guarantee.
4. **Effort differs.** CANDOR searches for seconds and completes up to 100 routes. SABRE runs 5 trials.
5. The fallback rule was chosen on the same circuits it is reported on.
6. The improved fallback is engineering and is not described as new.

## 3. What was made with the earlier configuration

These files were made before 26 December 2026 with `handover="lowest-h"`. They are records and were not re-run. Their
scripts pass `BEFORE_V0_2` explicitly, so they still reproduce.

- `results/sabre_matrix/`, `results/week3/`, `results/expanded_matrix/`, `results/fallback_analysis/`: **their fallback
  rows show the older, weaker fallback.** Finished rows are identical in both configurations.
- `results/cost_function/` and `results/c1/`: same remark. β = 10 against β = 0 has not been repeated with the new
  fallback.
- `results/hardware/`: no measurement is affected. All six circuits ever sent to a device were finished searches. The
  planning file `plan_candidates.csv` has 19 rows with the older fallback, and none of them was sent.
- `results/optimality_check/`, `results/restriction_gap.csv`: not affected, they hold no fallback row.
- `results/results.csv` **was** regenerated in the frozen configuration. Four of its 84 rows changed, all of them
  fallback rows of QAOA-10.

## 4. Reproduction

Checked on 26 December 2026 with a fresh clone from GitHub at `b014897`, installed from `requirements.lock.txt`:

| Check | Result |
|---|---|
| Environment | 76 of 76 packages match the lock file |
| Tests | 607 passed and 1 skipped, plain and under `python -O`. The skip is the t\|ket⟩ test file (9 tests), because `pytket` is not in the lock file |
| `results/results.csv` | 84 of 84 rows, **0 differing cells** outside `runtime_s` and `mem_kb` |
| `results/run-manifest.txt` | Same settings, versions and row count. Only the time, the commit fields and the list of uncommitted files differ |

`reproduce.sh` took 14.5 minutes. In the working environment, which has `pytket`, all 616 tests pass, plain and under `-O`.

**`reproduce.sh` does not cover section 2.** The 212-circuit comparison needs `pytket` and about 25 minutes:
`python scripts/freeze_comparison.py`. It was run once more for this freeze. All 424 CANDOR rows equal the experiment's, and
all SABRE and t|ket⟩ rows equal the ones committed on 25 December. It was not run from the clean clone.

## 5. Open decisions for the owner, before tagging

1. **β.** The frozen value is 10. The pre-registered cost-function test found a gain of 0.0019 in predicted success where
   the search finishes, and none over all rows, where β = 0 did better because it finishes more searches. Keeping 10 is
   consistent with every published result and with the hardware pre-registration. Changing it means re-running
   section 2.
2. **The date.** `docs/FUTURE_CHANGES.md` plans the freeze for 4 January 2027 under the name `v0.1-results`. This would
   be the first results tag, and it would use the name `v0.2-results`.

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
