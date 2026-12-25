"""Analyse the SABRE comparison matrix and apply the plan's success criterion.

Implements sections 5 and 7 of docs/SABRE_COMPARISON_PLAN.md, which were written
before any configuration ran. Nothing here chooses a statistic after seeing a number:
the comparison pairs come from plan section 2.1, the procedure from section 5, and the
criterion from section 7, applied as written.

Usage:
    python scripts/analyse_sabre_matrix.py [--dir results/sabre_matrix]
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import random
import statistics
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

# Rows written before the 24 December 2026 rename carry the old project name in the
# `method` column. The frozen results files are deliberately not rewritten, so every
# label read from one is mapped onto its current name (candor/pipeline.py, D-42).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from candor.pipeline import canonical_method_name  # noqa: E402

# Plan section 5: 2,000 resamples, whole circuits, seed recorded in the output.
BOOTSTRAP_RESAMPLES = 2_000
BOOTSTRAP_SEED = 20261222

# Plan section 2.1. Each entry is (left, right, question).
COMPARISON_PAIRS = [
    ("qroute", "b", "The existing headline claim, unchanged"),
    ("qroute", "a", "Does CANDOR beat Qiskit as it is actually used?"),
    ("b", "b-decay", "How much of the fair column is the 'basic' heuristic?"),
    ("b-decay", "c", "How much is the layout?"),
    ("c", "a", "How much is Qiskit's optimization passes?"),
    ("qroute", "d", "Does CANDOR's advantage depend on its own placement?"),
]

# Lower is better for these; higher is better for ESP.
METRICS = [
    ("swaps", "SWAP count", "lower"),
    ("n_2q_routed", "two-qubit gate count", "lower"),
    ("depth", "depth", "lower"),
    ("esp", "ESP (model prediction)", "higher"),
]


def load(directory: str, corrected: bool = False) -> Dict[str, Dict[Tuple[str, int], Dict[str, Any]]]:
    """Read every configuration CSV, keyed by configuration then (circuit, calibration).

    results/sabre_matrix/ also holds `config_X.corrected.csv` files (KNOWN_ISSUES K-32).
    They are never read as configurations of their own; `corrected=True` uses each one in
    place of its original.
    """
    out: Dict[str, Dict[Tuple[str, int], Dict[str, Any]]] = {}
    for fname in sorted(os.listdir(directory)):
        if not (fname.startswith("config_") and fname.endswith(".csv")) or ".corrected." in fname:
            continue
        config_id = fname[len("config_"):-len(".csv")]
        companion = fname[:-len(".csv")] + ".corrected.csv"
        if corrected and os.path.exists(os.path.join(directory, companion)):
            fname = companion
        rows: Dict[Tuple[str, int], Dict[str, Any]] = {}
        with open(os.path.join(directory, fname), newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                r["method"] = canonical_method_name(r["method"])
                rows[(r["circuit"], int(r["calibration"]))] = r
        out[config_id] = rows
    return out


def _num(row: Dict[str, Any], key: str) -> Optional[float]:
    v = row.get(key, "")
    if v in ("", None, "None"):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _truthy(row: Dict[str, Any], key: str) -> bool:
    return str(row.get(key, "")).strip().lower() in ("true", "1", "yes")


def completed_astar_pairs(data) -> List[Tuple[str, int]]:
    """Pairs where CANDOR's A* search finished and the circuit is non-trivial.

    Plan section 3: a fallback row is never counted as an A* result (K-3), and the two
    trivial rows carry no two-qubit gates so no router can differ on them.
    """
    candor = data.get("qroute", {})
    keys = []
    for key, row in candor.items():
        if _truthy(row, "trivial"):
            continue
        if not _truthy(row, "ok"):
            continue
        if _truthy(row, "fallback"):
            continue
        keys.append(key)
    return sorted(keys)


def non_trivial_pairs(data) -> List[Tuple[str, int]]:
    """Every non-trivial pair, regardless of whether CANDOR's search completed."""
    any_config = next(iter(data.values()))
    return sorted(k for k, r in any_config.items() if not _truthy(r, "trivial"))


