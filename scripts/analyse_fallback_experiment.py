"""Analyse the fallback experiment as docs/FALLBACK_EXPERIMENT.md sections 5 and 6 fix it.

Reads results/fallback_experiment/config_*.csv and timing.csv, and the SABRE, t|ket> and current
CANDOR rows of results/expanded_matrix/. Writes to results/fallback_experiment/:
  comparisons.csv   every configuration against SABRE, t|ket> and the current router, by row class,
                    family, width and calibration sample. Negative means fewer SWAPs.
  summary.csv       one row per configuration, with the pre-registered criteria applied

Row classes are fixed by the CURRENT search, so every configuration is judged on the same rows:
"finished" is the guard (252 pairs) and "fallback" the rows it did not finish (166).

Routing time is the median of the passes in timing.csv for each circuit and configuration. One
pass was planned. Its largest value was a stall of the machine that decided a criterion, so two
more were run (docs/FALLBACK_EXPERIMENT.md section 8.1). The first pass is reported as well.
Usage: python scripts/analyse_fallback_experiment.py [--workers 6] [--reuse-comparisons]
"""
from __future__ import annotations

import argparse, csv, os, sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from statistics import median
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from candor.astar import HANDOVER_POLICIES  # noqa: E402
from scripts.analyse_excess import interval, mean  # noqa: E402
from scripts.analyse_sabre_matrix import _truthy, load, win_tie_loss  # noqa: E402
from scripts.week3_common import write_csv  # noqa: E402

OUT = "results/fallback_experiment"
CURRENT = "hop_lowest-h"
CONFIGURATIONS = [f"{s}_{p}" for s in ("hop", "remaining") for p in HANDOVER_POLICIES]
REFERENCES = {"SABRE": "b-decay", "t|ket>": "t", "current router": CURRENT}
MIN_GAIN, MIN_EXTRA_GAIN, MAX_TIME, SAME = 1.0, 0.25, 1.5, 0.05      # section 6


@lru_cache(maxsize=1)
def tables():
    old, new = load("results/expanded_matrix"), load(OUT)
    return {**{c: new[c] for c in CONFIGURATIONS}, "b-decay": old["b-decay"], "t": old["t"], "published": old["qroute"]}


def cells(rows):
    """(row class, family, width, calibration) -> keys, for the tables of the report."""
    fell = lambda k: _truthy(rows[k], "fallback")
    keys = sorted(k for k, r in rows.items() if not _truthy(r, "trivial"))
    out = {}
    for name, test in (("all", lambda k: True), ("finished", lambda k: not fell(k)), ("fallback", fell)):
        mine = [k for k in keys if test(k)]
        out[name, "ALL", "all", "both"] = mine
        for cal in (0, 1):
            out[name, "ALL", "all", cal] = [k for k in mine if k[1] == cal]
        for family in ("qaoa", "random", "qft"):
            out[name, family, "all", "both"] = [k for k in mine if rows[k]["family"] == family]
        for family, width in sorted({(rows[k]["family"], int(rows[k]["n_qubits"])) for k in mine}):
            out[name, family, width, "both"] = [k for k in mine if (rows[k]["family"], int(rows[k]["n_qubits"])) == (family, width)]
    return {c: ks for c, ks in out.items() if ks}


