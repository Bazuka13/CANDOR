"""Quantum Circuit Preparation and Commutativity-Aware Dependency DAG.

This module converts a Qiskit QuantumCircuit into an internal gate sequence and
constructs a Directed Acyclic Graph (DAG) that encodes quantum execution dependencies.

Key Innovation:
Traditional quantum compilers enforce strict sequential program order: if gate B
follows gate A on the same qubit, gate B cannot execute until gate A has settled.
However, if gates A and B commute algebraically ([A, B] = AB - BA = 0), they can be
safely reordered without altering the mathematical unitary transformation or measurement
probabilities.

Commutation Rules Implemented:
1. Z-Basis Commutation: Any two gates diagonal in the computational Z-basis commute:
   [RZ(theta), CZ] = 0, [CZ, CZ] = 0, [RZZ(theta), CZ] = 0, [P, CZ] = 0.
2. X-Basis Commutation: Pure X-type operations on independent bases commute:
   [RX(theta), X] = 0, [SX, X] = 0.
3. Control-Target Independence: A CNOT control is diagonal (Z-type), so it commutes
   with control-side Z-rotations and target-side X-rotations.
"""

from __future__ import annotations
from dataclasses import dataclass
from math import pi
from typing import Dict, List, Optional, Set, Tuple

from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import RZZGate

# Gate classification by computational action basis
_Z1 = {"z", "s", "sdg", "t", "tdg", "rz", "p", "u1", "id", "i"}
_X1 = {"x", "rx", "sx", "sxdg"}
_ZZ = {"cz", "cp", "cu1", "rzz", "crz", "ccz"}

# Approximate CNOT count equivalents for two-qubit operations
CX_COUNT: Dict[str, int] = {
    "cx": 1,
    "cz": 1,
    "ecr": 1,
    "rzz": 2,
    "cp": 2,
    "swap": 3,
}

# Supported standard basis gates for decomposition
BASIS: List[str] = [
    "u", "rz", "rx", "ry", "x", "sx", "h", "s", "sdg", "t", "tdg", "p",
    "cx", "cz", "cp", "rzz", "swap",
]


def gate_roles(name: str, nq: int) -> Tuple[str, ...]:
    """Determine the commutation operator roles ('z', 'x', or 'o' for other) for each qubit operand.

    Args:
        name: Lowercase gate operation name (e.g., 'rz', 'cx', 'cz').
        nq: Number of qubit operands.

    Returns:
        Tuple of operator role characters ('z', 'x', or 'o') per operand.
    """
    if nq == 1:
        if name in _Z1:
            return ("z",)
        if name in _X1:
            return ("x",)
        return ("o",)
    if name in _ZZ:
        return ("z", "z")
    if name == "cx":
        # Control is Z-diagonal; target is X-type flip
        return ("z", "x")
    if name == "rxx":
        return ("x", "x")
    if name == "rzx":
        return ("z", "x")
    return ("o", "o")


@dataclass(frozen=True)
class Gate:
    """Internal lightweight representation of a scheduled quantum gate.

    Attributes:
        idx: Zero-based unique gate index in circuit topological order.
        name: Gate operator identifier (e.g., 'cx', 'rz').
        qubits: Tuple of logical program qubit indices involved.
        op: Original Qiskit CircuitInstruction / Operation object.
        roles: Commutation role tuple ('z', 'x', 'o') for each operand.
    """
    idx: int
    name: str
    qubits: Tuple[int, ...]
    op: object
    roles: Tuple[str, ...]

    @property
    def is2q(self) -> bool:
        """True if this operation is a two-qubit entangling gate."""
        return len(self.qubits) == 2


def prepare_circuit(circ: QuantumCircuit) -> QuantumCircuit:
    """Normalize input circuit into 1-qubit and 2-qubit basis gates.

    Removes final measurements and decomposes high-level composite gates while
    preserving native multi-qubit entangling operations (e.g., RZZ, CZ, CP) to
    maximize commutation opportunities.

    Args:
        circ: Input arbitrary Qiskit QuantumCircuit.

    Returns:
        Transpiled QuantumCircuit matching the compiler's decomposition basis.
    """
    c = circ.remove_final_measurements(inplace=False)
    return transpile(c, basis_gates=BASIS, optimization_level=0)


