"""Third hardware series (docs/HARDWARE_PREREG_V3.md): build one day's job, and dry-run it.

    python scripts/hw3_run.py --day 1                           # DRY RUN on a simulator (default)
    python scripts/hw3_run.py --day 1 --backend ibm_fez         # DRY RUN on the live calibration, sends nothing
    python scripts/hw3_run.py --day 1 --backend ibm_fez --owner-approves-submission
    python scripts/hw3_run.py --fetch <job id>                  # download a finished job, sends nothing

ONLY the third form can send a job, and only if all of these hold as well: the tag v0.2-results
exists and candor/ is unchanged since it, circuits.json is committed, the backend is the planned
one, and neither this day nor today's date has a job yet. The simulator run goes through the same code and writes the same
files, under results/hardware_v3/dry_run/, marked SIMULATION.

Then: python scripts/hw3_analyse.py [--dir results/hardware_v3/dry_run]

CREDENTIALS: only `QiskitRuntimeService()` with no arguments (tests/test_ibm_job_script.py).
"""
from __future__ import annotations

import argparse, datetime, hashlib, json, os, random, subprocess, sys
from collections import Counter
from statistics import median
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import networkx as nx  # noqa: E402
import numpy as np  # noqa: E402
from qiskit import QuantumCircuit, qpy  # noqa: E402
from qiskit.quantum_info import Statevector  # noqa: E402

from candor.circuit import prepare_circuit  # noqa: E402
from candor.hardware import Hardware, from_backend  # noqa: E402
from candor.pipeline import FROZEN_V0_2, build_routed_circuit, route  # noqa: E402
from candor.placement import greedy_placement, scored_placement  # noqa: E402
from candor.circuit import DependencyDAG  # noqa: E402
from scripts.esp_validation import simulate  # noqa: E402
from ibm_test_job import _calibration_timestamp, _git_commit, _to_native, _with_measurements  # noqa: E402
from scripts.expanded_set import fingerprint  # noqa: E402
from hw3_circuits import DEVICE, builders  # noqa: E402

DIR, TAG = "results/hardware_v3", "v0.2-results"
PLAN = f"{DIR}/circuits.json"
METHOD, PLACEMENTS = "A*-noise+comm", {"scored": scored_placement, "greedy": greedy_placement}      # the frozen router for both
DEAD, ORDER_SEED = 0.5, 20270100
SIMULATOR_SEED = 20270101
COLLAPSED_SHARE = 0.5                                       # one outcome above this share: a fault, not a result


def usable_part(hw):
    """The device without couplers whose reported error is 0.5 or more, and without qubits this cuts off.

    A cut-off qubit has to go too: the placement would see no noise on it and could choose it.
    `origin` holds the device's own number of each qubit that is left.
    """
    dead = [e for e in hw.edges if hw.err(*e) >= DEAD]
    graph = hw.graph.copy()
    graph.remove_edges_from(dead)
    alive = Hardware(hw.name, graph, t1=hw.t1, t2=hw.t2, synthetic_noise=hw.synthetic_noise)
    return alive.subgraph(max(nx.connected_components(graph), key=len)), dead


def usable_device(backend):
    return usable_part(from_backend(backend))


def read_out(probabilities, errors):
    """Flip every bit with its qubit's readout error. `errors[q]` belongs to logical qubit q, the q-th bit from the right."""
    n = len(errors)
    p = probabilities.reshape((2,) * n)
    for q, e in enumerate(errors):
        p = (1 - e) * p + e * np.flip(p, n - 1 - q)
    return p.ravel()


def noise_data(backend, hw):
    """Median time of one two-qubit gate, median T1 and T2, and the readout error of every qubit of `hw`. All reported by IBM."""
    target = backend.target
    gate = next(g for g in ("cz", "ecr", "cx") if g in target.operation_names)
    qubits = [target.qubit_properties[q] for q in hw.origin]
    times = (median(p.duration for p in target[gate].values() if p and p.duration), median(q.t1 for q in qubits if q.t1), median(q.t2 for q in qubits if q.t2))
    return times, [target["measure"][(q,)].error or 0.0 for q in hw.origin]


def noisy_output(routed, res, hw, times, readout):
    """Density matrix and outcome probabilities under coupler errors, T1, T2 and readout errors. A MODEL PREDICTION."""
    rho, _ = simulate(routed, res.l2p_init, res.l2p_final, hw.err, times, "full")
    p = read_out(np.clip(np.diag(rho).real, 0, None), [readout[q] for q in res.l2p_final])
    return rho, p / p.sum()


