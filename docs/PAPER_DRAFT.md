# Paper draft

**Status: draft of 29 December 2026 for the frozen configuration (tag `v0.2-results`), with both hardware tests added on 30 and 31 December.** Every number is rebuilt from a file in `results/` by `scripts/audit_claims.py`. References [R…] are the entries of [`REFERENCES.md`](REFERENCES.md).

## Title options

- **A.** *Where in a Quantum Compiler Does Calibration Data Pay? Measuring Placement against Routing*
- **B.** *Place by Calibration, Route by Commutation: A Measurement Study of Qubit Mapping*
- **C.** *Commutation in the Router, Calibration in the Placement: What Each Contributes to Qubit Mapping*

Recommended: **A**. It asks the question and does not promise a result. B and C state a finding that is firm in simulation. The hardware supports the routing half for QAOA circuits only, and the placement half only in a limited way (section 4.8).

---

## Abstract

A quantum compiler chooses the starting qubits (placement) and the SWAP gates that bring qubits together (routing). We compare CANDOR, a search-based router that knows which gates commute, with Qiskit's SABRE from the same starting placement, and the result depends on the circuit family. **On QAOA circuits CANDOR helps.** CANDOR adds 6.88 fewer SWAPs than Qiskit's SABRE on QAOA circuits [5.59, 8.21] with 5 trials for SABRE, and 6.50 fewer [5.33, 7.71] with 20, the default of Qiskit (simulation). On the device `ibm_fez`, CANDOR's routes of 54 QAOA circuits score +0.0126 [+0.0068, +0.0183] higher in Hellinger fidelity than SABRE's with 5 trials, and +0.0106 [+0.0020, +0.0192] higher than SABRE's with 20, with a gain on 41 of the 54 circuits. The saved gates explain the gain in the run with 5 trials. In the run with 20 the data do not show this. **On random circuits it does not.** With 20 trials for SABRE the noise model predicts that CANDOR scores lower, −0.0042 [−0.0075, −0.0009]. Over both families together it predicts no net benefit, −0.0009 [−0.0036, +0.0015]. On 12 unselected circuits from both families the measured difference was −0.0142 [−0.0480, +0.0196] with 5 trials, consistent with the predicted −0.0108. The gain belongs to circuits like QAOA, whose structure leaves many gates free to change order, and not to circuits without that structure.

We also ask where calibration data pays. Devices report an error rate for every coupler, and it is widely assumed that these belong in the routing cost. We switch each use on and off inside one router. On two reported calibrations of IBM devices, scoring placements by the error of every coupler, instead of using a greedy rule that sees only the mean error around a qubit, raises simulated fidelity by +0.0351 [+0.0288, +0.0424]. The same scoring with error rates against without them gives +0.0484 [+0.0406, +0.0571]. Error rates in the routing cost change it by +0.0005 [−0.0011, +0.0019], which cannot be told from zero. On the device the scored placement also did better, but in both jobs because the greedy one sat in a single poor place, and in one of them the calibration did not show it. **Reported calibration can miss a bad place altogether.** Identical circuits on the same qubits fell from 0.871 to 0.746 in mean Hellinger fidelity within a day, about 12 times the routing gain, while the calibration predicted a slightly better result. The loss goes with one qubit. A comparison of compilers across days, or on different qubits, can therefore measure the device and not the compiler.

What pays in the routing is commutation. Taking it away costs 2.81 SWAPs per circuit [2.06, 3.66], and 8.62 on QAOA [6.65, 10.89]. When the RZZ gates have been decomposed into CX, RZ, CX, the router has to recognise the block: with commutation rules for single gates only, 13% of the lead over SABRE with 5 trials is left [2%, 24%]. The search costs time: on these decomposed circuits CANDOR needs 251 times SABRE's median routing time [80, 594], with 5 trials for SABRE.

---

## 1. Introduction

A quantum program assumes that any two qubits can interact. A superconducting chip allows it only between neighbours. A compiler therefore makes two decisions. **Placement** chooses which physical qubit holds each logical qubit at the start. **Routing** inserts SWAP gates so that every two-qubit gate acts on neighbours. Each SWAP costs three two-qubit gates, and two-qubit gates are a main source of error.

Couplers on one chip are not equally good, and the vendor reports an error rate for each of them. This leads to the question of this paper:

> **Given a chip's calibration data, where in the compiler is it worth using?**

The data is widely assumed to belong in the routing: give each SWAP a price that depends on its coupler, and the router will avoid the bad ones. The idea is natural and has been published several times (section 2). What is usually reported is the gain of a whole compiler over another one. How much of that gain comes from the routing cost, how much from the placement, and how much from something that has nothing to do with calibration data, is harder to find.

We measure these parts separately. We use one router and change one thing at a time, on circuits that were not used to choose its settings.

