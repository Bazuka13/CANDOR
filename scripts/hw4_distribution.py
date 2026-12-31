"""How broad is the routing gain on hardware, and do the saved gates explain it? Asked by the owner on 31 December 2026, after both runs were known, so it is exploratory. HARDWARE.

For the run with SABRE at 5 trials and the one at 20, never pooled. CANDOR minus SABRE, Hellinger fidelity, 54 circuits.

1. Wins, ties and losses; the median with an interval from order statistics (exact, no assumption about the shape); the mean without the five largest gains AND the five largest losses.
   Leaving out only the gains, as hw4_robustness.py does, moves any mean down, also that of a broad effect.
2. The regression of the plan, section 6, over all pairs and over parts of them, with the scatter around the line and the chance to see the slope that the model predicts.
3. The figure with every circuit.

Reads files only. Writes results/hardware_v4/trials_20/distribution.json and distribution.png.
"""
from __future__ import annotations

import csv, json, os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

from hw4_analyse import line  # noqa: E402

RUNS = {"5": "results/hardware_v4", "20": "results/hardware_v4/trials_20"}
OUT, CUT = "results/hardware_v4/trials_20/distribution", 5
NUMBERS = ("measured_difference", "low", "high", "gates_candor", "gates_sabre", "predicted_hellinger_difference")


def pairs(directory):
    with open(f"{directory}/pairs.csv", encoding="utf-8") as f:
        return [dict(r, **{k: float(r[k]) for k in NUMBERS}) for r in csv.DictReader(f) if r["arm"] == "main"]


def median_interval(values, level=0.95):
    """The narrowest pair of order statistics, symmetric in rank, that covers the median with at least `level`."""
    d, n = np.sort(values), len(values)
    k = max(j for j in range(1, n // 2 + 1) if 1 - 2 * stats.binom.cdf(j - 1, n, 0.5) >= level)
    return dict(median=float(np.median(d)), low=float(d[k - 1]), high=float(d[n - k]), coverage=float(1 - 2 * stats.binom.cdf(k - 1, n, 0.5)))


def spread(rows):
    d = np.sort([r["measured_difference"] for r in rows])
    wins, losses = int((d > 0).sum()), int((d < 0).sum())
    out = dict(circuits=len(d), wins=wins, ties=len(d) - wins - losses, losses=losses, wins_beyond_shot_noise=sum(r["low"] > 0 for r in rows), losses_beyond_shot_noise=sum(r["high"] < 0 for r in rows), **median_interval(d), mean=float(d.mean()), standard_deviation=float(d.std(ddof=1)))
    if len(d) > 4 * CUT:
        out.update(sign_test_p=float(stats.binomtest(wins, wins + losses).pvalue), mean_without_largest_gains_and_losses=float(d[CUT:-CUT].mean()), left_out_at_each_end=CUT)
    return out


def gates(rows):
    x, y = np.array([r["gates_candor"] - r["gates_sabre"] for r in rows]), np.array([r["measured_difference"] for r in rows])
    fit, model = line(rows, "measured_difference"), line(rows, "predicted_hellinger_difference")
    scatter = float((y - fit["at_equal_gates"] - fit["per_gate"] * x).std(ddof=2))
    error, free = scatter / (x.std(ddof=1) * (len(x) - 1) ** 0.5), len(x) - 2
    t, shift = stats.t.ppf(0.975, free), model["per_gate"] / error
    return dict(pairs=len(rows), mean_gate_difference=float(x.mean()), standard_deviation_of_gate_difference=float(x.std(ddof=1)), pairs_with_equal_gate_count=int((x == 0).sum()), scatter_around_the_line=scatter, predicted_per_gate=model["per_gate"],
                chance_to_see_the_predicted_slope=float(stats.nct.cdf(-t, free, shift) + stats.nct.sf(t, free, shift)), **{k: fit[k] for k in ("per_gate", "per_gate_low", "per_gate_high", "at_equal_gates", "at_equal_gates_low", "at_equal_gates_high")})


def draw(runs):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    figure, axes = plt.subplots(1, 2, figsize=(9, 3.9), sharey=True, facecolor="#ffffff")
    for ax, (trials, rows) in zip(axes, runs.items()):
        rows = sorted(rows, key=lambda r: r["measured_difference"])
        ax.axhline(0, color="#52514e", lw=1)
        for place, jobs, colour, marker in (("Job A", "A", "#eb6834", "D"), ("Jobs B and C, another place", "BC", "#2a78d6", "o")):
            at = [i for i, r in enumerate(rows, 1) if r["job"] in jobs]
            y = [rows[i - 1]["measured_difference"] for i in at]
            ax.vlines(at, [rows[i - 1]["low"] for i in at], [rows[i - 1]["high"] for i in at], color=colour, lw=1, alpha=0.45)
            ax.plot(at, y, marker, color=colour, ms=5, mec="#ffffff", mew=0.6, ls="none", label=place)
        wins = sum(r["measured_difference"] > 0 for r in rows)
        ax.set_title(f"SABRE with {trials} trials: CANDOR higher on {wins} of {len(rows)}", fontsize=10, color="#0b0b0b", loc="left")
        ax.set_xlabel("Circuits, sorted by the difference", fontsize=9, color="#52514e")
        ax.grid(axis="y", color="#e6e5e1", lw=0.6)
        ax.set_axisbelow(True)
        ax.tick_params(colors="#52514e", labelsize=8, length=0)
        for side in ax.spines.values():
            side.set_visible(False)
    axes[0].set_ylabel("CANDOR minus SABRE,\nHellinger fidelity (hardware)", fontsize=9, color="#52514e")
    axes[0].legend(frameon=False, fontsize=8, loc="upper left")
    figure.tight_layout()
    figure.savefig(f"{OUT}.png", dpi=170, metadata={"Software": None})


def main():
    runs = {t: pairs(d) for t, d in RUNS.items()}
    with open(f"{RUNS['20']}/jobs.jsonl", encoding="utf-8") as f:
        same = {p["circuit"]: p["same_circuit_as_with_5_trials"] for row in f for p in json.loads(row)["pubs"] if p["router"] == "sabre"}
    out = dict(source="HARDWARE", exploratory=True, comparison="CANDOR minus SABRE from the same placement, Hellinger fidelity", trials={})
    for t, rows in runs.items():
        parts = {"all": rows, "job A": [r for r in rows if r["job"] == "A"], "jobs B and C": [r for r in rows if r["job"] != "A"], "changed": [r for r in rows if not same[r["circuit"]]], "unchanged": [r for r in rows if same[r["circuit"]]]}
        out["trials"][t] = dict(distribution={k: spread(v) for k, v in parts.items() if "changed" not in k} | {f"job {j}": spread([r for r in rows if r["job"] == j]) for j in "BC"}, gates={k: gates(v) for k, v in parts.items()})
    sign = {t: {r["circuit"]: r["measured_difference"] > 0 for r in rows} for t, rows in runs.items()}
    out["same_sign_in_both_runs"] = sum(sign["5"][c] == sign["20"][c] for c in sign["5"])
    out["higher_in_both_runs"], out["lower_in_both_runs"] = (sum(sign["5"][c] == sign["20"][c] == v for c in sign["5"]) for v in (True, False))
    with open(f"{OUT}.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    draw(runs)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
