# t|ket⟩ as a second baseline, and a six-times larger sample

Written 25 December 2026. **All results are simulation, on synthetic calibration data** of the 68-qubit
heavy-hex reference device. The configurations, circuits and analysis rules were fixed in
[`SABRE_COMPARISON_PLAN.md`](SABRE_COMPARISON_PLAN.md) sections 10 and 11 and committed (`9e18766`)
before the runs.

> **Added 26 December 2026.** CANDOR's fallback was improved after this document was written. Point 2 below and every
> fallback row here describe the router before that. The current numbers for the same circuits are in
> [`FREEZE_v0.2.md`](FREEZE_v0.2.md). The rows where the search finished are unchanged.

## Conclusion

1. **CANDOR matches or beats t|ket⟩ where its search finishes.** From the same placement it added fewer
   SWAPs on 126 of 252 pairs, the same on 123 and more on 3. The pass mark set in advance is met on the
   original 34 circuits and on all 212.
2. **Over all circuits it is behind.** The search ran out of budget on 166 of 418 pairs (39.7%). With those
   included, CANDOR averages 2.5 more SWAPs per circuit than t|ket⟩ and 3.7 more than SABRE.
3. **The advantage is mostly on QAOA.** On finished QAOA circuits CANDOR saves about 5 SWAPs against either
   router. On finished random circuits it saves about 0.4 to 0.5, and most pairs tie.
4. **On random circuits, SABRE with its own placement beats CANDOR**, even where the search finishes
   (32 / 70 / 69, mean +0.51 [+0.22, +0.80]). The 34-circuit sample was too small to show this.
5. **"CANDOR never loses to SABRE on finished searches" is no longer true.** It is 121 / 130 / 1.
6. **t|ket⟩ was not the stronger baseline.** From the same placement SABRE added fewer SWAPs than t|ket⟩:
   1.14 fewer per circuit on average.

## Sample

**212 circuits, which are 168 distinct problems.** Each is run on two calibration samples.

| Family | Circuits | Distinct problems | Rows | Finished | Fallback rate (212 circuits) | Fallback rate (34 circuits) |
|---|---|---|---|---|---|---|
| Random, 6-10 qubits | 150 | 150 | 300 | 177 | **41.0%** | 58.3% (35/60) |
| QAOA, 8 and 10 qubits | 60 | 16 | 120 | 77 | **35.8%** | 50.0% (2/4) |
| QFT, 5 and 6 qubits | 2 | 2 | 4 | 4 | **0%** | 0% (0/4) |
| **All** | **212** | **168** | **424** | **258** | **39.2%** | **54.4% (37/68)** |

- The 60 QAOA circuits are relabelled copies of 16 graphs, because few 3-regular graphs exist at these
  sizes. They are not 60 independent problems.
- Three circuits have no two-qubit gates and are not compared. That leaves 209 circuits and 418 pairs.
- **Finished searches: 252 pairs from 133 circuits, or 101 distinct problems.** It was 29 pairs from 15.

**Why the fallback rate fell.** The six original 8-qubit random circuits happened to be large: 29.3
two-qubit gates on average, against 14.2 for the new ones, from the same generator. All six fell back.
What decides it is still the gate count: 58 of 58 pairs finished at 1-10 two-qubit gates, 157 of 204 at
11-20, 37 of 104 at 21-30, and **0 of 52 above 30**
(`seed_list.csv` and `config_qroute.csv`).

## Checks

- **Reproduction.** On the original 34 circuits all six earlier configurations match
  `results/sabre_matrix/` after the K-32 correction: 2,040 values, 0 differences.
- **Verification.** All 3,816 rows passed: 3,389 by the full unitary check, and 427 that touch more than
  10 device qubits by the random-state check. No row failed or was dropped (`verification.csv`).

## t|ket⟩ on the original 34 circuits

Differences are CANDOR minus baseline, so negative favours CANDOR, except for ESP. "Added operations" are
SWAPs plus BRIDGEs, each of which costs three extra CX gates.

