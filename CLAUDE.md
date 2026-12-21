# CLAUDE.md: QRoute Research Project Handoff

Place this file at the root of the `qroute` repository (github.com/Bazuka13/qroute). Claude Code reads it at the start of every session.

---

## 1. Project in one paragraph

We are turning QRoute, an A* qubit-routing compiler, into an honest, reproducible research study. Research question: **when does commutation- and noise-aware routing beat Qiskit's SABRE router, and how does that benefit depend on circuit structure and scale?** The project supports a LANL Quantum Summer School 2027 application (deadline 15 January 2027; plan submits 13 January). Deliverables: a clean public repository, a four-page report, a one-page poster or summary, and a short demo notebook. This is a reproducible study, not a publication. Honesty and reproducibility matter more than headline numbers.

## 2. Ground rules (read before every session)

1. **Never state a number that is not in a results file.** Every claim traces to a CSV row, a test, or a figure produced by `reproduce.sh`.
2. **Do not claim optimality** without its conditions: fixed initial placement, relaxed commutation DAG, and the action set the search used.
3. **Label simulation as simulation.** Never present noise-model results as hardware results.
4. **No features the research question does not need.** No dashboards, visualizers, extra backends, or new algorithms in January.
5. **Never commit secrets.** The IBM token lives in an environment variable or a `.gitignore`d file.
6. **Verify before fixing.** For each bug in section 5, reproduce it with a test first, fix it, then confirm the test passes.
7. **Ask before deleting** any result file, tag, or branch.
8. **Log decisions.** Append every decision (what changed, why) to `docs/DECISIONS.md`.

## 3. Current status (as of 17 December 2026)

- Week 1 (15–21 Dec) is in progress. Environment, baseline tag, and bug list are the immediate priorities.
- Only the original repository state exists. Create `v0.1-baseline` first.
- `results.csv` holds pilot results (one instance per circuit). They are not yet a fair comparison.
- The old resume bullets contained claims the code does not support. Replacement wording is in section 9.

## 4. Repository map

| File | Role | Notes |
|---|---|---|
| `qroute/astar.py` | A* search, frontier-restricted SWAPs, greedy fallback | Docstring claims "99%+ optimality": unsupported |
| `qroute/problem.py` | State space, transitions, step cost, heuristic h(n), `evaluate()` | h = max(d−1) over frontier gates. Admissible and consistent in SWAP-count units |
| `qroute/circuit.py` | Gate classification, commutation-aware DAG | Role-based rules; sound as a sufficient condition |
| `qroute/verify.py` | `check_routing` (legality), `check_unitary` (semantics) | `check_unitary` silently returns True above 10 qubits |
| `qroute/baselines.py` | Greedy router, BFS (unit-cost, unrestricted) | BFS is the SWAP-count reference on small circuits |
| `qroute/placement.py` | Trivial and greedy interaction-graph placement | Greedy placement is only a noise tie-breaker |
| `qroute/hardware.py` | Hardware model, synthetic topologies, IBM loading | `heavy_hex(3,3)` likely ~68 qubits, not 24 (verify). Fallback may replace real calibration with synthetic noise (verify) |
| `qroute/pipeline.py` | `route()` entry point; `METHODS` registry | Qiskit path returns before `evaluate` and verification |
| `qroute/qiskit_bench.py` | SABRE, Lookahead, Basic via `transpile`; custom "stochastic" router | Custom stochastic is NOT Qiskit's pass. SABRE picks its own layout |
| `qroute/quantum_eval.py` | Aer noisy simulation, Hellinger fidelity | Crashes for Qiskit results (empty `l2p_final`). Depolarizing conversion p = 4e/3 needs checking |
| `qroute/benchmarks.py` | `SUITE`: qaoa_6/8/10, qft_5/6, ghz_8, rand_8 | One instance per family, one seed each |
| `run_benchmarks.py` | Batch runner, CSV and plots | Always enables `tracemalloc`; swallows exceptions per row |
| `tests/test_core.py` | Unit tests | Weak: one instance each. Docstring says "5 methods"; there are 8 |
| `results.csv` | Pilot results | Several QAOA-8/10 rows are budget-limited greedy fallbacks |