def two_scores(probabilities, ideal):
    """Hellinger fidelity and linear fidelity (1 = ideal output, 0 = uniform noise) of an outcome distribution."""
    size = len(ideal)
    return float((np.sqrt(probabilities) @ np.sqrt(ideal)) ** 2), float((size * probabilities @ ideal - 1) / (size * ideal @ ideal - 1))


def identity(circuit):
    """What tells two executed circuits apart: gate counts, depth, measured qubits, couplers used."""
    where = lambda inst: [circuit.find_bit(q).index for q in inst.qubits]
    couplers = Counter("-".join(map(str, sorted(where(i)))) for i in circuit.data if len(i.qubits) == 2 and i.operation.name != "barrier")
    measured = {circuit.find_bit(i.clbits[0]).index: where(i)[0] for i in circuit.data if i.operation.name == "measure"}
    lines = [f"{i.operation.name} {[round(float(p), 9) for p in i.operation.params]} {where(i)}" for i in circuit.data]
    return dict(native_ops={k: int(v) for k, v in sorted(circuit.count_ops().items())}, native_depth=circuit.depth(),
                measured_qubits=[measured[c] for c in sorted(measured)], couplers=dict(sorted(couplers.items())),
                instructions_sha256_16=hashlib.sha256("\n".join(lines).encode()).hexdigest()[:16])


def build_pair(entry, build, hw, backend, minimum_gain, noise):
    """One circuit from both placements, or the reason why it cannot be used today."""
    circuit = build()
    assert fingerprint(prepare_circuit(circuit)) == entry["gate_list_sha256_16"], f"{entry['circuit']} no longer matches {PLAN}"
    pair, dag = [], DependencyDAG(prepare_circuit(circuit))
    layouts, ideal = {name: place(dag, hw) for name, place in PLACEMENTS.items()}, Statevector(prepare_circuit(circuit)).probabilities()
    if layouts["scored"] == layouts["greedy"]:
        return None, "both placements are the same"
    routes = {}
    for name, layout in layouts.items():
        routes[name] = res, info = route(circuit, hw, method=METHOD, initial_layout=layout, **FROZEN_V0_2)
        if res.unitary_check != "passed":
            return None, f"equivalence check {res.unitary_check} ({name})"
    if round(routes["scored"][0].esp, 6) - round(routes["greedy"][0].esp, 6) < minimum_gain:
        return None, "predicted gain too small"
    for name, (res, info) in routes.items():
        on_device = lambda layout: [hw.origin[p] for p in layout]           # from here on, the device's own numbers
        routed, small = QuantumCircuit(backend.num_qubits), build_routed_circuit(res, info)
        routed.compose(small, hw.origin, inplace=True)
        predicted = two_scores(noisy_output(small, res, hw, *noise)[1], ideal)
        native = _to_native(_with_measurements(routed, tuple(on_device(res.l2p_final))), backend)
        seen = identity(native)
        error = {f"{hw.origin[u]}-{hw.origin[v]}": hw.err(u, v) for u, v in hw.edges}
        pair.append(dict(circuit=entry["circuit"], distinct_problem=entry["distinct_problem"], n_qubits=entry["n_qubits"], placement=name, method=METHOD,
                         search_finished=not res.fallback, swaps=res.swaps, predicted_esp=round(res.esp, 6),
                         predicted_hellinger=round(predicted[0], 6), predicted_linear=round(predicted[1], 6), l2p_initial=on_device(res.l2p_init), l2p_final=on_device(res.l2p_final),
                         unitary_check=res.unitary_check, worst_coupler_error=round(max(error[c] for c in seen["couplers"]), 6),
                         **seen, native=native))
    a, b = pair
    if all(a[k] == b[k] for k in ("native_ops", "native_depth", "measured_qubits", "couplers")):
        return None, "same gates on the same couplers, cannot be told apart"
    return pair, ""


