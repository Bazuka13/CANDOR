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

> **Corrected 25 December 2026 (K-32).** SABRE's SWAP counts on random circuits had included SWAP
> gates already in the circuit. The tables below and the ratios quoted from them are corrected; each
> published value is kept beside its replacement in
> `results/sabre_swap_correction/corrections.csv`. The CSVs in `results/week3/` are frozen and still
> hold the original counts. ESP, depth and the controlled structure sweep were not affected.

`A*-noise+comm` against SABRE (level 0, same initial placement), SWAP count:

| Subset | Pairs | CANDOR better / equal / worse | Median SWAP ratio CANDOR/SABRE | Range |
|---|:---:|:---:|:---:|:---:|
| A\* completed within budget | 29 | **15 / 14 / 0** | **0.889** | 0.50-1.00 |
| A\* hit budget, finished greedily | 37 | 2 / 1 / **34** | **1.737** | 0.75-2.96 |
| All non-trivial | 66 | 17 / 15 / 34 | 1.176 | 0.50-2.96 |

> **Added 25 December 2026.** On a larger sample of 212 circuits "never" no longer holds: there is 1 loss
> in 252 finished pairs. See [`EXPANDED_SAMPLE.md`](EXPANDED_SAMPLE.md).

When A\* finishes, it never inserts more SWAPs than SABRE on this set. That is an A\* result. When it
does not finish, the greedy completion is worse than SABRE on 34 of 37 pairs, often much
worse. **Over all 66 pairs, CANDOR is worse than SABRE more often than it is better.**

Any accurate statement of the benefit has to include its condition: *on the instances where
the search completes*. Reporting only the completed rows, or labelling the fallback rows as
CANDOR results, would each misstate it.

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

On completed pairs the direction is the same on both samples: calibration 0 gives 8 / 7 / 0
(median ratio 0.889), calibration 1 gives 7 / 7 / 0 (median 0.873). The completed subsets
differ slightly between samples because the noise weights change which searches finish.

### What noise-awareness does

On the 29 pairs where both commutation-aware cells completed, `A*-noise+comm` and
`A*-hop+comm` insert the same number of SWAPs on 28 and differ on 1 (summary row
`both_completed_swap_count`). The noise term changes which SWAPs are chosen, not how many. It shows up in
ESP: on completed pairs `A*-noise+comm` has higher-or-equal ESP than SABRE on all 29 (22 / 7 / 0),
while noise-blind `A*-hop+comm` is lower than SABRE on 4 of its 31.

### Default-settings SABRE is a strong reference

`Qiskit-Sabre-L1` (Qiskit chooses its own layout and runs optimization passes) uses fewer
SWAPs than fair-protocol SABRE on 55 of 66 pairs, median ratio 0.692. CANDOR's completed-row
median against level-0 SABRE (0.889) is **not** better than that. Part of CANDOR's advantage
in the fair comparison is likely that SABRE is given CANDOR's greedy placement instead of
choosing its own. L1 loses on ESP to level-0 SABRE on 38 of 66 pairs, because its layout
ignores coupler error. Neither comparison is the headline. Both belong in the limitations.

### Timings (ranges only)

| Method | Routing time per run |
|---|---|
| `A*-noise+comm`, completed | 0.000-2.078 s |
| `A*-noise+comm`, fell back | 0.980-7.407 s |
| `Qiskit-Sabre` | 0.005-0.032 s |

---

## Step 2. Scaling sweep

**Source:** `results/week3/scaling.csv` (240 rows) from `scripts/run_scaling_sweep.py`; every
figure below is a row of `results/week3/scaling_summary.csv` from `scripts/summarise_scaling.py`.

**Design (D-28):** QAOA (3-regular, p = 1, graph seeds 0-2) and random circuits (depth 6, seeds
2000-2002) at 6, 8, 10, 12 qubits (exact regime) and 16, 20, 24, 30 qubits (bounded regime),
both calibration samples: 48 instances per regime. Every instance is also routed by SABRE
(level 0, same placement). No legality failures anywhere (`errors = 0` in every row).