| Baseline | Search | Pairs (circuits) | Win / tie / loss | Median [95% CI] | Mean [95% CI] |
|---|---|---|---|---|---|
| (t) t\|ket⟩, SWAPs only | Finished | 29 (15) | 17 / 12 / 0 | −1.00 [−2.00, 0.00] | −1.83 [−3.32, −0.77] |
|  | Fallback | 37 (19) | 0 / 3 / 34 | +15.00 [+11.00, +18.00] | +13.70 [+11.05, +16.16] |
|  | All | 66 (33) | 17 / 15 / 34 | +2.00 [0.00, +11.00] | +6.88 [+3.94, +9.88] |
| (t-bridge) t\|ket⟩ with bridges | Finished | 29 (15) | 17 / 11 / 1 | −1.00 [−2.00, 0.00] | −1.90 [−3.43, −0.80] |
|  | Fallback | 37 (19) | 0 / 3 / 34 | +13.00 [+11.00, +15.50] | +12.57 [+10.05, +15.05] |
|  | All | 66 (33) | 17 / 14 / 35 | +1.50 [0.00, +11.00] | +6.21 [+3.35, +9.08] |
| (t-own) t\|ket⟩, own placement | Finished | 29 (15) | 14 / 9 / 6 | 0.00 [−2.00, 0.00] | −0.66 [−1.93, +0.63] |
|  | Fallback | 37 (19) | 1 / 2 / 34 | +14.00 [+12.00, +15.00] | +13.89 [+10.89, +17.34] |
|  | All | 66 (33) | 15 / 11 / 40 | +3.50 [0.00, +12.00] | +7.50 [+4.53, +10.76] |

The rule was a median of at most 0 against both (t) and (t-bridge) on finished searches. It is −1.00
against both: **upheld**. Against t|ket⟩ on its own placement, which has no pass mark, the finished
searches split 14 / 9 / 6 and the interval for the mean includes zero.

| Baseline | Search | Depth W / T / L | Depth, median [95% CI] | ESP W / T / L | ESP, median [95% CI] |
|---|---|---|---|---|---|
| (t) | Finished | 10 / 7 / 12 | 0.00 [−1.00, +4.00] | 22 / 7 / 0 | +0.0267 [+0.0086, +0.0538] |
|  | Fallback | 2 / 2 / 33 | +17.00 [+11.50, +21.00] | 5 / 0 / 32 | −0.0788 [−0.1219, −0.0534] |
|  | All | 12 / 9 / 45 | +8.50 [+3.50, +13.00] | 27 / 7 / 32 | 0.0000 [−0.0534, +0.0150] |
| (t-bridge) | Finished | 14 / 5 / 10 | 0.00 [−3.50, +3.00] | 23 / 6 / 0 | +0.0249 [+0.0113, +0.0533] |
|  | Fallback | 5 / 1 / 31 | +13.00 [+8.00, +15.00] | 5 / 0 / 32 | −0.0709 [−0.1024, −0.0366] |
|  | All | 19 / 6 / 41 | +4.00 [0.00, +10.00] | 28 / 6 / 32 | 0.0000 [−0.0440, +0.0124] |
| (t-own) | Finished | 8 / 4 / 17 | +2.00 [−0.50, +4.00] | 17 / 0 / 12 | +0.0261 [−0.0384, +0.0873] |
|  | Fallback | 4 / 0 / 33 | +16.00 [+9.00, +21.00] | 18 / 0 / 19 | −0.0044 [−0.0751, +0.0423] |
|  | All | 12 / 4 / 50 | +6.50 [+3.00, +12.00] | 35 / 0 / 31 | +0.0187 [−0.0479, +0.0459] |

Depth is no advantage: CANDOR is deeper than (t) on 12 finished pairs and shallower on 10.

## All 212 circuits, added operations

From here on, intervals resample **distinct problems**, which is the wider reading. The intervals over
circuits are in `comparisons.csv`.

**Search finished, 252 pairs**

| Baseline | Win / tie / loss | Median [95% CI] | Mean [95% CI] |
|---|---|---|---|
| (t) t\|ket⟩, SWAPs only | 126 / 123 / 3 | −0.50 [−2.00, 0.00] | −2.02 [−2.91, −1.01] |
| (t-bridge) t\|ket⟩ with bridges | 127 / 114 / 11 | −1.00 [−2.00, 0.00] | −2.01 [−2.89, −0.99] |
| (t-own) t\|ket⟩, own placement | 126 / 88 / 38 | −0.50 [−2.00, 0.00] | −1.62 [−2.45, −0.63] |
| (b-decay) SABRE, `decay` | 121 / 130 / 1 | 0.00 [−1.50, 0.00] | −1.69 [−2.47, −0.83] |
| (b) SABRE, `basic` | 127 / 124 / 1 | −1.00 [−2.00, 0.00] | −2.23 [−3.17, −1.14] |
| (c) SABRE, own placement | 103 / 76 / 73 | 0.00 [−1.00, 0.00] | −0.60 [−1.32, +0.18] |
| (a) SABRE, Qiskit defaults | 82 / 82 / 88 | 0.00 [0.00, 0.00] | +0.09 [−0.33, +0.54] |

**Greedy fallback, 166 pairs**

