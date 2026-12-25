# Case study: `rand_10_s2418`, the one SWAP loss to SABRE

Written 25 December 2026. **Simulation, on synthetic calibration sample 0.** Every number comes from
`results/expanded_matrix/case_rand_10_s2418.json` (written by `scripts/case_loss.py`) or from the
`config_*.csv` files beside it.

Of 252 pairs where CANDOR's search finished, this is the only one where it used more SWAPs than SABRE
(`Qiskit-Sabre-L0-decay`): **14 against 13**. No code was changed because of it.

## In short

**CANDOR's route is one SWAP longer and slightly cheaper by the measure it minimises.** SABRE used one SWAP
on the worst coupler of the device. CANDOR used two SWAPs on a better coupler instead. This is the cost
function working as designed, and the margin is very small.

## 1. The circuit and the layout

A random 10-qubit circuit with 21 two-qubit gates, one of them a `swap` of its own. Both routers start from
CANDOR's greedy placement:

| Logical qubit | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| Physical qubit | 27 | 58 | **25** | 19 | **64** | 26 | 57 | 56 | 65 | 66 |

Logical qubits 2 and 4 share four gates, and the placement puts them at the two ends of coupler **25-64**.
Its error is **0.1628, the highest of the 76 couplers**. The device median is 0.0114.

## 2. The two routings

| | CANDOR `A*-noise+comm` | SABRE `L0-decay` |
|---|---|---|
| SWAPs | 14 | **13** |
| Noise-weighted cost, β = 10 | **15.635254** | 15.644966 |
| Predicted success (model) | **0.1075** | 0.1021 |
| Depth | 40 | **37** |
| Search | finished, 14,526 of 20,000 states | - |
| Unitary check | passed | passed |

SWAPs on each coupler:

| Coupler | Error | CANDOR | SABRE |
|---|---|---|---|
| **25-64** | **0.162799** | **0** | **1** |
| **26-65** | 0.030914 | **2** | **0** |
| 27-65 | 0.004910 | 4 | 4 |
| 27-66 | 0.007526 | 3 | 3 |
| 26-64 | 0.011732 | 2 | 2 |
| 19-58 | 0.010385 | 2 | 2 |
| 19-56 | 0.015248 | 1 | 1 |

Twelve SWAPs fall on the same couplers in both routes. The whole difference is the first two rows.

## 3. Why the search preferred the longer route

A SWAP costs 1 + β × error, with β = 10.

- SABRE's extra SWAP: 1 + 10 × 0.162799 = **2.627992**
- CANDOR's two SWAPs: 2 × (1 + 10 × 0.030914) = **2.618280**

CANDOR's choice is cheaper by 0.0097, so the search takes it. SABRE never sees error rates, so to it one
SWAP is simply better than two.

The two routes cost the same at β = 9.9038. Below that value SABRE's route would be the cheaper of the two.
That shows how close the call is. It is not a reason to change β, which was fixed before these runs.

## 4. What matters more than the one SWAP

- **The placement did more damage than the routing.** Starting from SABRE's own placement, CANDOR needs 9
  SWAPs, at a cost of 10.21 and a predicted success of 0.447. SABRE needs 10 from there. Both routes in
  this case study are poor because they start from a poor placement.
- **The cost function does not see the circuit's own gates.** It prices SWAPs only. CANDOR's route still
  runs five of the circuit's two-qubit gates across coupler 25-64, and SABRE's runs four and a SWAP. That
  is why predicted success is low for both.
- On the other calibration sample CANDOR's search ran out of budget, and it used 20 SWAPs against 13. That
  row is a fallback and is not one of the 252.

## 5. What this does and does not show

- It shows that fewest SWAPs and lowest noise-weighted cost are different goals. CANDOR aims at the second,
  so "never uses more SWAPs" was never guaranteed.
- It does not show that CANDOR's route would do better on hardware. Predicted success is a model value,
  and the difference is small.
- The search looks only at SWAPs that touch a waiting gate, so its result is least-cost within that set
  and not over all routes.