def paired(data, left: str, right: str, metric: str, keys: Sequence[Tuple[str, int]]):
    """Paired (left - right) differences over `keys`, skipping pairs either side failed."""
    diffs: List[Tuple[Tuple[str, int], float]] = []
    skipped: List[Tuple[str, int]] = []
    for key in keys:
        lrow = data.get(left, {}).get(key)
        rrow = data.get(right, {}).get(key)
        if lrow is None or rrow is None:
            skipped.append(key)
            continue
        lv, rv = _num(lrow, metric), _num(rrow, metric)
        if lv is None or rv is None:
            skipped.append(key)
            continue
        diffs.append((key, lv - rv))
    return diffs, skipped


def bootstrap_ci(
    diffs: Sequence[Tuple[Tuple[str, int], float]],
    *,
    statistic=statistics.median,
    resamples: int = BOOTSTRAP_RESAMPLES,
    seed: int = BOOTSTRAP_SEED,
) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    """Cluster bootstrap over whole circuits, as plan section 5 requires.

    The two calibration samples of one circuit are not independent, so the resampling
    unit is the circuit: both of its rows move together. Resampling rows instead would
    understate the interval.

    Returns (point estimate, lower, upper); Nones when there is nothing to resample.
    """
    if not diffs:
        return None, None, None

    by_circuit: Dict[str, List[float]] = {}
    for (circuit, _cal), value in diffs:
        by_circuit.setdefault(circuit, []).append(value)
    circuits = sorted(by_circuit)

    point = statistic([v for vs in by_circuit.values() for v in vs])
    if len(circuits) < 2:
        return point, None, None

    rng = random.Random(seed)
    estimates: List[float] = []
    for _ in range(resamples):
        drawn: List[float] = []
        for _ in range(len(circuits)):
            drawn.extend(by_circuit[circuits[rng.randrange(len(circuits))]])
        if drawn:
            estimates.append(statistic(drawn))
    if not estimates:
        return point, None, None
    estimates.sort()
    lo = estimates[int(0.025 * len(estimates))]
    hi = estimates[min(len(estimates) - 1, int(0.975 * len(estimates)))]
    return point, lo, hi


def win_tie_loss(diffs, direction: str) -> Tuple[int, int, int]:
    """Wins, ties and losses for the LEFT configuration."""
    wins = ties = losses = 0
    for _key, d in diffs:
        if d == 0:
            ties += 1
        elif (d < 0) == (direction == "lower"):
            wins += 1
        else:
            losses += 1
    return wins, ties, losses


