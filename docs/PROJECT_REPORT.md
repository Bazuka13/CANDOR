# CANDOR: noise- and commutation-aware qubit routing

**End-to-end project report.** 22 December 2026, updated 27 December 2026.

Every number is followed by the file it comes from, or appears in the source table in section 16.
Every result carries one of four labels:

| Label | Meaning |
|---|---|
| **SIMULATION** | Router plus noise model run on this machine. No quantum hardware. |
| **MODEL PREDICTION (ESP)** | Estimated success probability: a product of reported gate error rates. A calculation from a calibration table, not a measurement. |
| **HARDWARE** | Measured counts from the IBM Quantum device `ibm_fez`. |
| **OBSERVATION / HYPOTHESIS** | A pattern in the data that the data does not establish as an effect. |

Figures attributed to published papers are that paper's own reported results, obtained on different
devices, benchmarks and metrics. They are **not** directly comparable with the numbers measured here.
Section 3 says so for each, and separates the papers read directly from those summarised from
abstracts.

---

## 1. Summary

**The question.** When does commutation- and noise-aware routing beat Qiskit's SABRE router, and how
does that benefit depend on circuit structure and scale?

**The method.** CANDOR is an A\* search over qubit permutations. It differs from SABRE in two ways:
it prices each SWAP by the measured error rate of the coupler it uses, rather than treating all
couplers alike; and it relaxes the circuit's dependency graph where gates provably commute, so gates
can be executed out of program order. Both routers get the **same initial qubit placement**, which is
the fairness condition earlier versions of this work got wrong.

**The central result (sections 7.12 and 7.13). SIMULATION.** It has two parts: **in the routing, commuting gates pay and error rates do not; in the placement, error rates pay.**

- **Routing: commutation.** It saves 2.81 SWAPs per circuit [−3.66, −2.06], 8.62 on QAOA [−10.89, −6.65]. Without it CANDOR is behind SABRE by 1.15 [+0.72, +1.63], on QAOA by 1.75 [+0.72, +2.88].
- **On an independent test set the QAOA lead over SABRE is −6.87 [−8.18, −5.60] SWAPs,** against −5.11 in development, a gap of −1.76 [−3.19, −0.24]. The new graphs are denser: the saving is 42.1% there and 36.3% in development.
- **How the circuit is written.** The lead holds when every RZZ is written as CX, RZ, CX, as compiled circuits often do: −6.88 [−8.21, −5.59]. That needs the default block detection. With gate-level detection only −0.89 [−1.54, −0.17] is left, 13% [2%, 24%] of the lead.

- **Error rates: placement, not routing.** With the error rates IBM reported for `ibm_fez` and `ibm_kingston`, over 420 pairs, a placement scored by expected fidelity
  raises the simulated fidelity by +0.0351 [+0.0288, +0.0424]. The noise term in the routing cost gives +0.0005 [−0.0011, +0.0019], which cannot be told from zero. In predicted success (ESP) the two gains are +0.0359 [+0.0296, +0.0432]
  and +0.0015 [+0.0006, +0.0025] (`results/real_calibration/comparisons.csv`). The idea of such a placement is t|ket⟩'s and Murali et al.'s, not ours, and the frozen router does not use it.
- **Against SABRE, by placement.** Over 420 pairs of an independent test set, on synthetic calibrations, CANDOR adds 1.66 fewer SWAPs than SABRE from CANDOR's placement [−2.33, −1.00], the average difference from SABRE's placement is
  +0.03 [−0.40, +0.46], and SABRE is ahead by 1.68 when each uses its own [+0.90, +2.44]. CANDOR leads on QAOA in all three cases (−6.87, −2.06, −3.19). Random circuits lose in all three and drive the overall result (`results/fairness/independent_comparisons.csv`).

**The limits that belong to it:**

- **QFT is where CANDOR loses most.** With gate-level detection QFT-9 costs +4.50 and QFT-10 +15.00 SWAPs against SABRE. With the default block detection it is +0.50 and +9.50, and from SABRE's placement QFT-10 costs +45.50. QFT and GHZ have no random seed, so they cannot be held out independently.
- **Random circuits are no win:** +0.43 [+0.03, +0.86] SWAPs against SABRE from the same placement with gate-level detection. With block detection no difference can be detected (+0.04 [−0.32, +0.45]), and with 10 qubits it is still a loss (+1.62 [+0.42, +2.93]).
- **44% of the searches hit the budget** (185 of 420, and 183 of 420 with block detection). Those routes have no optimality guarantee.
- **Routing takes 180 times SABRE's median time** [49, 582] with RZZ as one gate, and 251 times [80, 594] with RZZ as CX, RZ, CX. The factor differs widely from circuit to circuit. The earlier figure, 243 [48, 687], was measured with gate-level detection.
- **ESP is too optimistic in 94% of the cases,** though it ranks circuits well (rank correlation 0.94).
- **The ratio of placement gain to routing gain** cannot be told apart between real and synthetic calibrations: 23.7 [14.2, 62.7] against 13.8 [9.9, 21.3] in ESP.
- **Block detection was added after the decomposition test had shown the problem,** and first measured on the same circuits. On 20 new graphs it recovers the lead as well (−10.28 [−12.22, −8.30], and −0.80 [−1.73, +0.25] without it). The idea is Shi et al.'s [R48] and Itoko et al.'s [R2, R3], not ours. Other ways of writing the interaction are still missed.

**The supporting results.**

- **Small circuits, simulation.** On the seven-circuit headline suite, CANDOR inserts fewer or equal
  SWAPs than SABRE at optimization level 0 on all six non-fallback circuits, five strictly fewer, and
  has higher or equal estimated success probability on all six (`results/results.csv`).
- **Where the search finishes.** Across 66 circuit–calibration pairs, A\* completed on 29 and
  exhausted its node budget on 37. Where it completed, CANDOR's median SWAP count is **0.89×**
  SABRE's; where it fell back to greedy, **1.74×** (`results/sabre_swap_correction/corrections.csv`).
  Earlier versions of this report gave 0.83× and 1.69×, before a counting bug was found
  (`KNOWN_ISSUES` K-32).
- **Larger sample, with t|ket⟩ (section 7.8).** On 212 circuits, from the same placement and where the
  search finishes, CANDOR's SWAP count is better / equal / worse than SABRE's on 121 / 130 / 1 pairs and
  t|ket⟩'s on 126 / 123 / 3. The gain is about 5 SWAPs on QAOA and half a SWAP on random circuits
  (`results/expanded_matrix/comparisons.csv`).
- **The comparison with SABRE and t|ket⟩ (section 7.12).** The frozen configuration was run once on 210 circuits that share no QAOA graph and no random circuit with anything used before. From the same placement, on synthetic calibrations,
  CANDOR averages **1.66 fewer SWAPs than SABRE** [−2.33, −1.00] and **3.11 fewer than t|ket⟩** [−3.91, −2.38]. QAOA carries the gain over SABRE (−6.87 [−8.18, −5.60]); on random circuits CANDOR is slightly behind (+0.43 [+0.03, +0.86]).
- **The QAOA lead is not a product of choosing the configuration on similar graphs.** On the development set it was −5.11. An earlier test set could not show this, because 53 of its 60 graphs repeated development graphs.
- **The lead is expensive.** In the frozen configuration CANDOR needs 180 [49, 582] times SABRE's median routing time, and 251 [80, 594] times with RZZ as CX, RZ, CX. With gate-level detection, at the same time per circuit the difference is −1.26 [−1.92, −0.61], and with 5 candidates each −0.90 [−1.62, −0.18].
- **ESP is too optimistic but ranks correctly, with one exception.** Checked against density-matrix simulation it supports every comparison made here except the gain from the noise term in the routing ([`ESP_VALIDATION.md`](ESP_VALIDATION.md)).
- **What drove the earlier overall loss (section 7.9).** Before the fallback was improved on 26 December 2026, CANDOR averaged 3.67 more SWAPs than
  SABRE on the development set. The whole loss sat on the rows where the search did not finish, mostly in the greedy completion
  (`results/fallback_analysis/excess_by_class.csv`).
- **Commutation is the active ingredient.** With the cost function held fixed, turning commutation on
  never made a completed routing worse: fewer SWAPs on 9 of 26 pairs, equal on 17, worse on none
  (`results/week3/benchmark_set.csv`).
- **Structure.** In a controlled sweep holding circuit width and gate count fixed, the fraction of
  commuting gates correlates with CANDOR's advantage: Spearman ρ **+0.63, 95% interval +0.55 to
  +0.70**, 178 circuits (`results/week3/structure_summary.csv`). OBSERVATION, not a demonstrated
  cause.
- **Hardware, the main test.** From the same placement, CANDOR's routes of QAOA circuits scored slightly higher than SABRE's on `ibm_fez`, by the amount the model predicts (section 8.8). With SABRE at 20 trials the data do not show that the saved gates are the cause.
- **Hardware, calibration.** On one place of the chip identical circuits fell from 0.871 to 0.746 in mean Hellinger fidelity within a day, and the calibration did not show it (section 8.9).
- **Hardware, earlier versions.** Across three runs of six circuits on `ibm_fez`, CANDOR scored a higher Hellinger
  fidelity than SABRE in **15 of 18** circuit-run pairs. **7 of 18** had a shot-noise interval
  excluding zero in CANDOR's favour; **1 of 18** excluded zero in SABRE's favour. Only `qaoa_8` was
  ahead in all three runs with every interval excluding zero.
- **The model does not reliably predict the hardware.** Rank correlation between predicted ESP
  advantage and measured hardware difference is **ρ = 0.2571, 95% interval [−1.0000, +1.0000],
  permutation p = 0.6583** over n = 6 circuits (`results/hardware/prediction_check.csv`).
  **Inconclusive.**

**Where this sits in the literature.** Neither mechanism is new. Noise-weighted routing costs come
from Murali et al. (2019) and commutation-aware mapping from Itoko et al. (2020); the search is close
to Zulehner et al. (2019), including the same restriction of candidate SWAPs to the circuit frontier.
What this project adds is a measurement of two things those papers leave open: how much that frontier
restriction actually costs, and whether a clean within-algorithm ablation reproduces the benefit that
cross-algorithm comparisons report. On the second it does not — CANDOR's commutation effect is
smaller than Itoko's reported figure, and section 3.4 gives the reasons.

---

## 2. Motivation and background

A quantum processor does not let every pair of qubits interact. Its **coupling map** is a graph:
two-qubit gates are only possible between connected physical qubits. A circuit written over logical
qubits must therefore be *routed*: SWAP gates are inserted to bring interacting qubits next to each
other. Each SWAP compiles to three CNOT gates on this hardware, so routing overhead is expensive in
both depth and error.

**SABRE** (Li, Ding and Xie, 2019) is Qiskit's production router and the baseline here. It
repeatedly scores candidate SWAPs by how much they reduce the distance of gates at the front of the
circuit, with a decayed lookahead term. It is fast and good, and it is the right thing to be measured
against.

Two things SABRE's default scoring does not use:

1. **Calibration.** Coupler error rates on a real device are not uniform. On `ibm_fez` at the
   21 December calibration the two-qubit error rates ranged over roughly two orders of magnitude, with
   a median of 0.002461 and individual couplers as bad as 0.122049
   (`results/hardware/calibration_compare_day2_execution_vs_day3_execution.json`). A router treating
   all edges as equal will sometimes cross a bad one when a slightly longer path through good
   couplers would be better.
2. **Commutation.** Many two-qubit gates commute. In QAOA, all the $R_{ZZ}$ phase gates commute, so
   they may be executed in any order. A router that insists on program order gives up freedom it does
   not need to give up.

**What is new here is not an algorithm.** A\* routing, noise-weighted costs and commutation-aware
scheduling all exist, and the specific formulations this project uses are published:

- *The search formulation.* We adopt the search formulation of Itoko et al. (Integration, 2020),
  which searches over (layout, blocking-gate set) with a commutation-relaxed dependency graph, and
  extend it with a noise-weighted step cost. The state space is the same as ours.
- *The cost.* A log-fidelity routing cost is established prior art (Murali et al., ASPLOS 2019),
  and Sadlier & Humble (2019) route to minimise the error of data movement. QSteed places a
  product-of-fidelities cost inside SABRE's routing search and runs on hardware. Our cost is of the same family.
- *The heuristic.* Zulehner, Paler & Wille (2019) use max over the layer of $(|p|-1)\cdot 7$, which is
  this project's $\max(d-1)$ scaled by their 7-gate SWAP cost; TOQM (Zhang et al., ASPLOS 2021)
  publishes an admissible max-over-remaining-gates heuristic with an optimality proof, for circuit time
  rather than SWAP count (section 3.8).
- *An A\* heuristic qubit mapper.* MQT QMAP (Wille & Burgholzer) already ships one, pip-installable.
  It is used in this project as the independent reference solver (section 5, docs/OPTIMALITY_CHECK.md).

The contribution is a careful, reproducible measurement of *when the combination helps*, under a
protocol where the comparison is actually fair, with every claim traced to a file and every failure
mode disclosed. Section 3 and `docs/REFERENCES.md` carry the bibliography and its status fields.

---

## 3. Prior work this project builds on, and how it compares

### 3.0 How these papers were read

Two were read directly from their own text, and the figures below are quoted from it: **Zulehner,
Paler and Wille (2019)** and **Itoko, Raymond, Imamichi and Matsuo (2020)**. These matter most,
because CANDOR's search is close to the first and its commutation handling is a weaker version of the
second.

The rest were summarised from abstracts, publisher listings and secondary sources, not full text.
Their figures are attributed claims and should be checked against the originals before being quoted
elsewhere. One carries a known version discrepancy, noted in 3.5.

Separately, on 24 December 2026 every identifier cited anywhere in this repository was resolved against
the arXiv and Crossref metadata records. That pass corrected several years, one author name and one
two-papers-conflated-into-one error, and it is recorded entry by entry in
[docs/REFERENCES.md](REFERENCES.md), which is this project's single bibliography. **Resolving an
identifier confirms the paper is the one named; it confirms nothing about a figure quoted from inside
it.** No paper's full text was read in that pass. On 25 December the records were checked again and
the relevant sections of four papers were read in their own text: Murali et al. 2019 and 2020, QSteed,
and dSABRE.

### 3.1 The six works

