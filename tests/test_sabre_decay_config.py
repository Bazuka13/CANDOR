"""Pins configuration (b-decay): SabreSwap at level 0 with heuristic="decay".

Qiskit's optimization-level-0 preset instantiates `SabreSwap` with
`heuristic="basic"`, and its level-1 preset uses `heuristic="decay"` (verified by
pass-manager introspection; see `results/sabre_matrix/pass_config_check.txt`). So the
fair-protocol column `Qiskit-Sabre` differs from `Qiskit-Sabre-L1` in the routing
heuristic as well as in the initial layout and Qiskit's optimization passes. Only the
layout was an intended part of the fairness design.

`Qiskit-Sabre-L0-decay` holds the heuristic at "decay" while keeping level 0 and the
matched layout, so the three factors can be separated
(`docs/SABRE_COMPARISON_PLAN.md`, configuration (b-decay)).

These tests exist so that a later change cannot silently alter which heuristic the
column uses, which would make the comparison meaningless without any test failing.
"""

from __future__ import annotations

import pytest
from qiskit.transpiler.passes import SabreSwap

from candor.benchmarks import qaoa_maxcut
from candor.circuit import DependencyDAG, prepare_circuit
from candor.hardware import heavy_hex
from candor.pipeline import METHODS, route
from candor.placement import greedy_placement
from candor.qiskit_bench import (
    SABRE_DECAY_HEURISTIC,
    SABRE_DECAY_TRIALS,
    _build_coupling_map,
    build_sabre_decay_pass_manager,
    qiskit_sabre_decay_route,
)
from candor.verify import check_physical_circuit, check_unitary_transpiled

METHOD = "Qiskit-Sabre-L0-decay"


@pytest.fixture(scope="module")
def device():
    """The benchmark device: 68-qubit heavy-hex, calibration sample 0."""
    return heavy_hex(3, 3, seed=0)


@pytest.fixture(scope="module")
def circuit():
    return qaoa_maxcut(6, p=1, degree=3, seed=1)


def _dag(prepared):
    """The dependency DAG the pipeline builds for a Qiskit baseline.

    `commutative=False` because the Qiskit columns carry no commutation relaxation
    (their METHODS entry sets it False), so the placement under test is exactly the
    one the pipeline would hand the router.
    """
    return DependencyDAG(prepared, commutative=False)


def _sabre_passes(pass_manager):
    """Every SabreSwap instance reachable in a pass manager's routing stage."""
    found = []

    def walk(obj, depth=0):
        if obj is None or depth > 12:
            return
        if isinstance(obj, SabreSwap):
            found.append(obj)
            return
        tasks = getattr(obj, "_tasks", None)
        if tasks is None:
            tasks = getattr(obj, "tasks", None)
        if tasks is not None:
            for task in tasks:
                walk(task, depth + 1)
        elif isinstance(obj, (list, tuple)):
            for task in obj:
                walk(task, depth + 1)

    walk(pass_manager.routing)
    return found


def test_method_is_registered() -> None:
    """The column must be in the registry, or no benchmark run can produce it."""
    assert METHOD in METHODS
    algo, commutation, noise_aware = METHODS[METHOD]
    assert algo == "qiskit_sabre_l0_decay"
    # It is a Qiskit baseline, so neither CANDOR mechanism applies to it.
    assert commutation is False
    assert noise_aware is False


def test_pass_manager_uses_the_decay_heuristic(device) -> None:
    """The routing pass must be SabreSwap with heuristic 'decay', not 'basic'.

    This is the whole point of the configuration. If Qiskit's preset is ever taken
    unchanged, the heuristic silently reverts to 'basic' and the column stops
    measuring what it claims to measure.
    """
    cm = _build_coupling_map(device)
    pm = build_sabre_decay_pass_manager(cm, seed=1234)

    passes = _sabre_passes(pm)
    assert len(passes) == 1, f"expected exactly one SabreSwap, found {len(passes)}"
    assert passes[0].heuristic == "decay"
    assert passes[0].heuristic == SABRE_DECAY_HEURISTIC
    assert passes[0].trials == SABRE_DECAY_TRIALS == 5


