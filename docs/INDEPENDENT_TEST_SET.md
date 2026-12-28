# A test set that is independent of the development set

**Sections 1 to 6 were written and committed on 27 December 2026, before any circuit of this set was routed.** Results are added
below them. Everything here is simulation on synthetic calibrations.

## 1. Why the first test set is not enough

The configuration was chosen on the development set (212 circuits) and then run once on a "fresh" set of 26 December
([`FAIRNESS_EXPERIMENTS.md`](FAIRNESS_EXPERIMENTS.md)). That set took new seeds but the same generator. There are only 6 cubic graphs on 8 vertices and
21 on 10, so new seeds mostly gave old graphs:

| First test set, compared with development | Circuits | Duplicates |
|---|---:|---:|
| QAOA, same graph after renaming the vertices | 60 | **53** |
| QFT, same circuit | 2 | **2** |
| Random, same two-qubit gates in the same order after renaming the qubits | 150 | 7 (2 of them have no two-qubit gate) |

The whole lead over SABRE comes from QAOA. The selection-bias estimate of −0.02 SWAPs therefore did not test the family that
matters. The QAOA and QFT rows were stated with that estimate. The 7 random circuits are new here.

## 2. The new set

**210 held-out circuits: 60 QAOA and 150 random,** the numbers of the development set, on two new calibration samples (seeds 4 and 5).
Files: `scripts/independent_set.py`, `results/independent_set/seed_list.csv`.

| Family | Circuits | Content |
|---|---:|---|
| QAOA, regular graphs | 20 | degree 3 (4 graphs), 4 (12) and 5 (4) |
| QAOA, random graphs (Erdős–Rényi) | 30 | edge probability 0.25, 0.5 and 0.75, ten each, connected only |
| QAOA, structured graphs | 10 | 3 cycles, 2 ladders, 4 barbells, one 3×3 grid |
| Random | 150 | the development generator with new seeds, 30 per width from 6 to 10 |

- QAOA uses 7, 8, 9 and 10 qubits. Development used 8 and 10. The exact check of every route stops at 10 qubits, so wider circuits are left out.
- The edge density goes from 0.20 to 0.81. In development it was 0.33 or 0.43.
- Vertex numbers and edge order are shuffled, so no numbering follows the structure of the graph.
- The angles and the single QAOA layer are those of development.

**QFT and GHZ cannot be held out.** They have no random seed: QFT-5 is always the same circuit. So there is no independent test of these families,
and none is claimed. They are run next to the held-out set, reported separately, and labelled "deterministic family, no independent test".

| Family | New widths, run here | Widths used before |
|---|---|---|
| QFT | 8, 9, 10 | 5 and 6 (development), 7 (optimality check) |
| GHZ | 9, 10 | 8 (benchmark suite), 5, 6 and 7 (optimality check). Not in the development set |

No width is reused. A new width is still the same family that was known when the configuration was chosen, so it does not
count as a held-out test. **The selection-bias check covers QAOA and random circuits only.** The lead over SABRE comes from QAOA, whose graphs can really be
varied, so the claim that matters can be tested.

## 3. The independence check

Every candidate is compared with **every circuit the project has routed before**: development, first test set, benchmark suite, scaling sweep and
optimality check. A match is removed and the next seed is tried.

- **QAOA:** exact graph isomorphism. **Random and QFT:** isomorphism of the two-qubit gate dependency graph, ignoring gate names, angles and one-qubit
  gates. This also catches copies with renamed qubits or changed one-qubit gates.
- The same test finds the 53, 2 and 7 duplicates of section 1, so it does detect them.

| Removed candidates (`removed.csv`) | QAOA | Random |
|---|---:|---:|
| Duplicate of a development circuit | 1,028 | 12 (4 without a two-qubit gate) |
| Duplicate of a circuit of the first test set | 211 | 1 |
| Duplicate inside this set | 68 | 0 |
| Graph not connected | 44 | - |

Most of the 1,028 come from the search for unused cubic graphs. Only 5 of the 27 were never used, and the 4 connected ones are in the set.
**Duplicates left: 0 of 210,** and 0 among the 5 deterministic circuits (`overlap.csv`). `python scripts/independent_set.py --check` repeats every comparison.

## 4. What is run

