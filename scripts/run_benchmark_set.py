"""Week 3 step 1: the fixed benchmark set on two synthetic calibration samples.

34 circuits (QAOA-8, QAOA-10, QFT-5, QFT-6, 30 seeded random circuits) x 2 calibration
samples x 6 methods: the full A* ablation (A*-hop, A*-hop+comm, A*-noise,
A*-noise+comm), Qiskit-Sabre under the fair protocol, and Qiskit-Sabre-L1 as a
separately labelled default-settings column.

Rules are fixed in docs/DECISIONS.md D-28. Output: results/week3/benchmark_set.csv.
Every value here is SIMULATION on a SYNTHETIC calibration; nothing is hardware.

    python scripts/run_benchmark_set.py [--out results/week3/benchmark_set.csv]
"""

from __future__ import annotations

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from week3_common import (  # noqa: E402
    CALIBRATION_SEEDS,
    benchmark_set,
    commuting_fraction,
    device,
    n_2q_gates,
    run_one,
    time_range,
    write_csv,
)

METHODS = [
    "A*-hop", "A*-hop+comm", "A*-noise", "A*-noise+comm",
    "Qiskit-Sabre", "Qiskit-Sabre-L1",
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/week3/benchmark_set.csv")
    args = ap.parse_args()

    entries = benchmark_set()
    rows = []
    t_start = time.perf_counter()
    total = len(entries) * len(CALIBRATION_SEEDS) * len(METHODS)
    done = 0
    for cal in CALIBRATION_SEEDS:
        hw = device(cal)
        for e in entries:
            circ = e["build"]()
            meta = dict(
                circuit=e["name"], family=e["family"], n_qubits=e["n"],
                circuit_seed=e["seed"], calibration=cal,
                n_2q=n_2q_gates(circ),
                commuting_fraction=round(commuting_fraction(circ), 6),
            )
            meta["trivial"] = meta["n_2q"] == 0
            for m in METHODS:
                row = dict(meta)
                row.update(run_one(circ, hw, m))
                rows.append(row)
                done += 1
                print(f"[{done:3d}/{total}] cal{cal} {e['name']:14s} {m:16s} "
                      f"ok={row['ok']!s:5s} fb={row['fallback']!s:5s} "
                      f"swaps={row['swaps']!s:4s} {row['unitary_check']}", flush=True)

    write_csv(args.out, rows)
    print(f"\nwrote {len(rows)} rows to {args.out}")
    print(f"routing time per run (untraced): {time_range([r['runtime_s'] for r in rows])}")
    print(f"total elapsed: {time.perf_counter() - t_start:.0f} s")


if __name__ == "__main__":
    main()
