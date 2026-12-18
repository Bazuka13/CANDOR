"""The Week 3 harness builds inputs and measures outputs; it must not drift.

Pins: calibration sample 0 is the reference device; calibration 1 is the same
topology with different errors; the benchmark set has exactly the recorded seeds;
the commuting-fraction metric behaves at its extremes.
"""

from __future__ import annotations

import os
import sys

import pytest
from qiskit import QuantumCircuit

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts"))

from week3_common import (  # noqa: E402
    RANDOM_SET_SEEDS,
    benchmark_set,
    commuting_fraction,
    device,
    tunable_commuting,
)
from qroute import load_backend  # noqa: E402


def test_calibration_zero_is_the_reference_device():
    ref, d0 = load_backend("synthetic"), device(0)
    assert sorted(ref.edges) == sorted(d0.edges)
    for u, v in ref.edges:
        assert ref.err(u, v) == d0.err(u, v)


def test_calibration_one_is_same_topology_different_errors():
    d0, d1 = device(0), device(1)
    assert d0.n == d1.n == 68
    assert sorted(d0.edges) == sorted(d1.edges)
    assert any(d0.err(u, v) != d1.err(u, v) for u, v in d0.edges)


def test_benchmark_set_composition_and_recorded_seeds():
    bs = benchmark_set()
    names = [e["name"] for e in bs]
    assert names[:4] == ["qaoa_8", "qaoa_10", "qft_5", "qft_6"]
    rand = [e for e in bs if e["family"] == "random"]
    assert len(rand) == 30
    assert [e["seed"] for e in rand] == RANDOM_SET_SEEDS
    assert len(set(names)) == len(names)


def test_benchmark_set_is_deterministic():
    a = [e["build"]() for e in benchmark_set()]
    b = [e["build"]() for e in benchmark_set()]
    assert all(x == y for x, y in zip(a, b))


def test_commuting_fraction_extremes():
    chain = QuantumCircuit(3)       # cx(0,1); cx(1,2): target then control on q1
    chain.cx(0, 1)
    chain.cx(1, 2)
    assert commuting_fraction(chain) == 0.0

    zz = QuantumCircuit(3)          # rzz gates all commute
    zz.rzz(0.3, 0, 1)
    zz.rzz(0.3, 1, 2)
    zz.rzz(0.3, 0, 2)
    assert commuting_fraction(zz) == 1.0

    assert commuting_fraction(QuantumCircuit(4)) == 0.0   # no 2Q gates at all


def test_tunable_generator_moves_the_metric():
    lo = [commuting_fraction(tunable_commuting(8, 16, 0.0, s)) for s in range(15)]
    hi = [commuting_fraction(tunable_commuting(8, 16, 1.0, s)) for s in range(15)]
    assert sum(hi) / len(hi) > sum(lo) / len(lo) + 0.3
    for v in lo + hi:
        assert 0.0 <= v <= 1.0
