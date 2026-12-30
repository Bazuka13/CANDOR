# Placement against routing on real device calibrations

**Sections 1 to 5 were written and committed on 27 December 2026, before the run. Results are added below them.** Everything here is simulation. The
error rates are those IBM reported for two real devices. No job was sent.

## 1. Why

Every ESP figure of the project so far comes from the synthetic reference device. Its median coupler error is about 1.0%. The
snapshots used here have 0.38% (`ibm_fez`) and 0.18% (`ibm_kingston`). A gain in predicted success grows with the errors, so the published gains cannot be carried over to a real device. The owner decided on 27 December 2026
that the real calibrations carry the headline and that the synthetic figures stay as a separate, labelled condition.

## 2. What is already known, so this is not blind

- All results on the synthetic device, including the independent test set.
- **The QAOA half of this comparison.** A first power calculation for the hardware run routed the 60 QAOA circuits on both snapshots. Scored minus greedy placement gave +0.0238 ESP on
  `ibm_fez` and +0.0308 on `ibm_kingston`. β = 10 minus β = 0 gave +0.0015 and +0.0011. The 150 random circuits have not been routed on either device.
- ESP fails its check for the β comparison (`ESP_VALIDATION.md`). This is why a second measure is used here.

## 3. What is run

- **Circuits:** the 210 held-out circuits of the independent test set. Nothing is chosen or tuned on the outcome.
- **Calibrations:** the snapshots `FakeFez` (February 2025) and `FakeKingston` (April 2026) that ship with the pinned `qiskit-ibm-runtime`, so that anyone can repeat it. Couplers with a
  reported error of 0.5 or more, and qubits cut off by removing them, are left out for every router. That makes 420 pairs.
- **Configurations:** the frozen router from the greedy placement, from the scored placement, from the same scoring without error rates and from SABRE's placement; the frozen router with β = 0; SABRE at 5
  trials from the greedy placement and from its own; t|ket⟩ from the greedy placement. Every route gets the same checks as in the fairness experiments.
- **Two measures:** ESP, and the state fidelity from exact density-matrix simulation with coupler errors, T1 and T2 (`scripts/esp_validation.py`), with the device's own median times. Readout errors
  are left out of both.

## 4. How it will be read

1. **The headline** is the placement gain (scored minus greedy placement) next to the routing gain (β = 10 minus β = 0), over both devices together and for each alone, in both measures, with 95% intervals.
2. **The ratio** of the two gains is reported with its interval. It is quoted as a number only where the routing gain is distinguishable from zero. Where it is not, dividing by it means nothing, and
   the text says that the routing gain cannot be told from zero.
3. **The three layout conditions** against SABRE are repeated here in SWAPs and in both measures.
4. **Why the synthetic gains are larger.** ESP is a product over gates, so −ln(ESP) is close to the expected number of errors. If only the size of the errors differs, the placement removes about the same
   *share* of the expected errors on every device. The share is reported for each device. If it differs, coupler size is not the whole reason, and the text says so.
5. The result is reported whatever it is, also if the routing gain is negative.

## 5. Limits fixed in advance

Two snapshots of two devices of the same type are not a sample of devices. T1 and T2 are the device's medians, so a placement that lands on a short-lived qubit is not punished here. Neither
placement looks at T1, T2 or readout.

---

# Results (added 27 December 2026, after the run)

420 pairs, 3,360 routes, all checked. The raw rows were committed before they were read (`0281b91`). Data: `results/real_calibration/`. The tables come from `scripts/central_tables.py`.
**Simulation with calibrations reported by IBM. Nothing here was measured on hardware.**

## 6. The headline: error rates belong in the placement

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

- *Added 30 December 2026:* **the first rows compare a fine-grained use of the calibration with a coarse one.** The greedy placement uses it too, through the mean two-qubit error around a qubit (section 11 describes the effect). "Scored with − without error rates" compares calibration with none. It slightly understates the effect: in 22 of 420 cases the version without error rates picked the greedy placement, which had seen them.
- **At the placement they help, in both measures.** Scoring placements by expected fidelity raises predicted success by +0.0359 [+0.0296, +0.0432] over the greedy placement in use, and the simulated fidelity by +0.0351 [+0.0288, +0.0424].
  It is better in 250 pairs, equal in 104 and worse in 66. It also saves SWAPs (−0.40 [−0.68, −0.14]).