### Bounded variant: not working. Dropped.

Weighted A\* (`w = 2`, 20,000-state budget) against the criteria fixed in D-28 before the run:

| Criterion | Required | Measured | |
|---|---|---|---|
| C1 completes without fallback | >= 80% of 48 | **0 of 48** | FAIL |
| C2 every routed circuit legal | 0 errors | 0 errors | pass |
| C3 completed median SWAP ratio vs SABRE | <= 1.0 | undefined (nothing completed) | FAIL |

**Verdict: not working** (summary row `criterion:VERDICT_bounded_variant_working = FAIL`).
Inflating the heuristic does not let the search finish at 16-30 qubits within the budget; plain
A\* at `w = 1` also completed 0 of 48 there. Routing code is frozen this week and no new
algorithm is allowed in January, so nothing can change this before the 2 January decision
point. Per the plan's stop rule it is **dropped** and goes to future work as "a bounded search
that actually finishes at 15-30 qubits (beam search, or a budget that scales with circuit size)".

Every 16-30 qubit CANDOR row in this file is therefore a greedy completion, not an A\* result.

### What the greedy completion does at scale, by structure

This is the pipeline's actual behaviour at scale: A\* expands 20,000 states, then completes
greedily from the most promising state. **None of these rows is an A\* result.** All rows
against SABRE, `w = 2`:

| Family | 16 qubits | 20 | 24 | 30 |
|---|---|---|---|---|
| QAOA, better/equal/worse | 5/0/1 | 4/0/2 | 6/0/0 | 6/0/0 |
| QAOA, median SWAP ratio | 0.822 | 0.792 | 0.811 | 0.795 |
| Random, better/equal/worse | 0/0/6 | 0/0/6 | 0/0/6 | 0/0/6 |
| Random, median SWAP ratio | 1.490 | 1.497 | 1.637 | 1.569 |

The split by structure is sharp. On QAOA, where every two-qubit gate commutes, the
commutation-aware greedy completion uses fewer SWAPs than SABRE on 21 of 24 instances. On
random circuits it is worse on all 24, by about half again. This is a structure effect on a
greedy completion, not evidence for A\*. It is the clearest structure-dependence in the data so
far, and it is the reason step 3 measures structure directly.

### Exact regime (6-12 qubits)

`A*-noise+comm`, `w = 1`, frontier-restricted. A completed run is optimal **only** with respect to
that action set, for the fixed greedy placement and the relaxed commutation DAG.

| | Instances | Completed | Completed vs SABRE better/equal/worse | Completed median ratio | All rows median ratio |
|---|:---:|:---:|:---:|:---:|:---:|
| Pooled | 48 | 24 | 20 / 3 / 1 | 0.750 | 0.873 |

Completion falls with size: QAOA completes 6/6 at 6 and 8 qubits, 2/6 at 10, **0/6 at 12**;
random completes 4/6, 3/6, 2/6, 1/6 at 6, 8, 10, 12. "Exact search on 6-12 qubits" reaches 12
qubits only for 1 of 12 instances within the budget.

**The one completed loss is expected behaviour, not a defect.** Random-10 (seed 2000, calibration 0):
CANDOR inserts 5 SWAPs against SABRE's 4 but has the higher ESP, 0.245 against 0.175. A\*
minimises noise-weighted cost, not SWAP count, so trading one extra SWAP for better couplers is
what it is built to do. SWAP count alone understates it here.

### Timings (ranges only)

| | Routing time per run |
|---|---|
| Exact regime, `A*-noise+comm` | 0.000-7.520 s |
| Bounded regime, `w = 2` | 3.217-21.074 s |
| Bounded regime, `w = 1` | 3.110-47.318 s |
| SABRE, both regimes | 0.006-0.057 s |

---

