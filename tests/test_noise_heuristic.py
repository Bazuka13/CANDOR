"""The noise-weighted heuristic h = (max distance - 1) * (1 + beta * lowest coupler error).

It must stay a lower bound, keep the exact cost of the unrestricted search, and leave the
default heuristic untouched. The full check is scripts/check_c1_admissibility.py.
"""
import pytest

from candor.astar import astar_route
from candor.circuit import DependencyDAG, prepare_circuit
from candor.pipeline import route
from candor.problem import RoutingProblem
from tests.test_properties_vs_exhaustive import EPS, INSTANCES, exhaustive_optimum, replay

SOME = INSTANCES[::8]
IDS = [i[0] for i in SOME]


def problem(instance, heuristic, beta=10.0):
    _, circ, hw, _, commute = instance
    return RoutingProblem(hw, DependencyDAG(prepare_circuit(circ), commutative=commute), beta=beta, heuristic=heuristic)


@pytest.mark.parametrize("instance", SOME, ids=IDS)
def test_never_above_the_true_remaining_cost_and_never_below_the_old_bound(instance):
    new, old = problem(instance, "noise"), problem(instance, "hop")
    best, path = exhaustive_optimum(new, instance[3])
    assert best is not None
    for node in path:
        assert old.h(node) <= new.h(node) <= best - node.g + EPS


@pytest.mark.parametrize("instance", SOME, ids=IDS)
def test_consistent_on_every_step_from_the_optimal_path(instance):
    p = problem(instance, "noise")
    _, path = exhaustive_optimum(p, instance[3])
    for node in path[:-1]:
        for u, v in p.candidates(node, restrict=False):
            child = p.apply_swap(node, u, v)
            assert p.h(node) <= child.g - node.g + p.h(child) + EPS


@pytest.mark.parametrize("instance", SOME, ids=IDS)
def test_unrestricted_search_still_returns_the_least_cost(instance):
    p = problem(instance, "noise")
    result = astar_route(p, instance[3], restrict_swaps=False)
    best, _ = exhaustive_optimum(p, instance[3])
    cost, _, completed = replay(p, instance[3], result.ops)
    assert completed and result.optimal and cost == pytest.approx(best, abs=1e-9)


def test_unit_is_the_cheapest_swap_on_the_device():
    p = problem(INSTANCES[0], "noise")
    assert p.h_unit == min(p.swap_cost.values()) > 1.0


def test_same_as_the_default_when_beta_is_zero():
    assert problem(INSTANCES[0], "noise", beta=0.0).h_unit == 1.0


def test_default_is_the_hop_count():
    _, circ, hw, layout, _ = INSTANCES[-1]
    dag = DependencyDAG(prepare_circuit(circ), commutative=True)
    assert RoutingProblem(hw, dag, beta=10.0).h_unit == 1.0
    assert route(circ, hw, initial_layout=layout)[1]["problem"].heuristic == "hop"
    assert route(circ, hw, initial_layout=layout, heuristic="noise")[1]["problem"].heuristic == "noise"


def test_unknown_name_is_refused():
    with pytest.raises(ValueError, match="Unknown heuristic"):
        problem(INSTANCES[0], "best")
