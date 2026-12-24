"""A* must not be bounded by the clock (KNOWN_ISSUES K-29).

`astar_route` carried `time_limit: float = 60.0` and the pipeline forwarded
`--time-limit 30.0` into it, so a slow or loaded machine stopped the search earlier
and returned a different circuit. `max_nodes` already guarantees termination, and
unlike the clock it is a property of the instance.

This was latent rather than active: the committed QAOA-10 fallbacks reached 20,000
states in well under the 30 s limit. Two things made it worth closing anyway.

1. The margin was measured under `tracemalloc`. Removing tracing (K-12) made the
   searches 4-8x faster, so the committed margin was the *pessimistic* one -- but
   the memory pass still runs traced, at 12.3 s for qaoa_10 against a 30 s limit.
2. With timing and memory now measured in two separate passes, a clock bound could
   fire in the traced pass and not the untraced one, producing two different
   circuits for the same CSV row.

These tests mirror tests/test_bfs_determinism.py, which pins the same fix for BFS.
"""

from __future__ import annotations

import inspect
import time

import pytest

from candor import load_backend
from candor.astar import astar_route
from candor.benchmarks import SUITE
from candor.circuit import DependencyDAG, prepare_circuit
from candor.placement import greedy_placement
from candor.pipeline import route
from candor.problem import RoutingProblem


@pytest.fixture(scope="module")
def hw():
    return load_backend("synthetic")


def _problem(hw, circuit_name, beta=10.0, commutative=False):
    """Build the same problem the pipeline builds, so the tests bind real behaviour."""
    dag = DependencyDAG(prepare_circuit(SUITE[circuit_name]()), commutative=commutative)
    problem = RoutingProblem(hw, dag, beta=beta)
    return problem, greedy_placement(dag, hw)


# ---------------------------------------------------------------------------
# The bound is off, and not reachable through the pipeline
# ---------------------------------------------------------------------------

def test_astar_has_no_clock_bound_by_default():
    assert inspect.signature(astar_route).parameters["time_limit"].default is None, (
        "astar_route has a wall-clock default again; that is the K-29 defect"
    )


def test_pipeline_does_not_forward_a_clock_bound_to_astar(hw):
    """Driven, not read: an impossible limit must not change the outcome."""
    res, _ = route(SUITE["qaoa_6"](), hw, method="A*-noise+comm", region=False,
                   beta=10.0, max_nodes=20_000, verify=False, time_limit=1e-9)
    assert res.success
    assert "ENVIRONMENT FAILURE" not in res.note, (
        "a clock bound reached the search through route(); K-29 has regressed"
    )


def test_the_pipeline_source_does_not_pass_time_limit_to_astar():
    import candor.pipeline as pipeline

    src = inspect.getsource(pipeline.route)
    astar_call = src[src.index("astar_route("):]
    astar_call = astar_call[:astar_call.index(")")]
    assert "time_limit" not in astar_call, (
        "route() forwards time_limit into astar_route again (K-29)"
    )


# ---------------------------------------------------------------------------
# When a bound does stop the search, the note says which one
# ---------------------------------------------------------------------------

def test_node_limit_stop_names_the_node_limit(hw):
    problem, l2p0 = _problem(hw, "qaoa_10")
    res = astar_route(problem, l2p0, max_nodes=500)
    assert res.fallback is True
    assert "node limit reached" in res.note
    assert "max_nodes=500" in res.note
    assert "ENVIRONMENT FAILURE" not in res.note


def test_clock_stop_is_labelled_an_environment_failure(hw):
    """The escape hatch still exists, but cannot read as a routing outcome."""
    problem, l2p0 = _problem(hw, "qaoa_10")
    res = astar_route(problem, l2p0, max_nodes=50_000, time_limit=1e-9)
    assert res.fallback is True
    assert "ENVIRONMENT FAILURE" in res.note
    assert "K-29" in res.note
    assert "time_limit" in res.note


# ---------------------------------------------------------------------------
# An empty open list must not be reported as proof that no routing exists
# ---------------------------------------------------------------------------

