"""Noise-Weighted, Commutativity-Aware A* Qubit Routing Search Algorithm.

Implements the informed state-space heuristic search algorithm:
f(n) = g(n) + weight * h(n)

Key Properties:
- When weight = 1.0 and restrict_swaps = False:
  Guaranteed global cost-optimal routing under the cost model.
- When weight = 1.0 and restrict_swaps = True (Default):
  Optimal with respect to the restricted action set of frontier-touching SWAPs only.
  This is NOT optimality over all SWAPs, and `RouteResult.optimal` is correctly left
  False in this configuration. The gap between restricted and unrestricted search is
  unmeasured; measuring it is fix item 17 (KNOWN_ISSUES K-13). An earlier version of
  this docstring claimed "99%+ optimality", which no measurement in this repository
  supports.
- When weight > 1.0:
  Weighted A* (bounded sub-optimal search, significantly faster for very deep circuits).
- Budget Fail-Safe:
  If the search node expansion limit or wall-clock time limit is reached before
  finding the goal, the router gracefully switches to a greedy completion routine
  from the most promising open frontier state, guaranteeing successful termination.
"""

from __future__ import annotations
import heapq
import itertools
import time
from typing import Any, Dict, List, Optional, Tuple

from .problem import RoutingProblem, RouteResult, Node
from .baselines import greedy_finish_node

# Which open state the greedy routine completes when the budget runs out
# (docs/FALLBACK_EXPERIMENT.md section 2).
HANDOVER_POLICIES = ("lowest-h", "most-gates", "lowest-f", "lowest-f-sum", "best-finish")
BEST_FINISH_K = 100


def complete_greedily(problem: RoutingProblem, open_heap: List[Tuple], policy: str) -> Tuple[Node, Node]:
    """Pick one open state by `policy` and finish its route greedily.

    `open_heap` holds (f, h, generation order, node) entries and must not be empty. Returns
    the state handed over and the state its completion ends in.
    """
    if policy == "lowest-h":
        start = min(open_heap, key=lambda entry: (entry[1], entry[3].g))[3]
    elif policy == "lowest-f":
        start = min(open_heap, key=lambda e: (e[3].g + max(problem.remaining_hops(e[3]), default=0), e[2]))[3]
    elif policy == "lowest-f-sum":
        start = min(open_heap, key=lambda e: (e[3].g + sum(problem.remaining_hops(e[3])), e[2]))[3]
    elif policy == "most-gates":
        start = min(open_heap, key=lambda e: (-problem.gates_done(e[3]), e[3].g, e[2]))[3]
    elif policy == "best-finish":
        ranked = [(-problem.gates_done(e[3]), e[3].g, e[2], e[3]) for e in open_heap]
        heapq.heapify(ranked)
        seen, best = set(), None
        while ranked and len(seen) < BEST_FINISH_K:
            _, _, order, node = heapq.heappop(ranked)
            if (node.l2p, node.done) in seen:  # a costlier path to a state already tried
                continue
            seen.add((node.l2p, node.done))
            end = greedy_finish_node(problem, node)
            score = (bool(end.frontier), end.g)
            if best is None or score < best[0]:
                best = (score, node, end)
        return best[1], best[2]
    else:
        raise ValueError(f"Unknown hand-over policy '{policy}'. Choose from {HANDOVER_POLICIES}.")
    return start, greedy_finish_node(problem, start)


