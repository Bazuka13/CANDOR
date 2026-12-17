"""Routing Legality and Unitary Operator Equivalence Verification.

Provides correctness checks for a routed schedule:

1. Legality (`check_routing`):
   - Every SWAP occurs along an existing physical hardware coupler.
   - Two-qubit gates execute only between currently adjacent physical qubits.
   - No gate executes before all its DAG predecessors have completed.
   - Every gate in the circuit is executed exactly once.

2. Unitary equivalence (`check_unitary`):
   - Reconstructs the 2^n x 2^n operator of the scheduled circuit and checks
     U_routed == U_original * exp(i * phi), i.e. that out-of-order execution
     permitted by the commutation rules preserved program semantics.

Both report failure by raising a `VerificationError` subclass, never with a bare
`assert`. Asserts are removed from the bytecode under `python -O`, which turned
every check in this module into a silent no-op at v0.1-baseline (KNOWN_ISSUES K-1).

`check_unitary` returns a `UnitaryCheckStatus` rather than a bool, so that a
circuit too large to check is reported as *skipped* and is never mistaken for a
circuit that passed (KNOWN_ISSUES K-6).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List, Optional, Tuple

from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator

from .problem import RoutingProblem

DEFAULT_MAX_UNITARY_QUBITS = 10


class VerificationError(Exception):
    """Base class for every correctness-check failure raised by this module."""


class RoutingLegalityError(VerificationError):
    """A routed schedule violates a hardware, dependency, or completeness constraint."""


class UnitaryEquivalenceError(VerificationError):
    """A routed schedule does not preserve the original circuit's unitary."""


@dataclass(frozen=True)
class UnitaryCheckStatus:
    """Outcome of a unitary equivalence check.

    Attributes:
        checked: True only if the operators were actually constructed and compared.
        equivalent: True/False when checked; None when the check was skipped.
        reason: Human-readable explanation, used for reporting and CSV columns.
    """

    checked: bool
    equivalent: Optional[bool]
    reason: str = ""

    @property
    def skipped(self) -> bool:
        """True when the check did not run at all."""
        return not self.checked

    @property
    def verified(self) -> bool:
        """True only for a check that ran and passed. A skipped check is not verified."""
        return self.checked and self.equivalent is True

    @property
    def label(self) -> str:
        """Short status string for results tables: 'passed', 'failed' or 'skipped'."""
        if not self.checked:
            return "skipped"
        return "passed" if self.equivalent else "failed"

    def __bool__(self) -> bool:
        """Truthy only when the check ran and passed.

        A skipped check is falsey on purpose: `if check_unitary(...)` must not
        read as success for a circuit nobody checked.
        """
        return self.verified


def check_routing(
    problem: RoutingProblem,
    l2p0: Tuple[int, ...],
    ops: List[Tuple[Any, ...]],
) -> None:
    """Validate physical legality of a routed schedule.

    Raises:
        RoutingLegalityError: if any hardware constraint, dependency order, or
            execution completeness condition is violated.
    """
    hw, dag = problem.hw, problem.dag
    l2p = list(l2p0)
    p2l = {p: q for q, p in enumerate(l2p)}
    done = 0

    for op in ops:
        if op[0] == "swap":
            _, u, v = op
            if not hw.has_edge(u, v):
                raise RoutingLegalityError(
                    f"Illegal SWAP on non-existent hardware coupler {(u, v)}."
                )
            qu, qv = p2l.pop(u, None), p2l.pop(v, None)
            if qu is not None:
                p2l[v] = qu
                l2p[qu] = v
            if qv is not None:
                p2l[u] = qv
                l2p[qv] = u
        else:
            _, gi, phys = op
            g = dag.gates[gi]
            expected_phys = tuple(l2p[q] for q in g.qubits)
            if expected_phys != tuple(phys):
                raise RoutingLegalityError(
                    f"Gate {gi} ({g.name}) scheduled on physical qubits {tuple(phys)}, "
                    f"expected {expected_phys}."
                )
            if g.is2q and not hw.has_edge(*phys):
                raise RoutingLegalityError(
                    f"Gate {gi} ({g.name}) executed across non-adjacent physical "
                    f"qubits {tuple(phys)}."
                )
            if (dag.pred_mask[gi] & ~done) != 0:
                raise RoutingLegalityError(
                    f"Gate {gi} ({g.name}) scheduled before its DAG dependency "
                    "constraints were satisfied."
                )
            if (done >> gi) & 1:
                raise RoutingLegalityError(f"Gate {gi} scheduled multiple times.")
            done |= 1 << gi

    if done != (1 << dag.n_gates) - 1:
        missing = [gi for gi in range(dag.n_gates) if not ((done >> gi) & 1)]
        raise RoutingLegalityError(
            f"Incomplete schedule: {len(missing)} of {dag.n_gates} circuit gates were "
            f"never executed (first missing: gate {missing[0]})."
        )


def check_unitary(
    circ: QuantumCircuit,
    problem: RoutingProblem,
    ops: List[Tuple[Any, ...]],
    max_qubits: int = DEFAULT_MAX_UNITARY_QUBITS,
) -> UnitaryCheckStatus:
    """Check that the scheduled gate reordering preserves the circuit's unitary.

    Reconstructs the logical gate execution sequence and compares full operators.

    Args:
        circ: Original logical input circuit.
        problem: Active RoutingProblem containing the DAG.
        ops: Routed operation schedule.
        max_qubits: Qubit ceiling for the 2^n matrix comparison. Above this the
            check is *skipped* and reported as such; it is never reported as
            passing.

    Returns:
        UnitaryCheckStatus. Use `.verified` (or truthiness) to ask whether the
        schedule was actually proved equivalent, and `.skipped` to detect a
        circuit that was too large to check.
    """
    if circ.num_qubits > max_qubits:
        return UnitaryCheckStatus(
            checked=False,
            equivalent=None,
            reason=(
                f"skipped: circuit has {circ.num_qubits} qubits, above the "
                f"{max_qubits}-qubit ceiling for the 2^n operator comparison"
            ),
        )

    dag = problem.dag
    reconstructed = QuantumCircuit(circ.num_qubits)

    for op in ops:
        if op[0] == "gate":
            g = dag.gates[op[1]]
            reconstructed.append(g.op, list(g.qubits))

    equivalent = bool(Operator(circ).equiv(Operator(reconstructed)))
    return UnitaryCheckStatus(
        checked=True,
        equivalent=equivalent,
        reason=(
            f"compared {circ.num_qubits}-qubit operators: "
            f"{'equivalent up to global phase' if equivalent else 'NOT equivalent'}"
        ),
    )
