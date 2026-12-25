"""Plan the remaining IBM hardware runs. Submits nothing.

Reads three things, all read-only:
  * the live `ibm_fez` calibration, to route each candidate the way it would be routed now;
  * the finished test job, for its measured QPU charge;
  * the instance's quota numbers (only the named numeric fields; identifiers are never read).

Then applies the selection rules fixed in docs/DECISIONS.md D-33 before this script was run,
and writes:
  results/hardware/plan_candidates.csv  every candidate and why it is or is not eligible
  results/hardware/plan_summary.json    selected circuits, shot and quota estimates

Predicted ESP values in the output are MODEL PREDICTIONS from today's reported calibration,
not hardware results (D-31).

CREDENTIALS: only `QiskitRuntimeService()` with no arguments (tests/test_ibm_job_script.py).

    python scripts/plan_hardware_runs.py
"""

from __future__ import annotations

import csv
import io
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from qiskit.quantum_info import Statevector, hellinger_fidelity  # noqa: E402
from qiskit.converters import circuit_to_dag  # noqa: E402
from scipy.stats import binom  # noqa: E402

from candor.benchmarks import SUITE  # noqa: E402
from candor.hardware import from_backend  # noqa: E402
from candor.pipeline import BEFORE_V0_2, build_routed_circuit, route  # noqa: E402
from week3_common import benchmark_set  # noqa: E402

BACKEND = "ibm_fez"
TEST_JOB = "dcimrksf4m3s73cdnik0"
OUT_DIR = os.path.join("results", "hardware")
BETA = 10.0
UNIFORM_MAX = 0.90          # D-33 rule 3
TARGET, MINIMUM, MAX_QAOA = 6, 4, 2
SHOTS = 4000                # PROJECT_BRIEF.md: at least 4,000
DAYS = 3
ROUTERS = ("A*-noise+comm", "Qiskit-Sabre")
QUOTA_FIELDS = ("usage_consumed_seconds", "usage_limit_seconds",
                "usage_remaining_seconds", "usage_limit_reached", "usage_period")


def candidates():
    for name in ("qaoa_6", "qaoa_8", "qaoa_10", "qft_5", "qft_6", "ghz_8", "rand_8"):
        yield name, ("qaoa" if name.startswith("qaoa") else name.split("_")[0]), SUITE[name]
    for e in benchmark_set():
        if e["family"] == "random":
            yield e["name"], "random", e["build"]


def _same_physical_circuit(a, b) -> bool:
    """Equal as dependency graphs, ignoring emission order of independent gates and global phase."""
    a, b = a.copy(), b.copy()
    a.global_phase = b.global_phase = 0
    return circuit_to_dag(a) == circuit_to_dag(b)


def ideal(circ):
    c = circ.remove_final_measurements(inplace=False)
    return {k: float(v) for k, v in Statevector(c).probabilities_dict().items() if v > 1e-15}


def ceiling(dist, shots, rng, n=2000):
    keys = sorted(dist)
    q = np.array([dist[k] for k in keys])
    draws = rng.multinomial(shots, q / q.sum(), size=n) / shots
    return float(np.median((np.sqrt(draws * q).sum(axis=1)) ** 2))