- **In the routing cost they bring almost nothing.** ESP reports +0.0015 [+0.0006, +0.0025]. The simulated fidelity, which includes decoherence, reports +0.0005 [−0.0011, +0.0019]. **That cannot be told from zero.** ESP is known to overstate
  exactly this comparison ([`ESP_VALIDATION.md`](ESP_VALIDATION.md)), so the second figure is the one to rely on. It costs +0.12 [+0.05, +0.21] SWAPs.
- **The idea of placing by error rates is not ours.** It is in t|ket⟩ (Sivarajah et al. [R28]) and in Murali et al. [R7]. What is measured here is how the two uses of the same data compare under one protocol.

QAOA only:

| Gain | Device | Pairs | Predicted success (ESP) | Simulated fidelity | Added SWAPs |
|---|---:|---:|---:|---:|---:|
| Placement: scored by fidelity − greedy placement in use | Both | 120 | +0.0273 [+0.0199, +0.0356] | +0.0312 [+0.0225, +0.0409] | −0.49 [−0.77, −0.19] |
| Placement: scored by fidelity − greedy placement in use | `ibm_fez` | 60 | +0.0238 [+0.0146, +0.0339] | +0.0235 [+0.0132, +0.0345] | −0.13 [−0.47, +0.17] |
| Placement: scored by fidelity − greedy placement in use | `ibm_kingston` | 60 | +0.0308 [+0.0200, +0.0434] | +0.0390 [+0.0268, +0.0527] | −0.85 [−1.32, −0.38] |
| Placement: scored with − without error rates | Both | 120 | +0.0576 [+0.0427, +0.0774] | +0.0550 [+0.0403, +0.0741] | −0.03 [−0.34, +0.32] |
| Placement: scored with − without error rates | `ibm_fez` | 60 | +0.0755 [+0.0563, +0.0983] | +0.0682 [+0.0511, +0.0875] | +0.20 [−0.13, +0.57] |
| Placement: scored with − without error rates | `ibm_kingston` | 60 | +0.0396 [+0.0245, +0.0605] | +0.0417 [+0.0252, +0.0636] | −0.25 [−0.67, +0.18] |
| Routing: β = 10 − β = 0 | Both | 120 | +0.0013 [−0.0001, +0.0028] | −0.0016 [−0.0047, +0.0014] | +0.08 [−0.01, +0.19] |
| Routing: β = 10 − β = 0 | `ibm_fez` | 60 | +0.0015 [−0.0006, +0.0038] | −0.0019 [−0.0063, +0.0020] | +0.10 [+0.00, +0.20] |
| Routing: β = 10 − β = 0 | `ibm_kingston` | 60 | +0.0011 [−0.0003, +0.0028] | −0.0013 [−0.0052, +0.0024] | +0.07 [−0.08, +0.23] |

Random circuits only:

