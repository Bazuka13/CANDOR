"""Verification of the Qiskit routing path (KNOWN_ISSUES K-7, K-9, K-18).

At v0.1-baseline `route()` returned early for every `qiskit_*` method, before
any legality or unitary check ran. Once the `unitary_check` column existed this
became plainly visible: every Qiskit row read ``not-run`` while every A* row
read ``passed``, so any table comparing them compared a verified result against
an unverified one (K-18).

Qiskit results cannot use `check_routing` / `check_unitary`: their ops carry no
DAG gate index, and the transpiled circuit spans the whole 68-qubit device, so
its full operator is 2^68. These tests cover the two replacements,
`check_physical_circuit` and `check_unitary_transpiled`, and the fair-protocol
wiring in `route()`.

Every test here fails against v0.1-baseline.
"""

from __future__ import annotations

import pytest
from qiskit import QuantumCircuit, transpile
from qiskit.quantum_info import Statevector

from qroute.benchmarks import SUITE
from qroute.circuit import DependencyDAG, prepare_circuit
from qroute.hardware import load_backend
from qroute.pipeline import METHODS, build_routed_circuit, route
from qroute.placement import greedy_placement
from qroute.qiskit_bench import _build_coupling_map, qiskit_route
from qroute.verify import (
    RoutingLegalityError,
    UnitaryEquivalenceError,
    _full_layout_permutation,
    _permutation_circuit,
    check_physical_circuit,
    check_unitary_transpiled,
)

# Circuits small enough that the 2^n operator comparison runs rather than skips.
SMALL_CIRCUITS = ["qaoa_6", "qft_5", "ghz_8", "rand_8"]

# Every method that goes through Qiskit's transpiler.
QISKIT_METHODS = ["Qiskit-Sabre", "Qiskit-Sabre-L1", "Qiskit-Lookahead-L1"]


@pytest.fixture(scope="module")
def hw():
    return load_backend("synthetic")


def _placement(circ, hardware):
    prepared = prepare_circuit(circ)
    dag = DependencyDAG(prepared, commutative=False)
    return prepared, tuple(greedy_placement(dag, hardware))


# --------------------------------------------------------------------------
# _permutation_circuit: the convention must be unambiguous, not assumed.
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "destination",
    [
        [0, 1, 2],
        [1, 0, 2],
        [1, 2, 0],
        [2, 0, 1],
        [2, 1, 0],
        [3, 2, 1, 0],
        [1, 2, 3, 0],
    ],
)
def test_permutation_circuit_moves_content_where_it_claims(destination) -> None:
    """``destination[a] = b`` must mean: content at a ends up at b."""
    width = len(destination)
    for source in range(width):
        qc = QuantumCircuit(width)
        qc.x(source)  # mark position `source`
        qc = qc.compose(_permutation_circuit(width, destination))

        sv = Statevector.from_instruction(qc)
        excited = [q for q in range(width) if sv.probabilities([q])[1] > 0.5]

        assert excited == [destination[source]], (
            f"destination={destination}: content placed at {source} ended at "
            f"{excited}, expected [{destination[source]}]"
        )


def test_permutation_circuit_identity_emits_no_swaps() -> None:
    qc = _permutation_circuit(4, [0, 1, 2, 3])
    assert len(qc.data) == 0, "identity permutation should need no SWAPs"


# --------------------------------------------------------------------------
# check_physical_circuit: legality on a materialized circuit.
# --------------------------------------------------------------------------


def test_physical_check_rejects_a_gate_on_a_missing_coupler(hw) -> None:
    qc = QuantumCircuit(hw.n)
    non_edge = next(
        (u, v)
        for u in range(hw.n)
        for v in range(u + 1, hw.n)
        if not hw.has_edge(u, v)
    )
    qc.cx(*non_edge)

    with pytest.raises(RoutingLegalityError) as exc:
        check_physical_circuit(qc, hw, label="deliberately-illegal")
    assert "does not couple" in str(exc.value)
    assert "deliberately-illegal" in str(exc.value)