The frozen configuration v0.2, unchanged, and the experiments of `FAIRNESS_EXPERIMENTS.md` with the same code, baselines, checks and statistics:
same placement, equal candidates, equal time, both placements for both routers, placement scored with and without error rates, and β = 10 against 0.

**The set is used once.** The runner refuses to start if results exist, or if this file, the seed list or the router differ from the commit. The result
is reported whatever it is. No other test set will be generated.

## 5. How it will be read

1. **The headline is replaced** by CANDOR minus SABRE on this set (same placement, SABRE at 5 trials, all 420 QAOA and random pairs). QFT and GHZ are not in it. The first test set stays in the
   documents as what it is.
2. **The gap** is this set minus development, for QAOA, for random circuits and for both together, with both sets resampled independently.
   Development is counted without its QFT rows. The QAOA gap is the number that matters.
3. **QAOA rule.** The advantage *survives* if the 95% interval of the mean is below 0. It has *shrunk materially* if the interval of the gap is entirely
   above 0, or if the mean is less than half of the development value (−5.11). Both answers are reported.
4. **The gap mixes two things:** the effect of choosing on the development graphs, and the effect of other kinds of graph. The 4 cubic graphs are the
   only ones of the development kind. They are shown separately, and pooled with the 7 circuits of the first test set whose graphs were not in
   development. That is a small sample and cannot settle the point alone.
5. SWAP counts grow with circuit size, so the saving is also given relative to SABRE's total for each family and each kind of graph. This is a description only.

## 6. What we expect

- QAOA stays ahead of SABRE, because SABRE does not use commuting gates. The absolute lead is larger on dense graphs and small on cycles.
- The search finishes less often than in development, because dense graphs give it more to do.
- Random circuits stay level, and 10-qubit random circuits stay a loss.
- From SABRE's placement there is no detectable difference, and with own placements CANDOR stays behind.

## 7. Added on 27 December 2026: what commutation-awareness contributes

**Written after the run of section 4 had started, before any of its results was read, and before commutation was switched off on this set.**

**What exists already.** Week 3 switched commutation off on the small benchmark set (report, section 3.4): 53 pairs where both searches finished, 8.4% and
9.4% fewer SWAPs on average. It did not cover searches that do not finish, depth or predicted success, and it used development circuits.

**What is compared.** The frozen configuration with the commutation-relaxed gate order (`A*-noise+comm`), minus the same configuration with strict
program order (`A*-noise`). The placement counts interactions and ignores their order, so both start from the same qubits. All other settings are
equal. Run on this set and, with the same code, on the development set.

**What is reported,** for QAOA, random and both, and for pairs where the frozen search finished or did not: SWAPs, depth and ESP with 95% intervals and
win/tie/loss, the number of finished searches, and the states expanded. Also CANDOR *without* commutation against SABRE, which shows how much of the
lead over SABRE is commutation. QFT and GHZ are shown separately, as in section 2.

**How it is read.** Commutation contributes if the interval of the SWAP difference over the 420 held-out pairs is below 0. If it contains 0, the contribution is
not measurable, the report says that the description "commutation-aware" should be adjusted, and the owner decides. The name does not change.

**Known limit.** The rules look at one gate at a time (report, section 4.4). An RZZ interaction is recognised when it is written as one gate, as in these QAOA circuits.
The same interaction written as CX, RZ, CX is not recognised as a block. The result holds for the first form only.

**What we expect.** A clear gain on QAOA, whose two-qubit gates all commute. A small gain or none on random circuits.

---

# Results (added 27 December 2026, after the run)

The set was run once. The raw results were committed (`fdc6707`, `9424cd6`) before they were read. All 11,610 routes passed their checks. Every table is also in
[`INDEPENDENT_TABLES.md`](INDEPENDENT_TABLES.md). All of this is simulation on synthetic calibrations. The same comparison on real calibrations is in [`REAL_CALIBRATION.md`](REAL_CALIBRATION.md).

## 8. Did the QAOA advantage survive?

**Yes, and it did not shrink.** By the rules of section 5:

| Rule | Value | Answer |
|---|---|---|
| Survives: interval of the QAOA mean below 0 | −6.87 [−8.18, −5.60] | **yes** |
| Shrunk materially: interval of the gap entirely above 0 | −1.76 [−3.19, −0.24] | **no** |
| Shrunk materially: mean less than half of the development value | −6.87 against −5.11 | **no** |

