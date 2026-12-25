"""t|ket> baseline: protocol, accounting and verification (docs/SABRE_COMPARISON_PLAN.md s10)."""

import pytest
from qiskit import QuantumCircuit

from candor.benchmarks import qaoa_maxcut, qft, random_cx
from candor.hardware import line, load_backend
from candor.pipeline import METHODS, TKET_METHODS, route
from candor.qiskit_bench import PROGRAM_SWAP
from candor.verify import check_states_transpiled, check_unitary_transpiled

pytest.importorskip("pytket")

CIRCUITS = {
    "qaoa_8": lambda: qaoa_maxcut(8, p=1, degree=3, seed=2),
    "qft_5": lambda: qft(5),
    "rand_6_s1000": lambda: random_cx(6, depth=6, seed=1000),
    "rand_8_s1002": lambda: random_cx(8, depth=6, seed=1002),
}


@pytest.fixture(scope="module")
def hw():
    return load_backend("synthetic")


@pytest.fixture(scope="module")
def runs(hw):
    return {(name, m): route(build(), hw, method=m, beta=10.0)
            for name, build in CIRCUITS.items() for m in TKET_METHODS}


def names(circuit):
    return [(i.operation.name, i.operation.label == PROGRAM_SWAP) for i in circuit.data]


def test_not_in_the_default_registry():
    assert not set(TKET_METHODS) & set(METHODS)


def test_every_run_is_verified(runs):
    for key, (res, info) in runs.items():
        if res.unitary_check != "passed":
            status = check_states_transpiled(info["circ"], info["routed_qc"],
                                             res.l2p_init, res.l2p_final)
            assert status.verified, (key, status.reason)


def test_layout_is_candors_where_it_should_be(runs):
    for (name, method), (res, info) in runs.items():
        if TKET_METHODS[method][0]:
            assert res.l2p_init == tuple(info["l2p0"]), (name, method)


def test_only_swaps_and_bridges_are_added(runs):
    for key, (res, info) in runs.items():
        before, after = len(info["circ"].data), len(info["routed_qc"].data)
        # A BRIDGE is four CXs in place of one.
        assert after - before == res.swaps + 3 * info["bridges"], key


def test_bridges_only_where_allowed(runs):
    assert all(info["bridges"] == 0 for (_, m), (_, info) in runs.items() if m == "TKET-swap")
    assert runs["rand_6_s1000", "TKET-bridge"][1]["bridges"] > 0


def test_a_circuits_own_swaps_are_not_counted():
    qc = QuantumCircuit(3)
    qc.swap(0, 1)
    qc.cx(1, 2)
    res, info = route(qc, line(3), method="TKET-swap", beta=10.0, placement="trivial")
    assert res.swaps == 0 and names(info["routed_qc"]).count(("swap", True)) == 1


def test_repeat_runs_are_identical(runs, hw):
    for method in TKET_METHODS:
        res, info = route(CIRCUITS["rand_8_s1002"](), hw, method=method, beta=10.0)
        first, first_info = runs["rand_8_s1002", method]
        assert (res.l2p_init, res.ops) == (first.l2p_init, first.ops)
        assert names(info["routed_qc"]) == names(first_info["routed_qc"])


@pytest.mark.parametrize("check", [check_unitary_transpiled, check_states_transpiled])
def test_the_checks_can_fail(runs, check):
    res, info = runs["rand_6_s1000", "TKET-swap"]
    broken = info["routed_qc"].copy()
    del broken.data[next(i for i, x in enumerate(broken.data) if x.operation.name == "cx")]
    good = check(info["circ"], info["routed_qc"], res.l2p_init, res.l2p_final)
    bad = check(info["circ"], broken, res.l2p_init, res.l2p_final)
    assert good.verified and bad.checked and not bad.equivalent
