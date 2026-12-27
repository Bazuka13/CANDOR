"""Write the candidate circuits of the third hardware series (docs/HARDWARE_PREREG_V3.md, section 13).

The order and the seeds are fixed here and committed. Nothing is routed, no simulated result is read and no account is used.

The run needs many different circuits (section 11), so the list has the QAOA circuits of the independent test set first, and then new QAOA circuits on
random graphs. No graph appears twice, and none was used anywhere else in the project. The test is the exact one of scripts/independent_set.py.

Writes results/hardware_v3/circuits.json. Usage: python scripts/hw3_circuits.py
"""
from __future__ import annotations

import itertools, json, os, sys
from functools import lru_cache
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import networkx as nx  # noqa: E402
from qiskit.quantum_info import Statevector  # noqa: E402

from candor.circuit import prepare_circuit  # noqa: E402
from scripts.expanded_set import fingerprint  # noqa: E402
from scripts.independent_set import check_against_committed, committed_rows, density, independent_set, known, qaoa_on, relabelled  # noqa: E402

PATH = "results/hardware_v3/circuits.json"
UNIFORM_MAX, PEAK_MAX, PER_JOB = 0.90, 0.25, {"qaoa": 18}
MIN_GAIN = 0.05                                             # predicted ESP gain that a circuit needs on the day (section 13)
DEVICE = "ibm_fez"                                          # chosen by the power calculation (section 11)
FIRST_SEED, PER_CELL, WIDTHS, DENSITIES = 7000, 60, (8, 9, 10), (0.25, 0.5, 0.75)      # the random graphs of the independent test set, with new seeds


def ideal_distribution(circuit):
    """Exact noiseless output. In a key the rightmost character is logical qubit 0."""
    probabilities = Statevector(circuit.remove_final_measurements(inplace=False)).probabilities_dict()
    return {k: float(v) for k, v in probabilities.items() if v > 1e-15}


def uniform_fidelity(ideal, n):
    """Hellinger fidelity of the uniform distribution against `ideal`."""
    return sum((p / 2 ** n) ** 0.5 for p in ideal.values()) ** 2


@lru_cache(maxsize=1)
def new_circuits():
    """QAOA on random graphs that are connected, new to the project and different from each other. In turn over density and width."""
    graphs, _ = known()
    for e in independent_set():
        if e["family"] == "qaoa":
            graphs.add(nx.Graph([tuple(map(int, pair.split("-"))) for pair in e["edges"].split()]), ("independent test set", e["name"]))
    cells = {}
    for p, n in itertools.product(DENSITIES, WIDTHS):
        cell, seeds = cells.setdefault((p, n), []), itertools.count(FIRST_SEED)
        while len(cell) < PER_CELL:
            s = next(seeds)
            edges = relabelled(density(p)(n, s), s)
            g, name = nx.Graph(edges), f"qaoa_{n}_random-p{p}_s{s}"
            g.add_nodes_from(range(n))
            if nx.is_connected(g) and graphs.match(g) is None:
                graphs.add(g, ("this list", name))
                cell.append(dict(name=name, kind=f"random p={p}", n=n, seed=s, edges=" ".join(f"{u}-{v}" for u, v in edges), build=lambda n=n, edges=tuple(edges): qaoa_on(n, edges)))
    return [cell[turn] for turn in range(PER_CELL) for cell in cells.values()]


def builders():
    """Name -> how to build it, for every circuit that may be in the list."""
    return {e["name"]: e["build"] for e in (*independent_set(), *new_circuits())}


def main():
    check_against_committed()
    build, kinds = builders(), {}                               # kind of graph -> its circuits, in seed-list order
    for r in committed_rows():
        if r["family"] == "qaoa":
            kinds.setdefault(r["kind"], []).append(dict(name=r["circuit"], kind=r["kind"], n=int(r["n_qubits"]), seed=int(r["seed"]) if r["seed"] else None, edges=r["edges"], origin="independent test set"))
    first = [c[turn] for turn in range(max(map(len, kinds.values()))) for c in kinds.values() if len(c) > turn]     # one of each kind in turn
    out, left_out = [], []                                      # left out: nothing to measure, or too close to the guard of hw3_run.py
    for e in first + [dict(e, origin="new") for e in new_circuits()]:
        circuit = build[e["name"]]()
        ideal = ideal_distribution(circuit)
        f, peak = uniform_fidelity(ideal, circuit.num_qubits), max(ideal.values())
        entry = dict(circuit=e["name"], origin=e["origin"], kind=e["kind"], n_qubits=e["n"], seed=e["seed"], distinct_problem=e["name"], n_2q=len(e["edges"].split()), edges=e["edges"],
                     gate_list_sha256_16=fingerprint(prepare_circuit(circuit)), uniform_vs_ideal_F=round(f, 4), likeliest_outcome=round(peak, 4))
        (out if f < UNIFORM_MAX and peak <= PEAK_MAX else left_out).append(entry)
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    with open(PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(rules="docs/HARDWARE_PREREG_V3.md section 13", device=DEVICE, shots=4000, circuits_per_job=PER_JOB, minimum_predicted_gain=MIN_GAIN,
                       order_seed="20270100 + day", candidates={"qaoa": out}, left_out_as_nearly_uniform_or_peaked=left_out), f, indent=1)
        f.write("\n")
    print(len(out), "candidates on", len({e["distinct_problem"] for e in out}), "different graphs; first:", [e["circuit"] for e in out[:8]])
    print("left out as nearly uniform or peaked:", [e["circuit"] for e in left_out])


if __name__ == "__main__":
    main()
