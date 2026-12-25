"""Does the A* search do the work, or would CANDOR's greedy router win anyway?

Takes every non-trivial pair behind the SABRE headline and routes it with the A* search
switched off: greedy completion from the starting layout, on the same commutation-aware
dependency graph, layout and noise cost. Nothing else differs from the A*-noise+comm rows in
results/sabre_matrix/config_qroute.csv, which are read, not re-run. SABRE counts are
corrected for K-32.

Writes results/fallback_analysis/greedy_alone.csv and greedy_alone_summary.csv.
Usage: python scripts/greedy_alone.py      (about 30 s)
"""
from __future__ import annotations

import os, sys
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from candor.baselines import greedy_finish  # noqa: E402
from candor.circuit import DependencyDAG, prepare_circuit  # noqa: E402
from candor.problem import RoutingProblem  # noqa: E402
from candor.verify import check_routing, check_unitary  # noqa: E402
from scripts.analyse_fallback import write  # noqa: E402
from scripts.correct_sabre_swaps import corrected  # noqa: E402
from scripts.analyse_sabre_matrix import (  # noqa: E402
    _truthy, bootstrap_ci, load, non_trivial_pairs, win_tie_loss)
from scripts.week3_common import BETA, benchmark_set, device  # noqa: E402


def one(job):
    name, cal, layout = job
    circ = prepare_circuit(next(e["build"] for e in benchmark_set() if e["name"] == name)())
    prob = RoutingProblem(device(int(cal)), DependencyDAG(circ, commutative=True), beta=BETA)
    l2p = tuple(int(x) for x in layout.split(","))
    root = prob.initial_node(l2p)
    ops = prob.trace_ops(root) + greedy_finish(prob, root)
    check_routing(prob, l2p, ops)
    status = check_unitary(circ, prob, ops)
    if not (status.checked and status.equivalent):
        raise RuntimeError(f"{name} cal{cal}: {status.reason}")
    return sum(o[0] == "swap" for o in ops)


def main():
    data = load("results/sabre_matrix")
    keys = non_trivial_pairs(data)
    with ProcessPoolExecutor(5) as ex:
        swaps = list(ex.map(one, [(k[0], k[1], data["qroute"][k]["layout"]) for k in keys]))
    rows = [{"circuit": k[0], "calibration": k[1],
             "astar_outcome": "greedy_fallback" if _truthy(data["qroute"][k], "fallback") else "completed",
             "greedy_alone_swaps": s, "candor_swaps": int(float(data["qroute"][k]["swaps"])),
             "sabre_l0_decay_swaps": int(float(corrected(data["b-decay"][k])["swaps"]))} for k, s in zip(keys, swaps)]
    write("greedy_alone.csv", rows)

    out = []
    for subset in ("completed", "greedy_fallback"):
        rs = [r for r in rows if r["astar_outcome"] == subset]
        for label, x, y in (("greedy alone minus SABRE-L0-decay", "greedy_alone_swaps", "sabre_l0_decay_swaps"),
                            ("CANDOR minus greedy alone", "candor_swaps", "greedy_alone_swaps")):
            d = [((r["circuit"], r["calibration"]), r[x] - r[y]) for r in rs]
            med, mlo, mhi = bootstrap_ci(d)
            mean, alo, ahi = bootstrap_ci(d, statistic=lambda v: sum(v) / len(v))
            w, t, l = win_tie_loss(d, "lower")
            out.append({"comparison": label, "rows": subset, "pairs": len(d),
                        "circuits": len({r["circuit"] for r in rs}), "wins": w, "ties": t, "losses": l,
                        "median_diff": med, "median_ci95_low": mlo, "median_ci95_high": mhi,
                        "mean_diff": round(mean, 4), "mean_ci95_low": round(alo, 4), "mean_ci95_high": round(ahi, 4)})
    write("greedy_alone_summary.csv", out)
    for r in out:
        print(r)


if __name__ == "__main__":
    main()