## Step 4. IBM hardware test-job script (written, not submitted)

`scripts/ibm_test_job.py`. Routes one small circuit (default QAOA-6) with `A*-noise+comm` and
SABRE (level 0) from **the same initial layout**, measures each logical qubit from its final
physical position, translates both to the backend's native gates through one shared
`transpile(..., routing_method="none", optimization_level=0)` call, and submits both in one
`SamplerV2` job.

- **Credentials:** loaded only by `QiskitRuntimeService()` with no arguments. The script never
  accepts, reads, writes or prints a key or token, and never prints the service or its account.
  `tests/test_ibm_job_script.py` checks this from the source (14 tests). Injecting a token
  argument and an `active_account()` print made 6 of them fail.
- **Default is a dry run** on the local `FakeBrisbane` (127 qubits): nothing is submitted and no
  account is needed. A real job needs `--submit --backend <name>`.
- **Record:** each submitted job appends one line to `results/hardware/jobs.jsonl` with job ID,
  backend, shots, UTC submission time, calibration timestamp, both routers' layouts and SWAP
  counts, and the git commit.

**Dry run, 18 December 2026** (fake backend, nothing submitted, no counts produced): both routers
started from the same layout, both routed circuits passed the unitary check, and translation
with routing disabled succeeded for both, so both are legal on the 127-qubit coupling map.
The model-ESP and SWAP figures it prints come from fake-backend calibration snapshots and are
not quoted as results.

**Not done, and needs you:** creating the IBM account, saving it with
`QiskitRuntimeService.save_account(...)` on your machine, and running the test job with
`--submit`. I have not submitted anything.

---

## Step 3. Structure analysis: commuting fraction against CANDOR's gain

**Sources:** `results/week3/structure_runs.csv` (1,584 rows) from `scripts/run_structure_set.py`;
every figure below is a row of `results/week3/structure_summary.csv` from
`scripts/analyse_structure.py`. Rules fixed in D-28 before the run.

**Set:** 198 circuits of 8 qubits and 16 two-qubit gates from `tunable_commuting`, with the RZZ
probability swept 0.0-1.0 in 11 levels (18 seeds each), on both calibration samples: 396
circuit-calibration points. Width and gate count are fixed, so commuting content is the main
thing that varies. Measured commuting fraction spans 0.15-1.00.

**Gains** (completed A\* rows only, per D-28):
- *primary* = `(SABRE swaps - A*-noise+comm swaps) / SABRE swaps`, fair protocol
- *mechanism* = `A*-hop swaps - A*-hop+comm swaps`, SWAPs saved by commutation alone, noise off.
  This one involves no SABRE at all.

**Statistic:** Spearman ρ with a 95% bootstrap CI (2,000 resamples, seed 12345), resampling whole
circuits so the two calibration points of one circuit stay together.

### Result (observation, not a proven effect)

| Dataset | Gain | ρ | 95% CI | Circuits | Points | Excluded (fallback) |
|---|---|:---:|:---:|:---:|:---:|:---:|
| Controlled sweep | primary | **+0.629** | **[+0.547, +0.702]** | 178 | 318 | 78 |
| Controlled sweep | mechanism | **+0.577** | **[+0.481, +0.662]** | 156 | 270 | 126 |
| Benchmark set | primary | +0.861 | [+0.576, +0.984] | 13 | 25 | 37 |
| Benchmark set | mechanism | +0.799 | [+0.480, +0.944] | 15 | 27 | 39 |

Observed: on these circuits, the more of a circuit's two-qubit ordering the commutation analysis
releases, the more SWAPs CANDOR saves against SABRE. The mechanism gain shows the same direction
**without SABRE in the comparison**, which is consistent with the released orderings being what
saves the SWAPs. It is a correlation on one circuit generator at one size, not a demonstrated
causal effect.

The benchmark-set rows agree but carry little weight on their own: 13-15 circuits, wide intervals,
and commuting fraction there is confounded with family (QAOA at 1.0, everything else lower).