| Baseline | Win / tie / loss | Median [95% CI] | Mean [95% CI] |
|---|---|---|---|
| (t) t\|ket⟩, SWAPs only | 32 / 5 / 129 | +9.00 [+7.00, +12.00] | +9.44 [+6.62, +12.50] |
| (t-bridge) t\|ket⟩ with bridges | 32 / 6 / 128 | +9.00 [+6.00, +12.00] | +8.78 [+6.10, +11.72] |
| (t-own) t\|ket⟩, own placement | 33 / 11 / 122 | +11.00 [+4.00, +13.00] | +9.27 [+6.27, +12.52] |
| (b-decay) SABRE, `decay` | 26 / 7 / 133 | +12.00 [+9.00, +15.00] | +11.81 [+8.73, +15.13] |
| (b) SABRE, `basic` | 35 / 4 / 127 | +11.00 [+7.00, +14.00] | +9.81 [+6.80, +13.13] |
| (c) SABRE, own placement | 22 / 3 / 141 | +16.00 [+12.00, +19.00] | +15.70 [+12.27, +19.56] |
| (a) SABRE, Qiskit defaults | 14 / 3 / 149 | +17.00 [+13.50, +21.00] | +17.44 [+14.16, +21.07] |

**All, 418 pairs**

| Baseline | Win / tie / loss | Median [95% CI] | Mean [95% CI] |
|---|---|---|---|
| (t) t\|ket⟩, SWAPs only | 158 / 128 / 132 | 0.00 [0.00, 0.00] | +2.53 [+0.87, +4.43] |
| (t-bridge) t\|ket⟩ with bridges | 159 / 120 / 139 | 0.00 [0.00, 0.00] | +2.28 [+0.69, +4.07] |
| (t-own) t\|ket⟩, own placement | 159 / 99 / 160 | 0.00 [0.00, 0.00] | +2.71 [+1.08, +4.62] |
| (b-decay) SABRE, `decay` | 147 / 137 / 134 | 0.00 [0.00, 0.00] | +3.67 [+1.91, +5.77] |
| (b) SABRE, `basic` | 162 / 128 / 128 | 0.00 [0.00, 0.00] | +2.55 [+0.81, +4.64] |
| (c) SABRE, own placement | 125 / 79 / 214 | +1.00 [0.00, +1.00] | +5.88 [+3.95, +8.17] |
| (a) SABRE, Qiskit defaults | 96 / 85 / 237 | +1.00 [0.00, +2.00] | +6.98 [+5.10, +9.20] |

The rule for t|ket⟩ is met again: medians of −0.50 and −1.00. The three earlier SABRE conditions (plan
section 7.2) also still pass, with medians of 0.00, −1.00 and 0.00.

### By family

The pooled numbers hide two different results. QFT has 4 pairs and is in the CSV only.

**Search finished**: 171 random pairs, 77 QAOA pairs from 10 distinct graphs

| Baseline | Random: W / T / L | Random: mean [95% CI] | QAOA: W / T / L | QAOA: mean [95% CI] |
|---|---|---|---|---|
| (t) | 46 / 122 / 3 | −0.49 [−0.68, −0.31] | 76 / 1 / 0 | −5.42 [−6.01, −4.74] |
| (t-bridge) | 47 / 113 / 11 | −0.47 [−0.68, −0.27] | 76 / 1 / 0 | −5.42 [−6.01, −4.74] |
| (t-own) | 54 / 80 / 37 | −0.19 [−0.53, +0.14] | 72 / 5 / 0 | −4.87 [−5.75, −4.16] |
| (b-decay) | 40 / 130 / 1 | −0.36 [−0.50, −0.23] | 77 / 0 / 0 | −4.62 [−5.16, −4.02] |
| (b) | 46 / 124 / 1 | −0.46 [−0.63, −0.30] | 77 / 0 / 0 | −6.12 [−7.26, −5.60] |
| (c) | 32 / 70 / 69 | +0.51 [+0.22, +0.80] | 69 / 5 / 3 | −3.04 [−3.51, −2.28] |
| (a) | 30 / 62 / 79 | +0.68 [+0.38, +0.99] | 52 / 17 / 8 | −1.25 [−1.55, −0.97] |

**Greedy fallback**: 123 random pairs, 43 QAOA pairs from 10 distinct graphs

| Baseline | Random: W / T / L | Random: mean [95% CI] | QAOA: W / T / L | QAOA: mean [95% CI] |
|---|---|---|---|---|
| (t) | 1 / 1 / 121 | +13.97 [+12.63, +15.48] | 31 / 4 / 8 | −3.51 [−5.11, −1.69] |
| (t-bridge) | 1 / 2 / 120 | +13.08 [+11.73, +14.52] | 31 / 4 / 8 | −3.51 [−5.11, −1.69] |
| (t-own) | 6 / 3 / 114 | +13.80 [+11.92, +15.81] | 27 / 8 / 8 | −3.70 [−5.81, −1.62] |
| (b-decay) | 1 / 2 / 120 | +16.78 [+15.22, +18.42] | 25 / 5 / 13 | −2.40 [−3.92, −0.59] |
| (b) | 1 / 1 / 121 | +14.86 [+13.46, +16.37] | 34 / 3 / 6 | −4.63 [−5.78, −3.26] |
| (c) | 1 / 1 / 121 | +21.21 [+19.37, +23.14] | 21 / 2 / 20 | −0.05 [−1.77, +2.08] |
| (a) | 1 / 0 / 122 | +22.80 [+20.89, +24.73] | 13 / 3 / 27 | +2.09 [+1.28, +3.04] |

