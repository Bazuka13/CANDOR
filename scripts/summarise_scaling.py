"""Week 3 step 2 summary and the pre-registered bounded-variant verdict.

Reads results/week3/scaling.csv, writes results/week3/scaling_summary.csv.

Per (regime, family, n_qubits, role): completion rate, SWAP comparison against SABRE on
the same instance and calibration, and routing-time range. Then the bounded variant
(weighted A*, w = 2) is judged against the three criteria fixed in DECISIONS.md D-28,
over all 15-30 qubit instances with both calibration samples pooled:

  C1  completes without greedy fallback on at least 80% of instances
  C2  every routed circuit passes the legality check (no error rows, all ok)
  C3  on completed instances, median SWAP ratio against SABRE is at most 1.0

SIMULATION on SYNTHETIC calibrations.
"""

from __future__ import annotations

import csv
import io
import statistics as st
from collections import defaultdict

IN = "results/week3/scaling.csv"
OUT = "results/week3/scaling_summary.csv"


def f(x):
    return None if x in ("", "None", None) else float(x)


def main() -> None:
    rows = list(csv.DictReader(io.open(IN, encoding="utf-8")))
    sabre = {(r["family"], r["n_qubits"], r["circuit_seed"], r["calibration"]): r
             for r in rows if r["role"] == "sabre"}
    groups = defaultdict(list)
    for r in rows:
        if r["role"] == "sabre":
            continue
        groups[(r["regime"], r["family"], int(r["n_qubits"]), r["role"])].append(r)

    out = []

    def summarise(key, rs):
        regime, fam, n, role = key
        comp = [r for r in rs if r.get("ok") == "True" and r.get("fallback") == "False"]
        errors = [r for r in rs if r.get("error") or r.get("ok") != "True"]
        w = t = l = 0
        ratios = []
        for r in comp:
            s = sabre[(r["family"], r["n_qubits"], r["circuit_seed"], r["calibration"])]
            q, sv = f(r["swaps"]), f(s["swaps"])
            w += q < sv
            t += q == sv
            l += q > sv
            if sv and sv > 0:
                ratios.append(q / sv)
        # Every row against SABRE, fallbacks included, so the cost of not finishing
        # is visible rather than silently dropped.
        all_ratios = []
        aw = at = al = 0
        for r in rs:
            if r.get("ok") != "True":
                continue
            s = sabre[(r["family"], r["n_qubits"], r["circuit_seed"], r["calibration"])]
            q, sv = f(r["swaps"]), f(s["swaps"])
            aw += q < sv
            at += q == sv
            al += q > sv
            if sv and sv > 0:
                all_ratios.append(q / sv)
        rts = [f(r.get("runtime_s")) for r in rs if f(r.get("runtime_s")) is not None]
        sab_rts = [f(sabre[(r["family"], r["n_qubits"], r["circuit_seed"], r["calibration"])]["runtime_s"])
                   for r in rs]
        return dict(
            regime=regime, family=fam, n_qubits=n, role=role, instances=len(rs),
            completed=len(comp), fell_back=len(rs) - len(comp) - len(errors),
            errors=len(errors),
            completed_vs_sabre_win=w, completed_vs_sabre_tie=t, completed_vs_sabre_loss=l,
            completed_swap_ratio_median=round(st.median(ratios), 4) if ratios else "",
            completed_swap_ratio_min=round(min(ratios), 4) if ratios else "",
            completed_swap_ratio_max=round(max(ratios), 4) if ratios else "",
            all_vs_sabre_win=aw, all_vs_sabre_tie=at, all_vs_sabre_loss=al,
            all_swap_ratio_median=round(st.median(all_ratios), 4) if all_ratios else "",
            runtime_min_s=round(min(rts), 4) if rts else "",
            runtime_max_s=round(max(rts), 4) if rts else "",
            sabre_runtime_min_s=round(min(sab_rts), 4), sabre_runtime_max_s=round(max(sab_rts), 4),
        )

    for key in sorted(groups):
        out.append(summarise(key, groups[key]))
    # Pooled per regime and role.
    pooled = defaultdict(list)
    for (regime, fam, n, role), rs in groups.items():
        pooled[(regime, "all", 0, role)].extend(rs)
    for key in sorted(pooled):
        rec = summarise(key, pooled[key])
        rec["n_qubits"] = "pooled"
        out.append(rec)

    # Pre-registered verdict on the bounded variant (D-28).
    b = [r for r in out if r["regime"] == "bounded" and r["role"] == "bounded" and r["n_qubits"] == "pooled"][0]
    c1_val = b["completed"] / b["instances"]
    c1 = c1_val >= 0.80
    c2 = b["errors"] == 0
    c3_val = b["completed_swap_ratio_median"]
    c3 = c3_val != "" and c3_val <= 1.0
    working = c1 and c2 and c3
    for name, ok, val, need in (
        ("C1_completion_rate", c1, round(c1_val, 4), ">= 0.80"),
        ("C2_all_legal", c2, b["errors"], "== 0 errors"),
        ("C3_completed_median_swap_ratio_vs_sabre", c3, c3_val if c3_val != "" else "undefined", "<= 1.0"),
        ("VERDICT_bounded_variant_working", working, "", "C1 and C2 and C3"),
    ):
        out.append(dict(regime="bounded", family="all", n_qubits="pooled", role=f"criterion:{name}",
                        instances=b["instances"], completed=val, fell_back="",
                        errors="PASS" if ok else "FAIL", completed_vs_sabre_win=need))

    cols = []
    for r in out:
        for k in r:
            if k not in cols:
                cols.append(k)
    with io.open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        wtr = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
        wtr.writeheader()
        wtr.writerows(out)
    print(f"wrote {len(out)} rows to {OUT}")
    for r in out:
        if r["n_qubits"] == "pooled":
            print({k: v for k, v in r.items() if v not in ("", None)})


if __name__ == "__main__":
    main()
