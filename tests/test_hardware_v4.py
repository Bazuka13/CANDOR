"""Hardware experiment 2: nothing is sent by accident, and the readings are the pre-registered ones (docs/HARDWARE_PREREG_V4.md). No account and no network."""
from __future__ import annotations

import json, os, sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]

import hw4_analyse as analyse  # noqa: E402
import hw4_run as run  # noqa: E402

FLAG = "--owner-approves-submission"


@pytest.fixture
def stubs(monkeypatch, tmp_path):
    """Replace the account, the sampler, git and the routing, and record every use."""
    runtime, used = pytest.importorskip("qiskit_ibm_runtime"), []

    class Service:
        def backend(self, name):
            used.append("service")
            return type("Backend", (), {"name": name})()

    class Sampler:
        def __init__(self, mode):
            pass

        def run(self, pubs, shots):
            used.append("SENT")
            return type("Job", (), {"job_id": lambda self: f"stub-{used.count('SENT')}"})()

    pair = [dict(circuit="x", router=r, swaps=0, search_finished=True, predicted_hellinger=1, predicted_hellinger_noisier=1, native_depth=1, native_ops={}, worst_coupler_error=0, native=None) for r in run.ROUTERS]
    monkeypatch.setattr(runtime, "QiskitRuntimeService", Service)
    monkeypatch.setattr(runtime, "SamplerV2", Sampler)
    monkeypatch.setattr(run, "build_job", lambda backend, label, used: ([dict(p, circuit=label) for p in pair], [], [], 4000))
    monkeypatch.setattr(run, "_calibration_timestamp", lambda backend: "now")
    monkeypatch.setattr(run, "DIR", str(tmp_path))
    monkeypatch.setattr(run.first, "DIR", str(tmp_path / "experiment 1"))
    monkeypatch.setattr(run.first, "git", lambda *a: type("Done", (), {"returncode": 0})())
    return used


def call(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["hw4_run.py", *args])
    run.main()


def test_a_live_backend_without_the_flag_sends_nothing(monkeypatch, stubs, tmp_path):
    call(monkeypatch, "--job", "A", "--backend", run.DEVICE)
    assert stubs == ["service"] and not list(tmp_path.iterdir())


@pytest.mark.parametrize("backend", [(), ("--backend", "ibm_kingston")])
def test_the_flag_needs_the_planned_device(monkeypatch, stubs, backend):
    with pytest.raises(SystemExit, match="REFUSED"):
        call(monkeypatch, "--job", "A", FLAG, *backend)
    assert stubs == []


@pytest.mark.parametrize("command", ["rev-parse", "diff", "ls-files"])
def test_the_tag_the_frozen_code_and_the_committed_plan_are_needed(monkeypatch, stubs, command):
    monkeypatch.setattr(run.first, "git", lambda *a: type("Done", (), {"returncode": int(a[0] == command)})())
    with pytest.raises(SystemExit, match="REFUSED"):
        call(monkeypatch, "--job", "A", "--backend", run.DEVICE, FLAG)
    assert stubs == []


def test_the_next_job_waits_for_the_checked_counts_of_the_last_one(monkeypatch, stubs, tmp_path):
    send = lambda label: call(monkeypatch, "--job", label, "--backend", run.DEVICE, FLAG)
    send("A")
    with pytest.raises(SystemExit, match="sent before"):
        send("A")
    with pytest.raises(SystemExit, match="not stored yet"):
        send("B")
    counts = tmp_path / "stub-1_counts.json"
    counts.write_text(json.dumps(dict(counts=[{"00": 4000}])))
    with pytest.raises(SystemExit, match="REJECTED"):
        send("B")
    counts.write_text(json.dumps(dict(counts=[{"00": 1000, "01": 1000, "10": 1000, "11": 1000}])))
    send("B")
    assert stubs.count("SENT") == 2


def test_a_split_pair_is_refused():
    p = lambda c, r: dict(circuit=c, router=r)
    assert run.require_pairs([p("a", "candor"), p("a", "sabre"), p("b", "sabre"), p("b", "candor")]) == 2
    for wrong in ([p("a", "candor"), p("b", "sabre")], [p("a", "candor"), p("a", "candor")], [p("a", "candor")], [], [p("a", "candor"), p("a", "sabre")] * 2):
        with pytest.raises(SystemExit, match="REFUSED"):
            run.require_pairs(wrong)


@pytest.mark.parametrize("low, high, row", [(-0.01, 0.02, "1"), (-0.02, -0.01, "1"), (0.002, 0.008, "2"), (0.005, 0.02, "3"), (0.012, 0.03, "4"), (0.025, 0.05, "5")])
def test_the_size_is_read_in_the_order_of_the_plan(low, high, row):
    assert analyse.reading(low, high, 0.01, 0.02).startswith(row)