- **The gap goes the other way.** The lead is larger here than in development. That is not evidence that the router got better: these graphs are denser on average, and denser graphs need more SWAPs. In relative terms the saving
  is −42.1% here and −36.3% in development.
- **On graphs of the development kind there is no sign of selection bias either.** All development graphs are cubic. The 10 cubic graphs that development did not contain give −5.95 [−7.65, −4.45] over 22 pairs, against
  −5.11 in development. That is a small sample.
- **CANDOR leads on every kind of graph** except the ladders, where the interval reaches 0 on 4 pairs.

| QAOA graphs | Pairs | CANDOR minus SABRE | W / T / L | Total SWAPs, CANDOR / SABRE |
|---|---:|---:|:---:|---:|
| **regular graphs** | 40 | −8.32 [−9.75, −6.90] | 40 / 0 / 0 | 494 / 827 (−40.3%) |
| **random graphs** | 60 | −7.32 [−9.45, −5.22] | 56 / 4 / 0 | 536 / 975 (−45.0%) |
| **structured graphs** | 20 | −2.60 [−3.40, −1.75] | 16 / 4 / 0 | 105 / 157 (−33.1%) |
| 3-regular | 8 | −5.75 [−8.00, −3.75] | 8 / 0 / 0 | 100 / 146 (−31.5%) |
| 4-regular | 24 | −8.71 [−10.12, −7.33] | 24 / 0 / 0 | 275 / 484 (−43.2%) |
| 5-regular | 8 | −9.75 [−13.50, −4.75] | 8 / 0 / 0 | 119 / 197 (−39.6%) |
| random p=0.25 | 20 | −1.80 [−2.65, −0.95] | 16 / 4 / 0 | 54 / 90 (−40.0%) |
| random p=0.5 | 20 | −7.55 [−10.25, −4.90] | 20 / 0 / 0 | 173 / 324 (−46.6%) |
| random p=0.75 | 20 | −12.60 [−15.60, −9.55] | 20 / 0 / 0 | 309 / 561 (−44.9%) |
| cycle | 6 | −2.17 [−2.50, −2.00] | 4 / 2 / 0 | 24 / 37 (−35.1%) |
| ladder | 4 | −1.00 [−2.00, +0.00] | 2 / 2 / 0 | 24 / 28 (−14.3%) |
| barbell | 8 | −3.25 [−4.25, −2.12] | 8 / 0 / 0 | 42 / 68 (−38.2%) |
| 3x3 grid | 2 | −4.50 | 2 / 0 / 0 | 15 / 24 (−37.5%) |

| Cubic graphs that were not in development | Pairs | Distinct graphs | CANDOR minus SABRE |
|---|---:|---:|---:|
| Both test sets | 22 | 10 | −5.95 [−7.65, −4.45] |
| Independent test set | 8 | 4 | −5.75 [−8.00, −3.75] |
| First test set | 14 | 6 | −6.07 [−8.58, −4.00] |

**The gap per family.** The check covers QAOA and random circuits only.

| Baseline | Rows | Development | Independent | Gap, independent minus development |
|---|---|---:|---:|---:|
| SABRE | All pairs | −1.30 | −1.66 | −0.36 [−1.48, +0.66] |
| SABRE | Search finished | −1.69 | −1.40 | +0.28 [−0.67, +1.19] |
| SABRE | Fallback | −0.72 | −1.98 | −1.26 [−3.29, +0.68] |
| SABRE | QAOA | −5.11 | −6.87 | −1.76 [−3.19, −0.24] |
| SABRE | Random | +0.26 | +0.43 | +0.17 [−0.42, +0.79] |
| SABRE | Random, 10 qubits | +2.58 | +2.75 | +0.17 [−1.90, +2.28] |
| t\|ket⟩ | All pairs | −2.45 | −3.11 | −0.66 [−1.77, +0.37] |
| t\|ket⟩ | Search finished | −2.02 | −1.91 | +0.10 [−1.01, +1.15] |
| t\|ket⟩ | Fallback | −3.10 | −4.63 | −1.54 [−3.39, +0.29] |
| t\|ket⟩ | QAOA | −6.02 | −8.64 | −2.62 [−4.45, −0.76] |
| t\|ket⟩ | Random | −0.99 | −0.90 | +0.09 [−0.48, +0.66] |
| t\|ket⟩ | Random, 10 qubits | −0.50 | +0.27 | +0.77 [−0.93, +2.33] |

