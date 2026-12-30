"""Where on ibm_fez do the two placements put the 18 circuits of job 1, on every two-qubit calibration of the last weeks?

Greedy placement breaks the tie between equally connected qubits by the mean two-qubit error around them, so its place can change with the calibration.
Placement only: nothing is routed or sent. The account is read for the stored calibrations. Writes results/hardware_v3/regions.csv.
"""
from __future__ import annotations

import csv, datetime, json, os, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import networkx as nx  # noqa: E402

from candor.circuit import DependencyDAG, prepare_circuit  # noqa: E402
from candor.hardware import Hardware  # noqa: E402
from hw3_circuits import builders  # noqa: E402
from hw3_run import DIR, PLACEMENTS, usable_part  # noqa: E402
from hw3_standing import DEVICE, IST, read, write  # noqa: E402


def main(backend, days=20):
    with open(f"{DIR}/jobs.jsonl", encoding="utf-8") as f:
        job = next(r for r in map(json.loads, f) if r["day"] == 1)
    build = builders()
    names = list(dict.fromkeys(p["circuit"] for p in job["pubs"]))
    dags = {c: DependencyDAG(prepare_circuit(build[c]())) for c in names}
    executed = {k: {q for p in job["pubs"] if p["placement"] == k for q in p["l2p_initial"]} for k in PLACEMENTS}
    now = datetime.datetime.now(IST)
    with ThreadPoolExecutor(4) as pool:
        records = [read(p) for p in pool.map(lambda i: backend.properties(datetime=now - datetime.timedelta(hours=6 * i)), range(4 * days, -1, -1)) if p is not None]
    rows, last = [], None
    for errors, dates, readout in records:
        if last is not None and sum(errors[k] != last.get(k) for k in errors) < 100:
            continue
        last = errors
        graph = nx.Graph()
        graph.add_nodes_from(range(len(readout)))
        graph.add_edges_from((*pair, dict(error=e)) for pair, e in errors.items())
        hw, _ = usable_part(Hardware(DEVICE, graph, synthetic_noise=False))
        row = dict(measured=sorted(dates.values())[len(dates) // 2].astimezone(IST).isoformat(timespec="minutes"))
        for name, place in PLACEMENTS.items():
            layouts = [[hw.origin[p] for p in place(dags[c], hw)] for c in names]
            used = Counter(q for layout in layouts for q in layout)
            row.update({f"{name}_qubits": len(used), f"{name}_of_these_used_in_job_1": len(set(used) & executed[name]), f"{name}_in_all_circuits": sum(v == len(names) for v in used.values()), f"{name}_most_used": " ".join(str(q) for q, _ in used.most_common(3))})
        rows.append(row)
        print(row)
    path, known = f"{DIR}/regions.csv", {}
    if os.path.exists(path):                                    # IBM is asked for the last weeks only, so rows from before are kept
        with open(path, encoding="utf-8") as f:
            new = [datetime.datetime.fromisoformat(r["measured"]) for r in rows]
            known = {r["measured"]: r for r in csv.DictReader(f) if all(abs(datetime.datetime.fromisoformat(r["measured"]) - t).total_seconds() > 3600 for t in new)}      # the same update can be dated a minute apart
    write(path, [r for _, r in sorted({**{r["measured"]: r for r in rows}, **known}.items())])
    print({k: len(v) for k, v in executed.items()}, "qubits held logical qubits at the start in job 1")


if __name__ == "__main__":
    from qiskit_ibm_runtime import QiskitRuntimeService
    main(QiskitRuntimeService().backend(DEVICE))                # the ONLY credential path
