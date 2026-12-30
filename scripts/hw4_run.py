"""Hardware experiment 2, CANDOR against SABRE from the same placement (docs/HARDWARE_PREREG_V4.md): build one job, dry-run it, send it.

    python scripts/hw4_run.py --job A                                 # DRY RUN on a simulator (default)
    python scripts/hw4_run.py --job A --backend ibm_fez               # DRY RUN on the live calibration, sends nothing
    python scripts/hw4_run.py --job A --backend ibm_fez --owner-approves-submission
    python scripts/hw4_run.py --fetch JOB_ID                          # download a finished job, sends nothing

ONLY the third form can send a job, and only if the tag v0.2-results exists and candor/ is unchanged since it, the plan and the circuits are committed, this job was not sent
before, and the counts of every earlier job of both experiments are stored and have passed the all-zero check. Jobs A, B and C take circuits from the main list, job U the unselected ones.

CREDENTIALS: only `QiskitRuntimeService()` with no arguments (tests/test_ibm_job_script.py).
"""
from __future__ import annotations

import argparse, datetime, json, os, random, sys
from collections import Counter
from multiprocessing import Pool
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

from qiskit import QuantumCircuit  # noqa: E402

from candor.circuit import prepare_circuit  # noqa: E402
from candor.pipeline import FROZEN_V0_2  # noqa: E402
import hw3_run as first  # noqa: E402
from hw4_circuits import builders  # noqa: E402
from hw4_routes import ROUTERS, TRIALS, predictions, routes  # noqa: E402
from ibm_test_job import _calibration_timestamp, _git_commit, _to_native, _with_measurements  # noqa: E402
from scripts.expanded_set import fingerprint  # noqa: E402

DIR, DEVICE, JOBS = "results/hardware_v4", "ibm_fez", ("A", "B", "C", "U")
PLAN, RULES, ORDER_SEED, SIMULATOR_SEED = f"{DIR}/circuits.json", "docs/HARDWARE_PREREG_V4.md", 20270200, 20270201


def build_pair(entry, build, hw, backend, noise, factor):
    """One circuit from both routers, or the reason why it cannot be used."""
    circuit = build()
    if fingerprint(prepare_circuit(circuit)) != entry["gate_list_sha256_16"]:
        raise SystemExit(f"{entry['circuit']} no longer matches {PLAN}")
    found, pair = routes(circuit, hw), []
    plain, stronger = predictions(circuit, found, hw, *noise), predictions(circuit, found, hw, *noise, factor=factor)
    error = {f"{hw.origin[u]}-{hw.origin[v]}": hw.err(u, v) for u, v in hw.edges}
    for name in ROUTERS:
        res, small = found[name]
        final = tuple(hw.origin[p] for p in res.l2p_final)
        routed = QuantumCircuit(backend.num_qubits)
        routed.compose(small, hw.origin, inplace=True)
        native = _to_native(_with_measurements(routed, final), backend)
        seen = first.identity(native)
        pair.append(dict(circuit=entry["circuit"], distinct_problem=entry["circuit"], family=entry["family"], n_qubits=entry["n_qubits"], router=name, search_finished=not res.fallback, swaps=res.swaps, predicted_esp=round(res.esp, 6),
                         **{f"predicted_{m}": plain[name][m] for m in ("hellinger", "linear")}, **{f"predicted_{m}_noisier": stronger[name][m] for m in ("hellinger", "linear")},
                         l2p_initial=[hw.origin[p] for p in res.l2p_init], l2p_final=list(final), worst_coupler_error=round(max(error[c] for c in seen["couplers"]), 6), **seen, native=native))
    a, b = pair
    if a["l2p_initial"] != b["l2p_initial"]:
        raise SystemExit(f"{entry['circuit']}: the two versions do not start from the same placement")
    if all(a[k] == b[k] for k in ("native_ops", "native_depth", "measured_qubits", "couplers")):
        return None, "same gates on the same couplers, cannot be told apart"
    return pair, ""


