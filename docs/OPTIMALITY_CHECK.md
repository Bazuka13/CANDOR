# Optimality check against an independent exact solver

`docs/ADMISSIBILITY.md` argues that CANDOR's heuristic is admissible and therefore that, at weight
1.0 with unrestricted candidates and from a fixed initial placement, its A\* search returns a
minimum-cost routing under this project's cost model. That document says plainly that the argument is
*written, not verified*. This document is the verification.

**Written 24 December 2026. Produced by `scripts/verify_optimality.py`; raw rows in
`results/optimality_check/optimality_check.csv`, summary in
`results/optimality_check/summary.json`.**

---

## 1. Why an external solver was needed

The repository already contains a check: `tests/test_properties_vs_exhaustive.py` compares the
restricted search against an exhaustive reference search over roughly 200 instances. That reference
search is written **in this repository**, against the same state-space code. A shared misconception
about what a legal routing *is* — about the settle phase, or about which gates the commutation
relaxation frees — would be invisible to it, because both sides would hold the same misconception.

**MQT QMAP** (Wille & Burgholzer, `arXiv:2301.11935`; entry [R15] in
[REFERENCES.md](REFERENCES.md)) ships an SMT-based **exact** mapper that shares no code, no authors
and no data structures with this project. Version 3.11.0 was installed into the project's `.venv` for
this check and is recorded in `requirements.lock.txt` as a commented dev dependency — deliberately
not a runtime pin, because `reproduce.sh`'s `stage_env` verifies the pinned environment matches the
lock file *exactly* and fails on any extra package.

## 2. Three mismatches between the two tools, and what each does to the comparison

A comparison between two mappers is worthless unless the two are solving the same problem. They are
not, in three respects. Two were anticipated; the third was found while running the check and is the
most interesting result in this document.

### 2.1 The cost model — fixed by running CANDOR at β = 0

QMAP's exact mapper minimises **SWAP count** under a unit cost. CANDOR minimises
$c = 1 + \beta \cdot \varepsilon(u,v)$. At the study's operating point, β = 10, these are different
objectives and their outputs are not comparable numbers.

Every CANDOR run in this check therefore uses **β = 0**, which collapses its cost to pure SWAP count.
**A comparison at β = 10 would be meaningless and none is reported here.** The consequence is that
this check validates the *search*, not the *cost function*: it says the A\* finds the minimum of
whatever cost it is given, and says nothing about whether a noise-weighted cost is the right cost.

### 2.2 The initial layout — fixed by handing QMAP's own layout back to CANDOR

QMAP's exact mapper **searches over the initial layout as well as the routing**. Its
`Configuration.initial_layout` field does not constrain it: running the same instance under
`identity`, `static` and `dynamic`, and with the field unset, and with `use_subsets=False`, returned
the same answer every time. CANDOR routes from a **fixed** initial placement.

So QMAP is solving a strictly larger problem, and its SWAP count is a **lower bound** on anything
CANDOR can return from a fixed layout. Two comparisons are therefore run per instance:

| Comparison | What CANDOR starts from | What a gap means |
|---|---|---|
| **own-layout** | CANDOR's own greedy interaction-graph placement | Measures **layout + routing**, and only QMAP searched the layout. CANDOR exceeding QMAP here is **expected and is not a defect.** |
| **fixed-layout** | QMAP's chosen layout, read off the mapped circuit and inverted into CANDOR's logical→physical convention | Both route from the **same** layout. This is the comparison that can falsify `ADMISSIBILITY.md`. |

The layout is read from `mapped.initial_layout`, which QMAP reports as `{physical: logical}`. The
direction was checked by hand on a 4-qubit path instance before use, and then checked again against
its own inverse: on the one instance where the two tools disagree (§4.3) **both** directions give
CANDOR the same answer, so no part of the finding below rests on reading the permutation the wrong
way round.

### 2.3 The gate basis — fixed by decomposing once, for both tools

QMAP's exact mapper refuses CANDOR's native basis. `rzz`, `cz` and `cp` come back as *"Circuit
contains gates with more than one control"*. Routing two different gate sets would make the
comparison worthless, so every instance is decomposed **once**, to `['cx', 'rz', 'sx', 'x']`, and
that single circuit is given to both tools.

This has a cost that must be stated: with `rzz` decomposed into `cx`-`rz`-`cx`, CANDOR's commutation
relaxation operates on CX control/target rules rather than on diagonal-gate commutation. **The
commutation-on versus commutation-off contrast in this check is therefore weaker than in the study's
own runs**, where the circuits keep their native `rzz` gates. The contrast is still present — the
tables below show it — but its magnitude here should not be compared with §7.5 of
`docs/PROJECT_REPORT.md`.

