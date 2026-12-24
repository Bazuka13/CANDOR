"""Regression tests for noisy-simulation fidelity reporting (KNOWN_ISSUES K-2).

At v0.1-baseline, `qiskit_route` never populated `l2p_final`, so
`noisy_fidelity` raised IndexError on every Qiskit result. In
`run_benchmarks.py` that call sat inside the same `try` as the row build, so
under `--fidelity` the whole Qiskit row vanished from results.csv rather than
just its fidelity field.

Required behaviour: a fidelity failure leaves the row in the CSV with the
fidelity column empty.
"""

from __future__ import annotations

import math

import pytest
from qiskit import QuantumCircuit

from candor import heavy_hex, route
from candor.benchmarks import qaoa_maxcut, ghz
from candor.pipeline import build_routed_circuit
from candor.quantum_eval import FidelityUnavailable, noisy_fidelity


def test_qiskit_result_exposes_a_final_layout() -> None:
    """The root cause: Qiskit results must carry l2p_final like CANDOR results do."""
    hw = heavy_hex(2, 2, seed=1)
    res, _ = route(qaoa_maxcut(6, p=1, degree=3, seed=1), hw, "Qiskit-Sabre", beta=10.0)

    assert len(res.l2p_final) > 0, "Qiskit result still has an empty final layout"
    assert len(res.l2p_final) >= 6, "final layout must cover every logical qubit"
    assert all(isinstance(p, int) for p in res.l2p_final)
    assert len(set(res.l2p_final)) == len(res.l2p_final), "layout must be injective"


def test_fidelity_runs_on_a_qiskit_result() -> None:
    """The original crash: noisy_fidelity on a Qiskit result must now work."""
    hw = heavy_hex(2, 2, seed=1)
    circ = ghz(4)
    res, info = route(circ, hw, "Qiskit-Sabre", beta=10.0)

    f = noisy_fidelity(
        info["circ"], build_routed_circuit(res, info), res.l2p_final, info["hw"], shots=512
    )

    assert 0.0 <= f <= 1.0
    assert not math.isnan(f)


def test_fidelity_raises_a_typed_error_when_layout_is_missing() -> None:
    """A genuinely missing layout must raise FidelityUnavailable, not IndexError."""
    hw = heavy_hex(2, 2, seed=1)
    circ = ghz(4)
    res, info = route(circ, hw, "Qiskit-Sabre", beta=10.0)

    with pytest.raises(FidelityUnavailable):
        noisy_fidelity(info["circ"], build_routed_circuit(res, info), (), info["hw"], shots=64)


def test_failed_fidelity_keeps_the_row_with_an_empty_column() -> None:
    """K-2's real damage: the row must survive, with fidelity blank."""
    import run_benchmarks

    hw = heavy_hex(2, 2, seed=1)
    circ = ghz(4)
    res, info = route(circ, hw, "Qiskit-Sabre", beta=10.0)
    row = run_benchmarks.build_row("ghz_4", "Qiskit-Sabre", res, info)

    # Force the failure path with a deliberately empty layout.
    run_benchmarks.attach_fidelity(row, info["circ"], res, info, layout=(), shots=64)

    assert row["method"] == "Qiskit-Sabre", "row must still be present and intact"
    assert row["swaps"] == res.swaps
    assert "sim_fidelity" in row, "fidelity column must exist even when unavailable"
    assert row["sim_fidelity"] is None, "unavailable fidelity must be empty, not absent"
    assert row.get("sim_fidelity_note"), "the row must record why fidelity is missing"


def test_successful_fidelity_populates_the_column() -> None:
    """The happy path still fills the column."""
    import run_benchmarks

    hw = heavy_hex(2, 2, seed=1)
    circ = ghz(4)
    res, info = route(circ, hw, "Qiskit-Sabre", beta=10.0)
    row = run_benchmarks.build_row("ghz_4", "Qiskit-Sabre", res, info)

    run_benchmarks.attach_fidelity(row, info["circ"], res, info, shots=512)

    assert row["sim_fidelity"] is not None
    assert 0.0 <= row["sim_fidelity"] <= 1.0
