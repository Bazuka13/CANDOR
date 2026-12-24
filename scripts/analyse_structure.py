"""Week 3 step 3b: commuting fraction against CANDOR's gain, with confidence intervals.

Pure analysis: reads routed rows, routes nothing. Rules fixed in docs/DECISIONS.md D-28.

  structure metric  commuting fraction (week3_common.commuting_fraction)
  primary gain      (SABRE swaps - A*-noise+comm swaps) / SABRE swaps, SABRE swaps > 0
  mechanism gain    A*-hop swaps - A*-hop+comm swaps  (commutation alone, noise off)
  exclusions        any needed A* cell is a greedy fallback; gain undefined; trivial circuit
  statistic         Spearman rho, 95% percentile bootstrap, 2000 resamples, seed 12345,
                    resampling whole circuits (both calibration rows together)

A CI that contains zero is reported as "no detectable relationship".

Inputs : results/week3/structure_runs.csv (primary, controlled sweep)
         results/week3/benchmark_set.csv  (secondary, confounded by circuit family)
Output : results/week3/structure_summary.csv
"""

from __future__ import annotations

import argparse
import csv
import io
import os
import sys
from collections import defaultdict
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy.stats import spearmanr

# Rows written before the 24 December 2026 rename carry the old project name in the
# `method` column. The frozen results files are deliberately not rewritten, so every
# label read from one is mapped onto its current name (candor/pipeline.py, D-42).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from candor.pipeline import canonical_method_name  # noqa: E402

N_BOOT = 2000
BOOT_SEED = 12345


def _f(v: str) -> Optional[float]:
    return None if v in ("", "None", None) else float(v)


def _b(v: str) -> bool:
    return v == "True"


def load(path: str) -> List[Dict[str, str]]:
    rows = list(csv.DictReader(io.open(path, encoding="utf-8")))
    for r in rows:
        if "method" in r:
            r["method"] = canonical_method_name(r["method"])
    return rows


def per_circuit_points(rows, gain: str, keep_fallback: bool = False):
    """Return {circuit: [(x, y), ...]} plus exclusion counts, one point per calibration."""
    by: Dict[Tuple[str, str], Dict[str, Dict[str, str]]] = defaultdict(dict)
    for r in rows:
        by[(r["circuit"], r["calibration"])][r["method"]] = r
    pts: Dict[str, List[Tuple[float, float]]] = defaultdict(list)
    excl = {"fallback": 0, "undefined": 0, "trivial": 0, "missing": 0}
    for (circ, _cal), m in by.items():
        any_row = next(iter(m.values()))
        if any_row.get("trivial") == "True" or any_row.get("n_2q") == "0":
            excl["trivial"] += 1
            continue
        need = (["Qiskit-Sabre", "A*-noise+comm"] if gain == "primary"
                else ["A*-hop", "A*-hop+comm"])
        if not all(k in m and _b(m[k]["ok"]) for k in need):
            excl["missing"] += 1
            continue
        if not keep_fallback and any(_b(m[k]["fallback"]) for k in need if k.startswith("A*")):
            excl["fallback"] += 1
            continue
        x = float(any_row["commuting_fraction"])
        if gain == "primary":
            s, q = _f(m["Qiskit-Sabre"]["swaps"]), _f(m["A*-noise+comm"]["swaps"])
            if not s:
                excl["undefined"] += 1
                continue
            y = (s - q) / s
        else:
            y = _f(m["A*-hop"]["swaps"]) - _f(m["A*-hop+comm"]["swaps"])
        pts[circ].append((x, y))
    return pts, excl


