# Does the lead survive when RZZ is written as CX, RZ, CX?

**Sections 1 to 5 were written and committed on 28 December 2026, before any circuit of the second version was routed.** Everything here is simulation on synthetic calibrations.

## 1. Why this matters

CANDOR's whole lead over SABRE comes from commuting gates ([`INDEPENDENT_TEST_SET.md`](INDEPENDENT_TEST_SET.md), section 11). The rules look at one gate at a time. They see that two RZZ gates commute. Written as CX, RZ, CX, the same
interaction is three gates, and the block is not recognised. Many compiled circuits carry RZZ in that form, so the lead may depend on how the circuit is written.

## 2. The circuits

All 215 circuits of the independent test set, in two versions with the same gates in the same order: RZZ(a, b) as one gate, and as CX(a, b), RZ on b, CX(a, b), which is Qiskit's own definition. Both versions are in `results/decomposed_rzz/circuits.json`
(`scripts/decomposed_set.py`).

| Family | Circuits | With at least one RZZ |
|---|---:|---:|
| QAOA | 60 | 60 |
| Random | 150 | 74 |
| QFT, GHZ (not held out) | 5 | 0 |

- **A circuit without RZZ is the same in both versions.** Its routes must be identical to the ones on record. This is a check of the run.
- **The set is not new.** The independent test set was used once to test the frozen configuration. Here nothing is chosen with it: the configuration is the frozen one, and the question is about the input format.

## 3. What is run

The frozen configuration, on the two calibrations of the test set. Baselines as before: SABRE with 5 trials, t|ket⟩ with lookahead 10. Every route is checked against the original circuit.

| Placement, the same for all routers | Routers |
|---|---|
| Greedy, from the decomposed circuit. **Primary** | CANDOR with commutation on and off, SABRE, t\|ket⟩ |
| Greedy, from the one-gate version | the same |
| SABRE's, from the decomposed circuit | CANDOR with commutation on, SABRE |

The greedy placement counts gates between two qubits, and a decomposed RZZ counts twice. This was computed beforehand, without routing: the placement stays the same on all 120 QAOA pairs and changes on 107 of the 148 random pairs with an RZZ. The second row separates that effect from the routing.

## 4. How it will be read

*Lead* is CANDOR minus SABRE in added SWAPs, from the primary placement, over the 120 QAOA pairs. With RZZ as one gate it is −6.87 [−8.18, −5.60]. *Share kept* is the lead on the decomposed circuits divided by that lead, on the same pairs, resampled together.

| Result | Reading |
|---|---|
| The interval of the lead contains 0 or lies above it, or the share kept is below one half | **The lead collapses.** The paper must say that it depends on RZZ being given as one gate |
| Otherwise | **The lead largely survives.** The mechanism has to be named |

One half is the limit that `INDEPENDENT_TEST_SET.md`, section 5, uses for "shrunk materially". The number and its interval are reported in both cases, and so is a lead that is smaller but still there.

**Only if the lead collapses:** the detection is extended to recognise a CX, RZ, CX block as one commuting interaction, and the comparison is run again. This takes at most two days. It is an option that is off by default, so the frozen configuration does not change.
It is not a new idea: Shi et al. (ASPLOS 2019) detect commuting CNOT-Rz-CNOT blocks before scheduling and mapping, and Itoko et al. (2019, 2020) use gate commutation rules and gate transformation in the mapping.

## 5. What we expect

- **The lead collapses.** What is left of the freedom is on the control side only: two CX gates with the same control still commute, and an RZ between two CX on their target blocks everything there.
- SABRE and t|ket⟩ change little, because they follow program order in both versions.
- With commutation off, CANDOR stays behind SABRE as before.
- Random circuits change little.

---

# Results (added 28 December 2026, after the run)

430 circuit and calibration pairs, 4,300 routes, all checked against the original circuit. The 162 pairs without an RZZ reproduce the routes on record. The raw file was committed before it was read. Data: `results/decomposed_rzz/`. The tables come from `scripts/central_tables.py`.

## 6. Verdict: the lead collapses

**On QAOA the lead over SABRE falls from −6.87 [−8.18, −5.60] to −0.89 [−1.54, −0.17] SWAPs.** By the rule of section 4 it collapses, because less than half is left:

| Lead on QAOA | Share kept |
|---|---:|
| CANDOR - SABRE | 13% [2%, 24%] |
| CANDOR - t\|ket⟩ | 30% [22%, 40%] |

