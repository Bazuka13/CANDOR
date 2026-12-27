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
