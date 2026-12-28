"""CX, RZ, CX found as one commuting interaction (candor.circuit.merge_zz_blocks), the default since 28 December 2026."""
import inspect, os, sys

import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from candor import build_routed_circuit, heavy_hex, merge_zz_blocks, prepare_circuit, route  # noqa: E402
from candor.circuit import DependencyDAG  # noqa: E402
from candor.pipeline import FROZEN_V0_2, GATE_LEVEL  # noqa: E402
from scripts import decomposed_set as decomposed, independent_set as independent  # noqa: E402


def require(ok, message=""):
    if not ok:
        raise AssertionError(message)


def build(n, *gates):
    qc = QuantumCircuit(n)
    for name, *args in gates:
        getattr(qc, name)(*args)
    return qc


BLOCK = [("cx", 0, 1), ("rz", 0.3, 1), ("cx", 0, 1)]
FOUND = {"plain": (2, BLOCK, 1), "two angles": (2, [BLOCK[0], ("rz", 0.3, 1), ("rz", 0.4, 1), BLOCK[2]], 1), "phase gates": (2, [BLOCK[0], ("p", 0.3, 1), ("s", 1), ("tdg", 1), ("z", 1), BLOCK[2]], 1),
         "diagonal gate on the control": (2, [BLOCK[0], ("rz", 0.5, 0), *BLOCK[1:]], 1), "shared control": (3, [("cx", 0, 1), ("cx", 0, 2), ("rz", 0.3, 1), ("rz", 0.2, 2), ("cx", 0, 1), ("cx", 0, 2)], 2),
         "a block on the control in between": (3, [("cx", 0, 1), ("cx", 2, 0), ("rz", 0.7, 0), ("cx", 2, 0), ("rz", 0.3, 1), ("cx", 0, 1)], 2)}
LEFT = {"no RZ": (2, [BLOCK[0], BLOCK[2]]), "X on the control": (2, [BLOCK[0], ("sx", 0), *BLOCK[1:]]), "X on the target": (2, [BLOCK[0], ("rz", 0.3, 1), ("x", 1), BLOCK[2]]),
        "other direction": (2, [BLOCK[0], BLOCK[1], ("cx", 1, 0)]), "other control": (3, [BLOCK[0], BLOCK[1], ("cx", 2, 1)]), "gate on the target": (3, [BLOCK[0], ("rz", 0.3, 1), ("cx", 1, 2), BLOCK[2]]),
        "control becomes a target": (3, [BLOCK[0], ("cx", 2, 0), *BLOCK[1:]]), "barrier": (2, [BLOCK[0], ("rz", 0.3, 1), ("barrier",), BLOCK[2]])}


@pytest.mark.parametrize("name", FOUND)
def test_a_block_is_found_and_the_operator_stays(name):
    n, gates, blocks = FOUND[name]
    before = build(n, *gates)
    after = merge_zz_blocks(before)
    require(after.count_ops().get("rzz") == blocks and "cx" not in after.count_ops(), after.count_ops())
    require(np.allclose(Operator(before).data, Operator(after).data), "operator or phase changed")


@pytest.mark.parametrize("name", LEFT)
def test_what_is_not_a_block_is_left_alone(name):
    n, gates = LEFT[name]
    before = build(n, *gates)
    require(merge_zz_blocks(before) == before, name)


@pytest.mark.parametrize("seed", range(40))
def test_random_circuits_keep_their_operator(seed):
    rng, qc = np.random.default_rng(seed), QuantumCircuit(4)
    for _ in range(40):                                     # few qubits and gate kinds, so that blocks and near-blocks are common
        a, b = (int(q) for q in rng.choice(4 if seed % 2 else 3, 2, replace=False))
        kind = rng.choice(["cx", "block", "rz", "p", "sx"], p=[0.3, 0.3, 0.25, 0.1, 0.05])
        if kind in ("cx", "block"):
            qc.cx(a, b)
        if kind == "block":
            qc.rz(float(rng.normal()), b); qc.cx(a, b)
        elif kind in ("rz", "p"):
            getattr(qc, kind)(float(rng.normal()), b)
        elif kind == "sx":
            qc.sx(b)
    after = merge_zz_blocks(qc)
    require(after.count_ops().get("rzz", 0) > 0, "nothing to test")
    require(np.allclose(Operator(qc).data, Operator(after).data))


