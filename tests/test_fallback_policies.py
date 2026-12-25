"""Hand-over policies and the bound over all remaining gates (docs/FALLBACK_EXPERIMENT.md).

The bound is TOQM's idea ([R6]). The full admissibility check is
scripts/check_c1_admissibility.py --heuristic remaining.
"""
import csv, inspect, os, sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from candor.astar import BEST_FINISH_K, HANDOVER_POLICIES, astar_route, complete_greedily
from candor.baselines import greedy_finish
from candor.benchmarks import qaoa_maxcut, random_cx
from candor.circuit import DependencyDAG, prepare_circuit
from candor.hardware import heavy_hex
from candor.pipeline import FROZEN_V0_2, route
from candor.placement import greedy_placement
from candor.problem import RoutingProblem
from tests.test_noise_heuristic import IDS, SOME, problem
from tests.test_properties_vs_exhaustive import EPS, exhaustive_optimum, replay

CIRCUITS = {"random": lambda: random_cx(8, depth=6, seed=1002), "qaoa": lambda: qaoa_maxcut(10, p=1, degree=3, seed=3)}


@pytest.mark.parametrize("instance", SOME, ids=IDS)
def test_bound_is_between_the_old_one_and_the_true_remaining_cost(instance):
    new, old = problem(instance, "remaining"), problem(instance, "hop")
    best, path = exhaustive_optimum(new, instance[3])
    for node in path:
        assert old.h(node) <= new.h(node) <= best - node.g + EPS


@pytest.mark.parametrize("instance", SOME, ids=IDS)
def test_bound_is_consistent_on_every_step_from_the_optimal_path(instance):
    p = problem(instance, "remaining")
    _, path = exhaustive_optimum(p, instance[3])
    for node in path[:-1]:
        for u, v in p.candidates(node, restrict=False):
            child = p.apply_swap(node, u, v)
            assert p.h(node) <= child.g - node.g + p.h(child) + EPS


@pytest.mark.parametrize("instance", SOME, ids=IDS)
def test_unrestricted_search_with_the_bound_returns_the_least_cost(instance):
    p = problem(instance, "remaining")
    result = astar_route(p, instance[3], restrict_swaps=False)
    best, _ = exhaustive_optimum(p, instance[3])
    cost, _, completed = replay(p, instance[3], result.ops)
    assert completed and result.optimal and cost == pytest.approx(best, abs=1e-9)


def test_bound_really_looks_past_the_ready_gates():
    higher = 0
    for instance in SOME:
        new, old = problem(instance, "remaining"), problem(instance, "hop")
        root = new.initial_node(instance[3])
        higher += new.h(root) > old.h(root)
    assert higher > 0


@pytest.fixture(scope="module")
def stopped():
    """Open lists of two searches stopped after 300 states."""
    out = {}
    for name, build in CIRCUITS.items():
        hw = heavy_hex(3, 3, seed=0)
        p = RoutingProblem(hw, DependencyDAG(prepare_circuit(build()), commutative=True), beta=10.0)
        import candor.astar as astar
        kept, original = {}, astar.complete_greedily
        astar.complete_greedily = lambda prob, heap, policy: kept.update(heap=list(heap)) or original(prob, heap, policy)
        try:
            astar_route(p, greedy_placement(p.dag, hw), max_nodes=300)
        finally:
            astar.complete_greedily = original
        out[name] = (p, kept["heap"])
    return out


@pytest.mark.parametrize("name", CIRCUITS)
def test_each_policy_picks_the_state_it_promises(stopped, name):
    p, heap = stopped[name]
    nodes = [e[3] for e in heap]
    chosen = {policy: complete_greedily(p, heap, policy)[0] for policy in HANDOVER_POLICIES}
    assert (p.h(chosen["lowest-h"]), chosen["lowest-h"].g) == min((p.h(n), n.g) for n in nodes)
    assert (-p.gates_done(chosen["most-gates"]), chosen["most-gates"].g) == min((-p.gates_done(n), n.g) for n in nodes)
    for policy, combine in (("lowest-f", max), ("lowest-f-sum", sum)):
        total = lambda n: n.g + combine(p.remaining_hops(n) or [0])
        assert total(chosen[policy]) == min(map(total, nodes))


