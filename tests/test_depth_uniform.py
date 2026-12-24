"""Depth must be measured by one scheme for every method (KNOWN_ISSUES K-10).

Depth used to be read two ways: `transpiled.depth()` for Qiskit methods, recorded into
`info["depth"]`, and `build_routed_circuit(...).depth()` for CANDOR methods. The two
agreed numerically once the fair column moved to `optimization_level=0`, but they were
still two code paths with no stated definition, and nothing stopped them diverging again.

These tests pin that one function is used for all methods, that it is a genuine ASAP
layering, and that the two-qubit measure behaves as documented.
"""

from __future__ import annotations

import pytest
from qiskit import QuantumCircuit

from candor import load_backend
from candor.benchmarks import SUITE
from candor.depth import asap_depth, depth_metrics
from candor.pipeline import METHODS, build_routed_circuit, route

ALL_CIRCUITS = ["qaoa_6", "qaoa_8", "qft_6", "rand_8"]
BOTH_SIDES = ["A*-noise+comm", "A*-hop", "Qiskit-Sabre", "Qiskit-Sabre-L1"]


@pytest.fixture(scope="module")
def hw():
    return load_backend("synthetic")


# ---------------------------------------------------------------------------
# The layering itself
# ---------------------------------------------------------------------------

def test_disjoint_gates_share_one_layer():
    qc = QuantumCircuit(4)
    qc.cx(0, 1)
    qc.cx(2, 3)
    assert asap_depth(qc) == 1


def test_gates_sharing_a_qubit_stack():
    qc = QuantumCircuit(3)
    qc.cx(0, 1)
    qc.cx(1, 2)
    assert asap_depth(qc) == 2


def test_depth_ignores_emission_order():
    """The whole point of ASAP: order of independent gates must not matter.

    A commutation-aware search emits gates out of program order, so a depth that
    depended on emission order would penalise or flatter it arbitrarily.
    """
    a = QuantumCircuit(4)
    a.cx(0, 1)
    a.cx(2, 3)
    a.cx(1, 2)

    b = QuantumCircuit(4)
    b.cx(2, 3)
    b.cx(0, 1)
    b.cx(1, 2)

    assert asap_depth(a) == asap_depth(b) == 2


def test_timeless_instructions_do_not_add_layers():
    qc = QuantumCircuit(2)
    qc.cx(0, 1)
    qc.barrier()
    qc.cx(0, 1)
    assert asap_depth(qc) == 2


def test_two_qubit_only_drops_single_qubit_gates():
    qc = QuantumCircuit(2)
    qc.h(0)
    qc.h(0)
    qc.h(0)
    qc.cx(0, 1)
    assert asap_depth(qc) == 4
    assert asap_depth(qc, two_qubit_only=True) == 1


def test_swap_weight_three_counts_a_swap_as_three_cx():
    qc = QuantumCircuit(2)
    qc.swap(0, 1)
    assert asap_depth(qc, two_qubit_only=True) == 1
    assert asap_depth(qc, two_qubit_only=True, swap_weight=3) == 3


def test_empty_circuit_has_zero_depth():
    assert asap_depth(QuantumCircuit(5)) == 0
    assert depth_metrics(QuantumCircuit(5)) == {
        "depth": 0, "depth_2q": 0, "depth_2q_cx": 0
    }


# ---------------------------------------------------------------------------
# Agreement with Qiskit, as an independent check on the implementation
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("circuit", ALL_CIRCUITS)
@pytest.mark.parametrize("method", BOTH_SIDES)
def test_asap_depth_agrees_with_qiskit_depth(hw, circuit, method):
    """Our ASAP count must equal Qiskit's own depth() on the same circuit.

    Qiskit's depth() is a longest-path computation, so agreement confirms the
    layering is implemented correctly. It also means the new column is continuous
    with the historical one rather than a redefinition.
    """
    res, info = route(SUITE[circuit](), hw, method=method, region=False,
                      beta=10.0, max_nodes=20_000, verify=False)
    if not res.success:
        pytest.skip(f"{method} did not complete on {circuit}")
    qc = build_routed_circuit(res, info)
    assert depth_metrics(qc)["depth"] == qc.depth()


# ---------------------------------------------------------------------------
# One path for every method
# ---------------------------------------------------------------------------

def test_the_runner_uses_the_shared_scheme_and_not_qiskits_own_number():
    """`run_benchmarks` must not read `info["depth"]` any more.

    That key is still populated by qiskit_bench for backward compatibility, and
    reading it is exactly how the two code paths arose.
    """
    import inspect
    import run_benchmarks

    src = inspect.getsource(run_benchmarks.build_row)
    assert "depth_metrics" in src, "build_row no longer uses the shared depth scheme"
    assert 'info.get("depth"' not in src, (
        "build_row reads info['depth'] again; that is the K-10 defect returning"
    )


@pytest.mark.parametrize("method", BOTH_SIDES)
def test_every_method_reports_all_three_depth_columns(hw, method):
    import run_benchmarks

    res, info = route(SUITE["qaoa_6"](), hw, method=method, region=False,
                      beta=10.0, max_nodes=20_000, verify=False)
    row = run_benchmarks.build_row("qaoa_6", method, res, info)
    for key in ("depth", "depth_2q", "depth_2q_cx"):
        assert key in row, f"{method} row is missing {key}"
        assert row[key] is not None
        assert row[key] >= 0


def test_two_qubit_depth_never_exceeds_total_depth(hw):
    """A sanity invariant that would catch a layering bug in either measure."""
    for circuit in ALL_CIRCUITS:
        for method in BOTH_SIDES:
            res, info = route(SUITE[circuit](), hw, method=method, region=False,
                              beta=10.0, max_nodes=20_000, verify=False)
            if not res.success:
                continue
            m = depth_metrics(build_routed_circuit(res, info))
            assert m["depth_2q"] <= m["depth"], (circuit, method, m)
            assert m["depth_2q_cx"] >= m["depth_2q"], (circuit, method, m)


def test_all_registered_methods_can_be_measured(hw):
    """No method may fall through the depth path without a number.

    Guards against a new method being added that reports depth some third way.
    """
    missing = []
    for method in METHODS:
        if method == "BFS":
            continue  # bounded search; may legitimately not complete here
        res, info = route(SUITE["qaoa_6"](), hw, method=method, region=False,
                          beta=10.0, max_nodes=20_000, verify=False)
        if not res.success:
            continue
        qc = build_routed_circuit(res, info)
        if depth_metrics(qc)["depth"] <= 0:
            missing.append(method)
    assert not missing, f"methods with no measurable depth: {missing}"