def test_physical_check_rejects_a_swap_on_a_missing_coupler(hw) -> None:
    """A SWAP is a two-qubit gate and needs a real coupler like any other."""
    qc = QuantumCircuit(hw.n)
    non_edge = next(
        (u, v)
        for u in range(hw.n)
        for v in range(u + 1, hw.n)
        if not hw.has_edge(u, v)
    )
    qc.swap(*non_edge)

    with pytest.raises(RoutingLegalityError):
        check_physical_circuit(qc, hw, label="illegal-swap")


def test_physical_check_rejects_a_circuit_wider_than_the_device(hw) -> None:
    qc = QuantumCircuit(hw.n + 1)
    with pytest.raises(RoutingLegalityError) as exc:
        check_physical_circuit(qc, hw, label="too-wide")
    assert str(hw.n) in str(exc.value)


def test_physical_check_accepts_single_qubit_gates_anywhere(hw) -> None:
    qc = QuantumCircuit(hw.n)
    qc.h(0)
    qc.x(hw.n - 1)
    check_physical_circuit(qc, hw, label="single-qubit-only")  # must not raise


@pytest.mark.parametrize("cname", SMALL_CIRCUITS)
@pytest.mark.parametrize("routing_method", ["sabre", "lookahead", "basic"])
def test_physical_check_accepts_real_transpiler_output(hw, cname, routing_method) -> None:
    """Qiskit's own output must pass the legality check we apply to it."""
    prepared, l2p0 = _placement(SUITE[cname](), hw)
    transpiled = transpile(
        prepared,
        coupling_map=_build_coupling_map(hw),
        initial_layout=list(l2p0),
        routing_method=routing_method,
        optimization_level=0,
        seed_transpiler=42,
    )
    check_physical_circuit(transpiled, hw, label=routing_method)  # must not raise


# --------------------------------------------------------------------------
# check_unitary_transpiled: equivalence with the layout permutation undone.
# --------------------------------------------------------------------------


@pytest.mark.parametrize("cname", SMALL_CIRCUITS)
@pytest.mark.parametrize("routing_method", ["sabre", "lookahead"])
def test_transpiled_unitary_check_passes_for_correct_routing(
    hw, cname, routing_method
) -> None:
    prepared, l2p0 = _placement(SUITE[cname](), hw)
    res, info = qiskit_route(
        prepared,
        hw,
        routing_method=routing_method,
        initial_layout=list(l2p0),
        optimization_level=0,
    )
    status = check_unitary_transpiled(
        prepared, info["routed_qc"], res.l2p_init, res.l2p_final
    )
    assert status.checked, f"check was skipped: {status.reason}"
    assert status.verified, f"correct routing reported as not equivalent: {status.reason}"
    assert status.label == "passed"


@pytest.mark.parametrize("cname", SMALL_CIRCUITS)
def test_transpiled_unitary_check_catches_a_corrupted_circuit(hw, cname) -> None:
    """The check must be able to fail, or it proves nothing.

    An extra X gate on a used physical qubit changes the semantics without
    changing legality, so only the operator comparison can catch it.
    """
    prepared, l2p0 = _placement(SUITE[cname](), hw)
    res, info = qiskit_route(
        prepared, hw, routing_method="sabre",
        initial_layout=list(l2p0), optimization_level=0,
    )

    corrupted = info["routed_qc"].copy()
    corrupted.x(res.l2p_final[0])

    status = check_unitary_transpiled(
        prepared, corrupted, res.l2p_init, res.l2p_final
    )
    assert status.checked, f"check was skipped: {status.reason}"
    assert not status.verified, "a corrupted circuit was reported as equivalent"
    assert status.label == "failed"