- **In the routing, awareness of commuting gates pays and calibration data does not.** Knowing which gates may change order saves SWAPs. Pricing couplers by their error rate gives no gain in simulated fidelity that we can detect.
- **In the placement, calibration data pays,** and the error of every single coupler pays more than the mean error around a qubit.
- **Whether CANDOR beats SABRE depends on the circuit family.** On QAOA circuits it does, in simulation and on a device. On random circuits it does not.
- **How the router detects commuting gates decides whether the gain survives.** A QAOA circuit usually reaches the router after its RZZ gates have been decomposed. Rules that look at one gate at a time lose most of the gain there. Rules that recognise the whole block keep it.
- **Reported calibration can miss a bad place on the chip.** Identical circuits on the same qubits lost 0.126 in mean Hellinger fidelity within a day, about 12 times the routing gain, and the calibration did not show it (section 4.8). Compilers should be compared within one job and on the same qubits.

**What we do not claim.** The search formulation, the log-fidelity cost, the A\* framework, block-level commutation and fidelity-aware placement are all prior art. The contribution is the measurement: which of them matters, by how much, and under which conditions it stops mattering.

## 2. Related work

**Search-based mapping.** Zulehner, Paler and Wille [R1] map circuits layer by layer with A\*. They discuss, and then replace, a simple heuristic: the largest distance minus one over the gates of a layer. Up to the constant price of a SWAP this is the same number as our heuristic, so ours is not new. TOQM by Zhang et al. [R6] is an exact A\* mapper with an admissible bound: the maximum over the remaining gates of the earliest time each can finish. Its shape is close to ours, but its objective is the total execution time in cycles and not the number of SWAPs, so its optimum and ours are different things. MQT QMAP [R15] ships both an A\* mapper and an exact mapper [R16]. We use the exact one as an independent reference for our search (section 3.3).

**Commutation.** Itoko et al. [R2, R3] relax the order of gates by commutation rules and search over pairs of a mapping and a set of finished gates. We use their formulation. They also offer Bridge gates, which we do not have. Shi et al. [R48] detect commuting blocks of CNOT, RZ, CNOT and reorder them as units. Our block detection follows that idea.

**Calibration data.** Tannu and Qureshi [R12] showed early that couplers differ enough to matter and proposed policies for allocating and moving qubits. Murali et al. [R7] choose mappings by a weighted sum of logarithms of reliabilities. Our predicted fidelity belongs to the same family. Their later work [R8] uses a similar objective to schedule gates under crosstalk, which is a different decision. QSteed [R10] replaces the distance matrix in SABRE's cost by a matrix of path fidelities. It is the closest relative of our routing cost. Ferrari and Amoretti [R11] propose a noise-adaptive strategy for heavy-hexagon devices and evaluate it on application-motivated benchmarks. Nation and Treinish [R13] use calibration data after routing: they move the finished circuit to a better set of qubits of the same shape. That is a placement decision, and their gain fits our finding. Pati and Simmhan [R14] attribute the loss of fidelity in three compilers to high-level decomposition, basis translation and routing, and find that the dominant phase depends on the class of circuit. Their question is close to ours, but it is about where fidelity is lost. Ours is about where calibration data brings some of it back, and we answer it by switching one use of the data on and off inside one compiler.

**t|ket⟩.** Sivarajah et al. [R28] report both halves of our question. Their noise-aware placement improved results on a device. In section 7 of the same paper they say that they also tried to choose SWAPs by estimated fidelity, and that plain minimisation of SWAPs generally did better. They give no data for the second statement. We provide a measurement of it, for our own cost and router.

**Heuristic and learned routers.** SABRE [R4] is the standard heuristic router. LightSABRE [R5] is its successor and is what Qiskit runs today, so every SABRE result in this paper is LightSABRE. Sinha et al. [R30] route with a graph neural network and Monte Carlo tree search. Their router is called QRoute. This project once used the same name, and was renamed CANDOR for that reason.

## 3. Method

### 3.1 The router

A state is a mapping of logical to physical qubits together with the set of gates already done. One step applies a SWAP on a coupler. After each step every gate that is ready and whose qubits are neighbours is executed at no cost. The search is A\*: it expands the state with the lowest sum of the cost so far and a lower bound on the cost to come. Only SWAPs that touch a qubit of a waiting gate are considered.

**Cost.** A SWAP on the coupler $(u,v)$ costs $1 + \beta\,\varepsilon(u,v)$, where $\varepsilon$ is the reported two-qubit error rate and β = 10. With β = 0 the router counts SWAPs. This is the switch for calibration data in the routing.

**Heuristic.** The lower bound is the largest value of distance minus one over the gates that are ready.