- **CANDOR's advantage over SABRE depends on RZZ being given to it as one gate.** A compiler pipeline that has already written RZZ as CX, RZ, CX removes most of it. This is a material limit of the method as frozen.
- A small lead remains from CANDOR's own placement: its interval does not reach 0. **It holds from that placement only** (section 6.2).
- Over QAOA and random circuits together, the lead of −1.66 [−2.33, −1.00] becomes +0.05 [−0.34, +0.46]: no detectable difference.

### 6.1 All comparisons from CANDOR's placement

Added SWAPs per circuit, mean [95% CI]. Negative favours CANDOR.

| CANDOR's commutation | Against | Circuits | RZZ as one gate | RZZ as CX, RZ, CX |
|---|---|---|---:|---:|
| **On** (frozen) | SABRE | QAOA and random | −1.66 [−2.33, −1.00] | +0.05 [−0.34, +0.46] |
| **On** (frozen) | SABRE | QAOA | −6.87 [−8.18, −5.60] | −0.89 [−1.54, −0.17] |
| **On** (frozen) | SABRE | Random | +0.43 [+0.03, +0.86] | +0.43 [+0.01, +0.89] |
| **On** (frozen) | SABRE | Random with RZZ | +0.98 [+0.21, +1.81] | +0.99 [+0.19, +1.89] |
| **On** (frozen) | t\|ket⟩ | QAOA and random | −3.11 [−3.91, −2.38] | −1.62 [−1.99, −1.27] |
| **On** (frozen) | t\|ket⟩ | QAOA | −8.64 [−10.34, −6.99] | −2.63 [−3.41, −1.93] |
| **On** (frozen) | t\|ket⟩ | Random | −0.90 [−1.33, −0.48] | −1.22 [−1.58, −0.86] |
| **On** (frozen) | t\|ket⟩ | Random with RZZ | −0.77 [−1.57, +0.01] | −1.41 [−2.03, −0.77] |
| Off | SABRE | QAOA and random | +1.15 [+0.72, +1.63] | +1.12 [+0.66, +1.62] |
| Off | SABRE | QAOA | +1.75 [+0.72, +2.88] | +1.83 [+0.76, +3.04] |
| Off | SABRE | Random | +0.91 [+0.49, +1.39] | +0.84 [+0.39, +1.33] |
| Off | SABRE | Random with RZZ | +1.59 [+0.75, +2.47] | +1.44 [+0.59, +2.37] |
| Off | t\|ket⟩ | QAOA and random | −0.30 [−0.70, +0.12] | −0.55 [−0.94, −0.14] |
| Off | t\|ket⟩ | QAOA | −0.03 [−0.93, +0.98] | +0.09 [−0.88, +1.18] |
| Off | t\|ket⟩ | Random | −0.41 [−0.81, +0.01] | −0.81 [−1.16, −0.46] |
| Off | t\|ket⟩ | Random with RZZ | −0.16 [−0.92, +0.64] | −0.97 [−1.57, −0.33] |

### 6.2 By starting placement, against SABRE

| Starting placement | Circuits | RZZ as one gate | RZZ as CX, RZ, CX |
|---|---|---:|---:|
| Both from CANDOR's | QAOA | −6.87 [−8.18, −5.60] | −0.89 [−1.54, −0.17] |
| Both from CANDOR's | Random | +0.43 [+0.03, +0.86] | +0.43 [+0.01, +0.89] |
| Both from SABRE's | QAOA | −2.06 [−2.82, −1.40] | +1.00 [+0.38, +1.69] |
| Both from SABRE's | Random | +0.86 [+0.44, +1.35] | +0.87 [+0.45, +1.37] |
| Each from its own | QAOA | −3.19 [−4.20, −2.29] | +2.79 [+1.76, +3.92] |
| Each from its own | Random | +3.63 [+2.89, +4.46] | +3.90 [+3.10, +4.74] |

**With RZZ decomposed, SABRE adds fewer SWAPs on QAOA from its own placement, and when each router places for itself.** With RZZ as one gate CANDOR led in all three rows.

### 6.3 Where the loss comes from

The same circuits and the same placement, the second version minus the first, added SWAPs:

| Router | QAOA | Random |
|---|---:|---:|
| **CANDOR, frozen** | +6.02 [+4.44, +7.79] | +0.03 [−0.05, +0.13] |
| CANDOR, commutation off | +0.12 [−0.06, +0.38] | −0.01 [−0.02, +0.00] |
| SABRE | +0.04 [+0.00, +0.12] | +0.00 [+0.00, +0.00] |
| t\|ket⟩ | +0.01 [+0.00, +0.03] | −0.01 [−0.12, +0.11] |

