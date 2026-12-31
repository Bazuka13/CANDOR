# References

This file is the project's **single bibliography**. Every citation anywhere else in this repository
must agree with the entry here; where a document disagrees, this file is correct and the document is
the thing to fix.

Written 24 December 2026; statuses, authors and attributions revised 25 December 2026.

## How to read the status field

Each entry has **exactly one primary status**. Take the first line that applies:

| Primary status | Meaning |
|---|---|
| **IDENTIFIERS UNCONFIRMED** | The record (title, authors, venue, identifier) was not matched to a publisher or arXiv record. Do not cite it. |
| **NUMBERS UNVERIFIED** | The record is confirmed, but this repository attributes a figure or claim to the work that was not confirmed in its text or abstract. Check it before a submission repeats it. |
| **VERIFIED** | The record is confirmed, and every figure or claim attributed to the work here was found in its text or abstract. |

Flags are secondary. An entry may have none or several:

- **FULL TEXT NOT OBTAINED**: the full text was not read here.
- **OWNER-READ**: the project owner read the text; the figures quoted are theirs.
- **DROPPED**: recorded, but not relevant to this project's question.

A marker after the status says how the record was checked:

- **[api 2026-12-25]**: matched to the arXiv API (`export.arxiv.org/api/query`) or the Crossref API
  (`api.crossref.org`) on 25 December 2026.
- **[text 2026-12-25]**: also read, in the section named, in the paper's own text.

**A metadata record is not the paper.** Resolving a DOI confirms that the identifier points at the
work named; it does not confirm any figure quoted from inside it.

---

## 1. The search formulation