Method names in `results.csv`: `A*-noise+comm` = commutation + noise; `A*-noise` = noise only, strict order; `A*-hop` = neither (unit cost, strict order). In the pilot tables, "noise-blind" means `A*-hop`.

## 5. Known bugs and issues (fix list, priority order)

1. **Fidelity crash for Qiskit results.** `noisy_fidelity` indexes `l2p_final`, which is empty for Qiskit results. `run_benchmarks.py` drops those rows silently under `--fidelity`.
2. **Greedy fallback reported as success.** When the A* budget runs out, the result has `success=True` and no fallback flag. Add a `fallback` field; never report fallback rows as A* results.
3. **Asserts stripped under `python -O`.** Used in `verify.py` and `pipeline.py`. Replace with explicit exceptions.
4. **`check_unitary` silently passes above 10 qubits.** Return an explicit "skipped" status; never count skipped as verified.
5. **Qiskit path skips verification.** `route()` returns early for `qiskit_*` methods before legality checks.
6. **Stochastic baseline mislabeled.** `stochastic_route` is custom. Either call `transpile(..., routing_method="stochastic")` or rename the custom one.
7. **SABRE layout confound.** `qiskit_route` uses `initial_layout=None` and `optimization_level=1`, so SABRE chooses its own layout. Comparisons must use identical layouts (SABRE at level 0 with `initial_layout=l2p0`).
8. **Inconsistent depth measurement.** SABRE depth is measured after Qiskit's optimization passes; QRoute depth on the raw emitted order. Use one ASAP-layer scheme for all.
9. **Inconsistent region setting.** `compare_with_qiskit` uses `region=False`; `run_benchmarks.py` uses the default `region=True`.
10. **Timing biased by tracing.** `run_benchmarks.py` always passes `measure_memory=True`. Separate timing runs from memory runs.
11. **Qubit count in docs.** Print `hw.n` for `load_backend("synthetic")`. Correct the README if it differs from 24.
12. **Fidelity convention.** Check whether Qiskit's `depolarizing_error` parameter matches the average-gate-error convention. The 4/3 vs 5/3 factor changes the error parameter by 25%.
13. **Synthetic-fallback check.** Confirm whether `fake_brisbane` and `fake_kyoto` trigger the synthetic-noise fallback in `from_backend`. If they do, the README's "real calibration" wording is wrong.
14. **Missing ablation.** Add noise-blind + commutation (`A*-hop+comm`) so the two effects can be separated.
15. **Weak tests.** Replace single-instance tests with property tests against unrestricted Dijkstra on about 200 random small instances.
16. **Unused fields.** `t1` and `t2` are loaded but unused. Document or remove.
17. **Restriction gap unmeasured.** The docstring's "99%+" is unsupported. Measure the median and worst-case SWAP gap between restricted and unrestricted search.

## 6. Proof status

- **Admissibility of h(n): correct.** One SWAP changes any gate's distance by at most one hop, so h = d−1 lower-bounds the SWAP count. Every SWAP costs at least 1, so h ≤ h\*. The bound is in SWAP units and ignores noise. A tighter admissible bound is (d−1)·c_min.
- **Consistency: correct in outline.** Verify with property tests.
- **Optimality: conditional only.** Holds for fixed placement, relaxed DAG, and the action set used. Not global. Restricted search is not flagged `optimal`. Budget-exhausted runs are not optimal.
- **Commutation soundness: correct as a sufficient condition** under the role classification in `circuit.py`. Keep the unitary regression test.

## 7. Results (regenerated under the fair protocol; not yet frozen)

The pilot table that used to be here (one instance per circuit, mismatched layouts) is superseded and
has been removed. Do not quote it or any number from it. Quote numbers only from the files below,
each of which labels its own rows (simulation, model prediction, or hardware).

