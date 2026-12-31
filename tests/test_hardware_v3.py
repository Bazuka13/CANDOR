"""Third hardware series: nothing can be sent by accident, and the analysis follows the plan
(docs/HARDWARE_PREREG_V3.md). No account and no network."""
from __future__ import annotations

import ast, csv, json, os, sys

import pytest
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]

import hw3_analyse as analyse  # noqa: E402
import hw3_run as run  # noqa: E402
from analyse_ibm_job import CheckFailed  # noqa: E402

FLAG = "--owner-approves-submission"


class Backend:
    name = "stub"


@pytest.fixture
def stubs(monkeypatch, tmp_path):
    """Replace the account, the sampler and the routing, and record every use."""
    runtime = pytest.importorskip("qiskit_ibm_runtime")
    used = []

    class Service:
        def backend(self, name):
            used.append("service")
            return Backend()

    class Sampler:
        def __init__(self, mode):
            used.append("sampler")

        def run(self, pubs, shots):
            used.append("SENT")
            return type("Job", (), {"job_id": lambda self: "stub-job"})()

    monkeypatch.setattr(runtime, "QiskitRuntimeService", Service)
    monkeypatch.setattr(runtime, "SamplerV2", Sampler)
    monkeypatch.setattr(run, "build_day", lambda backend, day, used: ([], [], [], 4000))
    monkeypatch.setattr(run, "DIR", str(tmp_path))
    return used


def call(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["hw3_run.py", *args])
    run.main()


def git_says(monkeypatch, **answers):
    """Stub git: 0 means yes. Keys: tag, unchanged, listed, committed."""
    def git(*args):
        key = {"rev-parse": "tag", "ls-files": "listed"}.get(args[0]) or ("committed" if "HEAD" in args else "unchanged")
        return type("Done", (), {"returncode": 0 if answers.get(key, True) else 1})()
    monkeypatch.setattr(run, "git", git)


def test_a_live_backend_without_the_flag_sends_nothing(monkeypatch, stubs, tmp_path):
    call(monkeypatch, "--day", "1", "--backend", run.DEVICE)
    assert stubs == ["service"] and not list(tmp_path.iterdir())


@pytest.mark.parametrize("missing", ["tag", "unchanged", "listed", "committed"])
def test_the_flag_alone_is_not_enough(monkeypatch, stubs, missing):
    git_says(monkeypatch, **{missing: False})
    with pytest.raises(SystemExit, match="REFUSED"):
        call(monkeypatch, "--day", "1", "--backend", run.DEVICE, FLAG)
    assert stubs == []                                  # stopped before the account was used


def test_the_flag_needs_a_named_backend(monkeypatch, stubs):
    with pytest.raises(SystemExit):
        call(monkeypatch, "--day", "1", FLAG)
    assert stubs == []


def test_another_device_than_the_planned_one_is_refused(monkeypatch, stubs):
    git_says(monkeypatch)
    with pytest.raises(SystemExit, match="the plan is for"):
        call(monkeypatch, "--day", "1", "--backend", "ibm_fez" if run.DEVICE != "ibm_fez" else "ibm_kingston", FLAG)
    assert stubs == []


def test_one_approval_sends_one_job_and_a_second_is_refused(monkeypatch, stubs, tmp_path):
    git_says(monkeypatch)
    call(monkeypatch, "--day", "1", "--backend", run.DEVICE, FLAG)
    assert stubs.count("SENT") == 1
    assert json.loads((tmp_path / "jobs.jsonl").read_text())["job_id"] == "stub-job"
    for day in ("1", "2"):                              # the same day number, then the same date
        with pytest.raises(SystemExit, match="one job per day"):
            call(monkeypatch, "--day", day, "--backend", run.DEVICE, FLAG)
    assert stubs.count("SENT") == 1


def test_only_one_line_of_the_repository_scripts_can_send_this_job():
    with open(run.__file__, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    runs = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "run" and getattr(n.func.value, "id", "") != "subprocess"]
    assert len(runs) == 1
    with open(analyse.__file__, encoding="utf-8") as f:
        text = f.read()
    assert not any(word in text for word in ("SamplerV2", "QiskitRuntimeService", ".run("))


