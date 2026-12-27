"""The density-matrix simulator of scripts/esp_validation.py against Qiskit's own channels, on circuits with SWAPs, idle and empty qubits."""
from __future__ import annotations

import math, os, statistics, sys

import numpy as np
import pytest
from qiskit import QuantumCircuit
from qiskit.circuit.library import CXGate
from qiskit.quantum_info import DensityMatrix, Kraus, Operator, Statevector, SuperOp, average_gate_fidelity, partial_trace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from scripts import esp_validation as v  # noqa: E402

TIMES = (1.0, 9.0, 7.0)                                       # strong decoherence, so that a mistake shows
ERROR = {frozenset(e): 0.03 * (i + 1) for i, e in enumerate(((0, 1), (1, 2), (2, 3)))}


def routed():
    """Three logical qubits on four device qubits: start on 0, 1, 3, with 2 empty. Ends on 1, 2, 3."""
    c = QuantumCircuit(4)
    c.h(0), c.cx(0, 1), c.rx(0.7, 3), c.t(1)
    c.swap(1, 2)                                              # into the empty qubit
    c.rzz(0.9, 2, 3), c.ry(0.3, 0)
    c.swap(0, 1)
    c.cx(2, 1), c.h(2)
    return c


def logical():
    c = QuantumCircuit(3)
    c.h(0), c.cx(0, 1), c.rx(0.7, 2), c.t(1), c.rzz(0.9, 1, 2), c.ry(0.3, 0), c.cx(1, 0), c.h(1)
    return c


def by_qiskit(noise):
    """The same model on all four device qubits, gate by gate, with SWAPs as real SWAPs and Qiskit's Kraus channels."""
    gate_time, t1, t2 = TIMES
    t1 = math.inf if noise == "Pauli" else t1
    def rest(rho, q, t):
        if noise == "gates only" or t == 0:
            return rho
        g, coherence = 1 - math.exp(-t * gate_time / t1), math.exp(-t * gate_time / t2)
        rho = rho.evolve(Kraus([np.diag([1, math.sqrt(1 - g)]), np.array([[0, math.sqrt(g)], [0, 0]])]), [q])
        flip = (1 - coherence / math.sqrt(1 - g)) / 2
        return rho.evolve(Kraus([math.sqrt(1 - flip) * np.eye(2), math.sqrt(flip) * np.diag([1, -1])]), [q])
    paulis = [np.eye(2), np.array([[0, 1], [1, 0]]), np.array([[0, -1j], [1j, 0]]), np.diag([1, -1])]
    rho, now = DensityMatrix.from_label("0000"), [0] * 4
    for op, where, gates, start, end in v.schedule(routed())[0]:
        for q in where:
            if len(where) == 2:
                rho, now[q] = rest(rho, q, start - now[q]), end
        rho = rho.evolve(Operator(op), list(where))
        if len(where) == 2:
            p = 4 * ERROR[frozenset(where)] / 3
            weights = [math.sqrt(1 - 15 * p / 16)] + [math.sqrt(p / 16)] * 15
            channel = Kraus([w * np.kron(a, b) for w, (a, b) in zip(weights, ((a, b) for a in paulis for b in paulis))])
            for _ in range(gates):
                rho = rho.evolve(channel, list(where))
            for q in where:
                rho = rest(rho, q, gates)
    total = v.schedule(routed())[1]
    for q in range(4):
        rho = rest(rho, q, total - now[q])
    return partial_trace(rho, [0]).data                       # 1, 2, 3 are left, which hold logical 0, 1, 2


@pytest.mark.parametrize("noise", v.NOISES)
def test_equals_qiskit_channels(noise):
    rho, total = v.simulate(routed(), (0, 1, 3), (1, 2, 3), lambda a, b: ERROR[frozenset((a, b))], TIMES, noise)
    assert total == 8                                         # CX 0-1, SWAP 1-4, then RZZ 4-6 beside SWAP 4-7, CX 7-8
    assert np.allclose(rho, by_qiskit(noise), atol=1e-12)


def test_without_noise_the_logical_circuit_comes_out():
    rho, _ = v.simulate(routed(), (0, 1, 3), (1, 2, 3), lambda a, b: 0.0, TIMES, "gates only")
    state, output = v.score(logical(), rho)
    assert state == pytest.approx(1) and output == pytest.approx(1)
    assert np.allclose(rho, DensityMatrix(Statevector(logical())).data, atol=1e-12)


def test_the_channel_has_the_average_error_of_the_coupler():
    e = 0.05
    p = 4 * e / 3
    channel = (1 - p) * SuperOp(CXGate()).data + p * np.outer(np.eye(4).ravel(), np.eye(4).ravel()) / 4
    assert average_gate_fidelity(SuperOp(channel), Operator(CXGate())) == pytest.approx(1 - e)


def test_predictors_follow_their_formulas():
    p = v.predictors(0.8, 10, 4, (1.0, 1.0, 20.0))
    kept = math.exp(-0.5)
    assert p == pytest.approx(dict(a=0.8, b=0.8 * kept, c=0.8 * ((1 + kept) / 2) ** 4))


def test_the_times_are_the_medians_of_the_snapshots():
    fake = pytest.importorskip("qiskit_ibm_runtime.fake_provider")
    for name, make in (("Eagle", fake.FakeBrisbane), ("Heron", fake.FakeFez)):
        target = make().target
        gates = target[next(g for g in ("ecr", "cz") if g in target.operation_names)]
        found = (statistics.median(p.duration for p in gates.values() if p), statistics.median(q.t1 for q in target.qubit_properties if q.t1), statistics.median(q.t2 for q in target.qubit_properties if q.t2))
        assert found == pytest.approx(v.TIMES[name], rel=1e-3)