## 9. The headline and its conditions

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

| CANDOR's placement for all | Pairs | vs SABRE: W / T / L | mean [95% CI] | vs t\|ket⟩: W / T / L | mean [95% CI] |
|---|:---:|:---:|:---:|:---:|:---:|
| All pairs | 420 | 199 / 145 / 76 | −1.66 [−2.33, −1.00] | 244 / 128 / 48 | −3.11 [−3.91, −2.38] |
| Search finished | 235 | 107 / 125 / 3 | −1.40 [−1.80, −1.04] | 117 / 116 / 2 | −1.91 [−2.41, −1.44] |
| Fallback | 185 | 92 / 20 / 73 | −1.98 [−3.40, −0.57] | 127 / 12 / 46 | −4.63 [−6.20, −3.21] |
| QAOA | 120 | 112 / 8 / 0 | −6.87 [−8.18, −5.60] | 112 / 8 / 0 | −8.64 [−10.34, −6.99] |
| Random | 300 | 87 / 137 / 76 | +0.43 [+0.03, +0.86] | 132 / 120 / 48 | −0.90 [−1.33, −0.48] |
| Random, 10 qubits | 60 | 9 / 21 / 30 | +2.75 [+1.38, +4.15] | 21 / 17 / 22 | +0.27 [−0.92, +1.43] |

What changed against the first test set:

- **Random circuits are now a small, detectable loss** (+0.43 [+0.03, +0.86]). Before, the interval contained 0. We expected them to stay level, so this expectation was wrong.
- **At 5 candidates each the lead is now resolved** (−0.90 [−1.62, −0.18]). Before, it was not.
- **The search finished on 235 of 420 pairs.** The other 185 routes come from the fallback and have no A\* guarantee.

## 10. The starting placement decides who is ahead, and so does the family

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

- **Over all circuits,** the lead exists from CANDOR's placement, disappears from SABRE's, and turns into a loss when each router uses its own.
- **"Disappears" is an average of two opposite results.** From SABRE's placement CANDOR still leads on QAOA (−2.06 [−2.82, −1.40]) and trails on random circuits (+0.86 [+0.44, +1.35]). In a mix of 120 and 300 pairs they cancel. The same holds on the first test set
  and on the development set. So the sentence "from a strong placement the routing method makes no difference" is not supported, and neither is "CANDOR's lead appears only from its own placement".
- **What is supported:** the QAOA lead shrinks from −6.87 to −2.06 when the placement is SABRE's, because better routing repairs a part of what the placement costs. Over all circuits the placement changes the difference
  between the routers by +1.69 [+1.25, +2.14] SWAPs.
- **How much weaker is CANDOR's placement?** SABRE's placement minus CANDOR's is −1.65 [−2.19, −1.13] SWAPs with CANDOR's routing and −3.34 [−3.79, −2.89] with SABRE's routing. **For QAOA with CANDOR's routing it is the other way round:** +1.13 [+0.65, +1.61], so there CANDOR's own
  placement is the better one.
- **In predicted success, SABRE's placement is worse,** because it does not look at error rates: −0.0611 [−0.0869, −0.0354] with CANDOR's routing.

## 11. What commutation contributes

