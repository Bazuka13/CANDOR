# Week 3 findings

Every number here is read from a file under `results/week3/`, produced by a script under
`scripts/`. Analysis rules were fixed beforehand in `docs/DECISIONS.md` D-28 (commit
`90e7530`, which contains no results). **All results are SIMULATION on SYNTHETIC
calibrations** of the 68-qubit heavy-hex reference topology. None are hardware results.

Timings are wall-clock, untraced, and reported only as min-max ranges.

---

## Step 1. Benchmark set

**Source:** `results/week3/benchmark_set.csv` (408 rows) from `scripts/run_benchmark_set.py`;
every figure below is a row of `results/week3/benchmark_summary.csv` from
`scripts/summarise_benchmark_set.py`.

**Set:** QAOA-8, QAOA-10, QFT-5, QFT-6 and 30 random circuits (seeds 1000-1029, widths
6-10, depth 6), on calibration samples 0 and 1: 68 circuit-calibration pairs. Seed 1001 has
no two-qubit gates, so 2 pairs are trivial and excluded, leaving **66**. Methods: the four A\*
cells, `Qiskit-Sabre` (fair protocol), `Qiskit-Sabre-L1` (labelled default settings).

**Verification:** all 408 rows routed (`ok=True`); 396 `unitary_check=passed`, 12 `skipped`
(above the 10-qubit unitary limit; legality is still checked). None failed.

### The main result depends on whether A\* finished

`A*-noise+comm` against SABRE (level 0, same initial placement), SWAP count:

| Subset | Pairs | QRoute better / equal / worse | Median SWAP ratio QRoute/SABRE | Range |
|---|:---:|:---:|:---:|:---:|
| A\* completed within budget | 29 | **20 / 9 / 0** | **0.833** | 0.50-1.00 |
| A\* hit budget, finished greedily | 37 | 3 / 1 / **33** | **1.688** | 0.75-2.62 |
| All non-trivial | 66 | 23 / 10 / 33 | 1.133 | 0.50-2.62 |

When A\* finishes, it never inserts more SWAPs than SABRE. That is an A\* result. When it
does not finish, the greedy completion is worse than SABRE on 33 of 37 pairs, often much
worse. **Over all 66 pairs, QRoute is worse than SABRE more often than it is better.**

Any accurate statement of the benefit has to include its condition: *on the instances where
the search completes*. Reporting only the completed rows, or labelling the fallback rows as
QRoute results, would each misstate it.

### Completion depends on circuit size

`A*-noise+comm` completion within 20,000 states, by two-qubit gate count:

| 2Q gates | Completed | Fell back |
|---|:---:|:---:|
| 1-10 | 6 | 0 |
| 11-20 | 10 | 2 |
| 21-30 | 13 | 19 |
| 31+ | **0** | **16** |

The budget, not the circuit family, decides whether the comparison is favourable.

### Two calibration samples

On completed pairs the direction is the same on both samples: calibration 0 gives 10 / 5 / 0
(median ratio 0.692), calibration 1 gives 10 / 4 / 0 (median 0.845). The completed subsets
differ slightly between samples because the noise weights change which searches finish.

### What noise-awareness does

On the 29 pairs where both commutation-aware cells completed, `A*-noise+comm` and
`A*-hop+comm` insert the same number of SWAPs on 28 and differ on 1 (summary row
`both_completed_swap_count`). The noise term changes which SWAPs are chosen, not how many. It shows up in
ESP: on completed pairs `A*-noise+comm` has higher-or-equal ESP than SABRE on all 29 (22 / 7 / 0),
while noise-blind `A*-hop+comm` is lower than SABRE on 4 of its 31.

### Default-settings SABRE is a strong reference

`Qiskit-Sabre-L1` (Qiskit chooses its own layout and runs optimization passes) uses fewer
SWAPs than fair-protocol SABRE on 55 of 66 pairs, median ratio 0.692. QRoute's completed-row
median against level-0 SABRE (0.833) is **not** better than that. Part of QRoute's advantage
in the fair comparison is likely that SABRE is given QRoute's greedy placement instead of
choosing its own. L1 loses on ESP to level-0 SABRE on 38 of 66 pairs, because its layout
ignores coupler error. Neither comparison is the headline. Both belong in the limitations.

### Timings (ranges only)

| Method | Routing time per run |
|---|---|
| `A*-noise+comm`, completed | 0.000-2.078 s |
| `A*-noise+comm`, fell back | 0.980-7.407 s |
| `Qiskit-Sabre` | 0.005-0.032 s |
