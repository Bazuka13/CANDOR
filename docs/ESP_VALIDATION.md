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

**Status of the source, 28 December 2026: verified.** The owner has read the full text (open access, CC BY) and confirms both formulas: Eq. 1 is the register-wide form, ESP1 = G · exp(−D/T2), and Eq. 2 the per-qubit form, ESP2 = G · [(1 + exp(−D/T2))/2]^n. G is the product of the gate
fidelities, D the circuit duration and n the register size. *The status as it was before the run, unchanged:* The record and the abstract were checked: density-matrix simulation of 1,056 routed instances, with the register-wide form optimistic in 58%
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

---

# Results (added 27 December 2026, after the run)

226 circuit and calibration pairs, 1,356 routed instances, 6,780 simulations. Every route is identical to the one in the test-set run. Data: `results/esp_validation/`. The tables come from
`scripts/central_tables.py`.

## 6. Verdict

1. **Our ESP is optimistic, clearly so.** Under the primary noise it lies above the simulated fidelity in 94.0% of the instances, by 0.160 on average and by up to 0.411. For QAOA it is
   always above. An ESP value of this project must not be read as an expected fidelity.
2. **It ranks instances correctly all the same.** The rank correlation with the simulated fidelity is 0.939 under the primary noise and 0.985 with Heron times. The limit set in advance was 0.9.
3. **Four of the five comparisons are supported, one is not.** The scored placement against the greedy one, CANDOR against SABRE from the same placement and each from its own, and CANDOR against t|ket⟩ keep
   their sign, and their simulated intervals exclude 0. **The gain from error rates in the routing cost (β = 10 against β = 0) fails:** ESP reports +0.0082, the simulation +0.0018 with an interval that
   contains 0. Every document that quotes the β gain in ESP says so.
4. **By the rule of section 5, our ESP therefore does not pass as a whole.** It can carry the placement result and the comparisons between routers. It cannot carry the β result.

The differences are smaller in the simulation than in ESP, also where the sign holds. The placement gain is +0.0711 instead of +0.1117.

## 7. The three predictors

| Noise | Predictor | Optimistic | Optimistic, QAOA | Mean error | Largest error | Rank correlation | Rank correlation with Hellinger |
|---|---:|---:|---:|---:|---:|---:|---:|
| Eagle, full (**primary**) | (a) our ESP | 94.0% | 100.0% | +0.160 | +0.411 | 0.939 | 0.770 |
| Eagle, full (**primary**) | (b) register-wide | 90.2% | 100.0% | +0.098 | +0.283 | 0.952 | 0.784 |
| Eagle, full (**primary**) | (c) per qubit | 29.3% | 98.9% | −0.018 | −0.201 | 0.968 | 0.784 |
| Heron, full | (a) our ESP | 89.1% | 99.3% | +0.048 | +0.171 | 0.985 | 0.772 |
| Heron, full | (b) register-wide | 86.6% | 99.3% | +0.034 | +0.145 | 0.986 | 0.774 |
| Heron, full | (c) per qubit | 39.6% | 98.2% | −0.000 | −0.137 | 0.989 | 0.775 |
| Eagle, Pauli | (a) our ESP | 92.3% | 100.0% | +0.126 | +0.359 | 0.952 | 0.779 |
| Eagle, Pauli | (b) register-wide | 85.5% | 100.0% | +0.064 | +0.230 | 0.961 | 0.790 |
| Eagle, Pauli | (c) per qubit | 20.0% | 97.5% | −0.051 | −0.203 | 0.972 | 0.783 |
| Heron, Pauli | (a) our ESP | 88.0% | 99.3% | +0.039 | +0.151 | 0.987 | 0.773 |
| Heron, Pauli | (b) register-wide | 82.3% | 99.3% | +0.024 | −0.134 | 0.988 | 0.775 |
| Heron, Pauli | (c) per qubit | 27.2% | 97.8% | −0.010 | −0.142 | 0.990 | 0.775 |
| Eagle, gates only | (a) our ESP | 64.0% | 97.8% | +0.008 | −0.138 | 0.994 | 0.769 |
| Eagle, gates only | (b) register-wide | 2.8% | 13.4% | −0.054 | −0.179 | 0.992 | 0.775 |
| Eagle, gates only | (c) per qubit | 0.1% | 0.4% | −0.169 | −0.344 | 0.977 | 0.761 |

- **Adding decoherence helps the bias, and changes the ranking little.** The register-wide form (b) is still optimistic in 90.2% of the instances. The per-qubit form (c) is the closest.
- **Form (c) is not free of optimism here.** Under Pauli noise it is optimistic in 20.0% of the instances with Eagle times, and in 97.5% of the QAOA instances. The abstract of [R47] reports none under
  Pauli noise. The setting is not the same (noise model, reference fidelity, circuits), and the full text could not be read, so this is a difference and not a contradiction. *(28 December 2026: the owner has read it since, see section 2.)*