def build_job(backend, label, used):
    with open(PLAN, encoding="utf-8") as f:
        plan = json.load(f)
    hw, dead = first.usable_device(backend)
    noise, build, pairs, passed_over = first.noise_data(backend, hw), builders(), [], []
    entries, wanted = (plan["unselected"], len(plan["unselected"])) if label == "U" else (plan["main"], plan["pairs_per_job"])
    for entry in entries:
        if len(pairs) == wanted:
            break
        if entry["circuit"] in used:
            continue
        pair, reason = build_pair(entry, build[entry["circuit"]], hw, backend, noise, plan["noise_factor_from_job_1"])
        if pair is None:
            passed_over.append(dict(circuit=entry["circuit"], reason=reason))
        else:
            pairs.append(pair)
    rng = random.Random(ORDER_SEED + JOBS.index(label))
    rng.shuffle(pairs)
    for pair in pairs:
        rng.shuffle(pair)
    return [p for pair in pairs for p in pair], passed_over, [list(e) for e in dead], plan["shots"]


def require_pairs(pubs):
    """Both versions of a circuit stand next to each other in this one job. Raised, not asserted, so that `python -O` keeps it."""
    couples = list(zip(pubs[::2], pubs[1::2]))
    broken = [(a["circuit"], b["circuit"]) for a, b in couples if a["circuit"] != b["circuit"] or {a["router"], b["router"]} != set(ROUTERS)]
    if len(pubs) % 2 or not pubs or broken or len({a["circuit"] for a, _ in couples}) != len(couples):
        raise SystemExit(f"REFUSED: a pair is split or repeated in this job: {broken or [p['circuit'] for p in pubs]}")
    return len(couples)


def refuse_unless_ready(label, submitted):
    if first.git("rev-parse", "-q", "--verify", f"refs/tags/{first.TAG}").returncode:
        raise SystemExit(f"REFUSED: the freeze tag {first.TAG} does not exist")
    if first.git("diff", "--quiet", first.TAG, "--", "candor").returncode:
        raise SystemExit(f"REFUSED: candor/ differs from {first.TAG}")
    for path in (PLAN, RULES, "scripts/hw4_run.py", "scripts/hw4_routes.py", "scripts/hw4_analyse.py"):
        if first.git("ls-files", "--error-unmatch", path).returncode or first.git("diff", "--quiet", "HEAD", "--", path).returncode:
            raise SystemExit(f"REFUSED: {path} is not committed")
    if any(r["job"] == label for r in submitted):
        raise SystemExit(f"REFUSED: job {label} was sent before")
    for directory in (first.DIR, DIR):
        for r in first.records(directory):
            path = f"{directory}/{r['job_id']}_counts.json"
            if not os.path.exists(path):
                raise SystemExit(f"REFUSED: the counts of the earlier job {r['job_id']} are not stored yet")
            with open(path, encoding="utf-8") as f:
                first.reject_collapsed(json.load(f)["counts"], r["job_id"])


def fetch(job_id):
    record = next(r for r in first.records(DIR) if r["job_id"] == job_id)
    from qiskit_ibm_runtime import QiskitRuntimeService
    job = QiskitRuntimeService().job(job_id)                    # the ONLY credential path
    if str(job.status()) not in ("DONE", "JobStatus.DONE"):
        raise SystemExit(f"job status is {job.status()}, not DONE")
    circuits = [p[0] if isinstance(p, (tuple, list)) else getattr(p, "circuit", p) for p in job.inputs["pubs"]]
    if len(circuits) != len(record["pubs"]):
        raise SystemExit("the job holds another number of circuits than the plan")
    first.save_results(DIR, job_id, circuits, job.result(), "HARDWARE")


def simulate_one(task):
    from qiskit_ibm_runtime import SamplerV2
    from qiskit_ibm_runtime.fake_provider import FakeFez
    circuit, shots, seed = task
    sampler = SamplerV2(mode=FakeFez())
    sampler.options.simulator.seed_simulator = seed
    return sampler.run([circuit], shots=shots).result()[0]


