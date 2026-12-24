"""Property tests for the heuristic and the search, against exhaustive search.

Replaces the single-instance assertions in `test_core.py` for the two properties the
optimality argument rests on (PROJECT_BRIEF.md section 6, fix item 15). Roughly 200 random
small instances are generated; each is small enough that an exhaustive uniform-cost
search over the *unrestricted* action set is tractable, giving a ground-truth optimum
to compare against.

The reference search in this module is written independently of `astar.py`: it uses
only `RoutingProblem.initial_node`, `.apply_swap` and `.candidates`, and derives each
step cost as the difference in accumulated `g`. If the heuristic and the reference
shared code, agreement between them would prove nothing.

Properties checked:

  1. Admissibility   h(n) <= h*(n), where h* is the true optimal remaining cost.
                     Checked at the root and at every node along an optimal path.
  2. Consistency     h(n) <= c(n, a, n') + h(n') for every transition.
  3. Exactness       Unrestricted A* with w = 1 returns exactly the optimal cost.
  4. Soundness       Every returned schedule is legal and executes every gate.

The restriction gap (restricted vs unrestricted action set) is measured by
`scripts/measure_restriction_gap.py`, not here: a gap is a quantity to report, not a
property to assert.
"""

from __future__ import annotations

import heapq
import itertools
import math
from typing import Dict, List, Optional, Tuple

import pytest
from qiskit import QuantumCircuit

from candor.astar import astar_route
from candor.circuit import DependencyDAG, prepare_circuit
from candor.hardware import grid, line
from candor.problem import Node, RoutingProblem

EPS = 1e-9

# ---------------------------------------------------------------------------
# Instance generation
# ---------------------------------------------------------------------------

_DEVICES = [
    ("line_5", lambda: line(5, seed=1)),
    ("line_6", lambda: line(6, seed=2)),
    ("grid_2x3", lambda: grid(2, 3, seed=3)),
    ("grid_2x4", lambda: grid(2, 4, seed=4)),
    ("grid_3x3", lambda: grid(3, 3, seed=5)),
]


def _random_cx_circuit(n_log: int, n_gates: int, seed: int) -> QuantumCircuit:
    """A circuit of CX gates on random distinct pairs.

    Deliberately plain: only CX, so every gate is a routing constraint and nothing
    depends on how exotic gates are classified. Reproducible from the seed alone.
    """
    rng = __import__("random").Random(seed)
    qc = QuantumCircuit(n_log)
    for _ in range(n_gates):
        a, b = rng.sample(range(n_log), 2)
        qc.cx(a, b)
    return qc


def _seeded_placement(n_log: int, n_phys: int, seed: int) -> Tuple[int, ...]:
    """An injective logical->physical map drawn from the seed, reproducible."""
    rng = __import__("random").Random(10_000 + seed)
    return tuple(rng.sample(range(n_phys), n_log))


def _instances() -> List[Tuple[str, QuantumCircuit, object, Tuple[int, ...], bool]]:
    """About 200 small instances, spread over devices, widths, depths and commutation."""
    out = []
    seed = 0
    for dev_name, dev_fn in _DEVICES:
        hw = dev_fn()
        for n_log in (3, 4):
            if n_log > hw.n:
                continue
            for n_gates in (2, 3, 4, 5):
                for _ in range(5):
                    seed += 1
                    commute = bool(seed % 2)
                    circ = _random_cx_circuit(n_log, n_gates, seed)
                    dag = DependencyDAG(prepare_circuit(circ), commutative=commute)
                    # A seeded placement, NOT the trivial one. Under a trivial layout
                    # on a line, logical i sits on physical i, so adjacent logical
                    # pairs are already adjacent and most instances need zero SWAPs -
                    # which would make every property hold vacuously.
                    l2p0 = _seeded_placement(dag.n_qubits, hw.n, seed)
                    out.append((f"{dev_name}-s{seed}", circ, hw, l2p0, commute))
    return out


INSTANCES = _instances()


def _problem(hw, circ, commute, beta=5.0):
    dag = DependencyDAG(prepare_circuit(circ), commutative=commute)
    return RoutingProblem(hw, dag, beta=beta)