## 3. The instances

Benchmark-family circuits from `candor/benchmarks.py` — `qaoa_maxcut`, `qft`, `ghz`, `random_cx` —
were planned at **5 to 10 qubits** (section 4 records which widths were actually run), each on devices sized to **exactly** the circuit's width so the exact solver has no
subset search on top of the permutation search: `line(n)` for every width, plus a grid of exactly *n*
qubits where *n* factors (6 = 2×3, 8 = 2×4, 9 = 3×3, 10 = 2×5; 5 and 7 are prime, so line only).

QAOA at odd widths uses degree 2 rather than degree 3, because a 3-regular graph needs *n·d* even. The
odd-width QAOA rows therefore have a sparser interaction graph than the even-width ones.

CANDOR settings, identical in every run: `beta=0.0`, `weight=1.0`, `restrict_swaps=False`,
`max_nodes=300_000`, `time_limit=None`, `placement="greedy"`, `verify=True`. The node budget is
generous for these widths and is still a bound: a run that exhausts it falls back to greedy, which is
recorded as a fallback and never counted as an A\* result.

QMAP settings: `method=Method.exact`, `use_subsets=False`, pre- and post-mapping optimisations off,
and a **90-second** timeout per instance, recorded in `summary.json`. **A timeout is reported as a
timeout.** It is never reported as agreement and never as a zero.

Every instance is run twice, with the commutation-aware dependency graph **enabled**
(`A*-noise+comm`) and **disabled** (`A*-noise`).

---

## 4. Results

The run covers **5, 6 and 7 qubits** — 16 instances, each run twice, 32 rows. The 8-, 9- and
10-qubit widths in section 3 were **not run**: the run was stopped after the 7-qubit widths. QMAP's
exact mapper is an exhaustive formulation whose cost grows sharply with width and two-qubit gate
count, its 90-second timeout is *not* enforced inside the solver call (`qft_7@line_7` took roughly
140 s of wall clock against a 90 s budget), and the remaining widths were projected to return
timeouts rather than counts. A timeout is not a comparison, so those widths were dropped rather than
padded into the table. Section 3 describes the design; this section describes what was run.

### 4.1 The verdict

**No instance shows CANDOR returning more SWAPs than the exact solver from the same fixed initial
layout while its optimal flag is True.** The stop condition of task phase 5.7 did not fire, with the
commutation-aware dependency graph both enabled and disabled. `confirmed_bugs` in `summary.json` is
an empty list.

| Fixed-layout comparison | commutation ON | commutation OFF |
|---|---|---|
| Instances | 16 | 16 |
| QMAP timeouts | 2 | 2 |
| Comparable | 14 | 14 |
| **Agree** | **13** | **13** |
| **CANDOR higher** | **0** | **0** |
| CANDOR lower | 1 | 1 |
| Fallbacks triggered | 0 | 0 |
| Unitary check failures | 0 | 0 |

Because the counts are identical with commutation on and off, **nothing here localises a defect to
the relaxed state space**. Phase 5.4 asked for that contrast to be reported loudly if the flag were
correct with commutation off and wrong with it on. It is not: the flag behaves the same both ways.

### 4.2 The one disagreement, which goes the other way

`qft_6@grid_2x3`, with commutation both on and off: **CANDOR returns 5 SWAPs where QMAP's exact
mapper returns 6.** CANDOR's result passes its unitary-equivalence check against the original
circuit, so the 5-SWAP routing is a genuine valid routing of that circuit, not a miscount.

This was probed before being written up. All five of QMAP's layering strategies were tried on this
instance: `disjoint_2q_blocks`, `disjoint_qubits`, `individual_gates` and `odd_gates` all return 6,
and `qubit_triangle` times out. Both readings of QMAP's returned permutation — treating it as
physical→logical and as logical→physical — give CANDOR 5 SWAPs with the unitary check passing, so
the finding does not rest on reading the layout backwards.

The likely explanation is a **third difference in problem statement**, beyond the two in section 2:
CANDOR's settle phase executes a frontier gate the moment its qubits become adjacent, which can
happen part-way through a SWAP sequence, while QMAP's formulation places gates in layers separated
by permutations. A router that may interleave gate execution with routing has strictly more freedom.
**This is a hypothesis, not an established fact.** What is established is that CANDOR's 5-SWAP
routing is valid, and that "exact" in QMAP's sense is exact with respect to QMAP's formulation,
which is not identical to ours. It is not evidence that CANDOR beats an optimal solver.

### 4.3 What the own-layout column measures

