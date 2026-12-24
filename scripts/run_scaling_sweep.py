"""Week 3 step 2: scaling sweep against SABRE under the fair protocol.

Two regimes, rules fixed in docs/DECISIONS.md D-28:

  exact    6, 8, 10, 12 qubits   A*-noise+comm, w = 1
  bounded 16, 20, 24, 30 qubits  A*-noise+comm, w = 2   (the "bounded variant")
                                 A*-noise+comm, w = 1   (reference: does plain A* reach?)

Every instance is also routed by Qiskit-Sabre (level 0, same initial placement).
Families: QAOA Max-Cut (3-regular, p = 1, graph seeds 0-2) and random circuits
(`random_cx(n, depth=6)`, seeds 2000-2002). Both synthetic calibration samples.

A* with w = 1 is "exact" only with respect to the frontier-restricted action set, for
the fixed placement and the relaxed commutation DAG; a budget-exhausted run is a
greedy fallback and is never counted as exact.

Output: results/week3/scaling.csv. SIMULATION on SYNTHETIC calibrations.

    python scripts/run_scaling_sweep.py [--out results/week3/scaling.csv]
"""

from __future__ import annotations

import argparse
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from week3_common import (  # noqa: E402
    CALIBRATION_SEEDS,
    commuting_fraction,
    device,
    n_2q_gates,
    run_one,
    time_range,
    write_csv,
)
from candor.benchmarks import qaoa_maxcut, random_cx  # noqa: E402

EXACT_SIZES = [6, 8, 10, 12]
BOUNDED_SIZES = [16, 20, 24, 30]
QAOA_SEEDS = [0, 1, 2]
RANDOM_SEEDS = [2000, 2001, 2002]
BOUNDED_WEIGHT = 2.0


def instances():
    for regime, sizes in (("exact", EXACT_SIZES), ("bounded", BOUNDED_SIZES)):
        for n in sizes:
            for s in QAOA_SEEDS:
                yield regime, "qaoa", n, s, (lambda n=n, s=s: qaoa_maxcut(n, p=1, degree=3, seed=s))
            for s in RANDOM_SEEDS:
                yield regime, "random", n, s, (lambda n=n, s=s: random_cx(n, depth=6, seed=s))


def configs(regime):
    if regime == "exact":
        return [("A*-noise+comm", 1.0, "exact"), ("Qiskit-Sabre", 1.0, "sabre")]
    return [
        ("A*-noise+comm", BOUNDED_WEIGHT, "bounded"),
        ("A*-noise+comm", 1.0, "astar_w1_reference"),
        ("Qiskit-Sabre", 1.0, "sabre"),
    ]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/week3/scaling.csv")
    args = ap.parse_args()

    inst = list(instances())
    total = sum(len(configs(r)) for r, *_ in inst) * len(CALIBRATION_SEEDS)
    rows, done, t_start = [], 0, time.perf_counter()
    for cal in CALIBRATION_SEEDS:
        hw = device(cal)
        for regime, fam, n, seed, build in inst:
            circ = build()
            meta = dict(regime=regime, family=fam, n_qubits=n, circuit_seed=seed,
                        calibration=cal, n_2q=n_2q_gates(circ),
                        commuting_fraction=round(commuting_fraction(circ), 6))
            for method, w, role in configs(regime):
                row = dict(meta, role=role)
                try:
                    row.update(run_one(circ, hw, method, weight=w))
                    row["error"] = ""
                except Exception as exc:  # a legality failure must be recorded, not hidden
                    row.update(method=method, weight=w, ok=False, error=repr(exc)[:200])
                    traceback.print_exc()
                rows.append(row)
                done += 1
                print(f"[{done:3d}/{total}] cal{cal} {regime:7s} {fam:6s} n={n:2d} s={seed} "
                      f"{role:18s} ok={row.get('ok')!s:5s} fb={row.get('fallback')!s:5s} "
                      f"swaps={row.get('swaps')!s:4s} t={row.get('runtime_s')}", flush=True)

    write_csv(args.out, rows)
    print(f"\nwrote {len(rows)} rows to {args.out}")
    print(f"routing time per run (untraced): {time_range([r.get('runtime_s') for r in rows])}")
    print(f"total elapsed: {time.perf_counter() - t_start:.0f} s")


if __name__ == "__main__":
    main()