def test_dead_couplers_and_the_qubits_they_cut_off_are_left_out():
    """FakeFez has seven couplers with a placeholder error, and without them two qubits stand alone."""
    fake = pytest.importorskip("qiskit_ibm_runtime.fake_provider")
    full, (hw, dead) = run.from_backend(fake.FakeFez()), run.usable_device(fake.FakeFez())
    alone = {q for q in range(full.n) if all(tuple(sorted((q, v))) in dead for v in full.adj[q])}
    kept = {tuple(sorted((hw.origin[u], hw.origin[v]))) for u, v in hw.edges}
    assert len(dead) == 7 and not kept & set(dead)
    assert max(hw.err(u, v) for u, v in hw.edges) < run.DEAD
    assert len(alone) == 2 and set(range(full.n)) - set(hw.origin) == alone
    assert hw.dist.max() < hw.n                         # everything left is connected


def example(extra_swap):
    """A routed three-qubit circuit whose logical qubits end on 2, 0, 1 or 2, 1, 0."""
    c = QuantumCircuit(3, 3)
    c.h(2), c.cx(2, 0), c.rx(0.4, 1), c.cx(0, 1)
    ends = [2, 0, 1]
    if extra_swap:
        c.swap(0, 1)
        ends = [2, 1, 0]
    c.measure(ends, range(3))
    return c, ends


def pubs():
    out = []
    for placement, extra in (("scored", False), ("greedy", True)):
        c, ends = example(extra)
        out.append((c, dict(circuit="x", placement=placement, l2p_final=ends, **run.identity(c))))
    logical = QuantumCircuit(3)
    logical.h(0), logical.cx(0, 1), logical.rx(0.4, 2), logical.cx(1, 2)
    return [c for c, _ in out], [p for _, p in out], Statevector(logical).probabilities_dict()


def test_each_pub_is_identified_from_what_was_executed():
    circuits, records, ideal = pubs()
    for i, c in enumerate(circuits):
        assert analyse.check_pub(i, c, records, ideal) == pytest.approx(1)
    with pytest.raises(CheckFailed, match="matches"):   # the two versions in the wrong order
        analyse.check_pub(0, circuits[1], records, ideal)


def test_wrong_bit_order_and_wrong_circuit_are_caught():
    circuits, records, ideal = pubs()
    wrong = [dict(records[0], l2p_final=[0, 2, 1]), records[1]]
    with pytest.raises(CheckFailed, match="measurements read"):
        analyse.check_pub(0, circuits[0], wrong, ideal)
    with pytest.raises(CheckFailed, match="without noise"):
        analyse.check_pub(0, circuits[0], records, {k[::-1]: v for k, v in ideal.items()})


@pytest.mark.parametrize("low, high, expected", [
    (0.001, 0.03, "THE SCORED PLACEMENT HELPS"), (-0.03, -0.001, "THE SCORED PLACEMENT HURTS"), (-0.004, 0.006, "NULL"),
    (-0.01, 0.01, "NULL"), (-0.004, 0.011, "INCONCLUSIVE"), (None, None, "INCONCLUSIVE")])
def test_outcomes_are_the_pre_registered_ones(low, high, expected):
    assert analyse.outcome(low, high).startswith(expected)


def test_the_wider_interval_is_quoted_and_a_repeated_circuit_counts_once():
    pairs = [dict(measured_difference=d, distinct_problem=g) for d, g in ((0.01, "a"), (0.03, "a"), (-0.01, "b"), (0.0, "c"))]
    r = analyse.family_interval(pairs)
    assert r["mean"] == pytest.approx((0.02 - 0.01 + 0.0) / 3) and (r["pairs"], r["circuits"]) == (4, 3)
    widths = [i[1] - i[0] for i in (r["t_interval"], r["bootstrap_interval"])]
    assert r["high"] - r["low"] == pytest.approx(max(widths))


