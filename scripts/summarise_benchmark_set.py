"""Week 3 step 1 summary: every figure quoted about the benchmark set comes from here.

Reads results/week3/benchmark_set.csv, writes results/week3/benchmark_summary.csv.
Each row compares one method against Qiskit-Sabre (fair protocol, level 0) on one
SUBSET of circuit-calibration pairs. Subsets are explicit because the comparison
depends almost entirely on whether A* completed or fell back to greedy:

  completed   the A* cell finished within the node budget (an A* result)
  fallback    the A* cell hit the budget and was finished greedily (NOT an A* result)
  all         every non-trivial pair, whatever happened

Trivial circuits (no two-qubit gates) are excluded everywhere and counted.
The SWAP ratio method/SABRE is defined only where SABRE inserted at least one SWAP.
SIMULATION on SYNTHETIC calibrations.
"""

from __future__ import annotations

import csv
import io
import os
import statistics as st
import sys
from collections import defaultdict

# Rows written before the 24 December 2026 rename carry the old project name in the
# `method` column. The frozen results files are deliberately not rewritten, so every
# label read from one is mapped onto its current name (candor/pipeline.py, D-42).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from candor.pipeline import canonical_method_name  # noqa: E402

IN = "results/week3/benchmark_set.csv"
OUT = "results/week3/benchmark_summary.csv"
METHODS = ["A*-noise+comm", "A*-hop+comm", "A*-noise", "A*-hop", "Qiskit-Sabre-L1"]


def f(x):
    return None if x in ("", "None") else float(x)


def main() -> None:
    rows = list(csv.DictReader(io.open(IN, encoding="utf-8")))
    for r in rows:
        r["method"] = canonical_method_name(r["method"])
    by = defaultdict(dict)
    for r in rows:
        by[(r["circuit"], r["calibration"], r["family"])][r["method"]] = r
    trivial = sum(1 for d in by.values() if next(iter(d.values()))["n_2q"] == "0")

    out = []
    for m in METHODS:
        is_astar = m.startswith("A*")
        subsets = ["completed", "fallback", "all"] if is_astar else ["all"]
        for subset in subsets:
            for fam in ("all", "qaoa", "qft", "random"):
                for cal in ("pooled", "0", "1"):
                    sw = dict(win=0, tie=0, loss=0)
                    es = dict(win=0, tie=0, loss=0)
                    ratios, rts, n = [], [], 0
                    for (c, k_cal, k_fam), d in by.items():
                        mr, sr = d[m], d["Qiskit-Sabre"]
                        if mr["n_2q"] == "0":
                            continue
                        if fam != "all" and k_fam != fam:
                            continue
                        if cal != "pooled" and k_cal != cal:
                            continue
                        fb = mr["fallback"] == "True"
                        if subset == "completed" and fb or subset == "fallback" and not fb:
                            continue
                        n += 1
                        q, s = f(mr["swaps"]), f(sr["swaps"])
                        sw["win" if q < s else "loss" if q > s else "tie"] += 1
                        qe, se = f(mr["esp"]), f(sr["esp"])
                        es["win" if qe > se else "loss" if qe < se else "tie"] += 1
                        if s and s > 0:
                            ratios.append(q / s)
                        rts.append(f(mr["runtime_s"]))
                    if n == 0:
                        continue
                    out.append(dict(
                        method=m, subset=subset, family=fam, calibration=cal, pairs=n,
                        swaps_win=sw["win"], swaps_tie=sw["tie"], swaps_loss=sw["loss"],
                        esp_win=es["win"], esp_tie=es["tie"], esp_loss=es["loss"],
                        swap_ratio_n=len(ratios),
                        swap_ratio_median=round(st.median(ratios), 4) if ratios else "",
                        swap_ratio_min=round(min(ratios), 4) if ratios else "",
                        swap_ratio_max=round(max(ratios), 4) if ratios else "",
                        runtime_min_s=round(min(rts), 4), runtime_max_s=round(max(rts), 4),
                    ))

    # Completion of the headline A* cell by two-qubit gate count.
    bins = [("1-10", 1, 10), ("11-20", 11, 20), ("21-30", 21, 30), ("31+", 31, 10**9)]
    for label, lo, hi in bins:
        tot = comp = 0
        for d in by.values():
            r = d["A*-noise+comm"]
            k = int(r["n_2q"])
            if lo <= k <= hi:
                tot += 1
                comp += r["fallback"] == "False"
        out.append(dict(method="A*-noise+comm", subset=f"completion_2q_{label}",
                        family="all", calibration="pooled", pairs=tot,
                        astar_completed=comp, astar_fallback=tot - comp))

    # Does the noise term change HOW MANY SWAPs, or only WHICH? Pairs where both
    # commutation-aware cells completed, so the comparison is A* against A*.
    same = diff = 0
    for d in by.values():
        a_, b_ = d["A*-hop+comm"], d["A*-noise+comm"]
        if a_["n_2q"] == "0" or a_["fallback"] == "True" or b_["fallback"] == "True":
            continue
        if a_["swaps"] == b_["swaps"]:
            same += 1
        else:
            diff += 1
    out.append(dict(method="A*-noise+comm vs A*-hop+comm", subset="both_completed_swap_count",
                    family="all", calibration="pooled", pairs=same + diff,
                    swaps_same=same, swaps_differ=diff))

    sab = [f(r["runtime_s"]) for r in rows if r["method"] == "Qiskit-Sabre"]
    out.append(dict(method="Qiskit-Sabre", subset="runtime_only", family="all",
                    calibration="pooled", pairs=len(sab),
                    runtime_min_s=round(min(sab), 4), runtime_max_s=round(max(sab), 4)))
    out.append(dict(method="-", subset=f"trivial_pairs_excluded={trivial}", family="all",
                    calibration="pooled", pairs=trivial))

    cols = []
    for r in out:
        for k in r:
            if k not in cols:
                cols.append(k)
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    print(f"wrote {len(out)} rows to {OUT}")


if __name__ == "__main__":
    main()