# Label of an RZZ that merge_zz_blocks() made out of a block. The output contains it as CX, RZ, CX.
ZZ_BLOCK = "zz_block"

_PHASE_ANGLE = {"z": pi, "s": pi / 2, "sdg": -pi / 2, "t": pi / 4, "tdg": -pi / 4, "id": 0.0}


def _merge_once(circ: QuantumCircuit) -> Tuple[QuantumCircuit, int]:
    """One pass of merge_zz_blocks(): the new circuit and the number of blocks found."""
    gates = [(i.operation, tuple(circ.find_bit(q).index for q in i.qubits)) for i in circ.data]
    opened: Dict[int, List] = {}                 # target qubit -> [control qubit, indices of the gates so far, angle, phase]
    dropped: Set[int] = set()
    merged: Dict[int, Tuple[float, int, int]] = {}
    phase = float(circ.global_phase)
    for k, (op, qs) in enumerate(gates):
        name = op.name
        if name == "cx":
            block = opened.get(qs[1])
            if block and block[0] == qs[0] and len(block[1]) > 1:      # CX, diagonal gates, the same CX
                dropped.update(block[1])
                merged[k] = (block[2], *qs)
                phase += block[3]
                del opened[qs[1]]
                continue
        elif len(qs) == 1 and qs[0] in opened and (name in ("rz", "p", "u1") or name in _PHASE_ANGLE):
            angle = float(op.params[0]) if name in ("rz", "p", "u1") else _PHASE_ANGLE[name]
            block = opened[qs[0]]
            block[1].append(k)
            block[2] += angle
            block[3] += 0.0 if name == "rz" else angle / 2          # P(t) is RZ(t) up to a phase
            continue
        roles = gate_roles(name, len(qs)) if name not in ("barrier", "measure", "delay") else ("o",) * len(qs)
        for q, role in zip(qs, roles):
            opened.pop(q, None)                                    # anything else on the target ends the block
            if role != "z":                                        # and so does a gate on the control that is not diagonal there
                for target in [t for t, block in opened.items() if block[0] == q]:
                    del opened[target]
        if name == "cx":
            opened[qs[1]] = [qs[0], [k], 0.0, 0.0]
    out = circ.copy_empty_like()
    for k, inst in enumerate(circ.data):
        if k in merged:
            angle, a, b = merged[k]
            out.append(RZZGate(angle, label=ZZ_BLOCK), [a, b])
        elif k not in dropped:
            out.append(inst)
    out.global_phase = phase
    return out, len(merged)


def merge_zz_blocks(circ: QuantumCircuit) -> QuantumCircuit:
    """Replace every block CX(a, b), diagonal gates on b, CX(a, b) by one RZZ(a, b) with the same operator.

    The rules of `gate_roles` look at one gate at a time. They see that two RZZ gates commute, and miss it when the same
    interaction is written as CX, RZ, CX. Gates on the control between the two CX may stay if they are diagonal there. Passes are
    repeated until nothing changes, because a block inside another one hides the outer one.

    Not a new idea: Shi et al. (ASPLOS 2019, docs/REFERENCES.md [R48]) detect commuting CNOT-Rz-CNOT blocks before
    scheduling and mapping, and Itoko et al. [R2, R3] use commutation rules and gate transformation in the mapping.
    Only this one form is found. The same interaction written with H and CZ, for example, is not.
    """
    found = 1
    while found:
        circ, found = _merge_once(circ)
    return circ


