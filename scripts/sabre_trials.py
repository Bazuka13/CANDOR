"""Does CANDOR's lead survive when SABRE runs with Qiskit's default of 20 trials? Plan: docs/DECOMPOSED_RZZ.md, section 14, committed before the run. SIMULATION.

    python scripts/sabre_trials.py calibrations      reads today's calibration of ibm_fez and those that jobs A, B and C ran on (needs the account, sends nothing)
    python scripts/sabre_trials.py run [workers]     routes and simulates, writes results/sabre_trials/{swaps,predicted}.csv
    python scripts/sabre_trials.py analyse           writes results/sabre_trials/summary.json

Block detection on, both routers from one placement, heuristic `decay`, seed 42, as in experiment 2. Only SABRE's number of trials changes.
  swaps.csv       decomposed test set on its two synthetic calibrations: SWAPs and ESP. CANDOR's rows are those on record
  predicted.csv   Hellinger fidelity under the noise model of docs/HARDWARE_PREREG_V4.md, section 3, on today's calibration of ibm_fez
                    test set:  the QAOA and random circuits of the decomposed test set, from the greedy placement of today
                    jobs:      the 54 circuits of experiment 2 in the placement they ran in. CANDOR's circuit is the one that was executed, rebuilt from the calibration of that job
"""
from __future__ import annotations

import csv, datetime, json, os, sys, warnings
from functools import lru_cache
from multiprocessing import Pool
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import networkx as nx  # noqa: E402
import numpy as np  # noqa: E402

DIR, DEVICE, TRIALS, JOBS = "results/sabre_trials", "ibm_fez", (5, 20, 100), "ABC"
CALIBRATIONS, SWAPS, PREDICTED, OUT = f"{DIR}/calibrations.json", f"{DIR}/swaps.csv", f"{DIR}/predicted.csv", f"{DIR}/summary.json"


def sent():
    with open("results/hardware_v4/jobs.jsonl", encoding="utf-8") as f:
        return [r for r in map(json.loads, f) if r["job"] in JOBS and r["sabre"]["trials"] == 5]