### Every benchmark-set circuit (added 19 December 2026, D-35)

The analysis plan for the benchmark-set row above was written down before the run: D-28 was
committed (90e7530, 21:52 on 18 Dec, no results) before the benchmark set (4cbbaef, 22:10) and the
structure runs (f1b5c0f, 22:50). The all-circuit row below was added afterwards and is **not**
pre-registered. Both are observations, not proven effects; commuting fraction is confounded with
circuit family in the benchmark set (QAOA 1.0, QFT 0.35-0.37, random 0-0.27).
Source: `results/week3/structure_benchmark_correlation.csv`; per-circuit values with each row's
status: `results/week3/structure_benchmark_circuits.csv`.

| Benchmark set, simulation | Spearman ρ | 95% interval | Circuits / points |
|---|:---:|:---:|:---:|
| Circuits where A\* finished | **+0.86** | **[+0.58, +0.98]** | 13 / 25 |
| All non-trivial circuits, fallback rows kept | **+0.05** | **[−0.33, +0.41]** | 31 / 62 |

Observation: the positive relationship appears only among circuits where A\* finished. With the
greedy-fallback rows kept, there is no detectable relationship. In the benchmark set, unlike the
controlled sweep, fallbacks are frequent (37 of 68 circuit-calibration rows) and fall mostly on
the larger random circuits, so the two rows answer different questions: how the gain relates to
commuting fraction when the search finishes, and what the full pipeline delivers.

### By commuting-fraction bin

| Commuting fraction | Points | A\* fallback rate | Median primary gain (n) | Median mechanism gain, SWAPs (n) |
|---|:---:|:---:|:---:|:---:|
| 0.0-0.2 | 18 | 0.11 | +0.125 (16) | 0 (15) |
| 0.2-0.4 | 96 | 0.23 | +0.222 (74) | 1 (72) |
| 0.4-0.6 | 130 | 0.29 | +0.325 (92) | 2 (82) |
| 0.6-0.8 | 76 | 0.21 | +0.429 (60) | 3 (50) |
| 0.8-1.0 | 76 | 0.00 | +0.500 (76) | 3 (51) |

### Is the result an artefact of excluding fallbacks?

D-28 excludes rows where A\* fell back, since those are not A\* results. That would bias the
correlation if fallbacks clustered at one end of the range. They do not: the fallback rate is
highest in the middle (0.29) and **zero** at the top. As a check, **not pre-registered and
labelled as such in the summary file**, the same correlation with fallback rows kept (the
pipeline's actual output) is still clearly positive: primary ρ = +0.548, CI [+0.461, +0.624];
mechanism ρ = +0.442, CI [+0.354, +0.527], over all 396 points.

### What this does and does not show

- **Shows:** on 8-qubit circuits of fixed size, SWAP savings against fair-protocol SABRE rise with
  commuting fraction, and commutation alone accounts for a rising share of them.
- **Does not show:** that the relationship holds at other sizes. Step 2 suggests the *direction*
  persists at 16-30 qubits for greedy completions (QAOA wins, random loses), but no correlation
  was measured there.
- **Does not show:** a gain against default-settings SABRE (L1), which was not in this comparison.
- **Note:** even at the lowest commuting fraction the median primary gain is positive (+0.125) on
  completed rows. At this size, when A\* finishes it tends to beat SABRE given the same placement.
  The relationship is about how large the gain is, not whether there is one.

### Timings (ranges only)

Routing time per run across the structure set, all methods: 0.000-17.870 s (`results/week3/structure_runs.csv`).

---

**Added on 27 December 2026.** The ESP values in this document were later checked against density-matrix simulation. ESP is too optimistic, it ranks circuits correctly, and it overstates the gain from error rates in
the routing cost (β). See [`ESP_VALIDATION.md`](ESP_VALIDATION.md). Nothing above was changed.
