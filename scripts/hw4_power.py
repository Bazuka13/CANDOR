"""Can the hardware tell CANDOR's routes from SABRE's? The calculation behind docs/HARDWARE_PREREG_V4.md, section 3. Simulation; reads the account for the calibration only.

    python scripts/hw4_power.py --calibration    stores today's calibration of ibm_fez in results/hardware_v4/calibration.json
    python scripts/hw4_power.py [workers]        routes and simulates the circuits, writes results/hardware_v4/power_circuits.csv
    python scripts/hw4_power.py --noisier        the prediction if the device is as noisy as at greedy's place in job 1, to power_noisier.csv
    python scripts/hw4_power.py --analyse        writes results/hardware_v4/power.json

THE MODEL. Both routes run as they are, three two-qubit gates to a SWAP. Every two-qubit gate is followed by a depolarizing channel with the reported error of its coupler. Every qubit
relaxes with the median T1 and T2 of the chip for the duration of the circuit, and every measured bit flips with the readout error of its qubit. One-qubit gates are free of errors, and there is no crosstalk.
"""
from __future__ import annotations

import csv, json, math, os, sys, warnings
from multiprocessing import Pool
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import networkx as nx  # noqa: E402
import numpy as np  # noqa: E402

DIR, DEVICE, SHOTS, SEED, MAIN = "results/hardware_v4", "ibm_fez", 4000, 20261230, 90
CALIBRATION, ROWS, OUT = f"{DIR}/calibration.json", f"{DIR}/power_circuits.csv", f"{DIR}/power.json"
NOISIER = f"{DIR}/power_noisier.csv"


def store_calibration():
    from qiskit_ibm_runtime import QiskitRuntimeService
    from hw3_devices import describe
    backend = QiskitRuntimeService().backend(DEVICE)            # the ONLY credential path
    with open(CALIBRATION, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(device=DEVICE, **describe(backend)), f, indent=1)
        f.write("\n")


def stored_device():
    from candor.hardware import Hardware
    from hw3_run import usable_part
    with open(CALIBRATION, encoding="utf-8") as f:
        d = json.load(f)
    graph = nx.Graph()
    graph.add_nodes_from(range(len(d["readout_errors"])))
    graph.add_edges_from((*map(int, c.split("-")), dict(error=e)) for c, e in d["coupler_errors"].items())
    hw, _ = usable_part(Hardware(DEVICE, graph, synthetic_noise=False))
    return hw, (d["gate_seconds"], d["median_t1"], d["median_t2"]), [d["readout_errors"][q] for q in hw.origin]


def work():
    with open(f"{DIR}/circuits.json", encoding="utf-8") as f:
        plan = json.load(f)
    return [("main", e) for e in plan["main"][:MAIN]] + [("unselected", e) for e in plan["unselected"]]


def one(index):
    warnings.filterwarnings("ignore")
    from hw4_circuits import builders
    from hw4_routes import predictions, routes
    arm, entry = work()[index]
    circuit, (hw, times, readout) = builders()[entry["circuit"]](), stored_device()
    found = routes(circuit, hw)
    scores = predictions(circuit, found, hw, times, readout, SHOTS, np.random.default_rng([SEED, index]))
    return dict(arm=arm, circuit=entry["circuit"], family=entry["family"], n_qubits=entry["n_qubits"], **{f"{k}_{name}": v for name, s in scores.items() for k, v in s.items()})


def noisier(index):
    """The same circuit, with every source of noise as much stronger as the greedy versions of job 1 showed."""
    warnings.filterwarnings("ignore")
    from hw4_circuits import NOISE_FACTOR, builders
    from hw4_routes import predictions, routes
    arm, entry = work()[index]
    circuit, (hw, times, readout) = builders()[entry["circuit"]](), stored_device()
    scores = predictions(circuit, routes(circuit, hw), hw, times, readout, factor=NOISE_FACTOR)
    return dict(arm=arm, circuit=entry["circuit"], family=entry["family"], noise_factor=NOISE_FACTOR, **{f"{k}_{name}": s[k] for name, s in scores.items() for k in ("swaps", "hellinger", "linear")})


def mean_interval(v):
    from scipy import stats
    v = np.asarray(v, float)
    half = stats.t.ppf(0.975, len(v) - 1) * v.std(ddof=1) / math.sqrt(len(v))
    return [round(float(x), 6) for x in (v.mean(), v.mean() - half, v.mean() + half)]