| Work | What it contributes | CANDOR's relationship |
|---|---|---|
| **Zulehner, Paler & Wille (2019)**, IEEE TCAD 38(7):1226–1236, July 2019 ([arXiv:1712.04722](https://arxiv.org/abs/1712.04722), 2017) | A\* over layer mappings, max-over-frontier distance heuristic, candidate SWAPs restricted to the current layer | **Closest ancestor.** Same search, heuristic and restriction. Section 3.2 |
| **Li, Ding & Xie (2019)**, ASPLOS '19, 1001–1014 ([arXiv:1809.02573](https://arxiv.org/abs/1809.02573)) | SABRE: bidirectional heuristic search, reverse traversal for the initial mapping, decay term | **The baseline.** Section 3.3 |
| **Itoko, Raymond, Imamichi & Matsuo (2020)**, *Integration* 70:43–50 ([arXiv:1907.02686](https://arxiv.org/abs/1907.02686), 2019); earlier ASP-DAC '19 paper at pp. 191–196 | Commutation rules relaxing gate order, plus Bridge gates as a SWAP alternative | **The commutation mechanism.** CANDOR implements a weaker version and no Bridge gates. Section 3.4 |
| **Murali et al. (2019)**, ASPLOS '19, 1015–1029 ([arXiv:1901.11054](https://arxiv.org/abs/1901.11054)) | Compilation driven by measured calibration data | **The noise mechanism.** Section 3.5 |
| **Tan & Cong (2021)**, IEEE Trans. Comput. 70(9):1363–1373 ([arXiv:2002.09783](https://arxiv.org/abs/2002.09783), 2020) | Benchmarks with known optimal depth; proves layout synthesis NP-complete | **Why optimality claims need conditions.** Section 3.6 |
| **Cowtan et al. (2019)**, TQC 2019 ([arXiv:1902.08091](https://arxiv.org/abs/1902.08091)); **Siraichi, Santos, Collange & Pereira (2018)**, CGO 2018, 113–125 | Architecture-agnostic routing (tket); exact and heuristic qubit allocation | Cowtan et al.: t\|ket⟩ is the second baseline (section 7.8). Siraichi et al.: context. Section 3.7 |

### 3.2 Zulehner, Paler and Wille — the search CANDOR reproduces

**Their logic.** The circuit is partitioned into layers by greedy ASAP scheduling. For each layer, A\*
searches over logical-to-physical mappings; a transition applies a set of SWAPs performable
concurrently. Each SWAP is priced at 7 elementary operations (3 CNOTs plus 4 Hadamards), so $f = g +
h$ with $g$ = 7 × SWAPs so far. Their heuristic is

$$h(\sigma) = \max_{g \in l_i}\left( (|\hat{p}| - 1) \times 7 \right)$$

the **maximum** over the current layer's CNOTs of shortest coupling-path length minus one, plus 4 when
no edge on the path points the required way. They use the maximum rather than the sum because, in
their words, one SWAP can reduce the distance for more than one CNOT, so a sum might overestimate.

**Their restriction.** Expansion is restricted to SWAPs affecting at least one qubit occurring in a
CNOT of the current layer, justified on the grounds that only those qubits influence whether the
successor mapping satisfies the layer's constraints.

**What CANDOR does identically.** The state space, the max-over-frontier heuristic with distance
minus one, and the frontier restriction are the same construction. CANDOR measures distance in SWAP
units rather than elementary operations, and adds the noise term in section 4.2.

**What their paper leaves open, and what this project measured.**

| Open point | What this project did |
|---|---|
| Admissibility is argued informally — no proof or lemma — and their look-ahead variant is deliberately **not** admissible; the paper says it "might lead to an over-estimation" | CANDOR's heuristic is argued admissible (4.3) and the two properties the optimality argument rests on are tested against unrestricted uniform-cost search on ~200 random small instances |
| The paper does **not** claim the restriction is free. It claims only local optimality per layer, and its justification covers compliance of the current layer, not whether a SWAP touching no current-layer qubit could help a later one | CANDOR measures it: on 200 instances across five topologies of 5–9 qubits, the restricted search matched the unrestricted optimum in **200 of 200 cases** (`results/restriction_gap.csv`). Evidence the restriction is cheap on small devices; silent about 68 qubits |
| No node limit, depth limit or fallback appears in the method. The only bound is a one-hour experimental timeout, which makes outcomes depend on machine speed and load | CANDOR replaces the wall-clock bound with a 20,000-node budget and an explicit greedy fallback flagged in every output row, so a budget-exhausted run is never reported as a search result |

**Their reported results, context only.** On IBM QX5 (16 qubits), over RevLib, Quipper and ScaffCC
benchmarks of at most 16 qubits: **24.0% fewer gates and 18.3% lower depth** than IBM's Qiskit mapper
taking the minimum over five runs (27.5% and 22.0% against Qiskit's average), with Qiskit hitting
their one-hour timeout in 10 of 60 cases while their method finished all. Not comparable with
anything here: different device, benchmarks, and gate counts rather than SWAP counts.

### 3.3 Li, Ding and Xie — SABRE, the baseline

**Their logic.** A heuristic search scoring candidate SWAPs by the distance reduction they produce for
front-layer gates, with two refinements: **reverse traversal**, a pass over the reversed circuit whose
resulting mapping becomes the forward pass's initial mapping, giving more weight to gates near the
start; and a **decay** term that slightly increases the cost of SWAPs overlapping recently used
qubits, so the search prefers non-overlapping SWAPs and trades gate count against depth.

**Their reported results.** With the reverse-traversal initial mapping, roughly **10% fewer additional
gates on average** than the prior best-known algorithm given the same initial mapping, and optimal
mappings on small benchmarks. One aggregator page claims up to 91%; that figure was not found in the
paper and is not relied on.

**How CANDOR relates.** SABRE is the comparison, not an input. One consequence matters throughout:
reverse traversal is a method for choosing a *good initial layout*, and the fair protocol here
**removes that advantage deliberately** by giving SABRE CANDOR's layout. Section 6.3 explains why, and
why SABRE with its own layout is always reported too.

### 3.4 Itoko, Raymond, Imamichi and Matsuo — commutation, and the gap to CANDOR

**Their logic.** They formulate Minimum CNOT Gate Mapping and relax the dependency graph with
commutation rules, so gates may be reordered rather than resolved strictly layer by layer — their
stated criticism of approaches like Zulehner's. They use **four commutation rules** over
$\{R_x, R_z, \text{CNOT}\}$, which they state are **complete for rules involving two consecutive
gates** from that set. They also introduce the **Bridge gate**: executing a CNOT across a
distance-two pair without permuting the logical qubits. A Bridge costs four CNOTs against a SWAP's
three, but the Bridge executes the CNOT whereas the SWAP only moves qubits, so the total added CNOT
count is equal; the difference is that a SWAP permutes the mapping and a Bridge does not.

**Their reported results.** On 44 RevLib circuits with ≥10 qubits and ≤50,000 gates, mapped to the
16-qubit `ibmqx3` architecture, against Zulehner et al.'s A\* ("ZPW"):

| Their configuration | Reduction in added gates | **Measured against** |
|---|---|---|
| Full method (commutation + Bridge) | **34.7% average**, range 10.9%–48.8% | Zulehner et al.'s A\* (ZPW) |
| Commutation only, no Bridge | **23.8% average**, range 7.1%–42.1% | Zulehner et al.'s A\* (ZPW) |
| Commutation only, no Bridge | **45.5% average** | **Qiskit's randomized router** |
| Bridge's own contribution | **14.2% average** | **their own Bridge-less variant** |

Every figure above is a reduction against a *named* baseline, and the baselines differ. In particular
the 14.2% is an **internal ablation of their own method**, not a comparison against another group's
router, and the 45.5% is against a weaker baseline than the 23.8%. Quoting any of these without its
baseline misrepresents the paper.

All heuristic runs finished under 15 minutes. They used a trivial initial layout and note a better one
— for instance Li et al.'s reverse traversal — could reduce the counts further.

**CANDOR's equivalent measurement, and it is smaller.** CANDOR's ablation isolates commutation by
holding the cost function fixed and switching only the dependency-graph relaxation. On pairs where
both configurations completed the A\* search and the circuit is non-trivial
(`results/week3/benchmark_set.csv`):

| Cost function | Pairs | Commutation fewer SWAPs | Equal | Worse | Mean reduction | Range |
|---|---:|---:|---:|---:|---:|---|
| Noise-aware | 26 | 9 | 17 | **0** | **8.4%** | 0%–40% |
| Hop-count only | 27 | 10 | 17 | **0** | **9.4%** | 0%–40% |

On the headline suite the effect is larger — median **16.7%**, up to **40%** on `qaoa_8`, where
commutation takes the count from 10 SWAPs to 6 (`results/results.csv`).

**Why CANDOR's figure falls below their 23.8%.** Four differences, three of them real limitations of
this implementation:

1. **CANDOR's commutation rules are a sufficient condition, not a complete one.** They prove four
   rules complete for two consecutive gates over $\{R_x, R_z, \text{CNOT}\}$. CANDOR's are role-based
   (4.4): they find the commutation they can prove and miss the rest. This is the most likely single
   cause and a concrete, testable gap.
2. **No Bridge gates.** CANDOR has no Bridge operation, so the 14.2% they attribute to Bridges is
   simply absent.
3. **Different circuits.** Their 44 circuits have ≥10 qubits and up to 50,000 gates. The circuits here
   are 5–10 qubits with 0–41 two-qubit gates. On circuits this small there is much less to gain:
   **17 of 26 pairs are exactly equal**, because there was no slack for reordering to exploit.
4. **A different comparison.** Theirs is one algorithm against another, bundling commutation with
   their look-ahead scheme and whole formulation. CANDOR's is a within-algorithm ablation with
   everything else fixed, which isolates commutation but cannot produce the same number.

One thing the ablation establishes that a cross-algorithm comparison cannot: **commutation never made
a completed routing worse, on any of the 53 pairs across both cost functions.** That is the behaviour
a sound relaxation should show.

### 3.5 Murali et al. — noise-adaptive compilation

**Their logic.** Compilation decisions driven by measured, spatially and temporally varying
calibration data rather than topology alone: which physical qubits to use, which couplers to cross,
and when.

**Which paper this is.** There are two Murali ASPLOS papers and both contain a log-fidelity objective.
The one that uses it for mapping and routing, and so the one this project cites, is **ASPLOS 2019**,
*Noise-Adaptive Compiler Mappings for Noisy Intermediate-Scale Quantum Computers* ([R7], Eq. 12). The
**ASPLOS 2020** paper ([R8], Eq. 15) uses one to schedule gates around crosstalk, after the SWAPs are
already placed. This was checked in both texts on 25 December 2026; earlier drafts cited 2020.

**Their reported results.** An average **2.9× improvement, up to 18×**, in program success rate over
the IBM Qiskit compiler. The 9× figure that also circulates is from the same paper and is not a
conflict: it is the best case against an optimal compiler that ignores calibration data.

**How CANDOR compares, and why its effect is far smaller by construction.** CANDOR's hardware
differences are of order 0.01–0.03 in Hellinger fidelity (section 8), nowhere near a 2.9×
success-rate improvement. This is mostly not a failure of the mechanism but a consequence of the
design: **Murali et al. are free to choose which physical qubits to use, and that allocation is where
most of the benefit lives.** The fair protocol here pins both routers to the same placement on the
same physical qubits, so the only remaining lever is which couplers the SWAPs cross — a far smaller
effect. CANDOR measures the residual after the largest term has been deliberately held constant. Any
comparison of the two magnitudes that ignores this is meaningless.

### 3.6 Tan and Cong — why optimality claims need conditions

**Their logic.** Benchmarks whose optimal depth is known by construction, so a tool's optimality gap
can be measured rather than estimated; and a proof that layout synthesis is NP-complete, which the
abstract claims as the paper's own result (checked 25 December 2026).

**Their reported results.** Depth optimality gaps averaging **1.5×–12× on a smaller device and 5×–45×
on a larger one**, with Qiskit around 5× and tket around 1.5× on the smaller device. These are depth
gaps, not SWAP-count gaps. The two ranges are in the abstract; the per-tool averages come from
secondary summaries.

**How CANDOR relates.** Their result is why this report never states optimality without its
conditions. CANDOR's own gap measurement is far narrower but direct: on 200 instances of 5–9 qubits
the restricted search matched the unrestricted optimum every time (`results/restriction_gap.csv`).
Their work is the evidence that such a result must not be extrapolated to larger devices, and this
report does not extrapolate it.

### 3.7 Cowtan et al. and Siraichi et al.

Cowtan et al. give an architecture-agnostic routing method implemented in tket, evaluated on two-qubit
gate depth and count. Siraichi et al. formulate qubit allocation with exact and heuristic algorithms.
t|ket⟩ was added as a second baseline on 25 December 2026 (section 7.8). It is not in the pinned
environment, so `reproduce.sh` does not rebuild that comparison. The papers' other relevance is that two-qubit gate depth and count — not total gate
count — are the right things to measure, which is why those columns are reported throughout.

**What the t|ket⟩ compiler paper says about noise** (Sivarajah et al., [R28] in `docs/REFERENCES.md`, read by the
owner). They tried scoring SWAPs by estimated noise while routing. The score could not reliably tell when more
SWAPs would improve fidelity, and minimising SWAPs generally gave better results (their section 7.2). They give
no data for this. Our cost-function experiment (section 7.9) agrees over all circuits, from an independent exact
search, and adds a size and an interval. Noise-aware placement did help them (their sections 7.1 and 9.2.4).

### 3.8 Zhang et al. — TOQM, the nearest exact A\* router

The owner read this paper in full on 25 December 2026 ([R6] in `docs/REFERENCES.md`).

**Their logic.** An A\* search with an admissible heuristic: the maximum over the remaining gates of
$t_{min}(g) + len(g)$, counted in cycles. This is the same kind of bound as CANDOR's. CANDOR counts SWAPs, and
takes the maximum over the gates that are ready now rather than all remaining ones. TOQM's choice was added as an
option (`heuristic="remaining"`) and tested on 25 December 2026. The idea is theirs (section 7.10).

**A different objective.** TOQM minimises total execution time in cycles, which is the depth of the finished
circuit. CANDOR minimises noise-weighted SWAPs and never looks at depth. That is part of the explanation for
CANDOR's depth results (section 7): nothing in its cost asks for a shallow circuit.

**How the optimality arguments compare.**

| Point | TOQM | CANDOR |
|---|---|---|
| Lower bound | Lemma A.1: $h$ is at most the cost of any path to a terminal node | `docs/ADMISSIBILITY.md` 2.1 and 2.2 |
| Admissibility | Lemma 5.1, for $f = g + h$ | The same argument |
| Optimality | Theorem 5.2: finite branching, cost increasing at each step, admissibility | The same conditions, for unrestricted SWAPs at weight 1 |
| Pruning | Equivalence and comparative pruning, supported by an informal argument in Section 4.2 | SWAP candidates are restricted by default. The `optimal` flag is then set to False |
| Reaching a state again by a cheaper path | A closed set and reopening are not discussed | The state is reopened, so admissibility alone is enough for the claim |

The last two rows describe what each project states. They are not evidence that TOQM's result is wrong.

**Reach.** TOQM's exact mode is reported on QFT-6 on a line in under 1 second and QFT-8 on a 2×4 grid in under
30 seconds, with 3-5 qubit benchmarks on a 5-qubit device. For larger circuits it ships an approximate mode
that it states is not optimal. Section 4.6 and `docs/FALLBACK_ANALYSIS.md` compare this with CANDOR's
fallback.

### 3.9 Summary of the comparison

| Mechanism | Source | Their reported effect | CANDOR's measured effect | Verdict |
|---|---|---|---|---|
| A\* with frontier-restricted SWAPs | Zulehner et al. | 24.0% fewer gates than Qiskit, 16-qubit device | Median 0.89× SABRE's SWAPs where the search completes | Reproduces the qualitative result on a different device and metric; adds the restriction-gap measurement their paper leaves open |
| Commutation-aware dependency graph | Itoko et al. | 23.8% fewer added gates than ZPW, commutation alone | Mean 8.4%, median 0%, up to 40%; never worse | **Falls well short.** Rules incomplete, no Bridge gates, far smaller circuits |
| Noise-weighted routing costs | Murali et al. | 2.9× average success-rate gain over Qiskit | Fidelity differences of 0.01–0.03 on hardware | Not comparable: the fair protocol holds qubit allocation fixed, removing the largest term |
| Exact A\* with an admissible heuristic | Zhang et al. (TOQM) | Exact on QFT-6 (line) and QFT-8 (2×4 grid); approximate mode beyond that | Finishes on 60.8% of 424 rows, circuits of 5-10 qubits on a 68-qubit device | Same kind of bound, different objective (circuit time against SWAPs), so results are not comparable |
| Measuring the optimality gap | Tan & Cong | Depth gaps 1.5×–45× for production tools | 0 extra SWAPs on 200 of 200 small instances | Consistent in approach; far smaller scope, not extrapolated |

---

## 4. The CANDOR method

### 4.1 The search

Routing is cast as a shortest-path problem. A **state** is an assignment of logical qubits to physical
qubits (a permutation) together with the set of gates already executed. A **transition** applies one
SWAP on a hardware edge. The search is A\*: it expands the state with the lowest $f = g + h$, where
$g$ is the cost paid so far and $h$ estimates the cost remaining.

### 4.2 The cost function

Each SWAP on the coupler $(u,v)$ costs

$$c(u,v) = 1 + \beta \cdot \varepsilon(u,v)$$

where $\varepsilon(u,v)$ is the reported two-qubit error rate of that coupler. With $\beta = 0$ this
reduces to counting SWAPs. The parameters used in every result here (`results/run-manifest.txt`):

| Parameter | Value |
|---|---|
| β (noise weight) | 10.0 |
| w (heuristic weight) | 1.0 |
| Node budget (`max_nodes`) | 20,000 |
| Time limit | **none.** `time_limit_s` is recorded as `inert`; the node budget is the only bound |
| Region selection | `region=False` — one 68-qubit device for every circuit |

The absence of a time limit matters for reproducibility: a wall-clock bound makes results depend on
machine load, the weakness noted in 3.2. Every non-timing column was verified identical across three
consecutive runs.

### 4.3 The heuristic and its admissibility

$$h(n) = \max_{g \in F} \left( d(\pi(g.q_1), \pi(g.q_2)) - 1 \right)$$

the largest "distance minus one" over the gates at the circuit frontier $F$, where $d$ is hop distance
in the coupling graph.

**Admissibility argument.** One SWAP changes any single gate's qubit distance by at most one hop. A
gate whose qubits are $d$ hops apart therefore needs at least $d-1$ SWAPs before it can execute. Every
SWAP costs at least 1, since $\varepsilon \ge 0$. So $h$ never exceeds the true remaining cost:
$h \le h^*$. The bound is in SWAP-count units and deliberately ignores the noise term, which is what
makes it safe — a tighter admissible bound would be $(d-1)\cdot c_{\min}$.

**What this does and does not give.** With an admissible and consistent heuristic, A\* returns a
least-cost solution **within the model it searches**: a fixed initial placement, the relaxed
dependency graph, and the restricted action set in 4.5. It is **not** global optimality, and a run
that exhausts its budget (4.6) carries no guarantee at all. Consistency is checked empirically, not
proved, against unrestricted Dijkstra on about 200 random small instances.

### 4.4 The commutation-aware dependency graph

Instead of a strict program-order chain, CANDOR builds a graph in which two gates are unordered when
they provably commute. The rules are role-based (`candor/circuit.py`):

| Rule | Example |
|---|---|
| Z-basis diagonal gates commute with each other | $[R_{ZZ}(\gamma), CZ] = 0$, $[CZ, CZ] = 0$, $[P(\lambda), CZ] = 0$ |
| X-basis gates commute along a shared axis | $[R_X(\beta), X] = 0$, $[SX, X] = 0$ |
| Control/target independence | $[CX(c,t), R_Z(c)] = 0$, $[CX(c,t), R_X(t)] = 0$ |

This is a **sufficient condition, not a complete one**: it finds the commutation it can prove and
misses the rest — the safe direction to err, but also the main suspected reason the measured effect
falls short of Itoko et al.'s (3.4). Soundness is pinned by a unitary regression test on every small
benchmark, so a wrong rule would show up as a changed circuit, not a silently wrong answer.

### 4.5 Frontier-restricted candidates

At each expansion the search considers only SWAPs touching a qubit involved in a frontier gate. This
prunes the branching factor hard and is the reason the search is tractable at all — but the action set
is restricted, so "least cost" is relative to that restriction. The measured size of the gap is in
10.3.

### 4.6 The settle phase and the greedy fallback

**Settle phase.** When a frontier gate's qubits become adjacent, the gate executes immediately and
atomically, along with any other gate that has become executable, before the next SWAP is considered.
This keeps the state space over permutations rather than interleavings.

**Greedy fallback.** A bounded fallback is standard practice in this literature: FIDLS, HAIL, TANGO and
Duostra use one, and TOQM ships a separate approximate mode. CANDOR's exists so that the router terminates on instances its budget
cannot search, not as a contribution. If the search expands 20,000 nodes without completing, it stops
and a greedy router finishes by repeatedly moving the nearest executable gate together. Since 26 December 2026 this is
done from the 100 open states with the most two-qubit gates completed, and the cheapest route is kept (section 7.10).
Before that, one state was completed. **A fallback
result is never reported as an A\* result.** Every row carries a `fallback` flag (`results/results.csv`,
`results/week3/benchmark_set.csv`), and fallbacks are excluded from every claim about A\* behaviour.

---

## 5. Verification

Three independent checks run on routed circuits.

**Legality.** `check_routing` confirms every two-qubit gate in the output acts on a physically
connected pair, and that the permutation bookkeeping is consistent.

**Unitary equivalence.** `check_unitary` builds the full unitary of the original and the routed
circuit and compares them up to the final permutation. This is exponential in qubit count, so it runs
**only up to 10 qubits**. Above that it returns an explicit `skipped` status, and a skipped check is
never counted as a pass. In the headline run: 80 passed, 3 not-run, 1 skipped out of 84 rows
(`results/results.csv`, `unitary_check` column).

**The same checks on Qiskit's output.** This matters for fairness. Qiskit's transpiled circuits are
verified to the same standard as CANDOR's, through `check_physical_circuit` and
`check_unitary_transpiled`, against the transpiled circuit rather than an operation schedule.

### What verification caught

Each of these was a real defect the checks or their accompanying tests exposed. Each, left in place,
would have produced a wrong number in this report.

| Defect | Consequence if undetected |
|---|---|
| `assert` statements used for verification are stripped under `python -O` | Checks would silently no-op. Replaced with an explicit exception hierarchy; the suite now runs twice, normally and under `-O` |
| Fidelity evaluation crashed on Qiskit results because the final layout was empty, and those rows were dropped | Qiskit rows would vanish from comparisons, biasing every aggregate |
| A budget-exhausted greedy fallback was reported as a successful A\* result | Greedy results counted as search results — the most damaging error available here. Now flagged per row and excluded from A\* claims |
| The documented device size was 24 qubits; the actual device is 68 | Every statement about device scale would be wrong |
| One backend silently substituted synthetic noise for real calibration data | "Real calibration" wording would have been false. The substitution is now recorded on the hardware object and logged |
| `check_unitary` returned `True` above 10 qubits without checking anything | Unverified circuits counted as verified |
| The Qiskit path returned before any verification ran | A verified CANDOR result tabulated against an unverified Qiskit result |
| Depth was measured inconsistently between methods | Depth comparisons meaningless. All methods now use one ASAP layering |
| Timing was inflated, by an estimated 4–8× (no result file), by memory tracing running in the same pass | Every runtime figure wrong. Timing and memory now run in separate passes |

---

## 6. Experimental setup

### 6.1 Benchmark suite (seeds fixed)

| Set | Contents | Seeds |
|---|---|---|
| Headline suite (7 circuits) | `qaoa_6`, `qaoa_8`, `qaoa_10`, `qft_5`, `qft_6`, `ghz_8`, `rand_8` | one fixed seed each |
| Week 3 benchmark set (34 circuits) | QAOA-8, QAOA-10, QFT-5, QFT-6, plus **30 random circuits** | QAOA graph seeds 2 and 3; random seeds `range(1000, 1030)`, widths cycled over 6, 7, 8, 9, 10 |

Every seed is recorded in the CSV, so any row can be rebuilt.

### 6.2 Devices

| Device | Role | Calibration |
|---|---|---|
| `heavy_hex(3,3)`, **68 qubits** | The simulation device for every simulation result | **Synthetic.** Log-normal coupler errors from a seeded generator. Two samples, seeds **0 and 1**, used as the two "calibration samples" |
| `ibm_fez`, 156 qubits | The hardware device, three runs | Real, read from the backend at submission and execution |
| `fake_brisbane` | Carries usable calibration data | **Feeds no result in this report** — see the flag below |
| `fake_kyoto` | Does **not** carry usable calibration: all 144 couplers report ≥ 0.5 error | A synthetic noise model is substituted onto the real topology, and this is recorded and warned about |

**Flag.** No file under `results/` refers to `brisbane` or `kyoto`. The `fake_brisbane` calibration
appears only in the device-provenance investigation and is selectable in `run_benchmarks.py`, but
**it is not the source of any number in this report**. The simulation "calibration samples" are
synthetic heavy-hex seeds 0 and 1, not device snapshots. This corrects how the setup has sometimes
been described.

### 6.3 The fair protocol

| Column | Setting | Why |
|---|---|---|
| `A*-noise+comm` | CANDOR, β = 10, commutation on, 20,000-node budget | the proposed method |
| `Qiskit-Sabre` | SABRE at **optimization level 0**, with **CANDOR's initial placement** | the fair comparison: same starting layout, routing pass only, no Qiskit optimization passes |
| `Qiskit-Sabre-L1` | SABRE at level 1, Qiskit choosing its own layout | **SABRE with a layout of its own choice.** A separate labelled column. Corrected on 29 December 2026: the default of the pinned Qiskit 2.6.1 is level 2, with 20 trials instead of 5 (`DECISIONS.md` D-102) |
| `Qiskit-Lookahead-L1` | LookaheadSwap at **level 1 only** | it does not terminate under the fair protocol — see below |

Reporting both SABRE columns is mandatory, not optional: level 0 fixes the layout *and* disables
Qiskit's cancellation and commutation passes, so the fair column alone cannot be read as "SABRE's
routing quality". It also removes SABRE's reverse-traversal layout advantage (3.3), a real part of the
published method. Where CANDOR is compared with SABRE at level 1 it loses on some circuits, and section 7
says so.

**LookaheadSwap** runs at level 1 only, completing 7 of 7 rows. At level 0 with CANDOR's layout it was
attempted on one circuit, `qaoa_8`, in two runs; neither had a time limit configured; one was stopped
by hand after 90 s and the other, inside a full benchmark run, after more than 20 minutes, and neither
produced a result. Qiskit's removal of `StochasticSwap` in 2.x and this non-termination together mean
**SABRE is the only Qiskit router that can run the fair protocol at all**. Forced, not chosen.

### 6.4 Ablations

| Method | Noise-aware | Commutation-aware |
|---|---|---|
| `A*-noise+comm` | yes | yes |
| `A*-noise` | yes | no |
| `A*-hop+comm` | no | yes |
| `A*-hop` | no | no |

---

## 7. Simulation results

All **SIMULATION** on the synthetic 68-qubit device. No hardware.

### 7.1 Headline suite, seven circuits

SWAPs inserted (`results/results.csv`):

| Circuit | CANDOR | SABRE L0 (fair) | SABRE L1 (own layout) | CANDOR status |
|---|---:|---:|---:|---|
| qaoa_6 | **5** | 9 | 5 | completed A\* |
| qft_6 | **9** | 13 | 9 | completed A\* |
| ghz_8 | **0** | **0** | 3 | completed A\* |
| qaoa_8 | **6** | 11 | 8 | completed A\* |
| rand_8 | 5 | 6 | **3** | completed A\* |
| qft_5 | **5** | 8 | 5 | completed A\* |
| qaoa_10 | 12 | 20 | **11** | ⚠️ greedy fallback |

Depth and ESP, same file (ESP is a **MODEL PREDICTION**):

| Circuit | CANDOR depth | SABRE L0 | SABRE L1 | CANDOR ESP | SABRE L0 | SABRE L1 |
|---|---:|---:|---:|---:|---:|---:|
| qaoa_6 | **14** | 16 | 15 | **0.662** | 0.590 | 0.651 |
| qft_6 | 72 | 61 | **51** | **0.472** | 0.400 | 0.214 |
| ghz_8 | **8** | **8** | 10 | **0.928** | **0.928** | 0.708 |
| qaoa_8 | **16** | 21 | 18 | **0.588** | 0.436 | 0.296 |
| rand_8 | 29 | 32 | **12** | **0.620** | 0.543 | 0.304 |
| qaoa_10 ⚠️ | 22 | 28 | **21** | **0.529** | 0.377 | 0.250 |
| qft_5 | **46** | **46** | 37 | 0.635 | 0.569 | **0.647** |

Against the **fair** column, CANDOR inserts fewer or equal SWAPs on all six completed circuits — five
strictly fewer, `ghz_8` equal at zero — and has higher or equal ESP on all six. Against **default**
SABRE it ties on `qaoa_6` and `qft_6`, wins on `qaoa_8` and `ghz_8`, and **loses on `rand_8`
(5 vs 3) and `qaoa_10` (12 vs 11)**. `qaoa_10` is a fallback row and carries no A\* guarantee. Before the fallback was
improved (section 7.10) it had 15 SWAPs, depth 17 and ESP 0.490.

`qft_6` deserves attention: on total depth CANDOR is clearly worse (72 against 61), but on
**two-qubit** depth the two tie at 33, so the whole gap is single-qubit rotations, of which CANDOR
emits many more. A real cost, not a measurement artefact.

### 7.2 The benchmark set: 66 circuit–calibration pairs

34 circuits × 2 synthetic calibration samples = 68 rows, less 2 trivial (no two-qubit gates), leaving
**66 comparison pairs** (`results/week3/benchmark_set.csv`, method `A*-noise+comm`).

**These SWAP figures are corrected.** The Qiskit scorer had counted SWAP gates already in a circuit as
SWAPs that SABRE inserted (`KNOWN_ISSUES` K-32). The published values were 20 / 9 / 0, 3 / 1 / 33 and
23 / 10 / 33, with medians 0.8333, 1.6875 and 1.1332. Both sets are in
`results/sabre_swap_correction/corrections.csv`. Predicted ESP was not affected.

| Subset | Pairs | SWAP win / tie / loss vs SABRE | ESP win / tie / loss | Median SWAP ratio |
|---|---:|---|---|---:|
| **A\* completed** | **29** | 15 / 14 / 0 | 22 / 7 / 0 | **0.8889** (n = 25 defined ratios) |
| **A\* fell back to greedy** | **37** | 2 / 1 / 34 | 3 / 0 / 34 | **1.7368** |
| All | 66 | 17 / 15 / 34 | 25 / 7 / 34 | 1.1762 |

**The single most important table in the report.** On these 29 pairs, where the search completes, CANDOR
never loses on SWAPs or on predicted ESP. **On the larger sample of section 7.8 that is no longer exact:**
against the same baseline it is 127 / 124 / 1 on SWAPs and 164 / 82 / 6 on ESP. Where it exhausts its budget it loses on 34 of 37 and inserts
about 74% *more* SWAPs than SABRE. The benefit and the failure mode are both large, and they are
separated by whether the search finished.

Ratios are undefined for 4 pairs where SABRE inserted 0 SWAPs, hence n = 25 rather than 29.

**The search is what earns the wins.** Routing the same 29 pairs with the search switched off gives 2
wins, 8 ties and 19 losses against `Qiskit-Sabre-L0-decay`; with it on, 13 / 16 / 0. On fallback rows
the reverse holds: plain greedy from the start uses fewer SWAPs than search-then-greedy on 27 of 37.
See [`FALLBACK_ANALYSIS.md`](FALLBACK_ANALYSIS.md).

### 7.3 Which circuits the search finished on

From `results/week3/benchmark_set.csv`, rows with `method = A*-noise+comm`:

| | Finished | Fell back |
|---|---|---|
| Rows (including the 2 trivial) | 31 | 37 |
| Two-qubit gate count, range | 0 to 30 | 15 to 41 |
| Logical qubits, range | 5 to 10 | 7 to 10 |
| Families | random 25, qft 4, qaoa 2 | random 35, qaoa 2 |

The transition is **not a clean threshold.** All 4 pairs at 24 two-qubit gates finished and both at 30
finished, while both at 15 and both at 23 fell back, and only 1 of 6 at 28 finished. Nothing above 30
two-qubit gates finished.

### 7.4 Scaling

From `results/week3/scaling_summary.csv`, exact regime, 48 instances over 6–12 qubits: A\* completed
on **24 of 48**. On the completed subset the median SWAP ratio against SABRE is **0.75**; across all
instances, 0.893 (published as 0.873 before K-32). By width, completion falls off sharply: 6 qubits 10 of 12, 8 qubits 9 of 12,
10 qubits 4 of 12, 12 qubits 1 of 12.

The **bounded variant** for 16–30 qubits was dropped: every bounded-regime row shows 0 completed of 6.
Documented as future work, not presented as a result.

### 7.5 The ablation: which mechanism is doing the work

Commutation with the cost function held fixed — repeated from 3.4 because it is a result in its own
right (`results/week3/benchmark_set.csv`, pairs where both configurations completed and the circuit is
non-trivial):

| Cost function | Pairs | Commutation fewer SWAPs | Equal | Worse | Mean reduction |
|---|---:|---:|---:|---:|---:|
| Noise-aware | 26 | 9 | 17 | 0 | 8.4% |
| Hop-count only | 27 | 10 | 17 | 0 | 9.4% |

Small in the median, never negative. On the headline suite it is larger: median 16.7%, and 10 SWAPs
down to 6 on `qaoa_8`.

The grid also shows that the two mechanisms are not substitutes: the commutation effect is about the
same size with and without noise-weighted costs. The noise term was later tested on its own, with a
pre-registered comparison on 212 circuits (section 7.9).

### 7.6 Structure: does commuting-gate fraction predict the advantage?

Both results are **OBSERVATIONS**. The analysis rules, including the bootstrap and the exclusion of
fallback rows, were fixed **before any of these results existed**.

**Controlled sweep** (`results/week3/structure_summary.csv`, `structure_sweep` / `primary`): width and
gate count held fixed while commuting fraction varies. Spearman **ρ = +0.6291, 95% interval +0.5468 to
+0.7015**, 178 circuits / 318 points, 2,000 cluster bootstrap resamples. The cleaner of the two
designs, because family is not free to vary with the predictor.

**Benchmark set** (`results/week3/structure_benchmark_correlation.csv`), flagged in its own file as
**CONFOUNDED: commuting fraction tracks circuit family**:

| Analysis | ρ | 95% interval | Circuits / points |
|---|---:|---|---|
| Pre-registered: A\* completed only | **+0.8610** | +0.5764 to +0.9836 | 13 / 25 |
| All non-trivial circuits, fallback rows kept | **+0.0506** | −0.3300 to +0.4054 | 31 / 62 |

These rows are corrected for K-32 (`results/sabre_swap_correction/corrections.csv`); they were
published as +0.6212 [+0.1862, +0.8895] and −0.0301 [−0.3989, +0.3287]. The larger ρ is not stronger
evidence of a cause: the correction lowered the gain only on random circuits, which sit at the low end
of the commuting range, so it also sharpened the family confound. The controlled sweep above is
unaffected and remains the evidence to cite.

The two disagree, and the reason is in the same file: commuting fraction is almost perfectly nested
inside family — qaoa 1.0, qft 0.3529–0.3733, random 0.0–0.2712 — and the fallbacks are overwhelmingly
the larger random circuits (35 of 37). So the second row is not a refutation of the first; it mixes
greedy-fallback SWAP counts, which are not A\* results, into an A\* claim. Both are reported because
reporting only the favourable one would be selection on the outcome.

**What this supports:** a hypothesis that commutation freedom is where the advantage comes from,
consistent across two designs and with the ablation in 7.5. **What it does not support:** a causal
claim, or any effect size.

### 7.7 Noisy simulation, 21 circuits of 8 qubits or fewer

`results/week3/noisy_simulation.csv` (84 rows = 21 circuits × 2 calibrations × 2 routers) and
`noisy_simulation_summary.csv`. Two quantities, reported **separately and never mixed**:

- **ESP** — MODEL PREDICTION, a product of reported error rates.
- **Hellinger fidelity** — SIMULATION, from Aer with a depolarizing noise model, 8,192 shots, seed 7.
  The depolarizing parameter uses the convention **p = 4e/3**, verified by measurement rather than
  assumed.

| Subset | Metric | Pairs | CANDOR higher | Equal | SABRE higher | Median difference |
|---|---|---:|---:|---:|---:|---:|
| A\* completed | ESP (model) | 26 | **17** | 9 | 0 | +0.018354 |
| A\* completed | Hellinger (simulation) | 26 | 12 | 13 | 1 | 0.0 |
| A\* completed, excluding uninformative rows | Hellinger | 22 | 12 | 9 | 1 | +0.011727 |
| A\* fell back | ESP (model) | 16 | 0 | 0 | **16** | −0.107570 |
| A\* fell back | Hellinger | **0** | — | — | — | not simulated |

The two metrics agree on which router is higher in **21 of 26** completed pairs.

Two cautions. The **13 "equal" Hellinger pairs** are mostly an artefact: QFT circuits started from
$|0\rangle$ produce a near-uniform output distribution, against which Hellinger fidelity cannot
discriminate between routers. The fourth row applies the same threshold used for hardware circuit
selection and drops those, after which the median difference becomes positive. And **no fallback row
was simulated**: a greedy fallback route spread one 8-qubit circuit over 21 physical qubits, making
Aer simulation intractable, so those rows report ESP only and say so.

### 7.8 t|ket⟩, and a larger sample

Added 25 December 2026. 212 circuits (168 distinct problems), two calibration samples each. Added SWAPs,
CANDOR minus baseline, all routers on CANDOR's placement. Intervals resample distinct problems.

| | Fallback rate | Search | vs SABRE (`decay`): W / T / L | Mean [95% CI] | vs t\|ket⟩: W / T / L | Mean [95% CI] |
|---|---|---|---|---|---|---|
| QAOA | 35.8% | finished | 77 / 0 / 0 | −4.62 [−5.16, −4.02] | 76 / 1 / 0 | −5.42 [−6.01, −4.74] |
| | | fallback | 25 / 5 / 13 | −2.40 [−3.92, −0.59] | 31 / 4 / 8 | −3.51 [−5.11, −1.69] |
| Random | 41.0% | finished | 40 / 130 / 1 | −0.36 [−0.50, −0.23] | 46 / 122 / 3 | −0.49 [−0.68, −0.31] |
| | | fallback | 1 / 2 / 120 | +16.78 [+15.22, +18.42] | 1 / 1 / 121 | +13.97 [+12.63, +15.48] |
| All, with QFT | 39.2% | finished | 121 / 130 / 1 | −1.69 [−2.47, −0.83] | 126 / 123 / 3 | −2.02 [−2.91, −1.01] |
| | | fallback | 26 / 7 / 133 | +11.81 [+8.73, +15.13] | 32 / 5 / 129 | +9.44 [+6.62, +12.50] |

- The benefit is concentrated in QAOA, which fits commutation being the mechanism.
- On random circuits SABRE **with its own placement** beats CANDOR even on finished searches: 32 / 70 / 69,
  mean +0.51 [+0.22, +0.80]. The 34-circuit sample could not resolve this.
- t|ket⟩ was expected to be the stronger baseline and was not: SABRE averaged 1.14 fewer added SWAPs.
- Intervals narrowed on 402 of 420 comparisons that could change. Some pooled depth results changed sign,
  because the sample now holds more QAOA and not because it is larger.

Method, checks and every sign change: [`EXPANDED_SAMPLE.md`](EXPANDED_SAMPLE.md).

### 7.9 Where the overall loss comes from, and what the noise term adds

Added 25 December 2026. Simulation, on the same 212 circuits.

**The loss is in the fallback rows** ([`FALLBACK_ANALYSIS.md`](FALLBACK_ANALYSIS.md)). They hold 128% of the
excess over SABRE and 148% of the excess over t|ket⟩. The rows where the search finished hold −28% and −48%.
All of it is on random circuits. The search hands greedy a state with 35% of the two-qubit gates done, although
its open list holds one with 69% done, and greedy then adds 1.32 SWAPs per gate against SABRE's 0.75. Improving
the fallback was the change with the most to gain. Section 7.10 reports it.

**The noise-weighted cost adds little** ([`COST_FUNCTION_EXPERIMENT.md`](COST_FUNCTION_EXPERIMENT.md)). It was
pre-registered as β = 10 against β = 0 with everything else fixed. On QAOA with both searches finished, the
median gain in predicted success is +0.0019 [+0.0007, +0.0039], which meets the rule for "helps". Over all QAOA
rows there is no detectable benefit, because β = 0 finishes more searches: 273 of 418 against 252. **This was measured with the old
fallback.** With the improved one β = 10 is ahead over all rows (section 7.11).

**CANDOR's lead over t|ket⟩ on QAOA does not depend on the noise term.** The mean SWAP difference is −4.73 with
it and −5.61 without.

**A tighter heuristic does not move the boundary** ([`C1_RESULT.md`](C1_RESULT.md)). Pricing each remaining SWAP at
the device's lowest possible cost is still admissible, saves about 5% of the states, and finishes 255 searches of
418 instead of 252.

### 7.10 The improved fallback, and the frozen comparison

Added 26 December 2026. Simulation, same 212 circuits. This is engineering on the fallback and not a contribution.

Five rules for choosing the hand-over state were pre-registered and tested, alone and with a tighter search bound that
follows TOQM's idea ([`FALLBACK_EXPERIMENT.md`](FALLBACK_EXPERIMENT.md)). The best one completes the 100 most advanced
open states greedily and keeps the cheapest route. It costs 10% more routing time and does not touch finished searches.
The tighter bound is valid, but adds nothing on top. The frozen configuration uses the new rule and the original bound
([`FREEZE_v0.2.md`](FREEZE_v0.2.md)).

Added SWAPs, CANDOR minus baseline, mean [95% CI] and W / T / L:

| Rows | Pairs | SABRE, CANDOR's placement | t\|ket⟩, CANDOR's placement |
|---|---|---|---|
| All, before the change | 418 | +3.67 [+1.91, +5.77] | +2.53 [+0.87, +4.43] |
| **All, frozen** | 418 | **−1.31 [−2.08, −0.41]**, 212 / 150 / 56 | **−2.45 [−3.16, −1.67]**, 252 / 139 / 27 |
| Search finished | 252 | −1.69 [−2.47, −0.83], 121 / 130 / 1 | −2.02 [−2.91, −1.01], 126 / 123 / 3 |
| Fallback, frozen | 166 | −0.72 [−2.00, +0.70], 91 / 20 / 55 | −3.10 [−4.15, −1.93], 126 / 16 / 24 |
| QAOA, frozen | 120 | −5.11 [−5.89, −4.46], 117 / 3 / 0 | −6.02 [−6.93, −5.31], 118 / 2 / 0 |
| Random, frozen | 294 | +0.26 [−0.16, +0.71], 91 / 147 / 56 | −0.99 [−1.38, −0.63], 130 / 137 / 27 |
| Random, 10 qubits, frozen | 60 | **+2.58 [+1.12, +4.17]**, 14 / 11 / 35 | −0.50 [−1.57, +0.65], 31 / 15 / 14 |

- **The gain over SABRE comes from QAOA.** On random circuits as a group no difference is detectable, and the
  10-qubit ones still lose.
- **It depends on the shared placement.** Against SABRE on its own placement CANDOR averages +0.90 [−0.03, +1.93] over
  all pairs, and +2.62 [+1.98, +3.32] on random circuits.
- **The routers do not spend equal effort,** and SABRE is compared here with its weaker level-0 heuristic when it uses its own placement. Section 7.11 repairs both.
- **The rule was chosen and is reported on the same circuits,** so this is the development set. Section 7.11 has the fresh test set, which is the headline.

### 7.11 The fairness checks: effort, a fresh test set, placement

**Section 7.12 replaces the headline of this section** (27 December 2026): most QAOA graphs of this test set repeat development graphs, and all ESP values here use synthetic calibrations.

Added 26 December 2026. Simulation. Rules committed before the runs, and all results: [`FAIRNESS_EXPERIMENTS.md`](FAIRNESS_EXPERIMENTS.md) and
[`FAIRNESS_TABLES.md`](FAIRNESS_TABLES.md).

**A fresh test set.** The configuration was fixed on the 212 circuits of section 7.10, then run once on 212 circuits with new seeds and two new
calibrations. The two QFT circuits have no seed and repeat, and 53 of the 60 QAOA graphs repeat a structure. Added SWAPs, CANDOR minus baseline, all from CANDOR's placement:

| CANDOR's placement for all | Pairs | vs SABRE: W / T / L | mean [95% CI] | vs t\|ket⟩: W / T / L | mean [95% CI] |
|---|:---:|:---:|:---:|:---:|:---:|
| All pairs | 420 | 214 / 136 / 70 | −1.33 [−2.09, −0.45] | 253 / 123 / 44 | −2.37 [−3.06, −1.57] |
| Search finished | 243 | 124 / 113 / 6 | −1.67 [−2.33, −0.93] | 132 / 109 / 2 | −1.98 [−2.72, −1.15] |
| Fallback | 177 | 90 / 23 / 64 | −0.86 [−2.22, +0.65] | 121 / 14 / 42 | −2.90 [−4.05, −1.64] |
| QAOA | 120 | 118 / 2 / 0 | −5.41 [−6.62, −4.56] | 118 / 1 / 1 | −5.94 [−7.21, −5.00] |
| Random | 296 | 92 / 134 / 70 | +0.35 [−0.05, +0.78] | 131 / 122 / 43 | −0.90 [−1.31, −0.52] |
| Random, 10 qubits | 60 | 8 / 27 / 25 | +2.18 [+0.90, +3.67] | 17 / 24 / 19 | +0.05 [−1.17, +1.25] |

The gap to the development set is −0.02 SWAPs [−1.18, +1.18] against SABRE and +0.08 [−0.98, +1.18] against t|ket⟩. No selection bias
is detectable, but one of about 1 SWAP cannot be excluded.

**The same comparison under other conditions:**

| CANDOR minus SABRE, added SWAPs per circuit | Fresh test set, 420 pairs | Development set, 418 pairs |
|---|---:|---:|
| Same placement, SABRE at its 5 trials (**headline**) | −1.33 [−2.09, −0.45] | −1.31 [−2.08, −0.41] |
| Same placement, same time per circuit | −1.03 [−1.80, −0.15] | −1.05 [−1.85, −0.12] |
| Same placement, 5 candidates each | −0.68 [−1.55, +0.34] | −0.72 [−1.59, +0.28] |
| **Each from its own placement** | +2.30 [+1.56, +3.19] | +2.01 [+1.21, +2.95] |
| Each from its own placement, SABRE with Qiskit's level-0 heuristic | +1.21 [+0.46, +2.11] | +0.90 [−0.03, +1.93] |
| Both from SABRE's placement | +0.21 [−0.26, +0.76] | +0.21 [−0.21, +0.70] |
| Random circuits, same placement | +0.35 [−0.05, +0.78] | +0.26 [−0.16, +0.71] |
| Random circuits with 10 qubits, same placement | +2.18 [+0.90, +3.67] | +2.58 [+1.12, +4.17] |

- **Effort.** CANDOR's time goes into the search, so its routing time is the same with 1 or 100 completed routes: a median of 0.52 s against SABRE's 2.1 ms,
  a factor of 244. SABRE gains 0.27 SWAPs from 5 to 100 trials and almost nothing from the 119,000 trials that fill CANDOR's time. So CANDOR stays
  ahead at equal time, and at 5 candidates each its lead is not resolved. t|ket⟩ has only a lookahead setting, and CANDOR is ahead of it at every effort.
- **Placement.** SABRE's placement is better for both routers: it saves CANDOR 2.09 SWAPs and SABRE 3.63. It also takes away our average routing advantage, which shrinks by
  1.54 [+0.96, +2.11]. From SABRE's placement CANDOR still wins on QAOA (−1.26 [−1.70, −0.64]) and loses on random circuits (+0.80 [+0.37, +1.26]).
  This confirms the earlier decomposition in one point: the placement is the largest part of the gap to SABRE at level 1. It does not confirm its shares.
- **Predicted success points the other way.** Each from its own placement, CANDOR's is 0.1348 higher [+0.1093, +0.1597]. SABRE does not look at error rates.
- **Error data.** A placement scored by expected fidelity, which is the idea of Sivarajah et al. [R28] and Murali et al. [R7], gains 0.1634 in predicted success from
  the error rates [+0.1498, +0.1768]. t|ket⟩'s own noise-aware placement gains 0.0685 [+0.0530, +0.0874]. The noise term in the routing cost gains 0.0203
  [+0.0142, +0.0264] and costs 0.28 SWAPs. On the development set it gained 0.0060 [+0.0038, +0.0085]. **ESP uses the same error rates that these methods
  see,** so this is a statement about the model and not about hardware. The scored placement is not part of the frozen configuration.

### 7.12 The central result: placement against routing

Added 27 December 2026. **Simulation.** Plans committed before the runs: [`INDEPENDENT_TEST_SET.md`](INDEPENDENT_TEST_SET.md) and [`REAL_CALIBRATION.md`](REAL_CALIBRATION.md). The ESP values are checked in [`ESP_VALIDATION.md`](ESP_VALIDATION.md).
This section replaces the headline of section 7.11, which stays as the record of the first test set.

**An independent test set.** In the test set of section 7.11, 53 of the 60 QAOA graphs repeated a development graph. The new one has 60 QAOA graphs and 150 random circuits, on two new synthetic calibrations. Each was compared with everything the project had
routed before, also with renamed qubits, and no duplicate is left. **QFT and GHZ have no random seed, so they cannot be held out.** They were run separately and count as development results. The selection-bias check covers QAOA and random circuits only,
and the lead over SABRE comes from QAOA, where it can be tested.

**Where error rates help.** The error rates here are the ones IBM reported for two devices:

| Gain | Device | Pairs | Predicted success (ESP) | Simulated fidelity | Added SWAPs |
|---|---:|---:|---:|---:|---:|
| Placement: scored by fidelity − greedy placement in use | Both | 420 | +0.0359 [+0.0296, +0.0432] | +0.0351 [+0.0288, +0.0424] | −0.40 [−0.68, −0.14] |
| Placement: scored by fidelity − greedy placement in use | `ibm_fez` | 210 | +0.0340 [+0.0277, +0.0410] | +0.0304 [+0.0236, +0.0378] | −0.20 [−0.50, +0.10] |
| Placement: scored by fidelity − greedy placement in use | `ibm_kingston` | 210 | +0.0377 [+0.0275, +0.0498] | +0.0397 [+0.0298, +0.0510] | −0.60 [−1.00, −0.24] |
| Placement: scored with − without error rates | Both | 420 | +0.0535 [+0.0451, +0.0632] | +0.0484 [+0.0406, +0.0571] | +0.30 [+0.08, +0.52] |
| Placement: scored with − without error rates | `ibm_fez` | 210 | +0.0730 [+0.0633, +0.0840] | +0.0638 [+0.0553, +0.0729] | +0.39 [+0.07, +0.70] |
| Placement: scored with − without error rates | `ibm_kingston` | 210 | +0.0339 [+0.0247, +0.0455] | +0.0330 [+0.0239, +0.0438] | +0.22 [−0.03, +0.47] |
| Routing: β = 10 − β = 0 | Both | 420 | +0.0015 [+0.0006, +0.0025] | +0.0005 [−0.0011, +0.0019] | +0.12 [+0.05, +0.21] |
| Routing: β = 10 − β = 0 | `ibm_fez` | 210 | +0.0011 [−0.0003, +0.0025] | +0.0005 [−0.0016, +0.0026] | +0.16 [+0.06, +0.28] |
| Routing: β = 10 − β = 0 | `ibm_kingston` | 210 | +0.0019 [+0.0008, +0.0031] | +0.0004 [−0.0013, +0.0020] | +0.09 [+0.00, +0.18] |

- **What the placement rows compare.** Neither placement ignores the calibration. The greedy one uses it in a coarse way: the first qubit goes to the best-connected site with the lowest *mean* two-qubit error around it, and equal distances are settled the same way. On `ibm_fez` 45 qubits are equally well connected, so the errors choose where it starts. The scored one uses the error of *every single coupler*.
  So "scored − greedy" is fine-grained against coarse use of the calibration. **"Scored with − without error rates" is the comparison of calibration with none,** and it is the larger one. It slightly understates the effect, because in 22 of 420 cases the version without error rates picked the greedy placement, which had seen them (`results/hardware_v3/greedy_use.json`). Neither placement uses readout errors, T1 or T2.
- **At the placement** the gain is clear on both devices and in both measures. Scoring placements by expected fidelity is the idea of Sivarajah et al. [R28] and Murali et al. [R7]. **It is not ours,** and it is not part of the frozen configuration.
- **The size of the placement gain depends on the device and on the day.** The two calibrations above are stored snapshots. On the eight daily calibrations from 20 to 27 December 2026, the gain in ESP on 59 QAOA circuits was +0.0095 to +0.1080 on `ibm_fez` and only +0.0020 to +0.0071 on `ibm_kingston` ([`REAL_CALIBRATION.md`](REAL_CALIBRATION.md), section 11).
- **In the routing cost** the gain is +0.0015 [+0.0006, +0.0025] in ESP and +0.0005 [−0.0011, +0.0019] in simulated fidelity, which cannot be told from zero.
- **The ratio** is 23.7 [14.2, 62.7] in ESP. In simulated fidelity there is no number, because the routing gain may be zero. The placement gain is at least 18 times larger. ESP is the measure that overstates the β gain, so the second statement is the safer one.
- **On synthetic calibrations,** same circuits, ESP gives +0.1050 [+0.0854, +0.1252] and +0.0076 [+0.0049, +0.0104], a ratio of 13.8 [9.9, 21.3]. **The two ratios cannot be told apart:** their intervals overlap. The single gains are larger there because the coupler errors are several times larger. This is not the whole reason: the scored placement removes
  38.1% of the expected errors there, 40.1% on `ibm_kingston` and 19.8% on `ibm_fez`.

**Who is ahead depends on the placement, and on the family.** On synthetic calibrations:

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

On the calibrations of `ibm_fez` and `ibm_kingston` the pattern is similar, except that random circuits from CANDOR's placement are level instead of a small loss:

| Starting placement | Circuits | Added SWAPs, CANDOR − SABRE | Predicted success (ESP) | Simulated fidelity |
|---|---:|---:|---:|---:|
| Both from CANDOR's | All | −2.08 [−2.73, −1.44] | +0.0158 [+0.0119, +0.0199] | +0.0179 [+0.0121, +0.0238] |
| Both from CANDOR's | QAOA | −7.25 [−8.63, −5.97] | +0.0457 [+0.0385, +0.0534] | +0.0662 [+0.0573, +0.0757] |
| Both from CANDOR's | Random | −0.01 [−0.34, +0.35] | +0.0038 [+0.0011, +0.0065] | −0.0014 [−0.0055, +0.0024] |
| Both from SABRE's | All | −0.11 [−0.54, +0.29] | +0.0034 [+0.0009, +0.0061] | +0.0010 [−0.0027, +0.0049] |
| Both from SABRE's | QAOA | −2.14 [−2.96, −1.47] | +0.0160 [+0.0114, +0.0213] | +0.0195 [+0.0132, +0.0258] |
| Both from SABRE's | Random | +0.70 [+0.33, +1.14] | −0.0017 [−0.0044, +0.0009] | −0.0063 [−0.0106, −0.0024] |
| Each from its own | All | +1.07 [+0.36, +1.76] | +0.0362 [+0.0250, +0.0477] | +0.0293 [+0.0179, +0.0407] |
| Each from its own | QAOA | −3.71 [−4.75, −2.80] | +0.0623 [+0.0487, +0.0764] | +0.0704 [+0.0579, +0.0834] |
| Each from its own | Random | +2.98 [+2.37, +3.64] | +0.0257 [+0.0116, +0.0405] | +0.0128 [−0.0015, +0.0275] |

- From its own placement CANDOR is ahead, from SABRE's the average difference cannot be detected, and with own placements SABRE adds fewer SWAPs.
- **"From a strong placement the routing method makes no difference" would be wrong.** From SABRE's placement CANDOR still leads on QAOA and still loses on random circuits. The two cancel in the average. The QAOA lead shrinks from −6.87 to −2.06.
- SABRE's placement changes CANDOR's SWAPs by −1.65 [−2.19, −1.13] and SABRE's by −3.34 [−3.79, −2.89]. For QAOA routed by CANDOR it is the worse one (+1.13 [+0.65, +1.61]).

**The comparison with SABRE and t|ket⟩** on the independent test set, synthetic calibrations, all from CANDOR's placement:

| CANDOR's placement for all | Pairs | vs SABRE: W / T / L | mean [95% CI] | vs t\|ket⟩: W / T / L | mean [95% CI] |
|---|:---:|:---:|:---:|:---:|:---:|
| All pairs | 420 | 199 / 145 / 76 | −1.66 [−2.33, −1.00] | 244 / 128 / 48 | −3.11 [−3.91, −2.38] |
| Search finished | 235 | 107 / 125 / 3 | −1.40 [−1.80, −1.04] | 117 / 116 / 2 | −1.91 [−2.41, −1.44] |
| Fallback | 185 | 92 / 20 / 73 | −1.98 [−3.40, −0.57] | 127 / 12 / 46 | −4.63 [−6.20, −3.21] |
| QAOA | 120 | 112 / 8 / 0 | −6.87 [−8.18, −5.60] | 112 / 8 / 0 | −8.64 [−10.34, −6.99] |
| Random | 300 | 87 / 137 / 76 | +0.43 [+0.03, +0.86] | 132 / 120 / 48 | −0.90 [−1.33, −0.48] |
| Random, 10 qubits | 60 | 9 / 21 / 30 | +2.75 [+1.38, +4.15] | 21 / 17 / 22 | +0.27 [−0.92, +1.43] |

And with SABRE under every condition:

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

- **Did the QAOA lead survive?** Yes. The gap to the development set is −1.76 [−3.19, −0.24], so the lead is larger here. The graphs are denser. In relative terms the saving is −42.1% here and −36.3% there. On the 10 cubic graphs that development did not contain it is −5.95 [−7.65, −4.45].
- **Random circuits are now a small loss.** On the first test set the interval contained 0.
- **Effort.** With gate-level detection, as in this section, CANDOR takes a median of 0.43 s and SABRE 1.8 ms, a factor of 243, and 523 for the means. CANDOR is Python and SABRE is compiled, and how much that explains was not measured.
  **Measured again in the frozen configuration on 30 December 2026:** a factor of 180 [49, 582] with RZZ as one gate and 251 [80, 594] with RZZ as CX, RZ, CX ([`DECOMPOSED_RZZ.md`](DECOMPOSED_RZZ.md), section 13). The intervals are wide and overlap, so the change of the factor cannot be told from chance. Pair by pair, block detection makes CANDOR more than twice as slow on 92 and 114 of the 420 pairs, mostly very fast ones, because finding the blocks takes about 0.9 ms.
- **The search did not finish on 185 of 420 pairs** (44%). Those routes have no A\* guarantee.

**What commutation contributes.** The same router with the gates in strict program order:

| Rows | CANDOR minus SABRE | The same without commutation |
|---|---:|---:|
| All pairs | −1.66 [−2.33, −1.00] | +1.15 [+0.72, +1.63] |
| QAOA | −6.87 [−8.18, −5.60] | +1.75 [+0.72, +2.88] |
| Random | +0.43 [+0.03, +0.86] | +0.91 [+0.49, +1.39] |
| Random, 10 qubits | +2.75 [+1.38, +4.15] | +3.55 [+2.05, +5.12] |

Commutation saves 2.81 SWAPs per circuit [−3.66, −2.06], almost all of it on QAOA (−8.62 [−10.89, −6.65]). Without it CANDOR has no lead over SABRE. The rules recognise an RZZ interaction written as one gate, and not the same interaction written
as CX, RZ, CX (section 4.4).

**Four lines of evidence on placement against routing:**

| Evidence | What it says | Kind |
|---|---|---|
| Three layout conditions, above | Changing the placement moves the comparison with SABRE by +1.69 [+1.25, +2.14] SWAPs, more than the lead itself | Simulation, 420 pairs |
| Error rates at the placement and in the routing, above | The placement gains, the routing does not detectably | Simulation, 420 pairs, real calibrations |
| Decomposition of the gap to SABRE at level 1 | Layout about 65%, optimisation passes 25%, SABRE's heuristic 10% (`results/sabre_matrix/SUMMARY.md`) | Simulation, 29 finished pairs |
| The authors of t\|ket⟩ [R28] | Noise-aware placement helped on hardware. Scoring SWAPs by noise was tried and not kept, without published data | Published, qualitative |

**All four agree on the order,** placement before routing. They do not agree on a size, because they measure different things: the first and third count SWAPs, the second and fourth are about noise. The 10% stands for SABRE's heuristic and not for routing in general.

### 7.13 RZZ written as CX, RZ, CX

SIMULATION, synthetic calibrations. Plan and decision rule were committed before the run: [`DECOMPOSED_RZZ.md`](DECOMPOSED_RZZ.md). All circuits of the independent test set, with each RZZ written as CX, RZ, CX. **Gate-level detection,** the only one that existed at the time. Added SWAPs, CANDOR minus SABRE:

| Starting placement | Circuits | RZZ as one gate | RZZ as CX, RZ, CX |
|---|---|---:|---:|
| Both from CANDOR's | QAOA | −6.87 [−8.18, −5.60] | −0.89 [−1.54, −0.17] |
| Both from CANDOR's | Random | +0.43 [+0.03, +0.86] | +0.43 [+0.01, +0.89] |
| Both from SABRE's | QAOA | −2.06 [−2.82, −1.40] | +1.00 [+0.38, +1.69] |
| Both from SABRE's | Random | +0.86 [+0.44, +1.35] | +0.87 [+0.45, +1.37] |
| Each from its own | QAOA | −3.19 [−4.20, −2.29] | +2.79 [+1.76, +3.92] |
| Each from its own | Random | +3.63 [+2.89, +4.46] | +3.90 [+3.10, +4.74] |

- **The QAOA lead collapses:** 13% [2%, 24%] of it is left from CANDOR's placement. From the other two placements SABRE is ahead.
- **Only CANDOR with commutation is affected.** The second version costs it 6.02 [+4.44, +7.79] SWAPs on QAOA, and SABRE 0.04 [+0.00, +0.12]. What is left comes from CX gates that share a control.
- **Against t|ket⟩** the QAOA lead goes from −8.64 [−10.34, −6.99] to −2.63 [−3.41, −1.93].
- **Recognising the block brings the lead back:** −6.88 [−8.21, −5.59] on QAOA against SABRE and −1.96 [−2.61, −1.35] over all pairs. This follows Shi et al. [R48] and Itoko et al. [R2, R3] and is not new. It finds this one form only.

**Block detection is the default since 28 December 2026** (`DECISIONS.md` D-95). **The order matters and is disclosed:** it was written after the test above had shown the limit of gate-level detection, and first validated on the same test set. It was not planned. A slice of 20 new QAOA graphs, compared with 738 earlier ones, was then run once:
the lead is −10.28 [−12.22, −8.30] on the decomposed circuits, 100% [100%, 101%] of the lead with RZZ as one gate. Gate-level detection keeps 8% [−2%, 18%].

**The central table.** Added SWAPs per circuit, CANDOR minus SABRE or t|ket⟩ from CANDOR's placement, and below it the other placements:

| Circuits | Detection | QAOA, against SABRE | Random | QAOA and random | QAOA, against t\|ket⟩ |
|---|---|---:|---:|---:|---:|
| RZZ as one gate | Gate-level | −6.87 [−8.18, −5.60] | +0.43 [+0.03, +0.86] | −1.66 [−2.33, −1.00] | −8.64 [−10.34, −6.99] |
| RZZ as CX, RZ, CX | Gate-level | −0.89 [−1.54, −0.17] | +0.43 [+0.01, +0.89] | +0.05 [−0.34, +0.46] | −2.63 [−3.41, −1.93] |
| RZZ as CX, RZ, CX | **Blocks** (default) | −6.88 [−8.21, −5.59] | +0.00 [−0.35, +0.38] | −1.96 [−2.61, −1.35] | −8.62 [−10.34, −6.97] |

| Starting placement | Circuits | RZZ as CX, RZ, CX, blocks found |
|---|---|---:|
| Both from CANDOR's | QAOA | −6.88 [−8.21, −5.59] |
| Both from CANDOR's | Random | +0.00 [−0.35, +0.38] |
| Both from SABRE's | QAOA | −2.09 [−2.88, −1.42] |
| Both from SABRE's | Random | +0.70 [+0.34, +1.12] |
| Each from its own | QAOA | −3.20 [−4.21, −2.33] |
| Each from its own | Random | +3.47 [+2.78, +4.20] |

- **From SABRE's placement and from own placements the QAOA lead holds too.** Random circuits stay a loss in both.
- **At equal time per pair** the lead over SABRE is −6.28 [−7.44, −5.17] on QAOA and −1.62 [−2.26, −1.02] over all pairs.
- **With RZZ as one gate the default changes random and QFT circuits as well,** because 128 of the 150 random circuits and all QFT circuits contain a CX, RZ, CX block. Random circuits go from +0.43 [+0.03, +0.86] to +0.04 [−0.32, +0.45]. QAOA circuits contain none, and all 120 pairs give the same route as before.

---

## 8. Hardware results on `ibm_fez`

All **HARDWARE** unless a row says otherwise. Six circuits, both routers, 4,000 shots per circuit, one
job per run, three runs. Fidelity is Hellinger fidelity of the measured counts against the exact
noiseless ideal distribution.

### 8.1 The three runs

| Run | Job ID | Submitted (UTC) | Executed (UTC) | Calibration at submission vs execution |
|---|---|---|---|---|
| 1 | `dcing41kg2os73eju370` | 2026-12-18 18:14:39 | 18:14:42 – 18:15:00 | identical, 0 of 352 changed |
| 2 | `dcj6uue3bgfs73dols90` | 2026-12-19 11:50:16 | 12:02:24 – 12:02:42 | **338 of 352 two-qubit values changed** |
| 3 | `dckkn6hkg2os73emh2v0` | 2026-12-21 15:53:58 | 15:54:03 – 15:54:21 | identical, 0 of 352 changed |

Each job cost 15 QPU-seconds. That number was copied by hand from IBM's job record into `docs/HARDWARE_LOG.md`, and no result file holds it. Every executed circuit passed three checks against IBM's own record of
what ran: router identity, bit-order mapping, and a noiseless replay reproducing the ideal
distribution at fidelity 1.0. On every run the two routers used **identical physical qubits and
couplers** as each other; they differ only in how many two-qubit gates they place and in what order.

**Qubit layouts used** (`*_resources.json`):

| Run | Physical qubits, union over the six circuits |
|---|---|
| 1 and 2 | 80, 87, 97, 103, 104, 105, 106, 107, 108, 117, 124, 125, 140 |
| 3 | 100, 101, 102, 103, 116, 120, 121, 122, 123, 124, 136, 140, 141 |

Only qubits 103, 124 and 140 are common to both layouts.

### 8.2 What each pair of runs can and cannot show

**Runs 1 and 2 are the same routed circuits.** The reported two-qubit errors were identical at both
submissions, so routing was identical. But `ibm_fez` published a recalibration between run 2's
submission and its execution, so run 2 **executed** under re-measured two-qubit errors. Run 2 is a
repeat of the same circuits under different execution conditions — **not** a re-routing on new
calibration.

**Run 3 re-routed on new data.** Against run 2's execution values, 342 of 352 reported CZ errors
changed, including all ten couplers the earlier circuits used. Routing responded: eight of the twelve
routings changed in SWAP count or depth. But the greedy placement also moved the job to a different
region of the device.

**Run 3 therefore changed the calibration and the layout at the same time.** No difference between
runs 2 and 3 can be attributed to one rather than the other. A design weakness, stated plainly:
separating them would require routing the same circuits onto the old layout under the new
calibration, which was not done.

### 8.3 Per-circuit results

CANDOR minus SABRE, per run. **Every interval covers shot noise only, within one job.** It excludes
run-to-run variation, device drift and layout change. The spread columns give the change between
consecutive runs, also shot noise only.

| Circuit | Run 1 | Run 2 | Run 3 | Run 2 − run 1 | Run 3 − run 2 |
|---|---|---|---|---|---|
| `qaoa_8` | **+0.027125** [+0.015357, +0.038893] | **+0.055483** [+0.042869, +0.068097] | **+0.013563** [+0.002509, +0.024617] | +0.028358 [+0.011108, +0.045608] | −0.041920 [−0.058691, −0.025149] |
| `rand_6_s1000` | **+0.047386** [+0.033701, +0.061071] | +0.010499 [−0.002573, +0.023571] | +0.010901 [−0.002800, +0.024602] | −0.036887 [−0.055813, −0.017961] | +0.000402 [−0.018535, +0.019339] |
| `rand_6_s1005` | +0.008139 [−0.012188, +0.028466] | **+0.032626** [+0.012095, +0.053157] | +0.018821 [−0.000196, +0.037838] | +0.024487 [−0.004404, +0.053378] | −0.013805 [−0.041791, +0.014181] |
| `qaoa_6` | −0.003245 [−0.012679, +0.006189] | +0.005634 [−0.003807, +0.015075] | +0.004939 [−0.003059, +0.012937] | +0.008879 [−0.004468, +0.022226] | −0.000695 [−0.013068, +0.011678] |
| `rand_8` | −0.009785 [−0.023218, +0.003648] | +0.004125 [−0.010081, +0.018331] | +0.010884 [−0.004241, +0.026009] | +0.013910 [−0.005642, +0.033462] | +0.006759 [−0.013992, +0.027510] |
| `rand_7_s1006` | **+0.030751** [+0.015237, +0.046265] | **+0.085516** [+0.068543, +0.102489] | **−0.170044** [−0.190897, −0.149191] | +0.054765 [+0.031770, +0.077760] | **−0.255560** [−0.282447, −0.228673] |

Bold marks an interval excluding zero. Per-router fidelities:

| Circuit | CANDOR, run 1 → 2 → 3 | SABRE, run 1 → 2 → 3 |
|---|---|---|
| `qaoa_6` | 0.953067 → 0.955037 → 0.967223 | 0.956312 → 0.949403 → 0.962284 |
| `qaoa_8` | 0.946163 → 0.947598 → 0.951561 | 0.919038 → 0.892115 → 0.937998 |
| `rand_8` | 0.885700 → 0.884892 → 0.879259 | 0.895485 → 0.880767 → 0.868375 |
| `rand_6_s1000` | 0.915546 → 0.907924 → 0.895464 | 0.868160 → 0.897425 → 0.884563 |
| `rand_6_s1005` | 0.705657 → 0.698147 → 0.775298 | 0.697518 → 0.665521 → 0.756477 |
| `rand_7_s1006` | 0.870781 → 0.871517 → **0.437859** | 0.840030 → 0.786001 → **0.607903** |

### 8.4 Summary counts

Counted directly from the three `_fidelity.csv` files, denominators checked:

- CANDOR's point estimate higher in **15 of 18** circuit-run pairs — run 1: 4 of 6, run 2: 6 of 6,
  run 3: 5 of 6. SABRE's higher in the other 3: `qaoa_6` run 1, `rand_8` run 1, `rand_7_s1006` run 3.
- Interval excluding zero **in CANDOR's favour: 7 of 18** — `qaoa_8` all three runs, `rand_6_s1000`
  run 1, `rand_7_s1006` runs 1 and 2, `rand_6_s1005` run 2.
- Interval excluding zero **in SABRE's favour: 1 of 18** — `rand_7_s1006`, run 3.
- The remaining **10 of 18** have intervals containing zero: no difference detectable above shot noise.

A higher point estimate is not a measured difference. Of the 15, eight have intervals containing zero
before run-to-run variation is even counted.

**No significance test across circuits is reported.** The pairs are not independent: 12 of the 18 are
two runs of the same routed circuits, and the other 6 differ from them in calibration and layout at
once.

### 8.5 `qaoa_8`: the one consistent result

CANDOR was higher in **all three runs, and every run's interval excluded zero** — the only circuit of
the six for which this holds, and also the circuit with the greatest commutation freedom, which
connects it to 7.5 and 7.6.

The **direction** held across two calibrations and two layouts. The **magnitude** did not: run 2 minus
run 1 is +0.028358 [+0.011108, +0.045608] and run 3 minus run 2 is −0.041920 [−0.058691, −0.025149],
both larger than shot noise. A single run's interval understates the real uncertainty, so the
advantage should be quoted as a direction, not a number.

### 8.6 `rand_7_s1006`: the one large reversal

CANDOR was ahead in runs 1 and 2 and **behind by −0.170044 [−0.190897, −0.149191] in run 3**. Both
routers' absolute fidelity collapsed: CANDOR 0.871517 → 0.437859, SABRE 0.786001 → 0.607903. CANDOR
lost about 2.4 times as much.

**What is known.** Run 3's layout crosses coupler **102-103**, whose reported two-qubit error at that
calibration is **0.122049** — about **50 times** the median of 0.002461 over the 348 re-measured
values in the calibration file. Runs 1 and 2 did not touch it. Every other coupler the circuit used is
within a factor of about 1.5 of the median.

**Why the coupler is not the explanation.** From `dckkn6hkg2os73emh2v0_resources.json`, run 3:

| | CANDOR | SABRE |
|---|---:|---:|
| Crossings of coupler 102-103 | **7** | **8** |
| Total two-qubit gates | 59 | 62 |
| Native depth | 245 | 264 |

CANDOR crosses the bad coupler **fewer** times, places fewer two-qubit gates and is shallower — and
still scored lower. Any account resting on crossing counts predicts the wrong router.

**The model predicted the opposite direction.** Predicted ESP favoured CANDOR, 0.354596 against
0.309404; the hardware favoured SABRE, 0.437859 against 0.607903. The clearest case in the project of
ESP and measured fidelity disagreeing in **direction**, not merely in size.

**Status: unexplained.** The coupler is a possible contributor and the one grossly atypical element of
run 3's layout. Four things block a cleaner answer: run 3 changed calibration and layout together; the
reversal rests on one job; reported per-coupler error does not capture gate ordering, idle time or
crosstalk; and which term of the ESP model inverted has not been isolated. The circuit is **not
excluded** from any table — dropping it after seeing the result would be selection on the outcome.
Full treatment in `docs/CASE_RAND7_S1006.md`.

### 8.7 Device data issue

At run 3's calibration, couplers **32-33, 71-72 and 72-73 each report a two-qubit error of 0.999** —
placeholder data or a non-operational coupler, not a measurement. **No circuit in any of the three
runs uses any of them**, on either router. Recorded so a later reader does not mistake the values for
a fault in the noise model, and as a caution: a router that trusts a calibration table uncritically
can be steered by numbers like these.

### 8.8 CANDOR against SABRE from the same placement, 54 circuits (30 December 2026)

**HARDWARE,** `ibm_fez`, 4,000 shots per circuit, both routers next to each other in one job. The plan was committed before the first job: [`HARDWARE_PREREG_V4.md`](HARDWARE_PREREG_V4.md). The 54 circuits are QAOA on random graphs with 8 to 10 qubits, taken in list order and not chosen for a predicted gain. This is the frozen router, while sections 8.1 to 8.6 used earlier versions on six circuits.

| CANDOR minus SABRE, Hellinger fidelity (HARDWARE) | Circuits | Difference | Predicted |
|---|---:|---:|---:|
| **Main comparison, jobs A, B and C** | 54 | **+0.0126 [+0.0068, +0.0183]** | +0.0118 |
| Job A alone | 18 | +0.0058 [−0.0064, +0.0180] | |
| Jobs B and C, another place on the chip | 36 | +0.0160 [+0.0097, +0.0223] | |
| Unselected circuits, on their own | 12 | −0.0142 [−0.0480, +0.0196] | −0.0108 |
| of these, QAOA | 6 | +0.0171 [−0.0007, +0.0348] | |
| of these, random circuits | 6 | −0.0455 [−0.1084, +0.0174] | |

- **The routing result shows on the device.** From the same placement CANDOR adds 9.09 fewer SWAPs per circuit, which is 27.3 fewer two-qubit gates. Its measured Hellinger fidelity is higher on 38 of 54 circuits, 0.8744 against 0.8618 on average. By the plan this reads as "real, and as predicted".
- **In this run the number of gates is enough to explain it.** In all 54 pairs both routers used exactly the same couplers, only a different number of times, so the choice of couplers plays no part. The difference grows by 0.00038 with every gate saved [0.00006, 0.00070]. At equal gate count +0.0023 is left [−0.0081, +0.0126], which cannot be told from zero. The slope is about half of the predicted one, 0.00069. With 20 trials this explanation is not confirmed (below).
- **It does not hang on a few circuits.** Without the six pairs that use a coupler with a reported error above 5% it is +0.0122 [+0.0060, +0.0184], and without the five largest gains +0.0080 [+0.0036, +0.0124]. **These two checks are post-hoc:** they were added after the result was known.
- **Limits.** This run is one device and one day, and only two places on the chip: jobs B and C share all their starting qubits. Job A alone does not show a difference. The interval covers the scatter between circuits and not that between places. The gain is small.
- **The unselected circuits decide nothing,** as the plan said beforehand: 12 circuits give 8% power. To see the predicted difference of −0.0108 with the scatter that was measured, 95 circuits would give an even chance (222 QPU-seconds), and 191 circuits a chance of 80% (446 seconds). After the repeat with 20 trials about 197 seconds of the quota are left. The set is therefore not extended. This is a limit of the quota and not a choice to stop looking. Their mean is negative, as predicted, and comes from the random circuits. That fits the simulation, in which CANDOR has no lead on random circuits.
- **It does not test calibration data in the routing,** SABRE's own placement, or a whole compiler. In this run SABRE had 5 trials, fewer than Qiskit's default of 20. The next run repeats it with 20.

**The same comparison with SABRE at 20 trials (HARDWARE, 31 December 2026).** The baseline is now at Qiskit's default. The circuits, placements, pairs and shots are those of the first run, and CANDOR's circuits were sent again unchanged. The plan was committed before the first job. The result with 5 trials stands beside it, and nothing is pooled.

| CANDOR minus SABRE, Hellinger fidelity (HARDWARE) | Circuits | Difference | Predicted | Higher on |
|---|---:|---:|---:|---:|
| SABRE with 5 trials, 30 December | 54 | +0.0126 [+0.0068, +0.0183] | +0.0118 | 38 |
| **SABRE with 20 trials, 31 December** | 54 | **+0.0106 [+0.0020, +0.0192]** | +0.0106 | 41 |
| 20 trials: SABRE's circuit changed | 15 | +0.0127 [+0.0018, +0.0237] | +0.0160 | 13 |
| 20 trials: SABRE's circuit unchanged, **a repeat measurement** | 39 | +0.0097 [−0.0017, +0.0211] | +0.0086 | 28 |
| 20 trials: job A | 18 | −0.0029 [−0.0272, +0.0214] | | |
| 20 trials: jobs B and C, another place on the chip | 36 | +0.0173 [+0.0125, +0.0221] | | |

- **The result holds at the default.** By the plan it reads as "real, and as predicted" again. CANDOR adds 8.56 fewer SWAPs than SABRE with 20 trials.
- **On most circuits the additional trials change nothing.** In 39 of 54 pairs SABRE finds the same circuit as with 5. These pairs repeat the first measurement: the difference moved by −0.0001 [−0.0088, +0.0086] from one day to the next. Where SABRE's circuit changed, the gain went down by 0.0070, and the interval of this change contains 0 [−0.0197, +0.0057]. The two runs were on different days, so this is not only the effect of the trials.
- **The interval is wider than in the first run,** mostly because of job A. Its place on the chip had become much worse overnight (section 8.9). Job A shows no difference in either run.
- **The gain is broad across circuits, but not across places** (post-hoc). CANDOR scores higher on 41 circuits and lower on 13, with no ties. The median difference is +0.0110 [+0.0057, +0.0148], close to the mean. Of the 54 differences, 20 are above 0 by more than the shot noise and 5 below, all 5 in job A. 33 circuits favour CANDOR in both runs. By place it looks different: CANDOR is higher on 33 of 36 circuits in jobs B and C, and on 8 of 18 in job A.
- **The mean is less robust than in the first run, the median is not.** Without the five largest gains the mean is +0.0048 [−0.0017, +0.0113], which contains 0. This check removes one end only and lowers any mean. Without the five largest gains and the five largest losses it is +0.0103. Both extremes, +0.1590 and −0.0990, are in job A. Without the six pairs on a coupler with a reported error above 5% it is +0.0097 [+0.0001, +0.0193]. These checks are post-hoc.
- **At 20 trials the data do not show that the saved gates explain the gain.** CANDOR's routes have 25.7 fewer two-qubit gates, and both routers again used the same couplers in all 54 pairs. But neither part of the planned regression is clear of zero: 0.00049 per gate saved [−0.00003, 0.00100], and −0.0020 at equal gate count [−0.0177, +0.0137]. The reasons below are post-hoc.
  - **Too little variation in the gate counts is not the reason.** Where SABRE's circuit stayed the same, CANDOR's still differs from it, so the differences in gate count vary almost as much as before (standard deviation 16.4 against 17.3). What grew is the scatter around the line, from 0.020 to 0.031, most of it in job A (0.046). It cut the chance to see the slope that the model predicts from 99% to 55%.
  - **The 15 changed pairs alone show no slope.** CANDOR saves 34.4 gates there, and the slope is −0.00010 per gate saved [−0.00068, 0.00048]. The chance to see the predicted slope was 63%.
  - **Scatter is not the whole reason.** In jobs B and C it is small (0.014), and the chance was 99%. The gain is there, but it does not grow with the number of saved gates: 0.00014 per gate [−0.00015, 0.00043], where the model predicts 0.00063. At equal gate count +0.0136 [+0.0046, +0.0225] would be left. That is an extrapolation, since no pair in these jobs has equal gate counts. In the first run the slope in jobs B and C, 0.00032 [−0.00003, 0.00067], is also below the predicted 0.00077.
  - **So at Qiskit's default the gain is measured and its cause is not established.** This is a real limit of the stronger run. The design excludes the starting placement and the choice of couplers. It does not separate the number of gates from their order, the duration of the circuit, how often each coupler is used, and the qubit on which each bit is read.

![CANDOR minus SABRE for each circuit, sorted by the size of the difference, one panel for each run](../results/hardware_v4/trials_20/distribution.png)

*Every circuit of the main comparison (HARDWARE). Lines show the shot noise. The values are in [`HARDWARE_LOG.md`](HARDWARE_LOG.md).*

### 8.9 Hardware: a bad place on the chip, seen from two sides

**HARDWARE.** The routing jobs showed that the reported calibration can miss a bad place. The placement jobs showed that avoiding a bad place decides who wins. In one of the two placement jobs it was the same place. We therefore report them together.

#### The calibration missed it: identical circuits on two days (post-hoc)

One place on `ibm_fez` was used on three days: by greedy in job 1 of the placement series, and by job A of the routing comparison on the two days after. This analysis was made after the results were known.

- **The same circuits lost 0.126 overnight.** CANDOR's 18 circuits of job A ran on 30 December and again, unchanged and on the same qubits, on 31 December. Their mean Hellinger fidelity fell from 0.871 to 0.746. The calibration showed nothing: from it the model expected a slightly better result on the second day. The circuits lost 1.35 times as much signal as the model says on the first day [1.23, 1.49], on a logarithmic scale, and 3.39 times on the second [2.81, 4.05]. Jobs B and C ran in another place within ten minutes of it, and there the factor did not rise (1.25 and 1.18, 1.39 and 1.12).
- **The change is about 12 times the routing gain that we measure** (+0.0106). It belongs to this place: the mean change of the same comparison was −0.0028 in job B and +0.0099 in job C.
- **Most of the loss goes with one qubit.** Of the correlations between bits that end on qubit 1, 71% of the ideal size was left on the first day and nothing on the second. On its neighbour, qubit 0, it went from 66% to 22%. On the day of the failure IBM reported a readout error of 2.3% for qubit 1 and almost the same errors for its two couplers as before. The day before, when the qubit still worked, it had reported a readout error of 11.9%.
- **The one circuit that avoids qubit 1 kept its score.** It went from 0.861 to 0.853. The other 17 circuits all use qubit 1, and each lost between 0.074 and 0.247.
- **It is a direct observation of a known warning.** Nation and Treinish [R13] point out that the calibration data of IBM devices leaves out errors such as crosstalk and the effect of neighbouring spectator qubits, so that a score computed from it is better read as an upper bound. They name drift of the device as one possible reason for their own negative results. We give the size of one such case and the qubit. We did not measure the cause. Crosstalk, spectator qubits and a change of the device after its calibration would all fit.

#### Avoiding a bad place decides the placement comparison (secondary result)

**HARDWARE.** Plan: [`HARDWARE_PREREG_V3.md`](HARDWARE_PREREG_V3.md). Two of three planned jobs ran. The third needed a new place for greedy without a reported bad coupler, and on three daily checks until 2 January 2027 this was never given. **It compares a coarse use of the calibration with a fine-grained one, not none with some.** Greedy placement starts at the well-connected qubit with the lowest average error around it. Scored placement uses the error of every coupler. This is the secondary hardware result. The main one is section 8.8.

| Scored minus greedy placement, Hellinger fidelity (HARDWARE) | Circuits | Difference | Predicted | Scored is higher on |
|---|---:|---:|---:|---:|
| **Both jobs, as planned** | 36 | **+0.0501 [+0.0328, +0.0675]** | +0.0300 | 31 |
| Job 1 | 18 | +0.0439 [+0.0305, +0.0574] | +0.0104 | 17 |
| Job 2 | 18 | +0.0563 [+0.0226, +0.0900] | +0.0496 | 14 |
| Job 2, greedy uses the coupler with 11.6% error | 15 | +0.0716 [+0.0363, +0.1069] | +0.0582 | 14 |
| Job 2, greedy does not use it | 3 | −0.0200 [−0.0472, +0.0072] | +0.0067 | 0 |
| Both jobs without the circuits on that coupler | 21 | +0.0348 [+0.0193, +0.0503] | +0.0099 | 17 |

- **The scored placement helps, by the rule of the plan.** The whole interval is above 0. The gain is larger than the model predicts.
- **Job 2 is mostly about one coupler.** In 15 of its 18 circuits the greedy placement uses coupler 102-103, with a reported error of 11.6% against a median of 0.245% on the device. A win there shows that one coupler, already known to be bad, was avoided. It does not show better placement in general.
- **Without that coupler the scored placement lost every time.** In the three circuits of job 2 that do not use it, the difference is −0.0200 [−0.0472, +0.0072], and scored was higher on 0 of 3. Three circuits settle nothing. It points the same way as the unselected circuits of section 8.8: outside the most favourable cases no gain shows. The two sets test different things, though, placement here and routing there.
- **In job 1 nothing in the calibration explains the gain.** Only 12% of its gain comes from fewer SWAPs. No coupler was reported as very bad either: in 17 of the 18 circuits the worst one that greedy used had an error of at most 0.80%, and without the one circuit above that the gain is +0.0450 [+0.0308, +0.0592].
- **Limits.** The circuits were chosen for a predicted gain: 183 candidates were passed over because the prediction was too small and 36 because both placements were the same. The result says nothing about the average circuit. It is one device and two days, and greedy used one place on each day. The interval covers the scatter between circuits and not that between places. With two of three planned jobs the power is lower than planned.
- **Weak outputs:** 12 of the 72 outputs score no better than random output would, 10 of them from the greedy placement. In those pairs the size of the difference is not reliable.
- **What was planned and what was not.** The first three rows are the analysis of the plan. The split by the coupler and the reading of job 1 were made after the results were known.

#### How the two fit together (post-hoc)

- **Job 1 is the same place, and it was worse than reported there too.** No coupler was reported as very bad. Greedy's circuits lost 1.94 times as much signal as the model says, on a logarithmic scale [1.78, 2.12]. A day later job A of the routing experiment ran in the same place, with the same reported two-qubit errors. 97% of the gates of job 1 were on couplers that job A used too. There the factor was 1.30 [1.19, 1.41]. The ratio is 1.50 [1.37, 1.65], and it is similar for circuits of similar size.
- **In job 1 this was enough to make the whole gain.** Had the greedy circuits of job 1 lost as little as job A, the gain in the linear score would be −0.0111 instead of +0.1365. The scored circuits of job 1 also lost more than the model says, by a factor of 1.57 [1.48, 1.67], so the whole chip was probably worse that day, and greedy's place more than the rest.
- **So the most plausible reading of job 1 is the one above, seen from the other side:** greedy sat in a place whose calibration missed how bad it was, and the scored placement was elsewhere. The score could not know this, so part of the gain is luck. The age of the calibration alone does not explain it, because job A used the same data a day later and lost less. The place was therefore poor on 29 December, better on 30 December and much worse on 31 December.
- **Job 2 is the other case.** There the bad coupler was reported, and the scored placement avoided it by design. A missed bad place does not explain job 2.
- **Together: both gains come from avoiding one poor place, known in job 2 and not reported in job 1.** They do not show that the scored placement is broadly better. Which couplers were at fault in job 1, and why, the data cannot tell.
- **A second mechanism is possible: spreading.** Over a whole job the scored placement uses many more qubits than greedy, so one bad place hits only some of its circuits. In a single circuit both use the same number:

| Qubits used (HARDWARE) | Per circuit, mean | Per circuit, range | In the whole job | Circuits on the busiest qubit |
|---|---:|---:|---:|---:|
| Job 1, greedy | 9.8 | 9 to 14 | 16 | 18 of 18 |
| Job 1, scored | 9.7 | 9 to 12 | 37 | 15 of 18 |
| Job 2, greedy | 10.0 | 7 to 14 | 15 | 18 of 18 |
| Job 2, scored | 9.5 | 7 to 12 | 53 | 9 of 18 |

So a single scored circuit is not less exposed than a greedy one. What is spread is the risk of the whole set. Part of the measured gain may come from this and not from avoiding errors. Spreading alone makes a result depend less on one place. It does not make the average place better. The two jobs cannot separate the mechanisms. A third arm with greedy placements started from random sites could.

#### What this means for hardware comparisons

- **Compare only within one job, and on the same qubits.** Our routing pairs share the job, the starting placement and the couplers, and run next to each other. Suppose the two routers had run on different days. For the 13 pairs of job A whose circuits are identical in both runs, that would have given −0.1285 [−0.1670, −0.0900] with CANDOR on the second day, and +0.1336 [+0.0940, +0.1733] with SABRE on the second day. Within one job the same pairs give +0.0071 [−0.0100, +0.0243] and −0.0020 [−0.0366, +0.0326]. The answer would have been decided by the day and not by the router.
- **Sharing a job is not enough when the qubits differ.** The two placements ran side by side but in different places. A fault in one place then looks like an advantage of the other placement, as in job 1. Several places per arm would be needed.
- **Pairing removes the shift and not the scatter.** In job A the standard deviation of the difference doubled from one day to the next, from 0.024 to 0.049.
- **A result from one day or one place is weak evidence, and calibration data is not the truth about the device.** In jobs B and C the comparison across days would have given nearly the same answer as within one job. The calibration gave no warning: from it the model expected job A to improve and jobs B and C to get slightly worse. This is one case on one device. We do not know how often it happens.

---

## 9. Model versus hardware

**Question.** Does the simulated advantage predict the hardware advantage?

**Predictor:** the ESP difference, CANDOR minus SABRE, recorded at submission before any hardware
result existed. MODEL PREDICTION. **Outcome:** the measured hardware fidelity difference. Both are
averaged over the three runs; runs 1 and 2 contribute the same predicted value because they routed on
the same data, while run 3 contributes its own.

**Result** (`results/hardware/prediction_check.csv`): Spearman **ρ = 0.2571**, bootstrap 95% interval
**[−1.0000, +1.0000]**, exact permutation **p = 0.6583**. 2,000 whole-circuit resamples, seed
20261219, 3 dropped as undefined.

**This is inconclusive and is not evidence that the model works.** With n = 6 circuits the interval
spans the entire range the statistic can take, and the p-value is nowhere near any threshold.

`rand_7_s1006` is the **only** circuit predicted in the wrong direction: predicted +0.021344 against a
measured −0.017926. The other five agree in sign.

One caution: this ρ is numerically identical to the earlier two-run value. That is a coincidence of a
discrete statistic — the rank sum of squared differences is 26 in both cases — not evidence of
stability. `rand_7_s1006`'s outcome rank moved from top to bottom between the two.

---

## 10. Results: what this project establishes

Drawn from sections 7 to 9, and subject to section 11.

### 10.0 Commutation pays in the routing, error rates pay in the placement

This is the central result (sections 7.12 and 7.13, simulation). **In the routing,** commutation carries the whole lead over SABRE: without it CANDOR is 1.15 SWAPs behind. With RZZ written as CX, RZ, CX the QAOA lead needs block detection, which is now the default; without it 13% [2%, 24%] is left. **In the placement,** error rates pay. On real calibrations, error rates raise the simulated fidelity by +0.0351 [+0.0288, +0.0424] when they choose the placement, and by +0.0005 [−0.0011, +0.0019] in the routing cost. The placement also moves
the comparison with SABRE. Four lines of evidence agree on the order. The idea of placing by error rates is prior art [R7, R28]. The measured asymmetry, with intervals and under one protocol, is what this project adds.

### 10.1 The method works where its search completes, and the boundary is sharp

The clearest result is not the size of the advantage but its **conditionality**. On the 66 benchmark
pairs the completed and fallback subsets behave like two different tools:

| | Completed A\* (29 pairs) | Greedy fallback (37 pairs) |
|---|---|---|
| SWAPs vs SABRE | 15 win, 14 tie, **0 loss** | 2 win, 1 tie, **34 loss** |
| Predicted ESP vs SABRE | 22 win, 7 tie, **0 loss** | 3 win, 0 tie, **34 loss** |
| Median SWAP ratio | **0.89×** | **1.74×** |

Within this completed subset the method never loses on either metric, across both synthetic calibration
samples, three circuit families and widths of 5 to 10 qubits. (These rows use the original fallback. Section 7.10 has the improved one.) **"Never" did not survive a larger sample:**
on 252 completed pairs it loses 1 on SWAPs and 8 on predicted ESP to SABRE (`decay`, section 7.8). That sample also shows
the benefit is mostly on QAOA circuits, where CANDOR wins even on fallback rows. On the headline suite the same pattern holds against the fair baseline: fewer or equal
SWAPs on all six completed circuits, higher or equal ESP on all six.

### 10.2 Commutation is the mechanism, and three independent lines of evidence agree

| Evidence | Result |
|---|---|
| **Ablation** — commutation on/off, cost function fixed | Fewer SWAPs on 9 of 26 pairs, equal on 17, **worse on none**; mean reduction 8.4%. Same effect with hop-only costs (10 of 27, 9.4%), so it is not an artefact of the noise term |
| **Controlled structure sweep** — width and gate count fixed, commuting fraction varied | ρ = **+0.6291**, 95% interval +0.5468 to +0.7015, 178 circuits |
| **Hardware** — the one circuit consistently ahead | `qaoa_8`, the circuit with the greatest commutation freedom, is the only one of six ahead in all three runs with every interval excluding zero |

**A fourth line, from the independent test set (section 7.12):** switching commutation off costs 2.81 SWAPs per circuit [−3.66, −2.06] and turns the lead over SABRE into a loss.

No one of these establishes causation. Together they are a consistent story across three different
kinds of measurement, which is the strongest form the evidence here takes.

### 10.3 The frontier restriction is cheap on small devices

The restriction that makes the search tractable is the part of the design most likely to cost
optimality, and the part Zulehner et al. leave unquantified. Measured directly, on 200 instances
across five topologies of 5 to 9 qubits, the restricted search returned a routing of **identical SWAP
count to the unrestricted optimum in 200 of 200 cases**, with `gap_swaps` zero and status `ok` in
every row (`results/restriction_gap.csv`). On small devices the restriction costs nothing measurable.
Section 11 states why this must not be read as a result about the 68-qubit device.

### 10.4 The hardware direction is consistent; the magnitude is not

Across three runs under two calibrations and two different qubit layouts, CANDOR scored higher on 15
of 18 pairs, with 7 intervals excluding zero in its favour against 1 against. The direction survived a
recalibration and a change of device region. The magnitude did not: for `qaoa_8` the run-to-run
changes (+0.028 and −0.042) are both larger than the shot-noise interval of any single run. **The
defensible claim is a direction, not a number.**

### 10.5 The methodological results

Three results are about measurement rather than routing, and they are what make the rest worth
reading.

1. **The fairness protocol.** Giving both routers the same initial placement changes SABRE's numbers
   substantially. Any comparison letting each tool pick its own layout measures layout selection as
   much as routing. This project reports both the fair column and the default-settings column every
   time, and the two disagree on which router wins on some circuits.
2. **Separating what is measured from what is modelled.** ESP and Hellinger fidelity are reported in
   separate columns and never combined. On `rand_7_s1006` they disagree in direction — exactly the
   error a combined metric would hide.
3. **A search result and a fallback are different objects.** Every row carries a fallback flag, and no
   fallback row contributes to an A\* claim. Without that separation the benchmark-set result would
   read as a 1.18× median — a mild loss — instead of the two sharply different regimes actually there.

### 10.6 Honest placement against the literature

| Claim | Status |
|---|---|
| Reproduces the qualitative benefit of A\* routing with a frontier restriction | **Yes**, on a different device and metric from Zulehner et al. |
| Quantifies the cost of that restriction, which the original leaves open | **Yes**, on small devices only |
| Reproduces the size of the commutation benefit reported by Itoko et al. | **No.** 8.4% mean here against their reported 23.8% *against ZPW*, for the reasons in 3.4 |
| Reproduces the size of the noise-adaptive benefit reported by Murali et al. | **Not reproduced.** The fair protocol holds qubit allocation fixed, removing the mechanism their result depends on. Section 7.11 measures it in simulation, as predicted success only |
| Contributes a new heuristic or a new admissibility result | **No.** An admissible max-over-remaining-gates heuristic with an optimality proof is published by TOQM (Zhang et al., ASPLOS 2021), and the max-over-layer form is Zulehner et al.'s own discarded baseline. See `docs/ADMISSIBILITY.md` |
| Checks the admissibility claim against a solver that shares no code with this one | **Yes, at 5-7 qubits and β = 0 only.** 14 of 14 against MQT QMAP's exact mapper and 90 of 90 against an independent exact search, both under matched gate-order rules — see `docs/OPTIMALITY_CHECK.md` |
| Demonstrates a statistically significant hardware advantage | **Yes, for QAOA circuits on `ibm_fez` from the same placement** (54 circuits, section 8.8). The three earlier runs of six circuits did not |

---

## 11. Limitations

1. **Small circuits only.** The A\* search completes up to **30 two-qubit gates** and becomes
   unreliable from about 15 upward; nothing above 30 completed (`results/week3/benchmark_set.csv`).
   By width: 10 of 12 instances complete at 6 qubits, 1 of 12 at 12
   (`results/week3/scaling_summary.csv`).
2. **The fallback carries no guarantee, and it still loses on the largest random circuits.** It is used on 166 of 418
   pairs. In the frozen configuration those rows are level with SABRE on average (−0.72 [−2.00, +0.70]), but random
   circuits at 10 qubits need 3.24 more SWAPs [+1.54, +5.08] (section 7.10, development set). Every result made before 26 December
   2026, including the 37 fallback pairs of section 10.1, uses the older and much weaker fallback.
3. **One device, three runs, six circuits.** 18 circuit-run pairs, 12 of which are two runs of the
   same routed circuits. Not an independent sample of 18.
4. **Hardware intervals cover shot noise only.** Several circuits changed between runs by more than
   shot noise explains, and `rand_7_s1006` by about 10 times its shot-noise interval.
5. **The restriction gap is measured only on small devices.** 0 extra SWAPs on 200 of 200 instances of
   5–9 qubits across five small topologies, but on the 68-qubit device the restriction prunes much
   harder and no exact comparison is tractable. The result in 10.3 does not transfer.
6. **Optimality is conditional.** Least-cost only within the searched model: fixed initial placement,
   relaxed dependency graph, frontier-restricted action set. Not global, and not at all for fallback
   runs. Consistency of the heuristic is supported by property tests, not proved.
7. **The commutation rules are incomplete.** A sufficient condition only, where Itoko et al. give a
   set proved complete for two consecutive gates over $\{R_x, R_z, \text{CNOT}\}$. Commutation that
   exists in the circuit and is not detected is simply lost. **The case that matters most is an RZZ interaction written as CX, RZ, CX.** It was measured: the QAOA lead falls from −6.87 [−8.18, −5.60] to −0.89 [−1.54, −0.17] (section 7.13). Block detection, now the default, recovers that form and no other.
8. **Only one Qiskit router can be compared fairly.** LookaheadSwap runs at level 1 only and does not
   terminate under the fair protocol; `StochasticSwap` does not exist in Qiskit 2.x. The Qiskit
   comparison is SABRE alone. t|ket⟩ is the only other toolchain evaluated (section 7.8), in simulation only.
9. **ESP is a model prediction, not a measurement, and it is too optimistic.** It ranks circuits correctly against density-matrix simulation, except for the gain of the noise term in the routing ([`ESP_VALIDATION.md`](ESP_VALIDATION.md)). A product of reported error rates, using a
   different error convention from the noise model, and on `rand_7_s1006` it predicted the wrong
   direction on hardware.
10. **Timing is reported as ranges only.** Runtimes measure this machine; `runtime_s` and `mem_kb` are
    the only columns that change between runs.
11. **Most simulation calibrations are synthetic** — seeded log-normal draws on a synthetic heavy-hex
    topology, with coupler errors several times larger than on current devices. The error-rate results of section 7.12 use snapshots of `ibm_fez` and `ibm_kingston`. Two devices of one type are not a sample of devices.
12. **The structure result is confounded on the benchmark set**, where commuting fraction tracks
    circuit family almost perfectly. The controlled sweep is the stronger design; neither establishes
    causation.
13. **Calibration and layout changed together on the third hardware run**, so nothing that differs
    between runs 2 and 3 can be attributed to one of them.
14. **The routing lead depends on the placement, on the circuit family and on a large time budget.** From SABRE's placement the average is +0.03 [−0.40, +0.46]: a lead on QAOA and a loss on random circuits. The search takes 180 [49, 582] times SABRE's median time, and 251 [80, 594] times with RZZ as CX, RZ, CX.
    CANDOR is Python and SABRE is compiled, and that part of the factor was not measured (section 7.12). The equal-time runs on decomposed circuits took place on a computer that slowed down. That did not change the result ([`DECOMPOSED_RZZ.md`](DECOMPOSED_RZZ.md), section 13.2).
15. **The placement gain is not in the router.** The frozen configuration keeps the greedy placement, which uses the calibration only in a coarse way, by the owner's decision of 27 December 2026. The gain was simulated and not measured on hardware.
16. **The placement score ignores readout.** It uses two-qubit errors only, so it can put a circuit on qubits with poor readout without any penalty, although Hellinger fidelity is directly sensitive to readout. This is a limit of the scoring function and not of one run. On `ibm_fez`, 154 of 156 qubits got a new readout error between 29 and 30 December 2026 (median 1.06% before and 1.17% after), while none of the 176 couplers got a new two-qubit error (`results/hardware_v3/standing.csv`).
17. **Two-qubit errors are not always renewed daily.** The third hardware series assumed that the calibration differs from day to day. From 10 to 26 December 2026 `ibm_fez` had 16 full updates of its two-qubit errors in a row, 20.7 to 41.8 hours apart, with a median of 24.7 hours. After that there was none for at least 86 hours (`results/hardware_v3/standing_history.csv`; [`HARDWARE_PREREG_V3.md`](HARDWARE_PREREG_V3.md), section 23).

---

## 12. What this project does not show

- It does **not** show that CANDOR beats SABRE as Qiskit is normally used. Against level-1
  SABRE it loses on `rand_8` and `qaoa_10`, and on the 66-pair set it wins 6, ties 12 and loses 48.
- It does **not** show that CANDOR beats SABRE when SABRE chooses its own placement: 10 wins, 10 ties
  and 9 losses on the pairs where the search completed. On the independent test set SABRE is ahead by 1.68 SWAPs [+0.90, +2.44] (section 7.12).
- It does **not** show a lead on QAOA circuits that are already translated to CX gates, except a small one from CANDOR's own placement (−0.89 [−1.54, −0.17], section 7.13).
- It shows only a small advantage at equal candidate counts. At 5 candidates each the difference is −0.90 [−1.62, −0.18] on the independent test set, and the first test set could not resolve it (sections 7.11 and 7.12).
- It does **not** show a benefit on circuits large enough to matter in practice. Above about 30
  two-qubit gates the search does not complete, and on random circuits of that size the fallback loses to SABRE.
- It does **not** show that noise-awareness in the routing helps. In simulated fidelity on real calibrations the gain cannot be told from zero (section 7.12), and no hardware
  result isolates the noise term. The routing experiment of section 8.8 compares two routers and not two uses of the calibration.
- It does **not** reproduce the magnitude of the published commutation benefit, and 3.4 gives the
  reasons rather than explaining them away.
- It does **not** test on hardware the noise-adaptive benefit Murali et al. report, because the fair protocol
  deliberately holds qubit allocation fixed. Section 7.11 has a simulated version.
- It does **not** show that commuting-gate fraction *causes* the advantage. Both structure results are
  correlations, and the benchmark-set one is confounded with circuit family.
- It does **not** show that the ESP model predicts hardware behaviour. n = 6, the interval spans
  everything, and one circuit was predicted backwards.
- The three runs of six circuits do **not** show a statistically significant hardware advantage. The later experiment with 54 circuits does, for QAOA circuits from CANDOR's placement on one device (section 8.8).
- It does **not** establish global optimality, only least-cost within a restricted model, and nothing
  at all for budget-exhausted runs.
- It does **not** measure day-to-day calibration drift, because the third run changed layout at the
  same time.

---

## 13. Future work

Ordered by how directly each addresses a limitation above.

### 13.1 Close the commutation gap (limitation 7, section 3.4)

Replace the role-based rules with the set Itoko et al. prove complete for two consecutive gates over
$\{R_x, R_z, \text{CNOT}\}$, then re-run the ablation unchanged. The most informative next experiment,
because the prediction is sharp: if rule incompleteness is the main cause, the mean reduction should
move from 8.4% toward their 23.8% on comparable circuits. If it does not, the cause is circuit size,
and that is worth knowing too. The ablation grid, benchmark set and analysis script already exist, so
this is one module plus a re-run.

### 13.2 Add Bridge gates (section 3.4)

A Bridge executes a CNOT across a distance-two pair without permuting the mapping, at the same total
added-CNOT cost as a SWAP. Itoko et al. attribute 14.2% to Bridges on average. CANDOR has no such
operation, so this is a missing action in the search rather than a tuning question. It enlarges the
action set, so the node budget and the restriction gap would both need re-measuring.

### 13.3 A better initial layout, and measuring what it is worth (section 6.3)

CANDOR places qubits greedily on the interaction graph. SABRE's published method uses reverse
traversal; Itoko et al. note explicitly that a trivial initial layout leaves gains on the table. Two
experiments follow: implement reverse traversal for CANDOR's placement, and — more interesting —
measure how much of the fair protocol's effect on SABRE is the lost layout rather than the lost
optimization passes. At present those two are confounded in the `Qiskit-Sabre` column. **The second was measured on 26 December 2026** (section 7.11):
SABRE's placement is worth 3.63 SWAPs to SABRE and 2.09 to CANDOR. It ignores error rates and lowers CANDOR's predicted success by 0.1236. A placement
that weighs both is the obvious next step. The scored placement of section 7.12 goes in that direction, and the prepared hardware series tests it.

### 13.4 Replace the greedy fallback with something that degrades gracefully (limitation 2)

The fallback is what a larger circuit actually meets. Section 7.10 repaired the choice of state, and the mean over
fallback rows is now level with SABRE's. Greedy itself still adds 1.07 SWAPs per gate against SABRE's 0.75, and random
circuits at 10 qubits still lose. Bounded beam
search, iterative deepening, or restarting A\* on sub-circuits would each keep some search quality
past the budget. Any of them must keep the fallback flag and be reported as a distinct method, not
folded into the A\* column.

### 13.5 Measure the restriction gap on a large device (limitation 5)

Exact comparison is intractable on 68 qubits, but the gap can be bounded from below by comparing
against a relaxed action set on the device's sub-topologies, or by integer programming on instances
small enough to solve on the real coupling graph. Until then 10.3 applies to small devices only.

### 13.6 Separate calibration from layout on hardware (limitation 13)

Route the run-1 circuits onto the run-1 layout under the run-3 calibration, and submit that alongside
a repeat of run 3. That one additional job would break the confound making the run-2 to run-3
comparison uninterpretable, and would also test whether the `rand_7_s1006` reversal follows the layout
or the calibration.

### 13.7 Make the model-versus-hardware check capable of a conclusion (limitation 3)

n = 6 cannot support an inference. The circuit-selection rules are already fixed, so the sample can be
enlarged without re-deciding anything: the same protocol over 20 or more circuits would give the rank
correlation a usable interval. A question of device time, not of method.

### 13.8 Smaller items

- **Unify the error conventions.** ESP and the noise model use two different conventions for the same
  calibration number. They are never mixed in a claim, but one convention would be better than a
  disclosure.
- **Use the coherence data already loaded.** `t1` and `t2` are read from the backend and never used.
  An idle-time term in the cost function is the obvious next refinement, and several published ESP
  variants include exactly that.
- **Add readout error** to the model; it is currently outside the cost function entirely.
- **t|ket⟩ on hardware, and with its optimisation passes.** Section 7.8 compares routing only, in
  simulation.

---

## 14. Conclusion

**The question this study set out to answer** was when commutation- and noise-aware routing beats
Qiskit's SABRE router, and how that benefit depends on circuit structure and scale. **The answer has two parts: in the routing, commuting gates pay and error rates do not; in the placement, error rates pay.** With the
error rates of two real devices, choosing the placement by those rates raises the simulated fidelity by +0.0351 [+0.0288, +0.0424]. Using the same rates in the routing gives +0.0005 [−0.0011, +0.0019], which cannot be
told from zero. The idea of such a placement belongs to others [R7, R28]. The comparison of the two is what was measured here, in simulation.

**When it wins: when the search finishes.** On circuits small enough for the A\* search to complete —
in practice up to about 30 two-qubit gates — CANDOR matched or beat SABRE and t|ket⟩ on SWAP count
on nearly every pair when all three started from the same placement: 121 wins, 130 ties and 1 loss
against SABRE, and 126, 123 and 3 against t|ket⟩, over 252 pairs. The gain is about 5 SWAPs on QAOA
circuits and about half a SWAP on random ones. Against SABRE on its own placement CANDOR is ahead on
QAOA and **behind on random circuits**. These are the development circuits. On the independent test set the pattern is the same: 107 wins, 125 ties and 3
losses against SABRE.

**When it loses: when the search runs out.** Past that size the search exhausts its budget and a
greedy fallback finishes the job. With the original fallback, those runs lost to SABRE on 120 of 123 random pairs, by
about 17 SWAPs on average. The improved fallback (section 7.10) cuts that to about 1 SWAP, and over all pairs
CANDOR now averages fewer SWAPs than either router from the same placement, on the independent test set too. Random circuits at 10 qubits still
lose. **When each router uses its own placement, SABRE is ahead overall,** by 1.68 SWAPs per circuit.

**Where the benefit comes from: commutation, not noise-weighting.** Switching commutation off, with
everything else fixed, costs performance on a third of the pairs and never helps. Circuits with more
commuting gates gain more. On the independent test set the whole lead over SABRE disappears without commutation. **It also mostly disappears when RZZ reaches the router as CX, RZ, CX:** the QAOA lead falls from −6.87 [−8.18, −5.60] to −0.89 [−1.54, −0.17] SWAPs (section 7.13). The noise term saves no
SWAPs, and on real calibrations its gain in simulated fidelity cannot be told from zero. Error rates help in the choice of the placement (section 7.12). All of this is simulation, and no hardware
result isolates it.

**What the hardware showed.** On 54 QAOA circuits, from the same placement, CANDOR's routes scored +0.0126 [+0.0068, +0.0183] higher in Hellinger fidelity than SABRE's, as the model had predicted, and the saved gates explain it (section 8.8). Before that, across three runs on `ibm_fez`, under two calibrations and two different
qubit layouts, CANDOR's circuits scored higher on 15 of 18 pairs. But only one circuit of six was
clearly ahead every time, and run-to-run variation exceeded the shot-noise intervals. The honest
reading is that the *direction* held and the *size* is not established. The success-probability model
used to predict these results did not predict them reliably.

**How this stands against the published work.** The search reproduces Zulehner et al.'s method and
adds the measurement their paper leaves out — the cost of restricting candidate SWAPs, which on small
devices is zero. The commutation benefit is real but well short of the published figure, for reasons
traced in section 3.4 rather than explained away. The noise-adaptive claim was never tested here on hardware.
In simulation, error rates raise the predicted success mostly through the placement, which is what Murali et al. and the authors of t|ket⟩ report.

**In one sentence.** Error rates are worth using to choose where a circuit starts and hardly worth using to route it, and CANDOR's lead over SABRE
is a lead on circuits with many commuting gates that the router can recognise; everywhere else it does not hold.

---

## 15. Reproducibility

- **Pinned environment.** `requirements.lock.txt`, 76 packages, exact versions. Python 3.12.7,
  Qiskit 2.6.1, qiskit-aer 0.18.2, qiskit-ibm-runtime 0.51.0.
- **`reproduce.sh`** runs four stages from a clean clone: environment check against the lock file, the
  test suite twice (normally and under `python -O`), results regeneration, and figures.
- **Test count: 833**, passing both normally and under `-O` (29 December 2026).
- **Bit-exact regeneration.** From a clean clone, `results/results.csv` regenerates with **0 differing
  cells outside `runtime_s` and `mem_kb`**, and 107 of 107 numeric claims checked against the
  regenerated CSV matched. `tests/test_readme_numbers.py` now checks the README's main result tables against the files.
- **Claim audit.** `scripts/audit_claims.py` rebuilds the numeric statements of this report and of the README from the
  result files. `docs/CLAIM_AUDIT.md` lists what it found and what was corrected on 26 December 2026.
- **Manifest.** `results/run-manifest.txt` records the Python and Qiskit versions, backend, β, w, node
  budget, the inert time limit and the row count, and states that every fidelity and ESP value in
  `results.csv` is simulation.
- **Hardware records.** For each job: raw counts, the router and bit mapping, per-pub fidelity with
  intervals, per-circuit resources, the submission record, and five calibration comparison files. The
  IBM token appears nowhere — credentials load only through `QiskitRuntimeService()` with no
  arguments, pinned by a dedicated test module.

---

## 16. Appendix: source table

Every number in sections 1, 7, 8, 9 and 10 traces to one of these files.

| Claim | File |
|---|---|
| SWAPs, depth, ESP, fallback flags, unitary status, 84 rows, 12 methods | `results/results.csv` |
| β = 10, w = 1, node budget 20,000, inert time limit | `results/run-manifest.txt` |
| 29 completed / 37 fallback of 66 pairs | `results/week3/benchmark_summary.csv` |
| Corrected medians 0.8889 and 1.7368, win/tie/loss counts, and every figure they replace | `results/sabre_swap_correction/corrections.csv` |
| Fallback rates; search on versus off | `results/fallback_analysis/` |
| Improved fallback and the frozen comparison (section 7.10) | `results/fallback_experiment/`, `results/freeze_v0.2/headline.csv` |
| Placement against routing on real calibrations, ratios, shares of expected errors (section 7.12) | `results/real_calibration/` |
| Independent test set, commutation on and off, layouts, bias per family (section 7.12) | `results/fairness/independent_*.csv`, `development_strict.csv`, tables in [`INDEPENDENT_TABLES.md`](INDEPENDENT_TABLES.md) |
| ESP against density-matrix simulation | `results/esp_validation/` |
| First test set, equal effort and time, placements, β (section 7.11) | `results/fairness/`, tables in [`FAIRNESS_TABLES.md`](FAIRNESS_TABLES.md) |
| t\|ket⟩ and the 212-circuit sample (section 7.8) | `results/expanded_matrix/comparisons.csv`, `changes.csv`, `fallback_rates.csv` |
| Commutation ablation (9 of 26, 17 equal, 0 worse, mean 8.4%; 10 of 27, 9.4%); two-qubit gate ranges for completed and fallback runs | `results/week3/benchmark_set.csv` |
| ρ +0.6291 [+0.5468, +0.7015], 178 circuits | `results/week3/structure_summary.csv` |
| ρ +0.8610 [+0.5764, +0.9836] and +0.0506 [−0.3300, +0.4054] | `results/sabre_swap_correction/corrections.csv` |
| ESP 17 of 26, Hellinger 12 of 26 and 12 of 22, fallback 0 of 16 | `results/week3/noisy_simulation_summary.csv` |
| Hardware differences and intervals, 15 of 18, 7 of 18, 1 of 18 | `results/hardware/dcing41kg2os73eju370_fidelity.csv`, `dcj6uue3bgfs73dols90_fidelity.csv`, `dckkn6hkg2os73emh2v0_fidelity.csv` |
| Run-to-run spreads | `results/hardware/day1_vs_day2_hardware.csv`, `day2_vs_day3_hardware.csv` |
| Coupler 102-103 error 0.122049; median 0.002461 over 348 values; 342 of 352 changed | `results/hardware/calibration_compare_day2_execution_vs_day3_execution.json` |
| Submission-vs-execution calibration per run | `results/hardware/calibration_compare_day1_submit_vs_day1_execution.json`, `..._day2_submit_vs_day2_execution.json`, `..._day3_submit_vs_day3_execution.json` |
| Crossing counts, two-qubit gate totals, native depth, qubit layouts | the three `results/hardware/*_resources.json` files |
| ρ 0.2571, [−1.0000, +1.0000], p 0.6583 | `results/hardware/prediction_check.csv` |
| Restriction gap 0 on 200 of 200 instances | `results/restriction_gap.csv` |
| Scaling completion by width; bounded regime 0 of 6 | `results/week3/scaling_summary.csv` |
| Job IDs, times, calibration timestamps, shots | `results/hardware/jobs.jsonl`, `docs/HARDWARE_LOG.md` |
| Test count; bit-exact regeneration | `reproduce.sh` output |
| Every citation's identifier, status and what was and was not read | [`docs/REFERENCES.md`](REFERENCES.md) |
| CANDOR vs an independent exact solver, agreements, disagreements, timeouts, fallback rates | `results/optimality_check/`, [`docs/OPTIMALITY_CHECK.md`](OPTIMALITY_CHECK.md) |

### Published figures quoted in section 3

Other authors' reported results, on other devices and benchmarks. **Not** comparable with the
measurements above.

| Figure | Source | How it was obtained |
|---|---|---|
| Max-over-layer heuristic, 7-operation SWAP cost, frontier restriction, local optimality only, one-hour timeout; 24.0% fewer gates and 18.3% lower depth vs Qiskit on QX5; Qiskit timed out in 10 of 60 cases | Zulehner, Paler & Wille (2019), IEEE TCAD 38(7) | Read from the paper's own text |
| Four commutation rules complete for two consecutive gates over $\{R_x, R_z, \text{CNOT}\}$; Bridge gate; 44 RevLib circuits ≥10 qubits on `ibmqx3`; 34.7% avg (10.9–48.8%) **vs ZPW** with Bridge, 23.8% avg (7.1–42.1%) **vs ZPW** without, 45.5% avg **vs Qiskit's randomized router** without, 14.2% **vs their own Bridge-less variant**; trivial initial layout; runs under 15 minutes | Itoko, Raymond, Imamichi & Matsuo (2020), *Integration* 70:43–50 | Read from the paper's own text |
| Reverse traversal, decay term, ~10% fewer additional gates than the prior best algorithm, optimal on small benchmarks | Li, Ding & Xie (2019) | Abstract and secondary sources; full text not read |
| Average 2.9× (up to 18×) success-rate improvement over Qiskit | Murali et al. (2019) | Read from the paper's own text, 25 Dec 2026 |
| Depth optimality gaps 1.5×–12× (smaller device) and 5×–45× (larger); layout synthesis NP-complete | Tan & Cong (2021), IEEE Trans. Comput. 70(9) | Abstract, 25 Dec 2026; full text not read |
| Admissible max-over-remaining-gates heuristic with an optimality proof | Zhang et al. (2021), TOQM, ASPLOS '21, 360–374 | Read in full by the owner, 25 Dec 2026 |
| Product-of-two-qubit-fidelities cost inside SABRE's routing search, used to choose among SWAPs tied on distance; run on the Quafu cluster | Xu et al. (2025), QSteed, arXiv:2501.06993 | Routing section read, 25 Dec 2026 |
| Gate errors ≈16× more likely than coherence errors to cause failure on `bv-20` | Tannu & Qureshi (2019), ASPLOS '19, 987–999 | Owner's reading; not re-read this session |
