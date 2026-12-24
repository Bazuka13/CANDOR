# References

This file is the project's **single bibliography**. Every citation anywhere else in this repository
must agree with the entry here; where a document disagrees, this file is correct and the document is
the thing to fix.

Written 24 December 2026, at commit `f56f865`.

## How to read the status field

Each entry carries a status describing **the citation record**, not the quality of the work:

| Status | Meaning |
|---|---|
| **VERIFIED** | Title, authors, venue and identifier were checked against the publisher's or arXiv's own metadata record. |
| **NUMBERS UNVERIFIED** | The identifiers are verified, but a figure or characterisation attributed to the work was not read in its own text. |
| **IDENTIFIERS UNCONFIRMED** | The work is real and relevant, but its DOI, arXiv ID, volume or page range has not been confirmed against a metadata record. Do not print the identifier in a submission until it is. |
| **NOT OBTAINED** | The full text, or a specific part of it, has not been read. Anything taken from the work is secondhand. |

A second marker says **how** the record was checked:

- **[api 2026-12-24]** — resolved against the arXiv API (`export.arxiv.org/api/query`) or the Crossref
  API (`api.crossref.org`) on 24 December 2026, in the session that wrote this file. The title,
  author list, year, venue and pagination recorded below come from that response.
- **[owner]** — recorded from the project owner's own reading of the paper. Section 3.0 of
  `docs/PROJECT_REPORT.md` names which papers were read in full.
- **[secondhand]** — from abstracts, publisher listings or secondary summaries.

**A metadata record is not the paper.** Resolving a DOI confirms that the identifier points at the
work named; it does not confirm any figure quoted from inside it. Entries whose figures this project
quotes are marked NUMBERS UNVERIFIED unless the owner read the text.

---

## 1. The search formulation