def test_a_bound_stop_is_not_reported_as_an_exhausted_state_space(hw):
    """Found while writing these tests, and a defect in its own right.

    When a bound stopped the loop right after the root was popped, the open list
    was empty and the result read "search space exhausted without solution" --
    asserting that no routing exists, which the search never established. A caller
    could not distinguish "proved unsolvable" from "never looked".
    """
    problem, l2p0 = _problem(hw, "qaoa_10")

    by_clock = astar_route(problem, l2p0, max_nodes=50_000, time_limit=1e-9)
    assert by_clock.success is False
    assert "NOT exhausted" in by_clock.note
    assert "no conclusion about solvability" in by_clock.note
    assert "exhausted without solution" not in by_clock.note

    by_nodes = astar_route(problem, l2p0, max_nodes=0)
    assert by_nodes.success is False
    assert "NOT exhausted" in by_nodes.note
    assert "raise max_nodes" in by_nodes.note
    assert "exhausted without solution" not in by_nodes.note


def test_a_bound_stop_with_no_result_is_flagged_as_a_fallback(hw):
    """success=False is not enough; the row must also not read as a clean search."""
    problem, l2p0 = _problem(hw, "qaoa_10")
    res = astar_route(problem, l2p0, max_nodes=0)
    assert res.fallback is True, (
        "a budget stop that produced nothing is still not a search result"
    )


def test_the_two_stop_reasons_are_distinguishable(hw):
    problem, l2p0 = _problem(hw, "qaoa_10")
    by_nodes = astar_route(problem, l2p0, max_nodes=500)
    by_clock = astar_route(problem, l2p0, max_nodes=50_000, time_limit=1e-9)
    assert by_nodes.note != by_clock.note
    assert "max_nodes=500" in by_nodes.note
    assert ("ENVIRONMENT FAILURE" in by_clock.note) and (
        "ENVIRONMENT FAILURE" not in by_nodes.note
    )


# ---------------------------------------------------------------------------
# Reproducibility, which is the point of the fix
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("circuit", ["qaoa_6", "qaoa_10", "qft_6"])
def test_repeated_runs_agree_exactly(hw, circuit):
    problem, l2p0 = _problem(hw, circuit)
    runs = []
    for _ in range(3):
        r = astar_route(problem, l2p0, max_nodes=20_000)
        runs.append((r.success, r.fallback, r.nodes_expanded, r.nodes_generated,
                     len(r.ops), r.note))
    assert runs[0] == runs[1] == runs[2], f"{circuit} did not reproduce: {runs}"


def test_a_budget_stop_is_reproducible_under_load(hw):
    """The same instance must stop at the same state on a busy machine.

    This is the property a clock bound destroys and a node bound preserves. A spin
    loop between the runs stands in for load.
    """
    problem, l2p0 = _problem(hw, "qaoa_10")
    first = astar_route(problem, l2p0, max_nodes=2_000)

    end = time.perf_counter() + 0.3
    while time.perf_counter() < end:
        pass

    second = astar_route(problem, l2p0, max_nodes=2_000)

    assert first.nodes_expanded == second.nodes_expanded == 2_000
    assert first.note == second.note
    assert len(first.ops) == len(second.ops)


def test_committed_fallback_rows_stop_on_nodes_not_the_clock(hw):
    """The three QAOA-10 fallbacks must be node-bounded, as the CSV claims."""
    for method, comm in (("A*-hop", False), ("A*-noise+comm", True)):
        res, _ = route(SUITE["qaoa_10"](), hw, method=method, region=False,
                       beta=10.0, max_nodes=20_000, verify=False)
        assert res.success
        if res.fallback:
            assert "node limit reached" in res.note, (
                f"{method} fell back for a reason other than the node budget: {res.note}"
            )
            assert "max_nodes=20000" in res.note


def test_a_completed_search_is_not_labelled_a_budget_stop(hw):
    """Guards the note rewrite: a clean solve must keep its own note."""
    problem, l2p0 = _problem(hw, "qaoa_6")
    res = astar_route(problem, l2p0, max_nodes=50_000)
    assert res.fallback is False
    assert "budget exhausted" not in res.note
    assert "ENVIRONMENT FAILURE" not in res.note