- **QAOA.** CANDOR beats every router given the same placement, and still does so when its search runs out.
  The earlier finding that a fallback row nearly always loses rested on random circuits and one QAOA circuit.
- **Random.** A small gain from the same placement when the search finishes, a loss of 13 to 17 SWAPs when
  it does not, and a loss to SABRE's own placement in both cases.
- This fits the mechanism. All two-qubit gates in a QAOA circuit commute, which is the freedom CANDOR uses.
- QAOA here means one round on 3-regular graphs with 8 or 10 nodes, 16 graphs in all. Nothing wider was run.

### Depth and predicted success probability, finished searches

| Baseline | Family | Depth W / T / L | Depth, mean [95% CI] | ESP W / T / L | ESP, mean [95% CI] |
|---|---|---|---|---|---|
| (t) | All | 116 / 88 / 48 | −1.38 [−2.79, +0.20] | 165 / 78 / 9 | +0.0413 [+0.0235, +0.0572] |
|  | Random | 40 / 87 / 44 | +0.39 [−0.05, +0.87] | 86 / 78 / 7 | +0.0159 [+0.0106, +0.0222] |
|  | QAOA | 76 / 1 / 0 | −6.04 [−7.00, −4.61] | 75 / 0 / 2 | +0.0968 [+0.0822, +0.1039] |
| (t-bridge) | All | 132 / 81 / 39 | −1.92 [−3.21, −0.49] | 162 / 75 / 15 | +0.0409 [+0.0229, +0.0568] |
|  | Random | 56 / 80 / 35 | −0.42 [−0.95, +0.11] | 83 / 75 / 13 | +0.0152 [+0.0098, +0.0216] |
|  | QAOA | 76 / 1 / 0 | −6.04 [−7.00, −4.61] | 75 / 0 / 2 | +0.0968 [+0.0822, +0.1039] |
| (b-decay) | All | 121 / 86 / 45 | −1.48 [−2.74, −0.14] | 167 / 77 / 8 | +0.0375 [+0.0220, +0.0516] |
|  | Random | 44 / 86 / 41 | +0.09 [−0.37, +0.58] | 86 / 77 / 8 | +0.0145 [+0.0102, +0.0194] |
|  | QAOA | 77 / 0 / 0 | −5.65 [−6.33, −4.65] | 77 / 0 / 0 | +0.0876 [+0.0770, +0.0965] |
| (c) | All | 100 / 61 / 91 | +0.05 [−1.28, +1.55] | 193 / 0 / 59 | +0.1182 [+0.0795, +0.1545] |
|  | Random | 39 / 58 / 74 | +1.51 [+0.41, +2.62] | 120 / 0 / 51 | +0.0740 [+0.0494, +0.0997] |
|  | QAOA | 61 / 3 / 13 | −3.79 [−4.57, −2.54] | 70 / 0 / 7 | +0.2173 [+0.1673, +0.2459] |

Predicted success is higher for CANDOR in both families, and part of that is by construction: CANDOR is
given the error rates and these baselines are not. **The depth gain is on QAOA only.** On random circuits
no matched-placement interval for depth excludes zero.

### The one loss to SABRE

`rand_10_s2418` on calibration sample 0: CANDOR added 14 SWAPs and SABRE 13. CANDOR minimises a noise cost
and not the SWAP count, and its route has the higher predicted success (0.1075 against 0.1021). Both routes
are laid out in [`CASE_LOSS.md`](CASE_LOSS.md). There are
also 3 losses to (t) and 11 to (t-bridge). Ten of those 11 are cases where t|ket⟩ used a bridge, which
CANDOR does not have.

### Where the overall loss comes from

All of it is on fallback rows, and most of that is added by the greedy completion. The breakdown by outcome,
family and width is in [`FALLBACK_ANALYSIS.md`](FALLBACK_ANALYSIS.md).

## Is t|ket⟩ really the stronger baseline?

It was added because the literature reports it ahead of SABRE. Here, from the same placement, (t) minus
(b-decay) over all pairs, whether or not CANDOR's search finished:

