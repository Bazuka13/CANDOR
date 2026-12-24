"""Unit Tests for Qiskit Transpiler Benchmarking Integration.

Verifies:
1. Qiskit SabreSwap pass generates valid routed circuits on target hardware.
2. CANDOR's randomized baseline runs successfully and terminates (not a Qiskit pass).
3. Qiskit LookaheadSwap pass runs successfully.
4. pipeline.route() supports 'Qiskit-Sabre' and 'CANDOR-Randomized'.
5. Head-to-head comparison function returns expected keys and metrics.
"""

import pytest
from qiskit import QuantumCircuit

from candor import (
    load_backend,
    route,
    heavy_hex,
    qiskit_route,
    randomized_route,
    compare_with_qiskit,
    METHODS,
)
from candor.benchmarks import qaoa_maxcut, qft, ghz


def test_qiskit_sabre_routing() -> None:
    """Verify Qiskit SabreSwap produces valid results and expected fields."""
    hw = heavy_hex(2, 2, seed=1)
    circ = qaoa_maxcut(6, seed=1)
    res, info = qiskit_route(circ, hw, routing_method="sabre", beta=10.0)

    assert res.success
    assert res.swaps >= 0
    assert res.swap_cost >= 0.0
    assert 0.0 < res.esp <= 1.0
    assert info["depth"] > 0
    assert info["routed_qc"] is not None


def test_randomized_baseline_routing() -> None:
    """Verify CANDOR's randomized trial baseline completes and outputs metrics.

    This is not Qiskit's StochasticSwap; Qiskit 2.x removed that pass (K-8).
    """
    hw = heavy_hex(2, 2, seed=2)
    circ = ghz(6)
    res = randomized_route(circ, hw, beta=10.0)

    assert res.success
    assert res.swaps >= 0
    assert 0.0 < res.esp <= 1.0


def test_qiskit_lookahead_routing() -> None:
    """Verify Qiskit LookaheadSwap pass compiles properly."""
    hw = heavy_hex(2, 2, seed=3)
    circ = qft(5)
    res, info = qiskit_route(circ, hw, routing_method="lookahead", beta=10.0)

    assert res.success
    assert info["depth"] > 0


def test_pipeline_integration_qiskit_methods() -> None:
    """Verify pipeline.route() can execute Qiskit-Sabre and CANDOR-Randomized."""
    hw = heavy_hex(2, 2, seed=4)
    circ = qaoa_maxcut(6, seed=1)

    for method in ("Qiskit-Sabre", "CANDOR-Randomized"):
        assert method in METHODS
        res, info = route(circ, hw, method=method, beta=10.0)
        assert res.success
        assert res.swaps >= 0


def test_compare_with_qiskit() -> None:
    """Verify the compare_with_qiskit helper calculates comparative advantages."""
    hw = heavy_hex(2, 2, seed=5)
    circ = qaoa_maxcut(6, seed=1)
    cmp = compare_with_qiskit(circ, hw, beta=10.0)

    assert "candor" in cmp
    assert "qiskit_sabre" in cmp
    assert "candor_randomized" in cmp
    assert "esp_gain_pct" in cmp
    assert "depth_reduction_pct" in cmp

