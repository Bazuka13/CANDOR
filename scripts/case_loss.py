"""Data behind docs/CASE_LOSS.md: both routings of rand_10_s2418 on calibration sample 0.

Re-routes the pair, checks it against results/expanded_matrix/, and writes
results/expanded_matrix/case_rand_10_s2418.json. Usage: python scripts/case_loss.py
"""
from __future__ import annotations

import csv, json, os, statistics, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from candor.circuit import prepare_circuit  # noqa: E402
from candor.pipeline import BEFORE_V0_2, route  # noqa: E402
from scripts.expanded_set import expanded_set  # noqa: E402
from scripts.week3_common import device  # noqa: E402

NAME, CAL, BETA = "rand_10_s2418", 0, 10.0
CONFIGS = {"qroute": "A*-noise+comm", "b-decay": "Qiskit-Sabre-L0-decay"}


def main() -> None:
    circuit = next(e for e in expanded_set() if e["name"] == NAME)["build"]()
    hw = device(CAL)
    edge = lambda p: f"{min(p)}-{max(p)}"
    errors = [hw.err(u, v) for u, v in hw.edges]
    prepared = prepare_circuit(circuit)
    out = {"circuit": NAME, "calibration": CAL, "beta": BETA, "label": "SIMULATION",
           "two_qubit_gates": sum(len(i.qubits) == 2 for i in prepared.data),
           "own_swaps": sum(i.operation.name == "swap" for i in prepared.data),
           "device_median_error": statistics.median(errors), "device_worst_error": max(errors),
           "device_worst_coupler": edge(max(hw.edges, key=lambda e: hw.err(*e))), "routings": {}}
    for config, method in CONFIGS.items():
        res, _ = route(circuit, hw, method=method, region=False, beta=BETA, **BEFORE_V0_2)
        with open(f"results/expanded_matrix/config_{config}.csv", newline="", encoding="utf-8") as f:
            row = next(r for r in csv.DictReader(f) if (r["circuit"], r["calibration"]) == (NAME, str(CAL)))
        assert res.swaps == int(row["swaps"]) and abs(res.swap_cost - float(row["noise_cost"])) < 1e-5
        swaps = [edge(o[1:3]) for o in res.ops if o[0] == "swap"]
        used = Counter(swaps)
        out["routings"][method] = {
            "initial_layout": list(res.l2p_init), "final_layout": list(res.l2p_final),
            "swaps": res.swaps, "noise_weighted_cost": round(res.swap_cost, 6), "predicted_esp": round(res.esp, 6),
            "nodes_expanded": res.nodes_expanded, "unitary_check": res.unitary_check,
            "operations": [("SWAP " if o[0] == "swap" else "gate ") + edge(o[1:3] if o[0] == "swap" else o[2])
                           for o in res.ops if o[0] == "swap" or len(o[2]) == 2],
            "swaps_per_coupler": dict(sorted(used.items())),
            "gates_per_coupler": dict(sorted(Counter(edge(o[2]) for o in res.ops if o[0] == "gate" and len(o[2]) == 2).items())),
            "coupler_errors": {c: round(hw.err(*map(int, c.split("-"))), 6) for c in sorted(used)}}
    a, b = (Counter(out["routings"][m]["swaps_per_coupler"]) for m in CONFIGS.values())
    err = lambda c: hw.err(*map(int, c.split("-")))
    only = {"only_candor": dict(a - b), "only_sabre": dict(b - a), "shared_swaps": sum((a & b).values())}
    cost = lambda n: sum(k * (1 + BETA * err(c)) for c, k in n.items())
    n_a, n_b = sum((a - b).values()), sum((b - a).values())
    e_a, e_b = (sum(k * err(c) for c, k in n.items()) for n in (a - b, b - a))
    out["difference"] = {**only, "cost_only_candor": round(cost(a - b), 6), "cost_only_sabre": round(cost(b - a), 6),
                         "beta_at_which_costs_are_equal": round((n_a - n_b) / (e_b - e_a), 4)}
    with open(f"results/expanded_matrix/case_{NAME}.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1); f.write("\n")
    print(json.dumps({k: v for k, v in out.items() if k != "routings"}, indent=1))


if __name__ == "__main__":
    main()
