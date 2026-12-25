"""Noisy simulation of the benchmark-set circuits of 8 qubits or fewer. SIMULATION ONLY.

For every benchmark-set circuit with n <= 8, on both calibration samples, routes with CANDOR
(`A*-noise+comm`) and SABRE (`Qiskit-Sabre`, fair protocol: level 0, same initial layout) using the
same settings as results/week3/benchmark_set.csv (scripts/week3_common.run_one), then reports two
DIFFERENT quantities, never combined:

  esp_MODEL               estimated success probability from CANDOR's analytic noise model:
                          product of (1 - e) over two-qubit gates, e = coupler error. A model
                          prediction, computed without simulating anything.
  hellinger_SIMULATION    Hellinger fidelity between the ideal output distribution and a Qiskit Aer
                          noisy simulation (8,192 shots, seed 7) with two-qubit depolarising noise
                          p = 4e/3 per coupler: the corrected convention, where e is the average
                          gate error (candor/quantum_eval.py, tests/test_noise_convention.py).

Neither is a hardware result. Hellinger fidelity cannot discriminate routers when the ideal output
is close to uniform (KNOWN_ISSUES K-25), so `uniform_vs_ideal_F` is reported for every circuit:
the closer it is to 1, the less the Hellinger column means.

A* rows that ended in GREEDY FALLBACK get the model ESP only; their Hellinger column is left empty
and marked "not simulated". They are not A* results (and are excluded from the router comparison
anyway), and a greedy route can wander far from the circuit's qubits: one touched 21 physical qubits
for an 8-qubit circuit, which is a 21-qubit noisy simulation at 8,192 shots. Rule fixed on 19 Dec
after the first run stalled on that row; it applies to every fallback row on both calibrations.

Consistency check: every rerouted SWAP count must equal the frozen benchmark_set.csv value, or the
script stops.

Outputs: results/week3/noisy_simulation.csv (rows) and results/week3/noisy_simulation_summary.csv.

    python scripts/noisy_simulation.py
"""

from __future__ import annotations

import csv
import io
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from qiskit.quantum_info import Statevector, hellinger_fidelity  # noqa: E402

from candor.pipeline import BEFORE_V0_2, build_routed_circuit, canonical_method_name, route  # noqa: E402
from candor.quantum_eval import FidelityUnavailable, noisy_fidelity  # noqa: E402
from correct_sabre_swaps import corrected  # noqa: E402
from week3_common import BETA, CALIBRATION_SEEDS, MAX_NODES, benchmark_set, device  # noqa: E402

MAX_QUBITS = 8
ROUTERS = ("A*-noise+comm", "Qiskit-Sabre")
SHOTS, SEED = 8192, 7
FROZEN = os.path.join("results", "week3", "benchmark_set.csv")
OUT = os.path.join("results", "week3", "noisy_simulation.csv")
OUT_SUM = os.path.join("results", "week3", "noisy_simulation_summary.csv")


def _uniform_vs_ideal(circ) -> float:
    ideal = Statevector(circ.remove_final_measurements(inplace=False)).probabilities_dict()
    n = circ.num_qubits
    return float(hellinger_fidelity(ideal, {format(i, f"0{n}b"): 1.0 for i in range(2 ** n)}))


