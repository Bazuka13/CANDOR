"""Three jobs in one sitting, or one job on each of three days? (docs/HARDWARE_PREREG_V3.md, section 22). SIMULATION, nothing is sent.

Model: measured difference of a circuit = predicted difference x share + noise. The share is what a calibration day keeps of the prediction. It is
drawn from the days on record (section 14), once for a sitting and once per job for three days. The noise is shot noise and the scatter between jobs, which pairing leaves.
Writes results/hardware_v3/schedule.json.  Usage: python scripts/hw3_schedule.py
"""
from __future__ import annotations

import json, os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

from hw3_circuits import DEVICE, MIN_GAIN, PER_JOB  # noqa: E402
from hw3_power import DIR, SEED, circuits, stored, tested  # noqa: E402
from scripts.decomposed_rzz import read  # noqa: E402

RUNS, PATH = 20_000, f"{DIR}/schedule.json"


def daily(rows):
    """Per calibration day: the share of the planned gain left with the next calibration, and how many of the 59 test-set circuits qualify."""
    days, names = stored()[1][DEVICE], {c for c, _ in circuits()[:tested()]}
    by = {(int(r["day"]), r["circuit"], r["arm"]): r for r in rows if r["device"] == DEVICE and r["circuit"] in names}
    gain = lambda d, c, column: float(by[d, c, "scored"][column]) - float(by[d, c, "greedy"][column])
    shares, qualify = {}, {}
    for d, day in enumerate(days):
        chosen = [c for e, c, a in by if e == d and a == "scored" and gain(d, c, "predicted_esp") >= MIN_GAIN]
        if len({c for e, c, _ in by if e == d}) != 59:
            raise SystemExit(f"day {d} does not hold the 59 circuits")
        qualify[day["calibration"][:10]] = len(chosen)
        if d + 1 < len(days) and chosen and days[d + 1]["coupler_errors"] != day["coupler_errors"]:
            shares[day["calibration"][:10]] = sum(gain(d, c, "esp_next_day") for c in chosen) / sum(gain(d, c, "predicted_esp") for c in chosen)
    return shares, qualify


def simulate(effects, noise, shares, draws, rng):
    """`draws` independent calibrations for 54 circuits. Returns the mean and whether the 95% t-interval lies above 0, for every run."""
    n = 3 * PER_JOB["qaoa"]
    share = np.repeat(rng.choice(shares, (RUNS, draws)), n // draws, axis=1)
    x = rng.choice(effects, (RUNS, n)) * share + rng.normal(0, noise, (RUNS, n))
    mean = x.mean(1)
    return mean, mean - stats.t.ppf(0.975, n - 1) * x.std(1, ddof=1) / np.sqrt(n) > 0


def main():
    rows = read(f"{DIR}/power_circuits.csv")
    shares, qualify = daily(rows)
    with open(f"{DIR}/power.json", encoding="utf-8") as f:
        scatter = json.load(f)["job_to_job_sd"]["hellinger"]
    last = max(int(r["day"]) for r in rows if r["device"] == DEVICE)
    today = {(r["circuit"], r["arm"]): r for r in rows if r["device"] == DEVICE and int(r["day"]) == last}
    chosen = [c for c, a in today if a == "scored" and float(today[c, a]["predicted_esp"]) - float(today[c, "greedy"]["predicted_esp"]) >= MIN_GAIN]
    effects = np.array([float(today[c, "scored"]["hellinger"]) - float(today[c, "greedy"]["hellinger"]) for c in chosen])
    shot = np.mean([float(today[c, a]["hellinger_se"]) ** 2 for c in chosen for a in ("scored", "greedy")]) * 2
    candidates = len({c for c, _ in today})
    out = dict(source="SIMULATION with stored calibrations; scatter between jobs from HARDWARE counts", runs=RUNS, share_kept_by_day={d: round(s, 4) for d, s in shares.items()}, qualifying_of_59_by_day=qualify,
               candidates=candidates, qualifying_today=len(chosen), expected_among_all_candidates={d: round(n / 59 * candidates) for d, n in qualify.items()}, designs={})
    rng = np.random.default_rng(SEED)
    for label, sd in (("normal scatter", scatter["used"]), ("scatter as on day 3", scatter["with_the_collapsed_circuit"])):
        for name, draws in (("one sitting", 1), ("three days", 3)):
            mean, found = simulate(effects, np.sqrt(shot + sd ** 2), list(shares.values()), draws, rng)
            low, high = np.percentile(mean, (2.5, 97.5))
            out["designs"][f"{name}, {label}"] = dict(power=round(float(found.mean()), 4), mean=round(float(mean.mean()), 6), sd_of_the_mean=round(float(mean.std()), 6), middle_95=[round(float(low), 6), round(float(high), 6)],
                                                       below_half_of_the_prediction=round(float((mean < effects.mean() / 2).mean()), 4))
    with open(PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1); f.write("\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
