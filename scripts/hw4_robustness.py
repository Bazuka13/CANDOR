"""How much does the result of hardware experiment 2 depend on one job, one coupler or a few circuits? Exploratory, written after the result was known: docs/HARDWARE_PREREG_V4.md asks for this
only if the result is larger than both predictions, which it is not. Reads files only. Writes robustness.json next to the pairs. CANDOR minus SABRE, Hellinger fidelity.

    python scripts/hw4_robustness.py                                  # the first run, SABRE at 5 trials
    python scripts/hw4_robustness.py results/hardware_v4/trials_20    # the repeat at 20 trials, same checks
"""
from __future__ import annotations

import csv, json, os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import numpy as np  # noqa: E402

from hw3_analyse import family_interval  # noqa: E402
from hw3_run import records  # noqa: E402
from hw4_run import DIR  # noqa: E402

BAD = 0.05


def needed(values, seconds_per_pair=28 / 12):
    """How many unselected circuits would show the predicted effect: the interval has to exclude 0. With the spread that was measured between the 12 circuits."""
    from hw3_power import power
    with open(f"{DIR}/summary.json", encoding="utf-8") as f:
        effect = abs(json.load(f)["arms"]["unselected"]["predicted"])
    spread, out = float(np.std(values, ddof=1)), {}
    for goal in (0.5, 0.8, 0.9):
        n = 2
        while power(effect, spread ** 2, n) < goal:
            n += 1
        out[f"power {goal:.0%}"] = dict(circuits=n, qpu_seconds=round(n * seconds_per_pair))
    return dict(predicted_effect=effect, spread_between_circuits=spread, qpu_seconds_per_pair=round(seconds_per_pair, 2), **out)


def main(directory=DIR):
    with open(f"{directory}/pairs.csv", newline="", encoding="utf-8") as f:
        pairs = [dict(p, measured_difference=float(p["measured_difference"]), shot_noise_se=float(p["shot_noise_se"])) for p in csv.DictReader(f)]
    used, worst = {}, {}
    for job in records(directory):
        for p in job["pubs"]:
            used.setdefault(p["circuit"], {})[p["router"]] = set(p["couplers"])
            worst.setdefault(p["circuit"], {})[p["router"]] = p["worst_coupler_error"]
    short = lambda rows: {k: v for k, v in family_interval(rows).items() if k in ("circuits", "mean", "low", "high")}
    main_ = [p for p in pairs if p["arm"] == "main"]
    ordered = sorted(main_, key=lambda p: -p["measured_difference"])
    bad = lambda p: max(worst[p["circuit"]].values()) > BAD
    same = lambda rows: sum(used[p["circuit"]]["candor"] == used[p["circuit"]]["sabre"] for p in rows)
    d = np.array([p["measured_difference"] for p in main_])
    out = dict(comparison="CANDOR minus SABRE from the same placement, Hellinger fidelity (HARDWARE, exploratory)", all=short(main_),
               by_job={j: short([p for p in main_ if p["job"] == j]) for j in "ABC"}, without_job={j: short([p for p in main_ if p["job"] != j]) for j in "ABC"},
               bad_coupler_limit=BAD, pairs_using_a_bad_coupler=sum(map(bad, main_)), without_bad_couplers=short([p for p in main_ if not bad(p)]),
               places={"job A": short([p for p in main_ if p["job"] == "A"]), "jobs B and C": short([p for p in main_ if p["job"] != "A"])},
               without_the_five_largest_gains=short(ordered[5:]), median=float(np.median(d)), pairs_on_the_same_couplers=same(main_))
    if any(p["arm"] == "unselected" for p in pairs):
        out.update(unselected_pairs_on_the_same_couplers=same([p for p in pairs if p["arm"] == "unselected"]),
               unselected_without_bad_couplers=short([p for p in pairs if p["arm"] == "unselected" and not bad(p)]), unselected_pairs_using_a_bad_coupler=sum(bad(p) for p in pairs if p["arm"] == "unselected"))
        out["unselected_circuits_needed"] = needed([p["measured_difference"] for p in pairs if p["arm"] == "unselected"])
    with open(f"{directory}/robustness.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
