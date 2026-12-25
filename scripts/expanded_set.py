"""The enlarged circuit set of docs/SABRE_COMPARISON_PLAN.md section 11, and its seed list.

30 seeds per width for the two seeded families of the Week 3 benchmark set. The 34 circuits
of that set keep their names and are all included. QFT has no seed: it is one circuit per
width whatever is done here.

Running this file writes results/expanded_matrix/seed_list.csv, which is committed before
the matrix is run. The runner refuses to start if the circuits no longer match it.
"""

from __future__ import annotations

import csv
import hashlib
import os
import sys
from typing import Any, Dict, List

import networkx as nx

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from candor.benchmarks import qaoa_maxcut, random_cx  # noqa: E402
from candor.circuit import prepare_circuit  # noqa: E402
from scripts.week3_common import (  # noqa: E402
    RANDOM_SET_DEPTH,
    RANDOM_SET_WIDTHS,
    benchmark_set,
    n_2q_gates,
    write_csv,
)

OUT_DIR = "results/expanded_matrix"
SEED_LIST = os.path.join(OUT_DIR, "seed_list.csv")

# New seeds only; the original set supplies the rest of each block of 30.
NEW_QAOA_SEEDS = {8: range(100, 129), 10: range(200, 229)}
NEW_RANDOM_SEEDS = {w: range(2000 + 100 * i, 2024 + 100 * i)
                    for i, w in enumerate(RANDOM_SET_WIDTHS)}


def expanded_set() -> List[Dict[str, Any]]:
    entries = [dict(e, original=True) for e in benchmark_set()]
    for n, seeds in NEW_QAOA_SEEDS.items():
        for s in seeds:
            entries.append(dict(name=f"qaoa_{n}_s{s}", family="qaoa", n=n, seed=s, original=False,
                                build=lambda n=n, s=s: qaoa_maxcut(n, p=1, degree=3, seed=s)))
    for w, seeds in NEW_RANDOM_SEEDS.items():
        for s in seeds:
            entries.append(dict(name=f"rand_{w}_s{s}", family="random", n=w, seed=s, original=False,
                                build=lambda w=w, s=s: random_cx(w, depth=RANDOM_SET_DEPTH, seed=s)))
    return entries


def fingerprint(circuit) -> str:
    """Hash of the prepared gate list, so a changed generator cannot pass unnoticed."""
    lines = [f"{i.operation.name} {[round(float(p), 12) for p in i.operation.params]} "
             f"{[circuit.find_bit(q).index for q in i.qubits]}" for i in circuit.data]
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()[:16]


def seed_rows() -> List[Dict[str, Any]]:
    """One row per circuit. `group` is shared by QAOA circuits on isomorphic graphs."""
    rows, classes = [], {}
    for e in expanded_set():
        circuit = prepare_circuit(e["build"]())
        group = e["name"]
        if e["family"] == "qaoa":
            graph = nx.Graph([tuple(circuit.find_bit(q).index for q in i.qubits)
                              for i in circuit.data if i.operation.name == "rzz"])
            known = classes.setdefault(e["n"], [])
            match = next((k for k, g in enumerate(known) if nx.is_isomorphic(g, graph)), None)
            if match is None:
                known.append(graph)
                match = len(known) - 1
            group = f"qaoa_{e['n']}_graph{match}"
        rows.append(dict(circuit=e["name"], family=e["family"], n_qubits=e["n"], seed=e["seed"],
                         original_set=e["original"], group=group, n_2q=n_2q_gates(circuit),
                         sha256_16=fingerprint(circuit)))
    return rows


def committed_rows() -> List[Dict[str, str]]:
    with open(SEED_LIST, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check_against_committed() -> None:
    now = [{k: "" if v is None else str(v) for k, v in r.items()} for r in seed_rows()]
    if now != committed_rows():
        raise SystemExit(f"the circuits no longer match {SEED_LIST}")


if __name__ == "__main__":
    rows = seed_rows()
    assert len({r["sha256_16"] for r in rows}) == len(rows), "two entries are the same circuit"
    write_csv(SEED_LIST, rows)
    for key in sorted({(r["family"], r["n_qubits"]) for r in rows}):
        mine = [r for r in rows if (r["family"], r["n_qubits"]) == key]
        print(key, "circuits", len(mine), "distinct problems", len({r["group"] for r in mine}),
              "without 2q gates", sum(r["n_2q"] == 0 for r in mine))
    print("total", len(rows), "distinct", len({r["group"] for r in rows}))