def compare(job):
    config, reference, cell = job
    data = tables()
    keys = cells(data[CURRENT])[cell]
    group = {k: data[CURRENT][k]["group"] for k in keys}
    mine, other = data[config], data[REFERENCES[reference]]
    row = dict(configuration=config, reference=reference, rows=cell[0], family=cell[1], n_qubits=cell[2], calibration=cell[3], pairs=len(keys))
    for metric, better in (("swaps", "lower"), ("esp", "higher")):
        d = [(k, float(mine[k][metric]) - float(other[k][metric])) for k in keys]
        row.update({f"{metric}_{n}": v for n, v in zip(("wins", "ties", "losses"), win_tie_loss(d, better))})
        for label, stat in (("mean", mean), ("median", None)):
            if metric == "esp" and label == "median":
                continue
            values = interval(d, group, stat)
            row.update({f"{metric}_{label}{s}": "" if v is None else round(v, 4) for s, v in zip(("", "_low", "_high"), values)})
    return row


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--reuse-comparisons", action="store_true", help="read comparisons.csv instead of recomputing the intervals")
    args = ap.parse_args()
    data = tables()
    assert len({frozenset(rows) for rows in data.values()}) == 1 and len(data[CURRENT]) == 424
    for config in CONFIGURATIONS:
        for k, r in data[config].items():
            assert r["layout"] == data["published"][k]["layout"], (config, k)
            assert r["physical_check"] == "passed" and "passed" in (r["unitary_transpiled_check"], r["state_check"]), (config, k)
    for k, r in data["published"].items():
        for column in ("swaps", "noise_cost", "esp", "expanded", "fallback"):
            assert data[CURRENT][k][column] == r[column], (k, column)
    print("424 rows each, all verified, same placement; the current router reproduces its published rows exactly")

    places = list(cells(data[CURRENT]))
    jobs = [(c, ref, cell) for c in CONFIGURATIONS for ref in REFERENCES for cell in places if (c, ref) != (CURRENT, "current router")]
    if args.reuse_comparisons:
        number = lambda v: float(v) if v.replace(".", "", 1).lstrip("-").isdigit() else v
        with open(f"{OUT}/comparisons.csv", newline="", encoding="utf-8") as f:
            rows = [{k: number(v) for k, v in r.items()} for r in csv.DictReader(f)]
    else:
        with ProcessPoolExecutor(args.workers) as pool:
            rows = list(pool.map(compare, jobs, chunksize=8))
        write_csv(f"{OUT}/comparisons.csv", rows)
    found = {(r["configuration"], r["reference"], r["rows"], r["family"], r["n_qubits"], r["calibration"]): r for r in rows}

    with open(f"{OUT}/timing.csv", newline="", encoding="utf-8") as f:
        timing = list(csv.DictReader(f))
    timed = {}
    for r in timing:
        timed.setdefault((f"{r['heuristic']}_{r['handover']}", r["circuit"]), {})[r["pass"]] = float(r["runtime_s"])
    seconds = lambda c: sum(median(passes.values()) for (config, _), passes in timed.items() if config == c)
    first = lambda c: sum(passes["1"] for (config, _), passes in timed.items() if config == c)

    keys = cells(data[CURRENT])["all", "ALL", "all", "both"]
    guard = cells(data[CURRENT])["finished", "ALL", "all", "both"]
    summary = []
    for config in CONFIGURATIONS:
        table = data[config]
        still = [k for k in keys if _truthy(table[k], "fallback")]
        total = lambda column: sum(float(table[k][column]) for k in still)
        row = dict(configuration=config, finished=len(keys) - len(still), mean_swaps=round(mean([float(table[k]["swaps"]) for k in keys]), 4))
        for ref, name in (("SABRE", "sabre"), ("t|ket>", "tket")):
            for where, label in (("all", "all"), ("fallback", "fallback"), ("finished", "finished")):
                r = found[config, ref, where, "ALL", "all", "both"]
                row.update({f"{label}_vs_{name}": r["swaps_mean"], f"{label}_vs_{name}_low": r["swaps_mean_low"], f"{label}_vs_{name}_high": r["swaps_mean_high"]})
        row.update(handover_gate_share=round(total("search_2q") / total("n_2q"), 4), greedy_swaps_per_gate=round(total("greedy_swaps") / total("greedy_2q"), 4) if total("greedy_2q") else "",
                   greedy_swap_share=round(total("greedy_swaps") / total("swaps"), 4), routing_time_ratio=round(seconds(config) / seconds(CURRENT), 4),
                   first_pass_time_ratio=round(first(config) / first(CURRENT), 4),
                   guard_no_longer_finished=sum(_truthy(table[k], "fallback") for k in guard),
                   guard_mean_swap_change=round(mean([float(table[k]["swaps"]) - float(data[CURRENT][k]["swaps"]) for k in guard]), 4))
        if config != CURRENT:
            c = found[config, "current router", "all", "ALL", "all", "both"]
            gain = -c["swaps_mean"] >= MIN_GAIN and c["swaps_mean_high"] < 0
            time_ok, guard_ok = row["routing_time_ratio"] <= MAX_TIME, not row["guard_no_longer_finished"] and row["guard_mean_swap_change"] <= 0
            row.update(change=c["swaps_mean"], change_low=c["swaps_mean_low"], change_high=c["swaps_mean_high"],
                       gain_ok=gain, time_ok=time_ok, guard_ok=guard_ok, worth_keeping=gain and time_ok and guard_ok)
        summary.append(row)
    by = {r["configuration"]: r for r in summary}

    policies = [f"hop_{p}" for p in HANDOVER_POLICIES]
    lowest = min(by[c]["mean_swaps"] for c in policies)
    best = min((c for c in policies if by[c]["mean_swaps"] <= lowest + SAME), key=lambda c: by[c]["routing_time_ratio"])
    combined = "remaining_" + best.split("_", 1)[1]
    a, b = data[best], data[combined]
    d = [(k, float(b[k]["swaps"]) - float(a[k]["swaps"])) for k in keys]
    extra = interval(d, {k: a[k]["group"] for k in keys}, mean)
    extra_time = by[combined]["routing_time_ratio"] / by[best]["routing_time_ratio"]
    add_b = -extra[0] >= MIN_EXTRA_GAIN and extra[2] < 0 and extra_time <= MAX_TIME and by[combined]["guard_ok"]
    for r in summary:
        r["role"] = {CURRENT: "current", best: "best policy", combined: "best policy with bound B"}.get(r["configuration"], "")
    write_csv(f"{OUT}/summary.csv", summary)
    write_csv(f"{OUT}/adding_b.csv", [dict(best_policy=best, combined=combined, extra_change=round(extra[0], 4), low=round(extra[1], 4), high=round(extra[2], 4),
                                          extra_time_ratio=round(extra_time, 4), finished_best=by[best]["finished"], finished_combined=by[combined]["finished"], add_b=add_b)])

    for r in summary:
        print(r)
    print(f"best policy {best}; adding B changes the mean by {extra[0]:+.3f} [{extra[1]:+.3f}, {extra[2]:+.3f}], time x{extra_time:.2f} -> add B: {add_b}")
    recommended = combined if add_b else best
    if best == CURRENT or not by[recommended]["worth_keeping"]:
        print("PRE-REGISTERED OUTCOME: no intervention is worth keeping")
    else:
        print("PRE-REGISTERED OUTCOME: keep", recommended)
        for ref in ("SABRE", "t|ket>"):
            r = found[recommended, ref, "all", "ALL", "all", "both"]
            verdict = "fewer SWAPs on average" if r["swaps_mean_high"] < 0 else "narrowed, not closed" if r["swaps_mean_low"] > 0 else "gap closed: no detectable difference"
            print(f"  against {ref}: {r['swaps_mean']:+.3f} [{r['swaps_mean_low']:+.3f}, {r['swaps_mean_high']:+.3f}] -> {verdict}")


if __name__ == "__main__":
    main()