| Gain | Device | Pairs | Predicted success (ESP) | Simulated fidelity | Added SWAPs |
|---|---:|---:|---:|---:|---:|
| Placement: scored by fidelity − greedy placement in use | Both | 300 | +0.0393 [+0.0311, +0.0487] | +0.0366 [+0.0284, +0.0457] | −0.37 [−0.74, +0.00] |
| Placement: scored by fidelity − greedy placement in use | `ibm_fez` | 150 | +0.0381 [+0.0297, +0.0471] | +0.0332 [+0.0243, +0.0423] | −0.23 [−0.64, +0.18] |
| Placement: scored by fidelity − greedy placement in use | `ibm_kingston` | 150 | +0.0405 [+0.0267, +0.0573] | +0.0400 [+0.0269, +0.0554] | −0.51 [−1.01, −0.01] |
| Placement: scored with − without error rates | Both | 300 | +0.0519 [+0.0421, +0.0636] | +0.0457 [+0.0372, +0.0554] | +0.43 [+0.16, +0.73] |
| Placement: scored with − without error rates | `ibm_fez` | 150 | +0.0720 [+0.0612, +0.0855] | +0.0620 [+0.0521, +0.0729] | +0.46 [+0.04, +0.89] |
| Placement: scored with − without error rates | `ibm_kingston` | 150 | +0.0317 [+0.0208, +0.0446] | +0.0295 [+0.0193, +0.0411] | +0.41 [+0.11, +0.73] |
| Routing: β = 10 − β = 0 | Both | 300 | +0.0016 [+0.0004, +0.0028] | +0.0013 [−0.0004, +0.0028] | +0.14 [+0.05, +0.24] |
| Routing: β = 10 − β = 0 | `ibm_fez` | 150 | +0.0010 [−0.0007, +0.0028] | +0.0015 [−0.0010, +0.0039] | +0.19 [+0.06, +0.33] |
| Routing: β = 10 − β = 0 | `ibm_kingston` | 150 | +0.0022 [+0.0009, +0.0037] | +0.0011 [−0.0006, +0.0027] | +0.09 [−0.01, +0.21] |

## 7. The ratio

| Device | Circuits | Routing gain, ESP | Placement ÷ routing, ESP | Routing gain, simulated fidelity | Placement ÷ routing, simulated fidelity |
|---|---:|---:|---:|---:|---:|
| Both | All | +0.0015 [+0.0006, +0.0025] | 23.7 [14.2, 62.7] | +0.0005 [−0.0011, +0.0019] | no number, routing gain not above 0; at least 18 |
| Both | QAOA | +0.0013 [−0.0001, +0.0028] | no number, routing gain not above 0; at least 10 | −0.0016 [−0.0047, +0.0014] | no number, routing gain not above 0; at least 24 |
| Both | Random | +0.0016 [+0.0004, +0.0028] | 24.3 [14.0, 91.3] | +0.0013 [−0.0004, +0.0028] | no number, routing gain not above 0; at least 13 |
| `ibm_fez` | All | +0.0011 [−0.0003, +0.0025] | no number, routing gain not above 0; at least 13 | +0.0005 [−0.0016, +0.0026] | no number, routing gain not above 0; at least 11 |
| `ibm_fez` | QAOA | +0.0015 [−0.0006, +0.0038] | no number, routing gain not above 0; at least 7 | −0.0019 [−0.0063, +0.0020] | no number, routing gain not above 0; at least 11 |
| `ibm_fez` | Random | +0.0010 [−0.0007, +0.0028] | no number, routing gain not above 0; at least 13 | +0.0015 [−0.0010, +0.0039] | no number, routing gain not above 0; at least 8 |
| `ibm_kingston` | All | +0.0019 [+0.0008, +0.0031] | 20.0 [12.0, 43.2] | +0.0004 [−0.0013, +0.0020] | no number, routing gain not above 0; at least 20 |
| `ibm_kingston` | QAOA | +0.0011 [−0.0003, +0.0028] | no number, routing gain not above 0; at least 11 | −0.0013 [−0.0052, +0.0024] | no number, routing gain not above 0; at least 17 |
| `ibm_kingston` | Random | +0.0022 [+0.0009, +0.0037] | 18.3 [10.4, 43.8] | +0.0011 [−0.0006, +0.0027] | no number, routing gain not above 0; at least 15 |

- **In ESP the placement gain is 23.7 [14.2, 62.7] times the routing gain** over both devices, and 20.0 [12.0, 43.2] times on `ibm_kingston`. On `ibm_fez` the routing gain cannot be told from 0,
  so there is no number, only a lower limit of 13.
- **In simulated fidelity no ratio exists,** because the routing gain cannot be told from 0. The placement gain is at least 18 times larger (lower end of the 95% interval).
- **Does the ratio grow on real calibrations?** On the synthetic device, with the same circuits, it is 13.8 [9.9, 21.3]. The value here is higher, but the intervals overlap. The data does not establish that it grows.
  What it does show is that both gains are much smaller here and that the order between them stays.