def build_day(backend, day, used=()):
    """The day's circuits: the first candidates that qualify today and were not in the job of another day (`used`)."""
    with open(PLAN, encoding="utf-8") as f:
        plan = json.load(f)
    hw, dead = usable_device(backend)
    noise = noise_data(backend, hw)
    build, pairs, passed_over = builders(), [], []
    for family, wanted in plan["circuits_per_job"].items():
        found = 0
        for entry in plan["candidates"][family]:
            if found == wanted:
                break
            if entry["circuit"] in used:
                passed_over.append(dict(circuit=entry["circuit"], family=family, reason="measured on another day"))
                continue
            pair, reason = build_pair(entry, build[entry["circuit"]], hw, backend, plan["minimum_predicted_gain"], noise)
            if pair is None:
                passed_over.append(dict(circuit=entry["circuit"], family=family, reason=reason))
                continue
            pairs.append([dict(p, family=family) for p in pair])
            found += 1
        if found < wanted:
            passed_over.append(dict(circuit="", family=family, reason=f"only {found} of {wanted} usable circuits left"))
    rng = random.Random(ORDER_SEED + day)
    rng.shuffle(pairs)
    for pair in pairs:
        rng.shuffle(pair)
    return [p for pair in pairs for p in pair], passed_over, [list(e) for e in dead], plan["shots"]


def require_pairs(pubs):
    """Both placements of a circuit stand next to each other in this one job (section 21). Raised, not asserted, so that `python -O` keeps it.

    Whatever changes between jobs then acts on both. A split pair would compare two calibrations as well as two placements.
    """
    couples = list(zip(pubs[::2], pubs[1::2]))
    broken = [(a["circuit"], b["circuit"]) for a, b in couples if a["circuit"] != b["circuit"] or {a["placement"], b["placement"]} != set(PLACEMENTS)]
    if len(pubs) % 2 or broken or len({a["circuit"] for a, _ in couples}) != len(couples):
        raise SystemExit(f"REFUSED: a pair is split or repeated in this job: {broken or [p['circuit'] for p in pubs]}")
    return len(couples)


def records(directory):
    path = f"{directory}/jobs.jsonl"
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True)


def refuse_unless_ready(day, submitted):
    """Everything that must hold before a job may be sent, beyond the owner's flag."""
    if git("rev-parse", "-q", "--verify", f"refs/tags/{TAG}").returncode:
        raise SystemExit(f"REFUSED: the freeze tag {TAG} does not exist (docs/FREEZE_v0.2.md)")
    if git("diff", "--quiet", TAG, "--", "candor").returncode:
        raise SystemExit(f"REFUSED: candor/ differs from {TAG}")
    if git("ls-files", "--error-unmatch", PLAN).returncode or git("diff", "--quiet", "HEAD", "--", PLAN).returncode:
        raise SystemExit(f"REFUSED: {PLAN} is not committed")
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    if any(r["day"] == day for r in submitted) or any(r["submitted_utc"].startswith(today) for r in submitted):
        raise SystemExit("REFUSED: this day, or today's date, already has a job (one job per day)")


def reject_collapsed(counts, label):
    """Stop if one outcome holds most of the shots, all zeros above all.

    In every planned circuit the likeliest ideal outcome has a probability of at most 0.25 (hw3_circuits.py), and
    noise spreads outcomes out. A share above one half is a fault of the machine or of the simulator, never a
    result (KNOWN_ISSUES K-33). Raised, not asserted, so that `python -O` keeps it.
    """
    for i, c in enumerate(counts):
        if not c or sum(c.values()) == 0:
            raise SystemExit(f"REJECTED: {label} pub {i} has no counts")
        outcome, n = max(c.items(), key=lambda kv: kv[1])
        if n > COLLAPSED_SHARE * sum(c.values()):
            raise SystemExit(f"REJECTED: {label} pub {i} reads {outcome} in {n} of {sum(c.values())} shots. "
                             "The raw counts are kept, and nothing may be scored from this job")


def save_results(directory, job_id, circuits, result, source):
    """The executed circuits and their counts, in the same form for hardware and simulator."""
    with open(f"{directory}/{job_id}_executed.qpy", "wb") as f:
        qpy.dump(circuits, f)
    counts = []
    for r in result:
        register = next(iter(r.data.keys()))
        counts.append(dict(sorted((k, int(v)) for k, v in getattr(r.data, register).get_counts().items())))
    with open(f"{directory}/{job_id}_counts.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(job_id=job_id, source=source, bit_order="rightmost character is classical bit 0, which holds logical qubit 0",
                       counts=counts), f, indent=1)
        f.write("\n")
    print(f"wrote {job_id}_executed.qpy and {job_id}_counts.json to {directory} ({source})")
    reject_collapsed(counts, job_id)                          # after saving: paid counts are never thrown away