| Metric | Pairs | (t) W / T / L | Median [95% CI] | Mean [95% CI] |
|---|---|---|---|---|
| Added operations | All 418 | 38 / 229 / 151 | 0.00 [0.00, 0.00] | +1.14 [+0.84, +1.49] |
|  | Random 294 | 26 / 169 / 99 | 0.00 [0.00, 0.00] | +1.25 [+0.85, +1.72] |
|  | QAOA 120 | 12 / 57 / 51 | 0.00 [0.00, +1.00] | +0.91 [+0.74, +1.14] |
| Depth | All 418 | 144 / 159 / 115 | 0.00 [0.00, 0.00] | −0.61 [−1.20, −0.05] |
|  | Random 294 | 109 / 120 / 65 | 0.00 [0.00, 0.00] | −1.05 [−1.76, −0.32] |
|  | QAOA 120 | 33 / 38 / 49 | 0.00 [0.00, 0.00] | +0.46 [−0.06, +0.90] |
| ESP | All 418 | 112 / 114 / 192 | 0.0000 [−0.0018, 0.0000] | −0.0114 [−0.0150, −0.0078] |
|  | Random 294 | 77 / 95 / 122 | 0.0000 [0.0000, 0.0000] | −0.0113 [−0.0161, −0.0067] |
|  | QAOA 120 | 33 / 18 / 69 | −0.0031 [−0.0088, −0.0009] | −0.0119 [−0.0173, −0.0065] |

**t|ket⟩ adds slightly more SWAPs and has slightly lower predicted success, and it is shallower on random
circuits.** This is not a contradiction of the published ranking. The versions, devices, circuits and
placements all differ, and SABRE is run here with the heuristic Qiskit uses by default.

## Did the intervals narrow?

**Yes.** Of the 420 before-and-after intervals that could change, 402 narrowed, 4 stayed the same and 14
widened. All 180 for random circuits narrowed. The other 120 rows are QFT, which has no new circuits.
Finished searches, added operations, resampling whole circuits in both columns:

| Baseline | Statistic | 34 circuits | 212 circuits | Width before → after |
|---|---|---|---|---|
| (t) | median | −1.00 [−2.00, 0.00] | −0.50 [−1.00, 0.00] | 2.00 → 1.00 |
|  | mean | −1.83 [−3.32, −0.77] | −2.02 [−2.49, −1.61] | 2.55 → 0.88 |
| (t-bridge) | median | −1.00 [−2.00, 0.00] | −1.00 [−1.00, 0.00] | 2.00 → 1.00 |
|  | mean | −1.90 [−3.43, −0.80] | −2.01 [−2.48, −1.58] | 2.63 → 0.90 |
| (t-own) | median | 0.00 [−2.00, 0.00] | −0.50 [−1.00, 0.00] | 2.00 → 1.00 |
|  | mean | −0.66 [−1.93, +0.63] | −1.62 [−2.13, −1.12] | 2.56 → 1.01 |
| (b-decay) | median | 0.00 [−2.00, 0.00] | 0.00 [−1.00, 0.00] | 2.00 → 1.00 |
|  | mean | −1.31 [−2.41, −0.48] | −1.69 [−2.08, −1.32] | 1.92 → 0.76 |
| (b) | median | −1.00 [−2.00, 0.00] | −1.00 [−1.00, 0.00] | 2.00 → 1.00 |
|  | mean | −1.52 [−2.73, −0.59] | −2.23 [−2.73, −1.75] | 2.14 → 0.98 |
| (c) | median | 0.00 [−1.00, +0.50] | 0.00 [0.00, 0.00] | 1.50 → 0.00 |
|  | mean | +0.07 [−0.62, +0.86] | −0.60 [−1.03, −0.21] | 1.48 → 0.82 |
| (a) | median | 0.00 [0.00, +1.50] | 0.00 [0.00, 0.00] | 1.50 → 0.00 |
|  | mean | +0.59 [−0.07, +1.31] | +0.09 [−0.20, +0.35] | 1.38 → 0.55 |

Of the 14 that widened, 11 are for QAOA, whose earlier intervals rested on two circuits. The other three
are pooled medians on fallback pairs against (t-bridge) and (t-own).

## Did any sign change?

**No SWAP result against a router given CANDOR's placement changed sign.** The only entries there are six
QAOA intervals over all pairs that now exclude zero, in CANDOR's favour. Several other results did change. The full
list has 95 entries (`changes.csv`, column `changed`): 42 pooled, 28 random and 25 QAOA. What matters:

- **Depth on finished searches crossed zero in the pooled numbers**, from CANDOR deeper to CANDOR
  shallower, against (t), (t-bridge), (t-own), (b) and (b-decay). It did not cross within the random family.
  The pooled value moved because QAOA went from 2 of 34 circuits to 60 of 212. It is a change of mix and
  not a gain from sample size.