**Why the bound is admissible.** One SWAP changes the distance between two qubits by at most one. A gate at distance $d$ therefore needs at least $d-1$ SWAPs, and each costs at least 1 because error rates are not negative. The maximum over gates is used and not the sum, because one SWAP can help several gates. When the search finishes with all SWAPs allowed, the route has the lowest cost **within the model:** fixed starting placement, the commutation-relaxed gate order, and SWAPs as the only action. In the experiments the SWAPs are restricted as described above, so the guarantee is relative to that smaller set.

**When the search does not finish.** The budget is 20,000 expanded states and there is no time limit. When it is used up, the router takes the 100 open states with the most two-qubit gates done, completes each of them with a greedy rule, and keeps the cheapest route. This policy was the best of five that were fixed before the comparison, on development circuits. Such a route has no guarantee, and we report how often it happens.

### 3.2 Finding gates that commute

Commuting gates need no fixed order, and a router that knows this can execute whichever is already possible.

- **Gate-level detection** compares single gates: two gates that are diagonal in Z commute, a CX commutes with a Z rotation on its control and an X rotation on its target, and so on. The rules are sufficient and not complete.
- **Block-level detection** first looks for CX, a diagonal gate on the target, CX on the same two qubits. Together they are one diagonal two-qubit gate, and the gate-level rules then apply to it. When the block is executed its original gates are written out again.

The difference matters because an RZZ gate and its decomposition CX, RZ, CX are the same operation. Gate-level detection sees that two RZZ gates commute. After decomposition it sees CX gates, which do not commute when the target of one is the control of the other. Block detection is on in the frozen configuration.

### 3.3 Placement, checks and reference

**Placement.** The router's own placement is greedy: it puts qubits that interact often on neighbouring sites, and it is what "CANDOR's placement" means below. It uses the calibration in a coarse way: the first qubit goes to the best-connected site with the lowest mean two-qubit error around it, and equal distances are settled the same way. On `ibm_fez` 45 qubits are equally well connected, so the errors choose where it starts, and it can move to another part of the chip when they change. The *scored placement* builds one greedy candidate from every device qubit and keeps the one with the highest expected fidelity. It is charged the error of every single coupler on the cheapest path for each gate. It can be scored with or without error rates, which is the switch for calibration data in the placement. Neither placement uses readout errors, T1 or T2. **It is an experimental condition and not part of the frozen router,** and the idea is that of [R7] and [R28].

**Checks.** Every route passes a check that all two-qubit gates act on neighbours, and a check that the routed circuit has the same unitary as the original. Qiskit's and t|ket⟩'s routes pass the same checks.

**Exact reference.** With β = 0, all SWAPs allowed and the same rule for the gate order, the search agreed with an exact solver on 90 of 90 comparisons with 5 to 7 qubits. This tests the search. It says nothing about larger circuits or about the cost.

### 3.4 A fair comparison

Comparisons between routers are easily decided by something other than routing. We fixed these rules:

- **The same starting placement.** The main comparison gives SABRE and t|ket⟩ CANDOR's placement. Because this takes away one of SABRE's strengths, we also report both routers from SABRE's placement and each from its own.
- **The same effort.** The main comparison runs SABRE with its `decay` heuristic and 5 trials. This is the setting of Qiskit's optimisation level 1 and **below the default of the pinned version 2.6.1**, which is level 2 with 20 trials. For this reason section 4.5 also reports SABRE at 20 and 100 trials, at equal time, and at an equal number of candidates. t|ket⟩ runs with a lookahead of 10, which is its own default. It has no trial count. Its BRIDGE gates are switched off, because the comparison counts SWAPs.
- **Trial counts are given with every comparison.** "SABRE (5)" means 5 trials, and "t|ket⟩ (10)" a lookahead of 10.
- **Circuits that were not used for tuning.** The independent test set has 60 QAOA and 150 random circuits with 6 to 10 qubits, on two synthetic calibrations, which makes 420 pairs of circuit and calibration. No circuit repeats an earlier one, also not with renamed qubits. The set was run once with a plan written in advance.
- **Families without a seed are kept apart.** QFT and GHZ circuits have only one instance per size and cannot be held out.
- **Intervals.** All intervals are 95% bootstrap intervals over circuits or over groups of circuits that share a problem, whichever is wider, with 2,000 resamples.

The device is a synthetic heavy-hex lattice with 68 qubits. For the calibration question we use snapshots of `ibm_fez` and `ibm_kingston` with the same circuits. SWAP differences are CANDOR minus the other router, so a negative number means that CANDOR adds fewer.

**Two measures of quality.** ESP is the product of the success probabilities of all two-qubit gates. Simulated fidelity comes from an exact density-matrix simulation with gate errors, T1 and T2. ESP is quick and too optimistic ([`ESP_VALIDATION.md`](ESP_VALIDATION.md), section 5), so the calibration result rests on simulated fidelity.

## 4. Results

**Everything in sections 4.1 to 4.6 is simulation.**

### 4.1 The way a gate is written decides whether the gain survives

