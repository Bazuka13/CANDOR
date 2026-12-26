"""The fresh test set of docs/FAIRNESS_EXPERIMENTS.md section 3, and its seed list.

Same families, widths, generators and numbers of circuits as the 212-circuit development set
(scripts/expanded_set.py), with circuit seeds and calibration samples that nothing in this
project has used before. QFT has no seed, so its two circuits are the same as in the
development set and only their calibration samples are new.

Running this file writes results/fresh_set/seed_list.csv, which is committed before anything is
routed. Every runner refuses to start if the circuits no longer match it.
"""
from __future__ import annotations

import csv, os, sys
import networkx as nx
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from candor.benchmarks import qaoa_maxcut, qft, random_cx  # noqa: E402
from candor.circuit import prepare_circuit  # noqa: E402
from scripts import expanded_set as development  # noqa: E402
from scripts.week3_common import RANDOM_SET_DEPTH, RANDOM_SET_WIDTHS, n_2q_gates, write_csv  # noqa: E402

OUT_DIR = "results/fresh_set"
SEED_LIST = os.path.join(OUT_DIR, "seed_list.csv")
CALIBRATION_SEEDS = (2, 3)
PER_WIDTH = 30


def fresh_set():
    entries = [dict(name=f"qaoa_{n}_s{s}", family="qaoa", n=n, seed=s, build=lambda n=n, s=s: qaoa_maxcut(n, p=1, degree=3, seed=s))
               for n, first in ((8, 300), (10, 400)) for s in range(first, first + PER_WIDTH)]
    entries += [dict(name=f"qft_{n}", family="qft", n=n, seed=None, build=lambda n=n: qft(n)) for n in (5, 6)]
    entries += [dict(name=f"rand_{w}_s{s}", family="random", n=w, seed=s, build=lambda w=w, s=s: random_cx(w, depth=RANDOM_SET_DEPTH, seed=s))
                for i, w in enumerate(RANDOM_SET_WIDTHS) for s in range(3000 + 100 * i, 3000 + 100 * i + PER_WIDTH)]
    return entries


def _graph(circuit):
    return nx.Graph([tuple(circuit.find_bit(q).index for q in i.qubits) for i in circuit.data if i.operation.name == "rzz"])


def seed_rows():
    """One row per circuit. `group` is shared by QAOA circuits on isomorphic graphs, across both sets."""
    known, seen = {}, set()
    for entry, listed in zip(development.expanded_set(), development.committed_rows()):
        seen.add(listed["sha256_16"])
        if entry["family"] == "qaoa":
            known.setdefault(entry["n"], {}).setdefault(listed["group"], _graph(prepare_circuit(entry["build"]())))
    rows = []
    for e in fresh_set():
        circuit, group = prepare_circuit(e["build"]()), e["name"]
        if e["family"] == "qaoa":
            graph, classes = _graph(circuit), known[e["n"]]
            group = next((g for g, other in classes.items() if nx.is_isomorphic(other, graph)), None)
            if group is None:
                group = f"qaoa_{e['n']}_graph{len(classes)}"
                classes[group] = graph
        rows.append(dict(circuit=e["name"], family=e["family"], n_qubits=e["n"], seed=e["seed"], group=group,
                         problem_in_development_set=group in {r["group"] for r in development.committed_rows()},
                         same_circuit_in_development_set=development.fingerprint(circuit) in seen,
                         n_2q=n_2q_gates(circuit), sha256_16=development.fingerprint(circuit)))
    return rows


def committed_rows():
    with open(SEED_LIST, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check_against_committed():
    now = [{k: "" if v is None else str(v) for k, v in r.items()} for r in seed_rows()]
    if now != committed_rows():
        raise SystemExit(f"the circuits no longer match {SEED_LIST}")


if __name__ == "__main__":
    rows = seed_rows()
    assert len({r["sha256_16"] for r in rows}) == len(rows), "two entries are the same circuit"
    write_csv(SEED_LIST, rows)
    for key in sorted({(r["family"], r["n_qubits"]) for r in rows}):
        mine = [r for r in rows if (r["family"], r["n_qubits"]) == key]
        print(key, "circuits", len(mine), "| distinct problems", len({r["group"] for r in mine}), "| problem seen in development",
              sum(r["problem_in_development_set"] for r in mine), "| identical circuit", sum(r["same_circuit_in_development_set"] for r in mine),
              "| without 2q gates", sum(r["n_2q"] == 0 for r in mine))
    print("total", len(rows), "distinct", len({r["group"] for r in rows}))
