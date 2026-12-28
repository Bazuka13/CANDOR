"""End-to-End Quantum Compilation and Routing Pipeline.

Provides the unified one-call API:
    result, info = route(circuit, hardware, method="A*-noise+comm", beta=10.0)

Includes registry of baseline and ablation compiler configurations:
- 'A*-noise+comm': Proposed full algorithm (noise-weighted costs + commutativity-aware DAG).
- 'A*-noise': Ablation (noise-weighted costs under strict per-qubit sequential order).
- 'A*-hop': Ablation (unit-cost SWAPs under strict per-qubit sequential order).
- 'A*-hop+comm': Ablation (commutation only: unit-cost SWAPs, relaxed order).
  The four A* entries form a complete 2x2 over (noise-aware, commutation-aware),
  so the contribution of each mechanism can be separated (fix item 14).
- 'Greedy': Local heuristic baseline moving nearest ready gates.
- 'BFS': Uninformed breadth-first search baseline.
- 'CANDOR-Randomized': CANDOR's own randomized trial baseline. NOT Qiskit's
  StochasticSwap, which Qiskit 2.x removed (KNOWN_ISSUES K-8).
- 'Qiskit-Sabre': SabreSwap under the fair protocol -- optimization level 0 and
  the same initial layout CANDOR was given.
- 'Qiskit-Sabre-L1': SabreSwap as Qiskit runs it by default (level 1, Qiskit
  picks its own layout). A separately labelled reference column, not the
  headline comparison (KNOWN_ISSUES K-9).
- 'Qiskit-Sabre-L0-decay': SabreSwap at level 0 with the matched layout and
  heuristic='decay'. Qiskit's level-0 preset pins heuristic='basic' and its
  level-1 preset uses 'decay', so 'Qiskit-Sabre' and 'Qiskit-Sabre-L1' differ in
  the routing heuristic as well as in layout and optimization passes. This
  column holds the heuristic at 'decay' so the three factors can be separated
  (docs/SABRE_COMPARISON_PLAN.md configuration (b-decay)).
- 'Qiskit-Lookahead-L1': LookaheadSwap at level 1, the only setting in which it
  terminates in usable time on this device (KNOWN_ISSUES K-21). Also a labelled
  reference column, not a fair-protocol row.

Every method, Qiskit ones included, is verified and reports its outcome in
`RouteResult.unitary_check`. A table must not place a verified row beside an
unverified one (KNOWN_ISSUES K-7).
"""

from __future__ import annotations
import time
import tracemalloc
from typing import Any, Dict, Optional, Tuple

from qiskit import QuantumCircuit

from .circuit import ZZ_BLOCK, DependencyDAG, merge_zz_blocks, prepare_circuit
from .hardware import Hardware
from .problem import RoutingProblem, evaluate, RouteResult
from .placement import trivial_placement, greedy_placement
from .astar import astar_route
from .baselines import bfs_route, greedy_route
from .verify import (
    RoutingLegalityError,
    UnitaryEquivalenceError,
    VerificationError,
    check_physical_circuit,
    check_routing,
    check_unitary,
    check_unitary_transpiled,
)