# ---------------------------------------------------------------------------
# Independent exhaustive reference (uniform-cost / Dijkstra, unrestricted actions)
# ---------------------------------------------------------------------------

def exhaustive_optimum(
    problem: RoutingProblem,
    l2p0: Tuple[int, ...],
    *,
    cap: int = 400_000,
) -> Tuple[Optional[float], Optional[List[Node]]]:
    """Return (optimal cost, an optimal path) by uniform-cost search.

    Uses the unrestricted action set, so this is the true optimum over the full SWAP
    space from the given initial layout. Returns (None, None) if the cap is reached,
    so a too-large instance is skipped rather than silently treated as optimal.
    """
    root = problem.initial_node(l2p0)
    if not root.frontier:
        return 0.0, [root]

    best: Dict[Tuple[Tuple[int, ...], int], float] = {(root.l2p, root.done): 0.0}
    tie = itertools.count()
    pq: List[Tuple[float, int, Node]] = [(0.0, next(tie), root)]
    expanded = 0

    while pq:
        g, _, node = heapq.heappop(pq)
        key = (node.l2p, node.done)
        if g > best.get(key, math.inf) + EPS:
            continue
        if not node.frontier:
            path = []
            cur: Optional[Node] = node
            while cur is not None:
                path.append(cur)
                cur = cur.parent
            return g, list(reversed(path))

        expanded += 1
        if expanded > cap:
            return None, None

        for u, v in problem.candidates(node, restrict=False):
            child = problem.apply_swap(node, u, v)
            ckey = (child.l2p, child.done)
            if child.g < best.get(ckey, math.inf) - EPS:
                best[ckey] = child.g
                heapq.heappush(pq, (child.g, next(tie), child))

    return None, None


def replay(problem: RoutingProblem, l2p0, ops) -> Tuple[float, int, bool]:
    """Replay a returned schedule through the real transition function.

    `astar_route` does not populate `swaps` or `swap_cost`; `pipeline.route` fills
    those in afterwards via `evaluate()`, and `swap_cost` there is recomputed with
    the real coupler errors regardless of what the search optimised. Neither is
    therefore usable as "the cost this search achieved".

    Replaying the SWAP sequence through `apply_swap` gives the search's own accrued
    g under the problem's own pricing, which is the quantity comparable with the
    reference optimum.

    Returns (cost, swap_count, completed).
    """
    node = problem.initial_node(l2p0)
    swaps = 0
    for op in ops:
        if op and op[0] == "swap":
            node = problem.apply_swap(node, op[1], op[2])
            swaps += 1
    n_two_q = sum(1 for g in problem.dag.gates if len(g.qubits) == 2)
    completed = not node.frontier and bin(node.done).count("1") == n_two_q
    return node.g, swaps, completed


# ---------------------------------------------------------------------------
# Sanity checks on the harness itself
# ---------------------------------------------------------------------------

def test_the_instance_set_is_the_promised_size():
    assert 150 <= len(INSTANCES) <= 260, (
        f"generated {len(INSTANCES)} instances; the suite is specified as about 200"
    )


def test_instances_span_devices_widths_and_commutation():
    devs = {name.rsplit("-", 1)[0] for name, *_ in INSTANCES}
    assert len(devs) == len(_DEVICES)
    assert {c for *_, c in INSTANCES} == {True, False}


def test_the_instance_set_is_not_vacuous():
    """Most instances must actually require routing.

    If the initial layout already satisfies every gate, h is 0 at the root and every
    property below holds for free. This guards the suite against quietly becoming a
    test of nothing - which it was on a first attempt with a trivial layout.
    """
    nontrivial = 0
    optima = []
    for _name, circ, hw, l2p0, commute in INSTANCES:
        problem = _problem(hw, circ, commute)
        root = problem.initial_node(l2p0)
        if root.frontier:
            nontrivial += 1
        opt, _ = exhaustive_optimum(problem, l2p0, cap=60_000)
        if opt is not None:
            optima.append(opt)

    frac = nontrivial / len(INSTANCES)
    assert frac >= 0.6, (
        f"only {nontrivial}/{len(INSTANCES)} ({frac:.0%}) instances need any routing; "
        "the suite is close to vacuous"
    )
    needs_swaps = sum(1 for o in optima if o > 0)
    assert needs_swaps >= 0.5 * len(optima), (
        f"only {needs_swaps}/{len(optima)} solvable instances have a non-zero optimum"
    )
    print(
        f"\nnon-vacuity: {nontrivial}/{len(INSTANCES)} need routing; "
        f"{needs_swaps}/{len(optima)} have a non-zero optimal cost"
    )


