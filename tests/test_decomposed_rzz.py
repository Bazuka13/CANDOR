"""The two versions of the test circuits behind docs/DECOMPOSED_RZZ.md."""
import json, os, sys

import pytest
from qiskit import qasm2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from candor.circuit import prepare_circuit  # noqa: E402
from candor.verify import circuit_operator  # noqa: E402
from scripts import decomposed_set as decomposed, independent_set as independent  # noqa: E402


def test_the_committed_circuits_are_the_ones_that_are_routed():
    decomposed.check_against_committed()


def test_no_rzz_is_left_and_nothing_else_changed():
    for before, after in zip(independent.independent_set(), decomposed.decomposed_set()):
        a, b = before["build"]().count_ops(), after["build"]().count_ops()
        rzz = a.get("rzz", 0)
        if b.get("rzz", 0) or b.get("cx", 0) != a.get("cx", 0) + 2 * rzz or b.get("rz", 0) != a.get("rz", 0) + rzz:
            raise AssertionError(before["name"])


@pytest.mark.parametrize("index", [i for i, e in enumerate(independent.independent_set()) if e["n"] <= 8 and e["family"] != "ghz"][::9])
def test_both_versions_are_the_same_operator(index):
    a, b = (circuit_operator(prepare_circuit(s()[index]["build"]())) for s in (independent.independent_set, decomposed.decomposed_set))
    if not a.equiv(b):
        raise AssertionError("the decomposition changed the circuit")


def test_the_files_hold_valid_openqasm():
    with open(os.path.join(ROOT, decomposed.CIRCUITS), encoding="utf-8") as f:
        entry = json.load(f)["circuits"][0]
    for version in ("one_gate", "cx_rz_cx"):
        if qasm2.loads(entry[version]["openqasm2"], custom_instructions=qasm2.LEGACY_CUSTOM_INSTRUCTIONS).num_qubits != entry["n_qubits"]:
            raise AssertionError(version)