**[R1] Zulehner, A., Paler, A., & Wille, R.** *An Efficient Methodology for Mapping Quantum Circuits
to the IBM QX Architectures.* IEEE Transactions on Computer-Aided Design of Integrated Circuits and
Systems **38**(7):1226–1236, July 2019. DOI [10.1109/TCAD.2018.2846658](https://doi.org/10.1109/TCAD.2018.2846658).
Preprint [arXiv:1712.04722](https://arxiv.org/abs/1712.04722), December 2017.
**Status: VERIFIED [api 2026-12-24]**; quoted figures **NUMBERS UNVERIFIED [owner]** — the owner read
the text, this session did not.

> **Correction to earlier citations.** Earlier drafts dated this work **2018**. The journal article is
> dated **July 2019** (volume 38, issue 7); the preprint is 2017. Neither is 2018.

CANDOR's closest ancestor: A\* over layer mappings with a max-over-frontier distance heuristic and
SWAP candidates restricted to the current layer. Their discarded baseline layer heuristic is the
maximum over the layer of $(|p| - 1) \cdot 7$ — numerically this project's $\max(d-1)$ scaled by
their seven-gate SWAP cost. **This project's heuristic is therefore not new, and section 3.2 of
`docs/PROJECT_REPORT.md` says so before a reader can raise it.**

**[R2] Itoko, T., Raymond, R., Imamichi, T., & Matsuo, A.** *Quantum circuit compilers using gate
commutation rules.* In Proceedings of the 24th Asia and South Pacific Design Automation Conference
(ASP-DAC '19), pp. 191–196, January 2019. DOI [10.1145/3287624.3287701](https://doi.org/10.1145/3287624.3287701).
**Status: VERIFIED [api 2026-12-24]** for the identifiers; **full text NOT OBTAINED.**

**[R3] Itoko, T., Raymond, R., Imamichi, T., & Matsuo, A.** *Optimization of quantum circuit mapping
using gate transformation and commutation.* Integration **70**:43–50, January 2020.
DOI [10.1016/j.vlsi.2019.10.004](https://doi.org/10.1016/j.vlsi.2019.10.004).
Preprint [arXiv:1907.02686](https://arxiv.org/abs/1907.02686), July 2019.
**Status: VERIFIED [api 2026-12-24]**; quoted figures **NUMBERS UNVERIFIED [owner]**.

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
**Status: VERIFIED [api 2026-12-24]**; quoted figures **NUMBERS UNVERIFIED [secondhand]** — abstract
and secondary sources only.

SABRE: the baseline this project compares against.

**[R5] Zou, H., Treinish, M., Hartman, K., Ivrii, A., & Lishman, J.** *LightSABRE: A Lightweight and
Enhanced SABRE Algorithm.* [arXiv:2409.08368](https://arxiv.org/abs/2409.08368), September 2024.
**Status: VERIFIED [api 2026-12-24]**; **full text NOT OBTAINED.**

Matters because Qiskit's `SabreSwap` **is** LightSABRE from Qiskit 1.3 onward, including the 2.6.1
pinned here. Every "Qiskit-Sabre" row in this project's results is LightSABRE, not the 2019
algorithm. See `docs/SABRE_COMPARISON_PLAN.md`.

**[R6] Zhang, C., Hayes, A. B., Qiu, L., et al.** *Time-optimal Qubit mapping.* In ASPLOS '21,
pp. 360–374, April 2021. DOI [10.1145/3445814.3446706](https://doi.org/10.1145/3445814.3446706).
**Status: VERIFIED [api 2026-12-24]** for the identifiers (first three authors recorded;
full author list not retrieved); **full text NOT OBTAINED.**

TOQM. **Directly relevant to this project's admissibility claim:** TOQM publishes an admissible
max-over-remaining-gates heuristic *with an optimality proof*. An admissible max-over-frontier
heuristic for qubit routing is therefore established prior art, and `docs/ADMISSIBILITY.md` is a
write-up of a known argument applied to this project's cost model — not a new result.

---

## 2. The noise-weighted cost

**[R7] Murali, P., Baker, J. M., Javadi-Abhari, A., Chong, F. T., & Martonosi, M.** *Noise-Adaptive
Compiler Mappings for Noisy Intermediate-Scale Quantum Computers.* In ASPLOS '19, pp. 1015–1029,
April 2019. DOI [10.1145/3297858.3304075](https://doi.org/10.1145/3297858.3304075).
Preprint [arXiv:1901.11054](https://arxiv.org/abs/1901.11054), January 2019.
**Status: VERIFIED [api 2026-12-24]**; quoted figures **NUMBERS UNVERIFIED [secondhand]**, with a
known version discrepancy recorded in `docs/PROJECT_REPORT.md` §3.5.

**[R8] Murali, P., McKay, D. C., Martonosi, M., & Javadi-Abhari, A.** *Software Mitigation of
Crosstalk on Noisy Intermediate-Scale Quantum Computers.* In ASPLOS '20, pp. 1001–1016, March 2020.
DOI [10.1145/3373376.3378477](https://doi.org/10.1145/3373376.3378477).
**Status: VERIFIED [api 2026-12-24]**; **full text NOT OBTAINED.**

> **⚠ Unresolved: which Murali paper carries the log-fidelity objective.**
> README.md and `docs/PROJECT_REPORT.md` §2 both state, in wording fixed by the task that produced
> this file, that "a log-fidelity routing cost is established prior art (**Murali et al., ASPLOS
> 2020**; Sadlier & Humble)". Two different Murali ASPLOS papers exist, and the metadata says the
> **2020** one is the **crosstalk-mitigation** paper [R8], while the **noise-adaptive compiler
> mapping** paper — the one whose subject is choosing qubits and couplers by calibrated error rates —
> is **ASPLOS 2019** [R7].
>
> Neither paper's body was read in this session, so **which of the two publishes the log-fidelity
> objective has not been established here.** The owner should settle it against the papers before
> submission. If it is [R7], the sentence in README.md and PROJECT_REPORT.md should say ASPLOS 2019.
> Both entries are kept above so the answer is a one-line edit either way. This file does not
> silently change the owner's wording.

**[R9] Sadlier, R., & Humble, T. S.** Fidelity-based routing cost for quantum circuit mapping.
**Status: IDENTIFIERS UNCONFIRMED.** No DOI, arXiv ID, venue or year has been confirmed for this work.
It is cited by name in README.md and `docs/PROJECT_REPORT.md`. **Do not print this citation in a
submission until an identifier is obtained.**

**[R10] Xu, H.-Z., Wang, Z.-A., Feng, Y.-L., Chen, Y., Zhang, X., Wang, J., Chai, X.-D., Zhuang, W.-F.,
Jin, Y.-X., Jin, Y., Yu, H., Fan, H., Hu, M.-J., & Liu, D. E.** *QSteed: A Resource-Virtualized and
Hardware-Aware Quantum Compilation Framework for Real Quantum Computing Processors.*
[arXiv:2501.06993](https://arxiv.org/abs/2501.06993), January 2025.
**Status: VERIFIED [api 2026-12-24]**; **full text NOT OBTAINED.**

The closest prior art to this project's cost function. QSteed places a **product-of-two-qubit-
fidelities** matrix inside SABRE's routing search and validates it on hardware. This project's cost is
of the same family, and is **not** a new idea.

**[R11] Ferrari, D., & Amoretti, M.** *Noise-Adaptive Quantum Compilation Strategies Evaluated with
Application-Motivated Benchmarks.* [arXiv:2108.11874](https://arxiv.org/abs/2108.11874), August 2021.
**Status: VERIFIED [api 2026-12-24]** for the identifiers; **characterisation NUMBERS UNVERIFIED** —
the abstract describes application-motivated benchmarks, and does **not** confirm any heavy-hex-specific
claim. Do not characterise this work as heavy-hex-specific without reading it.

**[R12] Tannu, S. S., & Qureshi, M. K.** *Not All Qubits Are Created Equal: A Case for
Variability-Aware Policies for NISQ-Era Quantum Computers.* In ASPLOS '19, pp. 987–999, April 2019.
DOI [10.1145/3297858.3304007](https://doi.org/10.1145/3297858.3304007).
**Status: VERIFIED [api 2026-12-24]** for the identifiers (Crossref records the short title "Not All
Qubits Are Created Equal"); the **16× figure is NUMBERS UNVERIFIED [owner]**.

**This project's defence for having no T1/T2 term in its cost function.** Tannu & Qureshi report that
on `bv-20`, gate errors are about **16× more likely than coherence errors** to cause a program to
fail. A cost model that prices couplers by two-qubit gate error and omits idle decoherence is
therefore pricing the dominant term. The figure is the owner's reading; confirm it against the paper
before quoting it in a submission.

**[R13] Nation, P. D., & Treinish, M.** *Suppressing Quantum Circuit Errors Due to System
Variability.* PRX Quantum **4**:010327, March 2023.
DOI [10.1103/PRXQuantum.4.010327](https://doi.org/10.1103/PRXQuantum.4.010327).
**Status: VERIFIED [api 2026-12-24]**; **full text NOT OBTAINED.**

> **Characterisation warning.** This project has repeatedly needed the observation that reported
> calibration data can be stale relative to execution. In Nation & Treinish that remark refers to
> **their reference on Google processors** — it is **not** a self-assessment of their own method or of
> IBM's calibration pipeline. Do not quote it as one. This project's own evidence for calibration
> drift is its own measurement: 342 of 352 coupler error values changed between the day-2 and day-3
> snapshots (`results/hardware/calibration_compare_day2_execution_vs_day3_execution.json`).

**[R14] Pati, and Simmhan, Y.** Per-phase fidelity attribution on `ibm_fez`.
**Status: IDENTIFIERS UNCONFIRMED.** Cited in `docs/PROJECT_REPORT.md`. The arXiv identifier has
**not** been confirmed and is deliberately not printed here. **Do not print an arXiv ID for this work
until it is obtained.**

---

## 3. Optimality, benchmarks and reference solvers

**[R15] Wille, R., & Burgholzer, L.** *MQT QMAP: Efficient Quantum Circuit Mapping.*
[arXiv:2301.11935](https://arxiv.org/abs/2301.11935), January 2023.
**Status: VERIFIED [api 2026-12-24]**; **full text NOT OBTAINED**; **software used directly** — see
`docs/OPTIMALITY_CHECK.md`.

A pip-installable A\* heuristic qubit mapper *and* an SMT-based exact mapper already exist and are
maintained. This project uses QMAP's **exact** mapper as the independent reference solver for its
optimality check; it does not claim to provide a mapper that QMAP does not.

**[R16] Wille, R., Burgholzer, L., & Zulehner, A.** *Mapping Quantum Circuits to IBM QX Architectures
Using the Minimal Number of SWAP and H Operations.* In DAC '19, pp. 1–6, June 2019.
DOI [10.1145/3316781.3317859](https://doi.org/10.1145/3316781.3317859).
**Status: VERIFIED [api 2026-12-24]**; **full text NOT OBTAINED.**

The exact-mapping formulation behind QMAP's exact method.

**[R17] Tan, B., & Cong, J.** *Optimality Study of Existing Quantum Computing Layout Synthesis Tools.*
IEEE Transactions on Computers **70**(9):1363–1373, September 2021.
DOI [10.1109/TC.2020.3009140](https://doi.org/10.1109/TC.2020.3009140).
Preprint [arXiv:2002.09783](https://arxiv.org/abs/2002.09783), February 2020.
**Status: VERIFIED [api 2026-12-24]**; quoted figures **NUMBERS UNVERIFIED [secondhand]**.

> **Correction to earlier citations.** The journal article is dated **2021**, not 2020. The 2020 date
> belongs to the preprint and to the DOI's own string. Cite it as "Tan & Cong, IEEE Trans. Comput.
> 70(9), 2021; preprint arXiv:2002.09783, 2020".

QUEKO: benchmarks with known optimal depth, so a tool's optimality gap can be measured rather than
estimated. This is why this project never states optimality without its conditions.

> **Characterisation to check.** `docs/PROJECT_REPORT.md` §3.1 and §3.6 attribute "layout synthesis
> proved NP-complete" to this work. The hardness of qubit allocation / token swapping is established
> in [R21] and [R24]; whether this paper proves it, or cites it, has **not** been checked here.
> Treat the attribution as NUMBERS UNVERIFIED until the text is read.

**[R18] Ping, S., Lin, W.-H., Tan, D. B., & Cong, J.** *Assessing Quantum Layout Synthesis Tools via
Known Optimal-SWAP Cost Benchmarks.* [arXiv:2502.08839](https://arxiv.org/abs/2502.08839), February
2025. **Status: VERIFIED [api 2026-12-24]** for the identifiers; **figures NOT OBTAINED.**

QUBIKOS. The reported figure — LightSABRE at roughly **12.17× the optimal SWAP count** on a heavy-hex
Rochester-like device — is **not confirmed here and is not quoted anywhere in this repository.** Do
not introduce it into a draft without reading the paper. If it holds, it is directly relevant: it
would mean the baseline this project compares against is itself far from optimal on exactly the
topology this project studies.

**[R19] Miltzow, T., Narins, L., Okamoto, Y., Rote, G., Thomas, A., & Uno, T.** *Approximation and
Hardness for Token Swapping.* [arXiv:1602.05150](https://arxiv.org/abs/1602.05150), February 2016.
**Status: VERIFIED [api 2026-12-24]** for title and the **full author list**; **theorem statements and
body NOT OBTAINED.**

> **Note against the task that commissioned this file.** This entry was expected to be marked
> NOT OBTAINED for its author list. The author list *was* obtained from arXiv's metadata record in
> this session, so it is recorded as verified. Only the body remains unread.

The NP-completeness of token swapping and the 4-approximation are **this** paper's results.

**[R20] Hiken, S., & Wein, N.** *Improved Hardness-of-Approximation for Token Swapping.*
[arXiv:2410.19638](https://arxiv.org/abs/2410.19638), October 2024.
**Status: VERIFIED [api 2026-12-24]** for the identifiers; **figures NUMBERS UNVERIFIED.**

> **Characterisation correction.** This paper did **not** prove NP-completeness and did **not** give
> the 4-approximation — those are [R19]. Its abstract explicitly treats NP-completeness as known
> prior work. Its own contribution is an **inapproximability result** (reported as 14/13) and a
> **barrier result** against improving the approximation factor. The 14/13 constant was not read in
> the text and is not quoted anywhere in this repository.

**[R21] Bansal, I., Günlük, O., & Shapley, R.** *Parallel Token Swapping for Qubit Routing.*
[arXiv:2411.18581](https://arxiv.org/abs/2411.18581), November 2024.
**Status: VERIFIED [api 2026-12-24]** for the identifiers; **graph classes NUMBERS UNVERIFIED.**

The abstract states the first known constant-factor approximation algorithms for parallel token
swapping. The owner's reading is that these cover **cycles, subdivided stars, grids and ladders**, and
that **heavy-hex is explicitly left open**. The graph classes were not read in the text here. If the
owner's reading is right, it is worth stating plainly: **there is no constant-factor approximation
guarantee for routing on heavy-hex**, which is the topology this project targets.

**[R22] Kattemölle, J., & Hariharan, S.** *Line-graph qubit routing: from kagome to heavy-hex and
more.* [arXiv:2306.05385](https://arxiv.org/abs/2306.05385), June 2023.
**Status: VERIFIED [api 2026-12-24]** for the identifiers; **theorem NUMBERS UNVERIFIED [owner].**

> **Corrections to earlier citations.** The year is **2023**, not 2025. The surname is **Kattemölle**.
> Cite this work for its **proven bound of at most 2× SWAP overhead on heavy-hex**. It makes **no
> claim about IBM hardware**, and must not be cited as if it did.

**[R23] Ito, T., et al.** Token swapping results. WADS 2023.
**Status: NOT OBTAINED.** Formal theorem statements beyond Theorem 1 have not been read. Cite nothing
from this work beyond Theorem 1 without obtaining the text.

**[R24] Siraichi, M. Y., Santos, V. F. dos, Collange, C., & Pereira, F. M. Q.** *Qubit allocation.*
In CGO 2018, pp. 113–125, February 2018. DOI [10.1145/3168822](https://doi.org/10.1145/3168822).
**Status: VERIFIED [api 2026-12-24]** for the identifiers; **full text NOT OBTAINED.**

> **Author correction.** Earlier drafts listed the third author as "Oliveira, C." The Crossref record
> gives **Collange** (Caroline Collange). Fix this wherever it appears.

**[R25] Siraichi, M. Y., et al.** *Qubit allocation as a combination of subgraph isomorphism and token
swapping.* Proc. ACM Program. Lang. (OOPSLA) 2019.
**Status: NOT OBTAINED.** Identifiers not confirmed and text not read.

**[R26] Botea, A., Kishimoto, A., & Marinescu, R.** *On the Complexity of Quantum Circuit Compilation
to Restricted Architectures.* 2018.
**Status: NOT OBTAINED — venue in dispute.** README.md reference 6 records the venue as **ICAPS 2018,
vol. 28, pp. 419–427**; the task that produced this file records it as **SoCS 2018**. The author list
and venue have **not** been confirmed against a metadata record. Resolve before submission.

**[R27] Niu, S., et al.** IEEE Transactions on Quantum Engineering, 2020.
**Status: NOT OBTAINED.** The results section has not been read.

---

## 4. Other routers cited by name

These are cited as evidence that a mechanism is **standard practice**, never for a numeric comparison.

**[R28] Sivarajah, S., Dilkes, S., Cowtan, A., Simmons, W., Edgington, A., & Duncan, R.**
*t|ket⟩: a retargetable compiler for NISQ devices.* Quantum Science and Technology, article 014003,
published online 6 November 2020. DOI [10.1088/2058-9565/ab8e92](https://doi.org/10.1088/2058-9565/ab8e92).
**Status: VERIFIED [api 2026-12-24]** for DOI, title, first authors and year; **volume and issue not
retrieved**; **full text NOT OBTAINED.**

**[R29] Cowtan, A., Dilkes, S., Duncan, R., Krajenbrink, A., Simmons, W., & Sivarajah, S.** *On the
qubit routing problem.* TQC 2019. [arXiv:1902.08091](https://arxiv.org/abs/1902.08091), February 2019.
**Status: VERIFIED [api 2026-12-24]** for the arXiv record; the **TQC proceedings DOI and pagination
are NOT OBTAINED.**

> **Author-name correction.** README.md reference 1 lists "Dilkes, R."; the arXiv record gives
> **Silas Dilkes**. Fix the initial.

**[R30] Sinha, A., Azad, U., & Singh, H.** *Qubit Routing using Graph Neural Network aided Monte
Carlo Tree Search.* [arXiv:2104.01992](https://arxiv.org/abs/2104.01992), April 2021 (v2 March 2022);
AAAI 2022. **Status: VERIFIED [api 2026-12-24]** for title, authors and dates; the **AAAI proceedings
pagination is NOT OBTAINED**, and the **router's name was not read in the abstract.**

**The reason this project was renamed.** The owner records that these authors named their router
**QRoute** and published code importable as `qroute`. The arXiv *title* does not contain the name, so
this file does not assert it from a metadata record alone; the collision itself is reason enough, and
is recorded as decision **D-42** in `docs/DECISIONS.md`.

**[R31] Xu, K., Wang, Y., & Li, D.** *TANGO: A Robust Qubit Mapping Algorithm via Two-Stage Search and
Bidirectional Look.* [arXiv:2503.07331](https://arxiv.org/abs/2503.07331), **March 2025**.
**Status: VERIFIED [api 2026-12-24]**; **full text NOT OBTAINED.**

> **Correction to earlier citations.** The year is **2025**, not 2026.

**[R32] Yang, Z., Zhang, K., Tian, X., Ren, X., Liu, Y., Li, Y., Ding, D., Chen, J., & Xie, Y.**
*Unifying Qubit Routing Across Diverse Quantum ISAs via Canonical Representation.*
[arXiv:2511.04608](https://arxiv.org/abs/2511.04608), **November 2025**.
**Status: VERIFIED [api 2026-12-24]**; **figures NOT OBTAINED.**

CANOPUS. The correct characterisation is **unifying qubit routing across quantum instruction set
architectures via a canonical representation**.

> **Figures deliberately absent.** Gate-count, depth and peak figures (2–11%, 2–10%, 37–48%) were
> attributed to this paper in earlier notes. **They are not quoted anywhere in this repository and
> must not be reintroduced**: the paper contains **no commutativity ablation**, so an ablation-shaped
> reading of its numbers would be wrong whatever the values are.

**[R33] Huang, C.-Y., Lien, C.-H., & Mak, W.-K.** *Reinforcement Learning and DEAR Framework for
Solving the Qubit Mapping Problem.* In ICCAD '22, pp. 1–9, October 2022.
DOI [10.1145/3508352.3549472](https://doi.org/10.1145/3508352.3549472).
**Status: VERIFIED [api 2026-12-24]** for the identifiers; **body text NOT OBTAINED.**

**[R34] Huang, C.-Y., & Mak, W.-K.** DEAR, journal version. IEEE Transactions on Computer-Aided Design
of Integrated Circuits and Systems **43**(10):2978–2989, October 2024.
**Status: IDENTIFIERS UNCONFIRMED; body text NOT OBTAINED.**

> **A DOI is deliberately not printed here.** A candidate DOI was constructed and resolved during this
> session; it returned **an entirely unrelated paper** on eFPGA accelerators. Guessing a DOI is
> fabricating a citation. The volume, issue and page range above come from the owner; the DOI must be
> looked up before this entry is printed anywhere.
>
> **Characterisation correction.** DEAR's journal version is an **IEEE TCAD article**, not a
> conference paper. It originates from [R33].
>
> **Figures deliberately absent.** "19.1% fewer additional gates" and "77.5% runtime reduction" are
> **not quoted anywhere in this repository** and must not be reintroduced while the body text is
> unread.

**[R35] Duostra.** **Status: IDENTIFIERS UNCONFIRMED.** Cited by name only, in the list of routers
that use a bounded fallback.

> **If a figure from this work is ever quoted**, the reported 4.5–25.7% range spans **five different
> baselines** and is not a single comparison: 4.5% against MQT QMAP, 5.2% against TOQM, 16.3% against
> t|ket⟩, 20.7% against Qiskit, 25.7% against SABRE. Quoting "25.7%" unqualified names the weakest
> baseline in the set.

**[R36] FIDLS.** **Status: IDENTIFIERS UNCONFIRMED.** Cited by name only, as a router that uses a
bounded fallback.

**[R37] HAIL.** **Status: IDENTIFIERS UNCONFIRMED.** Cited by name only, as a router that uses a
bounded fallback.

**[R38] OLSQ-GA.** **Status: IDENTIFIERS UNCONFIRMED.** Not currently cited in this repository.

> **If it is ever cited**, every headline figure needs its condition attached: the ~50% depth and
> ~100% SWAP reductions are against **TB-OLSQ**, not SABRE; the 272× speedup is on **QV64**, not QAOA;
> the QAOA results run on a **Sycamore sub-graph**, not heavy-hex; and "100% SWAP reduction" means the
> SWAPs were **absorbed into neighbouring gates**, not that no permutation was needed.

**[R39] MQT Bench.** **Status: IDENTIFIERS UNCONFIRMED.** Referenced as the source of this project's
`mqt` benchmark loader.

> **Figures deliberately absent.** A characterisation of "126 circuits, at most 16 qubits, from
> RevLib" is **wrong** and is not stated anywhere in this repository: MQT Bench ships **more than
> 70,000 circuits at 2 to 130 qubits**. If the benchmark set is described in a draft, describe the
> subset this project actually used, from `results/`, not the library's size.

**[R40] Lu, B., Wang, P., Chen, Z., Liu, H., Sun, T., Duan, P., Wu, Y., & Guo, G.** *CAMEL:
Physically Inspired Crosstalk-Aware Mapping and gatE scheduLing for Frequency-Tunable Quantum Chips.*
[arXiv:2311.18160](https://arxiv.org/abs/2311.18160), November 2023.
**Status: VERIFIED [api 2026-12-24]** for the identifiers. **DROPPED as irrelevant to this project's
question.**

> **Reason for dropping:** the owner records that CAMEL's score, $(|g_{exc}| - 3|s|)/t_{end}$,
> contains **no error-rate term**, so it is a crosstalk-and-schedule objective rather than a
> fidelity-weighted routing cost of the kind this project studies. The scoring function was not read
> in the text here, and the abstract does speak of compromised fidelity — **if this work is ever
> brought back into the related-work section, read the score first.**

**[R41] Li, T., Zhao, Z., & Yin, J.** *Adaptive Fidelity Estimation for Quantum Programs with
Graph-Guided Noise Awareness* (QuFid). [arXiv:2601.14713](https://arxiv.org/abs/2601.14713), January
2026. **Status: VERIFIED [api 2026-12-24]** for the identifiers. **DROPPED as irrelevant to this
project's question.**

> **Reason for dropping:** QuFid determines **measurement budgets** for already-transpiled circuits.
> It is a shot-budget planner, not a mapper, and shares no decision variable with a router.

**[R42] Li, S.** *dSABRE: A SABRE-Style Router for Multi-Core Distributed Quantum Computers.*
[arXiv:2605.21960](https://arxiv.org/abs/2605.21960), May 2026.
**Status: VERIFIED [api 2026-12-24]** for title, author and date; **acknowledgments section NOT
OBTAINED.**

Cited in `docs/DISCLOSURE.md` as a precedent for disclosing AI development assistance in the
acknowledgments of a routing paper in this field. **The paper exists and is correctly identified; its
acknowledgments were not read, so the precedent itself is the owner's, not this file's.**

---

## 5. Hardware and error-model background

**[R43] Chamberland, C., Zhu, G., Yoder, T. J., Hertzberg, J. B., & Cross, A. W.** *Topological and
Subsystem Codes on Low-Degree Graphs with Flag Qubits.* Physical Review X **10**:011022, January 2020.
DOI [10.1103/PhysRevX.10.011022](https://doi.org/10.1103/PhysRevX.10.011022).
**Status: VERIFIED [api 2026-12-24]** for title, year, volume and the first four authors (full author
list not retrieved); **full text NOT OBTAINED.**

The published source for **why IBM's processors use a heavy-hexagonal lattice**: the degree-3 lattice
reduces frequency-collision and crosstalk problems while still supporting the codes IBM targets.

**[R44] IBM Quantum.** Processor types, coupling maps and calibration data.
<https://quantum.cloud.ibm.com/docs/>
**Status: VERIFIED by use** — the calibration snapshots in `results/hardware/` were retrieved through
`QiskitRuntimeService` from these systems, and `docs/HARDWARE_LOG.md` records the job IDs and
calibration timestamps.

> **This pair, [R43] and [R44], replaces an earlier citation to a non-existent "Ferrari et al. 2023"
> heavy-hex paper.** Claims about why IBM uses heavy-hex should cite IBM's own published material and
> [R43], not a secondary paper.

---

## 6. Deleted entries

Three items that appeared in earlier notes or drafts are **deleted**, not weakened. None is cited
anywhere in the current working tree.

| Deleted entry | Why |
|---|---|
| "Schoot et al. (2025)", bridge gates | **No such author list exists for this work.** See [R45]. |
| "Huang et al. (2023)", a routing review | **Could not be identified.** No work matching this description was found. Nothing in this repository depends on it. |
| "Ferrari et al. (2023)", heavy-hex rationale | **Could not be identified.** The heavy-hex rationale is cited to [R43] and [R44] instead. Note that **[R11] is a real and different Ferrari paper** — do not conflate them. |

**[R45]** *Optimizing Qubit Routing with Bridge Gates: Extending Quantum Circuit Efficiency Across
Arbitrary Distances.* QUEST-IS 2025, pp. 301–310.
**Status: AUTHORS UNVERIFIED — DO NOT CITE UNTIL OBTAINED.**

The paper title and pagination are recorded by the owner; the metadata record the owner consulted
lists **no authors**. The name "Schoot" attached to it in an earlier draft appears to be a corruption
of **Eddie Schoute**, who is an author on a different paper — [R46] — and not, as far as anything
checked here shows, on this one. **Attributing this paper to any named author is fabrication until
the author list is obtained.**

**[R46] Berthusen, N., Devulapalli, D., Schoute, E., Childs, A. M., Gullans, M. J., Gorshkov, A. V.,
& Gottesman, D.** *Toward a 2D Local Implementation of Quantum LDPC Codes.*
[arXiv:2404.17676](https://arxiv.org/abs/2404.17676), April 2024.
**Status: VERIFIED [api 2026-12-24].** Recorded **only** to document where the name "Schoute" belongs.
Not otherwise relevant to this project, and not cited elsewhere in it.

---

## 7. Counts

Counted per entry, from the status line of each of the 46 entries:

| | Count |
|---|---|
| Entries | 46 |
| **VERIFIED** (identifiers checked against a metadata record this session) | 34 |
| **NUMBERS UNVERIFIED** (identifiers fine, a quoted figure or characterisation is not) | 10 |
| **IDENTIFIERS UNCONFIRMED** (do not print the identifier yet) | 8 |
| **NOT OBTAINED** (text, or a named part of it, unread) | 23 |
| **AUTHORS UNVERIFIED** | 1 |
| Deleted as unidentifiable | 2 |
| Deleted as misattributed | 1 |

The status categories overlap by design: an entry can have a verified identifier and an unread body,
and most do, so the rows sum to more than 46.

**Opened in this session (24 December 2026):** the metadata records of 34 works, through the arXiv API
and the Crossref API. **No paper's full text was read in this session.** Every figure quoted anywhere
in this repository is therefore either the owner's own reading or secondhand, and is marked as such
above.

The count that matters for a submission is the nine identifiers that **must not be printed until they
are looked up**: the eight marked IDENTIFIERS UNCONFIRMED — [R9], [R14], [R34], [R35], [R36], [R37],
[R38], [R39] — plus the disputed venue of [R26].

## 8. Rule for adding an entry

**Do not add a citation that has not been opened, unless it is marked NOT OBTAINED or IDENTIFIERS
UNCONFIRMED in this file.** Constructing a DOI from a pattern is fabricating a citation — one was
constructed during the writing of this file, resolved to an unrelated paper, and is recorded at [R34]
as a warning rather than quietly dropped.