class DependencyDAG:
    """Quantum Circuit Dependency Directed Acyclic Graph (DAG).

    When `commutative=True`, dependencies are ONLY enforced between non-commuting
    gates, allowing independent operations to execute out-of-order whenever their
    qubits become physically adjacent on hardware.

    When `commutative=False`, strict sequential per-qubit program order is enforced
    (reproducing traditional quantum compiler behavior for baseline comparison).
    """

    def __init__(self, circ: QuantumCircuit, commutative: bool = True) -> None:
        """Construct gate dependency relationships for the input circuit.

        Args:
            circ: Prepared QuantumCircuit with 1Q and 2Q gates.
            commutative: Whether to relax dependencies using commutation analysis.
        """
        self.n_qubits: int = circ.num_qubits
        self.commutative: bool = commutative
        self.gates: List[Gate] = []

        # Extract gate sequence, skipping non-unitary barriers/delays
        for inst in circ.data:
            op = inst.operation
            if op.name in ("barrier", "measure", "delay"):
                continue
            qs = tuple(circ.find_bit(q).index for q in inst.qubits)
            if len(qs) > 2:
                raise ValueError(
                    f"Gate '{op.name}' has {len(qs)} operands. Call prepare_circuit() first."
                )
            self.gates.append(
                Gate(len(self.gates), op.name, qs, op, gate_roles(op.name, len(qs)))
            )

        n = len(self.gates)
        preds: List[Set[int]] = [set() for _ in range(n)]

        if commutative:
            # Track active commutation role per qubit and group commuting predecessors
            cur_role: List[Optional[str]] = [None] * self.n_qubits
            cur_grp: List[List[int]] = [[] for _ in range(self.n_qubits)]
            prev_grp: List[List[int]] = [[] for _ in range(self.n_qubits)]

            for g in self.gates:
                for q, r in zip(g.qubits, g.roles):
                    if r in "zx" and cur_role[q] == r:
                        # Same commuting axis: gate depends only on previous non-commuting group
                        preds[g.idx].update(prev_grp[q])
                        cur_grp[q].append(g.idx)
                    else:
                        # Non-commuting transition: gate depends on entire current group
                        preds[g.idx].update(cur_grp[q])
                        prev_grp[q], cur_grp[q], cur_role[q] = cur_grp[q], [g.idx], r
        else:
            # Strict per-qubit sequential order
            last_gate: List[Optional[int]] = [None] * self.n_qubits
            for g in self.gates:
                for q in g.qubits:
                    if last_gate[q] is not None:
                        preds[g.idx].add(last_gate[q])
                    last_gate[q] = g.idx

        # Precompute bitmasks for O(1) dependency resolution during search
        self.pred_mask: List[int] = [sum(1 << p for p in ps) for ps in preds]
        self.succ: List[List[int]] = [[] for _ in range(n)]
        for i, ps in enumerate(preds):
            for p in ps:
                self.succ[p].append(i)

        self.preds: List[List[int]] = [sorted(p) for p in preds]
        self.n_gates: int = n
        self.n_2q: int = sum(g.is2q for g in self.gates)

    def initial_frontier(self) -> List[int]:
        """Return indices of all gates ready for execution with zero predecessors."""
        return [i for i in range(self.n_gates) if self.pred_mask[i] == 0]

    def interaction_counts(self) -> Dict[Tuple[int, int], int]:
        """Compute the two-qubit interaction frequencies between all logical qubit pairs.

        Used by greedy placement algorithms to embed dense subgraphs into low-noise hardware.
        """
        weights: Dict[Tuple[int, int], int] = {}
        for g in self.gates:
            if g.is2q:
                k = tuple(sorted(g.qubits))  # type: ignore[assignment]
                weights[k] = weights.get(k, 0) + 1
        return weights


def load_qasm(text: str) -> QuantumCircuit:
    """Load a QuantumCircuit from an OpenQASM 2.0 or 3.0 string.

    Automatically handles version detection and custom gate definitions.

    Args:
        text: OpenQASM source string.

    Returns:
        Parsed Qiskit QuantumCircuit.
    """
    try:
        from qiskit import qasm2
        return qasm2.loads(text, custom_instructions=qasm2.LEGACY_CUSTOM_INSTRUCTIONS)
    except Exception:
        from qiskit import qasm3
        return qasm3.loads(text)