From its own greedy placement, CANDOR is **higher than QMAP on 11 of 14 comparable instances with
commutation on, and 13 of 14 with it off**. This is not a search result and must not be read as one:
QMAP's exact mapper searches over the initial layout as well as the routing, so its count is a lower
bound on what any router can reach from a layout fixed in advance.

The gap is informative about something else, though. On the GHZ instances, QMAP returns 0 SWAPs —
`ghz(n)` decomposes to a CX chain, which a line embeds exactly — while CANDOR from greedy placement
returns 3, 4, 2 and 5 on `ghz_5@line_5`, `ghz_6@line_6`, `ghz_6@grid_2x3` and `ghz_7@line_7`. Handed
QMAP's layout, CANDOR returns 0 on all four. **The SWAPs CANDOR spends on these instances come from
its greedy initial placement, not from its search.** That is a weakness worth recording, and it is
the opposite of the weakness this check set out to look for.

### 4.4 Commutation contrast

With the layout held at CANDOR's own greedy placement, enabling the commutation-aware DAG never
costs SWAPs and saves them on 5 of 16 instances:

| Instance | commutation ON | commutation OFF | saved |
|---|---|---|---|
| `qaoa_5@line_5` | 2 | 3 | 1 |
| `qft_5@line_5` | 7 | 8 | 1 |
| `qft_6@grid_2x3` | 6 | 7 | 1 |
| `qft_6@line_6` | 12 | 17 | 5 |
| `qft_7@line_7` | 18 | 23 | 5 |

All other instances are unchanged. Recall from section 2.3 that `rzz` is decomposed to the comparison
basis before either tool sees the circuit, so this contrast is **weaker** than in the study's own
runs, where QAOA's commuting structure is visible to the DAG. The QAOA row here understates the
mechanism rather than flattering it.

### 4.5 Fallback rate — the limiting number

Phase 5.5: an optimality claim with an unreported fallback rate is unfalsifiable, because a fallback
row carries no guarantee at all. Read from the frozen `results/week3/benchmark_set.csv`, per family:

| Method | qaoa | qft | random |
|---|---|---|---|
| `A*-hop` | 3/4 (75%) | 0/4 (0%) | 35/60 (58.3%) |
| `A*-hop+comm` | 2/4 (50%) | 0/4 (0%) | 33/60 (55.0%) |
| `A*-noise` | 3/4 (75%) | 1/4 (25%) | 36/60 (60.0%) |
| `A*-noise+comm` | 2/4 (50%) | 0/4 (0%) | 35/60 (58.3%) |

And from `results/results.csv` (7 circuits per method, small widths): 1/7 (14.3%) for all four A\*
methods.

**This is the single most important qualification in this document.** On the 68-qubit benchmark set,
**the A\* search is abandoned for greedy on roughly 55–60% of the random-circuit rows and 50–75% of
the QAOA rows.** The admissibility argument in `docs/ADMISSIBILITY.md` and the agreement measured
above therefore apply to a minority of the headline benchmark run. The 0-of-14 fallback count inside
this check is a property of 5–7 qubit instances with a 300,000-node budget, and does not transfer to
the 68-qubit runs, which use 20,000 nodes.

---

## 5. What this check does and does not establish

**It does establish**, on the instances where the exact solver finished:

- CANDOR's A\* search, at β = 0, weight 1.0 and with unrestricted candidates, returns the
  minimum SWAP count from a given initial layout, as judged by a solver that shares no code with it.
- Its routed circuits are legal and unitary-equivalent: every run in this check had `verify=True`,
  and the per-instance unitary-check column records the result.

**It does not establish:**

- **Anything about the noise-weighted cost.** β = 0 throughout. The check validates the search, not
  the objective.
- **Anything at the study's own scale.** These are 5-to-10-qubit instances on devices of 5 to 10
  qubits. The reference device in `results/results.csv` is a 68-qubit heavy-hex lattice, far beyond
  any exact solver. Agreement here is not evidence of agreement there.
- **Anything about the frontier restriction.** `restrict_swaps=False` throughout, because the
  `optimal` flag is already False whenever the restriction is on. The restriction's cost is measured
  separately, in `results/restriction_gap.csv`.
- **Anything about runs that exhaust the node budget.** Those fall back to greedy and carry no
  guarantee at all. Their rate is in §4 and is the honest denominator for any optimality claim: a
  claim whose fallback rate is unreported is unfalsifiable.
- **Anything about the initial placement.** CANDOR's greedy placement is not optimal and this check
  does not claim it is; the own-layout column measures exactly how far from QMAP's searched layout it
  lands.
