"""Commuting fraction against CANDOR's simulated gain over SABRE, for every benchmark-set circuit.

Pure analysis of results/week3/benchmark_set.csv (34 circuits x 2 calibration samples): routes
nothing, simulates nothing new. Reuses the D-28 definitions and bootstrap from
scripts/analyse_structure.py unchanged, so the pre-registered row reproduces the number already in
results/week3/structure_summary.csv.

  commuting fraction  week3_common.commuting_fraction (already a column of benchmark_set.csv)
  gain                (SABRE swaps - A*-noise+comm swaps) / SABRE swaps   [SIMULATION, SWAP count]
  statistic           Spearman rho, cluster bootstrap over whole circuits (2,000, seed 12345)

Outputs:
  results/week3/structure_benchmark_circuits.csv     one row per circuit and calibration, every
                                                     circuit, with its status (used / fallback /
                                                     trivial / gain undefined)
  results/week3/structure_benchmark_correlation.csv  the correlations

Rows:
  pre-registered (D-28)  completed A* only; the analysis fixed before results were seen.
  all non-trivial        also keeps greedy-fallback rows. NOT pre-registered. A fallback row's
                         SWAP count comes from greedy completion, not from A*.

Every result is an OBSERVATION about these circuits, not a proven effect: commuting fraction is
confounded with circuit family here (QAOA is fully commuting, QFT and random circuits are not), and
the fallback exclusion removes most of the larger circuits.
"""

from __future__ import annotations

import csv
import io
import os
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyse_structure import N_BOOT, BOOT_SEED, cluster_bootstrap, load, per_circuit_points  # noqa: E402

SRC = os.path.join("results", "week3", "benchmark_set.csv")
OUT_CIRC = os.path.join("results", "week3", "structure_benchmark_circuits.csv")
OUT_CORR = os.path.join("results", "week3", "structure_benchmark_correlation.csv")
Q, S = "A*-noise+comm", "Qiskit-Sabre"


def _write(path, rows):
    cols = list(dict.fromkeys(k for r in rows for k in r))
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    rows = load(SRC)
    by = defaultdict(dict)
    for r in rows:
        by[(r["circuit"], r["calibration"])][r["method"]] = r

    circ_rows = []
    for (circ, cal), m in sorted(by.items()):
        a = next(iter(m.values()))
        s, q = m.get(S), m.get(Q)
        sw_s = float(s["swaps"]) if s and s["ok"] == "True" else None
        sw_q = float(q["swaps"]) if q and q["ok"] == "True" else None
        fb = bool(q and q["fallback"] == "True")
        if a["trivial"] == "True" or a["n_2q"] == "0":
            status = "trivial (no two-qubit gates)"
        elif sw_s is None or sw_q is None:
            status = "missing"
        elif not sw_s:
            status = "gain undefined (SABRE 0 SWAPs)"
        elif fb:
            status = "A* fallback (excluded from pre-registered row)"
        else:
            status = "used"
        gain = (sw_s - sw_q) / sw_s if sw_s and sw_q is not None else None
        circ_rows.append(dict(
            circuit=circ, family=a["family"], calibration=cal, n_qubits=a["n_qubits"],
            n_2q=a["n_2q"], commuting_fraction=round(float(a["commuting_fraction"]), 4),
            # `qroute_swaps` and `qroute_fallback` keep their old spelling: they name
            # columns in the frozen results/week3/structure_*.csv records (D-42).
            sabre_swaps=sw_s, qroute_swaps=sw_q, qroute_fallback=fb,
            gain_simulation=None if gain is None else round(gain, 4), status=status,
            source="SIMULATION (routing on synthetic calibration sample), not hardware"))

    corr = []
    for label, keep_fb, note in (
        ("pre-registered (D-28): completed A* only", False,
         "Fixed before results were seen. OBSERVATION, confounded by circuit family."),
        ("all non-trivial circuits, fallback rows kept", True,
         "NOT pre-registered. Fallback SWAPs come from greedy completion, not A*. OBSERVATION."),
    ):
        pts, excl = per_circuit_points(rows, "primary", keep_fallback=keep_fb)
        rho, lo, hi, n_c, n_p, n_b, ys = cluster_bootstrap(pts)
        corr.append(dict(
            analysis=label, spearman_rho=round(rho, 4), ci95_low=round(lo, 4), ci95_high=round(hi, 4),
            verdict=("positive" if lo > 0 else "negative" if hi < 0 else "no detectable relationship"),
            circuits=n_c, points=n_p, bootstrap_valid=n_b, bootstrap_resamples=N_BOOT,
            bootstrap_seed=BOOT_SEED, gain_median=round(float(np.median(ys)), 4),
            excluded_fallback=excl["fallback"], excluded_undefined=excl["undefined"],
            excluded_trivial=excl["trivial"], excluded_missing=excl["missing"], note=note))

    # Family breakdown, so the confound is visible next to the correlation.
    for fam in sorted({r["family"] for r in circ_rows}):
        sub = [r for r in circ_rows if r["family"] == fam]
        used = [r for r in sub if r["status"] == "used"]
        corr.append(dict(
            analysis=f"family {fam}: commuting fraction range and gain (completed A* only)",
            circuits=len({r["circuit"] for r in sub}), points=len(used),
            commuting_fraction_min=min(r["commuting_fraction"] for r in sub),
            commuting_fraction_max=max(r["commuting_fraction"] for r in sub),
            gain_median=round(float(np.median([r["gain_simulation"] for r in used])), 4) if used else "",
            excluded_fallback=sum(r["status"].startswith("A* fallback") for r in sub),
            note="Descriptive only."))

    _write(OUT_CIRC, circ_rows)
    _write(OUT_CORR, corr)
    for c in corr:
        print({k: v for k, v in c.items() if v not in ("", None)})
    print(f"wrote {OUT_CIRC} ({len(circ_rows)} rows) and {OUT_CORR}")


if __name__ == "__main__":
    main()
