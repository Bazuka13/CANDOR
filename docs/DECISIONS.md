# Decision Log

Append-only. Every entry records what changed and why, per `CLAUDE.md` ground rule 8.

---

## 2026-12-17 — Week 1 session 1 (environment, baseline, bug survey)

**D-1. Pinned the environment by freezing the existing `.venv` rather than resolving fresh.**
PyPI throughput this session was roughly 6 KB/s; `uv pip install -r requirements.txt` timed
out after 100 s and a retry with a 300 s timeout had not finished resolving after several
minutes. Freezing the existing `.venv` instead produced `requirements.lock.txt`
(76 packages, qiskit 2.6.1 / Python 3.12.7). This has a benefit beyond expedience: that
env is the one that produced the pilot `results.csv`, so the lock describes the
environment the existing numbers came from rather than whatever resolves today. The
existing `.venv` was verified byte-for-byte identical to the lock before the tests were
run in it. Recorded as open issue E-1 in `KNOWN_ISSUES.md`: the lock is not yet
demonstrated to install from clean, and the Week 1 `reproduce.sh` clean-clone checkpoint
is what will establish it.

**D-2. Created `.venv-pinned` as a second environment instead of replacing `.venv`.**
Replacing `.venv` would have destroyed the environment the pilot results came from before
a clean install was proven to work. `.venv-pinned` was then built from the lock, verified
byte-for-byte identical to it, and the test suite run there: 11 passed in 17.99s, matching
the 11 passed in 17.42s from `.venv`. `.venv-pinned` is now the environment of record;
`.venv` is kept until the clean-clone test at the `reproduce.sh` checkpoint, then it can
go. The clean install resolved against a warm pip HTTP cache rather than a cold network,
which is recorded as the caveat on E-1.

**D-3. Tagged `v0.1-baseline` at `e74f5a1`, excluding two uncommitted whitespace changes.**
`qroute/qiskit_bench.py` and `tests/test_qiskit.py` each carried one added trailing blank
line. The baseline is meant to mark the original repository state, so the tag points at
the commit rather than a new commit of the working tree. Noted in `KNOWN_ISSUES.md`
section 7; the two newlines are still uncommitted.

**D-4. Recorded verified defects, not just test failures, in `KNOWN_ISSUES.md`.**
The test suite passes 11/11, so a literal "list of failures" would have been empty and
would have read as a clean bill of health. The eleven green tests detect none of the
defects in `CLAUDE.md` section 5. Six defects were reproduced directly with read-only
probe scripts run outside the repository (K-1 through K-6) and eight more were located in
the baseline source (K-7 through K-14). No project code was changed.

**D-5. Did not fix anything.** Per the Week 1 instruction and ground rule 6, the bug list
was recorded and the baseline tagged before any code change. Fixes for issues 1, 3, 11 and
the stochastic rename (issue 6) are the next step and are not started.

**Open from this session:**
- The root `.gitignore` has `.venv/` and `venv/` but not `.venv-pinned/`. No commit risk
  today: `uv venv` wrote a self-ignoring `.venv-pinned/.gitignore` containing `*`. Still
  worth adding the pattern to the root file so the protection does not depend on a
  tool-generated file inside the env.
- `requirements.txt` (unpinned) and `requirements.lock.txt` (pinned) both exist with
  nothing stating which `reproduce.sh` uses.

---

## 2026-12-17 — Week 1 session 2 (bug fixes K-1, K-2, K-3, K-6; device decision)

**D-6. One device and one region setting: `heavy_hex(3, 3)` (68 qubits), `region=False`.**
This resolves K-4 and K-11 together, and the region half was the substantive decision.

