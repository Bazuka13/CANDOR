"""Experiment 2 again, with SABRE at Qiskit's default of 20 trials (docs/HARDWARE_PREREG_V4.md, section 10).

    python scripts/hw4_repeat.py --job A                                 # DRY RUN on a simulator (default)
    python scripts/hw4_repeat.py --job A --backend ibm_fez               # DRY RUN on the live calibration, sends nothing
    python scripts/hw4_repeat.py --job A --backend ibm_fez --owner-approves-submission
    python scripts/hw4_repeat.py --fetch JOB_ID                          # download a finished job, sends nothing
    python scripts/hw4_analyse.py --dir results/hardware_v4/trials_20    # the analysis of experiment 2, unchanged

Everything but SABRE's number of trials is that of the first run: job A holds the circuits of job A in the same order and in the same places on the chip. CANDOR's circuits are the
executed ones, sent again as they were. As a check SABRE is routed with 5 trials as well, and must give the circuit that was executed then. ONLY the third form can send a job.

CREDENTIALS: only `QiskitRuntimeService()` with no arguments (tests/test_ibm_job_script.py).
"""
from __future__ import annotations

import argparse, datetime, json, os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

from qiskit import QuantumCircuit, qpy  # noqa: E402

from candor.circuit import prepare_circuit  # noqa: E402
from candor.pipeline import FROZEN_V0_2, build_routed_circuit, route  # noqa: E402
from candor.verify import circuit_operator  # noqa: E402
import hw3_run as first  # noqa: E402
import hw4_run as before  # noqa: E402
import sabre_trials  # noqa: E402
from hw4_circuits import NOISE_FACTOR, builders  # noqa: E402
from hw4_routes import predictions  # noqa: E402
from ibm_test_job import _calibration_timestamp, _git_commit, _to_native, _with_measurements  # noqa: E402
from scripts import run_fairness as fair  # noqa: E402

DIR, TRIALS, JOBS = "results/hardware_v4/trials_20", 20, ("A", "B", "C")
SAME = ("native_ops", "native_depth", "measured_qubits", "couplers", "instructions_sha256_16")


def sabre_version(circuit, hw, layout, trials, backend, expected):
    res, info = fair.baseline("sabre", circuit, hw, layout, trials)
    if tuple(res.l2p_init) != tuple(layout):
        raise SystemExit("SABRE did not keep the placement")
    fair.check(circuit, info["routed_qc"], hw, res, "sabre", expected)
    final = tuple(hw.origin[p] for p in res.l2p_final)
    routed = QuantumCircuit(backend.num_qubits)
    routed.compose(info["routed_qc"], hw.origin, inplace=True)
    return res, info["routed_qc"], final, _to_native(_with_measurements(routed, final), backend)


def build_job(backend, label, simulated=False):
    """The pubs of the first run in their order, with a new SABRE circuit in every pair."""
    old = next(r for r in first.records(before.DIR) if r["job"] == label)
    with open(f"{before.DIR}/{old['job_id']}_executed.qpy", "rb") as f:
        executed = qpy.load(f)
    hw, dead = first.usable_device(backend)
    then = sabre_trials.stored(label)[0]                        # the calibration that CANDOR routed with
    if simulated:                                               # the simulator holds an older snapshot with other missing couplers: a dry run uses the device of the first run
        hw = then
    noise, build, out = first.noise_data(backend, hw), builders(), []
    error = {f"{hw.origin[u]}-{hw.origin[v]}": hw.err(u, v) for u, v in hw.edges}
    for i in range(0, len(old["pubs"]), 2):
        pair = {p["router"]: (p, executed[j]) for j, p in enumerate(old["pubs"][i:i + 2], i)}
        name = pair["candor"][0]["circuit"]
        circuit = prepare_circuit(build[name]())
        expected, layout = circuit_operator(circuit), [hw.origin.index(q) for q in pair["candor"][0]["l2p_initial"]]
        res, info = route(circuit, then, method=first.METHOD, initial_layout=[then.origin.index(q) for q in pair["candor"][0]["l2p_initial"]], **FROZEN_V0_2)
        if (res.swaps, [then.origin[q] for q in res.l2p_final]) != (pair["candor"][0]["swaps"], pair["candor"][0]["l2p_final"]) or then.origin != hw.origin:
            raise SystemExit(f"{name}: CANDOR's executed route is not rebuilt, so its prediction would be for another circuit")
        *_, native5 = sabre_version(circuit, hw, layout, 5, backend, expected)
        if any(first.identity(native5)[k] != first.identity(pair["sabre"][1])[k] for k in SAME):
            raise SystemExit(f"{name}: SABRE at 5 trials does not give the executed circuit again, so more than the trials has changed")
        sres, srouted, final, native = sabre_version(circuit, hw, layout, TRIALS, backend, expected)
        found = dict(candor=(res, build_routed_circuit(res, info)), sabre=(sres, srouted))
        plain, stronger = predictions(circuit, found, hw, *noise), predictions(circuit, found, hw, *noise, factor=NOISE_FACTOR)
        for p, circuit_ in ((pair["candor"][0], pair["candor"][1]), (pair["sabre"][0], native)):
            router, seen = p["router"], first.identity(circuit_)
            if router == "candor" and any(seen[k] != p[k] for k in SAME):
                raise SystemExit(f"{name}: the stored circuit is not the one on record")
            pair[router] = dict(p, swaps=found[router][0].swaps, l2p_final=p["l2p_final"] if router == "candor" else list(final), search_finished=p["search_finished"], predicted_esp=round(plain[router]["esp"], 6),
                                **{f"predicted_{m}": plain[router][m] for m in ("hellinger", "linear")}, **{f"predicted_{m}_noisier": stronger[router][m] for m in ("hellinger", "linear")},
                                worst_coupler_error=round(max(error[c] for c in seen["couplers"]), 6), **seen, native=circuit_, same_circuit_as_with_5_trials=router == "sabre" and seen["instructions_sha256_16"] == p["instructions_sha256_16"])
        if all(pair["candor"][k] == pair["sabre"][k] for k in ("native_ops", "native_depth", "measured_qubits", "couplers")):
            raise SystemExit(f"{name}: both versions are the same circuit and cannot be told apart")
        out += [pair[p["router"]] for p in old["pubs"][i:i + 2]]
    return old, out, [list(e) for e in dead]