def analyse(data) -> Dict[str, Any]:
    completed = completed_astar_pairs(data)
    all_pairs = non_trivial_pairs(data)

    report: Dict[str, Any] = {
        "bootstrap": {"resamples": BOOTSTRAP_RESAMPLES, "seed": BOOTSTRAP_SEED,
                      "unit": "whole circuit (both calibration samples together)"},
        "n_completed_astar_pairs": len(completed),
        "n_non_trivial_pairs": len(all_pairs),
        "totals": {},
        "comparisons": [],
    }

    # Per-configuration totals over the pairs every configuration completed.
    usable = [
        k for k in all_pairs
        if all(_truthy(data[c].get(k, {}), "ok") for c in data)
    ]
    report["n_pairs_all_configs_ok"] = len(usable)
    for config_id, rows in sorted(data.items()):
        vals = {m: [_num(rows[k], m) for k in usable if _num(rows[k], m) is not None]
                for m, _, _ in METRICS}
        report["totals"][config_id] = {
            "method": rows[next(iter(rows))]["method"] if rows else "",
            "rows": len(rows),
            "ok": sum(1 for r in rows.values() if _truthy(r, "ok")),
            "errored": sum(1 for r in rows.values() if r.get("error")),
            "fallback": sum(1 for r in rows.values() if _truthy(r, "fallback")),
            "verified": sum(1 for r in rows.values() if r.get("unitary_check") == "passed"),
            "unitary_check_values": sorted({r.get("unitary_check", "") for r in rows.values()}),
            "total_swaps": int(sum(vals["swaps"])) if vals["swaps"] else None,
            "median_swaps": statistics.median(vals["swaps"]) if vals["swaps"] else None,
            "total_2q": int(sum(vals["n_2q_routed"])) if vals["n_2q_routed"] else None,
            "median_depth": statistics.median(vals["depth"]) if vals["depth"] else None,
            "median_esp": round(statistics.median(vals["esp"]), 6) if vals["esp"] else None,
        }

    for left, right, question in COMPARISON_PAIRS:
        if left not in data or right not in data:
            continue
        entry: Dict[str, Any] = {"left": left, "right": right, "question": question,
                                 "metrics": {}}
        for metric, label, direction in METRICS:
            for subset_name, keys in (("completed_astar", completed), ("all_non_trivial", all_pairs)):
                diffs, skipped = paired(data, left, right, metric, keys)
                point, lo, hi = bootstrap_ci(diffs)
                mean_point, mean_lo, mean_hi = bootstrap_ci(
                    diffs, statistic=lambda xs: sum(xs) / len(xs)
                )
                wins, ties, losses = win_tie_loss(diffs, direction)
                entry["metrics"].setdefault(metric, {})[subset_name] = {
                    "label": label,
                    "better": direction,
                    "n": len(diffs),
                    "skipped": len(skipped),
                    "median_diff": point,
                    "median_ci": [lo, hi],
                    "mean_diff": mean_point,
                    "mean_ci": [mean_lo, mean_hi],
                    "left_wins": wins,
                    "ties": ties,
                    "left_losses": losses,
                }
        report["comparisons"].append(entry)
    return report


