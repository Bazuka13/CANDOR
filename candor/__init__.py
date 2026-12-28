"""CANDOR: Noise-Adaptive and Commutativity-Aware A* Qubit Routing Engine.

CANDOR resolves two-qubit physical coupling constraints on NISQ (Noisy
Intermediate-Scale Quantum) superconducting quantum processors. It combines three
mechanisms, none of them new; each line says whose work it comes from.
1. Calibration noise-adaptive cost modeling. A log-fidelity routing cost is
   established prior art (Murali et al., ASPLOS 2019), and Sadlier & Humble (2019)
   route to minimise the error of data movement. QSteed places a
   product-of-fidelities cost inside SABRE's routing search and runs on hardware.
   Our cost is of the same family.
2. Commutativity-aware Directed Acyclic Graph (DAG) dependency relaxation. We adopt
   the search formulation of Itoko et al. (Integration, 2020), which searches over
   (layout, blocking-gate set) with a commutation-relaxed dependency graph, and
   extend it with a noise-weighted step cost.
3. Admissible A* heuristic search with priority queue optimization. The heuristic is
   admissible with respect to our cost model, over the SWAP-only action space, at
   weight 1.0 with unrestricted candidates; see docs/ADMISSIBILITY.md. The same
   bound appears in Zulehner, Paler & Wille (2018) and in TOQM (Zhang et al.,
   ASPLOS 2021).
4. Interactive step-by-step vector visualization and hardware replay.

What this project contributes is not an algorithm but a measurement of when the
combination helps, under a fair protocol, with every number traced to a committed
file. See docs/REFERENCES.md for the bibliography and its status fields.
"""

from __future__ import annotations

__version__ = "1.0.0"
__author__ = "Samarth"

from .hardware import Hardware, heavy_hex, grid, line, load_backend, from_backend
from .circuit import DependencyDAG, prepare_circuit, load_qasm, merge_zz_blocks
from .pipeline import (
    route,
    build_routed_circuit,
    METHODS,
    LEGACY_METHOD_NAMES,
    canonical_method_name,
)
from .problem import RouteResult, RoutingProblem, Node, evaluate
from .qiskit_bench import qiskit_route, randomized_route, compare_with_qiskit
from .verify import (
    RoutingLegalityError,
    UnitaryCheckStatus,
    UnitaryEquivalenceError,
    VerificationError,
    check_routing,
    check_unitary,
)

__all__ = [
    "Hardware",
    "DependencyDAG",
    "prepare_circuit",
    "load_qasm",
    "route",
    "build_routed_circuit",
    "METHODS",
    "LEGACY_METHOD_NAMES",
    "canonical_method_name",
    "RouteResult",
    "RoutingProblem",
    "Node",
    "evaluate",
    "load_backend",
    "heavy_hex",
    "grid",
    "line",
    "from_backend",
    "qiskit_route",
    "randomized_route",
    "compare_with_qiskit",
    "check_routing",
    "check_unitary",
    "UnitaryCheckStatus",
    "VerificationError",
    "RoutingLegalityError",
    "UnitaryEquivalenceError",
]