def test_linear_fidelity_is_one_for_the_ideal_output_and_zero_for_noise():
    ideal = {"00": 0.4, "01": 0.3, "10": 0.2, "11": 0.1}
    exact, uniform = {k: int(4000 * p) for k, p in ideal.items()}, dict.fromkeys(ideal, 1000)
    assert analyse.linear_fidelity(exact, ideal)[0] == pytest.approx(1) and analyse.linear_fidelity(uniform, ideal)[0] == pytest.approx(0)
    half = {k: (exact[k] + uniform[k]) // 2 for k in ideal}
    mean, se = analyse.linear_fidelity(half, ideal)
    assert mean == pytest.approx(0.5)
    rng = analyse.np.random.default_rng(1)
    drawn = [analyse.linear_fidelity(dict(zip(half, map(int, rng.multinomial(4000, [v / 4000 for v in half.values()])))), ideal)[0] for _ in range(2000)]
    assert se == pytest.approx(float(analyse.np.std(drawn)), rel=0.1)


@pytest.mark.parametrize("counts", [{"000": 4000}, {"000": 3760, "001": 240}, {"101": 4000}, {}])
def test_collapsed_counts_are_rejected(counts):
    """All zeros, the 94% zeros the simulator fault produces, any other single outcome, no counts."""
    with pytest.raises(SystemExit, match="REJECTED"):
        run.reject_collapsed([{"000": 500, "111": 500}, counts], "job")


def test_ordinary_counts_pass_the_guard():
    run.reject_collapsed([{"000": 500, "111": 500}, {"000": 700, "001": 800, "111": 500}], "job")


def test_rejected_counts_are_still_saved(tmp_path):
    """A paid job's raw counts must survive the rejection."""
    class Counts:
        def get_counts(self):
            return {"00": 4000}
    result = [type("Pub", (), {"data": type("Data", (dict,), {"c": Counts()})(c=None)})()]
    with pytest.raises(SystemExit, match="REJECTED"):
        run.save_results(str(tmp_path), "job", [QuantumCircuit(1)], result, "HARDWARE")
    with open(tmp_path / "job_counts.json", encoding="utf-8") as f:
        assert json.load(f)["counts"] == [{"00": 4000}]


def test_no_planned_circuit_could_trip_the_guard():
    """The likeliest ideal outcome of every planned circuit is at most half the guard's share."""
    with open(run.PLAN, encoding="utf-8") as f:
        planned = [e["circuit"] for family in json.load(f)["candidates"].values() for e in family]
    build = run.builders()
    assert len(planned) == 599 and len(set(planned)) == 599
    assert max(max(analyse.ideal_distribution(build[name]()).values()) for name in planned) <= run.COLLAPSED_SHARE / 2


def test_the_dry_run_sends_one_circuit_per_call():
    """Several circuits in one simulator call can come back wrong (KNOWN_ISSUES K-33)."""
    with open(run.__file__, encoding="utf-8") as f:
        assert "[send_job([c]).result()[0] for c in circuits]" in f.read()


def test_both_versions_differ_in_the_placement_only():
    """One planned circuit on FakeFez: the frozen router for both, two different starting placements, and both identified."""
    fake = pytest.importorskip("qiskit_ibm_runtime.fake_provider")
    backend = fake.FakeFez()
    hw, _ = run.usable_device(backend)
    with open(run.PLAN, encoding="utf-8") as f:
        entry = json.load(f)["candidates"]["qaoa"][3]
    build = run.builders()[entry["circuit"]]
    noise = run.noise_data(backend, hw)
    pair, reason = run.build_pair(entry, build, hw, backend, 0.0, noise)
    assert run.build_pair(entry, build, hw, backend, 1.0, noise) == (None, "predicted gain too small")
    assert reason == "" and [p["placement"] for p in pair] == ["scored", "greedy"]
    assert {p["method"] for p in pair} == {"A*-noise+comm"} and pair[0]["l2p_initial"] != pair[1]["l2p_initial"]
    ideal = analyse.ideal_distribution(build())
    for i, p in enumerate(pair):
        assert analyse.check_pub(i, p["native"], pair, ideal) == pytest.approx(1)
    assert all(0 < p["predicted_linear"] < 1 and p["predicted_linear"] < p["predicted_hellinger"] < 1 for p in pair)


def test_the_stored_prediction_is_perfect_without_noise():
    """With no errors at all, the prediction must be the ideal output: this fixes the bit order of the whole chain."""
    from types import SimpleNamespace
    from candor.hardware import Hardware
    import networkx as nx, numpy as np
    graph = nx.path_graph(3)
    nx.set_edge_attributes(graph, 0.0, "error")
    routed = QuantumCircuit(3)
    routed.ry(0.7, 2); routed.cx(2, 1); routed.ry(0.4, 1); routed.swap(1, 0)       # logical 0 starts on 2, logical 1 on 1 and ends on 0
    logical = QuantumCircuit(2)
    logical.ry(0.7, 0); logical.cx(0, 1); logical.ry(0.4, 1)
    res = SimpleNamespace(l2p_init=[2, 1], l2p_final=[2, 0])
    ideal = Statevector(logical).probabilities()
    _, found = run.noisy_output(routed, res, Hardware("t", graph), (1e-9, 1.0, 1.0), [0.0] * 3)
    assert np.allclose(found, ideal, atol=1e-6) and run.two_scores(found, ideal) == pytest.approx((1, 1), abs=1e-5)
    assert run.two_scores(np.full(4, 0.25), ideal)[1] == pytest.approx(0)


@pytest.mark.parametrize("low, high, expected", [(0.001, 0.007, "BELOW"), (0.02, 0.03, "ABOVE"), (0.004, 0.012, "CONSISTENT with the model, with"), (0.004, 0.009, "CONSISTENT with the model once")])
def test_a_shortfall_is_read_against_the_fair_reference(low, high, expected):
    """Raw prediction 0.010, of which 80% is expected to survive the choice of circuits."""
    found = analyse.shortfall(low, high, 0.010, 0.8)
    assert found["fair_reference"] == pytest.approx(0.008) and found["reading"].startswith(expected)


def test_a_circuit_measured_on_another_day_is_not_measured_again(monkeypatch, tmp_path):
    """Section 13: every measurement is a different circuit."""
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps(dict(circuits_per_job=dict(qaoa=2), minimum_predicted_gain=0.05, shots=4000, candidates=dict(qaoa=[dict(circuit=c) for c in "abcd"]))))
    monkeypatch.setattr(run, "PLAN", str(plan))
    monkeypatch.setattr(run, "usable_device", lambda backend: (None, []))
    monkeypatch.setattr(run, "noise_data", lambda backend, hw: None)
    monkeypatch.setattr(run, "builders", lambda: dict.fromkeys("abcd"))
    monkeypatch.setattr(run, "build_pair", lambda entry, *rest: ([dict(circuit=entry["circuit"], placement=p) for p in ("scored", "greedy")], ""))
    pubs, passed_over, _, _ = run.build_day(None, 2, used={"a", "c"})
    assert {p["circuit"] for p in pubs} == {"b", "d"} and [s["circuit"] for s in passed_over] == ["a", "c"]