def fetch(job_id):
    record = next(r for r in records(DIR) if r["job_id"] == job_id)
    from qiskit_ibm_runtime import QiskitRuntimeService
    job = QiskitRuntimeService().job(job_id)                    # the ONLY credential path
    if str(job.status()) not in ("DONE", "JobStatus.DONE"):
        raise SystemExit(f"job status is {job.status()}, not DONE")
    circuits = [p[0] if isinstance(p, (tuple, list)) else getattr(p, "circuit", p) for p in job.inputs["pubs"]]
    assert len(circuits) == len(record["pubs"])
    save_results(DIR, job_id, circuits, job.result(), "HARDWARE")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--day", type=int, choices=(1, 2, 3))
    ap.add_argument("--backend", help="live backend; without it the dry run uses a simulator")
    ap.add_argument("--owner-approves-submission", action="store_true", help="send the job; the owner passes this, once per job")
    ap.add_argument("--fetch", metavar="JOB_ID")
    args = ap.parse_args()
    if args.fetch:
        return fetch(args.fetch)
    if args.day is None:
        ap.error("--day is required")
    send = args.owner_approves_submission
    if send and not args.backend:
        ap.error("--owner-approves-submission requires --backend")
    if send and args.backend != DEVICE:
        raise SystemExit(f"REFUSED: the plan is for {DEVICE}, not for {args.backend} (docs/HARDWARE_PREREG_V3.md, section 12)")

    submitted = records(DIR)
    if send:
        refuse_unless_ready(args.day, submitted)
    if args.backend:
        from qiskit_ibm_runtime import QiskitRuntimeService
        backend = QiskitRuntimeService().backend(args.backend)  # the ONLY credential path
    else:
        from qiskit_ibm_runtime import fake_provider
        backend = getattr(fake_provider, "Fake" + DEVICE.removeprefix("ibm_").capitalize())()
    simulated = not args.backend
    directory = f"{DIR}/dry_run" if simulated else DIR
    os.makedirs(directory, exist_ok=True)

    used = {p["circuit"] for r in records(directory) if r["day"] != args.day for p in r["pubs"]}
    pubs, passed_over, dead, shots = build_day(backend, args.day, used)
    in_pairs = require_pairs(pubs)                              # before anything is sent
    calibration = _calibration_timestamp(backend)
    print(f"backend {backend.name}, calibration {calibration}, day {args.day}, {len(pubs)} pubs x {shots} shots, couplers left out: {dead}")
    for i, p in enumerate(pubs):
        print(f"  pub {i:2d} {p['circuit']:28s} {p['placement']:6s} swaps {p['swaps']:2d}  search finished {str(p['search_finished']):5s}  predicted ESP {p['predicted_esp']:.4f}  Hellinger {p['predicted_hellinger']:.4f}  "
              f"depth {p['native_depth']:3d}  cz {p['native_ops'].get('cz', 0):3d}  worst coupler {p['worst_coupler_error']:.4f}")
    print(f"  {in_pairs} pairs, both placements of each next to each other in this job")
    print("  passed over:", dict(Counter(s["reason"] for s in passed_over)))

    if not simulated and not send:
        print("DRY RUN on the live calibration: nothing was sent and nothing was written.")
        return
    record = dict(job_id="", day=args.day, source="SIMULATION" if simulated else "HARDWARE", backend=backend.name, shots=shots,
                  submitted_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), calibration_timestamp=calibration, order_seed=ORDER_SEED + args.day,
                  router=dict(FROZEN_V0_2), couplers_left_out=dead, git_commit=_git_commit(), passed_over=passed_over,
                  pubs=[{k: v for k, v in p.items() if k != "native"} for p in pubs])
    from qiskit_ibm_runtime import SamplerV2
    sampler, circuits = SamplerV2(mode=backend), [p["native"] for p in pubs]
    send_job = lambda batch: sampler.run(batch, shots=shots)
    if simulated:
        # One circuit per call. qiskit-aer returns wrong counts for a small circuit that follows a
        # large one in the same call (KNOWN_ISSUES K-33, scripts/aer_batch_fault.py).
        sampler.options.simulator.seed_simulator = SIMULATOR_SEED + args.day
        result = [send_job([c]).result()[0] for c in circuits]
        record["job_id"] = f"dryrun-day{args.day}"
    else:
        record["job_id"] = send_job(circuits).job_id()
    kept = [r for r in records(directory) if r["day"] != args.day] if simulated else submitted
    with open(f"{directory}/jobs.jsonl", "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(r) + "\n" for r in kept + [record])
    if simulated:
        save_results(directory, record["job_id"], circuits, result, "SIMULATION")
        print("DRY RUN on a simulator: no account was used and nothing was sent to IBM.")
    else:
        print(f"SENT job {record['job_id']} to {backend.name}; recorded in {directory}/jobs.jsonl")


if __name__ == "__main__":
    main()