def simulated_results(circuits, shots, seed, workers=6):
    """One circuit per simulator call (KNOWN_ISSUES K-33), several calls at a time. The seed is the same for every call, so the counts do not depend on `workers`."""
    with Pool(workers) as pool:
        return pool.map(simulate_one, [(c, shots, seed) for c in circuits], chunksize=1)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--job", choices=JOBS)
    ap.add_argument("--backend", help="live backend; without it the dry run uses a simulator")
    ap.add_argument("--owner-approves-submission", action="store_true", help="send the job; passed only after the owner approved this job in a message")
    ap.add_argument("--fetch", metavar="JOB_ID")
    args = ap.parse_args()
    if args.fetch:
        return fetch(args.fetch)
    send, label = args.owner_approves_submission, args.job
    if label is None:
        ap.error("--job is required")
    if send and args.backend != DEVICE:
        raise SystemExit(f"REFUSED: the plan is for {DEVICE}, not for {args.backend}")
    submitted = first.records(DIR)
    if send:
        refuse_unless_ready(label, submitted)
    if args.backend:
        from qiskit_ibm_runtime import QiskitRuntimeService
        backend = QiskitRuntimeService().backend(args.backend)  # the ONLY credential path
    else:
        from qiskit_ibm_runtime.fake_provider import FakeFez
        backend = FakeFez()
    simulated = not args.backend
    directory = f"{DIR}/dry_run" if simulated else DIR
    os.makedirs(directory, exist_ok=True)

    pubs, passed_over, dead, shots = build_job(backend, label, {p["circuit"] for r in first.records(directory) if r["job"] != label for p in r["pubs"]})
    in_pairs = require_pairs(pubs)                              # before anything is sent
    calibration = _calibration_timestamp(backend)
    print(f"backend {backend.name}, calibration {calibration}, job {label}, {len(pubs)} pubs x {shots} shots, couplers left out: {dead}")
    for i, p in enumerate(pubs):
        print(f"  pub {i:2d} {p['circuit']:28s} {p['router']:6s} swaps {p['swaps']:2d}  finished {str(p['search_finished']):5s}  Hellinger predicted {p['predicted_hellinger']:.4f}, noisier {p['predicted_hellinger_noisier']:.4f}  depth {p['native_depth']:3d}  cz {p['native_ops'].get('cz', 0):3d}  worst coupler {p['worst_coupler_error']:.4f}")
    print(f"  {in_pairs} pairs, both versions next to each other, each pair from one placement; passed over: {dict(Counter(s['reason'] for s in passed_over))}")
    if not simulated and not send:
        print("DRY RUN on the live calibration: nothing was sent and nothing was written.")
        return
    record = dict(job_id="", job=label, source="SIMULATION" if simulated else "HARDWARE", backend=backend.name, shots=shots, submitted_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), calibration_timestamp=calibration,
                  order_seed=ORDER_SEED + JOBS.index(label), candor=dict(FROZEN_V0_2), sabre=dict(heuristic="decay", trials=TRIALS, seed=42), placement="greedy, the same for both", couplers_left_out=dead, git_commit=_git_commit(), passed_over=passed_over,
                  pubs=[{k: v for k, v in p.items() if k != "native"} for p in pubs])
    circuits = [p["native"] for p in pubs]
    if simulated:
        result = simulated_results(circuits, shots, SIMULATOR_SEED + JOBS.index(label))
        record["job_id"] = f"dryrun-job{label}"
    else:
        from qiskit_ibm_runtime import SamplerV2
        record["job_id"] = SamplerV2(mode=backend).run(circuits, shots=shots).job_id()
    kept = [r for r in first.records(directory) if r["job"] != label] if simulated else submitted
    with open(f"{directory}/jobs.jsonl", "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(r) + "\n" for r in kept + [record])
    if simulated:
        first.save_results(directory, record["job_id"], circuits, result, "SIMULATION")
        print("DRY RUN on a simulator: no account was used and nothing was sent to IBM.")
    else:
        print(f"SENT job {record['job_id']} to {backend.name}; recorded in {directory}/jobs.jsonl")


if __name__ == "__main__":
    main()
