# How far can the predicted success probability be trusted?

**Sections 1 to 5 were written and committed on 27 December 2026, before anything here was simulated.** Results are added below them. Everything is
simulation. No hardware is involved.

## 1. The question

Many results of this project are stated in ESP, the estimated success probability, among them the largest one: scoring the *placement* with error rates
raises ESP by 0.1444. ESP is a formula and was never checked against a simulation of the same noise. It also has **no decoherence term**.

Our claims compare two configurations on the same circuit. A biased predictor still supports them if it ranks the two correctly. So **ranking matters more than bias** here.

## 2. The predictors

With e the error rate of the coupler a gate uses, D the duration of the routed circuit and n the number of logical qubits:

| | Formula | Source |
|---|---|---|
| (a) our ESP | G, the product of (1 − e) over all two-qubit gates. A SWAP counts as 3 gates, and the program's own gates count as well | `candor/problem.py` |
| (b) register-wide | G · exp(−D/T2) | Alahamade [R47], as given by the owner |
| (c) per qubit | G · [(1 + exp(−D/T2))/2]^n | Alahamade [R47], as given by the owner |

**Status of the source.** The record and the abstract were checked: density-matrix simulation of 1,056 routed instances, with the register-wide form optimistic in 58%
of them and the per-qubit form never optimistic under Pauli noise. The full text could not be opened from here. The two formulas, and the figures "57.7%" and
"up to 0.21", come from the owner and were not checked.

## 3. The reference: density-matrix simulation

- **Reference value:** the fidelity ⟨ψ|ρ|ψ⟩ between the noisy final state ρ and the ideal final state ψ, on the logical qubits.
- **Gate errors:** after each two-qubit gate a depolarizing channel whose average gate error is e, the convention of `candor/quantum_eval.py`. A SWAP is three gates.
- **Decoherence:** every logical qubit, busy or idle, for the whole duration D.
- **Not included, in the predictors or in the reference:** errors and duration of one-qubit gates, readout, crosstalk, and differences of T1 and T2 between qubits.

| Noise | Gate errors | Decoherence |
|---|---|---|
| gates only | yes | none. This is what our ESP assumes |
| Pauli | yes | dephasing with T2 |
| **full (primary)** | yes | relaxation with T1 and T2 |

Coupler errors are those of the synthetic device, as in all ESP results of the project. It has no T1, T2 or gate times, so the medians of two real calibration
snapshots are used: **Eagle, primary** (`FakeBrisbane`: 660 ns per two-qubit gate, T1 = 232 µs, T2 = 150 µs), because its coupler errors are the closest, and Heron (`FakeFez`: 84 ns,
145 µs, 88 µs).

Because a depolarizing channel commutes with every gate on its two qubits, a SWAP with an empty device qubit acts on the logical qubit in the same way whatever the
empty qubit holds. So n qubits are enough to simulate the routed circuit exactly under this model.

## 4. The instances

All held-out circuits with at most 8 qubits of the independent test set (`INDEPENDENT_TEST_SET.md`): 23 QAOA and 90 random, on both calibration samples. Each in six configurations: the frozen one,
β = 0, the scored placement, SABRE from CANDOR's placement, SABRE from its own, and t|ket⟩ from CANDOR's placement. That is 1,356 instances. The routes are those of the test-set run: they are
computed again, and the script stops if SWAPs or ESP differ. **The ESP in the frozen results does not change, whatever comes out.**

## 5. What is reported, and how it is read

1. For each predictor and each noise: the share of instances where it is optimistic (above the reference), the largest signed error, and the Spearman rank correlation
   with the reference, over all instances and for QAOA and random circuits.
2. For the comparisons the project makes, on the same circuit: scored placement minus greedy placement, β = 10 minus β = 0, CANDOR minus SABRE from the same placement and each from its own, and CANDOR
   minus t|ket⟩. For each: the mean ESP difference, the mean simulated difference with a 95% interval, and how often the two have the same sign.
3. **Our ESP ranks correctly** if its rank correlation is at least 0.9 over all instances under the full noise, and if no comparison changes its sign: where the interval of the ESP
   difference excludes 0, the simulated difference has the same sign and its interval excludes 0 as well. A comparison that fails is named, and every document that quotes it says so.

**What we expect.** Our ESP is optimistic almost everywhere under the full noise, because it ignores decoherence. It ranks well overall, because gate count drives both. The β comparison is
the one at risk: its effect is small, and β = 10 adds SWAPs, which cost time.
