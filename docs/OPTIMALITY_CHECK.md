# Optimality check against independent exact solvers

`docs/ADMISSIBILITY.md` argues that CANDOR's heuristic is admissible, and so that its A\* search, at
weight 1.0 with unrestricted candidates and from a fixed initial placement, returns a minimum-cost
routing under this project's cost model. This document tests that argument.

**Result, 25 December 2026: CANDOR matched an exact reference on 90 of 90 comparisons at 5-7 qubits**
(β = 0, fixed initial layout, unrestricted SWAPs). The first version of this check, on 24 December,
compared CANDOR with MQT QMAP although the two were solving different problems, and one instance
exposed it. Section 4.1 explains that instance. The statement in the first version that QMAP's count
is a lower bound on CANDOR's was **wrong** and is withdrawn.

It says nothing about the study's 68-qubit device, where more than half of the searches do not finish
(section 4.6 and [`FALLBACK_ANALYSIS.md`](FALLBACK_ANALYSIS.md)).

| Script | Writes to `results/optimality_check/` |
|---|---|
| `scripts/verify_optimality.py` (24 Dec) | `optimality_check.csv`, `summary.json` |
| `scripts/diagnose_disagreement.py` (25 Dec) | `disagreement/` |
| `scripts/recheck_optimality.py` (25 Dec) | `matched_order.csv` |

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

## 2. Four mismatches between the two tools, and how each is handled

A comparison between two mappers is worthless unless both solve the same problem. As shipped, these
two differ in four respects. The first three were handled in the first version of this check. The
fourth, gate order, was missed and caused its one disagreement.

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

QMAP therefore has a freedom CANDOR lacks, the choice of layout. (It also lacks one CANDOR has:
section 2.4.) Two comparisons are run per instance:

| Comparison | What CANDOR starts from | What a gap means |
|---|---|---|
| **own-layout** | CANDOR's own greedy interaction-graph placement | Measures **layout + routing**, and only QMAP searched the layout. CANDOR exceeding QMAP here is **expected and is not a defect.** |
| **fixed-layout** | QMAP's chosen layout, read off the mapped circuit and inverted into CANDOR's logical→physical convention | Both route from the **same** layout. This is the comparison that can falsify `ADMISSIBILITY.md`. |

The layout is read from `mapped.initial_layout`, which QMAP reports as `{physical: logical}`, and
inverted. The direction was checked by hand on a 4-qubit path instance before use.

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

### 2.4 The gate order: fixed by comparing under one rule at a time

QMAP's exact mapper keeps the two-qubit gates in the order the circuit lists them. CANDOR keeps only
the order that dependencies force: with commutation off, two gates may swap places if they share no
qubit; with it on, also if they commute. Every order CANDOR may use computes the same unitary, but
some need fewer SWAPs, so CANDOR can correctly return fewer than QMAP's exact minimum.

`scripts/recheck_optimality.py` compares both sides under the same rule, for three rules:

| Rule | What must stay in order | Exact reference |
|---|---|---|
| written | every gate, as listed | QMAP, and an independent search |
| dependency | gates that share a qubit | the independent search |
| commuting | gates that do not commute | the independent search |

The independent search is a breadth-first search over (layout, executed gates). It uses none of
CANDOR's search, dependency-graph or commutation code, and decides commutation by multiplying the
gate matrices. Unlike QMAP it was written in this repository, for this check. It agrees with QMAP
wherever QMAP finished (section 4.2), which is the evidence that the search itself is right.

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

### 4.1 The disagreement, explained

On `qft_6@grid_2x3`, from the same initial layout, **CANDOR uses 5 SWAPs and QMAP's exact mapper 6**,
with commutation on or off. An exact solver cannot be beaten on its own problem, so this had to be
explained before the check could be cited. Everything below is in
`results/optimality_check/disagreement/diagnosis.json`.

**CANDOR's circuit is correct.** It contains 5 `swap` gates, passes `check_physical_circuit`, and
passes `check_unitary_transpiled` with the routing permutation applied.

| Explanation tested | Holds? | Evidence |
|---|---|---|
| (a) QMAP restores the qubits to their starting positions and CANDOR does not | No | QMAP's output permutation differs from its initial layout, so it leaves them permuted too |
| (b) The two count different things | No | QMAP reports 6, and its circuit contains 6 `swap` gates |
| (c) QMAP did not really run its exact method | No | It finished without a timeout, and the independent search confirms that 6 is the minimum of its problem, over all 720 layouts |
| (d) The tools received different circuits | No | The same 105 gates, angles and qubits, in the same order |
| **The two enforce different gate orders** | **Yes** | See below |

Three results establish the last row:

- the independent search gives a minimum of **6** for the listed order and **5** for dependency
  order, both from QMAP's layout and over all 720 layouts;
- when the same circuit is given to QMAP with its gates listed in the order CANDOR executed them (the
  same unitary), **QMAP also returns 5**;
