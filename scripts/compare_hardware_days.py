"""Compare two analysed hardware day runs, circuit by circuit. Reads local files only.

Inputs are the `<job>_fidelity.csv` files written by scripts/analyse_ibm_job.py. For every
(circuit, router) pair it reports the change in HARDWARE Hellinger fidelity between the two
jobs, with a shot-noise-only interval (SEs combined in quadrature), and for every circuit
whether the QRoute-minus-SABRE difference keeps its sign.

"Within shot noise" means the 95% interval of the change includes 0. A change outside that
interval is variation that shot noise alone does not explain (device drift between the runs,
or anything else that differs between the two jobs). It is not a test of routing.

    python scripts/compare_hardware_days.py <job_a> <job_b> <label>
writes results/hardware/<label>.csv
"""

from __future__ import annotations

import csv
import io
import math
import os
import sys

OUT_DIR = os.path.join("results", "hardware")


def _load(job_id):
    with io.open(os.path.join(OUT_DIR, f"{job_id}_fidelity.csv"), encoding="utf-8") as f:
        return {(r["circuit"], r["router"]): r for r in csv.DictReader(f)
                if r["source"] == "HARDWARE"}


def main() -> None:
    job_a, job_b, label = sys.argv[1:4]
    a, b = _load(job_a), _load(job_b)
    if set(a) != set(b):
        raise SystemExit(f"the two jobs do not hold the same (circuit, router) rows: "
                         f"{sorted(set(a) ^ set(b))}")
    rows = []
    for key in sorted(a):
        ra, rb = a[key], b[key]
        fa, fb = float(ra["hellinger_fidelity"]), float(rb["hellinger_fidelity"])
        se = math.hypot(float(ra["shot_noise_se"]), float(rb["shot_noise_se"]))
        d = fb - fa
        lo, hi = d - 1.96 * se, d + 1.96 * se
        is_diff = " minus " in key[1]
        row = dict(
            circuit=key[0], quantity=key[1], job_a=job_a, job_b=job_b,
            f_a=round(fa, 6), f_b=round(fb, 6), change_b_minus_a=round(d, 6),
            change_se=round(se, 6), change_ci95_low=round(lo, 6), change_ci95_high=round(hi, 6),
            change_within_shot_noise=lo <= 0 <= hi, source="HARDWARE",
        )
        if is_diff:
            ci = lambda r: (float(r["ci95_low"]), float(r["ci95_high"]))
            sig = lambda r: ("QRoute higher" if ci(r)[0] > 0 else
                             "SABRE higher" if ci(r)[1] < 0 else "no detectable difference")
            row.update(verdict_a=sig(ra), verdict_b=sig(rb), same_verdict=sig(ra) == sig(rb),
                       same_sign=(fa > 0) == (fb > 0))
        rows.append(row)

    # Summary rows, so every count quoted in the log comes from this file.
    per_router = [r for r in rows if "same_verdict" not in r]
    diffs = [r for r in rows if "same_verdict" in r]
    rows.append(dict(circuit="ALL", quantity="per-router fidelities with change within shot noise",
                     f_a="", f_b="", change_b_minus_a=sum(r["change_within_shot_noise"] for r in per_router),
                     change_se=len(per_router), source="HARDWARE (count / of)"))
    for router in sorted({r["quantity"] for r in per_router}):
        sub = [r for r in per_router if r["quantity"] == router]
        rows.append(dict(circuit="ALL", quantity=f"{router}: fidelities with change within shot noise",
                         f_a="", f_b="", change_b_minus_a=sum(r["change_within_shot_noise"] for r in sub),
                         change_se=len(sub), source="HARDWARE (count / of)"))
    rows.append(dict(circuit="ALL", quantity="router differences, SABRE higher on EITHER day (CI < 0)",
                     f_a="", f_b="",
                     change_b_minus_a=sum("SABRE higher" in (r["verdict_a"], r["verdict_b"]) for r in diffs),
                     change_se=len(diffs), source="HARDWARE (count / of)"))
    rows.append(dict(circuit="ALL", quantity="router differences with the same verdict on both days",
                     f_a="", f_b="", change_b_minus_a=sum(r["same_verdict"] for r in diffs),
                     change_se=len(diffs), source="HARDWARE (count / of)"))
    rows.append(dict(circuit="ALL", quantity="router differences with the same sign on both days",
                     f_a="", f_b="", change_b_minus_a=sum(r["same_sign"] for r in diffs),
                     change_se=len(diffs), source="HARDWARE (count / of)"))
    rows.append(dict(circuit="ALL", quantity="router differences, QRoute higher on BOTH days (CI > 0)",
                     f_a="", f_b="",
                     change_b_minus_a=sum(r["verdict_a"] == r["verdict_b"] == "QRoute higher" for r in diffs),
                     change_se=len(diffs), source="HARDWARE (count / of)"))

    cols = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    path = os.path.join(OUT_DIR, f"{label}.csv")
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print({k: v for k, v in r.items() if k not in ("job_a", "job_b", "source")})
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