def _write(path, rows):
    cols = list(dict.fromkeys(k for r in rows for k in r))
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    # FROZEN predates the 24 December 2026 rename, so its method labels are mapped
    # onto the current names rather than the file being rewritten (D-42).
    frozen = {(r["circuit"], r["calibration"], canonical_method_name(r["method"])): r
              for r in csv.DictReader(io.open(FROZEN, encoding="utf-8"))}
    entries = [e for e in benchmark_set() if e["build"]().num_qubits <= MAX_QUBITS]
    rows = []
    for cal in CALIBRATION_SEEDS:
        hw = device(cal)
        for e in entries:
            circ = e["build"]()
            if circ.num_qubits > MAX_QUBITS:
                raise SystemExit(f"{e['name']} has {circ.num_qubits} qubits")
            f_unif = _uniform_vs_ideal(circ)
            for method in ROUTERS:
                res, info = route(circ, hw, method=method, region=False, beta=BETA,
                                  max_nodes=MAX_NODES, verify=True, measure_memory=False, **BEFORE_V0_2)
                ref = frozen[(e["name"], str(cal), method)]
                # The frozen file predates the K-32 fix, so correct its SABRE counts first.
                expected = int(float(corrected(ref)["swaps"])) if res.success else None
                if res.success and res.swaps != expected:
                    raise SystemExit(f"{e['name']} cal{cal} {method}: {res.swaps} SWAPs, "
                                     f"frozen file has {expected}")
                row = dict(circuit=e["name"], family=e["family"], n_qubits=circ.num_qubits,
                           calibration=cal, method=method, ok=res.success,
                           fallback=bool(res.fallback), swaps=res.swaps if res.success else None,
                           uniform_vs_ideal_F=round(f_unif, 4))
                if not res.success:
                    row.update(esp_MODEL=None, hellinger_SIMULATION=None, note=res.note)
                    rows.append(row)
                    continue
                if res.fallback:
                    row.update(esp_MODEL=round(res.esp, 6), hellinger_SIMULATION=None,
                               note="Hellinger not simulated: greedy fallback, not an A* result")
                    rows.append(row)
                    print(f"cal{cal} {e['name']:14s} {method:14s} swaps={res.swaps} fb=True  "
                          f"ESP(model)={res.esp:.4f} Hellinger(sim)=not simulated", flush=True)
                    continue
                try:
                    h = noisy_fidelity(circ, build_routed_circuit(res, info), res.l2p_final,
                                       info["hw"], shots=SHOTS, seed=SEED)
                    note = ""
                except FidelityUnavailable as ex:
                    h, note = None, f"unavailable: {ex}"
                row.update(esp_MODEL=round(res.esp, 6),
                           hellinger_SIMULATION=None if h is None else round(h, 6), note=note)
                rows.append(row)
                print(f"cal{cal} {e['name']:14s} {method:14s} swaps={res.swaps} fb={res.fallback!s:5s} "
                      f"ESP(model)={res.esp:.4f} Hellinger(sim)={h}", flush=True)
    for r in rows:
        r["label"] = ("SIMULATION, not hardware. esp_MODEL = analytic model prediction; "
                      "hellinger_SIMULATION = Aer noisy simulation, p = 4e/3.")
    _write(OUT, rows)

    # Paired summary: CANDOR minus SABRE, completed A* only (fallback rows are not A* results).
    by = {}
    for r in rows:
        by.setdefault((r["circuit"], r["calibration"]), {})[r["method"]] = r
    pairs = [(m["A*-noise+comm"], m["Qiskit-Sabre"]) for m in by.values()
             if all(k in m and m[k]["ok"] for k in ROUTERS)]
    summ = []
    for label, keep in (("completed A* only", lambda q: not q["fallback"]),
                        ("A* fallback rows only (greedy completion)", lambda q: q["fallback"])):
        sel = [(q, s) for q, s in pairs if keep(q)]
        for metric in ("esp_MODEL", "hellinger_SIMULATION"):
            d = [q[metric] - s[metric] for q, s in sel
                 if q[metric] is not None and s[metric] is not None]
            summ.append(dict(
                subset=label, metric=metric, pairs=len(d),
                # `qroute_higher` keeps its old spelling here and below: it is a column
                # name in the frozen results/week3/noisy_simulation_summary.csv (D-42).
                qroute_higher=sum(x > 0 for x in d), equal=sum(x == 0 for x in d),
                sabre_higher=sum(x < 0 for x in d),
                median_difference=round(float(np.median(d)), 6) if d else "",
                min_difference=round(float(min(d)), 6) if d else "",
                max_difference=round(float(max(d)), 6) if d else "",
                note=("CANDOR minus SABRE, per (circuit, calibration). SIMULATION. "
                      + ("Model prediction." if metric == "esp_MODEL" else
                         "Aer noisy simulation; insensitive where uniform_vs_ideal_F is high (K-25)."))))
    disc = [(q, s) for q, s in pairs if not q["fallback"] and q["uniform_vs_ideal_F"] < 0.9]
    d = [q["hellinger_SIMULATION"] - s["hellinger_SIMULATION"] for q, s in disc]
    summ.append(dict(subset="completed A* only, uniform_vs_ideal_F < 0.9 (Hellinger can discriminate)",
                     metric="hellinger_SIMULATION", pairs=len(d),
                     qroute_higher=sum(x > 0 for x in d), equal=sum(x == 0 for x in d),
                     sabre_higher=sum(x < 0 for x in d),
                     median_difference=round(float(np.median(d)), 6) if d else "",
                     min_difference=round(float(min(d)), 6) if d else "",
                     max_difference=round(float(max(d)), 6) if d else "",
                     note="Same threshold as hardware rule D-33 rule 3. SIMULATION."))
    agree = [(q, s) for q, s in pairs if not q["fallback"]]
    summ.append(dict(subset="completed A* only", metric="ESP and Hellinger agree on which router is higher",
                     pairs=len(agree),
                     qroute_higher=sum((q["esp_MODEL"] > s["esp_MODEL"]) == (q["hellinger_SIMULATION"] > s["hellinger_SIMULATION"])
                                       for q, s in agree),
                     note="qroute_higher column here = number of pairs where the two metrics agree in sign."))
    _write(OUT_SUM, summ)
    for s in summ:
        print(s)
    print(f"wrote {OUT} ({len(rows)} rows) and {OUT_SUM}")


if __name__ == "__main__":
    main()
