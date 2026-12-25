"""One day of the planned hardware runs (docs/HARDWARE_LOG.md plan, rules D-33).

Routes every circuit selected in results/hardware/plan_summary.json with both routers
from the same initial layout on the backend's CURRENT calibration, translates each the
same way as the test job (scripts/ibm_test_job.py), and submits them as ONE job.

  * A circuit whose A* routing falls back today is SKIPPED and recorded, not replaced.
  * Pub order is shuffled with a recorded seed (20261218 + day), and the order is recorded.
  * Default is a DRY RUN: it builds everything (on the live backend if --backend is given)
    and submits nothing. A job is sent only with --submit --backend <name> --day <n>.

CREDENTIALS: only `QiskitRuntimeService()` with no arguments (tests/test_ibm_job_script.py).
Predicted ESP values are MODEL PREDICTIONS, not hardware results (D-31).

    python scripts/ibm_day_run.py --backend ibm_fez --day 1            # live dry run
    python scripts/ibm_day_run.py --backend ibm_fez --day 1 --submit
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from candor.benchmarks import SUITE  # noqa: E402
from candor.hardware import from_backend  # noqa: E402
from candor.pipeline import BEFORE_V0_2, build_routed_circuit, route  # noqa: E402
from ibm_test_job import (RECORD_PATH, ROUTERS, BETA, _calibration_timestamp,  # noqa: E402
                          _git_commit, _to_native, _with_measurements)
from week3_common import benchmark_set  # noqa: E402

PLAN_PATH = os.path.join("results", "hardware", "plan_summary.json")
ORDER_SEED_BASE = 20261218


def _builders():
    b = dict(SUITE)
    b.update({e["name"]: e["build"] for e in benchmark_set()})
    return b


def build_day(backend, names):
    hw = from_backend(backend)
    builders = _builders()
    pubs, skipped = [], []
    for name in names:
        circ = builders[name]()
        entries = []
        for method in ROUTERS:
            res, info = route(circ, hw, method=method, region=False, beta=BETA,
                              verify=True, measure_memory=False, **BEFORE_V0_2)
            if not res.success or res.fallback:
                entries = None
                skipped.append(dict(circuit=name, router=method, note=res.note))
                break
            native = _to_native(_with_measurements(build_routed_circuit(res, info),
                                                   tuple(res.l2p_final)), backend)
            entries.append(dict(
                circuit=name, router=method, swaps=res.swaps, esp_model=round(res.esp, 6),
                l2p_initial=list(res.l2p_init), l2p_final=list(res.l2p_final),
                unitary_check=res.unitary_check, native_ops=dict(native.count_ops()),
                native_depth=native.depth(), qc=native))
        if entries is None:
            continue
        if entries[0]["l2p_initial"] != entries[1]["l2p_initial"]:
            raise RuntimeError(f"{name}: routers did not start from the same layout; refusing")
        pubs.extend(entries)
    return pubs, skipped


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--backend", default=None, help="live backend name (read-only unless --submit)")
    ap.add_argument("--day", type=int, required=True, help="day number in the plan (1, 2 or 3)")
    ap.add_argument("--submit", action="store_true", help="actually submit (default: dry run)")
    args = ap.parse_args()
    if args.submit and not args.backend:
        ap.error("--submit requires --backend <name>")

    with open(PLAN_PATH, encoding="utf-8") as f:
        plan = json.load(f)
    names, shots = plan["selected"], int(plan["shots_per_circuit"])

    if args.backend:
        from qiskit_ibm_runtime import QiskitRuntimeService
        backend = QiskitRuntimeService().backend(args.backend)   # the ONLY credential path
    else:
        from qiskit_ibm_runtime.fake_provider import FakeBrisbane
        backend = FakeBrisbane()
    cal = _calibration_timestamp(backend)
    print(f"backend {backend.name}  calibration {cal}  day {args.day}  shots {shots}")

    pubs, skipped = build_day(backend, names)
    seed = ORDER_SEED_BASE + args.day
    random.Random(seed).shuffle(pubs)
    for i, p in enumerate(pubs):
        print(f"  pub {i:2d} {p['circuit']:14s} {p['router']:14s} swaps={p['swaps']:2d} "
              f"predicted_ESP(model)={p['esp_model']:.4f} depth={p['native_depth']} "
              f"unitary={p['unitary_check']}")
    for s in skipped:
        print(f"  SKIPPED {s['circuit']} ({s['router']}): {s['note']}")
    print("  predicted_ESP is a model prediction from reported calibration, NOT a hardware result.")

    if not args.submit:
        print("\nDRY RUN: nothing was submitted.")
        return

    from qiskit_ibm_runtime import SamplerV2
    submitted = _dt.datetime.now(_dt.timezone.utc).isoformat()
    job = SamplerV2(mode=backend).run([p["qc"] for p in pubs], shots=shots)
    record = dict(
        job_id=job.job_id(), backend=backend.name, shots=shots, submitted_utc=submitted,
        calibration_timestamp=cal, kind="day_run", day=args.day, plan=PLAN_PATH,
        pub_order_seed=seed,
        pubs=[{k: v for k, v in p.items() if k != "qc"} for p in pubs],
        skipped=skipped, git_commit=_git_commit(),
    )
    with open(RECORD_PATH, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(record) + "\n")
    print(f"\nSUBMITTED job {record['job_id']} to {backend.name}; record appended to {RECORD_PATH}")


if __name__ == "__main__":
    main()