def test_transpiled_unitary_check_skips_above_the_ceiling_rather_than_passing(hw) -> None:
    """Above the ceiling the status must be 'skipped', never 'passed' (K-6)."""
    prepared, l2p0 = _placement(SUITE["qaoa_6"](), hw)
    res, info = qiskit_route(
        prepared, hw, routing_method="sabre",
        initial_layout=list(l2p0), optimization_level=0,
    )
    status = check_unitary_transpiled(
        prepared, info["routed_qc"], res.l2p_init, res.l2p_final, max_qubits=2
    )
    assert status.skipped
    assert status.equivalent is None
    assert status.label == "skipped"
    assert not status.verified, "a skipped check must never read as verified"
    assert not status, "a skipped status must be falsey"
    assert "ceiling" in status.reason


def test_transpiled_unitary_check_skips_on_an_incomplete_layout(hw) -> None:
    prepared, l2p0 = _placement(SUITE["qaoa_6"](), hw)
    res, info = qiskit_route(
        prepared, hw, routing_method="sabre",
        initial_layout=list(l2p0), optimization_level=0,
    )
    status = check_unitary_transpiled(prepared, info["routed_qc"], (), ())
    assert status.skipped
    assert status.label == "skipped"
    assert "layout incomplete" in status.reason


def test_full_layout_permutation_is_a_bijection_over_the_device(hw) -> None:
    """The filtered layout is not a bijection; the unfiltered one must be.

    LookaheadSwap swaps idle ancillas, so a permutation restricted to the
    logical qubits silently loses those moves and the comparison breaks.
    """
    prepared, l2p0 = _placement(SUITE["qaoa_6"](), hw)
    transpiled = transpile(
        prepared,
        coupling_map=_build_coupling_map(hw),
        initial_layout=list(l2p0),
        routing_method="lookahead",
        optimization_level=0,
        seed_transpiler=42,
    )
    perm = _full_layout_permutation(transpiled)
    assert len(perm) == hw.n, f"expected {hw.n} entries, got {len(perm)}"
    assert sorted(perm.keys()) == list(range(hw.n))
    assert sorted(perm.values()) == list(range(hw.n)), "permutation is not a bijection"


def test_full_layout_permutation_is_empty_without_a_layout() -> None:
    assert _full_layout_permutation(QuantumCircuit(3)) == {}


# --------------------------------------------------------------------------
# The pipeline: matched layouts and symmetric verification status.
# --------------------------------------------------------------------------


@pytest.mark.parametrize("cname", SMALL_CIRCUITS)
def test_sabre_receives_the_same_initial_layout_as_qroute(hw, cname) -> None:
    """K-9: the fair protocol hands Qiskit QRoute's placement, not its own."""
    _, l2p0 = _placement(SUITE[cname](), hw)
    res, _ = route(SUITE[cname](), hw, method="Qiskit-Sabre")
    assert tuple(res.l2p_init) == l2p0, (
        f"SABRE started from {tuple(res.l2p_init)} but QRoute was placed at {l2p0}; "
        "the comparison would measure layout selection, not routing"
    )


@pytest.mark.parametrize("cname", SMALL_CIRCUITS)
def test_level_1_sabre_is_labelled_separately(hw, cname) -> None:
    """Level 1 re-optimizes and picks its own layout, so it needs its own label."""
    res, info = route(SUITE[cname](), hw, method="Qiskit-Sabre-L1")
    assert res.method == "Qiskit-Sabre-L1"
    assert info["optimization_level"] == 1
    assert "chosen by Qiskit" in res.note


@pytest.mark.parametrize("cname", SMALL_CIRCUITS)
def test_fair_protocol_sabre_records_its_settings_in_the_note(hw, cname) -> None:
    res, info = route(SUITE[cname](), hw, method="Qiskit-Sabre")
    assert info["optimization_level"] == 0
    assert "optimization_level=0" in res.note
    assert "matched to QRoute" in res.note


