"""Analyse the enlarged matrix as docs/SABRE_COMPARISON_PLAN.md sections 10 and 11 fix it.

Reads results/expanded_matrix/config_*.csv and writes, in the same directory:
  comparisons.csv    every comparison, by sample, family and search outcome
  changes.csv        original against enlarged sample: interval widths and sign changes
  fallback_rates.csv CANDOR's fallback rate per family and width
  verification.csv   rows per configuration and how each was verified

"Original" is the 34 circuits of the Week 3 set, "enlarged" all 212. Stops if the original
circuits do not reproduce results/sabre_matrix/ after the K-32 correction, or if any row is
unverified. Differences are the left configuration minus the right one.

Usage: python scripts/analyse_expanded_matrix.py
"""

from __future__ import annotations

import os
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from correct_sabre_swaps import corrected  # noqa: E402
from scripts.analyse_sabre_matrix import _truthy, bootstrap_ci, load, paired, win_tie_loss  # noqa: E402
from scripts.week3_common import write_csv  # noqa: E402

DIR = "results/expanded_matrix"
PAIRS = [("qroute", x) for x in ("t", "t-bridge", "t-own", "b-decay", "b", "c", "a", "d")]
PAIRS += [("d", "c"), ("t", "b-decay")]
METRICS = [("added_ops", "lower"), ("depth", "lower"), ("esp", "higher")]
OUTCOMES = ("finished", "fallback", "all")


@lru_cache(1)
def matrix():
    return load(DIR)


def mean(values):
    return sum(values) / len(values)


def reproduction_check(data):
    """Original circuits against the frozen matrix. Returns the number of cells compared."""
    cells = 0
    for config, rows in load("results/sabre_matrix").items():
        for key, old in rows.items():
            old, new = corrected(old), data[config][key]
            for column in ("swaps", "depth", "esp", "layout", "fallback"):
                a, b = old[column], new[column]
                same = a == b if column in ("layout", "fallback") else float(a) == float(b)
                if not same:
                    raise SystemExit(f"NOT REPRODUCED: {config} {key} {column}: {a} -> {b}")
                cells += 1
    return cells


def select(data, sample, family, outcome):
    keys = []
    for key, r in data["qroute"].items():
        if _truthy(r, "trivial") or (sample == "original" and not _truthy(r, "original_set")):
            continue
        if family != "ALL" and r["family"] != family:
            continue
        if outcome != "all" and _truthy(r, "fallback") != (outcome == "fallback"):
            continue
        keys.append(key)
    return sorted(keys)


def analyse(task):
    data = matrix()
    left, right, metric, better, sample, family, outcome = task
    group = {k: r["group"] for k, r in data["qroute"].items()}
    diffs, skipped = paired(data, left, right, metric, select(data, sample, family, outcome))
    if not diffs:
        return None
    if skipped:
        raise SystemExit(f"{task}: {len(skipped)} pairs have no value")
    problems = [((group[k], k[1]), d) for k, d in diffs]
    wins, ties, losses = win_tie_loss(diffs, better)
    row = dict(left=data[left][diffs[0][0]]["method"] + (" on SABRE's layout" if left == "d" else ""),
               right=data[right][diffs[0][0]]["method"] + (" on SABRE's layout" if right == "d" else ""),
               metric=metric, better=better, sample=sample, family=family, search=outcome,
               pairs=len(diffs), circuits=len({k[0] for k, _ in diffs}),
               distinct_problems=len({g for (g, _), _ in problems}), wins=wins, ties=ties, losses=losses)
    for name, stat in (("median", None), ("mean", mean)):
        kw = {} if stat is None else {"statistic": stat}
        point, lo, hi = bootstrap_ci(diffs, **kw)
        _, glo, ghi = bootstrap_ci(problems, **kw)
        values = {f"{name}_diff": point, f"{name}_low": lo, f"{name}_high": hi,
                  f"{name}_low_by_problem": glo, f"{name}_high_by_problem": ghi}
        row.update({k: "" if v is None else round(v, 4) for k, v in values.items()})
    return row


def sign(x):
    return (x > 0) - (x < 0)


