"""The same circuits in the same place on two days: did the place get worse, and did the calibration show it? Exploratory, written on 31 December 2026 after the results were known. HARDWARE.

Jobs A, B and C of experiment 2 ran on 30 December and again on 31 December. CANDOR's circuits were sent again unchanged, so nothing but the device differs.

1. Noise factor of these circuits in each job, ln(mean measured linear score) / ln(mean predicted one). 1 if the model is right. 95% bootstrap over circuits.
2. Signal by qubit for the place of job A: of all pairs of bits that end on a qubit, how much of the ideal correlation is left (least squares through 0; 1 is perfect, 0 is lost).
3. What IBM reported for the worst qubit when the jobs were sent.

    python scripts/hw4_place.py --calibration   # read the account once and store what was reported; sends nothing
    python scripts/hw4_place.py                 # the analysis, from files only. Writes results/hardware_v4/trials_20/place.json
"""
from __future__ import annotations

import csv, datetime, json, os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import numpy as np  # noqa: E402

from hw3_circuits import builders, ideal_distribution  # noqa: E402
from hw3_run import DEVICE, records  # noqa: E402

RUNS = {"job 1 of experiment 1, 29 Dec": "results/hardware_v3", "30 Dec": "results/hardware_v4", "31 Dec": "results/hardware_v4/trials_20"}
OUT, REPORTED, SEED, RESAMPLES, ENOUGH = "results/hardware_v4/trials_20/place.json", "results/hardware_v4/trials_20/place_calibration.json", 20261231, 4000, 50


def job_of(run, label):
    return next(r for r in records(RUNS[run]) if r.get("job", r.get("day")) == label)


def factor(rows):
    return float(np.log(np.mean([m for m, _ in rows])) / np.log(np.mean([p for _, p in rows])))


def noise(run, label):
    """CANDOR's circuits only: they are the same in both runs."""
    with open(f"{RUNS[run]}/pairs.csv", encoding="utf-8") as f:
        scores = {r["circuit"]: r for r in csv.DictReader(f)}
    pubs = sorted((p for p in job_of(run, label)["pubs"] if p["router"] == "candor"), key=lambda p: p["circuit"])
    rows = np.array([(float(scores[p["circuit"]]["linear_candor"]), p["predicted_linear"]) for p in pubs])
    picks = np.random.default_rng(SEED).integers(0, len(rows), (RESAMPLES, len(rows)))
    low, high = np.percentile([factor(rows[i]) for i in picks], (2.5, 97.5))
    return dict(circuits=len(rows), measured_linear=float(rows[:, 0].mean()), predicted_linear=float(rows[:, 1].mean()), hellinger=float(np.mean([float(scores[p["circuit"]]["hellinger_candor"]) for p in pubs])), factor=factor(rows), low=float(low), high=float(high)), [p["instructions_sha256_16"] for p in pubs]


def correlations(outcomes):
    """Mean of (+1 or -1 for bit i) times (the same for bit k), for all pairs. Bit 0 is the rightmost character."""
    signs, weight = np.array([[1 - 2 * int(b) for b in key[::-1]] for key in outcomes], float), np.array(list(outcomes.values()), float)
    return (signs * (weight / weight.sum())[:, None]).T @ signs


def by_qubit(run, label, arm):
    job, build, found = job_of(run, label), builders(), {}
    with open(f"{RUNS[run]}/{job['job_id']}_counts.json", encoding="utf-8") as f:
        counts = json.load(f)["counts"]
    for p, c in zip(job["pubs"], counts):
        if p.get("router", p.get("placement")) in arm:
            ideal, seen = correlations(ideal_distribution(build[p["circuit"]]())), correlations(c)
            for i, q in enumerate(p["measured_qubits"]):
                found.setdefault(q, []).extend((ideal[i, k], seen[i, k]) for k in range(len(ideal)) if k != i)
    return {str(q): dict(pairs_of_bits=len(v), signal_kept=float(sum(a * b for a, b in v) / sum(a * a for a, _ in v))) for q, v in sorted(found.items()) if len(v) >= ENOUGH}


def store_calibration():
    from qiskit_ibm_runtime import QiskitRuntimeService
    backend, out = QiskitRuntimeService().backend(DEVICE), {}   # the ONLY credential path
    for run, label in (("job 1 of experiment 1, 29 Dec", 1), ("30 Dec", "A"), ("31 Dec", "A")):
        p = backend.properties(datetime=datetime.datetime.fromisoformat(job_of(run, label)["submitted_utc"]))
        out[run] = dict(record=p.last_update_date.isoformat(), qubits={str(q): dict(t1_us=round(p.t1(q) * 1e6, 1), t2_us=round(p.t2(q) * 1e6, 1), readout_error=float(p.readout_error(q))) for q in (0, 1, 2)}, couplers={f"{a}-{b}": float(p.gate_error("cz", [a, b])) for a, b in ((0, 1), (1, 2), (2, 3))})
    with open(REPORTED, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")


def main():
    out = dict(source="HARDWARE", exploratory=True, noise={})
    for label in "ABC":
        (first, a), (again, b) = noise("30 Dec", label), noise("31 Dec", label)
        if a != b:
            raise SystemExit(f"job {label}: CANDOR's circuits are not the same in both runs")
        out["noise"][label] = {"30 Dec": first, "31 Dec": again}
    both = ("candor", "sabre")
    out["signal_by_qubit"] = {"job 1 of experiment 1, 29 Dec": by_qubit("job 1 of experiment 1, 29 Dec", 1, ("greedy",)), "job A, 30 Dec": by_qubit("30 Dec", "A", both), "job A, 31 Dec": by_qubit("31 Dec", "A", both)}
    with open(REPORTED, encoding="utf-8") as f:
        out["reported"] = json.load(f)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    for label, runs in out["noise"].items():
        for run, v in runs.items():
            print(label, run, {k: round(x, 3) for k, x in v.items()})
    for run, v in out["signal_by_qubit"].items():
        print(run, {q: round(x["signal_kept"], 2) for q, x in v.items()})


if __name__ == "__main__":
    store_calibration() if "--calibration" in sys.argv else main()