@pytest.mark.parametrize("cname", SMALL_CIRCUITS)
@pytest.mark.parametrize("method", QISKIT_METHODS + ["QRoute-Randomized"])
def test_every_non_astar_method_reports_a_real_verification_status(
    hw, cname, method
) -> None:
    """K-7: these all used to return 'not-run'."""
    res, _ = route(SUITE[cname](), hw, method=method)
    assert res.success
    assert res.unitary_check != "not-run", (
        f"{method} on {cname} returned without being verified"
    )
    assert res.unitary_check in ("passed", "skipped"), (
        f"{method} on {cname} reported unitary_check={res.unitary_check!r}"
    )


@pytest.mark.parametrize("cname", SMALL_CIRCUITS)
def test_qroute_and_sabre_report_the_same_verification_status(hw, cname) -> None:
    """K-18: the headline comparison must not pit verified against unverified."""
    qroute_res, _ = route(SUITE[cname](), hw, method="A*-noise+comm")
    sabre_res, _ = route(SUITE[cname](), hw, method="Qiskit-Sabre")

    assert qroute_res.unitary_check == sabre_res.unitary_check, (
        f"{cname}: QRoute reports {qroute_res.unitary_check!r} but SABRE reports "
        f"{sabre_res.unitary_check!r}. A table placing these side by side would "
        "compare a verified result against an unverified one."
    )
    assert qroute_res.unitary_check == "passed"


def test_verification_can_be_disabled_but_then_reports_not_run(hw) -> None:
    """`verify=False` must not leave a stale 'passed' behind."""
    res, _ = route(SUITE["qaoa_6"](), hw, method="Qiskit-Sabre", verify=False)
    assert res.unitary_check == "not-run"


def test_unmatched_layout_is_still_reachable_for_measuring_the_confound(hw) -> None:
    """The confound must remain measurable, just not the default."""
    res, _ = route(
        SUITE["qaoa_6"](), hw, method="Qiskit-Sabre", match_qiskit_layout=False
    )
    assert "chosen by Qiskit" in res.note
    assert res.success


def test_unmatched_layout_at_level_0_cannot_be_verified_and_says_so(hw) -> None:
    """K-19: withholding the layout also costs verifiability.

    With `initial_layout=None` at optimization level 0 Qiskit falls back to a
    trivial layout (logical i -> physical i), which on heavy-hex is a poor
    placement. Routing it spreads the circuit over more physical qubits than
    the 2^n operator comparison can handle, so the result is reported as
    *skipped* rather than passed. The matched-layout protocol is therefore the
    only configuration of this pair that is both fair and verifiable.
    """
    matched, _ = route(SUITE["qaoa_6"](), hw, method="Qiskit-Sabre")
    unmatched, _ = route(
        SUITE["qaoa_6"](), hw, method="Qiskit-Sabre", match_qiskit_layout=False
    )

    assert matched.unitary_check == "passed"
    assert unmatched.unitary_check == "skipped", (
        "expected the unmatched run to be unverifiable at the 10-qubit ceiling; "
        f"got {unmatched.unitary_check!r}"
    )
    assert unmatched.swaps > matched.swaps, (
        "the trivial fallback layout should route worse than the matched one"
    )
    assert tuple(unmatched.l2p_init) == tuple(range(6)), (
        "expected Qiskit's trivial fallback layout"
    )


def test_a_broken_transpiler_result_raises_instead_of_being_recorded(
    hw, monkeypatch
) -> None:
    """A failed equivalence check must raise, not land in the CSV as a number."""
    import qroute.pipeline as pipeline
    from qroute.verify import UnitaryCheckStatus

    monkeypatch.setattr(
        pipeline,
        "check_unitary_transpiled",
        lambda *a, **k: UnitaryCheckStatus(
            checked=True, equivalent=False, reason="injected failure"
        ),
    )
    with pytest.raises(UnitaryEquivalenceError) as exc:
        route(SUITE["qaoa_6"](), hw, method="Qiskit-Sabre")
    assert "injected failure" in str(exc.value)


