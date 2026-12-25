"""A SWAP the circuit already contained is not a SWAP the router inserted (KNOWN_ISSUES K-32).

`random_circuit` can emit `swap` gates. CANDOR schedules one as an ordinary two-qubit gate and
counts only the SWAPs it adds. The Qiskit scorer counted every gate named `swap`, so each such
gate was charged to SABRE as routing overhead.
"""

import pytest
from qiskit import QuantumCircuit

from candor.benchmarks import random_cx
from candor.circuit import CX_COUNT, prepare_circuit
from candor.hardware import heavy_hex, line
from candor.pipeline import build_routed_circuit, route

LEVEL0 = ["Qiskit-Sabre", "Qiskit-Sabre-L0-decay", "Qiskit-Sabre-L0-ownlayout"]


@pytest.mark.parametrize("method", LEVEL0 + ["Qiskit-Sabre-L1", "A*-noise+comm"])
def test_a_routable_program_swap_costs_no_routing_swap(method):
    """One swap between adjacent qubits needs no routing, whichever router handles it."""
    qc = QuantumCircuit(3)
    qc.h(0)
    qc.swap(0, 1)
    qc.cx(1, 2)
    res, _ = route(qc, line(3), method=method, beta=10.0)
    assert res.swaps == 0
    assert res.swap_cost == pytest.approx(0.0)


@pytest.mark.parametrize("method", LEVEL0 + ["A*-noise+comm"])
@pytest.mark.parametrize("seed", [1000, 1005])
def test_reported_swaps_equal_the_two_qubit_gates_routing_added(method, seed):
    """At level 0 nothing is optimised away, so gates out minus gates in is the SWAP count."""
    circ = random_cx(6, depth=6, seed=seed)
    prepared = prepare_circuit(circ)
    assert any(i.operation.name == "swap" for i in prepared.data), "instance must contain a swap"
    res, info = route(circ, heavy_hex(3, 3, seed=0), method=method, beta=10.0)
    count = lambda c: sum(len(i.qubits) == 2 for i in c.data)
    assert res.swaps == count(build_routed_circuit(res, info)) - count(prepared)


def old_rule(circuit):
    """The counting rule before the fix: every gate named `swap` was charged to the router."""
    return sum(i.operation.name == "swap" for i in circuit.data)


@pytest.mark.parametrize("method", LEVEL0)
@pytest.mark.parametrize("seed, own_swaps", [(1000, 1), (1005, 2)])
def test_the_old_rule_overcounts_by_the_circuits_own_swaps(method, seed, own_swaps):
    """rand_6_s1000 and rand_6_s1005, whose recorded hardware SWAP counts carry this error."""
    circ = random_cx(6, depth=6, seed=seed)
    assert old_rule(prepare_circuit(circ)) == own_swaps
    hw = heavy_hex(3, 3, seed=0)
    res, info = route(circ, hw, method=method, beta=10.0)
    routed = build_routed_circuit(res, info)
    assert old_rule(routed) == res.swaps + own_swaps

    # Why predicted ESP was never affected: a SWAP is priced as three CX under either rule.
    esp = 1.0
    for inst in routed.data:
        if len(inst.qubits) == 2:
            u, v = (routed.find_bit(q).index for q in inst.qubits)
            esp *= (1 - hw.err(u, v)) ** CX_COUNT.get(inst.operation.name, 1)
    assert res.esp == pytest.approx(esp)