| Result | File(s) | Notes |
|---|---|---|
| Main comparison, QRoute vs SABRE (level 0, same initial layout) | `results/results.csv`, `results/run-manifest.txt`; summarised in `README.md` | Regenerated by `reproduce.sh`. SABRE level 1 is a separate labelled column (K-20) |
| Benchmark set: 34 circuits x 2 calibration samples | `results/week3/benchmark_set.csv`, `results/week3/benchmark_summary.csv` | SIMULATION. Fallback rows are flagged and are never A* results |
| Scaling sweep | `results/week3/scaling.csv`, `results/week3/scaling_summary.csv` | Bounded variant dropped (D-29) |
| Structure: commuting fraction vs gain | `results/week3/structure_summary.csv` (pre-registered, D-28); `results/week3/structure_benchmark_correlation.csv` (every benchmark circuit, D-35) | OBSERVATION, confounded by circuit family |
| Noisy simulation, 8 qubits or fewer | `results/week3/noisy_simulation.csv`, `results/week3/noisy_simulation_summary.csv` | SIMULATION. ESP (model) and Hellinger (Aer, p = 4e/3) reported separately |
| Restriction gap | `results/restriction_gap.csv` | Small instances only; a limitation on the 68-qubit device (K-13) |
| Hardware, `ibm_fez`, two runs of six circuits | `results/hardware/`, `docs/HARDWARE_LOG.md`, draft `docs/REPORT_HARDWARE_DRAFT.md` | HARDWARE. Run 2 executed after a two-qubit recalibration (D-34 addendum) |

Interpretation: `docs/WEEK3_FINDINGS.md`. Open issues: the 19 December roll-up in
`docs/KNOWN_ISSUES.md`. Status: freeze check passed 19 Dec; `v0.1-results` not tagged.

## 8. Roadmap (dates fixed; check items off in `docs/CHECKLIST.md`)

### Week 1: Foundation (15–21 Dec)
- Confirm LANL requirements, deadline, and format from the official page. Save a copy to `docs/application/`.
- Build a pinned virtual environment; run tests; record every failure in `docs/KNOWN_ISSUES.md`. Do not fix anything yet.
- Tag `v0.1-baseline`.
- Fix bugs 1, 3, 11. Rename or replace the stochastic baseline (bug 6).
- Write `reproduce.sh`: environment check, tests, results regeneration, figures. It must run from a clean clone.
- Write the headline comparison into the README: QRoute vs SABRE, 6–10 qubits, identical initial layouts.
- **Checkpoint:** `reproduce.sh` runs end to end.

### Week 2: Fair protocol and theory (22–28 Dec)
- Bug 7: SABRE at level 0 with `initial_layout=l2p0`. Report level-1 as a separate labelled column.
- Bug 8: uniform ASAP depth for all methods.
- Bug 10: separate timing and memory runs.
- Bug 2 and budget: uniform node budget; fallback column.
- Bugs 4, 5: explicit verification status for every method.
- Add the noise-blind + commutation ablation (bug 14).
- Property tests: heuristic admissibility and consistency vs unrestricted Dijkstra on about 200 instances.
- Commutation unitary regression test on every small benchmark.
- Measure the restriction gap (bug 17).
- Draft formal statements with exact conditions in `docs/MODEL.md`.
- Optional: GitHub Actions workflow that runs tests on push.
- **Checkpoint:** all tests pass; restriction gap measured.

### Week 3: Experiments and hardware (29 Dec – 4 Jan)
- Benchmark set: QAOA on 8 and 10 qubits, QFT on 5 and 6, 30 random circuits with recorded seeds, two calibration samples.
- Scaling sweep: exact search on 6–12 qubits; bounded or beam variant on 15–30 qubits; compare with SABRE. **Decision point 2 Jan:** if the variant is not working, drop it and document it as future work.
- Structure analysis: commuting-gate fraction and interaction density vs QRoute gain across several hundred circuits. Report correlation with a confidence interval.
- Noisy simulation on circuits of 8 qubits or fewer, with the corrected fidelity convention (bug 12).
- IBM hardware: create the account; token in an environment variable; one small test job first; then 4–6 circuits of 6–10 qubits, both methods with identical initial layouts, at least 4,000 shots, repeated over 2–3 days. Record job ID, backend, shots, submission time, and calibration timestamp. **Submit all hardware jobs by 2 Jan.**
- **Freeze** simulation code and benchmark set on 4 Jan. Regenerate `results.csv`; tag `v0.1-results`.
- **Checkpoint:** every simulation number comes from the frozen file; hardware jobs are queued or done.