def astar_route(
    problem: RoutingProblem,
    l2p0: Tuple[int, ...],
    *,
    weight: float = 1.0,
    restrict_swaps: bool = True,
    max_nodes: int = 50_000,
    time_limit: Optional[float] = None,
    record_trace: int = 0,
    name: str = "A*",
    handover: str = "best-finish",
) -> RouteResult:
    """Execute A* search to find a low-noise, minimal-SWAP routing schedule.

    Args:
        problem: Initialized RoutingProblem instance.
        l2p0: Initial logical-to-physical qubit mapping tuple.
        weight: Heuristic inflation factor w in f(n) = g(n) + w * h(n).
        restrict_swaps: If True, only evaluate SWAPs adjacent to current ready gates.
        max_nodes: Maximum number of states expanded before greedy fallback.
            This is the bound that makes the search terminate, and it is a property
            of the instance, so the same instance stops at the same state everywhere.
        time_limit: Optional wall-clock bound in seconds. **Off by default**
            (KNOWN_ISSUES K-29). A clock bound makes the routing result depend on
            machine speed and load: a slow or busy machine stops the search earlier
            and returns a different circuit. When it is set and fires, the result is
            labelled an environment failure rather than a routing outcome, because
            it does not reproduce. `max_nodes` already guarantees termination.
        record_trace: Number of expansion steps to record for convergence inspection.
        name: Name tag for this compilation run.
        handover: Which open state is completed greedily when the budget runs out, one of
            HANDOVER_POLICIES. It has no effect on a search that finishes.

    Returns:
        RouteResult containing the scheduled operations and performance metrics.
    """
    if handover not in HANDOVER_POLICIES:
        raise ValueError(f"Unknown hand-over policy '{handover}'. Choose from {HANDOVER_POLICIES}.")
    t0 = time.perf_counter()
    root = problem.initial_node(l2p0)
    counter = itertools.count()

    # Open Priority Queue: (f_score, h_score, tie_breaker_id, node)
    open_heap = [(weight * problem.h(root), problem.h(root), next(counter), root)]
    # Closed Map: (l2p_tuple, done_bitmask) -> minimum g_cost discovered
    best_g: Dict[Tuple[Tuple[int, ...], int], float] = {(root.l2p, root.done): root.g}

    expanded = 0
    generated = 1
    trace: List[Dict[str, Any]] = []
    goal: Optional[Node] = None
    note = ""
    # Why the loop exited. None means it ran to completion or drained naturally;
    # anything else means a bound stopped it, and the search space was NOT explored.
    stopped_by: Optional[str] = None

    while open_heap:
        f, h, _, node = heapq.heappop(open_heap)
        key = (node.l2p, node.done)

        # Skip stale entries if a cheaper path to this state was already expanded
        if best_g.get(key, float("inf")) < node.g - 1e-12:
            continue

        # Goal test: all gates in circuit DAG have been scheduled
        if not node.frontier:
            goal = node
            break

        # Node bound. Deterministic: depends only on the instance and max_nodes,
        # so the same instance stops at the same state on every machine.
        if expanded >= max_nodes:
            stopped_by = "nodes"
            note = (
                f"budget exhausted: node limit reached ({expanded} states expanded, "
                f"max_nodes={max_nodes}) -> greedy completion"
            )
            break

        # Clock bound, off by default. Non-deterministic by construction, so when it
        # fires the result is labelled an environment failure and never reads as a
        # routing outcome (KNOWN_ISSUES K-29). Keeping it available is deliberate:
        # an interactive caller may want an escape hatch, but it must never be the
        # thing that decided a published number.
        if time_limit is not None and (time.perf_counter() - t0) > time_limit:
            elapsed = time.perf_counter() - t0
            stopped_by = "clock"
            note = (
                f"ENVIRONMENT FAILURE: A* stopped by the wall-clock limit after "
                f"{elapsed:.2f}s (time_limit={time_limit}s) with only {expanded} of "
                f"max_nodes={max_nodes} states expanded -> greedy completion. This "
                f"result depends on machine speed and does not reproduce; rerun "
                f"without a time_limit before quoting it (K-29)."
            )
            break

        expanded += 1

        # Record trajectory snapshot for convergence visualization
        if record_trace and len(trace) < record_trace:
            trace.append({
                "step": expanded,
                "g": node.g,
                "h": h,
                "f": f,
                "l2p": node.l2p,
                "ops": node.ops,
                "frontier": len(node.frontier),
                "open": len(open_heap),
            })

        # Expand successor states
        for (u, v) in problem.candidates(node, restrict=restrict_swaps):
            child = problem.apply_swap(node, u, v)
            generated += 1
            child_key = (child.l2p, child.done)

            if child.g < best_g.get(child_key, float("inf")) - 1e-12:
                best_g[child_key] = child.g
                hc = problem.h(child)
                fc = child.g + weight * hc
                heapq.heappush(open_heap, (fc, hc, next(counter), child))

    optimal = (goal is not None) and (weight == 1.0) and (not restrict_swaps)
    # A result completed by the greedy fail-safe is not a search result. Flag it
    # explicitly so no consumer can mistake it for one (KNOWN_ISSUES K-3).
    fallback = goal is None

    if goal is None:
        # Fallback: complete greedily from the most promising open node
        if not open_heap:
            # An empty open list means different things depending on why the loop
            # ended, and conflating them states something false. If a bound stopped
            # the search, the space was not exhausted -- the search simply never
            # looked. Reporting that as "exhausted without solution" asserts that no
            # routing exists, which is a claim the search did not establish.
            if stopped_by == "nodes":
                exhausted_note = (
                    f"no result: the node limit stopped the search with an empty open "
                    f"list ({expanded} states expanded, max_nodes={max_nodes}). The "
                    f"state space was NOT exhausted and no conclusion about solvability "
                    f"follows; raise max_nodes."
                )
            elif stopped_by == "clock":
                exhausted_note = (
                    f"ENVIRONMENT FAILURE: the wall-clock limit stopped the search with "
                    f"an empty open list after {expanded} states expanded "
                    f"(time_limit={time_limit}s). The state space was NOT exhausted and "
                    f"no conclusion about solvability follows; rerun without a "
                    f"time_limit (K-29)."
                )
            else:
                exhausted_note = (
                    f"search space exhausted without solution after {expanded} states "
                    f"expanded (below max_nodes={max_nodes}); no routing exists under "
                    f"this action set from this initial layout"
                )
            return RouteResult(
                method=name,
                success=False,
                fallback=(stopped_by is not None),
                note=exhausted_note,
                nodes_expanded=expanded,
                nodes_generated=generated,
                runtime=time.perf_counter() - t0,
            )
        _, end = complete_greedily(problem, open_heap, handover)
        ops = problem.trace_ops(end)
        if not note:
            # Reached when the heap drained into a fallback without either bound
            # firing. Name that, rather than implying a budget stop.
            note = (
                f"greedy completion after {expanded} states expanded "
                f"(neither bound fired; open list could not reach the goal)"
            )
    else:
        ops = problem.trace_ops(goal)
        if weight == 1.0 and restrict_swaps:
            note = "optimal w.r.t. relevant-SWAP action set"

    return RouteResult(
        method=name,
        success=True,
        optimal=optimal,
        fallback=fallback,
        ops=ops,
        l2p_init=tuple(l2p0),
        nodes_expanded=expanded,
        nodes_generated=generated,
        runtime=time.perf_counter() - t0,
        note=note,
        trace=trace,
    )