- **SWAPs against SABRE's own placement (c) crossed zero in the pooled mean**, from +0.07 to −0.60. This
  also comes from the mix: within random circuits the mean went from +0.30 to +0.51 and now excludes zero
  **against** CANDOR. By distinct problems the pooled interval still includes zero.
- **SWAPs against Qiskit's defaults (a), random circuits, finished:** the mean stayed near +0.7 and its
  interval now excludes zero, again against CANDOR.
- **Predicted success over all pairs** crossed zero in CANDOR's favour against (a) and (c). Within random
  circuits those means are close to zero. Against (t), (t-bridge) and (b) the pooled mean also crossed, but
  its interval includes zero.

"Crossed zero" below means the value itself changed side. The other entries are intervals that started or
stopped excluding zero. In the comparison column the second router is subtracted from the first.

<details>
<summary>Pooled, 42 entries</summary>

| Comparison | Metric | Search | Statistic | Value | Crossed zero | 95% interval |
|---|---|---|---|---|---|---|
| CANDOR − (t) | depth | finished | mean | +1.83 → −1.38 | **yes** | includes zero → below zero; by problem: includes zero |
| CANDOR − (t) | depth | all | median | +8.50 → 0.00 |  | above zero → includes zero |
| CANDOR − (t) | ESP | all | mean | −0.0296 → +0.0035 | **yes** | includes zero → includes zero |
| CANDOR − (t-bridge) | depth | finished | mean | +0.28 → −1.92 | **yes** | includes zero → below zero |
| CANDOR − (t-bridge) | ESP | all | mean | −0.0246 → +0.0042 | **yes** | includes zero → includes zero |
| CANDOR − (t-own) | ops | finished | mean | −0.66 → −1.62 |  | includes zero → below zero |
| CANDOR − (t-own) | depth | finished | mean | +2.00 → −1.32 | **yes** | includes zero → below zero; by problem: includes zero |
| CANDOR − (t-own) | depth | all | median | +6.50 → 0.00 |  | above zero → includes zero |
| CANDOR − (t-own) | ESP | finished | median | +0.0261 → +0.0602 |  | includes zero → above zero |
| CANDOR − (t-own) | ESP | finished | mean | +0.0435 → +0.0810 |  | includes zero → above zero |
| CANDOR − (t-own) | ESP | fallback | median | −0.0044 → +0.0174 | **yes** | includes zero → includes zero |
| CANDOR − (t-own) | ESP | fallback | mean | −0.0332 → +0.0179 | **yes** | includes zero → includes zero |
| CANDOR − (t-own) | ESP | all | median | +0.0187 → +0.0418 |  | includes zero → above zero |
| CANDOR − (t-own) | ESP | all | mean | +0.0005 → +0.0559 |  | includes zero → above zero |
| CANDOR − (b-decay) | depth | finished | mean | +1.31 → −1.48 | **yes** | includes zero → below zero |
| CANDOR − (b-decay) | depth | all | median | +7.50 → 0.00 |  | above zero → includes zero |
| CANDOR − (b-decay) | ESP | finished | median | +0.0262 → +0.0179 |  | includes zero → above zero |
| CANDOR − (b-decay) | ESP | all | mean | −0.0503 → −0.0079 |  | below zero → includes zero |
| CANDOR − (b) | depth | finished | mean | +0.45 → −1.91 | **yes** | includes zero → below zero |
| CANDOR − (b) | ESP | all | mean | −0.0352 → +0.0043 | **yes** | below zero → includes zero |
| CANDOR − (c) | ops | finished | mean | +0.07 → −0.60 | **yes** | includes zero → below zero; by problem: includes zero |
| CANDOR − (c) | ops | all | median | +10.00 → +1.00 |  | above zero → includes zero |
| CANDOR − (c) | depth | all | median | +8.00 → +1.00 |  | above zero → includes zero |
| CANDOR − (c) | ESP | finished | median | +0.1013 → +0.0919 |  | includes zero → above zero |
| CANDOR − (c) | ESP | fallback | median | −0.0985 → −0.0346 |  | below zero → includes zero |
| CANDOR − (c) | ESP | fallback | mean | −0.1129 → −0.0315 |  | below zero → includes zero |
| CANDOR − (c) | ESP | all | median | −0.0209 → +0.0450 | **yes** | includes zero → above zero |
| CANDOR − (c) | ESP | all | mean | −0.0123 → +0.0588 | **yes** | includes zero → above zero |
| CANDOR − (a) | ESP | all | median | −0.0200 → +0.0291 | **yes** | includes zero → above zero |
| CANDOR − (a) | ESP | all | mean | −0.0236 → +0.0425 | **yes** | includes zero → above zero |
| CANDOR − (d) | ops | fallback | median | +5.00 → +4.00 |  | includes zero → above zero |
| CANDOR − (d) | ESP | fallback | median | −0.0122 → +0.0207 | **yes** | includes zero → includes zero |
| CANDOR − (d) | ESP | fallback | mean | −0.0169 → +0.0050 | **yes** | includes zero → includes zero |
| CANDOR − (d) | ESP | all | median | +0.0112 → +0.0481 |  | includes zero → above zero |
| CANDOR − (d) | ESP | all | mean | +0.0367 → +0.0600 |  | includes zero → above zero |
| (d) − (c) | ops | finished | mean | −0.21 → −0.92 |  | includes zero → below zero |
| (d) − (c) | depth | finished | mean | −0.97 → −1.40 |  | includes zero → below zero |
| (d) − (c) | ESP | finished | mean | +0.0109 → +0.0220 |  | includes zero → above zero |
| (d) − (c) | ESP | all | mean | −0.0490 → −0.0013 |  | below zero → includes zero |
| (t) − (b-decay) | depth | fallback | mean | +0.24 → −1.39 | **yes** | includes zero → below zero |
| (t) − (b-decay) | depth | all | mean | −0.09 → −0.61 |  | includes zero → below zero |
| (t) − (b-decay) | ESP | all | median | −0.0059 → 0.0000 |  | below zero → includes zero |