### Week 4: Analysis and write-up (5–11 Jan)
- Retrieve hardware results; match each to its job record; report failures.
- Medians, bootstrap confidence intervals, paired Wilcoxon tests. Show calibration context beside hardware results.
- Draft the four-page report in this order: introduction and question; formal model and what the proofs establish; method; evaluation protocol including fairness decisions; simulation, scaling, and structure results; hardware results; limitations; related work; reproduction instructions; disclosure of AI tool use and how output was verified.
- Generate every figure via `reproduce.sh`. Each figure needs a title, labelled axes, intervals, and a caption saying what it does and does not show.
- Claim-to-evidence check: every result sentence points to a table, figure, or test. Remove or weaken anything without support.
- Update README (results summary, limitations, install, reproduction) and add the demo notebook.
- One-page summary: headline figure, hardware result, main finding, limitations.
- **Checkpoint:** a reader who has never seen the project can reproduce the main table.

### Packaging and submission (12–13 Jan; 14–15 Jan buffer, no new work)
- Clean-clone test: `reproduce.sh` output matches frozen results.
- Read the report aloud for overclaiming. Remove any "optimal" without its conditions.
- Check links, names, versions, and the application's required format against the official page.
- Back up the repository and report. Submit 13 Jan; save the confirmation. Tag `v1.0-submission`.

## 9. Resume wording (use until results are final)

**QRoute: Noise- and Commutation-Aware Qubit Router** (in progress, open source)
*Python, Qiskit, NetworkX, A\* search, OpenQASM*

- Built an A\* qubit-routing search that prices SWAP gates by coupler calibration error and exploits commuting two-qubit gates to reduce routing overhead.
- Formulated an admissible heuristic for the search and a commutation-aware dependency graph, and verified that compiled circuits preserve their unitary on circuits of up to 10 qubits.
- Benchmarking against Qiskit's SABRE router with matched initial layouts on QAOA, QFT, and random circuits in simulation, and on IBM Quantum hardware (`ibm_fez`). Target completion: January 2027.

Add numbers to these bullets only after Week 3 is frozen and tagged, and only from the files in
section 7, with their labels (simulation or hardware) and conditions.

**Do not use** these old, unsupported claims: "127Q IBM Eagle" hardware results; "+98% ESP"; "−23.5% depth"; "54.5% SWAP reduction" (compared against greedy and a budget-limited run); "beat SabreSwap" (unfair layouts); "97% search pruning" (compared two different algorithms). They are listed only so they are not reused.

## 10. Stop rules

- Do not start a new algorithm in January. Unfinished improvements go to future work.
- If running more than three days behind in any week, cut optional items first: CI, notebook, extra benchmarks.
- If the restriction gap is large, keep it as a measured finding and state it as a limitation.
- If the structure result is weak, report it as an open question.
- If hardware access fails by 2 Jan, use the calibration-snapshot simulation as the main evidence and label hardware work as a validation check.

## 11. Decisions made during planning

- Develop locally in VS Code with a pinned virtual environment; GitHub for version control.
- Run hardware directly on IBM Quantum through `qiskit-ibm-runtime`, not qBraid, to keep the Qiskit comparison clean.
- Scope: one research question, one main comparison, one scalable variant at most. No new algorithm in January.
- Hardware scope: 4–6 small circuits, two or three days, both routers under identical layouts.
- Wording discipline: simulation labelled as simulation; no claims beyond frozen results.

## 12. First session for Claude Code (suggested prompt)

> Read CLAUDE.md. Start Week 1. First, create a pinned virtual environment and run the test suite, writing every failure into docs/KNOWN_ISSUES.md. Do not fix anything yet. Then create the tag v0.1-baseline and report back with the failure list before changing code.

Work in small, reviewable commits. After each change, run the tests and state what changed and what was verified.
