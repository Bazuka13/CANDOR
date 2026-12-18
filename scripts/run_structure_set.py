"""Week 3 step 3a: route the structure-analysis circuit set.

198 circuits from `tunable_commuting(8 qubits, 16 two-qubit gates, p_commute, seed)`:
p_commute in {0.0, 0.1, ..., 1.0} x 18 seeds each (seeds 3000 + 100*level + k).
Width and gate count are held fixed so commuting content is the main thing that varies.

Methods: A*-hop, A*-hop+comm, A*-noise+comm, Qiskit-Sabre (fair protocol), on both
synthetic calibration samples. Rules: docs/DECISIONS.md D-28.

Output: results/week3/structure_runs.csv. SIMULATION on SYNTHETIC calibrations.
"""

from __future__ import annotations

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from week3_common import (  # noqa: E402
    CALIBRATION_SEEDS,
    commuting_fraction,
    device,
    n_2q_gates,
    run_one,
    time_range,
    tunable_commuting,
    write_csv,
)

N_QUBITS, N_2Q = 8, 16
LEVELS = [round(0.1 * i, 1) for i in range(11)]
SEEDS_PER_LEVEL = 18
METHODS = ["A*-hop", "A*-hop+comm", "A*-noise+comm", "Qiskit-Sabre"]


def circuits():
    for li, p in enumerate(LEVELS):
        for k in range(SEEDS_PER_LEVEL):
            seed = 3000 + 100 * li + k
            yield f"tune_p{p:.1f}_s{seed}", p, seed, tunable_commuting(N_QUBITS, N_2Q, p, seed)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/week3/structure_runs.csv")
    args = ap.parse_args()
    circs = list(circuits())
    total = len(circs) * len(CALIBRATION_SEEDS) * len(METHODS)
    rows, done, t0 = [], 0, time.perf_counter()
    for cal in CALIBRATION_SEEDS:
        hw = device(cal)
        for name, p, seed, circ in circs:
            meta = dict(circuit=name, p_commute=p, circuit_seed=seed, calibration=cal,
                        n_qubits=N_QUBITS, n_2q=n_2q_gates(circ),
                        commuting_fraction=round(commuting_fraction(circ), 6))
            for m in METHODS:
                row = dict(meta)
                row.update(run_one(circ, hw, m))
                rows.append(row)
                done += 1
                if done % 40 == 0 or done == total:
                    print(f"[{done:4d}/{total}] cal{cal} {name} {m} swaps={row['swaps']}", flush=True)
    write_csv(args.out, rows)
    print(f"\nwrote {len(rows)} rows to {args.out}")
    print(f"routing time per run (untraced): {time_range([r['runtime_s'] for r in rows])}")
    print(f"total elapsed: {time.perf_counter() - t0:.0f} s")


if __name__ == "__main__":
    main()