- **Only CANDOR with commutation loses.** The other three routers hardly notice how RZZ is written. So the change is in what the commutation rules can see, not in the circuits getting harder.
- **What is left is the control side.** After decomposition two CX gates with the same control still commute. Commutation still saves 2.73 SWAPs on QAOA against 8.62 before. That is little more than what CANDOR needs to catch up with SABRE.
- By graph type the QAOA lead is −2.25 [−3.17, −1.20] on regular graphs, −0.12 [−1.20, +1.08] on random graphs and −0.50 [−1.15, +0.10] on structured ones. Only the first excludes 0.
- **Random circuits:** no change against SABRE. Their placement does change (section 3), which affects all routers alike.

### 6.4 Against the expectation of section 5

The expectation was right in every point. One result was not foreseen: the sign flips from SABRE's placement.

## 7. Block detection, plan (committed before the second run)

The rule asks for it, since the lead collapsed. `merge_zz_blocks` in `candor/circuit.py` replaces CX(a, b), diagonal gates on b, CX(a, b) by one RZZ before the search. The routed circuit contains the block as CX, RZ, CX again.

- **Attribution.** This is block-level commutation detection. Shi et al. [R48] detect commuting CNOT-Rz-CNOT blocks before scheduling and mapping, and Itoko et al. [R2, R3] use commutation rules and gate transformation in the mapping. It is not presented as new.
- **It is off by default** (`route(..., merge_blocks=True)` turns it on). The frozen configuration and all results made with it stay as they are.
- **What is known without routing:** on all 60 QAOA circuits it gives back exactly the dependency graph of the one-gate version (`tests/test_merge_blocks.py`). The gates may be listed in another order, which can change how ties are broken. So the lead should return to about −6.87, and it would be a mistake in the code if it did not.
- **The run:** all 430 pairs, CANDOR with detection, from CANDOR's and SABRE's placement for the decomposed circuit. SABRE and t|ket⟩ are the rows of section 6.
- **It works** if the QAOA lead over SABRE excludes 0 and at least half of the original lead is kept. Random circuits are reported as well.
- **The limit stays:** only this one form is found.

---

## 8. Block detection, results (added 28 December 2026, after the second run)

860 routes, all checked against the original circuit, committed before they were read. **It works by the rule of section 7:** on QAOA circuits with decomposed RZZ the lead over SABRE is −6.88 [−8.21, −5.59] SWAPs again.

| Lead on QAOA | Share kept |
|---|---:|
| blocks found - SABRE | 100% [99%, 102%] |
| blocks found - t\|ket⟩ | 100% [99%, 101%] |

From CANDOR's placement, added SWAPs:

| CANDOR with detection, against | QAOA | Random | Random with RZZ | QAOA and random |
|---|---:|---:|---:|---:|
| SABRE | −6.88 [−8.21, −5.59] | +0.00 [−0.35, +0.38] | +0.19 [−0.46, +0.93] | −1.96 [−2.61, −1.35] |
| t\|ket⟩ | −8.62 [−10.34, −6.97] | −1.65 [−2.06, −1.26] | −2.22 [−2.86, −1.55] | −3.64 [−4.38, −2.96] |
| CANDOR without detection | −5.99 [−7.76, −4.42] | −0.43 [−0.68, −0.22] | −0.80 [−1.27, −0.40] | −2.02 [−2.64, −1.45] |

Against SABRE, by starting placement:

| Starting placement | Circuits | RZZ as CX, RZ, CX, blocks found |
|---|---|---:|
| Both from CANDOR's | QAOA | −6.88 [−8.21, −5.59] |
| Both from CANDOR's | Random | +0.00 [−0.35, +0.38] |
| Both from SABRE's | QAOA | −2.09 [−2.88, −1.42] |
| Both from SABRE's | Random | +0.70 [+0.34, +1.12] |
| Each from its own | QAOA | −3.20 [−4.21, −2.33] |
| Each from its own | Random | +3.47 [+2.78, +4.20] |

- **On QAOA the routes are as good as with RZZ as one gate.** All 66 pairs on which the search finishes have the same number of SWAPs as before, and 115 of all 120. The other five are fallback rows, where the order of the gates decides ties.
- **Random circuits gain a little too,** because many of them contain a CX, RZ, CX block by chance (268 of 300 pairs). From the same placement they are now level with SABRE and no longer a small loss. The set had been used before and this was not the question, so it is an observation and not a claim.
- **With own placements SABRE is still ahead over all circuits:** +1.56 [+0.83, +2.27].

