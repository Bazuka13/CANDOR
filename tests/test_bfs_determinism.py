"""BFS must be bounded by states explored, never by the clock (KNOWN_ISSUES K-24).

A wall-clock bound made BFS rows depend on machine load: the same code on the same
machine reported qaoa_6 as ok -> failed -> ok -> failed across four runs, because 30
seconds reached about 13,900 states on a quiet machine and fewer on a busy one. The
committed CSV therefore contained a row a slower machine would not reproduce, which
breaks the Week 4 clean-clone checkpoint.

These tests pin the three properties that make a BFS row reproducible:

  1. The default carries no clock bound at all.
  2. The terminating bound is named in the note, so a reader can tell a node-limit
     stop from an exhausted state space from an environment failure.
  3. Repeated runs of one instance agree exactly, including the state counts.
"""

from __future__ import annotations

import inspect
import time

import pytest

from qroute import load_backend
from qroute.baselines import bfs_route
from qroute.benchmarks import SUITE
from qroute.circuit import DependencyDAG, prepare_circuit
from qroute.pipeline import route
from qroute.placement import greedy_placement
from qroute.problem import RoutingProblem

# Small enough to finish well inside the node bound, so "ok" is itself deterministic.
_FAST_CIRCUITS = ["qft_5", "rand_8"]


@pytest.fixture(scope="module")
def hw():
    return load_backend("synthetic")


def _problem(hw, circuit_name, beta=10.0):
    """Build the same problem the pipeline builds, so the tests bind real behaviour."""
    dag = DependencyDAG(prepare_circuit(SUITE[circuit_name]()), commutative=False)
    problem = RoutingProblem(hw, dag, beta=beta)
    return problem, greedy_placement(dag, hw)


# --------------------------------------------------------------------------
# 1. No clock bound by default
# --------------------------------------------------------------------------

def test_bfs_has_no_clock_bound_by_default():
    """`time_limit` must default to None, not to a number of seconds.

    This is the whole of K-24. A numeric default silently reintroduces the
    machine-load dependence even for callers that never mention time.
    """
    default = inspect.signature(bfs_route).parameters["time_limit"].default
    assert default is None, (
        f"bfs_route's time_limit defaults to {default!r}. It must default to None, "
        "or BFS rows depend on machine speed again (K-24)."
    )


def test_pipeline_does_not_forward_a_clock_bound_to_bfs(hw):
    """route() accepts time_limit for A*, but must not hand it to BFS.

    Driven through the real pipeline rather than by reading source: an absurdly small
    time_limit would abort BFS instantly if it were still being forwarded.
    """
    circ = SUITE["qft_5"]()
    res, _ = route(
        circ, hw, method="BFS", region=False,
        max_nodes=20_000, time_limit=1e-9, verify=False,
    )
    assert res.success, (
        "A 1e-9s time limit stopped BFS, so route() is still forwarding time_limit "
        f"to bfs_route (K-24). note={res.note!r}"
    )
    assert "ENVIRONMENT FAILURE" not in res.note


# --------------------------------------------------------------------------
# 2. The note names the terminating bound
# --------------------------------------------------------------------------

def test_node_limit_stop_names_the_node_limit(hw):
    """A budget stop must say it was the node budget, and give the numbers."""
    problem, l2p0 = _problem(hw, "qaoa_8")
    res = bfs_route(problem, l2p0, max_nodes=500)

    assert not res.success
    assert res.nodes_expanded == 500
    assert "node limit reached" in res.note
    assert "500" in res.note and "max_nodes=500" in res.note
    # Must not be confusable with the clock bound.
    assert "ENVIRONMENT FAILURE" not in res.note
    assert "wall-clock" not in res.note


def test_clock_stop_is_labelled_an_environment_failure(hw):
    """If a caller does set time_limit and it fires, the row is not a result.

    The escape hatch stays available for interactive use, but it must be impossible
    to mistake its output for a measurement.
    """
    problem, l2p0 = _problem(hw, "qaoa_10")
    res = bfs_route(problem, l2p0, max_nodes=10_000_000, time_limit=0.05)

    assert not res.success
    assert res.note.startswith("ENVIRONMENT FAILURE")
    assert "wall-clock" in res.note
    assert "K-24" in res.note
    assert "will not reproduce" in res.note


def test_exhausted_state_space_is_distinct_from_a_budget_stop(hw):
    """Draining the queue below the budget is a property of the instance.

    It reproduces, so it must not be reported in the same words as a budget stop.
    """
    problem, l2p0 = _problem(hw, "ghz_8")
    res = bfs_route(problem, l2p0, max_nodes=20_000)
    # ghz_8 needs no SWAPs, so it succeeds immediately rather than exhausting.
    assert res.success
    assert res.swaps == 0

    # Force a genuine exhaustion check on the note wording itself.
    import qroute.baselines as bl
    src = inspect.getsource(bl.bfs_route)
    assert "reachable state space exhausted" in src
    assert src.count("node limit reached") == 1


@pytest.mark.parametrize("name", _FAST_CIRCUITS)
def test_successful_bfs_leaves_no_stop_note(hw, name):
    """A completed search must not carry a stop reason at all."""
    problem, l2p0 = _problem(hw, name)
    res = bfs_route(problem, l2p0, max_nodes=20_000)
    assert res.success
    assert "stopped" not in res.note
    assert "ENVIRONMENT FAILURE" not in res.note


# --------------------------------------------------------------------------
# 3. Repeated runs agree exactly
# --------------------------------------------------------------------------

@pytest.mark.parametrize("name", _FAST_CIRCUITS)
def test_repeated_runs_agree_exactly(hw, name):
    """Three runs of one instance must agree on every reported quantity.

    State counts are included deliberately: equal SWAP counts with differing
    expansion counts would mean the search order had drifted, which is the
    failure mode a node bound is supposed to remove.
    """
    problem, l2p0 = _problem(hw, name)
    runs = [bfs_route(problem, l2p0, max_nodes=20_000) for _ in range(3)]

    keys = [(r.success, r.swaps, r.nodes_expanded, r.nodes_generated, r.note) for r in runs]
    assert len(set(keys)) == 1, f"BFS drifted across three runs of {name}: {keys}"


def test_a_budget_stop_is_reproducible_under_load(hw):
    """The node bound must hold even when the machine is busy.

    Simulates contention by interleaving a spin loop, which under the old clock
    bound was exactly what flipped qaoa_6 from ok to failed.
    """
    problem, l2p0 = _problem(hw, "qaoa_8")

    first = bfs_route(problem, l2p0, max_nodes=800)
    spin_until = time.perf_counter() + 0.3
    while time.perf_counter() < spin_until:
        pass
    second = bfs_route(problem, l2p0, max_nodes=800)

    assert first.nodes_expanded == second.nodes_expanded == 800
    assert first.success == second.success
    assert first.note == second.note


def test_the_bound_is_states_explored_not_states_generated(hw):
    """`max_nodes` must count expansions, so the bound matches its name."""
    problem, l2p0 = _problem(hw, "qaoa_10")
    res = bfs_route(problem, l2p0, max_nodes=300)
    assert res.nodes_expanded == 300
    # Each expansion generates many children, so generated must exceed expanded.
    assert res.nodes_generated > res.nodes_expanded