def analyse():
    from hw3_power import detectable, needed, power
    from scipy import stats
    with open(ROWS, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with open("results/hardware_v3/power.json", encoding="utf-8") as f:
        scatter = json.load(f)["job_to_job_sd"]
    seconds = 41 / 36                                           # job 1 of experiment 1: 41 seconds for 36 circuits at 4,000 shots
    of = lambda r, k: float(r[f"{k}_candor"]) - float(r[f"{k}_sabre"])
    def smallest_needed(mean, one_, goal):
        n = 2
        while power(mean, one_, n) < goal:
            n += 1
            if n > 5000:
                return None
        return n
    out = dict(source="SIMULATION with the calibration of ibm_fez in calibration.json; scatter from HARDWARE counts of 2026-12-18 to 21", shots=SHOTS, seconds_per_circuit=round(seconds, 3), groups={})
    groups = {"main list, no selection": [r for r in rows if r["arm"] == "main"], "unselected, 12 circuits": [r for r in rows if r["arm"] == "unselected"], "unselected, QAOA": [r for r in rows if r["arm"] == "unselected" and r["family"] == "qaoa"], "unselected, random": [r for r in rows if r["arm"] == "unselected" and r["family"] == "random"]}
    for label, mine in groups.items():
        entry = out["groups"][label] = dict(circuits=len(mine), swaps=mean_interval([of(r, "swaps") for r in mine]), esp=mean_interval([of(r, "esp") for r in mine]), candor_finished=sum(r["finished_candor"] == "True" for r in mine))
        for metric in ("hellinger", "linear"):
            effect = np.array([of(r, metric) for r in mine])
            shot = float(np.mean([float(r[f"{metric}_se_candor"]) ** 2 + float(r[f"{metric}_se_sabre"]) ** 2 for r in mine]))
            fit = stats.linregress([of(r, "swaps") for r in mine], effect)
            entry[metric] = dict(predicted=mean_interval(effect), spread_between_circuits=round(float(effect.std(ddof=1)), 6), shot_noise_of_one_difference=round(math.sqrt(shot), 6), circuits_above_zero=int((effect > 0).sum()),
                                 per_swap=round(float(fit.slope), 6), at_equal_swaps=round(float(fit.intercept), 6), designs={})
            for name, key in (("scatter as before", "used"), ("worst case", "with_the_collapsed_circuit")):
                one_ = float(effect.var(ddof=1)) + shot + scatter[metric][key] ** 2
                for share in (1.0, 0.5):
                    mean = float(effect.mean()) * share
                    n80, n90 = (smallest_needed(mean, one_, g) for g in (0.8, 0.9))
                    entry[metric]["designs"][f"{name}, {share:.0%} of the prediction"] = dict(mean=round(mean, 6), circuits_for_80=n80, circuits_for_90=n90, qpu_seconds_for_90=None if n90 is None else round(2 * n90 * seconds), **{f"power_{n}": round(power(mean, one_, n), 3) for n in (12, 18, 36, 54)}, **{f"detectable_{n}": round(detectable(one_, n), 6) for n in (12, 18, 36, 54)})
    if os.path.exists(NOISIER):
        with open(NOISIER, newline="", encoding="utf-8") as f:
            again = list(csv.DictReader(f))
        out["if_the_device_is_noisier"] = dict(noise_factor=float(again[0]["noise_factor"]), groups={arm: {m: mean_interval([of(r, m) for r in again if r["arm"] == arm]) for m in ("hellinger", "linear")} for arm in ("main", "unselected")})
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    if sys.argv[1:] == ["--calibration"]:
        store_calibration()
    elif sys.argv[1:] == ["--analyse"]:
        analyse()
    else:
        from scripts.week3_common import write_csv
        other = sys.argv[1:] == ["--noisier"]
        with Pool(int(sys.argv[1]) if sys.argv[1:] and not other else 5) as pool:
            found = []
            for i, row in enumerate(pool.imap(noisier if other else one, range(len(work()))), 1):
                found.append(row)
                if i % 10 == 0:
                    print(i, "of", len(work()), flush=True)
        write_csv(NOISIER if other else ROWS, found)
