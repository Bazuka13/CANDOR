"""The parts of the hardware power calculation that a wrong number would come from."""
import os, sys

import networkx as nx
import numpy as np
import pytest
from qiskit import QuantumCircuit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]

import hw3_power as p  # noqa: E402
import hw3_run as run  # noqa: E402
from candor.hardware import Hardware  # noqa: E402


def test_readout_errors_hit_the_right_bit():
    clean = np.zeros(8); clean[0b001] = 1.0                    # qubit 0 is the bit on the right
    noisy = run.read_out(clean, [0.1, 0.0, 0.2])
    expected = {0b001: 0.9 * 0.8, 0b000: 0.1 * 0.8, 0b101: 0.9 * 0.2, 0b100: 0.1 * 0.2}
    assert noisy == pytest.approx([expected.get(i, 0.0) for i in range(8)])


def test_esp_with_another_calibration_uses_the_devices_own_qubit_numbers():
    graph = nx.Graph(); graph.add_edge(0, 1, error=0.01); graph.add_edge(1, 2, error=0.02)
    hw = Hardware("test", graph, origin=[5, 7, 9])
    qc = QuantumCircuit(3); qc.cx(0, 1); qc.swap(1, 2); qc.rzz(0.3, 0, 1)
    errors = {"5-7": 0.03, "7-9": 0.04}
    assert p.esp_on(qc, hw, errors) == pytest.approx(0.97 * 0.96 ** 3 * 0.97 ** 2)


def test_power_agrees_with_repeated_experiments():
    rng, one, circuits, mean = np.random.default_rng(1), 0.0004, 14, 0.016
    x = rng.normal(mean, one ** 0.5, (20000, circuits))
    t = x.mean(1) / (x.std(1, ddof=1) / circuits ** 0.5)
    assert p.power(mean, one, circuits) == pytest.approx(np.mean(np.abs(t) > 2.1604), abs=0.01)


def test_detectable_and_needed_are_the_edges_of_80_percent():
    one = 0.0004
    edge = p.detectable(one, 14)
    assert p.power(edge, one, 14) == pytest.approx(0.8, abs=1e-6)
    n = p.needed(0.01, one)
    assert p.power(0.01, one, n) >= 0.8 > p.power(0.01, one, n - 1)
    assert abs(n - 7.849 * one / 0.01 ** 2) < 4              # the textbook value, plus the few circuits a t-test costs
    assert p.needed(1e-7, one) is None


def test_power_grows_steadily_with_the_number_of_circuits():
    values = [p.power(0.003, 0.0004, n) for n in range(2, 700)]
    assert all(0 <= v <= 1 for v in values) and all(b > a - 0.002 for a, b in zip(values, values[1:]))


def test_repeats_lower_the_noise_but_not_the_spread_between_circuits():
    effects = [0.0, 0.02, 0.04]
    noiseless = p.design(effects, 0.0, 0.0, 3, 1, 4000, 1.0)
    assert p.design(effects, 0.0, 0.0, 3, 6, 16000, 1.0)["detectable"] == noiseless["detectable"]
    assert p.design(effects, 1e-3, 1e-3, 3, 3, 4000, 1.0)["detectable"] < p.design(effects, 1e-3, 1e-3, 3, 1, 4000, 1.0)["detectable"]


def test_shrinkage_compares_the_same_routes_on_the_next_day(monkeypatch):
    monkeypatch.setattr(p, "stored", lambda: ({}, {"d": [dict(coupler_errors={"0-1": e}) for e in (0.01, 0.02)]}))
    row = lambda day, circuit, arm, planned, later: dict(device="d", family="qaoa", day=day, circuit=circuit, arm=arm, predicted_esp=planned, esp_next_day=later)
    rows = [row(0, "a", "scored", 0.8, 0.75), row(0, "a", "greedy", 0.7, 0.7), row(0, "b", "scored", 0.71, 0.73), row(0, "b", "greedy", 0.7, 0.7), row(1, "a", "scored", 0.9, ""), row(1, "a", "greedy", 0.7, "")]
    found = p.shrinkage(rows, "d", 0.05)
    assert found["chosen by the rule"]["share_kept"] == pytest.approx(0.5) and found["chosen by the rule"]["pairs"] == 1
    assert found["all circuits"]["share_kept"] == pytest.approx(0.08 / 0.11, abs=1e-4)


def test_the_stored_days_are_usable_calibrations():
    """The time stamps differ. The coupler errors need not: IBM keeps them on some days, and shrinkage() skips those."""
    for name, days in p.stored()[1].items():
        assert len({d["calibration"] for d in days}) == len(days) == 8
        hw, readout = p.calibration(name, 7)
        assert not hw.synthetic_noise and len(readout) == hw.n and nx.is_connected(hw.graph)
        assert max(hw.err(*e) for e in hw.edges) < 0.5


def test_the_smallest_difference_of_one_circuit_is_seen_four_times_in_five():
    se, rng = 0.006, np.random.default_rng(2)
    d = rng.normal(p.one_circuit(se), se * 2 ** 0.5, 200_000)
    assert np.mean(d > 1.96 * se * 2 ** 0.5) == pytest.approx(0.8, abs=0.005)


def test_the_shrinkage_skips_days_without_a_new_calibration(monkeypatch):
    """Day 0 to 1 changed nothing, so it cannot show a loss and must not count. Day 1 to 2 loses half."""
    calibrations = [dict(coupler_errors={"0-1": e}) for e in (0.01, 0.01, 0.02)]
    monkeypatch.setattr(p, "stored", lambda: ({}, {"d": calibrations}))
    rows = [dict(device="d", day=day, circuit=c, arm=arm, predicted_esp=0.5 + 0.1 * (arm == "scored"), esp_next_day=0.5 + later * (arm == "scored"))
            for day, later in ((0, 0.1), (1, 0.05)) for c in "ab" for arm in ("scored", "greedy")]
    found = p.shrinkage(rows, "d", 0.05)
    assert found["chosen by the rule"]["share_kept"] == pytest.approx(0.5) and found["chosen by the rule"]["pairs"] == 2
    assert (found["calibration_changes_used"], found["calibration_changes_without_any_new_coupler_error"]) == (1, 1)
    assert p.shrinkage(rows, "d", 0.2)["chosen by the rule"] == {"pairs": 0}


def test_a_split_pair_scatters_more_than_a_pair_in_one_job():
    """The scatter between the three hardware days, with both versions in one job as it was, and as if they had run in different ones."""
    days = p.day_to_day()
    for metric in p.METRICS:
        for leave_out in ((), (p.COLLAPSED,)):
            if not p.between_jobs(days, metric, leave_out) < p.between_jobs_if_split(days, metric, leave_out):
                raise AssertionError((metric, leave_out))