</details>

<details>
<summary>Random circuits, 28 entries</summary>

| Comparison | Metric | Search | Statistic | Value | Crossed zero | 95% interval |
|---|---|---|---|---|---|---|
| CANDOR − (t) | depth | all | median | +9.00 → +1.00 |  | above zero → includes zero |
| CANDOR − (t-bridge) | ESP | finished | median | +0.0182 → 0.0000 |  | above zero → includes zero |
| CANDOR − (t-own) | depth | all | median | +7.50 → +2.00 |  | above zero → includes zero |
| CANDOR − (t-own) | ESP | finished | median | +0.0601 → +0.0316 |  | includes zero → above zero |
| CANDOR − (t-own) | ESP | finished | mean | +0.0499 → +0.0457 |  | includes zero → above zero |
| CANDOR − (t-own) | ESP | fallback | mean | −0.0433 → −0.0379 |  | includes zero → below zero |
| CANDOR − (t-own) | ESP | all | median | +0.0217 → +0.0194 |  | includes zero → above zero |
| CANDOR − (t-own) | ESP | all | mean | −0.0063 → +0.0107 | **yes** | includes zero → includes zero |
| CANDOR − (b-decay) | depth | all | median | +8.00 → +1.00 |  | above zero → includes zero |
| CANDOR − (c) | ops | finished | mean | +0.30 → +0.51 |  | includes zero → above zero |
| CANDOR − (c) | depth | finished | mean | +0.30 → +1.51 |  | includes zero → above zero |
| CANDOR − (c) | ESP | finished | median | +0.0759 → +0.0501 |  | includes zero → above zero |
| CANDOR − (c) | ESP | all | median | −0.0386 → +0.0101 | **yes** | includes zero → includes zero |
| CANDOR − (c) | ESP | all | mean | −0.0348 → +0.0020 | **yes** | includes zero → includes zero |
| CANDOR − (a) | ops | finished | mean | +0.70 → +0.68 |  | includes zero → above zero |
| CANDOR − (d) | ops | finished | mean | +0.22 → +0.56 |  | includes zero → above zero |
| CANDOR − (d) | ops | fallback | median | +4.00 → +8.00 |  | includes zero → above zero |
| CANDOR − (d) | ESP | finished | median | +0.0582 → +0.0483 |  | includes zero → above zero |
| CANDOR − (d) | ESP | fallback | mean | −0.0243 → −0.0347 |  | includes zero → below zero |
| CANDOR − (d) | ESP | all | median | −0.0008 → +0.0232 | **yes** | includes zero → above zero |
| CANDOR − (d) | ESP | all | mean | +0.0198 → +0.0239 |  | includes zero → above zero |
| (d) − (c) | ops | finished | mean | +0.09 → −0.05 | **yes** | includes zero → includes zero |
| (d) − (c) | ESP | finished | mean | +0.0158 → +0.0080 |  | includes zero → above zero |
| (t) − (b-decay) | ops | finished | mean | +0.35 → +0.12 |  | above zero → includes zero |
| (t) − (b-decay) | depth | fallback | median | −1.00 → −2.00 |  | includes zero → below zero |
| (t) − (b-decay) | depth | fallback | mean | +0.26 → −2.08 | **yes** | includes zero → below zero |
| (t) − (b-decay) | depth | all | mean | −0.21 → −1.05 |  | includes zero → below zero |
| (t) − (b-decay) | ESP | all | median | −0.0061 → 0.0000 |  | below zero → includes zero |