| Circuits | Detection | QAOA, against SABRE | Random | QAOA and random | QAOA, against t\|ket⟩ |
|---|---|---:|---:|---:|---:|
| RZZ as one gate | Gate-level | −6.87 [−8.18, −5.60] | +0.43 [+0.03, +0.86] | −1.66 [−2.33, −1.00] | −8.64 [−10.34, −6.99] |
| RZZ as CX, RZ, CX | Gate-level | −0.89 [−1.54, −0.17] | +0.43 [+0.01, +0.89] | +0.05 [−0.34, +0.46] | −2.63 [−3.41, −1.93] |
| RZZ as CX, RZ, CX | **Blocks** (default) | −6.88 [−8.21, −5.59] | +0.00 [−0.35, +0.38] | −1.96 [−2.61, −1.35] | −8.62 [−10.34, −6.97] |

*Added SWAPs per circuit from CANDOR's placement, with 95% intervals. SABRE (5), t|ket⟩ (10).*

- **With RZZ as one gate** CANDOR adds 6.87 fewer SWAPs than SABRE on QAOA, with 5 trials for SABRE.
- **After decomposition, gate-level detection keeps 13% of that lead** [2%, 24%].
- **Block detection restores it.**
- **On random circuits there is no lead in any row.** With block detection the two routers are level.

### 4.2 Commutation is what makes the router competitive

The same router with the gates in strict program order (gate-level detection, RZZ as one gate, SABRE with 5 trials):

| Rows | CANDOR minus SABRE | The same without commutation |
|---|---:|---:|
| All pairs | −1.66 [−2.33, −1.00] | +1.15 [+0.72, +1.63] |
| QAOA | −6.87 [−8.18, −5.60] | +1.75 [+0.72, +2.88] |
| Random | +0.43 [+0.03, +0.86] | +0.91 [+0.49, +1.39] |
| Random, 10 qubits | +2.75 [+1.38, +4.15] | +3.55 [+2.05, +5.12] |

Removing commutation costs 2.81 SWAPs per circuit [2.06, 3.66] and 8.62 on QAOA [6.65, 10.89]. On random circuits it costs 0.49 [0.31, 0.67]. Without it, CANDOR is behind SABRE (5) in every row. The A\* search and the noise-weighted cost alone give no lead.

### 4.3 Calibration data: placement against routing

Each row compares two versions of the router on the same circuits, 210 of them on the calibrations of two devices:

| Gain | Device | Pairs | Predicted success (ESP) | Simulated fidelity | Added SWAPs |
|---|---:|---:|---:|---:|---:|
| Placement: scored by fidelity − greedy placement in use | Both | 420 | +0.0359 [+0.0296, +0.0432] | +0.0351 [+0.0288, +0.0424] | −0.40 [−0.68, −0.14] |
| Placement: scored with − without error rates | Both | 420 | +0.0535 [+0.0451, +0.0632] | +0.0484 [+0.0406, +0.0571] | +0.30 [+0.08, +0.52] |
| Routing: β = 10 − β = 0 | Both | 420 | +0.0015 [+0.0006, +0.0025] | +0.0005 [−0.0011, +0.0019] | +0.12 [+0.05, +0.21] |

- **In the placement** the gain is clear in both measures. **The first row compares two uses of the calibration, fine-grained against coarse,** and it also changes how the placement is built. **The second row compares calibration with none:** the same candidates, scored with and without error rates. It slightly understates the effect, because in 22 of 420 cases the version without error rates picked the greedy placement, which had seen them.
- **In the routing cost** the gain in simulated fidelity cannot be told from zero, although the data would have shown a gain of the size seen in the placement. ESP does report a small gain, but this is the one comparison in which ESP fails its check against simulation.
- **The ratio** of the first to the last row is 23.7 [14.2, 62.7] in ESP. In simulated fidelity no ratio can be given, because the smaller effect may be zero. The larger one is at least 18 times as large.

These runs use gate-level detection with RZZ as one gate.

### 4.4 Who is ahead depends on the starting placement

CANDOR minus SABRE (5), with block detection, on the decomposed circuits:

| Starting placement | Circuits | RZZ as CX, RZ, CX, blocks found |
|---|---|---:|
| Both from CANDOR's | QAOA | −6.88 [−8.21, −5.59] |
| Both from CANDOR's | Random | +0.00 [−0.35, +0.38] |
| Both from SABRE's | QAOA | −2.09 [−2.88, −1.42] |
| Both from SABRE's | Random | +0.70 [+0.34, +1.12] |
| Each from its own | QAOA | −3.20 [−4.21, −2.33] |
| Each from its own | Random | +3.47 [+2.78, +4.20] |

- **On QAOA the lead holds in all three conditions,** but from SABRE's placement it shrinks from 6.88 to 2.09 SWAPs. Most of it depends on the starting placement.
- **On random circuits CANDOR is level at best.** It loses from SABRE's placement and loses more when each router uses its own.