def calibrations():
    from qiskit_ibm_runtime import QiskitRuntimeService
    from hw3_devices import describe
    from hw3_standing import read
    backend, out = QiskitRuntimeService().backend(DEVICE), {}   # the ONLY credential path
    out["today"] = describe(backend)
    for r in sent():
        errors, _, readout = read(backend.properties(datetime=datetime.datetime.fromisoformat(r["submitted_utc"])))
        out[r["job"]] = dict(coupler_errors={"-".join(map(str, k)): v for k, v in errors.items()}, readout_errors=readout)
    os.makedirs(DIR, exist_ok=True)
    with open(CALIBRATIONS, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(out["today"]["calibration"], {k: len(v["coupler_errors"]) for k, v in out.items()})


@lru_cache(maxsize=None)
def stored(which):
    from candor.hardware import Hardware
    from hw3_run import usable_part
    with open(CALIBRATIONS, encoding="utf-8") as f:
        d = json.load(f)[which]
    graph = nx.Graph()
    graph.add_nodes_from(range(len(d["readout_errors"])))
    graph.add_edges_from((*map(int, c.split("-")), dict(error=e)) for c, e in d["coupler_errors"].items())
    hw, _ = usable_part(Hardware(DEVICE, graph, synthetic_noise=False))
    return hw, d


def swap_job(task):
    """SABRE at every trial count on one decomposed circuit and one synthetic calibration, from the placement on record."""
    warnings.filterwarnings("ignore")
    from candor.circuit import prepare_circuit
    from scripts import decomposed_rzz as rzz, run_fairness as fair
    from scripts.week3_common import device
    index, cal = task
    entry = rzz.decomposed.decomposed_set()[index]
    hw, circuit, expected = device(cal), prepare_circuit(entry["build"]()), fair.reference("decomposed", index)
    layout = fair.place("G", circuit, hw)
    out = []
    for trials in TRIALS:
        row = fair.baseline_row("sabre", circuit, hw, layout, trials, expected)
        out.append(dict(circuit=entry["name"], family=entry["family"], calibration=cal, trials=trials, swaps=row["swaps"], esp=row["esp"], physical_check=row["physical_check"], unitary_check=row["unitary_check"], layout=",".join(map(str, layout))))
    return out


def predicted_job(task):
    """CANDOR and SABRE at every trial count under the noise model, on today's calibration."""
    warnings.filterwarnings("ignore")
    from candor.circuit import DependencyDAG, prepare_circuit
    from candor.pipeline import FROZEN_V0_2, build_routed_circuit, route
    from candor.placement import greedy_placement
    from candor.verify import circuit_operator
    from hw3_run import METHOD
    from hw4_circuits import builders
    from hw4_routes import predictions
    from scripts import decomposed_rzz as rzz, run_fairness as fair
    group, name, family = task
    hw, d = stored("today")
    if group == "test set":
        circuit = prepare_circuit(next(e for e in rzz.decomposed.decomposed_set() if e["name"] == name)["build"]())
        layout, res_hw = greedy_placement(DependencyDAG(circuit), hw), hw
    else:
        circuit, res_hw = prepare_circuit(builders()[name]()), stored(group)[0]
        pubs = {p["router"]: p for r in sent() for p in r["pubs"] if p["circuit"] == name}
        if res_hw.origin != hw.origin:
            raise SystemExit("today's usable qubits differ from those of the job")
        layout = [hw.origin.index(q) for q in pubs["candor"]["l2p_initial"]]
    expected, found = circuit_operator(circuit), {}
    res, info = route(circuit, res_hw, method=METHOD, initial_layout=layout, **FROZEN_V0_2)
    found["candor"] = res, build_routed_circuit(res, info)
    for trials in TRIALS:
        res, info = fair.baseline("sabre", circuit, hw, layout, trials)
        found[f"sabre {trials}"] = res, info["routed_qc"]
    for key, (res, routed) in found.items():
        if tuple(res.l2p_init) != tuple(layout):
            raise SystemExit(f"{key} did not keep the placement")
        fair.check(circuit, routed, hw, res, key.split()[0], expected)
    if group != "test set":                                     # the rebuilt routes are the ones that ran
        for key, router in (("candor", "candor"), ("sabre 5", "sabre")):
            res, p = found[key][0], pubs[router]
            if (res.swaps, [hw.origin[q] for q in res.l2p_final]) != (p["swaps"], p["l2p_final"]):
                raise SystemExit(f"{name}, {key}: not the route that was executed")
    scores = predictions(circuit, found, hw, (d["gate_seconds"], d["median_t1"], d["median_t2"]), [d["readout_errors"][q] for q in hw.origin])
    return [dict(group=group, circuit=name, family=family, n_qubits=circuit.num_qubits, router=k.split()[0], trials=k.split()[1] if " " in k else "", swaps=v["swaps"], esp=v["esp"], hellinger=v["hellinger"], linear=v["linear"], finished=v["finished"]) for k, v in scores.items()]


def tasks():
    from scripts import decomposed_rzz as rzz
    held = [(i, e["name"], e["family"]) for i, e in enumerate(rzz.decomposed.decomposed_set()) if e["family"] in ("qaoa", "random")]
    return [(i, cal) for cal in rzz.decomposed.CALIBRATION_SEEDS for i, _, _ in held], [(r["job"], p["circuit"], p["family"]) for r in sent() for p in r["pubs"][::2]] + [("test set", n, f) for _, n, f in held]


def run(workers=8):
    from scripts.run_fairness import committed
    from scripts.week3_common import write_csv
    for path in ("docs/DECOMPOSED_RZZ.md", "scripts/sabre_trials.py", CALIBRATIONS, "candor"):
        if not committed(path):
            raise SystemExit(f"REFUSED: {path} is not committed")
    with Pool(workers, maxtasksperchild=25) as pool:
        for job, todo, path in zip((swap_job, predicted_job), tasks(), (SWAPS, PREDICTED)):
            rows = []
            for i, part in enumerate(pool.imap(job, todo, chunksize=1), 1):
                rows += part
                if i % 50 == 0:
                    print(path, i, "of", len(todo), flush=True)
            write_csv(path, rows)


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def t_or_bootstrap(values):
    from hw3_analyse import family_interval
    found = family_interval([dict(measured_difference=v, circuit=str(i), distinct_problem=str(i), shot_noise_se=0.0) for i, v in enumerate(values)])
    return dict(circuits=len(values), mean=found["mean"], low=found["low"], high=found["high"], above=int(sum(v > 0 for v in values)), below=int(sum(v < 0 for v in values)))


def analyse():
    from scripts import decomposed_rzz as rzz
    from scripts.analyse_fairness import interval
    out = dict(source="SIMULATION", comparison="CANDOR minus SABRE from the same placement, decomposed RZZ, block detection on", swaps={}, predicted={})
    ours = {(r["circuit"], int(r["calibration"])): r for r in rzz.read(rzz.MERGED) if r["placement"] == "D" and r["trivial"] != "True"}
    record = {(r["circuit"], int(r["calibration"])): r for r in rzz.read(rzz.ROUTES) if r["placement"] == "D" and r["router"] == rzz.SABRE}
    theirs = {}
    for r in read_rows(SWAPS):
        key = r["circuit"], int(r["calibration"])
        if (r["physical_check"], r["unitary_check"]) != ("passed", "passed") or key in ours and r["layout"] != ours[key]["layout"]:
            raise SystemExit(f"{key}: unchecked route or another placement")
        if r["trials"] == "5" and (r["swaps"], r["layout"]) != (record[key]["swaps"], record[key]["layout"]):
            raise SystemExit(f"{key}: SABRE at 5 trials does not repeat the route on record")
        theirs.setdefault(int(r["trials"]), {})[key] = r
    families = {"QAOA": ("qaoa",), "random": ("random",), "QAOA and random": ("qaoa", "random")}
    for label, wanted in families.items():
        keys = [k for k in sorted(ours) if ours[k]["family"] in wanted]
        out["swaps"][label] = {str(t): {m: dict(zip(("mean", "low", "high"), interval([(k, float(ours[k][m]) - float(theirs[t][k][m])) for k in keys], {k: k[0] for k in keys})), pairs=len(keys)) for m in ("swaps", "esp")} for t in TRIALS}
    table = {}
    for r in read_rows(PREDICTED):
        table.setdefault((r["group"], r["family"], r["circuit"]), {})[r["router"] + r["trials"]] = r
    groups = {f"test set, {label}": [v for (g, f, _), v in table.items() if g == "test set" and f in wanted] for label, wanted in families.items()}
    groups["the 54 circuits of experiment 2"] = [v for (g, _, _), v in table.items() if g != "test set"]
    for label, rows in groups.items():
        out["predicted"][label] = {str(t): {m: t_or_bootstrap([float(v["candor"][m]) - float(v[f"sabre{t}"][m]) for v in rows]) for m in ("hellinger", "swaps", "linear")} for t in TRIALS}
    decide = [out["predicted"][g]["20"]["hellinger"] for g in ("test set, QAOA", "the 54 circuits of experiment 2")]
    out["decision"] = dict(rule="both intervals of the predicted Hellinger difference at 20 trials entirely above 0", repeat_on_hardware=all(d["low"] > 0 for d in decide))
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    for part in ("swaps", "predicted"):
        for label, by in out[part].items():
            for t, metrics in by.items():
                print(f"{part:9s} {label:34s} trials {t:>3s}  " + "  ".join(f"{m} {v['mean']:+.4f} [{v['low']:+.4f}, {v['high']:+.4f}]" for m, v in metrics.items()))
    print(out["decision"])


if __name__ == "__main__":
    {"calibrations": calibrations, "analyse": analyse}.get(sys.argv[1], lambda: run(*map(int, sys.argv[2:])))()