def cluster_bootstrap(pts: Dict[str, List[Tuple[float, float]]]):
    keys = sorted(pts)
    xs = [p[0] for k in keys for p in pts[k]]
    ys = [p[1] for k in keys for p in pts[k]]
    rho = float(spearmanr(xs, ys).statistic)
    rng = np.random.default_rng(BOOT_SEED)
    boots = []
    for _ in range(N_BOOT):
        pick = rng.integers(0, len(keys), len(keys))
        bx = [p[0] for i in pick for p in pts[keys[i]]]
        by = [p[1] for i in pick for p in pts[keys[i]]]
        if len(set(bx)) < 2 or len(set(by)) < 2:
            continue
        boots.append(float(spearmanr(bx, by).statistic))
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return rho, float(lo), float(hi), len(keys), len(xs), len(boots), ys


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--structure", default="results/week3/structure_runs.csv")
    ap.add_argument("--benchmark", default="results/week3/benchmark_set.csv")
    ap.add_argument("--out", default="results/week3/structure_summary.csv")
    args = ap.parse_args()

    out = []
    for dataset, path, note in (
        ("structure_sweep", args.structure, "controlled: width and gate count fixed"),
        ("benchmark_set", args.benchmark, "CONFOUNDED: commuting fraction tracks circuit family"),
    ):
        if not os.path.exists(path):
            print(f"skip {dataset}: {path} not found")
            continue
        rows = load(path)
        for gain in ("primary", "mechanism"):
            pts, excl = per_circuit_points(rows, gain)
            rho, lo, hi, n_c, n_p, n_b, ys = cluster_bootstrap(pts)
            verdict = ("no detectable relationship" if lo <= 0.0 <= hi
                       else "positive" if lo > 0 else "negative")
            rec = dict(
                dataset=dataset, gain=gain, note=note,
                spearman_rho=round(rho, 4), ci95_low=round(lo, 4), ci95_high=round(hi, 4),
                verdict=verdict, circuits=n_c, points=n_p, bootstrap_resamples=n_b,
                gain_median=round(float(np.median(ys)), 4),
                gain_min=round(float(min(ys)), 4), gain_max=round(float(max(ys)), 4),
                excluded_fallback=excl["fallback"], excluded_undefined=excl["undefined"],
                excluded_trivial=excl["trivial"], excluded_missing=excl["missing"],
            )
            out.append(rec)
            print(f"{dataset:16s} {gain:9s} rho={rho:+.3f} CI95=[{lo:+.3f}, {hi:+.3f}] "
                  f"{verdict:27s} circuits={n_c} points={n_p} excl={excl}")

    # ---- Not pre-registered: reported separately and labelled as such. ----------
    # Excluding fallback rows (D-28) could select a subset if fallbacks cluster at one
    # end of the commuting range. Two checks: (a) the fallback rate across the range,
    # (b) the same correlation with fallback rows kept, i.e. the pipeline's actual
    # output rather than the A* result.
    if os.path.exists(args.structure):
        rows = load(args.structure)
        for gain in ("primary", "mechanism"):
            pts, excl = per_circuit_points(rows, gain, keep_fallback=True)
            rho, lo, hi, n_c, n_p, n_b, ys = cluster_bootstrap(pts)
            verdict = ("no detectable relationship" if lo <= 0.0 <= hi
                       else "positive" if lo > 0 else "negative")
            out.append(dict(
                dataset="structure_sweep", gain=gain,
                note="SENSITIVITY, NOT PRE-REGISTERED: fallback rows kept (pipeline output, not A* result)",
                spearman_rho=round(rho, 4), ci95_low=round(lo, 4), ci95_high=round(hi, 4),
                verdict=verdict, circuits=n_c, points=n_p, bootstrap_resamples=n_b,
                gain_median=round(float(np.median(ys)), 4),
                gain_min=round(float(min(ys)), 4), gain_max=round(float(max(ys)), 4),
                excluded_fallback=0, excluded_undefined=excl["undefined"],
                excluded_trivial=excl["trivial"], excluded_missing=excl["missing"],
            ))
            print(f"SENSITIVITY {gain:9s} rho={rho:+.3f} CI95=[{lo:+.3f}, {hi:+.3f}] {verdict} points={n_p}")

        # Per commuting-fraction bin: fallback rate and median gains.
        by = defaultdict(dict)
        for r in rows:
            by[(r["circuit"], r["calibration"])][r["method"]] = r
        edges = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0001]
        for lo_e, hi_e in zip(edges, edges[1:]):
            pairs = [m for m in by.values()
                     if lo_e <= float(next(iter(m.values()))["commuting_fraction"]) < hi_e]
            if not pairs:
                continue
            fb = sum(_b(m["A*-noise+comm"]["fallback"]) for m in pairs)
            prim = [(_f(m["Qiskit-Sabre"]["swaps"]) - _f(m["A*-noise+comm"]["swaps"])) / _f(m["Qiskit-Sabre"]["swaps"])
                    for m in pairs if not _b(m["A*-noise+comm"]["fallback"]) and _f(m["Qiskit-Sabre"]["swaps"])]
            mech = [_f(m["A*-hop"]["swaps"]) - _f(m["A*-hop+comm"]["swaps"])
                    for m in pairs if not _b(m["A*-hop"]["fallback"]) and not _b(m["A*-hop+comm"]["fallback"])]
            out.append(dict(
                dataset="structure_sweep", gain="by_commuting_fraction_bin",
                note=f"commuting_fraction in [{lo_e:.1f}, {min(hi_e, 1.0):.1f}]",
                points=len(pairs), excluded_fallback=fb,
                fallback_rate=round(fb / len(pairs), 4),
                primary_gain_median_completed=round(float(np.median(prim)), 4) if prim else "",
                primary_gain_n=len(prim),
                mechanism_gain_median_completed=round(float(np.median(mech)), 4) if mech else "",
                mechanism_gain_n=len(mech),
            ))
            print(f"bin [{lo_e:.1f},{min(hi_e,1.0):.1f}] pairs={len(pairs):3d} A* fallback rate={fb/len(pairs):.2f} "
                  f"primary median={np.median(prim) if prim else float('nan'):+.3f} (n={len(prim)}) "
                  f"mechanism median={np.median(mech) if mech else float('nan'):+.1f} SWAPs (n={len(mech)})")

    cols = []
    for r in out:
        for k in r:
            if k not in cols:
                cols.append(k)
    with io.open(args.out, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
