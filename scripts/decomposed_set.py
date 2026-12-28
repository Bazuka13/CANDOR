"""The independent test set in two versions (docs/DECOMPOSED_RZZ.md): each RZZ as one gate, and as CX, RZ, CX.

Same graphs, same angles, same gate order. Only the way an interaction is written differs. The decomposition is Qiskit's own definition of the
gate: CX(a, b), RZ on b, CX(a, b) for RZZ(a, b). All 60 QAOA circuits contain RZZ gates, and 74 of the 150 random ones. QFT, GHZ and the other 76
random circuits contain none, so both versions are the same circuit and must give the same routes as before.

Usage: python scripts/decomposed_set.py          writes results/decomposed_rzz/{circuits.json,seed_list.csv}
       python scripts/decomposed_set.py --check  builds both versions again and compares them with the committed files
"""
from __future__ import annotations

import csv, json, os, sys
from functools import lru_cache
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qiskit import qasm2  # noqa: E402

from candor.circuit import prepare_circuit  # noqa: E402
from scripts import independent_set as independent  # noqa: E402
from scripts.expanded_set import fingerprint  # noqa: E402
from scripts.week3_common import n_2q_gates, write_csv  # noqa: E402

DIR = "results/decomposed_rzz"
CIRCUITS, SEED_LIST = f"{DIR}/circuits.json", f"{DIR}/seed_list.csv"
CALIBRATION_SEEDS = independent.CALIBRATION_SEEDS


def decomposed(circuit):
    """The same circuit with every RZZ written as CX, RZ, CX."""
    return circuit.decompose(gates_to_decompose="rzz")


@lru_cache(maxsize=1)
def decomposed_set():
    """The entries of the independent test set, with `build` giving the decomposed version."""
    return [dict(e, build=lambda build=e["build"]: decomposed(build())) for e in independent.independent_set()]


def contents():
    """Both versions of every circuit, and how many circuits of each family contain an RZZ at all."""
    families, versions = {}, []
    for e in independent.independent_set():
        original = e["build"]()
        found = families.setdefault(e["family"], dict(circuits=0, with_rzz=0))
        found["circuits"] += 1
        found["with_rzz"] += "rzz" in original.count_ops()
        versions.append(dict(circuit=e["name"], family=e["family"], n_qubits=e["n"], rzz_gates=original.count_ops().get("rzz", 0),
                             one_gate=dict(sha256_16=fingerprint(prepare_circuit(original)), openqasm2=qasm2.dumps(original)),
                             cx_rz_cx=dict(sha256_16=fingerprint(prepare_circuit(decomposed(original))), openqasm2=qasm2.dumps(decomposed(original)))))
    return dict(families=families, circuits=versions)


def rzz_gates(name):
    """RZZ gates of the first version."""
    return next(e for e in independent.independent_set() if e["name"] == name)["build"]().count_ops().get("rzz", 0)


def seed_rows():
    before = {r["circuit"]: r for r in independent.committed_rows()}
    return [dict(circuit=e["name"], family=e["family"], held_out=e["family"] in ("qaoa", "random"), rzz_gates=rzz_gates(e["name"]), kind=e["kind"], kinds=e["kinds"], n_qubits=e["n"], seed=e["seed"], group=e["name"], n_2q=n_2q_gates(e["build"]()),
                 density=before[e["name"]]["density"], sha256_16=fingerprint(prepare_circuit(e["build"]()))) for e in decomposed_set()]


def committed_rows():
    with open(SEED_LIST, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check_against_committed():
    with open(CIRCUITS, encoding="utf-8") as f:
        if json.load(f) != contents() or [{k: "" if v is None else str(v) for k, v in r.items()} for r in seed_rows()] != committed_rows():
            raise SystemExit(f"the circuits no longer match {CIRCUITS}")


if __name__ == "__main__":
    if "--check" in sys.argv:
        check_against_committed()
        print("both versions match the committed files")
    else:
        write_csv(SEED_LIST, seed_rows())
        with open(CIRCUITS, "w", encoding="utf-8", newline="\n") as f:
            json.dump(contents(), f, indent=1); f.write("\n")
        print(contents()["families"])