def apply_criterion(data, report) -> Dict[str, Any]:
    """Plan section 7, applied exactly as written. The headline is judged against (b-decay)."""
    completed = completed_astar_pairs(data)
    verdict: Dict[str, Any] = {"subset": "completed-A* subset",
                               "n": len(completed),
                               "judged_against": "b-decay",
                               "conditions": [], "weakening": [], "failure": []}

    sw, _ = paired(data, "qroute", "b-decay", "swaps", completed)
    n = len(sw)

    # Condition 1: CANDOR <= (b-decay) on at least 80% of pairs, none losing by > 2.
    at_least_as_good = sum(1 for _k, d in sw if d <= 0)
    worst_loss = max((d for _k, d in sw), default=0.0)
    frac = (at_least_as_good / n) if n else 0.0
    verdict["conditions"].append({
        "id": 1,
        "text": "CANDOR's SWAP count lower than or equal to (b-decay) on at least 80% "
                "of pairs, with no pair losing by more than 2 SWAPs",
        "observed": f"{at_least_as_good}/{n} = {frac:.1%} at least as good; "
                    f"worst loss {worst_loss:+.0f} SWAPs",
        "passed": bool(n) and frac >= 0.80 and worst_loss <= 2,
    })

    # Condition 2: median paired difference <= 0, bootstrap CI upper bound <= +1.
    point, lo, hi = bootstrap_ci(sw)
    verdict["conditions"].append({
        "id": 2,
        "text": "Median paired SWAP difference against (b-decay) at most 0, with a "
                "bootstrap 95% interval whose upper bound does not exceed +1 SWAP",
        "observed": f"median {point:+.2f}, 95% CI [{lo:+.2f}, {hi:+.2f}]"
                    if point is not None and lo is not None else "not computable",
        "passed": bool(point is not None and hi is not None and point <= 0 and hi <= 1),
    })

    # Condition 3, as written: the CANDOR-vs-(d) interval must contain the
    # CANDOR-vs-(b-decay) point estimate.
    sw_d, _ = paired(data, "qroute", "d", "swaps", completed)
    d_point, d_lo, d_hi = bootstrap_ci(sw_d)
    contains = bool(
        d_lo is not None and d_hi is not None and point is not None
        and d_lo <= point <= d_hi
    )
    verdict["conditions"].append({
        "id": 3,
        "text": "CANDOR's advantage against (d) has a bootstrap 95% interval that "
                "includes the (b-decay) comparison's point estimate",
        "observed": f"CANDOR-vs-(d) median {d_point:+.2f}, 95% CI [{d_lo:+.2f}, {d_hi:+.2f}]; "
                    f"(b-decay) point estimate {point:+.2f}"
        if d_point is not None and d_lo is not None and point is not None else "not computable",
        "passed": contains,
    })

    # Weakening test: how much of (b)'s margin is the heuristic rather than routing.
    sw_b, _ = paired(data, "qroute", "b", "swaps", completed)
    b_point, _, _ = bootstrap_ci(sw_b)
    share = None
    if b_point is not None and point is not None and b_point != 0:
        share = (b_point - point) / b_point
    verdict["weakening"].append({
        "text": "More than half of the existing fair-column advantage is attributable "
                "to the 'basic' heuristic rather than to routing quality",
        "observed": (
            f"CANDOR vs (b) median {b_point:+.2f}; CANDOR vs (b-decay) median {point:+.2f}; "
            f"heuristic accounts for {share:.1%} of the (b) margin"
            if share is not None else "not computable"
        ),
        "triggered": bool(share is not None and share > 0.5),
    })

    # Failure tests.
    wins, ties, losses = win_tie_loss(sw, "lower")
    verdict["failure"].append({
        "text": "CANDOR loses to (b-decay) on more pairs than it wins",
        "observed": f"wins {wins}, ties {ties}, losses {losses}",
        "triggered": losses > wins,
    })
    d_wins, d_ties, d_losses = win_tie_loss(sw_d, "lower")
    verdict["failure"].append({
        "text": "CANDOR's advantage disappears when handed SABRE's layout in (d)",
        "observed": f"CANDOR vs (d): wins {d_wins}, ties {d_ties}, losses {d_losses}, "
                    f"median {d_point:+.2f}" if d_point is not None else "not computable",
        "triggered": bool(d_point is not None and d_losses > d_wins),
    })

    failed = any(f["triggered"] for f in verdict["failure"])
    upheld = all(c["passed"] for c in verdict["conditions"]) and not failed
    weakened = any(w["triggered"] for w in verdict["weakening"])

    verdict["outcome"] = "FAILED" if failed else ("UPHELD" if upheld else "NOT UPHELD")
    verdict["weakened"] = weakened
    return verdict


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="results/sabre_matrix")
    ap.add_argument("--json", default=None)
    ap.add_argument("--corrected", action="store_true",
                    help="use the corrected SWAP counts (K-32); writes analysis.corrected.json")
    args = ap.parse_args()

    data = load(args.dir, corrected=args.corrected)
    if not data:
        print(f"no configuration CSVs in {args.dir}", file=sys.stderr)
        raise SystemExit(1)

    report = analyse(data)
    report["verdict"] = apply_criterion(data, report)

    out = args.json or os.path.join(
        args.dir, "analysis.corrected.json" if args.corrected else "analysis.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"wrote {out}")
    print(f"\nVERDICT: {report['verdict']['outcome']}"
          f"{'  (weakened)' if report['verdict']['weakened'] else ''}")
    for c in report["verdict"]["conditions"]:
        print(f"  condition {c['id']}: {'PASS' if c['passed'] else 'FAIL'} -- {c['observed']}")
    for w in report["verdict"]["weakening"]:
        print(f"  weakening: {'TRIGGERED' if w['triggered'] else 'not triggered'} -- {w['observed']}")
    for fl in report["verdict"]["failure"]:
        print(f"  failure:   {'TRIGGERED' if fl['triggered'] else 'not triggered'} -- {fl['observed']}")


if __name__ == "__main__":
    main()