def main() -> None:
    from qiskit_ibm_runtime import QiskitRuntimeService
    service = QiskitRuntimeService()          # the ONLY credential path
    backend = service.backend(BACKEND)
    quota_raw = service.usage()
    quota = {k: quota_raw[k] for k in QUOTA_FIELDS if k in quota_raw}
    test = service.job(TEST_JOB)
    test_metrics = test.metrics()
    test_charge_s = float(test_metrics["usage"]["qpu_charge_time_seconds"])
    test_charge_ru = float(test_metrics["usage"]["value"])   # resource units charged to that job
    test_shots = 2 * 1000

    hw = from_backend(backend)
    try:
        cal_ts = backend.properties().last_update_date.isoformat()
    except Exception:
        cal_ts = "unavailable"

    rng = np.random.default_rng(20261218)
    rows = []
    for name, fam, build in candidates():
        circ = build()
        row = dict(circuit=name, family=fam, n_qubits=circ.num_qubits)
        if not 6 <= circ.num_qubits <= 10:
            row.update(eligible=False, reason="outside 6-10 qubits")
            rows.append(row)
            continue
        ideal_d = ideal(circ)
        f_unif = hellinger_fidelity(ideal_d, {k: 1.0 for k in
                                              (format(i, f"0{circ.num_qubits}b") for i in range(2 ** circ.num_qubits))})
        row["uniform_vs_ideal_F"] = round(f_unif, 4)
        routed = {}
        for m in ROUTERS:
            res, info = route(circ, hw, method=m, region=False, beta=BETA,
                              verify=True, measure_memory=False, **BEFORE_V0_2)
            phys = build_routed_circuit(res, info)
            routed[m] = (res, phys)
        q, s = routed["A*-noise+comm"][0], routed["Qiskit-Sabre"][0]
        # D-33 rule 2 asks whether the two routers produced different circuits. Compare as DAGs:
        # `QuantumCircuit ==` also compares the emission order of independent gates, which
        # marked zero-SWAP circuits (e.g. rand_7_s1001, no 2Q gates) as "different".
        # Global phase is also ignored: it has no physical effect, and Qiskit's path sets it
        # while CANDOR's does not (rand_7_s1001: same gates per qubit, phase 0 vs 1.144 rad).
        identical = _same_physical_circuit(routed["A*-noise+comm"][1], routed["Qiskit-Sabre"][1])
        row.update(
            # The `*_qroute*` column names keep their old spelling: they name columns in
            # the frozen results/hardware/plan_candidates.csv (D-42).
            astar_fallback=bool(q.fallback), qroute_swaps=q.swaps, sabre_swaps=s.swaps,
            same_initial_layout=tuple(q.l2p_init) == tuple(s.l2p_init),
            circuits_identical=identical,
            predicted_esp_qroute_MODEL=round(q.esp, 4), predicted_esp_sabre_MODEL=round(s.esp, 4),
            unitary_check_qroute=q.unitary_check, unitary_check_sabre=s.unitary_check,
            perfect_device_F_at_4000_shots=round(ceiling(ideal_d, SHOTS, rng), 4),
        )
        reasons = []
        if q.fallback:
            reasons.append("A* fell back")
        if identical:
            reasons.append("routed circuits identical")
        if f_unif >= UNIFORM_MAX:
            reasons.append(f"uniform scores {f_unif:.3f} >= {UNIFORM_MAX} against ideal")
        if not row["same_initial_layout"]:
            reasons.append("initial layouts differ")
        row.update(eligible=not reasons, reason="; ".join(reasons) or "eligible")
        rows.append(row)
        print(f"{name:14s} n={circ.num_qubits:2d} fb={q.fallback!s:5s} swaps {q.swaps}/{s.swaps} "
              f"F_unif={f_unif:.3f} -> {row['reason']}", flush=True)

    # Selection, D-33: qaoa_6 first, at most two QAOA, then fixed listed order.
    eligible = [r for r in rows if r["eligible"]]
    chosen, n_qaoa = [], 0
    for r in sorted(eligible, key=lambda r: r["circuit"] != "qaoa_6"):
        if len(chosen) == TARGET:
            break
        if r["family"] == "qaoa":
            if n_qaoa == MAX_QAOA:
                continue
            n_qaoa += 1
        chosen.append(r)
    for r in rows:
        r["selected"] = r in chosen

    n_c = len(chosen)
    circuits_per_day = n_c * len(ROUTERS)
    total_shots = circuits_per_day * SHOTS * DAYS
    # Charge model from the one measured job: seconds per shot, scaled linearly. A fixed
    # per-job overhead inside those 3 s would make this an overestimate, which is the safe side.
    per_shot = test_charge_s / test_shots
    est = total_shots * per_shot
    est_hi = est * 1.5 + DAYS * 1.0          # +50% for longer circuits, +1 s rounding per job
    pairs = n_c * DAYS
    # Smallest number of same-direction pairs a two-sided sign test needs at p < 0.05.
    need = next(k for k in range(pairs // 2, pairs + 1) if 2 * binom.sf(k - 1, pairs, 0.5) < 0.05)

    summary = dict(
        backend=BACKEND, planned_on_calibration=cal_ts, rules="docs/DECISIONS.md D-33",
        candidates=len(rows), eligible=len(eligible),
        selected=[r["circuit"] for r in chosen],
        meets_minimum=n_c >= MINIMUM,
        shots_per_circuit=SHOTS, routers=list(ROUTERS), days=DAYS,
        circuits_per_job=circuits_per_day, jobs=DAYS, total_shots=total_shots,
        test_job=dict(job_id=TEST_JOB, shots=test_shots, qpu_charge_seconds=test_charge_s,
                      charge_resource_units=test_charge_ru),
        estimated_resource_units_linear=round(total_shots * test_charge_ru / test_shots, 3),
        estimated_resource_units_upper=round(est_hi * test_charge_ru / test_charge_s, 3),
        plan_resource_units_per_cycle_from_console=10.0,
        estimated_qpu_seconds_linear=round(est, 1),
        estimated_qpu_seconds_upper=round(est_hi, 1),
        quota=quota,
        paired_comparisons=pairs,
        sign_test_pairs_needed_same_direction=need,
        note=("Estimates scale the one measured test job linearly in shots. predicted_esp_*_MODEL "
              "columns are model predictions, not hardware results."),
    )
    os.makedirs(OUT_DIR, exist_ok=True)
    cols = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with io.open(os.path.join(OUT_DIR, "plan_candidates.csv"), "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with io.open(os.path.join(OUT_DIR, "plan_summary.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, indent=1, default=str)
        f.write("\n")
    print(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    main()