### 4.5 The same time and the same number of candidates

**More trials.** Decomposed circuits, block detection, both routers from CANDOR's placement:

| CANDOR minus SABRE, added SWAPs | QAOA | Random | QAOA and random |
|---|---:|---:|---:|
| SABRE with 5 trials (main comparison) | −6.88 [−8.21, −5.59] | +0.00 [−0.35, +0.38] | −1.96 [−2.61, −1.35] |
| SABRE with **20 trials (Qiskit's default)** | −6.50 [−7.71, −5.33] | +0.17 [−0.20, +0.57] | −1.73 [−2.38, −1.12] |
| SABRE with 100 trials | −6.36 [−7.56, −5.19] | +0.22 [−0.15, +0.63] | −1.66 [−2.30, −1.05] |

The lead on QAOA circuits does not come from the 5 trials. With 20 trials the noise model that predicts the hardware runs also gives CANDOR a higher Hellinger fidelity on `ibm_fez` for QAOA circuits, +0.0074 [+0.0056, +0.0091]. **On random circuits it gives a lower one,** −0.0042 [−0.0075, −0.0009], and over both together no difference, −0.0009 [−0.0036, +0.0015].

**How it was decided to repeat the hardware run with 20 trials.** The rule was fixed on 31 December 2026, before the simulation at 20 trials ran: repeat only if the predicted difference stays above 0 with its whole interval. It was applied to QAOA circuits only, because the hardware comparison has only QAOA circuits, and that choice was written down before the run too. **Over QAOA and random circuits together the rule would have failed,** at −0.0009 [−0.0036, +0.0015], and no quota would have been spent. A reader who thinks that the combined set should decide should read the repeat as a test of the QAOA claim alone.

**Equal time.** SABRE and t|ket⟩ get, on each circuit, as long as CANDOR took. SABRE uses the time for more trials. t|ket⟩ tries one lookahead after another and keeps the best route. Decomposed circuits, block detection:

| CANDOR against | QAOA | Random | QAOA and random |
|---|---:|---:|---:|
| SABRE, same time per pair | −6.28 [−7.44, −5.17] | +0.24 [−0.14, +0.65] | −1.62 [−2.26, −1.02] |
| t\|ket⟩, same time per pair | −8.32 [−10.01, −6.72] | −1.13 [−1.46, −0.80] | −3.19 [−3.90, −2.52] |

The QAOA lead over SABRE is 6.28 SWAPs instead of 6.88 with 5 trials. On random circuits no difference can be detected.

**Equal candidates.** The number of candidates was varied with gate-level detection and RZZ as one gate:

| CANDOR minus SABRE | QAOA | Random | QAOA and random |
|---|---:|---:|---:|
| CANDOR completes up to 100 routes, SABRE 5 trials (main comparison) | −6.87 [−8.18, −5.60] | +0.43 [+0.03, +0.86] | −1.66 [−2.33, −1.00] |
| CANDOR completes up to 100 routes, SABRE 20 trials | −6.53 [−7.76, −5.35] | +0.66 [+0.20, +1.15] | −1.40 [−2.07, −0.74] |
| CANDOR completes up to 100 routes, SABRE 100 trials | −6.38 [−7.58, −5.22] | +0.72 [+0.25, +1.23] | −1.31 [−1.97, −0.67] |
| Equal candidates: 5 and 5 | −6.21 [−7.37, −5.07] | +1.22 [+0.64, +1.84] | −0.90 [−1.62, −0.18] |

The QAOA lead is not a product of the effort setting. The average over all pairs is, in part: it falls from 1.66 to 0.90 at equal candidates.

### 4.6 An independent check of block detection

Block detection was written after the test in section 4.1 had exposed the problem. We therefore drew 20 new QAOA graphs that match no graph used before, on two new calibrations, and ran them once, with 5 trials for SABRE.

| 20 new graphs, 40 pairs, decomposed | CANDOR minus SABRE | Share of the one-gate lead kept |
|---|---:|---:|
| Block detection | −10.28 [−12.22, −8.30] | 100% [100%, 101%] |
| Gate-level detection | −0.80 [−1.73, +0.25] | 8% [−2%, 18%] |

The recovery holds on circuits that had no part in finding the problem.

### 4.7 Hardware: routing

**HARDWARE.** The plan, the circuits and the analysis were committed before the first job ([`HARDWARE_PREREG_V4.md`](HARDWARE_PREREG_V4.md)). Both routers start from CANDOR's greedy placement and run next to each other in one job on `ibm_fez`, with 4,000 shots per circuit. The main comparison has 54 QAOA circuits on random graphs with 8 to 10 qubits, taken in list order and not chosen for a predicted gain. A small set drawn at random is reported on its own.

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
- **The interval is wider than in the first run,** mostly because of job A. Its place on the chip had become much worse overnight (section 4.8). Job A shows no difference in either run.
- **The gain is broad across circuits, but not across places** (post-hoc). CANDOR scores higher on 41 circuits and lower on 13, with no ties. The median difference is +0.0110 [+0.0057, +0.0148], close to the mean. Of the 54 differences, 20 are above 0 by more than the shot noise and 5 below, all 5 in job A. 33 circuits favour CANDOR in both runs. By place it looks different: CANDOR is higher on 33 of 36 circuits in jobs B and C, and on 8 of 18 in job A.
- **The mean is less robust than in the first run, the median is not.** Without the five largest gains the mean is +0.0048 [−0.0017, +0.0113], which contains 0. This check removes one end only and lowers any mean. Without the five largest gains and the five largest losses it is +0.0103. Both extremes, +0.1590 and −0.0990, are in job A. Without the six pairs on a coupler with a reported error above 5% it is +0.0097 [+0.0001, +0.0193]. These checks are post-hoc.
- **At 20 trials the data do not show that the saved gates explain the gain.** CANDOR's routes have 25.7 fewer two-qubit gates, and both routers again used the same couplers in all 54 pairs. But neither part of the planned regression is clear of zero: 0.00049 per gate saved [−0.00003, 0.00100], and −0.0020 at equal gate count [−0.0177, +0.0137]. The reasons below are post-hoc.
  - **Too little variation in the gate counts is not the reason.** Where SABRE's circuit stayed the same, CANDOR's still differs from it, so the differences in gate count vary almost as much as before (standard deviation 16.4 against 17.3). What grew is the scatter around the line, from 0.020 to 0.031, most of it in job A (0.046). It cut the chance to see the slope that the model predicts from 99% to 55%.
  - **The 15 changed pairs alone show no slope.** CANDOR saves 34.4 gates there, and the slope is −0.00010 per gate saved [−0.00068, 0.00048]. The chance to see the predicted slope was 63%.
  - **Scatter is not the whole reason.** In jobs B and C it is small (0.014), and the chance was 99%. The gain is there, but it does not grow with the number of saved gates: 0.00014 per gate [−0.00015, 0.00043], where the model predicts 0.00063. At equal gate count +0.0136 [+0.0046, +0.0225] would be left. That is an extrapolation, since no pair in these jobs has equal gate counts. In the first run the slope in jobs B and C, 0.00032 [−0.00003, 0.00067], is also below the predicted 0.00077.
  - **So at Qiskit's default the gain is measured and its cause is not established.** This is a real limit of the stronger run. The design excludes the starting placement and the choice of couplers. It does not separate the number of gates from their order, the duration of the circuit, how often each coupler is used, and the qubit on which each bit is read.

![CANDOR minus SABRE for each circuit, sorted by the size of the difference, one panel for each run](../results/hardware_v4/trials_20/distribution.png)

*Every circuit of the main comparison (HARDWARE). Lines show the shot noise. The values are in [`HARDWARE_LOG.md`](HARDWARE_LOG.md).*

### 4.8 Hardware: a bad place on the chip, seen from two sides

**HARDWARE.** The routing jobs showed that the reported calibration can miss a bad place. The placement jobs showed that avoiding a bad place decides who wins. In one of the two placement jobs it was the same place. We therefore report them together.

#### The calibration missed it: identical circuits on two days (post-hoc)

One place on `ibm_fez` was used on three days: by greedy in job 1 of the placement series, and by job A of the routing comparison on the two days after. This analysis was made after the results were known.

- **The same circuits lost 0.126 overnight.** CANDOR's 18 circuits of job A ran on 30 December and again, unchanged and on the same qubits, on 31 December. Their mean Hellinger fidelity fell from 0.871 to 0.746. The calibration showed nothing: from it the model expected a slightly better result on the second day. The circuits lost 1.35 times as much signal as the model says on the first day [1.23, 1.49], on a logarithmic scale, and 3.39 times on the second [2.81, 4.05]. Jobs B and C ran in another place within ten minutes of it, and there the factor did not rise (1.25 and 1.18, 1.39 and 1.12).
- **The change is about 12 times the routing gain that we measure** (+0.0106). It belongs to this place: the mean change of the same comparison was −0.0028 in job B and +0.0099 in job C.
- **Most of the loss goes with one qubit.** Of the correlations between bits that end on qubit 1, 71% of the ideal size was left on the first day and nothing on the second. On its neighbour, qubit 0, it went from 66% to 22%. On the day of the failure IBM reported a readout error of 2.3% for qubit 1 and almost the same errors for its two couplers as before. The day before, when the qubit still worked, it had reported a readout error of 11.9%.
- **The one circuit that avoids qubit 1 kept its score.** It went from 0.861 to 0.853. The other 17 circuits all use qubit 1, and each lost between 0.074 and 0.247.
- **It is a direct observation of a known warning.** Nation and Treinish [R13] point out that the calibration data of IBM devices leaves out errors such as crosstalk and the effect of neighbouring spectator qubits, so that a score computed from it is better read as an upper bound. They name drift of the device as one possible reason for their own negative results. We give the size of one such case and the qubit. We did not measure the cause. Crosstalk, spectator qubits and a change of the device after its calibration would all fit.

#### Avoiding a bad place decides the placement comparison (secondary result)

**HARDWARE.** The plan and the analysis were committed before the first job ([`HARDWARE_PREREG_V3.md`](HARDWARE_PREREG_V3.md)). **It compares a coarse use of the calibration with a fine-grained one, not none with some.** Greedy placement starts at the well-connected qubit with the lowest average error around it. Scored placement uses the error of every coupler. CANDOR routes both versions, and they run next to each other in one job on `ibm_fez`, with 4,000 shots per circuit. The circuits are 36 QAOA circuits with 7 to 10 qubits and a predicted gain of at least 0.05 in ESP.

Two of the three planned jobs ran. At first the third was not sent because greedy would have started on the same 15 qubits as in job 2. After the results of the two jobs were known, we fixed a rule for sending it: greedy had to start on new qubits after a new calibration, with no coupler above 0.80% reported error in its circuits. On three daily checks until 2 January 2027 the two conditions never held together, so the job did not run. On the last day greedy had moved to new qubits, but 12 of its 18 circuits would have used a coupler above the limit. The plan allows the analysis on fewer jobs. We treat this as the secondary hardware result: the routing comparison of section 4.7 tests the main claim, matches its prediction, and changes only the routes.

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
- **Without that coupler the scored placement lost every time.** In the three circuits of job 2 that do not use it, the difference is −0.0200 [−0.0472, +0.0072], and scored was higher on 0 of 3. Three circuits settle nothing. It points the same way as the unselected circuits of section 4.7: outside the most favourable cases no gain shows. The two sets test different things, though, placement here and routing there.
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

## 5. Limitations

**Where CANDOR loses.**

- **QFT.** From CANDOR's placement QFT-9 needs 0.50 and QFT-10 needs 9.50 more SWAPs than SABRE. From SABRE's placement QFT-10 loses by 45.50. SABRE ran with 5 trials. QFT and GHZ have one instance per size, so they cannot be held out, and there are two pairs per size. These are examples and not averages.
- **Random circuits** are level at best, also against SABRE with only 5 trials. With 10 qubits CANDOR adds 1.65 more SWAPs [0.47, 2.78] when both start from its placement, and over all sizes 3.47 more [2.78, 4.20] when each router starts from its own.

**What the search does not guarantee.** On 183 of the 420 pairs (44%) the search used up its budget. Those routes come from the greedy completion and carry no optimality guarantee. Where the search finishes, the guarantee is relative to the fixed placement, the relaxed gate order and the restricted SWAPs.

**Time.** With RZZ as one gate CANDOR takes a median of 0.35 s per circuit and SABRE with 5 trials 2.0 ms, a factor of 180 [49, 582]. After decomposition it is 0.53 s against 2.1 ms, a factor of 251 [80, 594]. The two intervals overlap widely, so this does not show that decomposition makes the factor larger. Against t|ket⟩ with a lookahead of 10 the factors are 58 [16, 181] and 82 [26, 188]. The intervals are wide because the times fall into two groups: a search that finishes early is fast, and one that uses up its budget is slow. CANDOR is written in Python and SABRE is compiled. We did not measure how much of the factor this explains, and it does not make the factor smaller for anyone who runs the code as it is.

**The equal-time comparison was run on a computer that slowed down.** The two runs behind the first table of section 4.5 did not use the check for a quiet machine that guards the times above, and the cause of the slowdown is not known. A slowdown of CANDOR's search gives the other routers more time, so it cannot favour CANDOR on the average pair: SABRE was given 1.29 times the time that CANDOR needs on a quiet machine (median). On 35 of the 420 pairs it was given less. We ran SABRE on these 35 pairs again with the full time, a check that was not planned, and it needed the same number of SWAPs on every one. We did not repeat this for t|ket⟩.

**Predicted success is too optimistic.** ESP lies above the simulated fidelity in 94% of the cases, by 0.160 on average. It ranks routes at a correlation of 0.94. Our comparative claims rest on the ranking and not on absolute values. The gain from the routing cost is the exception: ESP reports a gain there that the simulation does not confirm, so we use simulated fidelity.

**How much larger the placement gain is, is uncertain.** The ratio of 23.7 [14.2, 62.7] on the two device calibrations cannot be distinguished from the 13.8 [9.9, 21.3] on synthetic ones. The size of the placement gain also changes from day to day. On eight daily calibrations it was between +0.0095 and +0.1080 in ESP on `ibm_fez`, and between +0.0020 and +0.0071 on `ibm_kingston`.

**What the simulated fidelity leaves out.** It has no readout errors, no crosstalk and no errors of one-qubit gates, and it uses the median T1 and T2 of the device for every qubit.

**The placement score ignores readout.** It uses two-qubit errors only. It can therefore put a circuit on qubits with poor readout without any penalty, although the Hellinger fidelity that a device run measures is directly sensitive to readout. This is a limit of the scoring function and not of one run. On `ibm_fez`, 154 of 156 qubits got a new readout error between 29 and 30 December 2026 (median 1.06% before and 1.17% after), while none of the 176 couplers got a new two-qubit error. The score sees no difference between these two calibrations.

**Two-qubit errors are not always renewed daily.** The hardware series was designed on the assumption that the calibration differs from day to day. From 10 to 26 December 2026 `ibm_fez` had 16 full updates of its two-qubit errors in a row, 20.7 to 41.8 hours apart, with a median of 24.7 hours. After that there was none for at least 86 hours. The date of a calibration record does not show this, because the record is also renewed when only readout errors change.

**One device, and few places on it.** The two placements of the hardware series use different qubits. Between two jobs on the same two-qubit calibration the greedy placement uses the same place again, so a repeat there cannot tell a general advantage of error-aware placement from a weak place on the chip. After a new calibration it often moves: on 7 of 16 earlier calibrations of `ibm_fez` it would have used none of the 14 qubits it started from in the first job. Its place is chosen anew by each calibration and is not one fixed patch. Even so, only a few places on one device are sampled, and in both jobs that ran the gain comes from one poor place (section 4.8). A second device, or a placement drawn at random as a third arm, would settle this better.

**The cause of the routing gain on hardware is not established.** With SABRE at 5 trials the number of saved gates explains it. With 20 trials, the default, the planned regression decides nothing, and in the two jobs with little scatter the gain does not grow with the gates saved (section 4.7). The gain at the default stands as a measurement without a confirmed mechanism.

**One routing cost was tested.** The result holds for this form of cost at β = 10 inside this router. It does not show that no use of calibration data in routing can help.

**Only one decomposition is recognised.** Block detection finds CX, RZ, CX. An RZZ gate written in another way, for example after translation to the native gates of the device, is still missed.

**The order of events.** Block detection was added after the decomposition test had exposed the limit of gate-level detection. It was then validated on the same set that had exposed it. The 20 new graphs of section 4.6 are the only independent check.

**Mixed configurations.** The ablation of section 4.2, the calibration results of section 4.3 and the comparison at equal candidates were made with gate-level detection and RZZ as one gate. For QAOA in that form both detections give identical routes, which we checked on all 120 pairs. For random circuits they do not.

**Scope.** Circuits have at most 10 qubits. All devices are of one family, heavy-hex, with synthetic calibrations or stored snapshots. Two devices of one type are not a sample of devices. Everything is simulation, except where hardware results are reported.

## 6. Conclusion

Calibration data belongs in the placement. In our router it brought no detectable gain in the routing cost. What makes the routing competitive is awareness of commuting gates, and the granularity at which they are detected decides whether that survives a normal compilation pipeline. The gain is specific: it appears on QAOA circuits, it does not appear on random circuits, it shrinks when the starting placement is SABRE's, and it costs far more time than SABRE needs. These statements come from simulation. Two were tested on a device. From the same placement, CANDOR's routes of QAOA circuits scored slightly higher than SABRE's, by the amount the model predicts, with 5 trials for SABRE and with 20 (section 4.7). At 20 trials we could not confirm that the saved gates are the cause. The scored placement did better than the greedy one, but in each job because greedy sat in one poor place (section 4.8). In one of the two the calibration did not show it. The same place later cost identical circuits 0.126 in fidelity overnight, about 12 times the routing gain, again without a sign in the calibration. A compiler that relies on calibration data is only as good as that data, and a hardware comparison is only as good as its pairing.

## Use of AI tools

The research question, the router design, the experimental design and the claims in this work are the author's own. Claude Code was used as a development tool for implementing and refactoring the routing package, authoring the test suite, writing the benchmark, scaling, structure and comparison harnesses, scheduling and scoring the IBM Quantum hardware runs, building the reproduction pipeline, and drafting the documentation — including the project report, the issue and decision logs, and the README. All generated output was reviewed, tested and verified by the author, who takes full responsibility for the correctness and originality of this work.

> **Note for the author, to be removed.** The paragraph is copied from [`DISCLOSURE.md`](DISCLOSURE.md). It does not say that this paper draft was written with Claude Code as well. It was, so the paragraph needs that addition before submission, and its last sentence becomes true for this text only after you have reviewed it.
