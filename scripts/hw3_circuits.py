"""Write the candidate circuits of the third hardware series (docs/HARDWARE_PREREG_V3.md section 3).

The order and the seeds are fixed here and committed. Nothing is routed, no simulated result is
read and no account is used. Writes results/hardware_v3/circuits.json.
Usage: python scripts/hw3_circuits.py
"""
from __future__ import annotations

import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qiskit.quantum_info import Statevector  # noqa: E402

from scripts.expanded_set import committed_rows, expanded_set, fingerprint  # noqa: E402
from candor.circuit import prepare_circuit  # noqa: E402

PATH = "results/hardware_v3/circuits.json"
UNIFORM_MAX, N_RANDOM = 0.90, 20


def ideal_distribution(circuit):
    """Exact noiseless output. In a key the rightmost character is logical qubit 0."""
    probabilities = Statevector(circuit.remove_final_measurements(inplace=False)).probabilities_dict()
    return {k: float(v) for k, v in probabilities.items() if v > 1e-15}


def uniform_fidelity(ideal, n):
    """Hellinger fidelity of the uniform distribution against `ideal`."""
    return sum((p / 2 ** n) ** 0.5 for p in ideal.values()) ** 2


def main():
    builders, listed = {e["name"]: e["build"] for e in expanded_set()}, committed_rows()

    graphs = {8: {}, 10: {}}                                    # width -> graph -> its circuits, in seed-list order
    for r in listed:
        if r["family"] == "qaoa":
            graphs[int(r["n_qubits"])].setdefault(r["group"], []).append(r)
    qaoa, copy = [], 0
    while any(len(c) > copy for w in graphs.values() for c in w.values()):
        eight, ten = ([c[copy] for c in graphs[w].values() if len(c) > copy] for w in (8, 10))
        while eight or ten:                                     # one 8-qubit graph for every three 10-qubit ones
            qaoa += eight[:1] + ten[:3]
            eight, ten = eight[1:], ten[3:]
        copy += 1
    random = [r for r in listed if r["family"] == "random" and int(r["n_qubits"]) in (7, 8) and 12 <= int(r["n_2q"]) <= 20]

    out, left_out = {"qaoa": [], "random": []}, []
    for family, rows in (("qaoa", qaoa), ("random", random)):
        for r in rows:
            if family == "random" and len(out["random"]) == N_RANDOM:
                break
            circuit = builders[r["circuit"]]()
            f = uniform_fidelity(ideal_distribution(circuit), circuit.num_qubits)
            entry = dict(circuit=r["circuit"], n_qubits=int(r["n_qubits"]), seed=int(r["seed"]), distinct_problem=r["group"],
                         n_2q=int(r["n_2q"]), gate_list_sha256_16=fingerprint(prepare_circuit(circuit)), uniform_vs_ideal_F=round(f, 4))
            (out[family] if f < UNIFORM_MAX else left_out).append(entry)
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    with open(PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(rules="docs/HARDWARE_PREREG_V3.md section 3", shots=4000, circuits_per_job={"qaoa": 4, "random": 2},
                       order_seed="20270100 + day", candidates=out, left_out_as_nearly_uniform=left_out), f, indent=1)
        f.write("\n")
    for family, entries in out.items():
        print(family, len(entries), "candidates,", len({e["distinct_problem"] for e in entries}), "distinct problems;", "first:", [e["circuit"] for e in entries[:8]])
    print("left out as nearly uniform:", [e["circuit"] for e in left_out])


if __name__ == "__main__":
    main()
