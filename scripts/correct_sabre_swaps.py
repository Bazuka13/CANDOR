"""Every published SABRE comparison, before and after correcting the SWAP count (K-32).

The Qiskit scorer counted SWAP gates that were already in a circuit as SWAPs the router had
inserted. The scorer is fixed, but the result files written before the fix are frozen, so this
script corrects them by arithmetic: inserted SWAPs = reported SWAPs - the circuit's own SWAPs.
That is exact. Re-routing all 272 SABRE rows of results/sabre_matrix/ with the fixed scorer
changed each count by the circuit's own SWAPs and left ESP, depth and layout unchanged.

CANDOR's rows, ESP, depth and every hardware number are unaffected. Reads frozen files only and
writes results/sabre_swap_correction/corrections.csv.
Usage: python scripts/correct_sabre_swaps.py      (about 20 s)
"""
from __future__ import annotations

import copy, csv, functools, os, re, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from candor.benchmarks import random_cx  # noqa: E402
from candor.circuit import prepare_circuit  # noqa: E402

OUT = "results/sabre_swap_correction/corrections.csv"


@functools.lru_cache(maxsize=None)
def program_swaps(circuit: str) -> int:
    """SWAP gates already in a named circuit. Only the seeded random circuits have any."""
    m = re.fullmatch(r"(?:rand|random)_(\d+)(?:_s(\d+))?", circuit)
    if not m:
        return 0
    qc = random_cx(int(m[1]), depth=6, seed=int(m[2] or 1))     # rand_8 is seed 1
    return sum(i.operation.name == "swap" for i in prepare_circuit(qc).data)


def corrected(row, circuit=None):
    """Copy of a result row with SWAPs inserted by the router only."""
    row = copy.copy(row)
    if row["method"].startswith("Qiskit") and row["swaps"] not in ("", "None"):
        row["swaps"] = str(float(row["swaps"]) - program_swaps(circuit or row["circuit"]))
    return row


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def record(before, after):
    w = lambda ds: "/".join(str(sum(c(d) for d in ds)) for c in (lambda d: d < 0, lambda d: d == 0, lambda d: d > 0))
    return w(before), w(after)


