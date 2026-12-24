"""One ASAP depth scheme, applied to every method (KNOWN_ISSUES K-10, fix item 8).

Why this module exists
----------------------

Depth used to be read along two different code paths. Qiskit methods reported
`transpiled.depth()`, recorded by `qiskit_bench.qiskit_route` into `info["depth"]`;
CANDOR methods reported `build_routed_circuit(res, info).depth()`, computed in
`run_benchmarks.py` only when `info["depth"]` was absent or zero. When SABRE ran at
`optimization_level=1`, that meant an optimized circuit was tabulated against an
unoptimized one.

Two things have changed since that was written, and the distinction matters:

* The fair column now runs at `optimization_level=0`, which applies **no** optimization
  passes. Measured on `qaoa_8`, the two paths agree exactly today (21 and 21 for
  `Qiskit-Sabre`, 18 and 18 for `Qiskit-Sabre-L1`). The original numerical bias in the
  fair comparison is therefore already gone, and this module does not remove it again.
* What remained was structural: two code paths that happened to agree, no stated
  definition of depth, and a metric that counts single-qubit gates alongside the
  two-qubit gates that dominate error.

This module replaces both paths with one function, states the definition, and adds the
two-qubit-only measure.

What is still not equalised
---------------------------

`Qiskit-Sabre-L1` and `Qiskit-Lookahead-L1` run at `optimization_level=1`, so gate
cancellation and commutation passes have already shortened the circuit before it is
measured. Applying one measurement to both does not change that: the **circuits** differ,
not the ruler. That is what the L1 columns are for, and it is why a depth comparison
against them is not a routing-quality comparison. Measuring uniformly makes the
difference attributable; it does not make it disappear.

Definition
----------

ASAP (as-soon-as-possible) layering. Each instruction is placed at the earliest layer
after every instruction it shares a qubit with, and occupies one layer. The depth is the
number of layers. This is the longest path through the circuit's dependency graph, so it
does not depend on the order instructions happen to be emitted in -- which is what makes
it usable for a search that emits gates out of program order.

Caveat on SWAP: a SWAP occupies one layer here, as it does in Qiskit's own `depth()`.
Physically a SWAP is three CNOTs, so a depth that counts it once understates the cost of
a SWAP-heavy routing by roughly 2 layers per SWAP on its critical path. `depth_2q_cx`
reports the alternative. No claim in this repository should mix the two.
"""

from __future__ import annotations

from typing import Dict, Iterable, List

from qiskit import QuantumCircuit

# Instructions that take no time and impose no ordering for depth purposes.
_TIMELESS = frozenset({"barrier", "delay", "id", "snapshot"})

# How many layers a SWAP occupies in the CX-weighted variant.
_SWAP_AS_CX = 3


def _instruction_qubits(qc: QuantumCircuit, inst) -> List[int]:
    return [qc.find_bit(q).index for q in inst.qubits]


def asap_depth(
    qc: QuantumCircuit,
    *,
    two_qubit_only: bool = False,
    swap_weight: int = 1,
    skip: Iterable[str] = _TIMELESS,
) -> int:
    """Number of ASAP layers in `qc`.

    Args:
        qc: the routed physical circuit.
        two_qubit_only: count only instructions acting on two or more qubits.
            Single-qubit rotations are nearly free on superconducting hardware and
            dominate the raw count without dominating the error.
        swap_weight: layers a `swap` instruction occupies. 1 matches Qiskit's
            `depth()`; 3 reflects its decomposition into three CNOTs.
        skip: instruction names that take no time.

    Returns:
        The layer count. 0 for a circuit with nothing to schedule.
    """
    skip = frozenset(skip)
    # Time at which each physical qubit becomes free.
    free_at: Dict[int, int] = {}
    depth = 0

    for inst in qc.data:
        name = inst.operation.name
        if name in skip:
            continue
        qubits = _instruction_qubits(qc, inst)
        if two_qubit_only and len(qubits) < 2:
            continue

        width = swap_weight if name == "swap" else 1
        start = max((free_at.get(q, 0) for q in qubits), default=0)
        end = start + width
        for q in qubits:
            free_at[q] = end
        depth = max(depth, end)

    return depth


def depth_metrics(qc: QuantumCircuit) -> Dict[str, int]:
    """Every depth figure the benchmark records, from one circuit, one scheme.

    Keys:
        depth         ASAP over all timed instructions, SWAP = 1 layer. Matches
                      Qiskit's `depth()` and the historical column, so existing
                      numbers stay comparable.
        depth_2q      ASAP over two-qubit instructions only, SWAP = 1 layer.
        depth_2q_cx   ASAP over two-qubit instructions, SWAP = 3 layers, which is
                      what the hardware actually executes.
    """
    return {
        "depth": asap_depth(qc),
        "depth_2q": asap_depth(qc, two_qubit_only=True),
        "depth_2q_cx": asap_depth(qc, two_qubit_only=True, swap_weight=_SWAP_AS_CX),
    }