| Set | Rows | Pairs | SWAPs, mean | SWAPs W / T / L | Total SWAPs on / off | Depth, mean | ESP, mean | Finished on / off | States expanded, median difference |
|---|---|---:|---:|:---:|:---:|---:|---:|:---:|---:|
| Independent | All pairs | 420 | −2.81 [−3.66, −2.06] | 188 / 216 / 16 | 4746 / 5926 | −1.32 [−2.14, −0.51] | +0.0277 [+0.0210, +0.0351] | 235 / 205 | +0 [+0, +0] |
| Independent | Search finished | 235 | −1.12 [−1.48, −0.78] | 87 / 147 / 1 | 1149 / 1413 | −0.71 [−1.16, −0.26] | +0.0163 [+0.0112, +0.0214] | 235 / 205 | +0 [−4, +0] |
| Independent | Fallback | 185 | −4.95 [−6.68, −3.30] | 101 / 69 / 15 | 3597 / 4513 | −2.09 [−3.86, −0.28] | +0.0423 [+0.0284, +0.0570] | 0 / 0 | +0 [+0, +0] |
| Independent | QAOA | 120 | −8.62 [−10.89, −6.65] | 112 / 8 / 0 | 1135 / 2169 | −6.82 [−8.43, −5.30] | +0.0858 [+0.0701, +0.1022] | 66 / 44 | +0 [−56, +0] |
| Independent | Random | 300 | −0.49 [−0.67, −0.31] | 76 / 208 / 16 | 3611 / 3757 | +0.88 [+0.25, +1.63] | +0.0045 [+0.0019, +0.0075] | 169 / 161 | +0 [+0, +0] |
| Independent | QFT, not held out | 6 | −21.00 [−25.00, −15.00] | 6 / 0 / 0 | 240 / 366 | +40.67 [+24.50, +57.00] | +0.0712 [+0.0335, +0.1022] | 0 / 0 | +0 [+0, +0] |
| Independent | GHZ, not held out | 4 | +0.00 [+0.00, +0.00] | 0 / 4 / 0 | 0 / 0 | +0.00 [+0.00, +0.00] | +0.0000 [+0.0000, +0.0000] | 4 / 4 | +0 [+0, +0] |
| Development | All pairs | 414 | −1.88 [−2.49, −1.19] | 197 / 209 / 8 | 4421 / 5198 | −1.83 [−2.88, −0.66] | +0.0264 [+0.0150, +0.0367] | 248 / 204 | +0 [+0, +0] |
| Development | Search finished | 248 | −1.43 [−2.11, −0.66] | 102 / 146 / 0 | 1274 / 1628 | −1.78 [−2.98, −0.57] | +0.0233 [+0.0094, +0.0360] | 248 / 203 | +0 [−740, +0] |
| Development | Fallback | 166 | −2.55 [−3.59, −1.49] | 95 / 63 / 8 | 3147 / 3570 | −1.91 [−3.75, +0.01] | +0.0312 [+0.0160, +0.0460] | 0 / 1 | +0 [+0, +0] |
| Development | QAOA | 120 | −5.08 [−6.33, −4.18] | 119 / 1 / 0 | 1074 / 1684 | −7.00 [−8.56, −5.76] | +0.0795 [+0.0683, +0.0927] | 77 / 36 | −3035 [−9284, +0] |
| Development | Random | 294 | −0.57 [−0.78, −0.37] | 78 / 208 / 8 | 3347 / 3514 | +0.28 [−0.26, +0.80] | +0.0048 [+0.0029, +0.0069] | 171 / 168 | +0 [+0, +0] |
| Development | QFT, not held out | 4 | −2.00 [−3.00, −1.00] | 4 / 0 / 0 | 29 / 37 | +2.75 [+2.00, +3.50] | +0.0390 [+0.0294, +0.0486] | 4 / 3 | −652 [−7024, −11] |

| Rows | CANDOR minus SABRE | The same without commutation |
|---|---:|---:|
| All pairs | −1.66 [−2.33, −1.00] | +1.15 [+0.72, +1.63] |
| QAOA | −6.87 [−8.18, −5.60] | +1.75 [+0.72, +2.88] |
| Random | +0.43 [+0.03, +0.86] | +0.91 [+0.49, +1.39] |
| Random, 10 qubits | +2.75 [+1.38, +4.15] | +3.55 [+2.05, +5.12] |

- **By the rule of section 7, commutation contributes:** −2.81 [−3.66, −2.06] SWAPs over the 420 pairs, 4746 instead of 5926 in total. Predicted success rises by +0.0277 [+0.0210, +0.0351].
- **The expectation for QAOA holds:** −8.62 [−10.89, −6.65] SWAPs, 1135 instead of 2169. All two-qubit gates of these circuits commute, so the relaxed order gives the search the most freedom here. The search also finishes more often, 66 instead of 44 of 120.
- **Random circuits gain little:** −0.49 [−0.67, −0.31] SWAPs, and their depth goes up by +0.88 [+0.25, +1.63].
- **The whole lead over SABRE is commutation.** Without it CANDOR adds more SWAPs than SABRE from the same placement (+1.15 [+0.72, +1.63]), on QAOA as well (+1.75 [+0.72, +2.88]). The A\* search and the noise-weighted cost give no lead over SABRE in SWAPs on their own.
- **States expanded** are equal with both settings on 279 of 420 pairs, among them all pairs where both searches reach the limit of 20,000. With commutation fewer are expanded on 109 pairs and more on 32.
- **It costs depth on QFT.** The six pairs save SWAPs and become deeper. This family has no independent test.