@pytest.mark.parametrize("name", CIRCUITS)
def test_best_finish_is_the_cheapest_of_the_top_states(stopped, name):
    p, heap = stopped[name]
    distinct = {}
    for _, _, order, n in sorted(heap, key=lambda e: (e[3].g, e[2])):
        distinct.setdefault((n.l2p, n.done), (-p.gates_done(n), n.g, order, n))
    top = [entry[3] for entry in sorted(distinct.values())[:BEST_FINISH_K]]
    _, end = complete_greedily(p, heap, "best-finish")
    _, single = complete_greedily(p, heap, "most-gates")
    cost = lambda n: n.g + sum(p.swap_cost[op[1], op[2]] for op in greedy_finish(p, n) if op[0] == "swap")
    assert end.g == pytest.approx(min(map(cost, top)), abs=1e-9)
    assert end.g <= single.g + EPS
    assert not end.frontier


@pytest.mark.parametrize("policy", HANDOVER_POLICIES)
@pytest.mark.parametrize("name", CIRCUITS)
def test_every_policy_gives_a_verified_route(name, policy):
    res, _ = route(CIRCUITS[name](), heavy_hex(3, 3, seed=0), beta=10.0, max_nodes=300, handover=policy)
    assert res.fallback and res.success and not res.optimal and res.unitary_check == "passed"


def test_policy_has_no_effect_on_a_finished_search():
    routes = {policy: route(qaoa_maxcut(6, p=1, degree=3, seed=1), heavy_hex(3, 3, seed=0), beta=10.0, handover=policy)[0]
              for policy in HANDOVER_POLICIES}
    assert not any(r.fallback for r in routes.values())
    assert len({tuple(r.ops) for r in routes.values()}) == 1


def test_unknown_policy_is_refused_even_when_the_search_would_finish():
    with pytest.raises(ValueError, match="Unknown hand-over policy"):
        route(qaoa_maxcut(6, p=1, degree=3, seed=1), heavy_hex(3, 3, seed=0), handover="best")


def committed(path, circuit):
    with open(os.path.join(ROOT, path), newline="", encoding="utf-8") as f:
        return next(r for r in csv.DictReader(f) if (r["circuit"], r["calibration"]) == (circuit, "0"))


def test_the_defaults_are_the_frozen_configuration():
    defaults = {k: p.default for k, p in inspect.signature(route).parameters.items()}
    assert {k: defaults[k] for k in FROZEN_V0_2} == FROZEN_V0_2
    assert inspect.signature(astar_route).parameters["handover"].default == FROZEN_V0_2["handover"]


def test_old_results_and_frozen_results_both_reproduce_on_a_fallback_row():
    """The scripts behind the older files pin the old hand-over, so the new default cannot change them."""
    from scripts.expanded_set import expanded_set
    from scripts.run_sabre_matrix import route_row
    entry = next(e for e in expanded_set() if e["name"] == "rand_7_s1016")
    old = route_row("x", "A*-noise+comm", "", entry, 0)
    new = route_row("x", "A*-noise+comm", "", entry, 0, heuristic=FROZEN_V0_2["heuristic"], handover=FROZEN_V0_2["handover"])
    for row, path in ((old, "results/expanded_matrix/config_qroute.csv"), (new, "results/fallback_experiment/config_hop_best-finish.csv")):
        reference = committed(path, "rand_7_s1016")
        assert reference["fallback"] == "True" and {k: str(row[k]) for k in ("swaps", "esp", "depth")} == {k: reference[k] for k in ("swaps", "esp", "depth")}
    assert new["swaps"] < old["swaps"]