- **Next to the published figures (added 28 December 2026).** Alahamade [R47] reports the register-wide form optimistic in 57.7% of the instances, by up to 0.21, and the per-qubit form never optimistic under Pauli noise. Our ESP has no decoherence term and is optimistic in 94.0% of the instances, by 0.160 on average,
  with a rank correlation of 0.94. **Our comparisons rest on that ranking, not on the absolute values.**
- **Against the Hellinger fidelity the ranking is weaker** (0.770 for our ESP under the primary noise). A hardware run measures Hellinger fidelity, so a predicted gain in ESP carries over to it only loosely.

## 8. The comparisons of this project

"Same sign" counts the pairs where both measures differ between the two sides.

**Primary noise (Eagle, full):**

| Comparison | Our ESP | Simulated fidelity | Same sign | By the rule |
|---|---:|---:|---:|---:|
| scored placement − greedy placement | +0.1117 [+0.0832, +0.1441] | +0.0711 [+0.0517, +0.0927] | 178 of 201 | supported |
| β = 10 − β = 0 | +0.0082 [+0.0047, +0.0117] | +0.0018 [−0.0012, +0.0050] | 107 of 142 | **not supported** |
| CANDOR − SABRE, same placement | +0.0355 [+0.0279, +0.0437] | +0.0275 [+0.0198, +0.0354] | 154 of 175 | supported |
| CANDOR − SABRE, each its own placement | +0.0701 [+0.0302, +0.1052] | +0.0373 [+0.0105, +0.0616] | 211 of 226 | supported |
| CANDOR − t\|ket⟩, same placement | +0.0440 [+0.0350, +0.0536] | +0.0337 [+0.0251, +0.0427] | 160 of 180 | supported |

**Heron times, full noise:**

| Comparison | Our ESP | Simulated fidelity | Same sign | By the rule |
|---|---:|---:|---:|---:|
| scored placement − greedy placement | +0.1117 [+0.0832, +0.1441] | +0.0971 [+0.0726, +0.1248] | 192 of 201 | supported |
| β = 10 − β = 0 | +0.0082 [+0.0047, +0.0117] | +0.0043 [+0.0017, +0.0071] | 127 of 142 | supported |
| CANDOR − SABRE, same placement | +0.0355 [+0.0279, +0.0437] | +0.0319 [+0.0247, +0.0401] | 167 of 175 | supported |
| CANDOR − SABRE, each its own placement | +0.0701 [+0.0302, +0.1052] | +0.0607 [+0.0256, +0.0913] | 225 of 226 | supported |
| CANDOR − t\|ket⟩, same placement | +0.0440 [+0.0350, +0.0536] | +0.0397 [+0.0307, +0.0494] | 171 of 180 | supported |

**QAOA only, primary noise:**

| Comparison | Our ESP | Simulated fidelity | Same sign | By the rule |
|---|---:|---:|---:|---:|
| scored placement − greedy placement | +0.0534 [+0.0174, +0.1004] | +0.0421 [+0.0115, +0.0791] | 29 of 35 | supported |
| β = 10 − β = 0 | −0.0012 [−0.0047, +0.0021] | −0.0059 [−0.0117, −0.0001] | 31 of 36 | ESP shows no difference |
| CANDOR − SABRE, same placement | +0.0858 [+0.0669, +0.1045] | +0.0786 [+0.0615, +0.0962] | 41 of 41 | supported |
| CANDOR − SABRE, each its own placement | +0.1945 [+0.1233, +0.2583] | +0.1187 [+0.0719, +0.1591] | 45 of 46 | supported |
| CANDOR − t\|ket⟩, same placement | +0.0963 [+0.0713, +0.1212] | +0.0848 [+0.0642, +0.1056] | 41 of 41 | supported |

**Why β fails.** β = 10 accepts more SWAPs to use better couplers. More SWAPs take longer, ESP has no term for time, and so it credits the better couplers and never charges for the wait. With gate errors alone the
simulated gain is there. With the short gates of a Heron device it is small but there. With Eagle times it cannot be told from zero, and for QAOA the simulated difference is slightly negative.

**On real calibrations the same thing happens.** With the errors and times of `ibm_fez` and `ibm_kingston`, over all 420 held-out pairs up to 10 qubits, ESP reports a β gain of +0.0015 [+0.0006, +0.0025] and the simulation
+0.0005 [−0.0011, +0.0019]. The placement gain agrees in both, +0.0359 and +0.0351 ([`REAL_CALIBRATION.md`](REAL_CALIBRATION.md), section 6). So the β gain is not supported there either.

## 9. What this does not cover

- Circuits with 9 and 10 qubits, which are 97 of the 210 held-out circuits. They were left out of this check, and are included in the run on real calibrations.
- Readout, crosstalk, one-qubit gates, and differences of T1 and T2 between qubits.
- Hardware. This compares one model with a more detailed model.