- CANDOR made to follow the listed order returns **6** (`matched_order.csv`).

So neither tool is wrong. The first version blamed CANDOR's settle phase and marked that as a
hypothesis; it is not the cause.

### 4.2 The matched comparison

The full 5-7 qubit set, each side under the same rule:

| Comparison | Agree | CANDOR higher | CANDOR lower |
|---|---|---|---|
| CANDOR against the independent search, written order | **30 of 30** | 0 | 0 |
| CANDOR against the independent search, dependency order | **30 of 30** | 0 | 0 |
| CANDOR against the independent search, commuting order | **30 of 30** | 0 | 0 |
| CANDOR against QMAP, written order, QMAP's layout | **14 of 14** | 0 | 0 |
| QMAP against the independent search, written order, any layout | **14 of 14** | - | - |

The 30 are 16 instances from CANDOR's own layout and 14 from QMAP's; QMAP timed out on the other two
and so gave no layout. No CANDOR run fell back to greedy, and every routed circuit passed the
legality and unitary checks.

The 14 of 14 against QMAP replaces the earlier 13 of 14. QMAP's own counts were **not** recomputed:
they are the 24 December values, because QMAP's settings and its problem did not change. What
changed is that CANDOR now follows the same order.

The independent search also solves the two instances on which QMAP timed out: in written order with
the layout free, `qft_6@line_6` needs 11 SWAPs and `qft_7@line_7` needs 16.

**Negative control.** Agreement is worth little if the check could not fail. Every comparison was
repeated at weight 5.0, where the heuristic is no longer a lower bound. The search then returned too
many SWAPs on 21 of 90 comparisons, the check caught each one, and CANDOR's `optimal` flag was
set on none of them.

### 4.3 What the first version reported

From the same layout, without matching the gate order: 13 of 14 equal, one CANDOR lower, none higher,
with commutation on and off alike. `confirmed_bugs` in `summary.json` was and remains empty. Those
rows are kept unchanged in `optimality_check.csv`.

### 4.4 What the own-layout column measures

From its own greedy placement, CANDOR is **higher than QMAP on 11 of 14 comparable instances with
commutation on, and 13 of 14 with it off**. This is not a search result and must not be read as one:
QMAP's exact mapper chooses the initial layout as well as the routing. The gap mixes that advantage
with the gate-order freedom in section 2.4, which works the other way.

The gap is informative about something else, though. On the GHZ instances, QMAP returns 0 SWAPs —
`ghz(n)` decomposes to a CX chain, which a line embeds exactly — while CANDOR from greedy placement
returns 3, 4, 2 and 5 on `ghz_5@line_5`, `ghz_6@line_6`, `ghz_6@grid_2x3` and `ghz_7@line_7`. Handed
QMAP's layout, CANDOR returns 0 on all four. **The SWAPs CANDOR spends on these instances come from
its greedy initial placement, not from its search.** That is a real weakness, and a different one from
the one this check set out to look for.

### 4.5 Commutation contrast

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

### 4.6 Fallback rate — the limiting number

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

**This is the most important qualification in this document.** On the 68-qubit benchmark set, **the A\*
search is abandoned for greedy on roughly 55–60% of the random-circuit rows and 50–75% of the QAOA
rows.** The admissibility argument and the agreement above therefore apply to a minority of that run.
The absence of fallbacks inside this check is a property of 5–7 qubit instances with a 300,000-node
budget, and does not transfer to the 68-qubit runs, which use 20,000 nodes.
[`FALLBACK_ANALYSIS.md`](FALLBACK_ANALYSIS.md) measures what that does to the comparison with SABRE.

---

## 5. What this check does and does not establish

**It does establish**, on 16 instances of 5 to 7 qubits:

- At β = 0 and weight 1.0, with unrestricted candidates and from a given initial layout, CANDOR's A\*
  search returns the minimum SWAP count for the gate-order rule it is given.
- Its routed circuits are legal and unitary-equivalent to the originals.

**It does not establish:**

- **Anything about the noise-weighted cost.** β = 0 throughout. The check validates the search, not
  the objective.
- **Anything at the study's own scale.** These are 5-to-7-qubit instances on devices of 5 to 7
  qubits. The reference device in `results/results.csv` is a 68-qubit heavy-hex lattice, far beyond
  any exact solver. Agreement here is not evidence of agreement there.
- **Anything about the frontier restriction.** `restrict_swaps=False` throughout, because the
  `optimal` flag is already False whenever the restriction is on. The restriction's cost is measured
  separately, in `results/restriction_gap.csv`.
- **Anything about runs that exhaust the node budget.** Those fall back to greedy and carry no
  guarantee at all. Their rate is in §4.6, and any optimality claim must state it.
- **Anything about the initial placement.** CANDOR's greedy placement is not optimal and this check
  does not claim it is; the own-layout column measures exactly how far from QMAP's searched layout it
  lands.
