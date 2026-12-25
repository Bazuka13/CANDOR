"""IBM Quantum test job: one small circuit, both routers, identical initial layout.

This is the "one small test job first" from the Week 3 plan. It exercises the whole
hardware path that the real runs will use -- load a live backend, route the same
circuit with CANDOR and with SABRE from the same initial placement, translate both
to the backend's native gates the same way, submit, record the job -- on a circuit
small enough that a failure costs almost nothing.

CREDENTIALS
-----------
Credentials are loaded ONLY by calling `QiskitRuntimeService()` with no arguments.
That reads an account you saved yourself with `QiskitRuntimeService.save_account(...)`,
or the QISKIT_IBM_* environment variables. This script never accepts, reads, stores,
writes or prints a key or token, and never prints the service object or its account.
`tests/test_ibm_job_script.py` enforces that statically.

SAFETY
------
The default is a DRY RUN on a local fake backend: it routes, translates and prints the
job plan, needs no account, and submits nothing. A real job is sent only with
`--submit`, which also requires `--backend <name>`.

RECORD
------
Every submitted job appends one JSON line to `results/hardware/jobs.jsonl`: job ID,
backend, shots, submission time (UTC), the backend's calibration timestamp, both
routers' initial and final layouts, SWAP counts, and the git commit. Nothing secret is
ever written there.

Results from this script are HARDWARE results only when `--submit` was used and the
job record exists. A dry run is SIMULATION-FREE plumbing: it produces no counts.

Usage:
    python scripts/ibm_test_job.py                          # dry run, fake backend
    python scripts/ibm_test_job.py --submit --backend ibm_brisbane
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import subprocess
import sys
from typing import Any, Dict, List, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qiskit import QuantumCircuit, transpile  # noqa: E402

from candor.benchmarks import SUITE  # noqa: E402
from candor.hardware import from_backend  # noqa: E402
from candor.pipeline import BEFORE_V0_2, build_routed_circuit, route  # noqa: E402

RECORD_PATH = os.path.join("results", "hardware", "jobs.jsonl")
DEFAULT_CIRCUIT = "qaoa_6"
DEFAULT_SHOTS = 1000          # a test job; the real runs use at least 4,000
BETA = 10.0
ROUTERS = ("A*-noise+comm", "Qiskit-Sabre")   # CANDOR vs SABRE, fair protocol


def _git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


def _load_backend(name: str, submit: bool):
    """Return (backend, is_live). Live backends come only from QiskitRuntimeService()."""
    if not submit:
        from qiskit_ibm_runtime.fake_provider import FakeBrisbane
        return FakeBrisbane(), False
    from qiskit_ibm_runtime import QiskitRuntimeService
    service = QiskitRuntimeService()   # the ONLY credential path; nothing is passed in
    return service.backend(name), True


def _calibration_timestamp(backend) -> str:
    try:
        props = backend.properties()
        ts = getattr(props, "last_update_date", None)
        return ts.isoformat() if ts is not None else "unavailable"
    except Exception:
        return "unavailable"


def _with_measurements(phys: QuantumCircuit, l2p_final: Tuple[int, ...]) -> QuantumCircuit:
    """Measure logical qubit i from the physical qubit it ends on, into clbit i."""
    out = QuantumCircuit(phys.num_qubits, len(l2p_final))
    out.compose(phys, inplace=True)
    out.barrier()
    for logical, physical in enumerate(l2p_final):
        out.measure(physical, logical)
    return out


def _to_native(phys: QuantumCircuit, backend) -> QuantumCircuit:
    """Translate to the backend's gate set WITHOUT re-laying-out or re-routing.

    The circuit is already on physical qubits, so the layout is the identity and
    routing is disabled. Both routers' outputs go through this one function at
    optimization level 0, so the translation cannot favour either.
    """
    return transpile(
        phys, backend=backend,
        initial_layout=list(range(phys.num_qubits)),
        routing_method="none",
        optimization_level=0,
    )


def build_jobs(backend, circuit_name: str) -> List[Dict[str, Any]]:
    hw = from_backend(backend)
    circ = SUITE[circuit_name]()
    jobs = []
    for method in ROUTERS:
        res, info = route(circ, hw, method=method, region=False, beta=BETA,
                          verify=True, measure_memory=False, **BEFORE_V0_2)
        if not res.success or res.fallback:
            raise RuntimeError(f"{method} did not produce a completed routing: {res.note}")
        phys = build_routed_circuit(res, info)
        measured = _with_measurements(phys, tuple(res.l2p_final))
        native = _to_native(measured, backend)
        jobs.append(dict(
            router=method,
            swaps=res.swaps,
            esp_model=round(res.esp, 6),
            l2p_initial=list(res.l2p_init),
            l2p_final=list(res.l2p_final),
            unitary_check=res.unitary_check,
            native_ops=dict(native.count_ops()),
            native_depth=native.depth(),
            circuit=native,
        ))
    if jobs[0]["l2p_initial"] != jobs[1]["l2p_initial"]:
        raise RuntimeError("routers did not start from the same initial layout; refusing")
    return jobs


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--submit", action="store_true",
                    help="actually submit to IBM Quantum (default: dry run, nothing sent)")
    ap.add_argument("--backend", default=None, help="live backend name; required with --submit")
    ap.add_argument("--circuit", default=DEFAULT_CIRCUIT, choices=sorted(SUITE))
    ap.add_argument("--shots", type=int, default=DEFAULT_SHOTS)
    args = ap.parse_args()

    if args.submit and not args.backend:
        ap.error("--submit requires --backend <name>")

    backend, live = _load_backend(args.backend or "", args.submit)
    print(f"backend      : {backend.name} ({'LIVE' if live else 'fake, dry run'})")
    print(f"qubits       : {backend.num_qubits}")
    print(f"circuit      : {args.circuit}   shots: {args.shots}")

    jobs = build_jobs(backend, args.circuit)
    for j in jobs:
        print(f"  {j['router']:15s} swaps={j['swaps']:3d} predicted_ESP(model)={j['esp_model']:.4f} "
              f"native_depth={j['native_depth']} unitary_check={j['unitary_check']}")
    print(f"  same initial layout for both routers: {jobs[0]['l2p_initial'] == jobs[1]['l2p_initial']}")
    print("  predicted_ESP is a model prediction from reported calibration, NOT a hardware result.")

    if not live:
        print("\nDRY RUN: nothing was submitted. Use --submit --backend <name> to send the job.")
        return

    from qiskit_ibm_runtime import SamplerV2
    sampler = SamplerV2(mode=backend)
    submitted = _dt.datetime.now(_dt.timezone.utc).isoformat()
    job = sampler.run([j["circuit"] for j in jobs], shots=args.shots)

    record = dict(
        job_id=job.job_id(),
        backend=backend.name,
        shots=args.shots,
        submitted_utc=submitted,
        calibration_timestamp=_calibration_timestamp(backend),
        circuit=args.circuit,
        pub_order=[j["router"] for j in jobs],
        routers={j["router"]: {k: j[k] for k in
                               ("swaps", "esp_model", "l2p_initial", "l2p_final",
                                "unitary_check", "native_ops", "native_depth")}
                 for j in jobs},
        git_commit=_git_commit(),
        kind="test_job",
    )
    os.makedirs(os.path.dirname(RECORD_PATH), exist_ok=True)
    with open(RECORD_PATH, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(record) + "\n")
    print(f"\nSUBMITTED job {record['job_id']} to {backend.name}; record appended to {RECORD_PATH}")


if __name__ == "__main__":
    main()