## 9. What follows

1. **The frozen router needs RZZ as one gate.** Every document that quotes the QAOA lead says so.
2. **The limit is in the detection, not in the search.** Block detection removes it for the form CX, RZ, CX. The idea is prior art [R48, R2, R3].
3. **Not covered:** the same interaction written with H and CZ or with a native gate set, and larger commuting blocks. None of this was measured.
4. **The option stays off.** Turning it on by default would change the frozen configuration. That is the owner's decision. *(The owner turned it on later the same day: section 10.)*

---

## 10. Block detection becomes the default: what is still missing (added 28 December 2026, committed before these runs)

**Decided by the owner on 28 December 2026** ([`DECISIONS.md`](DECISIONS.md) D-95). `route()` now finds CX, RZ, CX blocks. `merge_blocks=False` gives the earlier behaviour, called *gate-level detection* from here on. All results before this section were made with it, unless they say "blocks found".

**The order of events, stated plainly.** Block detection was written *after* the test of section 6 had shown the limit, and it was then measured on the same circuits that had shown it. So section 8 is not an independent test. The last part below is a small one.

**What can be reused, and what cannot.** The change can only matter for a circuit that contains a block:

| Circuits, with RZZ as one gate | With at least one block | Consequence |
|---|---:|---|
| QAOA | 0 of 60 | Every earlier QAOA result holds. The spot check tests this |
| Random | 128 of 150 | They contain CX, RZ, CX by chance. **Earlier results on random circuits do not carry over by themselves** |
| QFT | 3 of 3 | A controlled phase is written as this block. **Earlier results do not carry over** |
| GHZ | 0 of 2 | Earlier results hold |

A circuit without RZZ is the same circuit in both versions, so section 8 already holds its routes with block detection. That covers QFT, GHZ and 76 random circuits. Only the 74 random circuits with an RZZ are missing with RZZ as one gate.

**What is run** (`scripts/block_default.py`):

1. **Spot check.** The new default on the 120 QAOA pairs with RZZ as one gate. *It confirms the reuse* if every pair gives the route on record. If not, the work stops.
2. **The 148 missing random pairs,** from CANDOR's and from SABRE's placement.
3. **Equal time.** On the decomposed QAOA and random circuits SABRE and t|ket⟩ get, on each pair, the time CANDOR just took, with the time to find the blocks. The rule and the code are those of `FAIRNESS_EXPERIMENTS.md`, section 11, with one setting instead of the whole grid and one timing pass instead of three.
4. **A fresh slice.** 20 QAOA circuits, 40 pairs, on graphs that are not isomorphic to any of the 738 graphs used or listed in the project so far (`results/block_default/slice_seed_list.csv`), on two new calibration samples. It is run once. *The recovery holds* if the lead over SABRE on the decomposed circuits excludes 0 and the lower end of the share kept is at least 90%.

**Not run again:** everything else. The results on development circuits, the commutation ablation, the ESP check, the real calibrations and the equal-time and equal-candidate results with RZZ as one gate were made with gate-level detection and are labelled so.

**What we expect.** The spot check matches exactly. Random circuits gain a little, as in section 8. The slice recovers the lead, because on QAOA the detection gives back the same dependency graph.

**The timing run is repeated (28 December 2026, 23:39, written before any comparison from it was read).** The machine slowed the first run down. On QAOA the search does the same work as with RZZ as one gate, so its time can be compared with the three quiet passes on record: the median pair took 1.44 times as long, one pair in twenty more than
11 times. A slowdown that hits only CANDOR's search gives the other routers too much time. The repeat runs with high priority and nothing else is started beside it. **The repeat is the result.** The first run stays on file as `results/block_default/equal_time_first_run.csv` and is reported next to it.

---

## 11. Results with block detection as the default (28 December 2026)

SIMULATION, synthetic calibrations. All 1,496 new routes passed `check_physical_circuit` and `check_unitary_transpiled`. Raw rows: `results/block_default/`, each file committed before it was evaluated. The files also hold the predicted success (ESP), which is too optimistic but ranks routes well ([`ESP_VALIDATION.md`](ESP_VALIDATION.md)).

### 11.1 Spot check: passed

All 120 QAOA pairs with RZZ as one gate give the route on record: the same SWAPs, ESP, depth, placement and number of expanded states. The lead is therefore −6.87 [−8.18, −5.60] as before, and the earlier QAOA results hold for the new default.