*Changed after the first look at the results:* the script gave no interval at all when a single resample had a routing gain of 0 or less. It now counts such a resample as an unlimited ratio, which leaves the lower limit valid. No other number changed.

## 8. The three layout conditions

Both devices together:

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

The pattern of the synthetic device repeats ([`INDEPENDENT_TEST_SET.md`](INDEPENDENT_TEST_SET.md), section 10):

- **From CANDOR's placement** CANDOR adds fewer SWAPs than SABRE. All of it comes from QAOA.
- **From SABRE's placement** the average difference cannot be told from 0. This is again an average of a lead on QAOA (−2.14 [−2.96, −1.47]) and a loss on random circuits
  (+0.70 [+0.33, +1.14]).
- **Each from its own placement** SABRE adds fewer SWAPs overall (+1.07 [+0.36, +1.76]), and CANDOR has the higher simulated fidelity (+0.0293 [+0.0179, +0.0407]), because SABRE's placement
  does not look at error rates. On random circuits alone the fidelity difference cannot be told from 0.

## 9. Why the synthetic gains are larger

| Device | Couplers | Median error | Mean error | 90th ÷ 10th percentile |
|---|---:|---:|---:|---:|
| synthetic device, calibration 4 | 76 | 0.99% | 2.13% | 4.9 |
| synthetic device, calibration 5 | 76 | 1.07% | 1.88% | 8.5 |
| `ibm_fez`, snapshot | 169 | 0.38% | 0.56% | 3.4 |
| `ibm_kingston`, snapshot | 169 | 0.18% | 0.43% | 5.1 |

| Device | Circuits | Mean ESP, frozen | Expected errors, greedy placement | Expected errors, scored placement | Removed by the placement | Removed by β = 10 |
|---|---:|---:|---:|---:|---:|---:|
| `ibm_fez` | All | 0.800 | 0.235 | 0.189 | 19.8% | 0.7% |
| `ibm_fez` | QAOA | 0.814 | 0.212 | 0.181 | 14.8% | 1.0% |
| `ibm_fez` | Random | 0.794 | 0.245 | 0.192 | 21.5% | 0.7% |
| `ibm_kingston` | All | 0.888 | 0.131 | 0.079 | 40.1% | 1.8% |
| `ibm_kingston` | QAOA | 0.898 | 0.110 | 0.075 | 32.0% | 1.2% |
| `ibm_kingston` | Random | 0.884 | 0.140 | 0.080 | 42.6% | 2.0% |
| synthetic device | All | 0.500 | 0.919 | 0.569 | 38.1% | 4.1% |
| synthetic device | QAOA | 0.533 | 0.703 | 0.553 | 21.4% | 2.1% |
| synthetic device | Random | 0.487 | 1.006 | 0.576 | 42.8% | 4.6% |

Expected errors are the mean of −ln(ESP) per circuit.

- **The size of the coupler errors is the main reason.** A routed circuit collects 0.92 expected errors on the synthetic device, 0.24 on `ibm_fez` and 0.13 on
  `ibm_kingston`. Where there is less to lose, there is less to gain.
- **It is not the only reason.** If it were, the placement would remove about the same share of the errors everywhere. It removes 38.1% on the synthetic device, 40.1% on `ibm_kingston`, and only 19.8% on `ibm_fez`.
  The couplers of `ibm_fez` also differ least from each other (last column of the first table), so a good choice matters less there. That fits, but two devices cannot prove it.

## 10. What carries over to the other documents

- **These are the headline numbers for error rates.** The synthetic values (+0.1050 for the placement and +0.0076 for the routing on the same circuits, +0.1444 and +0.0203 on the first test set) stay in the documents as a separate condition, with the words "synthetic
  calibration" next to them.
- The SWAP headline against SABRE is on the synthetic device, because that is where it was planned, and this table repeats it on real ones: −2.08 [−2.73, −1.44] from CANDOR's placement.
- The frozen router does **not** use the scored placement. The gain in section 6 is what the freeze leaves out, by the owner's decision (D-82).

