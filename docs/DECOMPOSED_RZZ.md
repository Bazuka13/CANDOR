# Does the lead survive when RZZ is written as CX, RZ, CX?

**Sections 1 to 5 were written and committed on 28 December 2026, before any circuit of the second version was routed.** Everything here is simulation on synthetic calibrations.

## 1. Why this matters

CANDOR's whole lead over SABRE comes from commuting gates ([`INDEPENDENT_TEST_SET.md`](INDEPENDENT_TEST_SET.md), section 11). The rules look at one gate at a time. They see that two RZZ gates commute. Written as CX, RZ, CX, the same
interaction is three gates, and the block is not recognised. Many compiled circuits carry RZZ in that form, so the lead may depend on how the circuit is written.

## 2. The circuits

All 215 circuits of the independent test set, in two versions with the same gates in the same order: RZZ(a, b) as one gate, and as CX(a, b), RZ on b, CX(a, b), which is Qiskit's own definition. Both versions are in `results/decomposed_rzz/circuits.json`
(`scripts/decomposed_set.py`).

| Family | Circuits | With at least one RZZ |
|---|---:|---:|
| QAOA | 60 | 60 |
| Random | 150 | 74 |
| QFT, GHZ (not held out) | 5 | 0 |

- **A circuit without RZZ is the same in both versions.** Its routes must be identical to the ones on record. This is a check of the run.
- **The set is not new.** The independent test set was used once to test the frozen configuration. Here nothing is chosen with it: the configuration is the frozen one, and the question is about the input format.

## 3. What is run

The frozen configuration, on the two calibrations of the test set. Baselines as before: SABRE with 5 trials, t|ket⟩ with lookahead 10. Every route is checked against the original circuit.

| Placement, the same for all routers | Routers |
|---|---|
| Greedy, from the decomposed circuit. **Primary** | CANDOR with commutation on and off, SABRE, t\|ket⟩ |
| Greedy, from the one-gate version | the same |
| SABRE's, from the decomposed circuit | CANDOR with commutation on, SABRE |

The greedy placement counts gates between two qubits, and a decomposed RZZ counts twice. This was computed beforehand, without routing: the placement stays the same on all 120 QAOA pairs and changes on 107 of the 148 random pairs with an RZZ. The second row separates that effect from the routing.

## 4. How it will be read

*Lead* is CANDOR minus SABRE in added SWAPs, from the primary placement, over the 120 QAOA pairs. With RZZ as one gate it is −6.87 [−8.18, −5.60]. *Share kept* is the lead on the decomposed circuits divided by that lead, on the same pairs, resampled together.

| Result | Reading |
|---|---|
| The interval of the lead contains 0 or lies above it, or the share kept is below one half | **The lead collapses.** The paper must say that it depends on RZZ being given as one gate |
| Otherwise | **The lead largely survives.** The mechanism has to be named |

One half is the limit that `INDEPENDENT_TEST_SET.md`, section 5, uses for "shrunk materially". The number and its interval are reported in both cases, and so is a lead that is smaller but still there.

**Only if the lead collapses:** the detection is extended to recognise a CX, RZ, CX block as one commuting interaction, and the comparison is run again. This takes at most two days. It is an option that is off by default, so the frozen configuration does not change.
It is not a new idea: Shi et al. (ASPLOS 2019) detect commuting CNOT-Rz-CNOT blocks before scheduling and mapping, and Itoko et al. (2019, 2020) use gate commutation rules and gate transformation in the mapping.

## 5. What we expect

- **The lead collapses.** What is left of the freedom is on the control side only: two CX gates with the same control still commute, and an RZ between two CX on their target blocks everything there.
- SABRE and t|ket⟩ change little, because they follow program order in both versions.
- With commutation off, CANDOR stays behind SABRE as before.
- Random circuits change little.