def test_default_level_zero_preset_would_use_basic(device) -> None:
    """Records the behaviour this configuration exists to work around.

    If a future Qiskit release changes the level-0 preset to use 'decay', this test
    fails and the separate configuration is no longer needed.
    """
    from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

    cm = _build_coupling_map(device)
    preset = generate_preset_pass_manager(
        optimization_level=0, coupling_map=cm, routing_method="sabre", seed_transpiler=1234
    )
    passes = _sabre_passes(preset)
    assert passes, "level-0 preset has no SabreSwap pass"
    assert passes[0].heuristic == "basic"


def test_layout_equals_candor_placement(device, circuit) -> None:
    """The pinned layout must be exactly CANDOR's placement, not Qiskit's own.

    A mismatch here reintroduces the layout confound the fair protocol removes.
    """
    prepared = prepare_circuit(circuit)
    placement = greedy_placement(_dag(prepared), device)

    res, info = qiskit_sabre_decay_route(
        prepared, device, beta=10.0, seed=1234, initial_layout=list(placement)
    )

    assert info["initial_layout"] == tuple(placement)
    assert res.l2p_init == tuple(placement)
    assert info["optimization_level"] == 0
    assert info["sabre_heuristic"] == "decay"


def test_routed_circuit_is_legal_and_equivalent(device, circuit) -> None:
    """Legality on the coupling map, and semantics up to the final permutation.

    `check_routing` is deliberately NOT used here. It validates a CANDOR op
    schedule against the dependency DAG, and a Qiskit-produced result carries no DAG
    gate indices to look up, as `check_physical_circuit`'s own docstring records
    (KNOWN_ISSUES K-7). `check_physical_circuit` is the legality check for routers
    that emit a finished QuantumCircuit, and `check_unitary_transpiled` is its
    semantic counterpart.
    """
    prepared = prepare_circuit(circuit)
    placement = greedy_placement(_dag(prepared), device)

    res, info = qiskit_sabre_decay_route(
        prepared, device, beta=10.0, seed=1234, initial_layout=list(placement)
    )

    # Raises RoutingLegalityError if any two-qubit op sits on an uncoupled pair.
    check_physical_circuit(info["routed_qc"], device, label=METHOD)

    status = check_unitary_transpiled(prepared, info["routed_qc"], res.l2p_init, res.l2p_final)
    assert status.checked, "6-qubit circuit is under the ceiling and must be checked"
    assert status.equivalent, f"routed circuit is not equivalent: {status.reason}"


def test_result_is_deterministic_for_a_fixed_seed(device, circuit) -> None:
    """Two runs at the same seed must agree on every reported quantity.

    Without this, a SWAP-count difference between configurations could be trial
    noise rather than a real effect.
    """
    prepared = prepare_circuit(circuit)
    placement = list(greedy_placement(_dag(prepared), device))

    first_res, first_info = qiskit_sabre_decay_route(
        prepared, device, beta=10.0, seed=1234, initial_layout=placement
    )
    second_res, second_info = qiskit_sabre_decay_route(
        prepared, device, beta=10.0, seed=1234, initial_layout=placement
    )

    assert first_res.swaps == second_res.swaps
    assert first_res.esp == second_res.esp
    assert first_res.swap_cost == second_res.swap_cost
    assert first_res.l2p_init == second_res.l2p_init
    assert first_res.l2p_final == second_res.l2p_final
    assert first_info["depth"] == second_info["depth"]
    assert first_info["routed_qc"].count_ops() == second_info["routed_qc"].count_ops()


def test_route_through_the_pipeline_is_verified(device, circuit) -> None:
    """The column must come back verified, like every other method.

    A results table must never place a verified row beside an unverified one
    (KNOWN_ISSUES K-7).
    """
    res, info = route(circuit, device, method=METHOD, beta=10.0, weight=1.0, max_nodes=20_000)

    assert res.method == METHOD
    assert res.success is True
    assert res.fallback is False
    assert res.unitary_check == "passed"
    assert info["optimization_level"] == 0
    assert info["sabre_heuristic"] == "decay"
    # The pipeline pins the matched layout for every level-0 Qiskit column.
    assert info["qiskit_initial_layout"] is not None