# Registry of supported methods:
# method_name -> (algorithm_type, commutativity_enabled, noise_aware_enabled)
METHODS: Dict[str, Tuple[str, bool, bool]] = {
    "BFS": ("bfs", False, False),
    "Greedy": ("greedy", False, False),
    # The four A* cells below are a complete 2x2 over (noise-aware, commutation-aware).
    # Without the commutation-only cell the two effects cannot be separated: any gain
    # from A*-noise+comm over A*-hop could be attributed to either one (fix item 14).
    "A*-hop": ("astar", False, False),          # Unit-cost SWAPs, strict program order
    "A*-hop+comm": ("astar", True, False),      # Commutation ONLY: unit cost, relaxed order
    "A*-noise": ("astar", False, True),         # Calibration error weighted, strict order
    "A*-noise+comm": ("astar", True, True),     # Full proposed method: noise + commutation
    "Qiskit-Sabre": ("qiskit_sabre", False, False),          # SabreSwap, fair protocol (level 0, matched layout)
    "CANDOR-Randomized": ("randomized", False, False),       # CANDOR's own randomized trial baseline
    # LookaheadSwap, at level 1 only. At level 0 with a matched layout its search
    # does not terminate in usable time on a 68-qubit device: measured 0.36s at
    # level 1 against >90s (abandoned) at level 0 on qaoa_8 (KNOWN_ISSUES K-21).
    # Labelled -L1 so it is never read as a fair-protocol row.
    "Qiskit-Lookahead-L1": ("qiskit_lookahead", False, False),
    # SabreSwap as Qiskit would run it by default: it picks its own layout and
    # applies optimization passes. Kept as a SEPARATELY LABELLED column so the
    # effect of the fairness change is visible, never as the headline
    # comparison (KNOWN_ISSUES K-9, PROJECT_BRIEF.md fix item 7).
    "Qiskit-Sabre-L1": ("qiskit_sabre_l1", False, False),
    # SabreSwap at level 0 with the matched layout, but with the routing heuristic
    # held at 'decay' instead of the 'basic' that Qiskit's level-0 preset pins.
    # Isolates the heuristic from the layout and the optimization passes
    # (docs/SABRE_COMPARISON_PLAN.md configuration (b-decay)).
    "Qiskit-Sabre-L0-decay": ("qiskit_sabre_l0_decay", False, False),
    # SabreSwap at level 0 with SABRE's OWN reverse-traversal layout rather than
    # CANDOR's. Level 0, so the optimization passes stay off, but the layout is not
    # matched -- this is the column that separates "lost layout" from "lost
    # optimization passes" (docs/SABRE_COMPARISON_PLAN.md configuration (c)).
    "Qiskit-Sabre-L0-ownlayout": ("qiskit_sabre_l0_ownlayout", False, False),
}

# The settings that every result committed before 26 December 2026 used. The scripts behind
# those results pass them explicitly, so a new default cannot change what they reproduce.
BEFORE_V0_2: Dict[str, Any] = dict(heuristic="hop", handover="lowest-h", merge_blocks=False)

# The configuration of the paper (docs/FREEZE_v0.2.md). These are also the defaults of route().
FROZEN_V0_2: Dict[str, Any] = dict(
    beta=10.0, weight=1.0, max_nodes=20_000, restrict_swaps=True, region=False, placement="greedy",
    heuristic="hop", handover="best-finish", merge_blocks=True)

# The frozen configuration as it was until 28 December 2026 (docs/DECISIONS.md D-95): commutation is seen between
# single gates only. Results measured with it say "gate-level detection", and their scripts pass this explicitly.
GATE_LEVEL: Dict[str, bool] = dict(merge_blocks=False)

# t|ket> baselines (docs/SABRE_COMPARISON_PLAN.md section 10). Kept out of METHODS because
# they need pytket, which is not a pinned dependency: everything that iterates METHODS,
# run_benchmarks.py and reproduce.sh included, must run without it.
# method_name -> (use CANDOR's placement, allow BRIDGE gates)
TKET_METHODS: Dict[str, Tuple[bool, bool]] = {
    "TKET-swap": (True, False),
    "TKET-bridge": (True, True),
    "TKET-ownlayout": (False, True),
}

# Methods routed through Qiskit's transpiler, mapped to the pass name and the
# transpiler optimization level they run at.
_QISKIT_METHODS: Dict[str, Tuple[str, int]] = {
    "qiskit_sabre": ("sabre", 0),
    "qiskit_basic": ("basic", 0),
    "qiskit_sabre_l1": ("sabre", 1),
    # Level 1 is not a preference here, it is the only tractable setting (K-21).
    "qiskit_lookahead": ("lookahead", 1),
    # Not reached through transpile(): level 0 would pin heuristic='basic', so this
    # one is built from an explicit pass manager instead (see the dispatch below).
    "qiskit_sabre_l0_decay": ("sabre", 0),
    # Level 0, but the layout comes from SabreLayout rather than from CANDOR, so the
    # dispatch below skips the matched-layout step for it.
    "qiskit_sabre_l0_ownlayout": ("sabre", 0),
}

