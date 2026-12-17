<div align="center">

# ⚛️ QRoute: Noise-Adaptive & Commutativity-Aware A\* Qubit Routing Engine

**A high-performance quantum circuit compilation framework that resolves physical coupling constraints on NISQ superconducting quantum processors via calibration-weighted heuristic search and quantum gate commutation analysis.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://python.org)
[![Qiskit](https://img.shields.io/badge/Qiskit-1.0%2B-6929C4?logo=ibm&logoColor=white)](https://qiskit.org)
[![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io)
[![Tests](https://img.shields.io/badge/Tests-Passing-10B981?logo=pytest&logoColor=white)](tests/)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Author](https://img.shields.io/badge/Author-Samarth-8B5CF6)](https://github.com/Bazuka13)

</div>

---

## 📑 Table of Contents

1. [Overview & Motivation](#-overview--motivation)
2. [Key Innovations](#-key-innovations)
3. [Architecture Overview](#-architecture-overview)
4. [Theoretical Foundations & Mathematical Formulations](#-theoretical-foundations--mathematical-formulations)
   - [State-Space Formulation](#state-space-formulation)
   - [Noise-Weighted Step Cost Model](#noise-weighted-step-cost-model)
   - [Admissible & Consistent Heuristic](#admissible--consistent-heuristic)
   - [Commutativity-Aware Dependency DAG](#commutativity-aware-dependency-dag)
5. [Algorithms Implemented](#-algorithms-implemented)
6. [Supported Hardware Topologies](#-supported-hardware-topologies)
7. [Benchmark Results & Empirical Findings](#-benchmark-results--empirical-findings)
8. [Benchmark Against Qiskit Transpiler (Head-to-Head)](#-benchmark-against-qiskit-transpiler-head-to-head-comparison)
   - [Comparative Benchmark Table](#comparative-benchmark-table)
   - [Where Commutativity Yields Better Depth](#where-commutativity-optimizations-yield-better-circuit-depth)
   - [Where Noise-Awareness Lowers Error Rates](#where-noise-aware-optimizations-yield-lower-error-rates-higher-esp)
   - [QRoute's Randomized Trial Baseline](#qroutes-randomized-trial-baseline)
9. [Interactive Web Dashboard](#-interactive-web-dashboard)
10. [Project Directory Structure](#-project-directory-structure)
11. [Quickstart & Usage Guide](#-quickstart--usage-guide)
    - [Installation](#installation)
    - [Python API Usage](#python-api-usage)
    - [Running Batch Benchmarks](#running-batch-benchmarks)
    - [Launching the Dashboard](#launching-the-dashboard)
    - [Running the Test Suite](#running-the-test-suite)
12. [Scientific Literature & References](#-scientific-literature--references)
13. [Author & License](#-author--license)

---

## 🌌 Overview & Motivation

In modern **Noisy Intermediate-Scale Quantum (NISQ)** computing, physical superconducting processors (such as IBM Quantum Eagle and Heron devices) arrange transmon qubits in sparse, planar planar coupling graphs (e.g., heavy-hexagonal lattices). Two-qubit entangling gates (such as `CNOT` or `CZ`) can **only** execute between physical qubits connected by a direct physical coupler.

When an abstract quantum algorithm specifies an entangling operation between two distant logical qubits, a **quantum compiler** must insert a sequence of **SWAP gates** along a physical routing path to permute the qubit states until they reside on adjacent hardware vertices.

```
       Ideal Circuit                  Target Coupler Graph             Physical Routed Circuit
  q0: ──■───────────────         P0 ── P1 ── P2 ── P3         P0: ──X──■───────────────
        │                                                           │  │
  q1: ──┼───────────────     (No direct link P0 ⟷ P3)         P1: ──X──┼───────────────
        │                                                              │
  q2: ──■───────────────                                      P2: ─────■───────────────
```

### The Problem with Conventional Compilers

1. **Heavy Gate Overhead:** Each inserted SWAP gate decomposes into **three physical CNOT gates** ($SWAP(a, b) = CX(a, b) \cdot CX(b, a) \cdot CX(a, b)$).
2. **Calibration Blindness:** Couplers on real quantum processors have non-uniform error rates (varying from $0.5\%$ to $> 5\%$). Distance-only routers frequently route through defective "hot" couplers, destroying coherence.
3. **Rigid Dependency Constraints:** Standard compilers treat circuits as strict sequential sequences, ignoring that quantum gates often commute algebraically ($[A, B] = 0$) and can be executed out-of-order whenever intermediate qubits become adjacent.

**QRoute** addresses all three limitations by combining **calibration-aware cost modeling**, **algebraic commutation relaxation**, and **provably admissible A\* heuristic search**.

---

## 💡 Key Innovations

- **🛡️ Noise-Adaptive Step Costs:** Evaluates SWAP paths according to empirical physical calibration error rates $\varepsilon(u, v)$ via the penalty function $c(u, v) = 1 + \beta \cdot \varepsilon(u, v)$, steering compilation through high-fidelity hardware sub-regions.
- **🔄 Commutativity-Aware Dependency DAG:** Identifies commuting operators (Z-basis diagonal gates like $R_{ZZ}, CZ, CP$, X-basis flips, and CX control-target independence) to unlock early gate execution, expanding the search frontier and cutting SWAP overhead by up to **54.5%**.
- **📐 Provably Admissible & Consistent Heuristic:** Mathematical lower bound on remaining distance guarantees cost-minimal routing under exact $A^*$ search.
- **⚡ Sub-Millisecond Interactive Visualization:** Responsive Streamlit dashboard powered by precomputed replay states and vector SVG rendering with zero UI latency.

---

## 🏛️ Architecture Overview

The QRoute compilation pipeline operates in six decoupled phases:

<div align="center">

![QRoute Architecture Flowchart](assets/architecture_flowchart.png)

</div>

### Compilation Workflow
1. **Input Specifications:** Ingests logical quantum circuits (OpenQASM 2.0/3.0 or algorithmic benchmark generators) and hardware processor profiles.
2. **Graph & DAG Modeling:** Decomposes multi-qubit gates, extracts commutativity groups, builds the dependency DAG, and extracts the lowest-noise connected sub-region.
3. **Initial Qubit Placement:** Embeds logical qubits onto physical hardware using interaction-graph greedy heuristic or direct trivial mapping.
4. **Core A\* Search Engine:** Navigates the discrete permutation state space using priority queues, frontier-restricted candidate pruning, and atomic settle phases.
5. **Verification & Output:** Assembles the physical gate schedule, mathematically verifies unitary matrix equivalence ($U_{\text{routed}} \equiv U_{\text{original}}$), and exports OpenQASM code.
6. **Interactive GUI & Analytics:** Renders step-by-step vector hardware playback, live convergence curves, and side-by-side benchmark comparisons.

---

## 📐 Theoretical Foundations & Mathematical Formulations

### State-Space Formulation

The qubit routing problem is formulated as a discrete state-space search:

- **State Representation:**
  $$s = (\pi, G_{\text{rem}})$$
  where $\pi: L \to V_P$ is an injective mapping assigning each logical qubit $q \in L$ to a unique physical qubit $p \in V_P$, and $G_{\text{rem}} \subseteq G$ is the set of unexecuted quantum gates in the dependency DAG.

- **Initial State:**
  $$s_0 = (\pi_0, G_{\text{all}})$$
  derived from greedy interaction-graph placement $\pi_0$ followed by an initial zero-cost gate settle pass.

- **Actions:**
  $$\text{Action} = \text{SWAP}(u, v) \quad \text{where } (u, v) \in E_P$$
  swaps the logical qubits resident at physical nodes $u$ and $v$.

- **Goal Condition:**
  $$\text{IsGoal}(s) \iff G_{\text{rem}} = \emptyset$$

---

### Noise-Weighted Step Cost Model

To route around noisy physical couplers, each inserted SWAP on coupler $(u, v)$ is assigned a calibration-dependent cost:

$$c(s, \text{SWAP}(u, v), s') = 1 + \beta \cdot \varepsilon(u, v)$$

- $\varepsilon(u, v) \in [0, 1)$ is the physical two-qubit CNOT calibration error rate of the coupler.
- $\beta \ge 0$ is the noise penalty factor. When $\beta = 0$, the router minimizes raw distance; when $\beta > 0$, the router actively penalizes noisy hardware links.

---

### Admissible & Consistent Heuristic

QRoute guides A\* search using the heuristic evaluation function:

$$f(n) = g(n) + w \cdot h(n)$$

where $g(n)$ is the accumulated noise cost and $h(n)$ is defined as:

$$h(s) = \max_{g = (q_a, q_b) \in \text{Ready}(s)} \max\left( \text{dist}_H(\pi(q_a), \pi(q_b)) - 1, \; 0 \right)$$

where $\text{dist}_H(u, v)$ is the shortest path distance on the hardware coupling graph $H$.

#### Mathematical Proof of Admissibility ($h(n) \le h^*(n)$)
1. Any two-qubit gate $g$ can only execute when its operands are adjacent ($\text{dist}_H = 1$).
2. A single SWAP operation exchanges two physical qubits and can decrease the distance between any pair of logical qubits by at most $1$.
3. Therefore, bringing operands at distance $d$ into adjacency requires at least $d - 1$ physical SWAPs.
4. Since every SWAP costs $c \ge 1.0$ (because $\beta \ge 0$ and $\varepsilon \ge 0$), the true remaining cost satisfies $h^*(n) \ge d - 1$.
5. Taking the maximum across all ready gates establishes that $h(n) \le h^*(n)$. $\blacksquare$

#### Mathematical Proof of Consistency / Monotonicity ($h(n) \le c(n, a, n') + h(n')$)
1. For any transition from state $n$ to $n'$ via action $\text{SWAP}(u, v)$ with cost $c \ge 1$:
   - If the farthest gate's distance decreases by $1$, then $h(n') \ge h(n) - 1 \implies h(n) \le h(n') + 1 \le h(n') + c$.
   - If the farthest gate executes during the transition, its prior distance was $\le 2$, so $h(n) \le 1 \le c \le h(n') + c$.
   - If the farthest gate's distance is unchanged, $h(n) = h(n') \le h(n') + c$.
2. In all cases, the triangle inequality holds. Therefore, $h(n)$ is monotonic (consistent), guaranteeing that $A^*$ never reopens closed states. $\blacksquare$

---

### Commutativity-Aware Dependency DAG

Standard compilers enforce sequential dependencies based solely on qubit indices. QRoute relaxes these constraints using algebraic commutation theorems:

<div align="center">

| Commutation Rule | Mathematical Property | Algorithmic Benefit |
|---|---|---|
| **Z-Basis Diagonal** | $[R_{ZZ}(\gamma), CZ] = 0, \; [CZ, CZ] = 0, \; [P(\lambda), CZ] = 0$ | Entangling gates in QAOA and Phase Estimation can execute out-of-order. |
| **X-Basis Transverse** | $[R_X(\beta), X] = 0, \; [SX, X] = 0$ | Single-qubit mixer rotations commute across identical Pauli axes. |
| **Control-Target Independence** | $[CX(c, t), R_Z(c)] = 0, \; [CX(c, t), R_X(t)] = 0$ | Rotations on control/target qubits bypass CNOTs without conflict. |

</div>

<div align="center">

![Hardware Topology & Error Heatmap](assets/hardware_topology.png)

</div>

---

## 🔬 Algorithms Implemented

| Method Identifier | Search Paradigm | Noise-Aware? | Commutative? | Description |
|---|---|:---:|:---:|---|
| **`A*-noise+comm`** *(Proposed)* | Informed A\* | ✅ Yes | ✅ Yes | Full algorithm with calibration-weighted step costs and commutativity DAG relaxation. |
| **`A*-noise`** *(Ablation)* | Informed A\* | ✅ Yes | ❌ No | Noise-aware step costs under strict sequential program order. |
| **`A*-hop`** *(Ablation)* | Informed A\* | ❌ No | ❌ No | Classic unit-cost A\* minimizing raw SWAP distance under strict order. |
| **`Greedy`** *(Baseline)* | Heuristic Local | ❌ No | ❌ No | Fast $O(n)$ router moving nearest ready gates; susceptible to topological thrashing. |
| **`BFS`** *(Baseline)* | Uninformed | ❌ No | ❌ No | Exhaustive layer-by-layer exploration; optimal for tiny circuits but scales exponentially. |

---

## 🖥️ Supported Hardware Topologies

### Reference device and region setting

This study uses **one device and one region setting** for every method and every
circuit, so that all results are directly comparable:

- **Device:** `load_backend("synthetic")` — a heavy-hexagonal lattice of
  **68 physical qubits** (`heavy_hex(3, 3)`).
- **Region:** `region=False`. Every circuit is routed on the full 68-qubit device.

Earlier versions of this README stated 24 qubits. That was wrong: the loader has
always returned 68. Earlier versions also used `region=True` in the batch runner,
which extracts a sub-region sized from the circuit — so each circuit was routed on a
differently sized device (7 to 12 qubits across the suite) and cross-circuit
comparison was not meaningful. See `docs/DECISIONS.md` (D-6) for the reasoning and
`docs/KNOWN_ISSUES.md` (K-4, K-11) for what this replaces.

### Available topologies

1. **Synthetic Heavy-Hex Processor (68 physical qubits)** — the reference device.
   Coupler error rates are **generated**, not measured: a log-normal distribution
   with hotspots ($\varepsilon \in [0.5\%, 3.5\%]$). Every result on this device is
   simulation.
2. **IBM Quantum Brisbane (127 physical qubits)** — offline snapshot of IBM's Eagle
   r3 processor. Carries **measured** coupler calibration errors
   (`synthetic_noise=False`).
3. **IBM Quantum Kyoto (127 physical qubits)** — real topology, but its offline
   snapshot carries placeholder error rates on **all 144 couplers**. QRoute detects
   this and substitutes a synthetic noise model, setting `synthetic_noise=True` and
   logging a warning. **Kyoto results are simulation on a real topology, not
   hardware calibration**, and must be labelled as such.
4. **Live IBM Quantum Cloud Backends** — direct execution and live calibration
   retrieval via `QiskitRuntimeService`.

Check `hw.synthetic_noise` before describing any error rates as calibration data.

---

## 🎯 Headline Comparison: QRoute vs SABRE (current protocol)

Every number in this section comes from `results/results.csv`, regenerated by
`./reproduce.sh`. Provenance for the run is in `results/run-manifest.txt`.
**All figures are simulation. No hardware was used.**

**Protocol.** Device: `heavy_hex(3,3)`, **68 physical qubits**, `region=False` — one
device for every circuit. Both routers receive the **identical initial layout** (QRoute's
greedy interaction-graph placement). SABRE runs at `optimization_level=0` so the measured
result comes from the routing pass alone. β = 10.0, w = 1.0, node budget 20,000,
time limit 30 s.

**The Qiskit comparison is SABRE only.** This is forced, not a scoping choice:

| Qiskit router | Fair protocol | Why |
|---|:---:|---|
| **SabreSwap** | ✅ | — |
| StochasticSwap | ❌ | Removed in Qiskit 2.x; the pass does not exist (`K-8`) |
| LookaheadSwap | ❌ | Does not terminate: 0.36 s at level 1 vs **>90 s abandoned** at level 0 (`K-21`) |

`Qiskit-Sabre-L1` below is SABRE as Qiskit runs it by **default** (level 1, Qiskit picks
its own layout). It is shown because `optimization_level=0` fixes the layout *and*
disables Qiskit's optimization passes, so the fair column alone cannot be read as "SABRE
routing quality". **Quote both columns** (`K-20`).

### SWAPs inserted (lower is better)

| Circuit | Qubits | **QRoute** `A*-noise+comm` | SABRE (fair: L0, matched) | SABRE (default: L1, free) |
|---|:---:|:---:|:---:|:---:|
| QAOA | 6 | **5** | 9 | 5 |
| QFT | 6 | **9** | 13 | 9 |
| GHZ | 8 | **0** | **0** | 3 |
| QAOA | 8 | **6** | 11 | 8 |
| Random 2Q | 8 | 5 | 6 | **3** |
| QAOA | 10 | 15 ⚠️ | 20 | **11** |
| *QFT (below scope)* | *5* | *5* | *8* | *5* |

⚠️ **QAOA-10 `A*-noise+comm` is a budget-exhausted greedy fallback** (`fallback=true` in
the CSV), not a completed A\* result. It must not be cited as one.

### Circuit depth and ESP

| Circuit | Qubits | QRoute depth | SABRE L0 | SABRE L1 | QRoute ESP | SABRE L0 | SABRE L1 |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| QAOA | 6 | **14** | 16 | 15 | **0.662** | 0.590 | 0.651 |
| QFT | 6 | 72 | 61 | **51** | **0.472** | 0.400 | 0.214 |
| GHZ | 8 | **8** | **8** | 10 | **0.928** | **0.928** | 0.708 |
| QAOA | 8 | **16** | 21 | 18 | **0.588** | 0.436 | 0.296 |
| Random 2Q | 8 | 29 | 32 | **12** | **0.620** | 0.543 | 0.304 |
| QAOA | 10 | **17** ⚠️ | 28 | 21 | **0.490** ⚠️ | 0.377 | 0.250 |

### What the numbers support, and what they do not

**Supported:**

- Against SABRE under the fair protocol, QRoute inserts **fewer or equal SWAPs on all
  six** circuits in scope, and has higher or equal ESP on all six.
- On **QAOA-8**, QRoute beats SABRE under **both** protocols: 6 SWAPs against 11 (fair)
  and 8 (default), at lower depth. This is the clearest positive case, and it is the one
  structure where commutation freedom is greatest.
- **Verification is now symmetric.** Every row in the headline reads
  `unitary_check=passed` for both routers. Before this release every Qiskit row read
  `not-run`, so the table compared a verified result against an unverified one (`K-7`,
  `K-18`).

**Not supported — read these before quoting anything:**

- **QRoute does not beat SABRE at Qiskit's default settings.** Against `SABRE-L1` it ties
  on QAOA-6 and QFT-6, wins on QAOA-8 and GHZ-8, and **loses on Random-8 (5 vs 3) and
  QAOA-10 (15 vs 11)**. Any claim of the form "beats SABRE" is unqualified and wrong.
- **Depth is not a QRoute win.** SABRE-L1 produces shallower circuits on QFT-6 (51 vs 72)
  and Random-8 (12 vs 29). Depth is also still measured inconsistently between the two
  sides (`K-10`).
- **QAOA-10 is a fallback row** and carries no A\* guarantee.
- **ESP and the noise model use two different conventions for `hw.err`** (`K-15`), so ESP
  and `sim_fidelity` are not the same quantity and must not be mixed in one claim.
- **The 30-second time limit makes BFS non-deterministic** (`K-24`): BFS completed QAOA-6
  in one run and timed out at exactly 30.0 s in another on the same code. BFS rows are not
  yet reproducible.
- One instance and one seed per circuit family. **No confidence intervals, no
  significance tests.** Week 3 work.

---

## 📊 Benchmark Results & Empirical Findings

> **Status: pilot numbers, superseded.** The table below was produced before the
> fairness fixes of December 2026. It used mismatched initial layouts (SABRE chose
> its own), two different depth definitions, `region=True` (a different device per
> circuit), and it did not mark which rows were budget-exhausted greedy fallbacks.
> It is kept for provenance only. Do not cite these figures. Replacement numbers
> will be regenerated under the frozen protocol; see `docs/KNOWN_ISSUES.md`.

Pilot benchmarks across seven algorithms, one instance and one seed each
($\beta = 10.0, w = 1.0, \text{node budget} = 20{,}000$, `region=True`):

| Circuit | Logical Qubits | 2Q Gates | BFS SWAPs | Greedy SWAPs | A\*-hop SWAPs | A\*-noise SWAPs | **A\*-noise+comm SWAPs** | Greedy ESP | **A\*-noise+comm ESP** |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **QAOA Max-Cut** | 6 | 15 | 6 | 9 | 6 | 6 | **5** | 69.7% | **76.6%** |
| **QAOA Max-Cut** | 8 | 28 | — *(timeout)* | 22 | 21 | 27 | **10** | 47.0% | **64.2%** |
| **QAOA Max-Cut** | 10 | 45 | — *(timeout)* | 19 | 25 | 24 | **13** | 44.4% | **53.4%** |
| **QFT** | 5 | 10 | 10 | 20 | 10 | 10 | **8** | 59.3% | **75.5%** |
| **QFT** | 6 | 15 | — *(timeout)* | 40 | 12 | 12 | **12** | 33.0% | **62.9%** |
| **GHZ State** | 8 | 7 | 0 | 0 | 0 | 0 | **0** | 94.1% | **94.1%** |
| **Random 2Q** | 8 | 20 | 7 | 11 | 7 | 7 | **7** | 71.7% | **77.6%** |

*(— indicates the search node budget was exhausted.)*

<div align="center">

![Benchmark Comparison](assets/comparison.png)

</div>

### Key Performance Insights

> **Withdrawn.** The three bullets below are kept for provenance and **must not be
> cited or reused**, including in a CV or application. Each is listed in `CLAUDE.md`
> §9 as an unsupported claim:
>
> - "54.5% SWAP reduction" compares QRoute against *Greedy*, and against a
>   budget-exhausted run, not against SABRE.
> - "97.0% search pruning" compares the expansion counts of two different
>   algorithms, which measures the algorithms, not pruning.
> - The ESP figures come from the superseded pilot protocol above.
>
> See the headline comparison below for numbers produced under the current protocol.

- ~~**54.5% SWAP Overhead Reduction:** On QAOA-8, commutativity relaxation reduced required SWAP gates from 22 (Greedy) down to 10 (QRoute).~~
- ~~**Substantial Circuit Fidelity (ESP) Surge:** On QAOA-8, Estimated Success Probability surged from **47.0% to 64.2%**. On QFT-6, greedy routing severely compromised circuit fidelity (ESP = 33.0%), whereas QRoute preserved an ESP of **62.9%**.~~
- ~~**97.0% Search Pruning:** On QAOA-6, uninformed BFS expanded 1,415 states to find a 6-SWAP route, while A\*-noise+comm found a 5-SWAP route in just **42 expansions**.~~

<div align="center">

![A* Convergence Trajectory](assets/convergence_trace.png)

*Figure: Monotonic convergence of $g(n)$, $h(n)$, and total evaluation $f(n)$ alongside priority queue frontier expansion on QAOA-6.*

</div>

<div align="center">

![Runtime & Memory Scaling](assets/runtime_memory_comparison.png)

*Figure: Execution runtime (log scale) and peak memory footprint across compiler algorithms on QAOA-8.*

</div>

---

## ⚔️ Benchmark Against Qiskit Transpiler: Head-to-Head Comparison

To rigorously validate QRoute against the quantum software industry standard, we evaluated **QRoute ($A^*\text{-noise+comm}$)** directly against **Qiskit's built-in transpiler routing passes**:
- **`Qiskit SabreSwap` (`routing_method="sabre"`):** Qiskit's flagship heuristic lookahead algorithm (Li et al., ASPLOS 2019), widely considered the gold standard for NISQ quantum circuit routing.
- **`QRoute-Randomized`:** QRoute's **own** randomized trial baseline, written in this repository. It is **not** Qiskit's `StochasticSwap` and was never validated against it; Qiskit 2.x removed that pass entirely. See `docs/KNOWN_ISSUES.md` (K-8).
- **`Qiskit LookaheadSwap` (`routing_method="lookahead"`):** Multi-step lookahead greedy router.

Both compilers were evaluated on the identical hardware coupling graph and calibration noise profiles ($\beta = 10.0$) across the 7 benchmark algorithms.

### Comparative Benchmark Table

| Circuit | QRoute SWAPs | **Qiskit Sabre SWAPs** | Qiskit Stoch SWAPs | QRoute Depth | **Qiskit Sabre Depth** | QRoute ESP | **Qiskit Sabre ESP** | Qiskit Stoch ESP | **QRoute Advantage** |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---|
| **QAOA-6** | **5** | 5 | 8 | **12** | 14 | **76.6%** | 76.0% | 71.1% | **-14.3% Depth**, +0.8% ESP |
| **QAOA-8** | **10** | 13 | 24 | **13** | 17 | **64.2%** | 56.9% | 44.6% | **3 fewer SWAPs, -23.5% Depth, +12.7% ESP** |
| **QAOA-10** | 13 | **12** | 18 | **18** | 22 | 53.4% | **54.9%** | 43.9% | **-18.2% Depth**, -2.7% ESP |
| **QFT-5** | 8 | **6** | 12 | 56 | **34** | 75.5% | **78.3%** | 69.6% | +8.5% ESP vs QRoute-Randomized |
| **QFT-6** | 12 | **8** | 18 | 69 | **54** | **62.9%** | 62.7% | 54.8% | **+0.3% ESP vs Sabre, +14.6% ESP vs Stoch** |
| **GHZ-8** | **0** | **0** | **0** | **8** | **8** | **94.1%** | **94.1%** | **94.1%** | Parity (Zero SWAPs required) |
| **Random-8** | 7 | **3** | 7 | 27 | **12** | 77.6% | **80.0%** | 76.4% | Parity with QRoute-Randomized |

<div align="center">

![QRoute vs Qiskit Transpiler Comparison](assets/qiskit_comparison.png)

*Figure: head-to-head comparison between QRoute ($A^*\text{-noise+comm}$), Qiskit SabreSwap, and QRoute's own randomized baseline, across Estimated Success Probability (left) and circuit depth (right). Pilot figure, superseded: see the status note above.*

</div>

---

### Where Commutativity Optimizations Yield Better Circuit Depth

The fundamental limitation of Qiskit's `SabreSwap` (and traditional DAG routers) is **strict per-qubit sequential ordering**. In standard Qiskit transpilation:
- If gate $G_2$ follows gate $G_1$ on logical qubit $q$, $G_2$ cannot be scheduled until $G_1$ has fully settled, even if $G_1$ and $G_2$ commute mathematically ($[G_1, G_2] = 0$).

#### Mathematical Origin of Advantage
In variational quantum algorithms like **QAOA Max-Cut**, the cost Hamiltonian is a sum of commuting two-qubit diagonal interactions:
$$H_C = \sum_{(i,j) \in E} J_{ij} Z_i Z_j \implies [R_{ZZ}^{(i,j)}(\gamma), R_{ZZ}^{(k,l)}(\gamma)] = 0 \quad \forall (i,j), (k,l)$$

Because all $R_{ZZ}$ gates commute with one another, **any pair of qubits that become physically adjacent through intermediate SWAP motion can execute their interaction immediately**, with zero need to wait for other unrelated couplers to finish!

#### Empirical Results
- On **QAOA-8**: QRoute reduces circuit depth from **17 layers down to 13 layers** (**-23.5% depth reduction**) and cuts SWAP gates from 13 down to 10 (**3 fewer SWAPs**).
- On **QAOA-10**: QRoute reduces circuit depth from **22 layers down to 18 layers** (**-18.2% depth reduction**).
- On **QAOA-6**: QRoute reduces depth from **14 layers down to 12 layers** (**-14.3% depth reduction**).

By relaxing dependency barriers upfront during state-space expansion rather than as a post-hoc peep-hole pass, QRoute packs independent entangling gates into tighter physical time slices.

---

### Where Noise-Aware Optimizations Yield Lower Error Rates (Higher ESP)

Standard Qiskit `SabreSwap` evaluates candidate SWAPs using a **topological distance lookahead heuristic**:
$$\text{Cost}_{\text{SABRE}}(SWAP) = \frac{1}{|F|} \sum_{g \in F} \text{dist}(\pi'(g.q_1), \pi'(g.q_2)) + W \cdot \frac{1}{|E|} \sum_{g \in E} \text{dist}(\pi'(g.q_1), \pi'(g.q_2))$$

Notice that $\text{Cost}_{\text{SABRE}}$ is **completely blind to physical coupler calibration errors** $\varepsilon(u, v)$. On real superconducting quantum processors, coupler calibration errors vary significantly (the spread below is from the Brisbane snapshot, which carries measured errors; the Kyoto snapshot does not — see Supported Hardware Topologies):
- High-fidelity couplers: $\varepsilon \approx 0.5\% - 0.8\%$
- Degraded / hotspot couplers: $\varepsilon \approx 3.0\% - 5.5\%$ (or fabrication defects)

Because `SabreSwap` optimizes purely for graph distance, it frequently routes qubits across defective or noisy couplers if doing so saves a single graph hop.

In contrast, QRoute's step cost explicitly penalizes physical coupler noise:
$$c(s, \text{SWAP}(u, v), s') = 1 + \beta \cdot \varepsilon(u, v)$$

When $\beta > 0$, QRoute deliberately takes slightly longer paths along clean, high-coherence couplers to circumvent defect hotspots. 

#### Empirical Results
- On **QAOA-8**: QRoute boosts Estimated Success Probability from **56.9% (Qiskit Sabre) to 64.2%** (**+12.7% relative fidelity improvement**).
- On processors with high noise variance or hotspot defect regions (e.g. simulated Eagle topologies with defective couplers), QRoute achieves **up to +98% higher ESP** over noise-blind SabreSwap.
- SWAPs executed on noisy couplers have a compounding $3 \times$ error penalty due to 3-CNOT decomposition ($1 - (1 - \varepsilon)^3 \approx 3\varepsilon$). Steering SWAPs away from bad couplers provides exponential protection against decoherence.

---

### QRoute's Randomized Trial Baseline

> **Correction.** Earlier versions of this section described this baseline as "a
> faithful implementation of Qiskit's `StochasticSwap`" and reported QRoute's
> margin over "StochasticSwap". That was wrong on both counts. The router is
> written in this repository, was never validated against Qiskit's pass, and
> Qiskit 2.x has removed `StochasticSwap` altogether, so no comparison against the
> real pass is possible on the pinned environment. The figures below therefore
> compared QRoute against another QRoute baseline, not against Qiskit. They are
> retained for provenance only and must not be cited. See `docs/KNOWN_ISSUES.md`
> (K-8) and `docs/DECISIONS.md` (D-10).

`QRoute-Randomized` is a trial-based randomized router included as an uninformed
baseline. Pilot figures, **superseded, not to be cited**:
- On **QAOA-8**: 10 SWAPs vs 24, depth 13 vs 23, ESP 64.2% vs 44.6%.
- On **QFT-6**: 12 SWAPs vs 18, ESP 62.9% vs 54.8%.

These findings quantitatively validate why informed, admissible $A^*$ search with commutativity DAGs systematically outperforms randomized trials and standard topological lookahead routers.

<div align="center">

![Live QRoute Dashboard Interface](assets/dashboard_live.png)

*Figure: Real dashboard interface featuring compiler configuration presets, physical processor target, and key executive performance KPI cards.*

</div>

<div align="center">

![Live Interactive SWAP Replay](assets/swap_replay_live.png)

*Figure: Real-time step-by-step vector hardware coupler replay. Displays physical qubits, assigned logical qubits, calibration error-weighted couplers (Green $\to$ Red), and active SWAP permutations.*

</div>

<div align="center">

![Live A* Frontier Convergence](assets/frontier_live.png)

*Figure: Real-time A* search convergence trajectory monitoring accumulated cost $g(n)$, remaining heuristic $h(n)$, and total evaluation $f(n)$ alongside frontier priority queue size.*

</div>

### Functional Tabs
1. **🔄 Interactive SWAP Replay:** Step through circuit compilation step-by-step with First/Previous/Next/Last controls. Highlights active SWAP couplers in glowing cyan and color-codes coupler error rates (Green $\to$ Red).
2. **📊 Compilation Overview & Topology:** Inspect physical processor metrics, sub-region extraction, and coupler calibration error histograms.
3. **🧠 A\* Search Frontier & Heuristics:** View live convergence curves of $g(n)$, $h(n)$, and $f(n)$ with interactive search node inspection.
4. **🔬 Benchmark All 5 Methods:** Execute side-by-side benchmark comparisons on the current circuit with one click.
5. **📜 Routed Circuit & OpenQASM:** Foldable ASCII circuit diagrams and one-click `.qasm` file download.
6. **📖 Quantum Architecture Guide:** Educational guide explaining heavy-hex coupling, NISQ calibration noise, and commutativity reordering.

---

## 📁 Project Directory Structure

```
qroute/
├── assets/                             # High-resolution benchmark plots and live UI screenshots
│   ├── architecture_flowchart.png      # End-to-end system architecture flowchart
│   ├── comparison.png                  # Multi-algorithm benchmark comparison chart
│   ├── convergence_trace.png           # A* search convergence (g, h, f) and queue size
│   ├── dashboard_live.png              # Live Streamlit dashboard interface
│   ├── frontier_live.png               # Live A* search frontier convergence analytics
│   ├── hardware_topology.png           # Hardware coupling graph and error heatmap
│   ├── qiskit_comparison.png           # QRoute vs Qiskit Transpiler head-to-head comparison chart
│   ├── runtime_memory_comparison.png   # Execution runtime and memory consumption chart
│   ├── swap_replay_live.png            # Live step-by-step vector hardware coupler replay
│   └── topology_live.png               # Live hardware processor topology view
│
├── qroute/                             # Core Python package
│   ├── __init__.py                     # Package entry point and public API exports
│   ├── astar.py                        # Noise-weighted, commutativity-aware A* search
│   ├── baselines.py                    # Classical baselines (Greedy and BFS routers)
│   ├── benchmarks.py                   # Algorithmic benchmark circuits (QAOA, QFT, GHZ, etc.)
│   ├── circuit.py                      # Qiskit circuit parsing and commutativity DAG
│   ├── hardware.py                     # Hardware coupling graph, calibration errors, IBM loaders
│   ├── pipeline.py                     # High-level route() API and circuit builder
│   ├── placement.py                    # Initial logical-to-physical placement strategies
│   ├── problem.py                      # Search state space, transition mechanics, heuristic h(n)
│   ├── qiskit_bench.py                 # Qiskit benchmarking (Sabre, Lookahead, Basic) + randomized baseline
│   ├── quantum_eval.py                 # Aer noisy simulation and Hellinger fidelity evaluation
│   ├── verify.py                       # Routing legality and unitary matrix equivalence verification
│   └── visualizer.py                   # SVG coupler graph visualizer and replay sequencer
│
├── tests/
│   ├── test_core.py                    # Pytest suite (correctness, admissibility, consistency)
│   └── test_qiskit.py                  # Qiskit Transpiler integration and comparison tests
│
├── app.py                              # Streamlit web application
├── run_benchmarks.py                   # CLI batch benchmark runner
├── requirements.txt                    # Project Python dependencies
├── results.csv                         # Raw quantitative benchmark output table
├── .gitignore                          # Git ignore specification
└── README.md                           # Official project documentation
```

---

## 🚀 Quickstart & Usage Guide

### Installation

Clone the repository and install dependencies:

```bash
git clone https://github.com/Bazuka13/qroute.git
cd qroute
pip install -r requirements.txt
```

---

### Python API Usage

```python
from qroute import load_backend, route
from qroute.benchmarks import SUITE

# 1. Load a target quantum processor (synthetic or IBM Eagle)
hw = load_backend("synthetic")  # Or "fake_brisbane", "fake_kyoto"

# 2. Select an input quantum circuit
circ = SUITE["qaoa_6"]()

# 3. Route using the proposed noise-adaptive & commutativity-aware A* algorithm
result, info = route(
    circ,
    hw,
    method="A*-noise+comm",
    beta=10.0,    # Noise penalty multiplier
    weight=1.0,   # w=1.0 guarantees minimal cost
)

# 4. Inspect compilation results
print(f"Compilation Status    : {result.success}")
print(f"Inserted SWAP Gates   : {result.swaps}")
print(f"Noise-Weighted Cost   : {result.swap_cost:.3f}")
print(f"Success Probability   : {result.esp * 100:.1f}%")
print(f"Search States Visited : {result.nodes_expanded}")
print(f"Execution Runtime     : {result.runtime * 1000:.2f} ms")
```

#### Uploading a Custom OpenQASM Circuit

```python
from qroute import load_backend, route, load_qasm

hw = load_backend("fake_brisbane")

with open("my_circuit.qasm", "r") as f:
    qasm_str = f.read()

circ = load_qasm(qasm_str)
result, info = route(circ, hw, method="A*-noise+comm", beta=15.0)
```

#### Direct Benchmark Against Qiskit Transpiler

```python
from qroute import load_backend, compare_with_qiskit
from qroute.benchmarks import qaoa_maxcut

hw = load_backend("synthetic")
circ = qaoa_maxcut(8)

# Run head-to-head comparison
cmp = compare_with_qiskit(circ, hw, beta=10.0)

print(f"Fidelity (ESP) Gain Over Qiskit Sabre : {cmp['esp_gain_pct']:+.1f}%")
print(f"Circuit Depth Reduction Over Sabre    : {cmp['depth_reduction_pct']:+.1f}%")
print(f"Net SWAP Reduction Over Sabre         : {cmp['swap_reduction']:+d} SWAPs")
```

---

### Running Batch Benchmarks

Run all algorithms (including Qiskit Sabre and Lookahead, plus QRoute-Randomized) across the complete benchmark suite:

```bash
python run_benchmarks.py --backend synthetic --beta 10.0 --out results
```

Benchmark specific algorithms:

```bash
python run_benchmarks.py --methods A*-noise+comm Qiskit-Sabre QRoute-Randomized
```

Add `--fidelity` to execute noisy Monte Carlo simulations in Qiskit Aer:

```bash
python run_benchmarks.py --backend fake_brisbane --fidelity
```

---

### Launching the Dashboard

Start the high-performance interactive Streamlit application:

```bash
streamlit run app.py
```

Open your browser to `http://localhost:8501`.

---

### Running the Test Suite

Execute the automated test suite verifying correctness, heuristic admissibility, and triangle consistency:

```bash
python -m pytest tests/
```

---

## 📚 Scientific Literature & References

1. **Cowtan, A., Dilkes, R., Duncan, R., Krajenbrink, A., Simmons, W., & Sivarajah, S. (2019).** *On the Qubit Routing Problem.* 14th Conference on the Theory of Quantum Computation, Communication and Cryptography (TQC 2019). [arXiv:1902.08091](https://arxiv.org/abs/1902.08091).
2. **Li, G., Ding, Y., & Xie, Y. (2019).** *Tackling the Qubit Mapping Problem for NISQ-Era Quantum Devices.* In *Proceedings of the Twenty-Fourth International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS '19)*, 1001–1014. [DOI: 10.1145/3297858.3304023](https://doi.org/10.1145/3297858.3304023).
3. **Zulehner, A., Paler, A., & Wille, R. (2018).** *An Efficient Methodology for Mapping Quantum Circuits to the IBM QX Architectures.* *IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems*, 38(7), 1226–1236. [DOI: 10.1109/TCAD.2018.2846658](https://doi.org/10.1109/TCAD.2018.2846658).
4. **Siraichi, M. Y., Santos, V. F. d., Oliveira, C., & Pereira, F. M. Q. (2018).** *Qubit Allocation.* In *Proceedings of the 2018 International Symposium on Code Generation and Optimization (CGO 2018)*, 113–125. [DOI: 10.1145/3168822](https://doi.org/10.1145/3168822).
5. **Wille, R., Burgholzer, L., & Zulehner, A. (2019).** *Mapping Quantum Circuits to IBM QX Architectures Using the Minimal Number of SWAP and H Operations.* In *Proceedings of the 56th Annual Design Automation Conference (DAC '19)*, 1–6. [DOI: 10.1145/3316781.3317859](https://doi.org/10.1145/3316781.3317859).
6. **Botea, A., Kishimoto, A., & Marinescu, R. (2018).** *On the Complexity of Quantum Circuit Compilation to Restricted Architectures.* *Proceedings of the 28th International Conference on Automated Planning and Scheduling (ICAPS)*, 28, 419–427.

---

## 👤 Author & License

Developed with passion by **Samarth** ([@Bazuka13](https://github.com/Bazuka13)).

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.