**The limit still stands.** The rules recognise an RZZ interaction that is written as one gate. The same interaction written as CX, RZ, CX is not recognised as a block, so a QAOA circuit that has already been
translated to CX gates would lose this gain. The description "commutation-aware" is right for the first form and needs this limit next to it.

## 12. Error rates at the placement and in the routing

| Where error rates are used | Predicted success (ESP) | Added SWAPs |
|---|---:|---:|
| Placement: scored by fidelity, minus the greedy placement in use | +0.1050 [+0.0854, +0.1252] | +0.20 [−0.07, +0.46] |
| Placement: scored with error rates, minus scored without | +0.2545 [+0.2408, +0.2681] | +0.63 [+0.38, +0.89] |
| Placement by t\|ket⟩: noise-aware minus graph placement | +0.0539 [+0.0394, +0.0697] | +0.03 [−0.18, +0.23] |
| Routing: β = 10 minus β = 0 | +0.0076 [+0.0049, +0.0104] | +0.28 [+0.17, +0.40] |

| Gain at the placement | Independent | Development |
|---|---:|---:|
| F − G, scored minus the greedy placement in use | 13.8 [9.9, 21.3] | 15.7 [11.0, 24.4] |
| F − U, scored with minus without error rates | 33.5 [24.6, 51.6] | 29.1 [20.5, 48.3] |
| T1 − T0, t\|ket⟩ with and without error rates | 7.1 [4.5, 11.8] | 5.6 [2.9, 10.3] |

These are ESP values on the synthetic device. The routing row (β) is the one comparison that ESP gets wrong when it is checked against a simulation with decoherence ([`ESP_VALIDATION.md`](ESP_VALIDATION.md)), so its size, and
every ratio built on it, holds for the ESP model only.

## 13. QFT and GHZ: development results, not a test

| Deterministic family, no independent test | Pairs | vs SABRE: W / T / L | Mean SWAP difference | vs t\|ket⟩: W / T / L | Mean SWAP difference |
|---|---:|:---:|---:|:---:|---:|
| QFT-5, development circuit | 2 | 2 / 0 / 0 | −1.00 | 2 / 0 / 0 | −1.00 |
| QFT-6, development circuit | 2 | 2 / 0 / 0 | −3.50 | 2 / 0 / 0 | −4.00 |
| QFT-8, new width | 2 | 1 / 1 / 0 | −4.50 | 2 / 0 / 0 | −6.00 |
| QFT-9, new width | 2 | 0 / 0 / 2 | +4.50 | 0 / 0 / 2 | +5.00 |
| QFT-10, new width | 2 | 0 / 0 / 2 | +15.00 | 0 / 0 / 2 | +12.50 |
| GHZ-9, new width | 2 | 0 / 2 / 0 | +0.00 | 0 / 2 / 0 | +0.00 |
| GHZ-10, new width | 2 | 0 / 2 / 0 | +0.00 | 0 / 2 / 0 | +0.00 |

These two families have no seed. The rows describe single circuits. On QFT-9 and QFT-10 CANDOR loses to both routers.

## 14. What this set cannot show

- One generator per family, up to 10 qubits, one QAOA layer, one device layout.
- The gap mixes the effect of choosing with the effect of other kinds of graph (section 5). Only the cubic graphs separate the two, and there are 10 of them.
- The set has now been used. Another choice of configuration would need another set.
- **Added on 28 December 2026: the QAOA circuits of this set hold every RZZ as one gate.** With RZZ written as CX, RZ, CX the lead over SABRE falls from −6.87 to −0.89 SWAPs ([`DECOMPOSED_RZZ.md`](DECOMPOSED_RZZ.md)).