def test_the_planned_graphs_are_new_and_all_different():
    """No graph twice, and none that any earlier experiment used, whatever the vertices are called."""
    import networkx as nx
    from scripts.independent_set import known
    with open(run.PLAN, encoding="utf-8") as f:
        planned = json.load(f)["candidates"]["qaoa"]
    graphs, _ = known()
    for e in planned:
        g = nx.Graph([tuple(map(int, pair.split("-"))) for pair in e["edges"].split()])
        assert graphs.match(g) is None, e["circuit"]
        graphs.add(g, ("list", e["circuit"]))


def test_section_20_quotes_the_dry_run_as_it_is_on_file():
    folder = os.path.join(ROOT, "results", "hardware_v3", "dry_run")
    with open(os.path.join(folder, "summary.json"), encoding="utf-8") as fh:
        summary = json.load(fh)
    with open(os.path.join(ROOT, "docs", "HARDWARE_PREREG_V3.md"), encoding="utf-8") as fh:
        section = fh.read().split("## 20. ")[1]
    if summary["source"] != "SIMULATION" or len({p["circuit"] for p in summary_pairs(folder)}) != 54:
        raise AssertionError("the dry run is not 54 different simulated circuits")
    result = summary["families"]["qaoa"]
    signed = lambda x: f"{x:+.4f}".replace("-", "\u2212")
    wanted = [f"{signed(r['mean'])} [{signed(r['low'])}, {signed(r['high'])}]" for r in (result, result["linear_fidelity"])]
    wanted += [", ".join(signed(result["by_day"][d]["mean"]) for d in "123")]
    wanted += [f"{n} " for n in summary["passed_over_by_reason"].values()]
    kept = result["against_the_model"]["signal_kept"]
    wanted += [f"scored {kept['scored']:.3f}, greedy {kept['greedy']:.3f}, ratio {kept['ratio']:.3f} [{kept['ratio_low']:.3f}, {kept['ratio_high']:.3f}]"]
    with open(os.path.join(folder, "signal_check.csv"), encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    total = lambda column: sum(float(r[column]) for r in rows)
    wanted += [f"{total('simulated_counts') / total('predicted_with_decoherence'):.3f} times the prediction",
               f"{total('simulated_counts') / total('predicted_gates_and_readout_only'):.3f} times a prediction without decoherence"]
    if [w for w in wanted if w not in section]:
        raise AssertionError([w for w in wanted if w not in section])


def summary_pairs(folder):
    with open(os.path.join(folder, "pairs.csv"), encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def couple(name, first="greedy"):
    return [dict(circuit=name, placement=p) for p in (first, "scored" if first == "greedy" else "greedy")]


def test_pairs_must_stand_together_in_one_job():
    if run.require_pairs(couple("a") + couple("b", "scored")) != 2:
        raise AssertionError("two good pairs were not counted")
    a, b = couple("a"), couple("b")
    for wrong in ([a[0], b[0], a[1], b[1]], a[:1], a + b[:1], [a[0], a[0]], a + a, [b[0]] + a + [b[1]]):
        with pytest.raises(SystemExit, match="REFUSED"):
            run.require_pairs(wrong)


@pytest.mark.parametrize("day", (1, 2, 3))
def test_no_dry_run_job_splits_a_pair(day):
    with open(os.path.join(ROOT, "results", "hardware_v3", "dry_run", "jobs.jsonl"), encoding="utf-8") as fh:
        job = next(j for j in map(json.loads, fh) if j["day"] == day)
    if run.require_pairs(job["pubs"]) != 18:
        raise AssertionError(f"day {day} does not hold 18 pairs")


RAW, FAIR = 0.0111, 0.0092
SAME, WORSE = dict(scored=0.8, greedy=0.8, ratio=1.0, ratio_low=0.95, ratio_high=1.05), dict(scored=0.7, greedy=0.9, ratio=0.78, ratio_low=0.7, ratio_high=0.9)


@pytest.mark.parametrize("low, high, signal, start", [
    (-0.001, 0.02, SAME, "THE EFFECT IS NOT SHOWN TO BE REAL"), (-0.004, 0.004, WORSE, "THE EFFECT IS NOT SHOWN TO BE REAL"), (0.002, 0.012, SAME, "NO SHORTFALL"),
    (0.002, 0.010, WORSE, "REGRESSION TO THE MEAN IS ENOUGH"), (0.001, 0.005, SAME, "THE MODEL IS OPTIMISTIC FOR BOTH"), (0.001, 0.005, WORSE, "THE MODEL OVERRATES THE SCORED"),
    (0.001, 0.005, dict(SAME, scored=1.1, greedy=1.1), "NOT EXPLAINED"), (None, None, SAME, "NO INTERVAL")])
def test_a_shortfall_gets_one_explanation(low, high, signal, start):
    if not analyse.explain(low, high, RAW, FAIR, signal).startswith(start):
        raise AssertionError(analyse.explain(low, high, RAW, FAIR, signal))


def test_the_signal_shares_tell_a_common_loss_from_one_of_the_scored_placement():
    predicted = [(0.5 + 0.01 * i, 0.4 + 0.012 * i) for i in range(20)]
    pairs = lambda s, g: [dict(linear_scored=a * s, predicted_linear_scored=a, linear_greedy=b * g, predicted_linear_greedy=b) for a, b in predicted]
    common, own = analyse.signal_kept(pairs(0.8, 0.8)), analyse.signal_kept(pairs(0.6, 0.8))
    if abs(common["ratio"] - 1) > 1e-9 or not common["ratio_low"] <= 1 + 1e-9 or abs(own["ratio"] - 0.75) > 1e-9 or own["ratio_high"] >= 1:
        raise AssertionError((common, own))


def test_the_routes_are_scored_again_with_the_next_new_calibration():
    pubs = [dict(circuit="a", placement="greedy", couplers={"0-1": 2}), dict(circuit="a", placement="scored", couplers={"1-2": 2})]
    day = lambda t, bad, good: dict(calibration=t, coupler_errors={"0-1": bad, "1-2": good})
    jobs = [dict(backend="ibm_fez", calibration_timestamp="t1", pubs=pubs)]
    history = {"ibm_fez": [day("t0", 0.5, 0.5), day("t1", 0.1, 0.0), day("t2", 0.1, 0.0), day("t3", 0.05, 0.0)]}
    found = analyse.rescored(jobs, history)
    if abs(found["planned"] - (1 - 0.81)) > 1e-12 or abs(found["later"] - (1 - 0.9025)) > 1e-12:      # t2 has no new error and is skipped
        raise AssertionError(found)
    if analyse.rescored(jobs, {"ibm_fez": history["ibm_fez"][:3]}) is not None:
        raise AssertionError("no later calibration, so there is nothing to report")


@pytest.mark.parametrize("changed, overlap, worst, circuits, ask", [(170, 0, 0.0080, 18, True), (170, 0, 0.0081, 18, False), (170, 1, 0.005, 18, False), (3, 0, 0.005, 18, False), (170, 0, 0.005, 17, False), (170, 0, None, 0, False)])
def test_job_3_is_asked_for_only_if_both_conditions_hold(changed, overlap, worst, circuits, ask):
    """Section 26 of docs/HARDWARE_PREREG_V3.md."""
    import hw3_job3_check
    assert hw3_job3_check.verdict(changed, overlap, worst, circuits)[2].startswith("ASK") is ask


def test_the_job_3_check_takes_the_circuits_that_the_job_would_take(monkeypatch):
    """The check works on several candidates at a time. It must pick the same ones as hw3_run.build_day: in list order, none twice, none measured before."""
    import hw3_job3_check as check
    with open(run.PLAN, encoding="utf-8") as f:
        plan = json.load(f)
    names = [e["circuit"] for e in plan["candidates"]["qaoa"]]
    used, qualifies = set(names[:7]), lambda name: names.index(name) % 3 == 0
    pair = lambda entry, *_: ([dict(circuit=entry["circuit"], placement=p, native=None) for p in ("scored", "greedy")], "") if qualifies(entry["circuit"]) else (None, "predicted gain too small")

    class InOrder:
        def __init__(self, *_):
            pass
        def __enter__(self):
            return self
        def __exit__(self, *_):
            pass
        imap = staticmethod(map)

    monkeypatch.setattr(check, "Pool", InOrder)
    monkeypatch.setattr(check, "build_pair", pair)
    monkeypatch.setattr(check, "READY", (dict.fromkeys(names), None, None, None), raising=False)
    monkeypatch.setattr(run, "build_pair", pair)
    monkeypatch.setattr(run, "builders", lambda: dict.fromkeys(names))
    monkeypatch.setattr(run, "usable_device", lambda backend: (None, []))
    monkeypatch.setattr(run, "noise_data", lambda *_: None)
    planned = {p["circuit"] for p in run.build_day(None, 3, used)[0]}
    found = [p["circuit"] for p in check.first_that_qualify(used)]
    assert set(found) == planned and len(found) == 18 and found == sorted(found, key=names.index)