### 11.2 The central table

Added SWAPs per circuit from CANDOR's placement. Negative favours CANDOR. The first three rows were on file before section 10:

| Circuits | Detection | QAOA, against SABRE | Random | QAOA and random | QAOA, against t\|ket⟩ |
|---|---|---:|---:|---:|---:|
| RZZ as one gate | Gate-level | −6.87 [−8.18, −5.60] | +0.43 [+0.03, +0.86] | −1.66 [−2.33, −1.00] | −8.64 [−10.34, −6.99] |
| RZZ as CX, RZ, CX | Gate-level | −0.89 [−1.54, −0.17] | +0.43 [+0.01, +0.89] | +0.05 [−0.34, +0.46] | −2.63 [−3.41, −1.93] |
| RZZ as CX, RZ, CX | **Blocks** (default) | −6.88 [−8.21, −5.59] | +0.00 [−0.35, +0.38] | −1.96 [−2.61, −1.35] | −8.62 [−10.34, −6.97] |

The other placements are the last table of section 8. From SABRE's placement and from own placements the QAOA lead holds as well (−2.09 [−2.88, −1.42] and −3.20 [−4.21, −2.33]). Random circuits lose in both.

### 11.3 The default on circuits with RZZ as one gate

| RZZ as one gate, block detection on | QAOA | Random | Random, 10 qubits | QAOA and random |
|---|---:|---:|---:|---:|
| Both from CANDOR's placement, against SABRE | −6.87 [−8.18, −5.60] | +0.04 [−0.32, +0.45] | +1.62 [+0.42, +2.93] | −1.93 [−2.58, −1.29] |
| Both from SABRE's | −2.06 [−2.82, −1.40] | +0.70 [+0.34, +1.12] | +2.28 [+0.98, +3.78] | −0.09 [−0.48, +0.30] |
| Each from its own | −3.19 [−4.20, −2.29] | +3.25 [+2.58, +4.02] | +5.98 [+3.52, +8.45] | +1.41 [+0.66, +2.12] |
| Both from CANDOR's, against t\|ket⟩ | −8.64 [−10.34, −6.99] | −1.28 [−1.75, −0.84] | −0.87 [−2.12, +0.37] | −3.39 [−4.17, −2.67] |

- **Random circuits improve** by 0.38 SWAPs [0.18, 0.62], because 128 of 150 contain a CX, RZ, CX block by chance. The loss of +0.43 to SABRE becomes +0.04 [−0.32, +0.45], which is no detectable difference. **With 10 qubits it stays a loss.**
- **QFT-9 and QFT-10 improve and still lose:** from +4.50 to +0.50 and from +15.00 to +9.50. QFT-8 leads by 9.00. From SABRE's placement QFT-10 loses by 45.50. There are two pairs per size and no independent test, so these are examples and not averages.
- **Searches that hit the budget:** 183 of 420, against 185 with gate-level detection. On the decomposed circuits 189 of 420.

### 11.4 Equal time

On the decomposed circuits SABRE and t|ket⟩ get, on each pair, the time CANDOR took. CANDOR's time includes finding the blocks:

| CANDOR against | QAOA | Random | QAOA and random |
|---|---:|---:|---:|
| SABRE, same time per pair | −6.28 [−7.44, −5.17] | +0.24 [−0.14, +0.65] | −1.62 [−2.26, −1.02] |
| t\|ket⟩, same time per pair | −8.32 [−10.01, −6.72] | −1.13 [−1.46, −0.80] | −3.19 [−3.90, −2.52] |

- **The QAOA lead stays,** at 6.28 SWAPs instead of 6.88. Random circuits show no detectable difference to SABRE, and with 10 qubits a loss of 2.08 [0.77, 3.38].
- **Time used:** SABRE took a median of 1.04 times its allowance and t|ket⟩ 0.84 times. t|ket⟩ has no setting that uses more time gradually.
- **The repeat was not quieter.** The median QAOA pair took 1.55 times the earlier quiet time, against 1.44 in the first run. So high priority did not cure the slowdown, and its cause is not known.
- **It does not matter for the result.** The allowance differs between the two runs on all 420 pairs, and SABRE got a different number of trials on 327. The SWAP count of every route is the same in both. SABRE has reached what it can reach in this time. On QAOA it got a median of 212,000 trials, about as many as in the earlier equal-time run (199,000).

### 11.5 The fresh slice