# The project was renamed from QRoute to CANDOR on 24 December 2026 (docs/DECISIONS.md
# D-42). Two registry labels carried the old project name and were renamed with it.
# Every results file written before that date carries the OLD label for the SAME router,
# and those files are frozen evidence: they are deliberately not rewritten. Any code that
# reads a historical CSV and compares a method label must therefore map it through
# canonical_method_name() first, or a 2026-12-23 row will silently fail to match a
# 2026-12-24 one.
LEGACY_METHOD_NAMES: Dict[str, str] = {
    "QRoute": "CANDOR",
    "QRoute-Randomized": "CANDOR-Randomized",
}


def canonical_method_name(label: str) -> str:
    """Map a historical method label onto its current name.

    Labels that were never renamed, and labels that are already current, are
    returned unchanged, so this is safe to apply to every row of any CSV.

    >>> canonical_method_name("QRoute-Randomized")
    'CANDOR-Randomized'
    >>> canonical_method_name("Qiskit-Sabre")
    'Qiskit-Sabre'
    """
    return LEGACY_METHOD_NAMES.get(label, label)


def route(
    circ: QuantumCircuit,
    hw: Hardware,
    method: str = "A*-noise+comm",
    *,
    beta: float = 10.0,
    placement: str = "greedy",
    region: bool = False,
    region_slack: int = 2,
    weight: float = 1.0,
    restrict_swaps: bool = True,
    max_nodes: int = 20_000,
    time_limit: float = 30.0,
    gate_weight: float = 0.0,
    record_trace: int = 0,
    verify: bool = True,
    measure_memory: bool = False,
    match_qiskit_layout: bool = True,
    initial_layout: Optional[Tuple[int, ...]] = None,
    heuristic: str = "hop",
    handover: str = "best-finish",
    merge_blocks: bool = True,
) -> Tuple[RouteResult, Dict[str, Any]]:
    """Compile and route an input quantum circuit onto target hardware coupling constraints.

    Args:
        circ: Input Qiskit QuantumCircuit.
        hw: Target Hardware topology.
        method: Routing algorithm identifier from METHODS registry.
        beta: Noise penalty multiplier (higher beta routes around noisy couplers).
        placement: Initial placement method ('greedy' or 'trivial').
        region: Whether to extract a low-noise sub-region from large hardware.
            Defaults to False: the study routes every circuit on the full device.
            With region=True the sub-region is sized from the circuit, so each
            circuit would see a differently sized device and cross-circuit
            comparison would be incoherent (KNOWN_ISSUES K-11, docs/DECISIONS.md D-6).
        region_slack: Extra qubit margin when extracting sub-region.
        weight: Heuristic inflation factor w in f(n) = g(n) + w * h(n).
        restrict_swaps: Prune SWAPs to only those adjacent to active frontier gates.
        max_nodes: Search node expansion limit before greedy fallback.
        time_limit: **Inert. Retained so existing callers do not break.**
            No algorithm reached through this function is bounded by the clock any
            more: BFS stopped being (K-24) and A* stopped being (K-29), both because
            a clock bound makes the result depend on machine speed and load.
            `max_nodes` is what bounds the search. Passing a value has no effect;
            `run_benchmarks.py` prints a notice if one is given explicitly.
        gate_weight: Cost penalty factor on scheduled two-qubit gate errors.
        record_trace: Number of search states to log for convergence analysis.
        verify: Check routing legality and unitary equivalence, and record the
            outcome in `RouteResult.unitary_check`. Applies to every method,
            including the Qiskit ones (KNOWN_ISSUES K-7).
        measure_memory: Measure peak heap allocation in kilobytes.
        initial_layout: Explicit logical-to-physical placement to use instead of
            the one `placement` would compute. Index q holds the physical qubit
            logical qubit q starts on. Used to hand one router another router's
            layout, which is how configuration (d) of
            docs/SABRE_COMPARISON_PLAN.md tests whether CANDOR's advantage depends
            on its own placement. Defaults to None, which leaves placement
            selection exactly as it was.
        heuristic: Lower bound used by the A* search: "hop" (default), "noise" or
            "remaining". See `RoutingProblem`. It changes how fast the search finishes,
            not what the cheapest route costs.
        handover: Which open state greedy completion starts from when the A* budget runs
            out: one of `astar.HANDOVER_POLICIES`. No effect on a finished search. The default
            completes the 100 most advanced open states and keeps the cheapest route.
        merge_blocks: Treat a CX, RZ, CX block as one commuting interaction
            (`circuit.merge_zz_blocks`). On by default since 28 December 2026
            (docs/DECISIONS.md D-95). False gives gate-level detection only. Part of
            the commutation rules, so it has no effect on methods without them. The
            placement is the same with both settings, and the routed circuit contains
            each block as CX, RZ, CX (docs/DECOMPOSED_RZZ.md).
        match_qiskit_layout: Hand Qiskit the same initial placement CANDOR was
            given, so the two routers are compared on identical layouts. True by
            default; setting it False reintroduces the layout confound recorded
            as KNOWN_ISSUES K-9 and is only for measuring that confound.

    Returns:
        Tuple of (RouteResult, info_dict).
        info_dict contains:
            - 'hw': Active Hardware region used.
            - 'dag': Circuit DependencyDAG.
            - 'problem': Initialized RoutingProblem.
            - 'circ': Prepared QuantumCircuit, before blocks are merged.
            - 'l2p0': Initial logical-to-physical placement tuple.
    """
    if method in TKET_METHODS:
        algo, comm, noisy = "tket", False, False
    elif method in METHODS:
        algo, comm, noisy = METHODS[method]
    else:
        raise ValueError(
            f"Unknown routing method '{method}'. "
            f"Choose from: {list(METHODS) + list(TKET_METHODS)}"
        )
    prepared = prepare_circuit(circ)
    searched = merge_zz_blocks(prepared) if merge_blocks and comm and algo == "astar" else prepared

    # Extract lowest-noise connected sub-region if processor is larger than circuit
    target_qubits = prepared.num_qubits + region_slack
    if region and hw.n > target_qubits:
        sub = hw.best_region(target_qubits)
    else:
        sub = hw

    dag = DependencyDAG(searched, commutative=comm)
    active_beta = beta if noisy else 0.0
    active_gw = gate_weight if noisy else 0.0
    problem = RoutingProblem(sub, dag, beta=active_beta, gate_weight=active_gw, heuristic=heuristic)

    if initial_layout is not None:
        # An externally supplied placement. Validated here rather than trusted: a
        # malformed layout would otherwise surface as a confusing routing failure
        # much later, or worse, as a silently wrong result.
        if len(initial_layout) != dag.n_qubits:
            raise ValueError(
                f"initial_layout has {len(initial_layout)} entries but the circuit has "
                f"{dag.n_qubits} logical qubits."
            )
        if len(set(initial_layout)) != len(initial_layout):
            raise ValueError("initial_layout maps two logical qubits to one physical qubit.")
        if any(p < 0 or p >= sub.n for p in initial_layout):
            raise ValueError(
                f"initial_layout contains a physical qubit outside 0..{sub.n - 1}."
            )
        l2p0 = tuple(initial_layout)
    else:
        placement_fn = greedy_placement if placement == "greedy" else trivial_placement
        # Interactions are counted in the circuit as given, so block detection does not move the start.
        l2p0 = placement_fn(dag if searched is prepared else DependencyDAG(prepared, commutative=comm), sub)

    if measure_memory:
        tracemalloc.start()

    if algo == "randomized":
        # CANDOR's own randomized trial baseline, not a Qiskit pass (K-8).
        from .qiskit_bench import randomized_route
        res = randomized_route(prepared, sub, beta=beta, placement=placement)
        if measure_memory:
            res.peak_mem_kb = tracemalloc.get_traced_memory()[1] / 1024.0
            tracemalloc.stop()

        if verify and res.success:
            # This baseline emits CANDOR-style ops with real DAG gate indices,
            # so the standard checks apply directly. It used to return here
            # unverified alongside the Qiskit methods (KNOWN_ISSUES K-7).
            check_routing(problem, res.l2p_init, res.ops)
            status = check_unitary(prepared, problem, res.ops)
            if status.checked and not status.equivalent:
                raise UnitaryEquivalenceError(
                    f"Unitary equivalence check failed for method '{method}' "
                    f"({status.reason})."
                )
            res.unitary_check = status.label

        return res, {
            "hw": sub,
            "dag": dag,
            "problem": problem,
            "circ": prepared,
            "l2p0": l2p0,
        }

    if algo == "tket" or algo.startswith("qiskit_"):
        pass_name, opt_level = _QISKIT_METHODS.get(algo, ("", 0))
        from .qiskit_bench import (
            qiskit_route,
            qiskit_sabre_decay_route,
            qiskit_sabre_own_layout_route,
        )

        # Hand Qiskit the identical initial placement. Without this Qiskit picks
        # its own layout and the comparison measures layout selection as much as
        # routing (KNOWN_ISSUES K-9). Level 1 and above re-run layout selection
        # regardless, which is why that column is labelled separately.
        qiskit_layout = list(l2p0) if (match_qiskit_layout and opt_level == 0) else None

        if algo == "tket":
            from .tket_bench import tket_route

            matched, bridges = TKET_METHODS[method]
            res, qinfo = tket_route(
                prepared,
                sub,
                beta=beta,
                initial_layout=list(l2p0) if matched else None,
                allow_bridges=bridges,
                display_name=method,
            )
        elif algo == "qiskit_sabre_l0_ownlayout":
            # The one Qiskit column that deliberately does NOT take CANDOR's
            # placement: it runs SABRE's own reverse-traversal layout, so that the
            # layout's contribution can be told apart from the router's.
            res, qinfo = qiskit_sabre_own_layout_route(
                prepared,
                sub,
                beta=beta,
                display_name=method,
            )
        elif algo == "qiskit_sabre_l0_decay":
            # transpile() cannot express this: optimization_level=0 pins
            # heuristic='basic'. An explicit pass manager is the only way to hold
            # level 0 and 'decay' at the same time.
            res, qinfo = qiskit_sabre_decay_route(
                prepared,
                sub,
                beta=beta,
                initial_layout=qiskit_layout,
                display_name=method,
            )
        else:
            res, qinfo = qiskit_route(
                prepared,
                sub,
                routing_method=pass_name,
                beta=beta,
                initial_layout=qiskit_layout,
                optimization_level=opt_level,
                display_name=method,
            )
        if measure_memory:
            res.peak_mem_kb = tracemalloc.get_traced_memory()[1] / 1024.0
            tracemalloc.stop()

        if verify:
            # The Qiskit path used to return here unverified, so a results table
            # put a verified A* row beside an unverified SABRE row
            # (KNOWN_ISSUES K-7, K-18). Both are now checked on the same footing.
            routed_qc = qinfo.get("routed_qc")
            if routed_qc is not None:
                check_physical_circuit(routed_qc, sub, label=method)
                status = check_unitary_transpiled(
                    prepared, routed_qc, res.l2p_init, res.l2p_final
                )
                if status.checked and not status.equivalent:
                    raise UnitaryEquivalenceError(
                        f"Unitary equivalence check failed for method '{method}': the "
                        f"transpiled circuit does not implement the original circuit "
                        f"({status.reason})."
                    )
                res.unitary_check = status.label

        return res, {
            "hw": sub,
            "dag": dag,
            "problem": problem,
            "circ": prepared,
            "l2p0": l2p0,
            "routed_qc": qinfo.get("routed_qc"),
            "depth": qinfo.get("depth", 0),
            "optimization_level": qinfo.get("optimization_level"),
            "qiskit_initial_layout": qinfo.get("initial_layout"),
            # Present only for the pinned-heuristic column; None for the others,
            # whose heuristic is whatever their optimization level implies.
            "sabre_heuristic": qinfo.get("sabre_heuristic"),
            "sabre_trials": qinfo.get("sabre_trials"),
            "sabre_own_layout": qinfo.get("sabre_own_layout"),
            "bridges": qinfo.get("bridges", 0),
            "layout_source": qinfo.get("layout_source"),
        }
    elif algo == "bfs":
        # BFS is bounded by nodes only; `time_limit` is deliberately NOT forwarded.
        # A wall-clock bound made BFS rows depend on machine load, so the same code
        # produced different results across runs (K-24). The node bound is a property
        # of the instance and reproduces.
        res = bfs_route(problem, l2p0, max_nodes=max_nodes, name=method)
    elif algo == "greedy":
        res = greedy_route(problem, l2p0, name=method)
    else:
        # A* is bounded by nodes only; `time_limit` is deliberately NOT forwarded,
        # for the same reason it is not forwarded to BFS. A clock bound makes the
        # routing result depend on machine speed, and max_nodes already guarantees
        # termination (KNOWN_ISSUES K-29). The two-pass profile split makes this
        # sharper: the traced pass runs 4-8x slower than the untraced one, so a
        # clock bound could fire in one pass and not the other and produce two
        # different circuits for the same row.
        res = astar_route(
            problem,
            l2p0,
            weight=weight,
            restrict_swaps=restrict_swaps,
            max_nodes=max_nodes,
            record_trace=record_trace,
            name=method,
            handover=handover,
        )

    if measure_memory:
        res.peak_mem_kb = tracemalloc.get_traced_memory()[1] / 1024.0
        tracemalloc.stop()

    if res.success:
        # Evaluate all solutions against a shared benchmark yardstick
        metrics = evaluate(sub, dag, l2p0, res.ops, beta=beta)
        res.swaps = metrics["swaps"]
        res.swap_cost = metrics["swap_cost"]
        res.esp = metrics["esp"]
        res.l2p_final = metrics["l2p_final"]

        if verify:
            # Explicit raises, not asserts: asserts are stripped under `python -O`,
            # which would silently disable both checks (KNOWN_ISSUES K-1).
            check_routing(problem, l2p0, res.ops)
            status = check_unitary(prepared, problem, res.ops)
            if status.checked and not status.equivalent:
                raise UnitaryEquivalenceError(
                    f"Unitary equivalence check failed for method '{method}': commutation "
                    f"reordering altered program semantics ({status.reason})."
                )
            # A skipped check is recorded as skipped, never counted as a pass
            # (KNOWN_ISSUES K-6).
            res.unitary_check = status.label

    return res, {
        "hw": sub,
        "dag": dag,
        "problem": problem,
        "circ": prepared,
        "l2p0": l2p0,
    }