def refuse_unless_ready(label, submitted):
    if first.git("diff", "--quiet", first.TAG, "--", "candor").returncode:
        raise SystemExit(f"REFUSED: candor/ differs from {first.TAG}, or the tag does not exist")
    for path in (before.RULES, "scripts/hw4_repeat.py", "scripts/hw4_analyse.py", "scripts/hw4_routes.py", sabre_trials.CALIBRATIONS, sabre_trials.OUT):
        if first.git("ls-files", "--error-unmatch", path).returncode or first.git("diff", "--quiet", "HEAD", "--", path).returncode:
            raise SystemExit(f"REFUSED: {path} is not committed")
    with open(sabre_trials.OUT, encoding="utf-8") as f:
        if not json.load(f)["decision"]["repeat_on_hardware"]:
            raise SystemExit("REFUSED: the simulation at 20 trials does not support a repeat")
    if any(r["job"] == label for r in submitted):
        raise SystemExit(f"REFUSED: job {label} was sent before")
    for directory in (first.DIR, before.DIR, DIR):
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


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--job", choices=JOBS)
    ap.add_argument("--backend", help="live backend; without it the dry run uses a simulator")
    ap.add_argument("--owner-approves-submission", action="store_true", help="send the job; passed only after the owner approved it in a message")
    ap.add_argument("--fetch", metavar="JOB_ID")
    args = ap.parse_args()
    if args.fetch:
        return fetch(args.fetch)
    send, label = args.owner_approves_submission, args.job
    if label is None:
        ap.error("--job is required")
    if send and args.backend != before.DEVICE:
        raise SystemExit(f"REFUSED: the plan is for {before.DEVICE}, not for {args.backend}")
    if send:
        refuse_unless_ready(label, first.records(DIR))
    if args.backend:
        from qiskit_ibm_runtime import QiskitRuntimeService
        backend = QiskitRuntimeService().backend(args.backend)  # the ONLY credential path
    else:
        from qiskit_ibm_runtime.fake_provider import FakeFez
        backend = FakeFez()
    simulated, directory = not args.backend, DIR if args.backend else f"{DIR}/dry_run"
    old, pubs, dead = build_job(backend, label, simulated)
    in_pairs, calibration = before.require_pairs(pubs), _calibration_timestamp(backend)
    print(f"backend {backend.name}, calibration {calibration}, job {label} again with SABRE at {TRIALS} trials, {len(pubs)} pubs x {old['shots']} shots, couplers left out: {dead}")
    for a, b in zip(pubs[::2], pubs[1::2]):
        c, s = (a, b) if a["router"] == "candor" else (b, a)
        print(f"  {c['circuit']:28s} SWAPs {c['swaps']:2d} against {s['swaps']:2d}{' (as with 5 trials)' if s['same_circuit_as_with_5_trials'] else ''}  Hellinger predicted {c['predicted_hellinger']:.4f} against {s['predicted_hellinger']:.4f}  worst coupler {max(c['worst_coupler_error'], s['worst_coupler_error']):.4f}")
    print(f"  {in_pairs} pairs, both versions next to each other")
    if not simulated and not send:
        print("DRY RUN on the live calibration: nothing was sent and nothing was written.")
        return
    os.makedirs(directory, exist_ok=True)
    record = dict(job_id="", job=label, repeats=old["job_id"], source="SIMULATION" if simulated else "HARDWARE", backend=backend.name, shots=old["shots"], submitted_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(), calibration_timestamp=calibration, order_seed=old["order_seed"],
                  candor=dict(FROZEN_V0_2), sabre=dict(heuristic="decay", trials=TRIALS, seed=42), placement="that of the first run", couplers_left_out=dead, git_commit=_git_commit(), passed_over=[], pubs=[{k: v for k, v in p.items() if k != "native"} for p in pubs])
    circuits = [p["native"] for p in pubs]
    if simulated:
        result = before.simulated_results(circuits, old["shots"], before.SIMULATOR_SEED + 10 + JOBS.index(label))
        record["job_id"] = f"dryrun-job{label}"
    else:
        from qiskit_ibm_runtime import SamplerV2
        record["job_id"] = SamplerV2(mode=backend).run(circuits, shots=old["shots"]).job_id()
    kept = [r for r in first.records(directory) if r["job"] != label]
    with open(f"{directory}/jobs.jsonl", "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(r) + "\n" for r in kept + [record])
    if simulated:
        first.save_results(directory, record["job_id"], circuits, result, "SIMULATION")
        print("DRY RUN on a simulator: no account was used and nothing was sent to IBM.")
    else:
        print(f"SENT job {record['job_id']} to {backend.name}; recorded in {directory}/jobs.jsonl")


if __name__ == "__main__":
    main()