| 20 new QAOA graphs, 40 pairs, CANDOR minus SABRE | RZZ as one gate | RZZ as CX, RZ, CX |
|---|---:|---:|
| Block detection (default) | −10.25 [−12.18, −8.30] | −10.28 [−12.22, −8.30] |
| Gate-level detection | −10.25 [−12.18, −8.30] | −0.80 [−1.73, +0.25] |

- **The recovery holds** by the rule of section 10: the lead excludes 0, and 100% [100%, 101%] of it is kept. 39 of the 40 pairs need the same number of SWAPs as with RZZ as one gate.
- **Gate-level detection keeps 8% [−2%, 18%]** on these graphs, so the limit is real on new circuits too.
- The lead is larger than on the test set. These circuits have more RZZ gates, 20.3 on average against 16.2.
- **What this does not show:** 20 QAOA graphs on two calibration samples of one synthetic device. Random circuits were not repeated.

### 11.6 What it means

1. The dependence on how the circuit is written (section 9) is gone for the CX, RZ, CX form. It remains for every other form.
2. The order stays as disclosed in section 10: the test came first, block detection second. The slice is the only independent check.

---

## 12. Routing time of the frozen configuration (added 29 December 2026, committed before the run)

**Why.** The factor of 243 against SABRE was measured with gate-level detection. The frozen configuration also looks for blocks, so the factor may be out of date.

**What is run** (`scripts/frozen_timing.py`):

- The 420 QAOA and random pairs of the independent test set, once with RZZ as one gate and once as CX, RZ, CX. The first is the direct successor of the old number.
- CANDOR in the frozen configuration, SABRE at 5 trials, t|ket⟩ at lookahead 10. All from CANDOR's placement, one thread, one process, in changing order. CANDOR's time includes finding the blocks. As before, the time to choose the placement is not included for any router.
- **Repeat rule, unchanged:** three passes, the median of the three for each pair, then the median over pairs. The factor is the ratio of the two medians.
- **Quiet machine, rule of D-88, unchanged:** a pass is thrown away if more than 5% of the checks find less than 80% of a core. Every pass, kept or not, is listed in `results/frozen_timing/passes.csv`. At most eight tries.
- **Spread:** a 95% bootstrap interval over circuits, the lowest and highest single pass, and the 5% to 95% range over pairs.

**The equal-time runs of section 11.4 did not use this check. That was an omission.** Both ran on a slow machine. The same passes answer whether the budget was wrong: they give CANDOR's time on a quiet machine, and the time of 1,000 SABRE trials gives the price of one trial. From both follows how many trials SABRE should have got on each pair, against how many it did get.

**What we expect.** The factor changes little, because finding the blocks is a single walk over the gates. On random circuits it may fall, because a block search has fewer gates to order.

**Addition, 30 December 2026, committed before the next pass and before any time was kept or read.** Three tries with RZZ as one gate were thrown away: 41 of 394 checks slow (the computer slept during that pass), 19 of 253, and 242 of 375. The third one ran while the processor was only about 15% busy.

- **Cause.** Windows had parked 14 of the 18 logical processors and put a process without a window on the rest, next to a virus scanner. In a test of 20 seconds each, repeated once, 37 of 80 checks were slow for an ordinary process. For a process that asks Windows for high priority and no throttling, 0 of 80 were slow.
- **Change.** The timing process and the watcher now make this request, for themselves only. It is the same function as in the repeated equal-time run (`scripts/block_default.py`). All routers run in the same process, so it applies to all of them alike. No setting of the computer is changed.
- **Not changed:** the rule for throwing a pass away, three kept passes, and at most eight tries. The three tries above count. Two passes that were stopped by hand to free the computer have no result and do not count.

---

## 13. Results: routing time of the frozen configuration (30 December 2026)

Raw rows, committed before they were evaluated: `results/frozen_timing/times.csv`. Every try, kept or not: `passes.csv`. One thread, one computer (Intel Core Ultra 5 125H, Windows 11).

| Version | Tries | Thrown away | Kept | Slow checks in the kept passes |
|---|---:|---:|---:|---:|
| RZZ as one gate | 6 | 3 | 3 | 2 of 656 |
| RZZ as CX, RZ, CX | 3 | 0 | 3 | 0 of 674 |

### 13.1 The factor