## 11. The gain on current calibrations, day by day (added 27 December 2026)

The snapshots above are from February 2025 and April 2026. For the hardware plan, the calibrations of eight days were read from IBM and stored (`results/hardware_v3/calibration_history.json`). The 59 QAOA circuits of the hardware
list that belong to the independent test set were routed on each of them, from both placements. **Simulation.** The intervals are over circuits, on one calibration.

| Calibration | `ibm_fez`: gain in ESP | Circuits with a gain of 0.05 or more | `ibm_kingston`: gain in ESP | Circuits with a gain of 0.05 or more |
|---|---:|---:|---:|---:|
| 2026-12-20 | +0.0463 [+0.0216, +0.0763] | 10 of 59 | +0.0020 [+0.0005, +0.0033] | 0 of 59 |
| 2026-12-21 | +0.1080 [+0.0611, +0.1595] | 15 of 59 | +0.0071 [+0.0049, +0.0095] | 0 of 59 |
| 2026-12-22 | +0.1080 [+0.0611, +0.1595] (same coupler errors as the day before) | 15 of 59 | +0.0071 [+0.0049, +0.0095] (same coupler errors as the day before) | 0 of 59 |
| 2026-12-23 | +0.0397 [+0.0161, +0.0692] | 6 of 59 | +0.0053 [+0.0026, +0.0084] | 0 of 59 |
| 2026-12-24 | +0.0243 [+0.0173, +0.0317] | 9 of 59 | +0.0039 [+0.0026, +0.0054] | 0 of 59 |
| 2026-12-25 | +0.0095 [+0.0056, +0.0141] | 4 of 59 | +0.0059 [+0.0032, +0.0088] | 1 of 59 |
| 2026-12-26 | +0.0095 [+0.0056, +0.0141] (same coupler errors as the day before) | 4 of 59 | +0.0037 [+0.0020, +0.0058] | 0 of 59 |
| 2026-12-27 | +0.0245 [+0.0170, +0.0327] | 10 of 59 | +0.0045 [+0.0028, +0.0063] | 0 of 59 |

- **The gain is there on every day and on both devices,** but its size is not a constant. On `ibm_fez` it changes by a factor of ten within a week.
- **On `ibm_kingston` it is small now.** It is about +0.002 to +0.007, while the April snapshot gives +0.0308 [+0.0200, +0.0434] for QAOA circuits. **The headline of section 6 is therefore not a forecast for that device today.**
- **The likely reason:** the greedy placement always starts at the best-connected qubit with the lowest average error around it. On a given day that is the same qubit for every circuit, so all circuits land in the same place. It used 18 to 28 of the 156 qubits, and 4 to 6 of them in at least 80% of the circuits. If a bad coupler is near, every circuit pays for it and the scored placement gains
  much. Otherwise it gains little. **The circuits of one day are therefore not independent of each other,** and the intervals in the table do not cover that.

**On the latest calibration, with decoherence simulated as well:**

| Device, calibration of 27 December 2026 | Comparison | ESP | Simulated fidelity |
|---|---|---:|---:|
| `ibm_fez` | Scored minus greedy placement | +0.0245 [+0.0170, +0.0327] | +0.0293 [+0.0180, +0.0407] |
| `ibm_fez` | β = 10 minus β = 0 | +0.0012 [−0.0001, +0.0025] | −0.0024 [−0.0053, +0.0003] |
| `ibm_kingston` | Scored minus greedy placement | +0.0045 [+0.0028, +0.0063] | +0.0079 [+0.0025, +0.0136] |
| `ibm_kingston` | β = 10 minus β = 0 | −0.0003 [−0.0011, +0.0005] | −0.0041 [−0.0071, −0.0012] |

- **The order holds on both devices:** the placement gains, the routing does not. On `ibm_kingston`, β = 10 even loses simulated fidelity on these circuits. It adds SWAPs, and SWAPs take time.

Data: `results/hardware_v3/power_daily.csv` and `power_circuits.csv`. Script: `scripts/hw3_power.py`.
