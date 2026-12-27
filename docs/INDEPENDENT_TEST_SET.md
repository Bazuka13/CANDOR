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
