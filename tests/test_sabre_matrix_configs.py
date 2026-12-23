"""Pins configurations (c) and (d) of docs/SABRE_COMPARISON_PLAN.md.

(c) `Qiskit-Sabre-L0-ownlayout` routes at optimization level 0 with SABRE's own
reverse-traversal layout instead of QRoute's placement. It is the column that separates
"lost layout" from "lost optimization passes".

(d) is QRoute handed that same layout, which is how the plan tests whether QRoute's
advantage depends on its own placement. It needs `route(..., initial_layout=...)`, so
these tests also pin that parameter's validation: a malformed layout must be rejected
loudly rather than producing a quietly wrong result.

Plan §6 requires, for every new code path, a legality check, a unitary-equivalence
check for circuits under the operator-comparison ceiling, and a test pinning the
configuration so a later change cannot silently alter it.
"""

from __future__ import annotations

import pytest

from qroute.benchmarks import qaoa_maxcut
from qroute.circuit import DependencyDAG, prepare_circuit
from qroute.hardware import heavy_hex
from qroute.pipeline import METHODS, route
from qroute.placement import greedy_placement
from qroute.qiskit_bench import (
    SABRE_LAYOUT_TRIALS,
    qiskit_sabre_own_layout_route,
    sabre_reverse_traversal_layout,
)
from qroute.verify import check_physical_circuit, check_routing, check_unitary_transpiled

OWN_LAYOUT_METHOD = "Qiskit-Sabre-L0-ownlayout"


@pytest.fixture(scope="module")
def device():
    """The benchmark device: 68-qubit heavy-hex, calibration sample 0."""
    return heavy_hex(3, 3, seed=0)


@pytest.fixture(scope="module")
def circuit():
    return qaoa_maxcut(6, p=1, degree=3, seed=1)


# ---------------------------------------------------------------------------
# Configuration (c)
# ---------------------------------------------------------------------------

def test_own_layout_method_is_registered() -> None:
    assert OWN_LAYOUT_METHOD in METHODS
    algo, commutation, noise_aware = METHODS[OWN_LAYOUT_METHOD]
    assert algo == "qiskit_sabre_l0_ownlayout"
    assert commutation is False
    assert noise_aware is False


def test_reverse_traversal_layout_is_a_permutation(device, circuit) -> None:
    """The layout must be a usable placement: distinct physical qubits, all in range."""
    prepared = prepare_circuit(circuit)
    layout = sabre_reverse_traversal_layout(prepared, device, seed=1234)

    assert len(layout) == prepared.num_qubits
    assert len(set(layout)) == len(layout), "two logical qubits share a physical qubit"
    assert all(0 <= p < device.n for p in layout)
    assert SABRE_LAYOUT_TRIALS == 5


def test_reverse_traversal_layout_is_deterministic(device, circuit) -> None:
    prepared = prepare_circuit(circuit)
    first = sabre_reverse_traversal_layout(prepared, device, seed=1234)
    second = sabre_reverse_traversal_layout(prepared, device, seed=1234)
    assert first == second


def test_own_layout_is_not_qroutes_placement(device, circuit) -> None:
    """The point of (c): SABRE chooses the layout, so it must differ from QRoute's.

    If these ever coincide the configuration has stopped isolating the layout, and
    (b-decay) against (c) would be measuring nothing.
    """
    prepared = prepare_circuit(circuit)
    sabre_layout = sabre_reverse_traversal_layout(prepared, device, seed=42)
    qroute_layout = greedy_placement(DependencyDAG(prepared, commutative=False), device)

    assert sabre_layout != tuple(qroute_layout)


def test_own_layout_route_pins_that_layout(device, circuit) -> None:
    prepared = prepare_circuit(circuit)
    expected = sabre_reverse_traversal_layout(prepared, device, seed=1234)

    res, info = qiskit_sabre_own_layout_route(prepared, device, beta=10.0, seed=1234)

    assert res.l2p_init == expected
    assert info["sabre_own_layout"] == expected
    assert info["layout_source"] == "SabreLayout reverse traversal"
    assert info["optimization_level"] == 0


def test_own_layout_output_is_legal_and_equivalent(device, circuit) -> None:
    prepared = prepare_circuit(circuit)
    res, info = qiskit_sabre_own_layout_route(prepared, device, beta=10.0, seed=1234)

    check_physical_circuit(info["routed_qc"], device, label=OWN_LAYOUT_METHOD)

    status = check_unitary_transpiled(prepared, info["routed_qc"], res.l2p_init, res.l2p_final)
    assert status.checked
    assert status.equivalent, f"not equivalent: {status.reason}"


def test_own_layout_through_the_pipeline_is_verified(device, circuit) -> None:
    res, info = route(circuit, device, method=OWN_LAYOUT_METHOD, beta=10.0, weight=1.0,
                      max_nodes=20_000)
    assert res.success is True
    assert res.unitary_check == "passed"
    assert info["layout_source"] == "SabreLayout reverse traversal"
    # The pipeline must NOT overwrite this column's layout with QRoute's placement.
    qroute_layout = greedy_placement(
        DependencyDAG(prepare_circuit(circuit), commutative=False), device
    )
    assert res.l2p_init != tuple(qroute_layout)


# ---------------------------------------------------------------------------
# Configuration (d): an externally supplied layout
# ---------------------------------------------------------------------------

def test_qroute_honours_an_explicit_initial_layout(device, circuit) -> None:
    """Configuration (d): QRoute must start from the layout it is handed."""
    prepared = prepare_circuit(circuit)
    layout = sabre_reverse_traversal_layout(prepared, device, seed=42)

    res, info = route(circuit, device, method="A*-noise+comm", beta=10.0, weight=1.0,
                      max_nodes=20_000, initial_layout=layout)

    assert res.l2p_init == layout
    assert res.unitary_check == "passed"
    check_routing(info["problem"], res.l2p_init, res.ops)


def test_default_placement_is_unchanged_by_the_new_parameter(device, circuit) -> None:
    """Omitting initial_layout must leave placement selection exactly as it was.

    This is the regression guard: the parameter was added for (d) and must not alter
    any existing row.
    """
    expected = greedy_placement(
        DependencyDAG(prepare_circuit(circuit), commutative=False), device
    )
    res, _ = route(circuit, device, method="A*-noise+comm", beta=10.0, weight=1.0,
                   max_nodes=20_000)
    assert res.l2p_init == tuple(expected)

    explicit, _ = route(circuit, device, method="A*-noise+comm", beta=10.0, weight=1.0,
                        max_nodes=20_000, initial_layout=tuple(expected))
    assert explicit.swaps == res.swaps
    assert explicit.esp == res.esp


@pytest.mark.parametrize(
    "bad, message",
    [
        ((0, 1, 2), "entries but the circuit has"),
        ((0, 1, 2, 3, 4, 0), "two logical qubits to one physical qubit"),
        ((0, 1, 2, 3, 4, 999), "outside"),
    ],
)
def test_malformed_initial_layout_is_rejected(device, circuit, bad, message) -> None:
    """A bad layout must raise, not route.

    Silently accepting one would surface either as a confusing failure much later or,
    worse, as a wrong result that still passed verification on a different circuit.
    """
    with pytest.raises(ValueError, match=message):
        route(circuit, device, method="A*-noise+comm", beta=10.0, weight=1.0,
              max_nodes=20_000, initial_layout=bad)
