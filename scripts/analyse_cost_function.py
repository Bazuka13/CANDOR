"""Analyse the cost-function experiment as docs/COST_FUNCTION_EXPERIMENT.md sections 5 and 6 fix it.

Reads results/cost_function/config_beta0.csv and results/expanded_matrix/config_{qroute,t}.csv.
Writes comparisons.csv and completion.csv there. Differences are the left side minus the right.
Usage: python scripts/analyse_cost_function.py
"""
from __future__ import annotations

import os, sys
from concurrent.futures import ProcessPoolExecutor
from statistics import median
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.analyse_sabre_matrix import _truthy, bootstrap_ci, load, win_tie_loss  # noqa: E402
from scripts.week3_common import write_csv  # noqa: E402

METRICS = (("esp", "higher"), ("swaps", "lower"), ("depth", "lower"))
FAMILIES = ("qaoa", "random", "qft", "ALL")


def mean(v):
    return sum(v) / len(v)


def tables():
    old = load("results/expanded_matrix")
    return {"beta10": old["qroute"], "beta0": load("results/cost_function")["beta0"], "t": old["t"]}


def classes(data, left, right):
    """{class name: test on a row key}. t|ket> has no search, so those rows split by CANDOR's outcome."""
    done = lambda config, k: not _truthy(data[config][k], "fallback")
    if right == "t":
        return {"finished": lambda k: done(left, k), "fallback": lambda k: not done(left, k), "all": lambda k: True}
    return {"both finished": lambda k: done(left, k) and done(right, k),
            "both fell back": lambda k: not done(left, k) and not done(right, k),
            "only beta 10 finished": lambda k: done(left, k) and not done(right, k),
            "only beta 0 finished": lambda k: not done(left, k) and done(right, k), "all": lambda k: True}


def completion(old, new, names):
    """Finished searches of two configurations on the same rows, with paired intervals on the change."""
    keys = [k for k, r in sorted(old.items()) if not _truthy(r, "trivial")]
    cells = [("ALL", "all")] + [(f, "all") for f in ("qaoa", "random", "qft")]
    cells += sorted({(old[k]["family"], int(old[k]["n_qubits"])) for k in keys})
    rows = []
    for family, width in cells:
        ks = [k for k in keys if family in ("ALL", old[k]["family"]) and width in ("all", int(old[k]["n_qubits"]))]
        a, b = ({k: not _truthy(t[k], "fallback") for k in ks} for t in (old, new))
        d = [(k, int(b[k]) - int(a[k])) for k in ks]
        point, *first = bootstrap_ci(d, statistic=mean)
        _, *second = bootstrap_ci([((old[k]["group"], k[1]), x) for k, x in d], statistic=mean)
        lo, hi = max((first, second), key=lambda i: -1 if i[0] is None else i[1] - i[0])
        both = [k for k in ks if a[k] and b[k]]
        rows.append({"family": family, "n_qubits": width, "pairs": len(ks), f"finished_{names[0]}": sum(a.values()),
                     f"finished_{names[1]}": sum(b.values()), "newly_finished": sum(x > 0 for _, x in d),
                     "no_longer_finished": sum(x < 0 for _, x in d), "change": round(point, 4),
                     "change_low": "" if lo is None else round(lo, 4), "change_high": "" if hi is None else round(hi, 4),
                     "both_finished": len(both),
                     **{f"median_expanded_{n}": median([int(t[k]["expanded"]) for k in both]) for n, t in zip(names, (old, new))},
                     "median_expanded_ratio": round(median([int(new[k]["expanded"]) / max(int(old[k]["expanded"]), 1)
                                                         for k in both if int(old[k]["expanded"])] or [0]), 4)})
    return rows