*Device.* `load_backend("synthetic")` has always returned `heavy_hex(3, 3)`, which is 68
qubits. The "24 qubits" in `hardware.py` and the README was simply wrong and was never a
property of the code. Nothing about the device changed; the documentation was corrected
to match it, and `SYNTHETIC_DEVICE_QUBITS = 68` now pins it so the two cannot drift apart
again. 68 qubits also accommodates the Week 3 scaling sweep (15–30 qubit circuits)
without changing devices mid-study, which would break comparability across weeks.

*Region.* Changed the `route()` default from `region=True` to `region=False`, so every
circuit is routed on the full 68-qubit device. Two reasons, in order of weight:

1. With `region=True` the extracted sub-region is sized from the circuit
   (`num_qubits + region_slack`). Measured across the benchmark suite, that produced
   devices of 7, 8, 8, 10, 10, 10 and 12 qubits — *a different device per circuit*. "The
   device" was not one device, and comparing QAOA-6 against QAOA-10 was comparing results
   from two different machines. This alone is disqualifying.
2. `region=False` also turns out to route better. Measured on the suite with a 20,000
   node budget, SWAP counts with `region=True` vs `region=False`: QAOA-8 10 vs **6**,
   QFT-5 8 vs **5**, QFT-6 12 vs **9**, Random-8 7 vs **5**, QAOA-6 5 vs 5, GHZ-8 0 vs 0.
   Only QAOA-10 was worse (13 vs 15), and both of those are budget-exhausted fallbacks.
   Runtimes were comparable. So the pilot's `region=True` setting was understating QRoute
   on four of seven circuits.

Region extraction is a noise-aware pre-selection step, not routing. Removing it keeps the
research question about routing, which is what the study claims to measure. The fairness
argument is unaffected either way, since `route()` already passed the same `sub` graph to
both QRoute and the Qiskit path; the inconsistency was between entry points, not between
methods. `compare_with_qiskit` no longer passes `region` explicitly, so both entry points
now inherit the one default.

**D-7. Noise provenance is recorded on the object, not left to a warning.**
`from_backend` substituted synthetic noise for placeholder calibration data and announced
it only through `warnings.warn`, which pytest and plain scripts discard by default.
`Hardware.synthetic_noise` now records it, `best_region` propagates it to sub-regions, and
the substitution is logged through the `qroute.hardware` logger as well as warned. Measured:
`fake_kyoto` has placeholder rates on **all 144 couplers** and is substituted;
`fake_brisbane` carries measured errors and is not. The README now states this per backend
and says plainly that Kyoto results are simulation on a real topology. Generator
topologies (`heavy_hex`, `grid`, `line`) default to `synthetic_noise=True`, which they are.

**D-8. Removed the "99%+ optimality" claim from `astar.py`.**
Ground rule 1 forbids stating a number that is not in a results file, and no measurement
in this repository supports that figure. The docstring now says what the code actually
guarantees — optimality over the restricted frontier-touching action set only — and points
at fix item 17 for the measurement. The code was already correct: `astar.py` leaves
`RouteResult.optimal` False whenever `restrict_swaps` is on, which is the default.

**D-9. Marked the README's pilot results table as superseded rather than deleting it.**
Ground rule 7 says to ask before deleting results. The table is kept with a header stating
that it predates the fairness fixes, lists what was wrong with it (mismatched layouts, two
depth definitions, per-circuit devices, unmarked fallbacks), and says not to cite it.

**D-10. Renamed the randomized baseline rather than calling Qiskit's pass (K-8).**
Fix item 6 offered two options: call `transpile(..., routing_method="stochastic")`, or
rename the custom router. The first option is **not available**. Measured on the pinned
environment (qiskit 2.6.1):

```
stochastic   TranspilerError: 'Invalid plugin name stochastic for stage routing'
sabre        OK
lookahead    OK
basic        OK
```

Qiskit 2.x removed the StochasticSwap routing plugin, so no comparison against the real
pass is possible at all. Renaming was the only option, not a preference.

