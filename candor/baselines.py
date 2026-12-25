"""Classical Baseline Routers for Comparison and Ablation Analysis.

Provides two standard reference implementations:
1. Greedy Nearest-Gate Router:
   A fast local heuristic router that selects SWAPs moving physical qubits directly
   toward immediate gate adjacency along shortest paths. Demonstrates topological
   thrashing on complex entanglement graphs.
2. Breadth-First Search (BFS):
   An uninformed layer-by-layer graph search that treats all SWAPs as unit cost (c = 1).
   Finds the minimal SWAP count for tiny circuits but suffers from exponential state explosion.
"""

from __future__ import annotations
import time
from collections import deque
from typing import Any, List, Optional, Tuple

from .problem import RoutingProblem, RouteResult, Node


def greedy_finish_node(problem: RoutingProblem, node: Node) -> Node:
    """Greedy local completion routine.

    Iteratively takes the first ready gate in the frontier and performs SWAPs moving
    one of its operand qubits one hop closer along a shortest path until all gates settle.

    Args:
        problem: Active RoutingProblem.
        node: Starting state Node.

    Returns:
        The state reached. Its `g` is the cost of the whole route, and its parents lead
        back through `node`.
    """
    D, hw, gates = problem.D, problem.hw, problem.dag.gates

    while node.frontier:
        gi = node.frontier[0]
        a, b = gates[gi].qubits
        pa, pb = node.l2p[a], node.l2p[b]
        best, best_d = None, D[pa][pb]

        # Try moving either endpoint closer to the other
        for x, y in ((pa, pb), (pb, pa)):
            for w in hw.adj[x]:
                if D[w][y] < best_d:
                    best, best_d = (x, w), D[w][y]

        if best is None:
            break

        node = problem.apply_swap(node, *best)

    return node


def greedy_finish(problem: RoutingProblem, node: Node) -> List[Tuple[Any, ...]]:
    """Operations that `greedy_finish_node` appends after `node`."""
    before = len(problem.trace_ops(node))
    return problem.trace_ops(greedy_finish_node(problem, node))[before:]


def greedy_route(
    problem: RoutingProblem,
    l2p0: Tuple[int, ...],
    name: str = "Greedy",
) -> RouteResult:
    """Execute end-to-end greedy nearest-gate routing from initial placement."""
    t0 = time.perf_counter()
    root = problem.initial_node(l2p0)
    ops = list(root.ops) + greedy_finish(problem, root)
    n_swaps = sum(op[0] == "swap" for op in ops)

    return RouteResult(
        method=name,
        success=True,
        ops=ops,
        l2p_init=tuple(l2p0),
        nodes_expanded=n_swaps,
        nodes_generated=n_swaps,
        runtime=time.perf_counter() - t0,
    )


def bfs_route(
    problem: RoutingProblem,
    l2p0: Tuple[int, ...],
    *,
    max_nodes: int = 50_000,
    time_limit: Optional[float] = None,
    name: str = "BFS",
) -> RouteResult:
    """Execute uninformed Breadth-First Search over SWAP sequences.

    Treats every SWAP as cost 1 and explores layer-by-layer. Guarantees minimal
    SWAP count on small problem instances but lacks noise awareness and scalability.

    The search is bounded by `max_nodes` **only**. Expansion order is fully
    determined by `hw.edges`, which is sorted, so the same instance and the same
    `max_nodes` always produce the same result regardless of machine speed or load.

    `time_limit` defaults to None, meaning no clock bound. It exists only as an
    escape hatch for interactive use; if it fires, the result is reported as an
    **environment failure**, not as a routing outcome, because a wall-clock bound
    makes the row depend on machine load (KNOWN_ISSUES K-24). Do not set it for
    any run whose output is committed.
    """
    t0 = time.perf_counter()
    root = problem.initial_node(l2p0)
    q = deque([root])
    seen = {(root.l2p, root.done)}
    expanded = 0
    generated = 0

    while q:
        node = q.popleft()
        if not node.frontier:
            return RouteResult(
                method=name,
                success=True,
                ops=problem.trace_ops(node),
                l2p_init=tuple(l2p0),
                nodes_expanded=expanded,
                nodes_generated=generated,
                runtime=time.perf_counter() - t0,
            )

        # Node bound. Deterministic: depends only on the instance and max_nodes.
        if expanded >= max_nodes:
            return RouteResult(
                method=name,
                success=False,
                nodes_expanded=expanded,
                nodes_generated=generated,
                runtime=time.perf_counter() - t0,
                note=f"BFS stopped: node limit reached ({expanded} states expanded, "
                f"max_nodes={max_nodes})",
            )

        # Clock bound, off by default. Non-deterministic by construction, so it is
        # labelled an environment failure and never reads as a routing result (K-24).
        if time_limit is not None and (time.perf_counter() - t0) > time_limit:
            elapsed = time.perf_counter() - t0
            return RouteResult(
                method=name,
                success=False,
                nodes_expanded=expanded,
                nodes_generated=generated,
                runtime=elapsed,
                note=f"ENVIRONMENT FAILURE: BFS stopped by the wall-clock limit after "
                f"{elapsed:.2f}s (time_limit={time_limit}s) with {expanded} states "
                f"expanded of max_nodes={max_nodes}. This is not a routing result: "
                f"it depends on machine load and will not reproduce (K-24).",
            )

        expanded += 1
        for u, v in problem.candidates(node, restrict=False):
            c = problem.apply_swap(node, u, v)
            generated += 1
            k = (c.l2p, c.done)
            if k not in seen:
                seen.add(k)
                q.append(c)

    # Queue drained: the reachable state space was exhausted below max_nodes.
    # This is a property of the instance, not of the budget, and it reproduces.
    return RouteResult(
        method=name,
        success=False,
        nodes_expanded=expanded,
        nodes_generated=generated,
        runtime=time.perf_counter() - t0,
        note=f"BFS stopped: reachable state space exhausted after {expanded} states "
        f"expanded (below max_nodes={max_nodes}); no routing exists under this "
        f"action set from this initial layout",
    )
