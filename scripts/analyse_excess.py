"""Where CANDOR's extra SWAPs come from on the 212-circuit sample.

Reads results/expanded_matrix/ and results/fallback_analysis/handover.csv (the fallback rows
re-run with the hand-over recorded). Routes nothing except plain greedy from the start on the
fallback rows, an existing method that takes milliseconds. Writes to results/fallback_analysis/:
  excess_by_class.csv     excess over SABRE and t|ket>, by search outcome, family and width
  handover_summary.csv    what the search had done at the hand-over, and what greedy added
  completion_by_size.csv  finished searches by number of two-qubit gates

Positive differences mean CANDOR used more SWAPs. Intervals: cluster bootstrap, the wider of
clustering by circuit and by distinct problem. Usage: python scripts/analyse_excess.py  (~30 s)
"""
from __future__ import annotations

import csv, os, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from candor.baselines import greedy_route  # noqa: E402
from candor.circuit import DependencyDAG, prepare_circuit  # noqa: E402
from candor.problem import RoutingProblem  # noqa: E402
from candor.verify import check_routing  # noqa: E402
from scripts.analyse_sabre_matrix import bootstrap_ci, load, win_tie_loss  # noqa: E402
from scripts.expanded_set import expanded_set  # noqa: E402
from scripts.week3_common import BETA, device, write_csv  # noqa: E402

OUT = "results/fallback_analysis"
BASELINES = (("SABRE (level 0, decay)", "b-decay"), ("t|ket> (SWAPs only)", "t"))


def mean(v):
    return sum(v) / len(v)


def interval(diffs, group, stat):
    """Point and the wider of the two intervals. `diffs` is [((circuit, cal), value)]."""
    kw = {} if stat is None else {"statistic": stat}
    point, lo, hi = bootstrap_ci(diffs, **kw)
    _, glo, ghi = bootstrap_ci([((group[k], k[1]), d) for k, d in diffs], **kw)
    if lo is None or glo is None:
        return point, lo, hi
    return (point, glo, ghi) if ghi - glo > hi - lo else (point, lo, hi)


def greedy_from_start(job):
    index, cal, layout = job
    circ = prepare_circuit(expanded_set()[index]["build"]())
    problem = RoutingProblem(device(cal), DependencyDAG(circ, commutative=True), beta=BETA)
    result = greedy_route(problem, layout)
    check_routing(problem, layout, result.ops)
    return sum(op[0] == "swap" for op in result.ops)


