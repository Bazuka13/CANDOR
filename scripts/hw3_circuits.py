"""Write the candidate circuits of the third hardware series (docs/HARDWARE_PREREG_V3.md, section 13).

The order and the seeds are fixed here and committed. Nothing is routed, no simulated result is
read and no account is used. Writes results/hardware_v3/circuits.json.
Usage: python scripts/hw3_circuits.py
"""
from __future__ import annotations

import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qiskit.quantum_info import Statevector  # noqa: E402

from candor.circuit import prepare_circuit  # noqa: E402
from scripts.expanded_set import fingerprint  # noqa: E402
from scripts.independent_set import check_against_committed, committed_rows, independent_set  # noqa: E402

PATH = "results/hardware_v3/circuits.json"
UNIFORM_MAX, PEAK_MAX, PER_JOB = 0.90, 0.25, {"qaoa": 4, "random": 2}


def ideal_distribution(circuit):
    """Exact noiseless output. In a key the rightmost character is logical qubit 0."""
    probabilities = Statevector(circuit.remove_final_measurements(inplace=False)).probabilities_dict()
    return {k: float(v) for k, v in probabilities.items() if v > 1e-15}


def uniform_fidelity(ideal, n):
    """Hellinger fidelity of the uniform distribution against `ideal`."""
    return sum((p / 2 ** n) ** 0.5 for p in ideal.values()) ** 2


def main():
    check_against_committed()
    builders, listed = {e["name"]: e["build"] for e in independent_set()}, committed_rows()
    kinds = {}                                                  # kind of graph -> its circuits, in seed-list order
    for r in listed:
        if r["family"] == "qaoa":
            kinds.setdefault(r["kind"], []).append(r)
    qaoa = [c[turn] for turn in range(max(map(len, kinds.values()))) for c in kinds.values() if len(c) > turn]     # one of each kind in turn
    random = [r for r in listed if r["family"] == "random" and int(r["n_qubits"]) in (7, 8) and 12 <= int(r["n_2q"]) <= 20]

    out, left_out = {"qaoa": [], "random": []}, []              # left out: nothing to measure, or too close to the guard of hw3_run.py
    for family, rows in (("qaoa", qaoa), ("random", random)):
        for r in rows:
            circuit = builders[r["circuit"]]()
            ideal = ideal_distribution(circuit)
            f, peak = uniform_fidelity(ideal, circuit.num_qubits), max(ideal.values())
            entry = dict(circuit=r["circuit"], kind=r["kind"], n_qubits=int(r["n_qubits"]), seed=int(r["seed"]) if r["seed"] else None, distinct_problem=r["group"],
                         n_2q=int(r["n_2q"]), gate_list_sha256_16=fingerprint(prepare_circuit(circuit)), uniform_vs_ideal_F=round(f, 4), likeliest_outcome=round(peak, 4))
            (out[family] if f < UNIFORM_MAX and peak <= PEAK_MAX else left_out).append(entry)
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    with open(PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(rules="docs/HARDWARE_PREREG_V3.md section 13", shots=4000, circuits_per_job=PER_JOB,
                       order_seed="20270100 + day", candidates=out, left_out_as_nearly_uniform_or_peaked=left_out), f, indent=1)
        f.write("\n")
    for family, entries in out.items():
        print(family, len(entries), "candidates,", len({e["distinct_problem"] for e in entries}), "distinct problems;", "first:", [e["circuit"] for e in entries[:8]])
    print("left out as nearly uniform or peaked:", [e["circuit"] for e in left_out])


if __name__ == "__main__":
    main()
