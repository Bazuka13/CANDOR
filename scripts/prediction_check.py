"""Does the simulated CANDOR advantage predict the hardware advantage? Reads local files only.

Predictor ("simulated advantage"): the noise-model predicted ESP of CANDOR's routed circuit minus
SABRE's, as recorded in results/hardware/jobs.jsonl at submission time, before any hardware
result existed. This is the project's simulation-side quantity (a calibration-based model
prediction, D-31). It is NOT an Aer noisy simulation and NOT a hardware result.

Both predictor and outcome are averaged over the listed runs. Days 1 and 2 routed on the same
two-qubit data, so they contribute the same predicted value; day 3 re-routed (D-37) and
contributes its own, so the predictor is not constant across runs.

Outcome: the HARDWARE Hellinger-fidelity difference (CANDOR minus SABRE) per circuit, averaged
over the given day-run jobs.

Statistic: Spearman rank correlation over circuits, with a bootstrap 95% percentile interval that
resamples whole circuits (2,000 resamples, seed 20261219). Resamples in which either variable is
constant leave the correlation undefined; they are dropped and counted. An exact permutation
p-value over all orderings is reported alongside.

With n = 6 circuits this is a WEAK test. The result is a HYPOTHESIS, not a finding.

    python scripts/prediction_check.py dcing41kg2os73eju370 dcj6uue3bgfs73dols90 dckkn6hkg2os73emh2v0
writes results/hardware/prediction_check.csv
"""

from __future__ import annotations

import csv
import io
import itertools
import json
import os
import sys

import numpy as np
from scipy.stats import spearmanr

OUT_DIR = os.path.join("results", "hardware")
CANDOR, SABRE = "A*-noise+comm", "Qiskit-Sabre"
DIFF = f"{CANDOR} minus {SABRE}"
N_BOOT, SEED = 2000, 20261219


def _records(job_ids):
    with io.open(os.path.join(OUT_DIR, "jobs.jsonl"), encoding="utf-8") as f:
        recs = {r["job_id"]: r for r in map(json.loads, f)}
    return [recs[j] for j in job_ids]


def _predicted(rec):
    esp = {(p["circuit"], p["router"]): float(p["esp_model"]) for p in rec["pubs"]}
    circuits = sorted({c for c, _ in esp})
    return {c: esp[(c, CANDOR)] - esp[(c, SABRE)] for c in circuits}


def _hardware(job_id):
    with io.open(os.path.join(OUT_DIR, f"{job_id}_fidelity.csv"), encoding="utf-8") as f:
        return {r["circuit"]: float(r["hellinger_fidelity"]) for r in csv.DictReader(f)
                if r["source"] == "HARDWARE" and r["router"] == DIFF}


def main() -> None:
    job_ids = sys.argv[1:]
    recs = _records(job_ids)
    preds = [_predicted(r) for r in recs]
    # The predictor is averaged over runs exactly as the outcome is. Runs that routed on the same
    # two-qubit data contribute the same value; a run that re-routed (day 3, D-37) contributes its
    # own. Averaging is explicit here so that it is never done silently.
    pred = {c: float(np.mean([p[c] for p in preds])) for c in preds[0]}
    pred_varies = any(abs(p[c] - preds[0][c]) > 1e-12 for p in preds[1:] for c in preds[0])
    hw_by_day = [_hardware(j) for j in job_ids]
    circuits = sorted(pred)
    x = np.array([pred[c] for c in circuits])
    y = np.array([np.mean([h[c] for h in hw_by_day]) for c in circuits])

    rho = float(spearmanr(x, y).statistic)
    rng = np.random.default_rng(SEED)
    boots, undefined = [], 0
    n = len(circuits)
    for _ in range(N_BOOT):
        idx = rng.integers(0, n, n)
        xs, ys = x[idx], y[idx]
        if np.ptp(xs) == 0 or np.ptp(ys) == 0:
            undefined += 1
            continue
        r = spearmanr(xs, ys).statistic
        if np.isnan(r):
            undefined += 1
            continue
        boots.append(float(r))
    lo, hi = np.percentile(boots, [2.5, 97.5])
    perms = [float(spearmanr(x, y[list(p)]).statistic) for p in itertools.permutations(range(n))]
    p_perm = float(np.mean([abs(r) >= abs(rho) - 1e-12 for r in perms]))

    rows = [dict(circuit=c, predicted_esp_difference_MODEL=round(float(a), 6),
                 hardware_difference_mean=round(float(b), 6),
                 predicted_sign_matches_hardware=bool(float(a) * float(b) > 0),
                 **{f"predicted_esp_difference_{j}": round(p[c], 6)
                    for j, p in zip(job_ids, preds)},
                 **{f"hardware_difference_{j}": round(h[c], 6) for j, h in zip(job_ids, hw_by_day)})
            for c, a, b in zip(circuits, x, y)]
    summary = dict(
        circuit="SUMMARY", n_circuits=n, spearman_rho=round(rho, 4),
        bootstrap_ci95_low=round(float(lo), 4), bootstrap_ci95_high=round(float(hi), 4),
        bootstrap_resamples=N_BOOT, bootstrap_undefined_dropped=undefined, bootstrap_seed=SEED,
        exact_permutation_p_two_sided=round(p_perm, 4),
        predictor_varies_between_runs=pred_varies,
        circuits_predicted_in_the_wrong_direction=" ".join(
            c for c, a, b in zip(circuits, x, y) if float(a) * float(b) < 0) or "none",
        label=("HYPOTHESIS, INCONCLUSIVE (n = 6 circuits); not support for the model. Predictor: "
               "noise-model predicted ESP difference (model prediction, not hardware, not Aer "
               "simulation), averaged over the listed runs exactly as the outcome is. Outcome: "
               "HARDWARE Hellinger-fidelity difference averaged over the listed day runs. Runs 1 "
               "and 2 routed on the same two-qubit data (D-34); run 3 re-routed on new calibration "
               "and a new layout (D-37), so the predictor is not constant across runs."),
        jobs=" ".join(job_ids),
    )
    cols = list(dict.fromkeys([k for r in rows for k in r] + list(summary)))
    path = os.path.join(OUT_DIR, "prediction_check.csv")
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows + [summary])
    for r in rows:
        print(r)
    print({k: v for k, v in summary.items() if k != "label"})
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