def graph(circuit):
    """{gate: the gates it waits for}. A gate is its name, angle, qubits and how often it occurred before, so the listing order does not matter."""
    dag, seen, label = DependencyDAG(circuit), {}, []
    for g in dag.gates:
        key = (g.op.name, tuple(round(float(x), 9) for x in g.op.params), g.qubits)
        seen[key] = seen.get(key, 0) + 1
        label.append((*key, seen[key]))
    return {label[i]: {label[p] for p in dag.preds[i]} for i in range(len(label))}


def test_every_decomposed_qaoa_circuit_gets_its_dependencies_back():
    lost = 0
    for one, two in zip(independent.independent_set(), decomposed.decomposed_set()):
        if one["family"] == "qaoa":
            a, b = (prepare_circuit(e["build"]()) for e in (one, two))
            require(graph(merge_zz_blocks(b)) == graph(a), one["name"])
            lost += graph(b) != graph(a)
    require(lost == 60, "without the detection the graphs must differ, otherwise this test shows nothing")


def test_the_route_holds_the_blocks_as_cx_rz_cx_and_is_the_same_program():
    entry = next(e for e in decomposed.decomposed_set() if e["family"] == "qaoa")
    circuit, hw = prepare_circuit(entry["build"]()), heavy_hex(3, 3, seed=4)
    res, info = route(circuit, hw)
    routed = build_routed_circuit(res, info)
    require("rzz" not in routed.count_ops() and routed.count_ops()["cx"] == circuit.count_ops()["cx"], routed.count_ops())
    from candor.verify import check_unitary_tracked
    require(check_unitary_tracked(circuit, routed, res.l2p_init, res.l2p_final).verified)


def test_detection_is_the_default_and_a_flag_turns_it_off():
    require(inspect.signature(route).parameters["merge_blocks"].default is True and FROZEN_V0_2["merge_blocks"] is True)
    circuit, hw = build(3, *BLOCK, ("cx", 1, 2)), heavy_hex(3, 3, seed=4)
    require([g.name for g in route(circuit, hw)[1]["dag"].gates].count("rzz") == 1)
    require("rzz" not in [g.name for g in route(circuit, hw, **GATE_LEVEL)[1]["dag"].gates])


@pytest.mark.parametrize("method", ["A*-noise", "A*-hop", "Greedy", "Qiskit-Sabre-L0-decay"])
def test_methods_without_commutation_never_see_a_block(method):
    circuit, hw = decomposed.decomposed(independent.independent_set()[0]["build"]()), heavy_hex(3, 3, seed=4)
    a, b = (route(circuit, hw, method=method, max_nodes=300, merge_blocks=m) for m in (True, False))
    require("rzz" not in [g.name for g in a[1]["dag"].gates] and (a[0].swaps, a[0].l2p_init, a[0].l2p_final) == (b[0].swaps, b[0].l2p_init, b[0].l2p_final))


def test_detection_does_not_move_the_starting_placement():
    """The comparisons with and without detection start from the same qubits, and so must a plain call."""
    hw = heavy_hex(3, 3, seed=4)
    for entry in [e for e in decomposed.decomposed_set() if e["family"] == "random"][::25]:
        a, b = (route(entry["build"](), hw, max_nodes=50, verify=False, merge_blocks=m)[0].l2p_init for m in (True, False))
        require(a == b, entry["name"])


def test_circuits_without_a_block_are_routed_as_before():
    """Why results on QAOA with RZZ as one gate carry over to the new default."""
    hw = heavy_hex(3, 3, seed=4)
    for entry in [e for e in independent.independent_set() if e["family"] == "qaoa"]:
        circuit = prepare_circuit(entry["build"]())
        require(merge_zz_blocks(circuit) == circuit, entry["name"])
    a, b = (route(circuit, hw, max_nodes=300, merge_blocks=m)[0] for m in (True, False))
    require(a.ops == b.ops)
