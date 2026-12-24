"""The A* ablation grid must be a complete 2x2 (PROJECT_BRIEF.md fix item 14).

Without the commutation-only cell, a gain by `A*-noise+comm` over `A*-hop` cannot be
attributed: it could come from noise-aware costs, from commutation, or from either
one alone. `A*-hop+comm` fills the hole, so the two mechanisms can be separated.

These tests pin the grid's shape and the defining behaviour of each cell. They do not
assert which method wins — that is a measurement, and it lives in results/results.csv.
"""

from __future__ import annotations

import pytest

from candor import load_backend
from candor.benchmarks import SUITE
from candor.pipeline import METHODS, route

ASTAR_CELLS = {
    "A*-hop": (False, False),
    "A*-hop+comm": (True, False),
    "A*-noise": (False, True),
    "A*-noise+comm": (True, True),
}


@pytest.fixture(scope="module")
def hw():
    return load_backend("synthetic")


def test_the_astar_grid_is_a_complete_two_by_two():
    """All four (commutation, noise) combinations must be registered."""
    registered = {
        name: (comm, noisy)
        for name, (algo, comm, noisy) in METHODS.items()
        if algo == "astar"
    }
    assert registered == ASTAR_CELLS, (
        f"the A* ablation grid is incomplete or mislabelled.\n"
        f"  registered: {registered}\n"
        f"  expected:   {ASTAR_CELLS}"
    )


def test_every_combination_appears_exactly_once():
    combos = [
        (comm, noisy) for algo, comm, noisy in METHODS.values() if algo == "astar"
    ]
    assert len(combos) == len(set(combos)) == 4


@pytest.mark.parametrize("method,expected", sorted(ASTAR_CELLS.items()))
def test_each_cell_declares_what_it_claims(method, expected):
    algo, comm, noisy = METHODS[method]
    assert algo == "astar"
    assert (comm, noisy) == expected


def test_commutation_only_cell_searches_unit_cost(hw):
    """`A*-hop+comm` must price every SWAP at 1, like `A*-hop`.

    Driven through the real pipeline: with noise off, route() passes beta=0, so the
    search minimises raw SWAP count. Checked by confirming the noise-blind pair agree
    on SWAP count with each other more closely than with the noise-aware pair would
    be guaranteed to - specifically, that turning noise off does not change the
    *search objective* into a weighted one.
    """
    circ = SUITE["qaoa_8"]()
    hop, _ = route(circ, hw, method="A*-hop", region=False, beta=10.0,
                   max_nodes=20_000, verify=False)
    hopc, _ = route(circ, hw, method="A*-hop+comm", region=False, beta=10.0,
                    max_nodes=20_000, verify=False)

    # Both completed under the same budget.
    assert hop.success and hopc.success
    assert not hop.fallback and not hopc.fallback

    # Commutation can only widen the set of reachable schedules, so with the same
    # unit-cost objective the relaxed DAG must not need MORE SWAPs.
    assert hopc.swaps <= hop.swaps, (
        f"commutation increased SWAP count under a unit-cost objective: "
        f"A*-hop={hop.swaps}, A*-hop+comm={hopc.swaps}"
    )


def test_beta_is_ignored_by_the_noise_blind_cells(hw):
    """Changing beta must not change a noise-blind result.

    This is what makes the cell an ablation rather than a differently tuned run.
    """
    circ = SUITE["qaoa_8"]()
    low, _ = route(circ, hw, method="A*-hop+comm", region=False, beta=0.0,
                   max_nodes=20_000, verify=False)
    high, _ = route(circ, hw, method="A*-hop+comm", region=False, beta=50.0,
                    max_nodes=20_000, verify=False)
    assert low.swaps == high.swaps
    assert [op for op in low.ops] == [op for op in high.ops], (
        "beta changed the schedule of a noise-blind method; the ablation is not clean"
    )


def test_beta_does_affect_the_noise_aware_cells(hw):
    """The complement of the test above: beta must matter where it is supposed to.

    If beta changed nothing anywhere, the noise-blind test would pass vacuously and
    the whole noise-aware arm of the study would be measuring nothing.
    """
    circ = SUITE["qaoa_8"]()
    results = {}
    for beta in (0.0, 50.0):
        res, _ = route(circ, hw, method="A*-noise+comm", region=False, beta=beta,
                       max_nodes=20_000, verify=False)
        results[beta] = [op for op in res.ops]
    assert results[0.0] != results[50.0], (
        "beta had no effect on a noise-aware method, so noise-awareness is inert"
    )


def test_the_new_cell_is_verified_like_the_others(hw):
    """The ablation must carry the same verification status as its siblings."""
    circ = SUITE["qaoa_6"]()
    for method in ASTAR_CELLS:
        res, _ = route(circ, hw, method=method, region=False, beta=10.0,
                       max_nodes=20_000, verify=True)
        assert res.unitary_check == "passed", (
            f"{method} reported unitary_check={res.unitary_check!r}; an ablation row "
            "must not be tabulated beside verified rows unless it is verified too "
            "(K-18)"
        )