def analyse(job):
    left, right, sample, family, name = job
    data = tables()
    test = classes(data, left, right)[name]
    keys = [k for k, r in sorted(data["beta10"].items()) if not _truthy(r, "trivial") and family in ("ALL", r["family"])
            and (sample == "all circuits" or not _truthy(r, "original_set")) and test(k)]
    if not keys:
        return []
    group, out = {k: data["beta10"][k]["group"] for k in keys}, []
    for metric, better in METRICS:
        d = [(k, float(data[left][k][metric]) - float(data[right][k][metric])) for k in keys]
        problems = [((group[k], k[1]), x) for k, x in d]
        wins, ties, losses = win_tie_loss(d, better)
        row = dict(left=left, right=right, sample=sample, family=family, rows=name, metric=metric, better=better,
                   pairs=len(d), circuits=len({k[0] for k in keys}), distinct_problems=len(set(group.values())),
                   wins=wins, ties=ties, losses=losses,
                   left_median=round(median([float(data[left][k][metric]) for k in keys]), 6),
                   right_median=round(median([float(data[right][k][metric]) for k in keys]), 6))
        for label, stat in (("median", None), ("mean", mean)):
            kw = {} if stat is None else {"statistic": stat}
            point, lo, hi = bootstrap_ci(d, **kw)
            _, glo, ghi = bootstrap_ci(problems, **kw)
            row.update({k: "" if v is None else round(v, 6) for k, v in {
                f"{label}_diff": point, f"{label}_low": lo, f"{label}_high": hi,
                f"{label}_low_by_problem": glo, f"{label}_high_by_problem": ghi}.items()})
        out.append(row)
    return out


def main():
    data = tables()
    assert len({frozenset(rows) for rows in data.values()}) == 1 and len(data["beta0"]) == 424
    for config, rows in data.items():
        for k, r in rows.items():
            assert not r["error"], (config, k)
            assert "passed" in (r["unitary_check"], r["state_check"]), (config, k)
            assert r["layout"] == data["beta10"][k]["layout"], (config, k)
    print("424 rows each, no errors, all verified, same placement in all three")

    done = completion(data["beta10"], data["beta0"], ("beta10", "beta0"))
    write_csv("results/cost_function/completion.csv", done)
    for r in done:
        print(r)

    jobs = [(l, r, s, f, c) for l, r in (("beta10", "beta0"), ("beta10", "t"), ("beta0", "t"))
            for s in ("all circuits", "circuits new to beta 0") for f in FAMILIES for c in classes(data, l, r)]
    with ProcessPoolExecutor(6) as pool:
        rows = [r for part in pool.map(analyse, jobs, chunksize=4) for r in part]
    write_csv("results/cost_function/comparisons.csv", rows)
    for r in rows:
        if r["sample"] == "all circuits" or (r["family"] == "qaoa" and r["rows"] == "both finished"):
            print(f"{r['left']:6s} - {r['right']:5s} {r['sample'][:8]:8s} {r['family']:6s} {r['rows']:21s} {r['metric']:9s} n={r['pairs']:3d}/{r['distinct_problems']:3d} "
                  f"W/T/L {r['wins']}/{r['ties']}/{r['losses']}  median {r['median_diff']} [{r['median_low']}, {r['median_high']}] [{r['median_low_by_problem']}, {r['median_high_by_problem']}]"
                  f"  mean {r['mean_diff']} [{r['mean_low']}, {r['mean_high']}] [{r['mean_low_by_problem']}, {r['mean_high_by_problem']}]")

    p = next(r for r in rows if (r["left"], r["right"], r["sample"], r["family"], r["rows"], r["metric"]) ==
             ("beta10", "beta0", "all circuits", "qaoa", "both finished", "esp"))
    lows, highs = (p["median_low"], p["median_low_by_problem"]), (p["median_high"], p["median_high_by_problem"])
    outcome = ("THE NOISE-WEIGHTED COST HELPS" if min(lows) > 0 else "IT HURTS" if max(highs) < 0 else "NO DETECTABLE BENEFIT")
    print("PRE-REGISTERED OUTCOME:", outcome)


if __name__ == "__main__":
    main()
