"""Regression tests for fallback reporting (KNOWN_ISSUES K-3).

At v0.1-baseline, a budget-exhausted A* search completed the schedule greedily
and returned `success=True` with no machine-readable marker. The only signal was
a free-text `note`, which no consumer filtered on, so 8 rows of the pilot
`results.csv` were greedy completions presented as A* results.

Every result must now carry an explicit boolean `fallback` field.
"""

from __future__ import annotations

from qiskit import QuantumCircuit

from candor import METHODS, heavy_hex, line, route
from candor.benchmarks import qaoa_maxcut


def test_budget_exhausted_search_is_flagged_as_fallback() -> None:
    """A search that runs out of budget must report fallback=True."""
    res, _ = route(
        qaoa_maxcut(10, p=1, degree=3, seed=2),
        heavy_hex(3, 3, seed=1),
        "A*-noise+comm",
        beta=10.0,
        max_nodes=50,
        time_limit=1.0,
        verify=False,
    )

    assert res.success is True, "greedy completion should still produce a schedule"
    assert res.fallback is True, (
        "budget-exhausted greedy completion reported as a clean A* result"
    )
    assert res.optimal is False


def test_completed_search_is_not_flagged_as_fallback() -> None:
    """A search that reaches the goal must report fallback=False."""
    hw = line(5, seed=0)
    qc = QuantumCircuit(5)
    qc.cx(0, 4)
    qc.cx(1, 3)

    res, _ = route(qc, hw, "A*-hop", region=False, placement="trivial", restrict_swaps=False)

    assert res.success is True
    assert res.fallback is False
    assert res.optimal is True


def test_every_method_reports_a_boolean_fallback_field() -> None:
    """No method may omit the flag: a missing flag reads as 'not a fallback'."""
    hw = heavy_hex(2, 2, seed=3)
    circ = qaoa_maxcut(6, p=1, degree=3, seed=1)

    for method in METHODS:
        res, _ = route(circ, hw, method, beta=10.0)
        assert hasattr(res, "fallback"), f"{method} result has no fallback field"
        assert isinstance(res.fallback, bool), (
            f"{method} fallback is {type(res.fallback).__name__}, expected bool"
        )
        # None of these should need a fallback on a 6-qubit circuit.
        assert res.fallback is False, f"{method} unexpectedly fell back"


def test_fallback_results_carry_an_explanatory_note() -> None:
    """The flag supplements the note; it does not replace it."""
    res, _ = route(
        qaoa_maxcut(10, p=1, degree=3, seed=2),
        heavy_hex(3, 3, seed=1),
        "A*-noise+comm",
        beta=10.0,
        max_nodes=50,
        time_limit=1.0,
        verify=False,
    )

    assert res.fallback is True
    assert res.note, "a fallback result must explain itself"


def test_benchmark_rows_expose_the_fallback_column() -> None:
    """run_benchmarks must surface the flag, or results.csv repeats the K-3 bug."""
    import run_benchmarks

    row = run_benchmarks.build_row(
        "qaoa_6",
        "A*-noise+comm",
        *route(
            qaoa_maxcut(6, p=1, degree=3, seed=1),
            heavy_hex(2, 2, seed=3),
            "A*-noise+comm",
            beta=10.0,
        ),
    )

    assert "fallback" in row
    assert row["fallback"] is False