# ---------------------------------------------------------------------------
# 1. Admissibility:  h(n) <= h*(n)
# ---------------------------------------------------------------------------

def test_heuristic_is_admissible_across_the_instance_set():
    """h must never exceed the true optimal remaining cost, at any node.

    Checked at the root and at every node on an optimal path, by re-solving the
    remaining problem exactly from each of those nodes.
    """
    checked_instances = 0
    checked_nodes = 0
    skipped = 0
    violations = []

    for name, circ, hw, l2p0, commute in INSTANCES:
        problem = _problem(hw, circ, commute)
        opt, path = exhaustive_optimum(problem, l2p0)
        if opt is None:
            skipped += 1
            continue
        checked_instances += 1

        remaining = opt
        for node in path:
            h = problem.h(node)
            checked_nodes += 1
            if h > remaining + EPS:
                violations.append((name, h, remaining))
            # Cost still to pay from this node onwards.
            remaining = opt - node.g

    assert checked_instances >= 100, (
        f"only {checked_instances} instances were exactly solvable; "
        f"{skipped} hit the cap. The property test needs a real sample."
    )
    assert not violations, (
        f"h exceeded the true optimum on {len(violations)} node(s): {violations[:5]}"
    )
    print(
        f"\nadmissibility: {checked_nodes} nodes across {checked_instances} instances, "
        f"0 violations ({skipped} instances skipped at the cap)"
    )


# ---------------------------------------------------------------------------
# 2. Consistency:  h(n) <= c(n, a, n') + h(n')
# ---------------------------------------------------------------------------

def test_heuristic_is_consistent_across_the_instance_set():
    """Monotonicity over every transition reachable within a bounded sweep.

    Consistency is what lets A* close a state permanently. It is checked on
    transitions directly, so no exhaustive solve is needed and every instance
    contributes.
    """
    checked = 0
    violations = []

    for name, circ, hw, l2p0, commute in INSTANCES:
        problem = _problem(hw, circ, commute)
        root = problem.initial_node(l2p0)

        # Bounded breadth-first sweep of the state space around the root.
        frontier = [root]
        seen = {(root.l2p, root.done)}
        for _depth in range(3):
            nxt = []
            for node in frontier:
                if not node.frontier:
                    continue
                h_n = problem.h(node)
                for u, v in problem.candidates(node, restrict=False):
                    child = problem.apply_swap(node, u, v)
                    step = child.g - node.g
                    h_c = problem.h(child)
                    checked += 1
                    if h_n > step + h_c + EPS:
                        violations.append((name, h_n, step, h_c))
                    key = (child.l2p, child.done)
                    if key not in seen:
                        seen.add(key)
                        nxt.append(child)
            frontier = nxt[:40]  # keep the sweep bounded

    assert checked > 10_000, f"only {checked} transitions checked; sweep too small"
    assert not violations, (
        f"h was inconsistent on {len(violations)} transition(s): {violations[:5]}"
    )
    print(f"\nconsistency: {checked} transitions, 0 violations")


def test_every_swap_costs_at_least_one():
    """The admissibility argument needs c >= 1 for every action.

    h counts hops, so if a SWAP could cost less than 1 the bound would not hold.
    """
    bad = []
    for name, circ, hw, l2p0, commute in INSTANCES[:60]:
        problem = _problem(hw, circ, commute)
        node = problem.initial_node(l2p0)
        if not node.frontier:
            continue
        for u, v in problem.candidates(node, restrict=False):
            step = problem.apply_swap(node, u, v).g - node.g
            if step < 1.0 - EPS:
                bad.append((name, (u, v), step))
    assert not bad, f"SWAPs cheaper than 1.0 break admissibility: {bad[:5]}"