@pytest.mark.parametrize("low, high, start", [(0.001, 0.02, "CANDOR'S ROUTES SCORE HIGHER"), (-0.02, -0.001, "CANDOR'S ROUTES SCORE LOWER"), (-0.005, 0.005, "NULL"), (-0.001, 0.02, "INCONCLUSIVE"), (-0.02, 0.001, "INCONCLUSIVE")])
def test_the_outcomes_are_those_of_the_plan(low, high, start):
    assert analyse.outcome(low, high, 0.01).startswith(start)


def test_gate_count_and_the_rest_are_told_apart():
    few = [dict(gates_candor=g, gates_sabre=0) for g in range(-30, 3)]
    at = lambda f: analyse.gates_or_more(analyse.line([dict(p, d=f(p["gates_candor"]) + 1e-4 * (-1) ** i) for i, p in enumerate(few)], "d"))
    assert at(lambda g: -0.001 * g).startswith("GATE COUNT IS ENOUGH")
    assert at(lambda g: 0.02 - 0.001 * g).startswith("MORE")
    assert at(lambda g: -0.02 - 0.001 * g).startswith("LESS")


def test_no_circuit_is_used_twice_and_none_was_in_a_job_of_experiment_1():
    with open(os.path.join(ROOT, run.PLAN), encoding="utf-8") as f:
        plan = json.load(f)
    names = [e["circuit"] for part in ("main", "unselected") for e in plan[part]]
    with open(os.path.join(ROOT, "results/hardware_v3/jobs.jsonl"), encoding="utf-8") as f:
        used = {p["circuit"] for r in map(json.loads, f) for p in r["pubs"]}
    assert len(set(names)) == len(names) == 192 and not used & set(names) and plan["pairs_per_job"] == 18


def test_both_routers_used_the_same_couplers_in_every_main_pair():
    """The reading "the choice of couplers plays no part" (docs/HARDWARE_LOG.md) rests on this."""
    import json
    with open("results/hardware_v4/jobs.jsonl", encoding="utf-8") as f:
        pubs = [p for r in map(json.loads, f) if r["job"] in "ABC" for p in r["pubs"]]
    assert len(pubs) == 108
    for one, other in zip(pubs[::2], pubs[1::2]):
        assert one["circuit"] == other["circuit"] and {one["router"], other["router"]} == {"candor", "sabre"}
        assert set(one["couplers"]) == set(other["couplers"])


@pytest.fixture
def repeat(monkeypatch, stubs, tmp_path):
    """The runner of the repeat at 20 trials (section 10), with the same stubs."""
    import hw4_repeat
    good = tmp_path / "decision.json"
    good.write_text(json.dumps(dict(decision=dict(repeat_on_hardware=True))))
    pair = [dict(circuit="x", router=r, swaps=0, search_finished=True, predicted_hellinger=1, worst_coupler_error=0, native=None, same_circuit_as_with_5_trials=False) for r in run.ROUTERS]
    monkeypatch.setattr(hw4_repeat, "build_job", lambda backend, label, simulated: (dict(job_id="old", shots=4000, order_seed=1), pair, []))
    monkeypatch.setattr(hw4_repeat, "_calibration_timestamp", lambda backend: "now")
    monkeypatch.setattr(hw4_repeat, "DIR", str(tmp_path / "repeat"))
    monkeypatch.setattr(hw4_repeat.sabre_trials, "OUT", str(good))
    def call_(*args):
        monkeypatch.setattr(sys, "argv", ["hw4_repeat.py", *args])
        hw4_repeat.main()
    return call_, good


def test_the_repeat_sends_only_with_the_flag_the_device_and_the_simulated_yes(repeat, stubs):
    call_, decision = repeat
    call_("--job", "A", "--backend", run.DEVICE)
    for wrong in (("--job", "A", FLAG), ("--job", "A", FLAG, "--backend", "ibm_kingston")):
        with pytest.raises(SystemExit, match="REFUSED"):
            call_(*wrong)
    decision.write_text(json.dumps(dict(decision=dict(repeat_on_hardware=False))))
    with pytest.raises(SystemExit, match="does not support"):
        call_("--job", "A", FLAG, "--backend", run.DEVICE)
    assert "SENT" not in stubs


def test_the_repeat_waits_for_checked_counts_and_sends_no_job_twice(repeat, stubs):
    call_, _ = repeat
    call_("--job", "A", FLAG, "--backend", run.DEVICE)
    for label, reason in (("A", "sent before"), ("B", "not stored yet")):
        with pytest.raises(SystemExit, match=reason):
            call_("--job", label, FLAG, "--backend", run.DEVICE)
    assert stubs.count("SENT") == 1
