"""Why did the scored placement win in job 1? Four diagnostics, all made AFTER the result was known. Exploratory: none of them is the pre-registered analysis.

  1  What the prediction already contains (from the records: predicted for the routed circuits, SWAPs included).
  2  Circuit length or place on the chip: the measured difference against the difference in SWAPs.
  3  Where the qubits and couplers of both arms stand on the chip, by the errors reported at job 1. 0 is the best, 50 is the middle.
  4  Which arm fell further below its own prediction.

Reads the account for the calibration of job 1, sends nothing. Writes results/hardware_v3/job_1_diagnostics.json. Usage: python scripts/hw3_diagnostics.py
"""
from __future__ import annotations

import csv, json, math, os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

from hw3_standing import DEVICE, DIR, JOB_1, UNUSABLE, percentile, read, standing, used_by  # noqa: E402

ARMS, OUT = ("scored", "greedy"), f"{DIR}/job_1_diagnostics.json"
r4 = lambda *v: [round(float(x), 4) for x in v]


def mean_interval(v):
    v = np.asarray(v, float)
    half = stats.t.ppf(0.975, len(v) - 1) * v.std(ddof=1) / math.sqrt(len(v))
    return r4(v.mean(), v.mean() - half, v.mean() + half)


def line(x, y):
    fit, t = stats.linregress(x, y), stats.t.ppf(0.975, len(x) - 2)
    rank = stats.spearmanr(x, y)
    return dict(pearson=round(float(fit.rvalue), 3), pearson_p=round(float(fit.pvalue), 3), spearman=round(float(rank.statistic), 3), spearman_p=round(float(rank.pvalue), 3),
                slope=[round(float(v), 5) for v in (fit.slope, fit.slope - t * fit.stderr, fit.slope + t * fit.stderr)], intercept=r4(fit.intercept, fit.intercept - t * fit.intercept_stderr, fit.intercept + t * fit.intercept_stderr))


def main(backend):
    with open(f"{DIR}/interim_after_job_1/pairs.csv", newline="", encoding="utf-8") as f:
        pairs = list(csv.DictReader(f))
    with open(f"{DIR}/interim_after_job_1/pubs.csv", newline="", encoding="utf-8") as f:
        measured = {(r["circuit"], r["placement"]): r for r in csv.DictReader(f)}
    with open(f"{DIR}/jobs.jsonl", encoding="utf-8") as f:
        planned = {(p["circuit"], p["placement"]): p for p in next(r for r in map(json.loads, f) if r["day"] == 1)["pubs"]}
    col = lambda k: np.array([float(p[k]) for p in pairs])
    gain, swaps, predicted = col("measured_difference"), col("swaps_scored") - col("swaps_greedy"), col("predicted_hellinger_difference")
    out = dict(source="HARDWARE job 1 of series 3, analysed after its result was known", circuits=len(pairs))

    every = lambda key: np.array([[planned[p["circuit"], a][key] for a in ARMS] for p in pairs], float)
    out["1 prediction"] = dict(computed_on="the final routed circuits with their SWAPs: hw3_run.py build_pair, noisy_output(build_routed_circuit(...))", mean=mean_interval(predicted), measured=mean_interval(gain),
                               measured_over_predicted=round(float(gain.mean() / predicted.mean()), 2), predicted_against_swaps=line(swaps, predicted))

    fit = stats.linregress(swaps, gain)
    out["2 length or place"] = dict(mean_swap_difference=round(float(swaps.mean()), 2), against_swaps=line(swaps, gain), explained_by_swaps=round(float(fit.slope * swaps.mean()), 4), share_explained_by_swaps=round(float(fit.slope * swaps.mean() / gain.mean()), 3),
                                    subsets={name: dict(circuits=int(m.sum()), gain=mean_interval(gain[m]), all_above_zero=bool((gain[m] > 0).all())) for name, m in
                                             (("same number of SWAPs", swaps == 0), ("at most 1 SWAP apart", abs(swaps) <= 1), ("at most 2 SWAPs apart", abs(swaps) <= 2), ("scored has as many SWAPs or more", swaps >= 0))})

    errors, _, readout = read(backend.properties(datetime=JOB_1))
    usable = {k: v for k, v in errors.items() if v < UNUSABLE}
    out["3 place on the chip"] = dict(chip_median_two_qubit_error=round(float(np.median(list(usable.values()))), 5), chip_median_readout_error=round(float(np.median(readout)), 5))
    for arm in ARMS:
        gates = used_by(arm)
        weighted, plain, qubits, _ = standing(errors, gates)
        reads = {}
        for (c, a), p in planned.items():
            if a == arm:
                for q in p["measured_qubits"]:
                    reads[q] = reads.get(q, 0) + 1
        touched = {q for pair in gates for q in pair}
        total = sum(gates.values())
        out["3 place on the chip"][arm] = dict(couplers=len(gates), qubits=len(touched), two_qubit_gates=total,
            coupler_percentile_by_gates=round(weighted, 1), coupler_percentile_plain=round(plain, 1), qubit_percentile_two_qubit_error=round(qubits, 1),
            mean_error_per_gate_run=round(sum(errors[k] * n for k, n in gates.items()) / total, 5), worst_coupler_error=round(max(errors[k] for k in gates), 5),
            readout_percentile_of_the_qubits=round(float(np.mean([percentile(readout[q], readout) for q in touched])), 1), readout_percentile_by_measurements=round(sum(percentile(readout[q], readout) * n for q, n in reads.items()) / sum(reads.values()), 1), mean_readout_error_by_measurements=round(sum(readout[q] * n for q, n in reads.items()) / sum(reads.values()), 5))

    out["4 below its own prediction"] = {}
    for i, arm in enumerate(ARMS):
        m = np.array([float(measured[p["circuit"], arm]["measured_fidelity"]) for p in pairs])
        linear = np.array([float(measured[p["circuit"], arm]["linear_fidelity"]) for p in pairs])
        esp, hell, lin = (every(k)[:, i] for k in ("predicted_esp", "predicted_hellinger", "predicted_linear"))
        rank = stats.spearmanr(esp, m)
        out["4 below its own prediction"][arm] = dict(predicted_esp=round(float(esp.mean()), 4), measured_hellinger=round(float(m.mean()), 4), hellinger_minus_esp=mean_interval(m - esp), rank_correlation_esp_hellinger=[round(float(rank.statistic), 3), round(float(rank.pvalue), 3)],
            predicted_hellinger=round(float(hell.mean()), 4), hellinger_minus_predicted_hellinger=mean_interval(m - hell), predicted_linear=round(float(lin.mean()), 4), measured_linear=round(float(linear.mean()), 4), linear_minus_predicted=mean_interval(linear - lin), linear_minus_esp=mean_interval(linear - esp), signal_kept=round(float(linear.sum() / lin.sum()), 3))
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    from qiskit_ibm_runtime import QiskitRuntimeService
    main(QiskitRuntimeService().backend(DEVICE))                # the ONLY credential path