# ---------------------------------------------------------------------------
# 3. Exactness: unrestricted A* with w = 1 reaches the optimum
# ---------------------------------------------------------------------------

def test_unrestricted_astar_matches_the_exhaustive_optimum():
    """With the full action set and w = 1, A* must return the exact optimal cost.

    This is the claim the optimality argument actually supports, and it is checked
    against an independently written reference rather than against itself.
    """
    agreed = 0
    skipped = 0
    disagreements = []

    for name, circ, hw, l2p0, commute in INSTANCES:
        problem = _problem(hw, circ, commute)
        opt, _ = exhaustive_optimum(problem, l2p0)
        if opt is None:
            skipped += 1
            continue

        res = astar_route(
            problem, l2p0, weight=1.0, restrict_swaps=False,
            max_nodes=400_000, name="A*-exact",
        )
        if not res.success or res.fallback:
            disagreements.append((name, "did not complete", res.note))
            continue
        cost, _swaps, completed = replay(problem, l2p0, res.ops)
        if not completed:
            disagreements.append((name, "schedule left gates unexecuted", res.note))
        elif abs(cost - opt) > 1e-6:
            disagreements.append((name, cost, opt))
        else:
            agreed += 1

    assert agreed >= 100, f"only {agreed} instances compared ({skipped} skipped)"
    assert not disagreements, (
        f"unrestricted A* disagreed with exhaustive search on {len(disagreements)} "
        f"instance(s): {disagreements[:5]}"
    )
    print(f"\nexactness: {agreed} instances agreed exactly ({skipped} skipped at the cap)")


# ---------------------------------------------------------------------------
# 4. Soundness of the returned schedule
# ---------------------------------------------------------------------------

def test_returned_schedules_execute_every_gate_on_adjacent_qubits():
    """Replay each schedule and check legality independently of verify.py."""
    bad = []
    for name, circ, hw, l2p0, commute in INSTANCES[:80]:
        problem = _problem(hw, circ, commute)
        res = astar_route(
            problem, l2p0, weight=1.0, restrict_swaps=False,
            max_nodes=200_000, name="A*-exact",
        )
        if not res.success or res.fallback:
            continue

        l2p = list(l2p0)
        executed = set()
        for op in res.ops:
            if op[0] == "swap":
                _, u, v = op
                if not hw.has_edge(u, v):
                    bad.append((name, "swap on a missing coupler", (u, v)))
                inv = {p: q for q, p in enumerate(l2p)}
                if u in inv and v in inv:
                    l2p[inv[u]], l2p[inv[v]] = v, u
                elif u in inv:
                    l2p[inv[u]] = v
                elif v in inv:
                    l2p[inv[v]] = u
            elif op[0] == "gate":
                gi = op[1]
                gate = problem.dag.gates[gi]
                if len(gate.qubits) == 2:
                    a, b = (l2p[q] for q in gate.qubits)
                    if not hw.has_edge(a, b):
                        bad.append((name, "gate on a missing coupler", (a, b)))
                executed.add(gi)

        expected = {i for i, g in enumerate(problem.dag.gates) if len(g.qubits) == 2}
        if executed != expected:
            bad.append((name, "gates missing from the schedule", expected - executed))

    assert not bad, f"illegal or incomplete schedules: {bad[:5]}"


@pytest.mark.parametrize("weight", [1.0, 1.5, 2.0])
def test_inflated_weight_never_beats_the_optimum(weight):
    """w > 1 may cost more than optimal, but must never report less.

    A result below the true optimum would mean the cost accounting is wrong, which
    would invalidate every comparison in the study.
    """
    below = []
    for name, circ, hw, l2p0, commute in INSTANCES[:50]:
        problem = _problem(hw, circ, commute)
        opt, _ = exhaustive_optimum(problem, l2p0)
        if opt is None:
            continue
        res = astar_route(
            problem, l2p0, weight=weight, restrict_swaps=False,
            max_nodes=200_000, name=f"A*-w{weight}",
        )
        if res.success and not res.fallback:
            cost, _s, completed = replay(problem, l2p0, res.ops)
            if completed and cost < opt - 1e-6:
                below.append((name, cost, opt))
    assert not below, f"reported a cost below the true optimum at w={weight}: {below[:5]}"
