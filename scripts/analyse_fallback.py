"""Which rows completed the A* search, and what the SABRE headline rests on.

Reads committed result files only; runs no router. Writes results/fallback_analysis/:
  fallback_by_family.csv  one row per router run in every benchmark file that has one
  fallback_rates.csv      fallback rate per file, method, weight and family
  headline_split.csv      CANDOR vs each SABRE configuration, split by search outcome

SABRE's SWAP counts are corrected for the scoring bug K-32: `swaps` is what the source file
says and `swaps_inserted` excludes SWAP gates the circuit already had. The two are equal for
every CANDOR row. headline_split.csv uses the corrected counts.

The interval method, seed and difference convention are those of
scripts/analyse_sabre_matrix.py, imported rather than restated.
"""
from __future__ import annotations

import csv, glob, os, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from candor.pipeline import canonical_method_name  # noqa: E402
from scripts.analyse_sabre_matrix import (  # noqa: E402
    _truthy, bootstrap_ci, load, non_trivial_pairs, paired, win_tie_loss)
from scripts.correct_sabre_swaps import corrected  # noqa: E402

OUT = "results/fallback_analysis"
SYNTH = "heavy_hex_3x3 (68 qubits, synthetic calibration)"
SOURCES = [("results/results.csv", SYNTH), ("results/week3/benchmark_set.csv", SYNTH),
           ("results/week3/scaling.csv", SYNTH), ("results/week3/structure_runs.csv", SYNTH),
           ("results/week3/noisy_simulation.csv", SYNTH)]
SOURCES += [("results.csv", "superseded pilot: region=True, do not cite")]
SOURCES += [(p.replace("\\", "/"), SYNTH) for p in sorted(glob.glob("results/sabre_matrix/config_*.csv"))
            if ".corrected." not in p]


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def family(r):
    if r.get("family"):
        return r["family"]
    if "p_commute" in r:
        return "tunable_commuting"
    head = r["circuit"].lower().split("_")[0].split("-")[0]
    return {"rand": "random"}.get(head, head)


def width(r):
    return r.get("n_qubits") or r["circuit"].split("_")[1]


def circuit(r):
    """scaling.csv names a circuit by family, width and seed instead of in one column."""
    return r.get("circuit") or f"{r['family']}_{r['n_qubits']}_s{r['circuit_seed']}"


def outcome(r, method):
    if not method.startswith("A*"):
        return "not_applicable"
    if not _truthy(r, "ok"):
        return "failed"
    if "fallback" in r:
        return "greedy_fallback" if _truthy(r, "fallback") else "completed"
    # The superseded pilot predates the fallback column; its note text records the outcome.
    return "greedy_fallback" if "greedy completion" in r["note"] else "completed"


def inserted(r, name):
    v = corrected(r, name)["swaps"]
    return v if v in ("", "None") else f"{float(v):g}"


def write(name, rows):
    with open(f"{OUT}/{name}", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    print(f"wrote {OUT}/{name}: {len(rows)} rows")


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for path, dev in SOURCES:
        for r in read(path):
            m = canonical_method_name(r["method"])
            rows.append({"source_file": path, "circuit": circuit(r), "family": family(r),
                         "n_qubits": width(r), "device": dev, "calibration": r.get("calibration", "0"),
                         "method": m, "weight": r.get("weight") or "1.0", "search_outcome": outcome(r, m),
                         "nodes_expanded": r.get("expanded", ""), "swaps": r["swaps"],
                         "swaps_inserted": inserted(r, circuit(r))})
    # Hardware planning routed every candidate on ibm_fez with A*-noise+comm; it is one row
    # per circuit, with an empty flag where the candidate was ruled out before routing.
    for r in read("results/hardware/plan_candidates.csv"):
        if r["astar_fallback"]:
            rows.append({"source_file": "results/hardware/plan_candidates.csv", "circuit": r["circuit"],
                         "family": {"rand": "random"}.get(r["family"], r["family"]), "n_qubits": r["n_qubits"],
                         "device": "ibm_fez (planning only)",
                         "calibration": "live", "method": "A*-noise+comm", "weight": "1.0",
                         "search_outcome": "greedy_fallback" if _truthy(r, "astar_fallback") else "completed",
                         "nodes_expanded": "", "swaps": r["qroute_swaps"], "swaps_inserted": r["qroute_swaps"]})
    write("fallback_by_family.csv", rows)

    groups = {}
    for r in rows:
        if r["search_outcome"] != "not_applicable":
            for fam in (r["family"], "ALL"):
                groups.setdefault((r["source_file"], r["method"], r["weight"], fam), []).append(r)
    write("fallback_rates.csv", [
        {"source_file": k[0], "method": k[1], "weight": k[2], "family": k[3], "rows": len(v),
         "completed": sum(x["search_outcome"] == "completed" for x in v),
         "greedy_fallback": sum(x["search_outcome"] == "greedy_fallback" for x in v),
         "fallback_rate": round(sum(x["search_outcome"] == "greedy_fallback" for x in v) / len(v), 4)}
        for k, v in sorted(groups.items())])

    data = {c: {k: corrected(r) for k, r in d.items()} for c, d in load("results/sabre_matrix").items()}
    cand, keys = data["qroute"], non_trivial_pairs(data)
    subsets = {"completed": [k for k in keys if not _truthy(cand[k], "fallback")],
               "greedy_fallback": [k for k in keys if _truthy(cand[k], "fallback")],
               "all_non_trivial": keys}
    out = []
    for base in ("b-decay", "b", "c", "a"):
        for metric, better in (("swaps", "lower"), ("depth", "lower"), ("esp", "higher")):
            for name, ks in subsets.items():
                d, skipped = paired(data, "qroute", base, metric, ks)
                med, mlo, mhi = bootstrap_ci(d)
                mean, alo, ahi = bootstrap_ci(d, statistic=lambda x: sum(x) / len(x))
                w, t, l = win_tie_loss(d, better)
                out.append({"baseline": data[base][keys[0]]["method"], "metric": metric, "better": better,
                            "rows": name, "pairs": len(d), "circuits": len({k[0] for k, _ in d}),
                            "skipped": len(skipped), "wins": w, "ties": t, "losses": l,
                            "median_diff": round(med, 4), "median_ci95_low": round(mlo, 4), "median_ci95_high": round(mhi, 4),
                            "mean_diff": round(mean, 4), "mean_ci95_low": round(alo, 4), "mean_ci95_high": round(ahi, 4),
                            "baseline_median": round(statistics.median(float(data[base][k][metric]) for k in ks), 4)})
    write("headline_split.csv", out)
    for r in out:
        if r["metric"] == "swaps":
            print(f"{r['baseline']:26s} {r['rows']:16s} n={r['pairs']} ({r['circuits']} circuits) "
                  f"W/T/L {r['wins']}/{r['ties']}/{r['losses']}  median {r['median_diff']:+.2f} "
                  f"[{r['median_ci95_low']:+.2f}, {r['median_ci95_high']:+.2f}]  mean {r['mean_diff']:+.2f} "
                  f"[{r['mean_ci95_low']:+.2f}, {r['mean_ci95_high']:+.2f}]  SABRE median {r['baseline_median']:g}")


if __name__ == "__main__":
    main()