| RZZ written as | Circuits | CANDOR, median | SABRE, 5 trials, median | CANDOR / SABRE | Lowest and highest pass | t\|ket⟩, median | CANDOR / t\|ket⟩ |
|---|---|---:|---:|---:|---:|---:|---:|
| one gate | QAOA and random | 0.35 s | 2.0 ms | 180 [49, 582] | 178 to 187 | 6 ms | 58 [16, 181] |
| one gate | QAOA | 0.45 s | 1.7 ms | 266 [22, 1,364] | 214 to 263 | 6 ms | 70 [6, 347] |
| one gate | Random | 0.34 s | 2.1 ms | 159 [42, 573] | 160 to 176 | 6 ms | 57 [15, 196] |
| CX, RZ, CX | QAOA and random | 0.53 s | 2.1 ms | 251 [80, 594] | 232 to 255 | 6 ms | 82 [26, 188] |
| CX, RZ, CX | QAOA | 0.47 s | 1.9 ms | 248 [20, 1,201] | 224 to 254 | 7 ms | 68 [6, 317] |
| CX, RZ, CX | Random | 0.54 s | 2.2 ms | 250 [75, 577] | 240 to 256 | 6 ms | 86 [27, 195] |

*Median over pairs of the median of three passes. Intervals: 95% bootstrap over circuits. The single passes are for the ratio to SABRE.*

- **The new factor is 180 [49, 582] with RZZ as one gate,** the direct successor of the old number, **and 251 [80, 594] with RZZ as CX, RZ, CX.**
- **The change from 243 cannot be told from chance.** The old factor never had an interval. With the same method it is 243 [48, 687], so all three overlap widely.
- **Block detection does cost time on easy circuits.** *Comparison added after seeing the factors, not planned* (`against_earlier.csv`): pair by pair, CANDOR takes 1.04 times as long as with gate-level detection (median) with RZZ as one gate, and 1.06 times with RZZ as CX, RZ, CX. On 92 and 114 of the 420 pairs it takes more than twice as long, and on 10 and 11 less than half. Most of the slower pairs are very fast ones: finding the blocks takes about 0.9 ms, and their whole route took about 0.1 ms before. On 6 and 26 of them the time is now above 10 ms, so there the search itself became longer. The two measurements were made on different days.
- **The passes agree, the circuits do not.** From pass to pass the factor changes by a few percent. From pair to pair it goes from 0.32 (5% of the pairs are below) to 1,499 (5% are above) with RZZ as one gate. The times fall into two groups: a search that finishes early takes milliseconds, and one that uses up its budget takes more than a second. The median lies between the groups, and small changes in the choice of circuits move it far. This is why the interval is wide.
- **The ratio of the mean times is larger:** 466 with RZZ as one gate and 383 with RZZ as CX, RZ, CX. The mean follows the slow searches.
- **CANDOR is Python and SABRE is compiled.** How much of the factor that explains was not measured. It is no excuse: whoever runs CANDOR today waits that long.
- **What we expected** (section 12) was a small change, and for random circuits perhaps a lower factor. The single number for random circuits is lower with RZZ as one gate (159 against 225) and not with RZZ as CX, RZ, CX (250), and the intervals are far too wide to call either a change.

### 13.2 Was the equal-time budget of section 11.4 wrong?

Those two runs did not use the check for a quiet machine. Now CANDOR's time on a quiet machine is known (`budget.csv`):

| | First run | Repeat (the result) |
|---|---:|---:|
| Time given to SABRE, as a multiple of CANDOR's quiet time: median | 1.37 | 1.29 |
| The same, 5% to 95% of the pairs | 0.88 to 2.77 | 0.93 to 2.99 |
| Pairs that were given less than 90% of the quiet time | 24 | 20 |

- **Yes, the budget was distorted, mostly in favour of the other routers.** The typical pair gave them about 30% too much.
- **On 35 pairs of the repeat it was the other way round:** SABRE got less than CANDOR's quiet time, in the worst case 28% of it. *Check added after seeing this, not planned:* SABRE ran again on these 35 pairs with the full quiet time (`more_time.csv`). **The number of SWAPs is the same on all 35.** So the shorter time did not cost SABRE anything.
- **The trial count looks low on 92 pairs and is not.** There SABRE ran fewer than half of the trials that the quiet budget would hold. On 86 of them CANDOR needs only about a millisecond, and SABRE's fixed start of 100 trials already takes longer than its allowance: the median pair of the 92 used 2.0 times what it was given.
- **What is left open:** the same check was not made for t|ket⟩, and the cause of the slowdown in those two runs is not known. The parking of processor cores found in section 12 does not explain the repeat, which already asked for full speed.
- **The result of section 11.4 stands.**