- `stochastic_route` -> `randomized_route`; method name `QRoute-Randomized`.
- Registry key `Qiskit-Stochastic` -> `QRoute-Randomized`, algo tag `qiskit_stochastic`
  -> `randomized`, so it no longer dispatches through the Qiskit code path and cannot be
  mistaken for one by the `algo.startswith("qiskit_")` test.
- `qiskit_route(routing_method="stochastic")` now raises `ValueError` naming the
  replacement, instead of silently serving a QRoute router under a Qiskit label.
- `compare_with_qiskit` returns `qroute_randomized` in place of `qiskit_stochastic`.
- README section retitled, with a correction note: the old text claimed "a faithful
  implementation of Qiskit's StochasticSwap" and reported QRoute's margin "vs
  StochasticSwap", which was QRoute compared against QRoute. Figures retained for
  provenance, marked not to be cited (ground rule 7).
- `app.py` and `run_benchmarks.py` updated so the renamed method stays reachable.

A test asserts that `transpile` still rejects `"stochastic"`, so if a future Qiskit
restores the pass the suite will say so rather than leaving the decision stale.

**D-11. Fix item 12 resolved by measurement: the existing `p = 4e/3` is correct. No change.**
Fix item 12 asked whether Qiskit's `depolarizing_error` parameter matches the
average-gate-error convention `quantum_eval.py` assumes, and whether the factor should be
5/3 rather than 4/3. Resolved numerically by constructing the channel and computing its
average gate fidelity from the Choi matrix, rather than reasoning about it.

Qiskit's `depolarizing_error(p, 2)` builds `E(rho) = (1-p) rho + p I/d` with `d = 4`.
Measured average gate infidelity against the identity:

```
       p   avg gate err 1-F    (1-F)/p
 0.00100       0.0007500000   0.750000
 0.01000       0.0075000000   0.750000
 0.10000       0.0750000000   0.750000
 0.50000       0.3750000000   0.750000
 0.93750       0.7031250000   0.750000
```

The ratio is exactly 3/4 at every p, so `e = 3p/4` and `p = 4e/3`. Round-tripping a
target error through the project's formula:

```
  target e     p=4e/3   measured 1-F  rel.err %
    0.0010   0.001333   0.0010000000    +0.0000
    0.0100   0.013333   0.0100000000    +0.0000
    0.0228   0.030400   0.0228000000    -0.0000
    0.0500   0.066667   0.0500000000    +0.0000
```

Exact at every tested rate. The 5/3 alternative overshoots by exactly 25%
(`e=0.0228` -> measured 0.0285). So **the code was already right and nothing was
changed**; only the comment was corrected, which had asserted the relation without
having been checked.

Where a 25% gap could still come from: with `p = 4e/3` the *process* infidelity is
`5e/4`, not `e`. Mixing the average-gate and process conventions is exactly the 4/3-vs-5/3
confusion the fix item describes, and `test_process_infidelity_is_the_other_convention`
now documents it.

Caveat recorded in the source and in KNOWN_ISSUES as a new item: this treats
`hw.err(u, v)` as an **average gate error**, which is what IBM reports for two-qubit
gates, while the ESP metric elsewhere treats the same number as a per-gate **failure
probability**. Those are two different conventions applied to one number. It does not
affect fix item 12, and is logged separately as K-15.

The clamp `min(..., 15/16)` never binds: hardware errors are capped at 0.5, so
`p <= 0.667 < 0.9375`.

**D-12. Verified that pytest's assertions survive `python -O` before relying on them.**
The suite is now run under `-O` as evidence that verification no longer depends on
asserts. That evidence is only meaningful if the *tests'* own asserts still fire under
`-O`. Checked directly: a deliberately failing `assert 1 == 2` test fails under both
`python -m pytest` and `python -O -m pytest`, because pytest rewrites assertions at the
AST level before compilation. The subprocess script inside
`test_legality_check_still_enforced_under_python_O` gets no such rewriting, so its
"am I really under -O?" guard was changed from an `assert` to an explicit raise.
