"""Regression tests for verification enforcement (KNOWN_ISSUES K-1, K-6).

K-1: legality and unitary checks must raise explicit exceptions, not bare
     `assert`, so that they survive `python -O`. Under `-O` the interpreter
     strips assert statements, which silently turned every correctness
     guarantee into a no-op at v0.1-baseline.

K-6: `check_unitary` must report an explicit "skipped" status for circuits
     above its qubit ceiling, so a skipped check is never counted as verified.
"""

from __future__ import annotations

import subprocess
import sys
import textwrap
from pathlib import Path

import pytest
from qiskit import QuantumCircuit

from qroute import heavy_hex, line, route
from qroute.circuit import DependencyDAG, prepare_circuit
from qroute.placement import trivial_placement
from qroute.problem import RoutingProblem
from qroute.verify import (
    RoutingLegalityError,
    UnitaryCheckStatus,
    UnitaryEquivalenceError,
    VerificationError,
    check_routing,
    check_unitary,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def _illegal_schedule():
    """Build a problem plus a schedule that runs a CX across non-adjacent qubits."""
    hw = line(5, seed=0)
    qc = QuantumCircuit(5)
    qc.cx(0, 4)
    prepared = prepare_circuit(qc)
    dag = DependencyDAG(prepared, commutative=False)
    problem = RoutingProblem(hw, dag, beta=0.0)
    l2p0 = trivial_placement(dag, hw)
    return problem, l2p0, [("gate", 0, (0, 4))]


# --------------------------------------------------------------------------
# K-1: explicit exceptions
# --------------------------------------------------------------------------


def test_check_routing_raises_explicit_exception_not_assertion() -> None:
    """An illegal schedule must raise RoutingLegalityError, not AssertionError."""
    problem, l2p0, ops = _illegal_schedule()

    with pytest.raises(RoutingLegalityError) as excinfo:
        check_routing(problem, l2p0, ops)

    # AssertionError must not be in the chain: it would vanish under -O.
    assert not isinstance(excinfo.value, AssertionError)
    assert "non-adjacent" in str(excinfo.value)


def test_routing_legality_error_is_a_verification_error() -> None:
    """Callers must be able to catch every verification failure with one type."""
    assert issubclass(RoutingLegalityError, VerificationError)
    assert issubclass(UnitaryEquivalenceError, VerificationError)
    assert not issubclass(VerificationError, AssertionError)


def test_incomplete_schedule_is_rejected() -> None:
    """A schedule that executes no gates at all must be rejected explicitly."""
    problem, l2p0, _ = _illegal_schedule()

    with pytest.raises(RoutingLegalityError, match="Incomplete schedule"):
        check_routing(problem, l2p0, [])


def test_duplicate_gate_execution_is_rejected() -> None:
    """Executing the same gate twice must be rejected explicitly."""
    hw = line(5, seed=0)
    qc = QuantumCircuit(5)
    qc.cx(0, 1)
    prepared = prepare_circuit(qc)
    dag = DependencyDAG(prepared, commutative=False)
    problem = RoutingProblem(hw, dag, beta=0.0)
    l2p0 = trivial_placement(dag, hw)

    ops = [("gate", 0, (l2p0[0], l2p0[1])), ("gate", 0, (l2p0[0], l2p0[1]))]
    with pytest.raises(RoutingLegalityError, match="multiple times"):
        check_routing(problem, l2p0, ops)


def test_swap_on_missing_coupler_is_rejected() -> None:
    """A SWAP on a non-existent hardware coupler must be rejected explicitly."""
    problem, l2p0, _ = _illegal_schedule()

    with pytest.raises(RoutingLegalityError, match="coupler"):
        check_routing(problem, l2p0, [("swap", 0, 4)])


def test_legality_check_still_enforced_under_python_O() -> None:
    """The whole point of K-1: verification must survive `python -O`.

    Run in a subprocess because -O is an interpreter-level flag.
    """
    script = textwrap.dedent(
        f"""
        import sys
        sys.path.insert(0, {str(REPO_ROOT)!r})
        from qiskit import QuantumCircuit
        from qroute import line
        from qroute.circuit import DependencyDAG, prepare_circuit
        from qroute.placement import trivial_placement
        from qroute.problem import RoutingProblem
        from qroute.verify import RoutingLegalityError, check_routing

        # Explicit raise, not an assert: inside this subprocess -O would strip an
        # assert, so the guard that proves we are really running under -O has to
        # be a real statement.
        if __debug__:
            raise SystemExit("subprocess was not started with -O")

        hw = line(5, seed=0)
        qc = QuantumCircuit(5)
        qc.cx(0, 4)
        prepared = prepare_circuit(qc)
        dag = DependencyDAG(prepared, commutative=False)
        problem = RoutingProblem(hw, dag, beta=0.0)
        l2p0 = trivial_placement(dag, hw)

        try:
            check_routing(problem, l2p0, [("gate", 0, (0, 4))])
        except RoutingLegalityError:
            print("REJECTED")
        else:
            print("ACCEPTED")
        """
    )
    proc = subprocess.run(
        [sys.executable, "-I", "-O", "-c", script],
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert proc.returncode == 0, proc.stderr
    assert "REJECTED" in proc.stdout, (
        "Illegal schedule accepted under -O: verification is still assert-based.\n"
        f"stdout={proc.stdout!r} stderr={proc.stderr[-500:]!r}"
    )


def test_pipeline_raises_on_unitary_mismatch(monkeypatch) -> None:
    """pipeline.route() must raise UnitaryEquivalenceError, not assert."""
    import qroute.pipeline as pipeline

    def _always_mismatch(*args, **kwargs):
        return UnitaryCheckStatus(checked=True, equivalent=False, reason="forced by test")

    monkeypatch.setattr(pipeline, "check_unitary", _always_mismatch)

    with pytest.raises(UnitaryEquivalenceError):
        route(QuantumCircuit(3), heavy_hex(2, 2, seed=1), "A*-hop", verify=True)


# --------------------------------------------------------------------------
# K-6: explicit skipped status
# --------------------------------------------------------------------------


def test_check_unitary_reports_checked_for_small_circuit() -> None:
    """A circuit within the ceiling must come back as actually checked."""
    hw = line(5, seed=0)
    qc = QuantumCircuit(5)
    qc.cx(0, 1)
    prepared = prepare_circuit(qc)
    dag = DependencyDAG(prepared, commutative=False)
    problem = RoutingProblem(hw, dag, beta=0.0)
    l2p0 = trivial_placement(dag, hw)

    status = check_unitary(prepared, problem, [("gate", 0, (l2p0[0], l2p0[1]))])

    assert status.checked is True
    assert status.equivalent is True
    assert bool(status) is True


def test_check_unitary_reports_skipped_above_ceiling() -> None:
    """Above max_qubits the result must say 'skipped', never a bare True."""
    qc = QuantumCircuit(12)
    qc.cx(0, 1)
    prepared = prepare_circuit(qc)
    dag = DependencyDAG(prepared, commutative=False)
    hw = heavy_hex(3, 3, seed=0)
    problem = RoutingProblem(hw, dag, beta=0.0)

    status = check_unitary(prepared, problem, [], max_qubits=10)

    assert status.checked is False, "a skipped check must not be reported as checked"
    assert status.skipped is True
    assert "12" in status.reason and "10" in status.reason
    # A skipped check must not read as a passing check.
    assert status.equivalent is None


def test_skipped_unitary_check_is_not_counted_as_verified() -> None:
    """A skipped status must be falsey for 'was this verified?' purposes."""
    qc = QuantumCircuit(12)
    prepared = prepare_circuit(qc)
    dag = DependencyDAG(prepared, commutative=False)
    problem = RoutingProblem(heavy_hex(3, 3, seed=0), dag, beta=0.0)

    status = check_unitary(prepared, problem, [], max_qubits=10)
    assert not status.verified