**[R1] Zulehner, A., Paler, A., & Wille, R.** *An Efficient Methodology for Mapping Quantum Circuits
to the IBM QX Architectures.* IEEE Transactions on Computer-Aided Design of Integrated Circuits and
Systems **38**(7):1226–1236, July 2019. DOI [10.1109/TCAD.2018.2846658](https://doi.org/10.1109/TCAD.2018.2846658).
Preprint [arXiv:1712.04722](https://arxiv.org/abs/1712.04722), December 2017.
**Status: NUMBERS UNVERIFIED** [api 2026-12-25]. Flags: OWNER-READ.

> **Correction to earlier citations.** Earlier drafts dated this work **2018**. The journal article is
> dated **July 2019** (volume 38, issue 7); the preprint is 2017. Neither is 2018.

CANDOR's closest ancestor: A\* over layer mappings with a max-over-frontier distance heuristic and
SWAP candidates restricted to the current layer. Their discarded baseline layer heuristic is the
maximum over the layer of $(|p| - 1) \cdot 7$ — numerically this project's $\max(d-1)$ scaled by
their seven-gate SWAP cost. **This project's heuristic is therefore not new, and section 3.2 of
`docs/PROJECT_REPORT.md` says so before a reader can raise it.**

**[R2] Itoko, T., Raymond, R., Imamichi, T., Matsuo, A., & Cross, A. W.** *Quantum circuit compilers using gate
commutation rules.* In Proceedings of the 24th Asia and South Pacific Design Automation Conference
(ASP-DAC '19), pp. 191–196, January 2019. DOI [10.1145/3287624.3287701](https://doi.org/10.1145/3287624.3287701).
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED.

> **Author correction, 25 December 2026.** The 24 December version left out the fifth author, Cross.

**[R3] Itoko, T., Raymond, R., Imamichi, T., & Matsuo, A.** *Optimization of quantum circuit mapping
using gate transformation and commutation.* Integration **70**:43–50, January 2020.
DOI [10.1016/j.vlsi.2019.10.004](https://doi.org/10.1016/j.vlsi.2019.10.004).
Preprint [arXiv:1907.02686](https://arxiv.org/abs/1907.02686), July 2019.
**Status: NUMBERS UNVERIFIED** [api 2026-12-25]. Flags: OWNER-READ.

> **Correction to earlier citations.** Earlier drafts cited a single "Itoko et al. (2019), *Integration*"
> entry. There are **two** papers: the ASP-DAC 2019 conference paper [R2] and this **2020** journal
> extension [R3]. The preprint `arXiv:1907.02686` is the preprint of **[R3]**, not of [R2]. The
> figures this project quotes belong to the paper the owner read; the year is **2020** for the
> journal version.

[R3] is the formulation this project adopts: a search over **(layout, blocking-gate set)** with a
**commutation-relaxed dependency graph** and a unit step cost. CANDOR extends it with a noise-weighted
step cost and implements a weaker commutation rule set with no Bridge gates.

Figures quoted in `docs/PROJECT_REPORT.md` §3.4, with the baseline each is measured against:

| Their configuration | Reduction in added gates | **Against** |
|---|---|---|
| Commutation + Bridge | 34.7% average (10.9%–48.8%) | Zulehner et al. [R1] |
| Commutation only, no Bridge | 23.8% average (7.1%–42.1%) | Zulehner et al. [R1] |
| Commutation only, no Bridge | 45.5% average | **Qiskit's randomized router** |
| Bridge's own contribution | 14.2% average | **their own Bridge-less variant**, not an external tool |

The 14.2% is an internal ablation. It is not a comparison against any other group's router, and must
never be quoted as one.

**[R4] Li, G., Ding, Y., & Xie, Y.** *Tackling the Qubit Mapping Problem for NISQ-Era Quantum
Devices.* In ASPLOS '19, pp. 1001–1014, April 2019.
DOI [10.1145/3297858.3304023](https://doi.org/10.1145/3297858.3304023).
Preprint [arXiv:1809.02573](https://arxiv.org/abs/1809.02573), September 2018.
**Status: NUMBERS UNVERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED. The figures
quoted come from the abstract and secondary sources.

SABRE: the baseline this project compares against.

**[R5] Zou, H., Treinish, M., Hartman, K., Ivrii, A., & Lishman, J.** *LightSABRE: A Lightweight and
Enhanced SABRE Algorithm.* [arXiv:2409.08368](https://arxiv.org/abs/2409.08368), September 2024.
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED.

Matters because Qiskit's `SabreSwap` **is** LightSABRE from Qiskit 1.3 onward, including the 2.6.1
pinned here. Every "Qiskit-Sabre" row in this project's results is LightSABRE, not the 2019
algorithm. See `docs/SABRE_COMPARISON_PLAN.md`.

**[R6] Zhang, C., Hayes, A. B., Qiu, L., Jin, Y., Chen, Y., & Zhang, E. Z.** *Time-optimal Qubit mapping.* In ASPLOS '21,
pp. 360–374, April 2021. DOI [10.1145/3445814.3446706](https://doi.org/10.1145/3445814.3446706).
**Status: VERIFIED** [api 2026-12-25]. Flags: OWNER-READ (in full, 25 December 2026). Everything below is
from the owner's reading.

TOQM, the nearest published exact A\* router.

- **Objective:** total circuit execution time in cycles, which is the depth of the transformed circuit.
  **Not SWAP count**, so its optimum and this project's are different things.
- **Heuristic:** the maximum over the remaining gates of $t_{min}(g) + len(g)$, in cycles. It has the same
  shape as this project's, a maximum over gates still to run. Two differences: this project counts SWAPs, and
  it takes the maximum only over the gates that are ready now.
- **Proof:** Lemma A.1 shows $h$ is a lower bound on every path from a node to a terminal node. Lemma 5.1
  concludes that $f = g + h$ is admissible. Theorem 5.2 claims completeness and optimality on three
  conditions: finite branching, a cost that increases with every transition, and admissibility.
- **Pruning:** no separate proof that their equivalence and comparative pruning keeps the optimum, beyond an
  informal argument in Section 4.2. A closed set and node reopening are not discussed.
- **Exact mode, reported reach:** QFT-6 on a linear-nearest-neighbour device in under 1 second, and QFT-8 on a
  2×4 grid in under 30 seconds. Table 1 covers 3-5 qubit benchmarks on a 5-qubit device.
- **Approximate mode, stated to be not optimal:** top-k pruning with k = 10, a queue threshold of 2,000 and a
  cut size of 1,000.
- **Used here:** `heuristic="remaining"` takes this project's bound over all remaining gates, as TOQM's does.
  **The idea is theirs.** It is off by default unless `docs/FREEZE_v0.2.md` says otherwise
  (`docs/FALLBACK_EXPERIMENT.md`).

An admissible heuristic of this kind is therefore established prior art, and `docs/ADMISSIBILITY.md` is a
write-up of a known argument applied to this project's cost model, not a new result.

---

## 2. The noise-weighted cost

**[R7] Murali, P., Baker, J. M., Javadi-Abhari, A., Chong, F. T., & Martonosi, M.** *Noise-Adaptive
Compiler Mappings for Noisy Intermediate-Scale Quantum Computers.* In ASPLOS '19, pp. 1015–1029,
April 2019. DOI [10.1145/3297858.3304075](https://doi.org/10.1145/3297858.3304075).
Preprint [arXiv:1901.11054](https://arxiv.org/abs/1901.11054), January 2019.
**Status: VERIFIED** [text 2026-12-25: abstract, §4.4, §4.5, §5].

**This is the paper to cite for the log-fidelity cost.** Its Eq. 12 maximises
$\omega \sum \log \epsilon_{readout} + (1-\omega) \sum \log \epsilon_{CNOT}$, where $\epsilon$ is a
reliability. The swap paths a CNOT needs are priced inside its reliability, and the heuristic versions
route along most-reliable paths found by Dijkstra's algorithm on negative-log CNOT error weights.

Both success-rate figures in circulation are in the paper, against **different baselines**: an average
of 2.9× (up to 18×) over Qiskit, and up to 9× over an optimal but calibration-unaware compiler.

**[R8] Murali, P., McKay, D. C., Martonosi, M., & Javadi-Abhari, A.** *Software Mitigation of
Crosstalk on Noisy Intermediate-Scale Quantum Computers.* In ASPLOS '20, pp. 1001–1016, March 2020.
DOI [10.1145/3373376.3378477](https://doi.org/10.1145/3373376.3378477).
**Status: VERIFIED** [text 2026-12-25: §7.3].

Its Eq. 15, $\min \sum_g \log g.\epsilon + \sum_q \log q.\epsilon$, is the objective of a crosstalk
**scheduler**. The input circuit already "includes the necessary SWAP instructions", so it chooses when
gates run, not which route they take.

> **Resolved 25 December 2026: which Murali paper carries the log-fidelity objective.** Both contain
> one. Only the **2019** paper [R7] uses it for mapping and routing, so that is the citation for this
> project's cost. The repository said "ASPLOS 2020" until this date. The formula quoted with that
> attribution is this paper's Eq. 15, which is about scheduling.

**[R9] Sadlier, R. J., & Humble, T. S.** *Near-optimal routing of noisy quantum states.* In Quantum
Communications and Quantum Imaging XVII (Proc. SPIE), September 2019.
DOI [10.1117/12.2526670](https://doi.org/10.1117/12.2526670).
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED.

Identified on 25 December 2026 by an author search. The abstract (OSTI record 1561585) describes routing
that "minimize[s] the overall error of data movement". It does not say the cost is a log-fidelity, so
this project cites it for noise-adaptive routing only.

**[R10] Xu, H.-Z., Wang, Z.-A., Feng, Y.-L., Chen, Y., Zhang, X., Wang, J., Chai, X.-D., Zhuang, W.-F.,
Jin, Y.-X., Jin, Y., Yu, H., Fan, H., Hu, M.-J., & Liu, D. E.** *QSteed: A Resource-Virtualized and
Hardware-Aware Quantum Compilation Framework for Real Quantum Computing Processors.*
[arXiv:2501.06993](https://arxiv.org/abs/2501.06993), January 2025.
**Status: VERIFIED** [text 2026-12-25: routing section].

The closest prior art to this project's cost function. QSteed replaces the distance matrix in SABRE's
cost with a **fidelity matrix**, the product of two-qubit gate fidelities along the best path, and runs
on the Quafu superconducting cluster. Its router keeps the SWAPs with the lowest distance cost and uses
the fidelity cost to choose among them. This project's cost is of the same family, and is **not** a new
idea.

**[R11] Ferrari, D., & Amoretti, M.** *Noise-Adaptive Quantum Compilation Strategies Evaluated with
Application-Motivated Benchmarks.* [arXiv:2108.11874](https://arxiv.org/abs/2108.11874), August 2021.
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED.
**Corrected on 29 December 2026:** the abstract does say that the proposed strategy assumes a heavy-hexagon lattice. An earlier version of this entry said the opposite.

**[R12] Tannu, S. S., & Qureshi, M. K.** *Not All Qubits Are Created Equal: A Case for
Variability-Aware Policies for NISQ-Era Quantum Computers.* In ASPLOS '19, pp. 987–999, April 2019.
DOI [10.1145/3297858.3304007](https://doi.org/10.1145/3297858.3304007).
**Status: NUMBERS UNVERIFIED** [api 2026-12-25]. Flags: OWNER-READ. **Unconfirmed claim:** the 16× figure. An open
preprint of the same work is [arXiv:1805.10224](https://arxiv.org/abs/1805.10224).

**This project's defence for having no T1/T2 term in its cost function.** Tannu & Qureshi report that
on `bv-20`, gate errors are about **16× more likely than coherence errors** to cause a program to
fail. A cost model that prices couplers by two-qubit gate error and omits idle decoherence is
therefore pricing the dominant term. The figure is the owner's reading; confirm it against the paper
before quoting it in a submission.

**[R13] Nation, P. D., & Treinish, M.** *Suppressing Quantum Circuit Errors Due to System
Variability.* PRX Quantum **4**:010327, March 2023.
DOI [10.1103/PRXQuantum.4.010327](https://doi.org/10.1103/PRXQuantum.4.010327).
**Status: VERIFIED** [api 2026-12-25]. The arXiv version ([2209.15512](https://arxiv.org/abs/2209.15512), v2) was read on 31 December 2026, except the end of the appendix.

**What it is cited for (paper, section 4.9):** in section V the authors say of their own scores that the calibration data leaves out spectator qubits and crosstalk, and that the resulting fidelities are better read as upper bounds. They state this as a limit and do not measure it. In section IV they put their few negative results down to drift of the device or to errors the cost leaves out.

> **Characterisation warning.** This project has repeatedly needed the observation that reported
> calibration data can be stale relative to execution. In Nation & Treinish that remark refers to
> **their reference on Google processors** — it is **not** a self-assessment of their own method or of
> IBM's calibration pipeline. Do not quote it as one. This project's own evidence for calibration
> drift is its own measurement: 342 of 352 coupler error values changed between the day-2 and day-3
> snapshots (`results/hardware/calibration_compare_day2_execution_vs_day3_execution.json`).

**[R14] Pati, C., & Simmhan, Y.** *Per-Phase Fidelity Attribution for Quantum Compilers using HBR
Decomposition.* [arXiv:2605.07876](https://arxiv.org/abs/2605.07876), May 2026.
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED.

Identified on 25 December 2026. Its hardware is IBM Heron (heavy-hex) and IonQ Forte. Not currently
cited elsewhere in this repository.

---

## 3. Optimality, benchmarks and reference solvers

**[R15] Wille, R., & Burgholzer, L.** *MQT QMAP: Efficient Quantum Circuit Mapping.*
[arXiv:2301.11935](https://arxiv.org/abs/2301.11935), January 2023.
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED. The software was
used directly: see `docs/OPTIMALITY_CHECK.md`.

A pip-installable A\* heuristic qubit mapper *and* an SMT-based exact mapper already exist and are
maintained. This project uses QMAP's **exact** mapper as the independent reference solver for its
5-7 qubit optimality check; it does not claim to provide a mapper that QMAP does not.

**[R16] Wille, R., Burgholzer, L., & Zulehner, A.** *Mapping Quantum Circuits to IBM QX Architectures
Using the Minimal Number of SWAP and H Operations.* In DAC '19, pp. 1–6, June 2019.
DOI [10.1145/3316781.3317859](https://doi.org/10.1145/3316781.3317859).
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED.

The exact-mapping formulation behind QMAP's exact method.

**[R17] Tan, B., & Cong, J.** *Optimality Study of Existing Quantum Computing Layout Synthesis Tools.*
IEEE Transactions on Computers **70**(9):1363–1373, September 2021.
DOI [10.1109/TC.2020.3009140](https://doi.org/10.1109/TC.2020.3009140).
Preprint [arXiv:2002.09783](https://arxiv.org/abs/2002.09783), February 2020.
**Status: VERIFIED** [api 2026-12-25] and abstract. Flags: FULL TEXT NOT OBTAINED.

> **Correction to earlier citations.** The journal article is dated **2021**, not 2020. The 2020 date
> belongs to the preprint and to the DOI's own string. Cite it as "Tan & Cong, IEEE Trans. Comput.
> 70(9), 2021; preprint arXiv:2002.09783, 2020".

QUEKO: benchmarks with known optimal depth, so a tool's optimality gap can be measured rather than
estimated. This is why this project never states optimality without its conditions.

> **Checked 25 December 2026.** The abstract says "we also prove the NP-completeness of the layout
> synthesis problem", so that attribution is correct. It also gives the depth gaps the report quotes:
> 1.5-12× on a smaller device and 5-45× on a larger one.

**[R18] Ping, S., Lin, W.-H., Tan, D. B., & Cong, J.** *Assessing Quantum Layout Synthesis Tools via
Known Optimal-SWAP Cost Benchmarks.* [arXiv:2502.08839](https://arxiv.org/abs/2502.08839), February
2025. **Status: VERIFIED** [api 2026-12-25] and abstract. Flags: FULL TEXT NOT OBTAINED.

QUBIKOS. The abstract reports a SWAP optimality gap of **63×** for LightSABRE, 117× for ML-QLS, 250×
for QMAP and 330× for t|ket⟩. A 12.17× figure for a Rochester-like device, in earlier notes, was not
found in the abstract. Neither is quoted elsewhere in this repository.

**[R19] Miltzow, T., Narins, L., Okamoto, Y., Rote, G., Thomas, A., & Uno, T.** *Approximation and
Hardness for Token Swapping.* [arXiv:1602.05150](https://arxiv.org/abs/1602.05150), February 2016.
**Status: VERIFIED** [api 2026-12-25] and abstract. Flags: FULL TEXT NOT OBTAINED.

The abstract claims a **4-approximation** and APX-hardness. It does not claim NP-completeness, which
[R20] calls already known; who proved it first was not checked.

**[R20] Hiken, S., & Wein, N.** *Improved Hardness-of-Approximation for Token Swapping.*
[arXiv:2410.19638](https://arxiv.org/abs/2410.19638), October 2024.
**Status: VERIFIED** [api 2026-12-25] and abstract. Flags: FULL TEXT NOT OBTAINED.

The abstract gives an inapproximability result (NP-hard to approximate better than **14/13**) and two
barrier results. It calls NP-completeness and the 4-approximation previously known.

**[R21] Bansal, I., Günlük, O., & Shapley, R.** *Parallel Token Swapping for Qubit Routing.*
[arXiv:2411.18581](https://arxiv.org/abs/2411.18581), November 2024.
**Status: NUMBERS UNVERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED. **Unconfirmed claims:**
that ladders are covered, and that heavy-hex is left open.

The abstract gives the first constant-factor approximation algorithms for parallel token swapping on
**cycles, subdivided stars and grids**. The owner's reading adds ladders, and that heavy-hex is left
open. The abstract mentions neither.

**[R22] Kattemölle, J., & Hariharan, S.** *Line-graph qubit routing: from kagome to heavy-hex and
more.* [arXiv:2306.05385](https://arxiv.org/abs/2306.05385), June 2023.
**Status: VERIFIED** [api 2026-12-25] and abstract. Flags: FULL TEXT NOT OBTAINED.

> **Corrections to earlier citations.** The year is **2023**, not 2025. The surname is **Kattemölle**.
> Cite its bound **with the condition**: when the algorithm's coupling graph is a line graph and the
> hardware graph is a heavy graph, such as heavy-hex, the SWAP overhead is at most twice the number of
> two-qubit gates. It is not a bound for arbitrary circuits on heavy-hex.

**[R23] Ito, T., Kakimura, N., Kamiyama, N., Kobayashi, Y., & Okamoto, Y.** *Algorithmic Theory of Qubit
Routing.* In Algorithms and Data Structures (WADS 2023), Lecture Notes in Computer Science,
pp. 533–546, 2023. DOI [10.1007/978-3-031-38906-1_35](https://doi.org/10.1007/978-3-031-38906-1_35).
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED.

Cite no theorem from this work without reading it.

**[R24] Siraichi, M. Y., Santos, V. F. dos, Collange, C., & Pereira, F. M. Q.** *Qubit allocation.*
In CGO 2018, pp. 113–125, February 2018. DOI [10.1145/3168822](https://doi.org/10.1145/3168822).
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED.

> **Author correction.** Earlier drafts listed the third author as "Oliveira, C." The Crossref record
> gives **Collange** (Caroline Collange). Fix this wherever it appears.

**[R25] Siraichi, M. Y., Santos, V. F. dos, Collange, C., & Pereira, F. M. Q.** *Qubit allocation as a
combination of subgraph isomorphism and token swapping.* Proceedings of the ACM on Programming Languages
**3**(OOPSLA):1–29, October 2019. DOI [10.1145/3360546](https://doi.org/10.1145/3360546).
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED.

**[R26] Botea, A., Kishimoto, A., & Marinescu, R.** *On the Complexity of Quantum Circuit Compilation.*
Proceedings of the International Symposium on Combinatorial Search **9**(1):138–142 (SoCS 2018).
DOI [10.1609/socs.v9i1.18463](https://doi.org/10.1609/socs.v9i1.18463).
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED.

> **Venue resolved 25 December 2026.** It is **SoCS**, not ICAPS vol. 28, pp. 419–427, and the title does
> not end in "to Restricted Architectures". Crossref dates the record 2021; the year 2018 is the owner's.

**[R27] Niu, S., Suau, A., Staffelbach, G., & Todri-Sanial, A.** *A Hardware-Aware Heuristic for the Qubit
Mapping Problem in the NISQ Era.* IEEE Transactions on Quantum Engineering **1**:1–14, 2020.
DOI [10.1109/TQE.2020.3026544](https://doi.org/10.1109/TQE.2020.3026544).
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED.

---

## 4. Other routers cited by name

These are cited as evidence that a mechanism is **standard practice**, never for a numeric comparison.

**[R28] Sivarajah, S., Dilkes, S., Cowtan, A., Simmons, W., Edgington, A., & Duncan, R.**
*t|ket⟩: a retargetable compiler for NISQ devices.* Quantum Science and Technology **6**(1):014003,
published online 6 November 2020. DOI [10.1088/2058-9565/ab8e92](https://doi.org/10.1088/2058-9565/ab8e92),
[arXiv:2003.10611](https://arxiv.org/abs/2003.10611).
**Status: VERIFIED** [text 2026-12-25: §7, §9.2, §10, arXiv version]. Flags: OWNER-READ (section 7 in full).

- **Routing by noise, tried and not kept (§7.2).** They scored candidate SWAPs by the noise estimated to
  accumulate while realising the interactions of the first slice. That score could not reliably tell when
  using more than the fewest SWAPs would improve fidelity, and they conclude that minimising SWAP overhead
  generally gave better results. **No data, metric or interval is given for this finding.**
- **Noise-aware placement (§7.1, §9.2).** Candidate partial placements are scored for expected overall
  fidelity from device-reported error data, and the best one is kept. On random circuits of 4 and 8 qubits on
  `ibmq_16_melbourne` it lowered the mean Jensen-Shannon divergence further than plain graph placement (§9.2.4).
- **How the router works (§7.2).** Two-qubit gates are taken in time order, in slices. Candidate placements,
  each one SWAP away, are scored by distance in the first slice, and ties are broken by later slices. The
  scoring function is described in words; no formula is published. A distributed CX may replace the SWAP.
- **Their own caveats.** They call their placement noise model very naive (§10), and note that because device
  noise is heterogeneous, minimal-SWAP routing may not always be best (§7.2).

This project's comparison with the first point is in `docs/COST_FUNCTION_EXPERIMENT.md`.

**[R29] Cowtan, A., Dilkes, S., Duncan, R., Krajenbrink, A., Simmons, W., & Sivarajah, S.** *On the
qubit routing problem.* TQC 2019. [arXiv:1902.08091](https://arxiv.org/abs/1902.08091), February 2019.
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED. The
TQC proceedings DOI and pages were not looked up.

> **Author-name correction.** README.md reference 1 lists "Dilkes, R."; the arXiv record gives
> **Silas Dilkes**. Fix the initial.

**[R30] Sinha, A., Azad, U., & Singh, H.** *Qubit Routing using Graph Neural Network aided Monte
Carlo Tree Search.* [arXiv:2104.01992](https://arxiv.org/abs/2104.01992), April 2021 (v2 March 2022);
AAAI 2022. **Status: VERIFIED** [text 2026-12-29: the passages that name the router]. Flags: FULL TEXT NOT OBTAINED. The paper says "our procedure (referred to as QRoute)".

**The reason this project was renamed.** The owner records that these authors named their router
**QRoute** and published code importable as `qroute`. The first half was confirmed in the text of the paper on
29 December 2026. The rename is decision **D-42** in `docs/DECISIONS.md`.

**[R31] Xu, K., Wang, Y., & Li, D.** *TANGO: A Robust Qubit Mapping Algorithm via Two-Stage Search and
Bidirectional Look.* [arXiv:2503.07331](https://arxiv.org/abs/2503.07331), **March 2025**.
**Status: NUMBERS UNVERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED. **Unconfirmed claim:**
the bounded fallback.

> **Correction to earlier citations.** The year is **2025**, not 2026.

**[R32] Yang, Z., Zhang, K., Tian, X., Ren, X., Liu, Y., Li, Y., Ding, D., Chen, J., & Xie, Y.**
*Unifying Qubit Routing Across Diverse Quantum ISAs via Canonical Representation.*
[arXiv:2511.04608](https://arxiv.org/abs/2511.04608), **November 2025**.
**Status: VERIFIED** [api 2026-12-25] and abstract. Flags: FULL TEXT NOT OBTAINED.

CANOPUS. The correct characterisation is **unifying qubit routing across quantum instruction set
architectures via a canonical representation**.

> **Figures deliberately absent.** Gate-count, depth and peak figures (2–11%, 2–10%, 37–48%) were
> attributed to this paper in earlier notes. **They are not quoted anywhere in this repository and
> must not be reintroduced**: the paper contains **no commutativity ablation**, so an ablation-shaped
> reading of its numbers would be wrong whatever the values are.

**[R33] Huang, C.-Y., Lien, C.-H., & Mak, W.-K.** *Reinforcement Learning and DEAR Framework for
Solving the Qubit Mapping Problem.* In ICCAD '22, pp. 1–9, October 2022.
DOI [10.1145/3508352.3549472](https://doi.org/10.1145/3508352.3549472).
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED.

**[R34] Huang, C.-Y., & Mak, W.-K.** *Efficient Qubit Routing Using a Dynamically Extract-and-Route
Framework.* IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems
**43**(10):2978–2989, October 2024. DOI [10.1109/TCAD.2024.3387290](https://doi.org/10.1109/TCAD.2024.3387290).
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED.

> **The guessed DOI.** On 24 December a DOI was constructed for this entry and resolved to an unrelated
> paper on eFPGA accelerators, so none was printed. The one above came from a Crossref title search and
> matches the volume, issue and pages the owner had recorded.
>
> **Characterisation correction.** DEAR's journal version is an **IEEE TCAD article**, not a
> conference paper. It originates from [R33].
>
> **Figures deliberately absent.** "19.1% fewer additional gates" and "77.5% runtime reduction" are
> **not quoted anywhere in this repository** and must not be reintroduced while the body text is
> unread.

**[R35] Cheng, C.-Y., Yang, C.-Y., Kuo, Y.-H., Wang, R.-C., Cheng, H.-C., & Huang, C.-Y.** *Robust Qubit
Mapping Algorithm via Double-Source Optimal Routing on Large Quantum Circuits* (Duostra). ACM Transactions
on Quantum Computing **5**(3):1–26, September 2024. DOI [10.1145/3680291](https://doi.org/10.1145/3680291).
Preprint [arXiv:2210.01306](https://arxiv.org/abs/2210.01306).
**Status: NUMBERS UNVERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED. **Unconfirmed claim:**
the bounded fallback, which is why it is cited.

> **If a figure from this work is ever quoted**, the reported 4.5–25.7% range spans **five different
> baselines** and is not a single comparison: 4.5% against MQT QMAP, 5.2% against TOQM, 16.3% against
> t|ket⟩, 20.7% against Qiskit, 25.7% against SABRE. Quoting "25.7%" unqualified names the weakest
> baseline in the set.

**[R36] Li, S., Zhou, X., & Feng, Y.** *Qubit Mapping Based on Subgraph Isomorphism and Filtered
Depth-Limited Search* (FIDLS). IEEE Transactions on Computers **70**(11):1777–1788, November 2021.
DOI [10.1109/TC.2020.3023247](https://doi.org/10.1109/TC.2020.3023247).
Preprint [arXiv:2004.07138](https://arxiv.org/abs/2004.07138).
**Status: NUMBERS UNVERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED. **Unconfirmed claim:**
the bounded fallback, which is why it is cited.

**[R37] Xu, K., Li, Z., Liu, X., Li, D., & Wang, Y.** *An Efficient Iterative Algorithm for Qubit Mapping
via Layer-Weight Assignment and Search Space Reduction* (HAIL). Advanced Quantum Technologies
**8**(10):e2500125, October 2025. DOI [10.1002/qute.202500125](https://doi.org/10.1002/qute.202500125).
Preprint [arXiv:2502.07536](https://arxiv.org/abs/2502.07536).
**Status: NUMBERS UNVERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED. **Unconfirmed claim:**
the bounded fallback, which is why it is cited.

**[R38] Tan, B., & Cong, J.** *Optimal Qubit Mapping with Simultaneous Gate Absorption* (OLSQ-GA). In
ICCAD '21, pp. 1–8, November 2021.
DOI [10.1109/ICCAD51958.2021.9643554](https://doi.org/10.1109/ICCAD51958.2021.9643554).
Preprint [arXiv:2109.06445](https://arxiv.org/abs/2109.06445).
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED. Not cited elsewhere
in this repository.

> **If it is ever cited**, every headline figure needs its condition attached: the ~50% depth and
> ~100% SWAP reductions are against **TB-OLSQ**, not SABRE; the 272× speedup is on **QV64**, not QAOA;
> the QAOA results run on a **Sycamore sub-graph**, not heavy-hex; and "100% SWAP reduction" means the
> SWAPs were **absorbed into neighbouring gates**, not that no permutation was needed.

**[R39] Quetschlich, N., Burgholzer, L., & Wille, R.** *MQT Bench: Benchmarking Software and Design
Automation Tools for Quantum Computing.* Quantum **7**:1062, July 2023.
DOI [10.22331/q-2023-07-20-1062](https://doi.org/10.22331/q-2023-07-20-1062).
Preprint [arXiv:2204.13719](https://arxiv.org/abs/2204.13719).
**Status: VERIFIED** [api 2026-12-25] and abstract. Flags: FULL TEXT NOT OBTAINED. The
source of this project's `mqt` benchmark loader.

> **Figures deliberately absent.** A characterisation of "126 circuits, at most 16 qubits, from
> RevLib" is **wrong** and is not stated anywhere in this repository: MQT Bench ships **more than
> 70,000 circuits at 2 to 130 qubits**. If the benchmark set is described in a draft, describe the
> subset this project actually used, from `results/`, not the library's size.

**[R40] Lu, B., Wang, P., Chen, Z., Liu, H., Sun, T., Duan, P., Wu, Y., & Guo, G.** *CAMEL:
Physically Inspired Crosstalk-Aware Mapping and gatE scheduLing for Frequency-Tunable Quantum Chips.*
[arXiv:2311.18160](https://arxiv.org/abs/2311.18160), November 2023.
**Status: NUMBERS UNVERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED, DROPPED.
**Unconfirmed claim:** the form of the scoring function.

> **Reason for dropping:** the owner records that CAMEL's score, $(|g_{exc}| - 3|s|)/t_{end}$,
> contains **no error-rate term**, so it is a crosstalk-and-schedule objective rather than a
> fidelity-weighted routing cost of the kind this project studies. The scoring function was not read
> in the text here, and the abstract does speak of compromised fidelity — **if this work is ever
> brought back into the related-work section, read the score first.**

**[R41] Li, T., Zhao, Z., & Yin, J.** *Adaptive Fidelity Estimation for Quantum Programs with
Graph-Guided Noise Awareness* (QuFid). [arXiv:2601.14713](https://arxiv.org/abs/2601.14713), January
2026. **Status: VERIFIED** [api 2026-12-25] and abstract. Flags: FULL TEXT NOT OBTAINED, DROPPED.

> **Reason for dropping:** QuFid determines **measurement budgets** for already-transpiled circuits.
> It is a shot-budget planner, not a mapper, and shares no decision variable with a router.

**[R42] Li, S.** *dSABRE: A SABRE-Style Router for Multi-Core Distributed Quantum Computers.*
[arXiv:2605.21960](https://arxiv.org/abs/2605.21960), May 2026.
**Status: VERIFIED** [text 2026-12-25: acknowledgments].

Cited in `docs/DISCLOSURE.md` as a precedent. Its acknowledgments say the author "used Anthropic's Claude
(via Claude Code)" for refactoring, benchmark scripts, figure sources and copy-editing.

---

## 5. Hardware and error-model background

**[R43] Chamberland, C., Zhu, G., Yoder, T. J., Hertzberg, J. B., & Cross, A. W.** *Topological and
Subsystem Codes on Low-Degree Graphs with Flag Qubits.* Physical Review X **10**:011022, January 2020.
DOI [10.1103/PhysRevX.10.011022](https://doi.org/10.1103/PhysRevX.10.011022).
**Status: VERIFIED** [api 2026-12-25] and abstract. Flags: FULL TEXT NOT OBTAINED. Preprint
[arXiv:1907.09528](https://arxiv.org/abs/1907.09528).

The published source for **why a heavy-hexagonal lattice suits superconducting qubits**: the abstract says
the low-degree layout minimises frequency collisions and crosstalk while supporting error correction.

**[R44] IBM Quantum.** Processor types, coupling maps and calibration data.
<https://quantum.cloud.ibm.com/docs/>
**Status: VERIFIED** [by use]. The calibration snapshots in `results/hardware/` were retrieved through
`QiskitRuntimeService` from these systems, and `docs/HARDWARE_LOG.md` records the job IDs and
calibration timestamps.

> **This pair, [R43] and [R44], replaces an earlier citation to a non-existent "Ferrari et al. 2023"
> heavy-hex paper.** Claims about why IBM uses heavy-hex should cite IBM's own published material and
> [R43], not a secondary paper.

**[R47] Alahamade, W. O.** *Feasibility-Correct Orchestration of Hybrid Quantum-Classical Workloads Under
Quality Constraints: What Capacity-Based Placement Misses, and What Transpilation Cost Structure Implies
for Cross-Backend Reuse.* IEEE Access 14, 182884–182896 (2026).
[DOI 10.1109/ACCESS.2026.3753429](https://doi.org/10.1109/ACCESS.2026.3753429).
**Status: VERIFIED** [api 2026-12-28: Crossref]. Flags: OWNER-READ (in full, 28 December 2026). Open access, CC BY.
Eq. 1, register-wide: ESP1 = G · exp(−D/T2). Eq. 2, per qubit: ESP2 = G · [(1 + exp(−D/T2))/2]^n. G is the product of the gate
fidelities, D the circuit duration, n the register size. On 1,056 routed instances the register-wide form is optimistic in 57.7%, by up
to 0.21, and the per-qubit form never under Pauli noise. The formulas and these figures were confirmed by the owner from the full text;
the abstract alone says 58%.

**[R48] Shi, Y., Leung, N., Gokhale, P., Rossi, Z., Schuster, D. I., Hoffmann, H., & Chong, F. T.** *Optimized Compilation of
Aggregated Instructions for Realistic Quantum Computers.* ASPLOS 2019.
[DOI 10.1145/3297858.3304018](https://doi.org/10.1145/3297858.3304018), [arXiv:1902.01474](https://arxiv.org/abs/1902.01474).
**Status: VERIFIED** [arXiv page and HTML, 2026-12-28]. Detects commuting CNOT-Rz-CNOT blocks and uses them to reorder the gate
dependence graph. The block detection in `candor/circuit.py` (`merge_zz_blocks`, on by default since 28 December 2026) follows this idea and is not new.

---

## 6. Deleted entries

Two items that appeared in earlier notes or drafts are **deleted**, not weakened. Neither is cited
anywhere in the current working tree. A third was deleted in error and is restored as [R45].

| Deleted entry | Why |
|---|---|
| "Huang et al. (2023)", a routing review | **Could not be identified.** No work matching this description was found. Nothing in this repository depends on it. |
| "Ferrari et al. (2023)", heavy-hex rationale | **Could not be identified.** The heavy-hex rationale is cited to [R43] and [R44] instead. Note that **[R11] is a real and different Ferrari paper** — do not conflate them. |

**[R45] van der Schoot, W., de Kok, W., & Phillipson, F.** *Optimizing Qubit Routing with Bridge Gates:
Extending Quantum Circuit Efficiency Across Arbitrary Distances.* In Quantum Engineering Sciences and
Technologies for Industry and Services (QUEST-IS 2025), Communications in Computer and Information
Science, pp. 320–328, 2026.
DOI [10.1007/978-3-032-13852-1_32](https://doi.org/10.1007/978-3-032-13852-1_32).
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED.

> **Correction, 25 December 2026: this entry was wrongly deleted.** The 24 December version said no such
> author list existed, that "Schoot" was a corruption of "Schoute", and that naming an author here would
> be fabrication. Crossref lists **Ward van der Schoot** as first author, so "Schoot et al." in the
> earlier draft was right. The page range is also corrected, from 301–310.

**[R46] Berthusen, N., Devulapalli, D., Schoute, E., Childs, A. M., Gullans, M. J., Gorshkov, A. V.,
& Gottesman, D.** *Toward a 2D Local Implementation of Quantum LDPC Codes.*
[arXiv:2404.17676](https://arxiv.org/abs/2404.17676), April 2024.
**Status: VERIFIED** [api 2026-12-25]. Flags: FULL TEXT NOT OBTAINED, DROPPED. Recorded while
tracing the name in [R45], which turned out to be unrelated. Not cited elsewhere in this project.

---

## 7. Counts

| Primary status | Entries |
|---|---|
| VERIFIED | 38 |
| NUMBERS UNVERIFIED | 10 |
| IDENTIFIERS UNCONFIRMED | 0 |
| **Total** | **48** |

`tests/test_references.py` checks that every entry has exactly one primary status and that this table
matches. The 24 December table summed to 75 across 46 entries, because it counted several labels per
entry. NOT OBTAINED describes what was read rather than whether the record is right, so it is now a flag;
35 entries carry it.

**Identifier audit, 25 December 2026.** All 37 identifiers in the 24 December version (22 arXiv, 15 DOI)
were looked up again. Each resolved to the work it is printed with, so **none was downgraded**. The 13
works that had no confirmed record, [R9], [R14], [R23], [R25], [R26], [R27], [R34] to [R39] and [R45],
now have one, found by title or author search.

**Before submission:** the NUMBERS UNVERIFIED entries whose claims the README or report repeats are
[R1], [R3], [R4], [R12], [R31], [R35], [R36] and [R37]. [R6] left this list on 25 December 2026, and [R47] on 28 December 2026,
when the owner had read them in full. [R30] left it on 29 December 2026: its open claim was the name of the router, which stands in the text.

## 8. Rule for adding an entry

**Do not add a citation that has not been looked up, unless it is marked IDENTIFIERS UNCONFIRMED in this
file.** Constructing a DOI from a pattern is fabricating a citation — one was
constructed during the writing of this file, resolved to an unrelated paper, and is recorded at [R34]
as a warning rather than quietly dropped.