</details>

<details>
<summary>QAOA, 25 entries. The earlier values rest on one or two circuits.</summary>

| Comparison | Metric | Search | Statistic | Value | Crossed zero | 95% interval |
|---|---|---|---|---|---|---|
| CANDOR − (t) | ops | all | median | −3.00 → −5.00 |  | includes zero → below zero |
| CANDOR − (t) | ops | all | mean | −5.00 → −4.73 |  | includes zero → below zero |
| CANDOR − (t) | ESP | all | median | +0.0799 → +0.0879 |  | includes zero → above zero |
| CANDOR − (t) | ESP | all | mean | +0.0753 → +0.0849 |  | includes zero → above zero |
| CANDOR − (t-bridge) | ops | all | median | −3.00 → −5.00 |  | includes zero → below zero |
| CANDOR − (t-bridge) | ops | all | mean | −5.00 → −4.73 |  | includes zero → below zero |
| CANDOR − (t-bridge) | ESP | all | median | +0.0799 → +0.0879 |  | includes zero → above zero |
| CANDOR − (t-bridge) | ESP | all | mean | +0.0753 → +0.0849 |  | includes zero → above zero |
| CANDOR − (t-own) | ops | all | median | −2.00 → −4.00 |  | includes zero → below zero |
| CANDOR − (t-own) | ops | all | mean | −2.75 → −4.45 |  | includes zero → below zero |
| CANDOR − (b-decay) | ops | all | median | −2.50 → −4.50 |  | includes zero → below zero |
| CANDOR − (b-decay) | ops | all | mean | −3.25 → −3.83 |  | includes zero → below zero |
| CANDOR − (b-decay) | ESP | all | median | +0.0775 → +0.0778 |  | includes zero → above zero |
| CANDOR − (b-decay) | ESP | all | mean | +0.0606 → +0.0730 |  | includes zero → above zero |
| CANDOR − (c) | ops | all | median | +2.00 → −2.00 | **yes** | includes zero → below zero |
| CANDOR − (c) | ops | all | mean | +1.25 → −1.97 | **yes** | includes zero → below zero |
| CANDOR − (a) | ops | all | median | +2.50 → −1.00 | **yes** | includes zero → includes zero |
| CANDOR − (a) | ops | all | mean | +1.75 → −0.05 | **yes** | includes zero → includes zero |
| CANDOR − (d) | ops | all | median | +4.50 → 0.00 |  | above zero → includes zero |
| CANDOR − (d) | ops | all | mean | +3.75 → +0.26 |  | above zero → includes zero |
| (d) − (c) | ESP | all | median | −0.0171 → +0.0498 | **yes** | below zero → above zero |
| (d) − (c) | ESP | all | mean | −0.0127 → +0.0493 | **yes** | below zero → above zero |
| (t) − (b-decay) | ops | all | median | +1.00 → 0.00 |  | above zero → includes zero |
| (t) − (b-decay) | depth | all | mean | +2.25 → +0.46 |  | includes zero → above zero; by problem: includes zero |
| (t) − (b-decay) | ESP | all | median | −0.0026 → −0.0031 |  | below zero → includes zero; by problem: below zero |

</details>

## What can be said

- **Can:** on circuits small enough for the search to finish, and from the same placement, CANDOR adds no
  more SWAPs than SABRE or t|ket⟩ on nearly every pair, and clearly fewer on QAOA.
- **Must add:** the search finished on 60% of pairs and on none above 30 two-qubit gates. On random
  circuits the gain is about half a SWAP.
- **Cannot:** that CANDOR beats SABRE or t|ket⟩ in general; that it beats SABRE's own placement on random
  circuits; that it reduces depth on random circuits; or that it never loses.

## Files

| File in `results/expanded_matrix/` | Content |
|---|---|
| `seed_list.csv` | The 212 circuits, their seeds and hashes, committed before the runs |
| `config_*.csv` | One row per circuit and calibration sample, one file per configuration |
| `verification.csv` | How the rows of each configuration were verified |
| `fallback_rates.csv` | Fallback rate per family and width, for both samples |
| `comparisons.csv` | Every comparison, by sample, family and search outcome, with both intervals |
| `changes.csv` | Widths and signs, before and after |

Scripts: `expanded_set.py`, `run_expanded_matrix.py` (a little over an hour with 5 workers) and
`analyse_expanded_matrix.py`. They need `pytket==2.18.6`, which `reproduce.sh` does not install.

---

**Added on 27 December 2026.** The ESP values in this document were later checked against density-matrix simulation. ESP is too optimistic, it ranks circuits correctly, and it overstates the gain from error rates in
the routing cost (β). See [`ESP_VALIDATION.md`](ESP_VALIDATION.md). Nothing above was changed.
