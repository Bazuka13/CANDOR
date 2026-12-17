"""Tests that the randomized baseline is not labelled as a Qiskit pass (K-8).

At v0.1-baseline, `qiskit_route(routing_method="stochastic")` dispatched to a
hand-written randomized router in this repository and never passed the string to
`transpile`. Every "Qiskit-Stochastic" / "StochasticSwap" figure in the README and
results.csv was therefore QRoute compared against QRoute.

Qiskit 2.x removed the StochasticSwap routing plugin outright, so calling the real
pass is not an option on the pinned environment. The custom router is renamed to
say what it is, and the Qiskit entry point now refuses the name.
"""

from __future__ import annotations

import pytest
from qiskit import QuantumCircuit, transpile
from qiskit.transpiler import CouplingMap

from qroute import METHODS, heavy_hex, qiskit_route, randomized_route, route
from qroute.benchmarks import ghz, qaoa_maxcut


def test_qiskit_no_longer_offers_a_stochastic_routing_plugin() -> None:
    """Documents why the rename was the only option, and fails if Qiskit adds it back."""
    cm = CouplingMap([[i, i + 1] for i in range(5)] + [[i + 1, i] for i in range(5)])
    qc = QuantumCircuit(4)
    qc.cx(0, 3)

    with pytest.raises(Exception) as excinfo:
        transpile(qc, coupling_map=cm, routing_method="stochastic", optimization_level=0)

    assert "stochastic" in str(excinfo.value).lower()


def test_qiskit_route_rejects_the_stochastic_name() -> None:
    """The Qiskit entry point must not silently serve a non-Qiskit router."""
    hw = heavy_hex(2, 2, seed=2)

    with pytest.raises(ValueError) as excinfo:
        qiskit_route(ghz(4), hw, routing_method="stochastic", beta=10.0)

    msg = str(excinfo.value)
    assert "not a Qiskit" in msg or "not a qiskit" in msg.lower()
    assert "randomized_route" in msg, "the error must point at the replacement"


def test_registry_has_no_qiskit_stochastic_entry() -> None:
    """A QRoute-authored baseline must not sit under a Qiskit name."""
    assert "Qiskit-Stochastic" not in METHODS
    assert "QRoute-Randomized" in METHODS


def test_registry_qiskit_entries_are_all_really_qiskit() -> None:
    """Every remaining Qiskit-* method must map to a genuine transpile() pass.

    Resolved through `_QISKIT_METHODS` rather than by splitting the algo key:
    the key encodes the optimization level too ('qiskit_sabre_l1'), so string
    surgery on it would reject a legitimate entry.
    """
    from qroute.pipeline import _QISKIT_METHODS

    genuine = {"sabre", "lookahead", "basic"}
    for name, (algo, _comm, _noisy) in METHODS.items():
        if name.startswith("Qiskit-"):
            assert algo.startswith("qiskit_"), name
            assert algo in _QISKIT_METHODS, (
                f"{name} maps to '{algo}', which has no pass/level entry"
            )
            pass_name, level = _QISKIT_METHODS[algo]
            assert pass_name in genuine, (
                f"{name} claims to be Qiskit but maps to pass '{pass_name}'"
            )
            assert level in (0, 1, 2, 3), f"{name} has optimization level {level}"


def test_randomized_route_runs_and_is_labelled_honestly() -> None:
    """The renamed router still works and names itself correctly."""
    hw = heavy_hex(2, 2, seed=2)
    res = randomized_route(ghz(6), hw, beta=10.0)

    assert res.success
    assert res.swaps >= 0
    assert 0.0 < res.esp <= 1.0
    assert "Qiskit" not in res.method, f"method name still claims Qiskit: {res.method!r}"
    # The note may mention Qiskit only to disclaim it.
    assert "StochasticSwap" not in res.note, f"note still claims the Qiskit pass: {res.note!r}"
    assert "not a Qiskit pass" in res.note, f"note must disclaim Qiskit: {res.note!r}"


def test_pipeline_routes_the_renamed_baseline() -> None:
    """The registry entry must be callable through route()."""
    hw = heavy_hex(2, 2, seed=4)
    res, _ = route(qaoa_maxcut(6, p=1, degree=3, seed=1), hw, "QRoute-Randomized", beta=10.0)

    assert res.success
    assert "Qiskit" not in res.method


def test_comparison_reports_the_baseline_under_its_own_key() -> None:
    """compare_with_qiskit must not advertise a qiskit_stochastic result."""
    from qroute.qiskit_bench import compare_with_qiskit

    hw = heavy_hex(2, 2, seed=5)
    cmp = compare_with_qiskit(qaoa_maxcut(6, p=1, degree=3, seed=1), hw, beta=10.0)

    assert "qiskit_stochastic" not in cmp
    assert "qroute_randomized" in cmp