def main():
    data = load("results/expanded_matrix")
    candor = {k: r for k, r in data["qroute"].items() if r["trivial"] == "False"}
    group = {k: r["group"] for k, r in candor.items()}
    swaps = lambda config, k: int(data[config][k]["swaps"])
    fell = {k for k, r in candor.items() if r["fallback"] == "True"}

    rows = []
    for label, config in BASELINES:
        excess = {k: swaps("qroute", k) - swaps(config, k) for k in candor}
        total = sum(excess.values())
        cells = [("finished", "ALL", "all", [k for k in candor if k not in fell]), ("fallback", "ALL", "all", sorted(fell)),
                 ("all rows", "ALL", "all", list(candor))]
        for outcome in ("finished", "fallback"):
            mine = [k for k in candor if (k in fell) == (outcome == "fallback")]
            for fam in ("qaoa", "random", "qft"):
                cells.append((outcome, fam, "all", [k for k in mine if candor[k]["family"] == fam]))
                for w in sorted({int(candor[k]["n_qubits"]) for k in mine if candor[k]["family"] == fam}):
                    cells.append((outcome, fam, w, [k for k in mine if candor[k]["family"] == fam and int(candor[k]["n_qubits"]) == w]))
        for outcome, fam, width, keys in cells:
            if not keys:
                continue
            d = [(k, excess[k]) for k in sorted(keys)]
            med, mean_ = interval(d, group, None), interval(d, group, mean)
            wins, ties, losses = win_tie_loss(d, "lower")
            rows.append(dict(
                baseline=label, search=outcome, family=fam, n_qubits=width, pairs=len(d), circuits=len({k[0] for k in keys}),
                distinct_problems=len({group[k] for k in keys}), wins=wins, ties=ties, losses=losses,
                median_excess=med[0], median_low=med[1], median_high=med[2], mean_excess=round(mean_[0], 3),
                mean_low="" if mean_[1] is None else round(mean_[1], 3), mean_high="" if mean_[2] is None else round(mean_[2], 3),
                summed_excess=sum(x for _, x in d), share_of_total_excess=round(sum(x for _, x in d) / total, 4)))
    write_csv(f"{OUT}/excess_by_class.csv", rows)

    with open(f"{OUT}/handover.csv", newline="", encoding="utf-8") as f:
        hand = {(r["circuit"], int(r["calibration"])): r for r in csv.DictReader(f)}
    assert set(hand) == fell
    index = {e["name"]: i for i, e in enumerate(expanded_set())}
    keys = sorted(fell)
    with ProcessPoolExecutor(4) as pool:
        plain = dict(zip(keys, pool.map(greedy_from_start, [
            (index[k[0]], k[1], tuple(int(p) for p in hand[k]["layout"].split(","))) for k in keys], chunksize=8)))

    out = []
    cells = [("ALL", "all", keys)] + [(f, "all", [k for k in keys if candor[k]["family"] == f]) for f in ("qaoa", "random")]
    cells += [(f, w, [k for k in keys if candor[k]["family"] == f and int(candor[k]["n_qubits"]) == w])
              for f, w in sorted({(candor[k]["family"], int(candor[k]["n_qubits"])) for k in keys})]
    for fam, width, ks in cells:
        col = lambda c: [float(hand[k][c]) for k in ks]
        s = lambda c: sum(col(c))
        gates, sabre, tket = s("n_2q"), [swaps("b-decay", k) for k in ks], [swaps("t", k) for k in ks]
        # Share of each baseline's SWAPs that falls on greedy's gates, if they are spread evenly over the gates.
        fair = lambda base: sum(b * float(hand[k]["greedy_2q"]) / float(hand[k]["n_2q"]) for b, k in zip(base, ks))
        rec = dict(family=fam, n_qubits=width, rows=len(ks), nodes_expanded_each=int(max(col("expanded"))),
                   gates_2q=int(gates), search_gate_share=s("search_2q") / gates, furthest_open_gate_share=s("furthest_2q") / gates,
                   search_swaps_mean=mean(col("search_swaps")), furthest_open_swaps_mean=mean(col("furthest_swaps")),
                   greedy_swaps_mean=mean(col("greedy_swaps")), greedy_swap_share=s("greedy_swaps") / s("swaps"),
                   swaps_per_gate_search=s("search_swaps") / s("search_2q"), swaps_per_gate_greedy=s("greedy_swaps") / s("greedy_2q"),
                   swaps_per_gate_sabre=sum(sabre) / gates, swaps_per_gate_tket=sum(tket) / gates,
                   rows_where_search_had_a_full_route=sum(float(hand[k]["greedy_2q"]) == 0 for k in ks))
        for name, base in (("sabre", sabre), ("tket", tket)):
            excess = s("swaps") - sum(base)
            rec[f"excess_vs_{name}"] = int(excess)
            rec[f"excess_in_greedy_part_vs_{name}"] = s("greedy_swaps") - fair(base)
            rec[f"excess_in_search_part_vs_{name}"] = excess - rec[f"excess_in_greedy_part_vs_{name}"]
        d = [(k, int(candor[k]["swaps"]) - plain[k]) for k in ks]
        m = interval(d, group, mean)
        rec.update(greedy_from_start_swaps_mean=mean([plain[k] for k in ks]), candor_minus_greedy_from_start=m[0],
                   candor_minus_greedy_low=m[1], candor_minus_greedy_high=m[2],
                   candor_vs_greedy_from_start="/".join(map(str, win_tie_loss(d, "lower"))))
        out.append({k: round(v, 3) if isinstance(v, float) else v for k, v in rec.items()})
    write_csv(f"{OUT}/handover_summary.csv", out)

    sizes = []
    for lo, hi in ((1, 10), (11, 15), (16, 20), (21, 25), (26, 30), (31, 99)):
        ks = [k for k in candor if lo <= int(candor[k]["n_2q"]) <= hi]
        done = sum(k not in fell for k in ks)
        sizes.append(dict(two_qubit_gates=f"{lo}-{hi}" if hi < 99 else f"{lo}+", pairs=len(ks), finished=done,
                          finished_rate=round(done / len(ks), 4),
                          qaoa=f"{sum(k not in fell and candor[k]['family'] == 'qaoa' for k in ks)}/{sum(candor[k]['family'] == 'qaoa' for k in ks)}",
                          random=f"{sum(k not in fell and candor[k]['family'] == 'random' for k in ks)}/{sum(candor[k]['family'] == 'random' for k in ks)}"))
    write_csv(f"{OUT}/completion_by_size.csv", sizes)
    for r in rows + out + sizes:
        print(r)


if __name__ == "__main__":
    main()