def verdict(low, high):
    return "below zero" if high < 0 else "above zero" if low > 0 else "includes zero"


def main() -> None:
    data = matrix()
    print(f"original circuits reproduced: {reproduction_check(data)} cells, 0 differences")

    checks = []
    for config, rows in data.items():
        rs = list(rows.values())
        state = [r for r in rs if r["unitary_check"] == "skipped" and r["state_check"] == "passed"]
        full = [r for r in rs if r["unitary_check"] == "passed"]
        checks.append(dict(configuration=config, method=rs[0]["method"], rows=len(rs),
                           errors=sum(bool(r["error"]) for r in rs), full_unitary_check=len(full),
                           random_state_check=len(state), not_verified=len(rs) - len(full) - len(state)))
    write_csv(f"{DIR}/verification.csv", checks)
    if any(c["errors"] or c["not_verified"] for c in checks):
        raise SystemExit(f"unverified rows: {checks}")

    rates = []
    counted = [r for r in data["qroute"].values()]
    for sample in ("original", "enlarged"):
        mine = [r for r in counted if sample == "enlarged" or _truthy(r, "original_set")]
        for family, width in sorted({(r["family"], r["n_qubits"]) for r in mine},
                                    key=lambda x: (x[0], int(x[1]))) + \
                [(f, "all") for f in ("qaoa", "qft", "random")] + [("ALL", "all")]:
            rs = [r for r in mine if family in ("ALL", r["family"]) and width in ("all", r["n_qubits"])]
            n = sum(_truthy(r, "fallback") for r in rs)
            rates.append(dict(sample=sample, family=family, n_qubits=width, rows=len(rs),
                              finished=len(rs) - n, greedy_fallback=n, fallback_rate=round(n / len(rs), 4)))
    write_csv(f"{DIR}/fallback_rates.csv", rates)

    tasks = [(l, r, m, b, s, f, o) for l, r in PAIRS for m, b in METRICS
             for f in ("ALL", "qaoa", "random", "qft") for o in OUTCOMES for s in ("original", "enlarged")]
    with ProcessPoolExecutor(8) as pool:
        rows = [r for r in pool.map(analyse, tasks, chunksize=4) if r]
    write_csv(f"{DIR}/comparisons.csv", rows)

    index = {tuple(r[k] for k in ("left", "right", "metric", "family", "search", "sample")): r for r in rows}
    changes = []
    for r in rows:
        old = index.get((r["left"], r["right"], r["metric"], r["family"], r["search"], "original"))
        if r["sample"] == "original" or old is None or "" in (old["median_low"], old["mean_low"]):
            continue
        for stat in ("median", "mean"):
            before, after = (x[f"{stat}_high"] - x[f"{stat}_low"] for x in (old, r))
            v = [verdict(x[f"{stat}_low"], x[f"{stat}_high"]) for x in (old, r)]
            changes.append({
                "left": r["left"], "right": r["right"], "metric": r["metric"], "family": r["family"],
                "search": r["search"], "statistic": stat, "circuits_before": old["circuits"],
                "circuits_after": r["circuits"], "before": old[f"{stat}_diff"], "after": r[f"{stat}_diff"],
                "width_before": round(before, 4), "width_after": round(after, 4),
                "narrower": after < before,
                "sign_flip": (flip := sign(old[f"{stat}_diff"]) * sign(r[f"{stat}_diff"]) < 0),
                "changed": flip or v[0] != v[1],
                "interval_before": v[0], "interval_after": v[1],
                "interval_after_by_problem": verdict(r[f"{stat}_low_by_problem"], r[f"{stat}_high_by_problem"]),
            })
    write_csv(f"{DIR}/changes.csv", changes)

    print(f"{len(rows)} comparisons, {len(changes)} before/after rows, "
          f"{sum(c['narrower'] for c in changes)} intervals narrower")
    for c in changes:
        if c["family"] == "ALL" and (c["sign_flip"] or c["interval_before"] != c["interval_after"]):
            print("CHANGE", {k: c[k] for k in ("left", "right", "metric", "search", "statistic", "before",
                                               "after", "sign_flip", "interval_before", "interval_after")})


if __name__ == "__main__":
    main()