def build_routed_circuit(res: RouteResult, info: Dict[str, Any]) -> QuantumCircuit:
    """Materialize the routed schedule into a physical Qiskit QuantumCircuit.

    Explicitly embeds all inserted SWAP gates and maps logical operations to
    their scheduled physical hardware couplers.

    Args:
        res: RouteResult with scheduled operations.
        info: Info dictionary returned by route().

    Returns:
        Qiskit QuantumCircuit defined on the physical hardware qubits.
    """
    if info.get("routed_qc") is not None:
        return info["routed_qc"]

    hw: Hardware = info["hw"]
    dag: DependencyDAG = info["dag"]
    qc = QuantumCircuit(hw.n)

    for op in res.ops:
        if op[0] == "swap":
            qc.swap(op[1], op[2])
        elif op[1] >= 0 and op[1] < len(dag.gates):
            g = dag.gates[op[1]]
            if g.op.label == ZZ_BLOCK:                  # merged for the search only, so not one gate in the output
                a, b = op[2]
                qc.cx(a, b)
                qc.rz(g.op.params[0], b)
                qc.cx(a, b)
            else:
                qc.append(g.op, list(op[2]))
        elif len(op[2]) == 2:
            qc.cx(op[2][0], op[2][1])
        elif len(op[2]) == 1:
            qc.id(op[2][0])

    return qc
