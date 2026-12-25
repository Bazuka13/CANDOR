"""Does the noise-weighted heuristic make more searches finish? (docs/C1_RESULT.md)

Compares results/c1/config_c1.csv with results/expanded_matrix/config_qroute.csv: same rows,
same placement, same budget, only the lower bound differs. Writes to results/c1/:
  completion.csv      finished searches, old and new, by family and width (the primary metric)
  matched_rows.csv    states expanded, SWAPs, cost, ESP and depth where both had the same outcome
  units.csv           what the new bound counts per SWAP, beside what a SWAP really costs
  newly_finished.csv  every row whose outcome changed, against SABRE and t|ket>
Usage: python scripts/analyse_c1.py
"""
from __future__ import annotations

import os, sys
from statistics import median
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.analyse_cost_function import completion, mean  # noqa: E402
from scripts.analyse_sabre_matrix import _truthy, bootstrap_ci, load, win_tie_loss  # noqa: E402
from scripts.week3_common import BETA, device, write_csv  # noqa: E402

COMPARED = (("expanded", "lower"), ("swaps", "lower"), ("noise_cost", "lower"), ("esp", "higher"), ("depth", "lower"))


def main():
    data = load("results/expanded_matrix")
    old, new = data["qroute"], load("results/c1")["c1"]
    assert set(old) == set(new) and len(new) == 424
    for k, r in new.items():
        assert not r["error"] and "passed" in (r["unitary_check"], r["state_check"]), k
        assert r["layout"] == old[k]["layout"], k

    table = completion(old, new, ("old", "new"))
    write_csv("results/c1/completion.csv", table)

    keys = [k for k, r in sorted(old.items()) if not _truthy(r, "trivial")]
    done = {k: (not _truthy(old[k], "fallback"), not _truthy(new[k], "fallback")) for k in keys}
    rows = []
    for name, wanted in (("both finished", (True, True)), ("both fell back", (False, False))):
        for family in ("ALL", "qaoa", "random", "qft"):
            ks = [k for k in keys if done[k] == wanted and family in ("ALL", old[k]["family"])]
            for metric, better in COMPARED if ks else ():
                d = [(k, float(new[k][metric]) - float(old[k][metric])) for k in ks]
                # The two searches add the same costs in a different order; ignore rounding.
                d = [(k, 0.0 if abs(x) < 1e-9 else x) for k, x in d]
                point, *first = bootstrap_ci(d, statistic=mean)
                _, *second = bootstrap_ci([((old[k]["group"], k[1]), x) for k, x in d], statistic=mean)
                lo, hi = max((first, second), key=lambda i: i[1] - i[0])
                wins, ties, losses = win_tie_loss(d, better)
                rows.append(dict(rows=name, family=family, metric=metric, pairs=len(ks), wins=wins, ties=ties, losses=losses,
                                 median_old=median([float(old[k][metric]) for k in ks]), median_new=median([float(new[k][metric]) for k in ks]),
                                 median_diff=round(median([x for _, x in d]), 6), mean_diff=round(point, 6), mean_low=round(lo, 6), mean_high=round(hi, 6)))
    write_csv("results/c1/matched_rows.csv", rows)

    units = []
    for cal in (0, 1):
        costs = sorted(1 + BETA * device(cal).err(u, v) for u, v in device(cal).edges)
        units.append(dict(calibration=cal, old_bound_per_swap=1.0, new_bound_per_swap=round(costs[0], 4),
                          median_swap_cost=round(median(costs), 4), mean_swap_cost=round(mean(costs), 4), largest_swap_cost=round(costs[-1], 4)))
    write_csv("results/c1/units.csv", units)

    changed = []
    for k in keys:
        if done[k][0] != done[k][1]:
            r, s, t, z = new[k], data["b-decay"][k], data["t"][k], old[k]
            changed.append(dict(circuit=k[0], calibration=k[1], family=r["family"], n_qubits=r["n_qubits"], n_2q=r["n_2q"],
                                change="newly finished" if done[k][1] else "no longer finished", expanded_new=r["expanded"],
                                swaps_old=z["swaps"], swaps_new=r["swaps"], swaps_sabre=s["swaps"], swaps_tket=t["swaps"],
                                esp_old=z["esp"], esp_new=r["esp"], esp_sabre=s["esp"], esp_tket=t["esp"]))
    write_csv("results/c1/newly_finished.csv", changed or [dict(circuit="none")])
    for r in table + rows + units + changed:
        print(r)
    fell = [k for k in keys if not done[k][0]]
    print("fallback rows whose route changed:", sum(old[k]["swaps"] != new[k]["swaps"] or old[k]["esp"] != new[k]["esp"] for k in fell), "of", len(fell))


if __name__ == "__main__":
    main()