def test_every_registered_qiskit_method_is_mapped_to_a_pass_and_level() -> None:
    """A method in METHODS with no entry in _QISKIT_METHODS would KeyError."""
    from qroute.pipeline import _QISKIT_METHODS

    for name, (algo, _, _) in METHODS.items():
        if algo.startswith("qiskit_"):
            assert algo in _QISKIT_METHODS, (
                f"method {name!r} maps to algo {algo!r}, which has no pass/level entry"
            )


def test_routed_circuit_for_a_qiskit_method_is_the_transpiled_one(hw) -> None:
    res, info = route(SUITE["qaoa_6"](), hw, method="Qiskit-Sabre")
    qc = build_routed_circuit(res, info)
    assert qc is info["routed_qc"]
    check_physical_circuit(qc, hw, label="Qiskit-Sabre")


def test_lookahead_runs_at_level_1_only(hw) -> None:
    """K-21: LookaheadSwap at level 0 with a matched layout does not terminate.

    Measured on qaoa_8 / 68-qubit heavy-hex: 0.36s at level 1 with a free
    layout, versus >90s abandoned at level 0 with QRoute's layout. A matched
    layout forces Lookahead to search for more SWAPs, and its search cost grows
    steeply with that count.

    The method is therefore registered at level 1 and labelled '-L1', so it is
    never mistaken for a fair-protocol row. This test pins that wiring; without
    it, someone restoring level 0 would hang the benchmark instead of failing.
    """
    from qroute.pipeline import _QISKIT_METHODS

    assert "Qiskit-Lookahead" not in METHODS, (
        "an unlabelled 'Qiskit-Lookahead' implies the fair protocol, which it "
        "cannot run under"
    )
    assert "Qiskit-Lookahead-L1" in METHODS

    algo = METHODS["Qiskit-Lookahead-L1"][0]
    pass_name, level = _QISKIT_METHODS[algo]
    assert pass_name == "lookahead"
    assert level == 1, (
        f"LookaheadSwap is registered at optimization level {level}. At level 0 "
        "with a matched layout it does not terminate in usable time (K-21)."
    )


def test_only_sabre_runs_under_the_fair_protocol(hw) -> None:
    """Only SABRE runs the fair protocol, in one or another of its configurations.

    Qiskit 2.x has no randomized router (K-8), and Lookahead cannot run the fair
    protocol (K-21). Every other Qiskit column is a labelled level-1 reference.

    Two SABRE configurations now run at level 0: 'Qiskit-Sabre', which takes
    Qiskit's level-0 preset as it comes and so routes with heuristic='basic', and
    'Qiskit-Sabre-L0-decay', which pins heuristic='decay', and
    'Qiskit-Sabre-L0-ownlayout', which keeps level 0 but hands SABRE its own
    reverse-traversal layout instead of QRoute's. Together they separate the
    layout, the optimization passes and the heuristic
    (docs/SABRE_COMPARISON_PLAN.md). All three are SABRE; no other router joins them.

    Only the first two match QRoute's layout, so only those two are the fair protocol
    in the strict sense; (c) is listed here because it too runs at level 0.
    """
    from qroute.pipeline import _QISKIT_METHODS

    fair = sorted(
        name
        for name, (algo, _, _) in METHODS.items()
        if algo.startswith("qiskit_") and _QISKIT_METHODS[algo][1] == 0
    )
    assert fair == [
        "Qiskit-Sabre",
        "Qiskit-Sabre-L0-decay",
        "Qiskit-Sabre-L0-ownlayout",
    ], f"expected SABRE to be the only level-0 Qiskit router, got {fair}"
    # The guard that matters: a fair-protocol column must be a SABRE column.
    for name in fair:
        assert name.startswith("Qiskit-Sabre"), (
            f"{name} runs the fair protocol but is not a SABRE configuration"
        )

    for name, (algo, _, _) in METHODS.items():
        if algo.startswith("qiskit_") and _QISKIT_METHODS[algo][1] != 0:
            assert name.endswith("-L1"), (
                f"{name} does not run the fair protocol and must be labelled -L1"
            )