def main():
    from scripts.analyse_sabre_matrix import bootstrap_ci, completed_astar_pairs, load, non_trivial_pairs, paired
    from scripts.analyse_structure import cluster_bootstrap, per_circuit_points

    rows = []
    add = lambda src, what, subset, metric, a, b: rows.append(
        {"source_file": src, "comparison": what, "rows": subset, "statistic": metric, "published": a, "corrected": b})

    # 1. SABRE matrix, including the three v2 verdict conditions.
    old = load("results/sabre_matrix")
    new = {c: {k: corrected(r, k[0]) for k, r in d.items()} for c, d in old.items()}
    done = completed_astar_pairs(old)
    every = non_trivial_pairs(old)
    subsets = {"completed": done, "greedy_fallback": [k for k in every if k not in set(done)], "all_non_trivial": every}
    fmt = lambda t: f"{t[0]:+.2f} [{t[1]:+.2f}, {t[2]:+.2f}]"
    mean = lambda v: sum(v) / len(v)
    for left, right, label in (("qroute", "b-decay", "CANDOR vs Qiskit-Sabre-L0-decay"), ("qroute", "b", "CANDOR vs Qiskit-Sabre"),
                               ("qroute", "c", "CANDOR vs Qiskit-Sabre-L0-ownlayout"), ("qroute", "a", "CANDOR vs Qiskit-Sabre-L1"),
                               ("d", "c", "CANDOR on SABRE's layout vs Qiskit-Sabre-L0-ownlayout")):
        for name, ks in subsets.items():
            a, b = paired(old, left, right, "swaps", ks)[0], paired(new, left, right, "swaps", ks)[0]
            src = "results/sabre_matrix/"
            add(src, label, name, "wins/ties/losses", *record([d for _, d in a], [d for _, d in b]))
            add(src, label, name, "median SWAP difference [95% CI]", fmt(bootstrap_ci(a)), fmt(bootstrap_ci(b)))
            add(src, label, name, "mean SWAP difference [95% CI]", fmt(bootstrap_ci(a, statistic=mean)), fmt(bootstrap_ci(b, statistic=mean)))

    # 2. Week 3 benchmark set.
    src = "results/week3/benchmark_set.csv"
    before = read(src); after = [corrected(r) for r in before]

    def pairs(rs, left, right):
        by = {}
        for r in rs:
            if r["n_2q"] != "0":
                by.setdefault((r["circuit"], r["calibration"]), {})[r["method"]] = r
        return {k: (m[left], m[right]) for k, m in by.items()}

    def ratios(ps):
        v = [float(q["swaps"]) / float(s["swaps"]) for q, s in ps if float(s["swaps"]) > 0]
        return f"{st.median(v):.4f} (n={len(v)}, {min(v):.2f}-{max(v):.2f})"

    A, B = (pairs(r, "A*-noise+comm", "Qiskit-Sabre") for r in (before, after))
    for name, keep in (("completed", lambda k, q: q["fallback"] == "False"), ("greedy_fallback", lambda k, q: q["fallback"] == "True"),
                       ("all_non_trivial", lambda k, q: True),
                       ("completed, calibration 0", lambda k, q: q["fallback"] == "False" and k[1] == "0"),
                       ("completed, calibration 1", lambda k, q: q["fallback"] == "False" and k[1] == "1")):
        a, b = ([p for k, p in P.items() if keep(k, p[0])] for P in (A, B))
        diff = lambda ps: [float(q["swaps"]) - float(s["swaps"]) for q, s in ps]
        add(src, "CANDOR vs Qiskit-Sabre", name, "wins/ties/losses", *record(diff(a), diff(b)))
        add(src, "CANDOR vs Qiskit-Sabre", name, "median SWAP ratio (n, range)", ratios(a), ratios(b))
    a, b = (list(pairs(r, "Qiskit-Sabre-L1", "Qiskit-Sabre").values()) for r in (before, after))
    add(src, "Qiskit-Sabre-L1 vs Qiskit-Sabre", "all_non_trivial", "wins/ties/losses", *record(diff(a), diff(b)))
    add(src, "Qiskit-Sabre-L1 vs Qiskit-Sabre", "all_non_trivial", "median SWAP ratio (n, range)", ratios(a), ratios(b))

    # 3. Correlation of the gain with commuting fraction, benchmark set.
    for keep, name in ((False, "completed (pre-registered)"), (True, "all_non_trivial")):
        v = []
        for rs in (before, after):
            pts, _ = per_circuit_points(rs, "primary", keep_fallback=keep)
            rho, lo, hi, n_c, n_p, _, _ = cluster_bootstrap(pts)
            v.append(f"{rho:+.4f} [{lo:+.4f}, {hi:+.4f}] ({n_c} circuits, {n_p} points)")
        add(src, "gain vs commuting fraction", name, "Spearman rho [95% CI]", *v)

    # 4. Scaling sweep.
    src = "results/week3/scaling.csv"
    raw = read(src)
    sab = {(r["family"], r["n_qubits"], r["circuit_seed"], r["calibration"]): r for r in raw if r["role"] == "sabre"}
    fix = lambda r: corrected(r, f"{r['family']}_{r['n_qubits']}_s{r['circuit_seed']}")
    runs = [(r, sab[(r["family"], r["n_qubits"], r["circuit_seed"], r["calibration"])]) for r in raw if r["role"] != "sabre"]
    exact = [p for p in runs if p[0]["regime"] == "exact"]
    groups = [("exact regime, completed", [p for p in exact if p[0]["fallback"] == "False"]), ("exact regime, all", exact)]
    groups += [(f"bounded w=2, {fam}, {n} qubits", [p for p in runs if p[0]["role"] == "bounded" and p[0]["family"] == fam and p[0]["n_qubits"] == n])
               for fam in ("qaoa", "random") for n in ("16", "20", "24", "30")]
    for name, a in groups:
        b = [(q, fix(s)) for q, s in a]
        add(src, "CANDOR vs Qiskit-Sabre", name, "wins/ties/losses", *record(diff(a), diff(b)))
        add(src, "CANDOR vs Qiskit-Sabre", name, "median SWAP ratio (n, range)", ratios(a), ratios(b))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    for r in rows:
        print(("  " if r["published"] == r["corrected"] else "* ") +
              " | ".join([r["comparison"], r["rows"], r["statistic"], r["published"], r["corrected"]]))


if __name__ == "__main__":
    main()