## 14. SABRE at Qiskit's default of 20 trials (added 31 December 2026, committed before the run)

**Why.** The main comparison and hardware experiment 2 ran SABRE with 5 trials. A reader will ask whether that handicaps the baseline.

**What Qiskit documents.** The pinned version is 2.6.1 (`requirements.lock.txt`). `transpile()` without a level uses optimisation level 2 (`qiskit/compiler/transpiler.py`, the line `config.get("transpile_optimization_level", 2)`). Level 2 routes with 20 trials and the `decay` heuristic (`qiskit/transpiler/preset_passmanagers/builtin_plugins.py`, class `SabreSwapPassManager`, `_get_trial_count(20)`).
Levels 0 and 1 use 5. The bare pass `SabreSwap` without a number uses one trial per processor core, so it has no fixed default. **The default of the compiler is 20.**

**What is run** (`scripts/sabre_trials.py`, simulation). SABRE at 5, 20 and 100 trials, seed 42, `decay`. CANDOR is the frozen router with block detection. Both start from one placement, and each RZZ is written as CX, RZ, CX.

- **SWAPs and ESP** on the 420 QAOA and random pairs of the decomposed test set, on its two synthetic calibrations. The grid on record has only 5 trials for this version of the circuits.
- **Hellinger fidelity** under the noise model of [`HARDWARE_PREREG_V4.md`](HARDWARE_PREREG_V4.md), section 3, with the calibration of `ibm_fez` of 31 December 2026: on the same 60 QAOA and 150 random circuits, and on the 54 circuits of experiment 2 in the placement they ran in, with the CANDOR circuits that were executed. The synthetic devices have no readout errors or decoherence times, so Hellinger fidelity is not predicted there.

**The decision, fixed now** (rule of the owner, 31 December 2026): experiment 2 is repeated on hardware with 20 trials only if the predicted Hellinger difference at 20 trials is above 0 with its whole interval. It has to hold twice, on the QAOA circuits of the test set and on the 54 circuits. The random circuits and the pooled set are reported and do not decide, because experiment 2 has
only QAOA circuits in its main comparison, and CANDOR never claimed a lead on random circuits.

### Results (31 December 2026, SIMULATION)

CANDOR minus SABRE from the same placement (`results/sabre_trials/summary.json`):

| Circuits | Trials | SWAPs | Predicted Hellinger fidelity |
|---|---:|---:|---:|
| Test set, QAOA | 5 | −6.88 [−8.21, −5.59] | +0.0082 [+0.0063, +0.0101] |
| | **20** | **−6.50 [−7.71, −5.33]** | **+0.0074 [+0.0056, +0.0091]** |
| | 100 | −6.36 [−7.56, −5.19] | +0.0063 [+0.0046, +0.0081] |
| Test set, random | 5 | +0.00 [−0.35, +0.38] | −0.0030 [−0.0062, +0.0003] |
| | **20** | **+0.17 [−0.20, +0.57]** | **−0.0042 [−0.0075, −0.0009]** |
| | 100 | +0.22 [−0.15, +0.63] | −0.0046 [−0.0080, −0.0013] |
| Test set, both | 5 | −1.96 [−2.61, −1.35] | +0.0002 [−0.0023, +0.0027] |
| | **20** | **−1.73 [−2.38, −1.12]** | **−0.0009 [−0.0036, +0.0015]** |
| | 100 | −1.66 [−2.30, −1.05] | −0.0015 [−0.0042, +0.0010] |
| The 54 circuits of experiment 2 | 5 | −9.09 | +0.0117 [+0.0078, +0.0155] |
| | **20** | **−8.56** | **+0.0105 [+0.0072, +0.0137]** |
| | 100 | −8.31 | +0.0104 [+0.0071, +0.0136] |

SWAPs of the test set: two synthetic calibrations, 120 QAOA and 300 random pairs. Hellinger fidelity: calibration of `ibm_fez` of 31 December, 60 QAOA and 150 random circuits.

- **The lead on QAOA circuits does not come from the 5 trials.** It gets a little smaller with 20 and with 100 trials, and stays clear of 0.
- **Decision by the rule above: repeat experiment 2 on hardware with 20 trials.** Both deciding intervals are above 0.
- **Against the project:** on random circuits CANDOR is predicted to score LOWER than SABRE at 20 trials, with the whole interval below 0. At 5 trials the interval still held 0. Over both families together no difference is predicted at any number of trials. The pooled number does not decide, as fixed before the run, but it shows that the claim is for QAOA circuits only.
