"""Placement against routing on two real calibrations (docs/REAL_CALIBRATION.md). SIMULATION with error rates reported by IBM. No account is used.

Writes results/real_calibration/: rows.csv, comparisons.csv, ratio.csv, error_share.csv.
Usage: python scripts/real_calibration.py [--workers 6]        (--analyse-only reads rows.csv)
"""
from __future__ import annotations

import argparse, csv, json, math, os, sys, time, warnings
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import lru_cache
from statistics import median
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import numpy as np  # noqa: E402

OUT, PLAN = "results/real_calibration", "docs/REAL_CALIBRATION.md"
DEVICES = {"ibm_fez": "FakeFez", "ibm_kingston": "FakeKingston"}
# name -> (router, placement, beta or effort), as in scripts/run_fairness.py
CONFIGS = {"frozen": ("candor", "G", 10.0), "beta 0": ("candor", "G", 0.0), "scored": ("candor", "F", 10.0), "scored without errors": ("candor", "U", 10.0), "from SABRE's": ("candor", "S", 10.0),
           "SABRE": ("sabre", "G", 5), "SABRE, own placement": ("sabre", "S", 5), "t|ket>": ("tket", "G", 10)}
COMPARISONS = (("placement", "scored - greedy placement", "scored", "frozen"), ("placement", "scored with - without error rates", "scored", "scored without errors"), ("routing", "beta 10 - beta 0", "frozen", "beta 0"),
               ("layout", "CANDOR - SABRE, both from CANDOR's placement", "frozen", "SABRE"), ("layout", "CANDOR - SABRE, both from SABRE's placement", "from SABRE's", "SABRE, own placement"),
               ("layout", "CANDOR - SABRE, each its own placement", "frozen", "SABRE, own placement"), ("layout", "CANDOR - t|ket>, both from CANDOR's placement", "frozen", "t|ket>"))
METRICS = ("swaps", "esp", "state_fidelity")
FAMILIES = (("qaoa+random", ("qaoa", "random")), ("qaoa", ("qaoa",)), ("random", ("random",)))


@lru_cache(maxsize=None)
def device(name):
    """The device as the hardware scripts see it, and the median times of one two-qubit gate, T1 and T2."""
    import qiskit_ibm_runtime.fake_provider as fake
    from hw3_run import usable_device
    warnings.filterwarnings("ignore")
    backend = getattr(fake, DEVICES[name])()
    hw, _ = usable_device(backend)
    if hw.synthetic_noise:
        raise SystemExit(f"{name}: not a measured calibration")
    gates, qubits = backend.target["cz"].values(), backend.target.qubit_properties
    return hw, (median(p.duration for p in gates if p and p.duration), median(q.t1 for q in qubits if q.t1), median(q.t2 for q in qubits if q.t2))


def job(index, name):
    from qiskit.quantum_info import Statevector
    from candor.circuit import prepare_circuit
    from candor.pipeline import build_routed_circuit
    from scripts import run_fairness as run
    from scripts.esp_validation import simulate
    entry, (hw, times) = run.circuits("independent")[index], device(name)
    circuit, expected = prepare_circuit(entry["build"]()), run.reference("independent", index)
    described, psi, layouts, rows = run.describe("independent", index, name, entry, circuit), Statevector(circuit).data, {}, []
    for config, (router, placement, effort) in CONFIGS.items():
        layout = layouts[placement] = layouts.get(placement) or run.place(placement, circuit, hw)
        if router == "candor":
            res, info, _ = run.candor_search(circuit, hw, layout, effort, old_rule=False)
            routed = build_routed_circuit(res, info)
        else:
            res, info = run.baseline(router, circuit, hw, layout, effort)
            routed = info["routed_qc"]
            if tuple(res.l2p_init) != tuple(layout):
                raise SystemExit(f"{router} did not keep the placement")
        checks = run.check(circuit, routed, hw, res, router, expected)
        rho, duration = simulate(routed, res.l2p_init, res.l2p_final, hw.err, times, "full")
        rows.append(dict({k: described[k] for k in ("circuit", "family", "n_qubits", "group", "n_2q", "trivial")}, device=name, configuration=config, fallback=bool(res.fallback), swaps=res.swaps, esp=round(res.esp, 10),
                         state_fidelity=round(float((psi.conj() @ rho @ psi).real), 9), duration_gates=duration, layout=" ".join(str(hw.origin[p]) for p in res.l2p_init), **checks))
    return rows


def analyse(rows):
    from scripts.analyse_fairness import interval, ratio
    data = {(r["configuration"], r["circuit"], r["device"]): r for r in rows}
    compared, ratios, shares = [], [], []
    for where in ("both devices", *DEVICES):
        for family, members in FAMILIES:
            keys = sorted({(r["circuit"], r["device"]) for r in rows if where in ("both devices", r["device"]) and r["family"] in members})
            group = {k: data["frozen", *k]["group"] for k in keys}
            diff = lambda a, b, metric: [(k, float(data[a, *k][metric]) - float(data[b, *k][metric])) for k in keys]
            for question, label, a, b in COMPARISONS:
                row = dict(question=question, comparison=label, device=where, family=family, pairs=len(keys))
                for m in METRICS:
                    d = diff(a, b, m)
                    row.update({f"{m}_mean{e}": round(v, 6) for e, v in zip(("", "_low", "_high"), interval(d, group))})
                    better = sum((v < 0) if m == "swaps" else v > 1e-9 for _, v in d)
                    ties = sum(v == 0 if m == "swaps" else abs(v) <= 1e-9 for _, v in d)
                    row.update({f"{m}_wins": better, f"{m}_ties": ties, f"{m}_losses": len(d) - better - ties})
                compared.append(row)
            for m in METRICS[1:]:
                top, bottom = diff("scored", "frozen", m), diff("frozen", "beta 0", m)
                routing, found = interval(bottom, group), ratio(top, bottom, group, open_ended=True)
                ratios.append(dict(device=where, family=family, pairs=len(keys), measure=m, placement_gain=round(float(np.mean([v for _, v in top])), 6), routing_gain=round(routing[0], 6), routing_gain_low=round(routing[1], 6), routing_gain_high=round(routing[2], 6),
                                   routing_gain_above_zero=routing[1] > 0, **{f"ratio{e}": "" if v is None else round(v, 4) for e, v in zip(("", "_low", "_high"), found)}))
            errors = {c: sum(-math.log(float(data[c, *k]["esp"])) for k in keys) for c in ("frozen", "scored", "beta 0")}
            shares.append(share_row(where, family, len(keys), errors, [data["frozen", *k] for k in keys]))
    return compared, ratios, shares


def share_row(where, family, pairs, errors, frozen):
    return dict(device=where, family=family, pairs=pairs, mean_esp_frozen=round(float(np.mean([float(r["esp"]) for r in frozen])), 6), expected_errors_frozen=round(errors["frozen"] / pairs, 6), expected_errors_scored=round(errors["scored"] / pairs, 6),
                expected_errors_beta0=round(errors["beta 0"] / pairs, 6), share_removed_by_placement=round(1 - errors["scored"] / errors["frozen"], 6), share_removed_by_routing=round(1 - errors["frozen"] / errors["beta 0"], 6))


def synthetic_shares():
    """The same shares on the synthetic device, from the committed rows of the independent test set."""
    with open("results/fairness/independent_candor.csv", newline="", encoding="utf-8") as f:
        rows = {(r["placement"], r["beta"], r["circuit"], r["calibration"]): r for r in csv.DictReader(f) if r["setting"] == "k=100"}
    out = []
    for family, members in FAMILIES:
        keys = sorted({k[2:] for k, r in rows.items() if r["family"] in members})
        errors = {c: sum(-math.log(float(rows[p, b, *k]["esp"])) for k in keys) for c, p, b in (("frozen", "G", "10.0"), ("scored", "F", "10.0"), ("beta 0", "G", "0.0"))}
        out.append(share_row("synthetic device", family, len(keys), errors, [rows["G", "10.0", *k] for k in keys]))
    return out


def device_rows():
    """How far apart the coupler errors are: the reason the plan gives for the different gains."""
    from scripts.week3_common import device as synthetic
    found = {f"synthetic device, calibration {c}": synthetic(c) for c in (4, 5)} | {f"{n}, snapshot": device(n)[0] for n in DEVICES}
    out = []
    for name, hw in found.items():
        e = np.array([hw.err(*c) for c in hw.edges])
        out.append(dict(device=name, qubits=hw.n, couplers=len(e), median_error=round(float(np.median(e)), 6), mean_error=round(float(e.mean()), 6), tenth_percentile=round(float(np.percentile(e, 10)), 6), ninetieth_percentile=round(float(np.percentile(e, 90)), 6),
                        spread_90_over_10=round(float(np.percentile(e, 90) / np.percentile(e, 10)), 3)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--analyse-only", action="store_true")
    args = ap.parse_args()
    from scripts import run_fairness as run
    from scripts.week3_common import write_csv
    path, partial = f"{OUT}/rows.csv", f"{OUT}/rows_partial.jsonl"
    if args.analyse_only:
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    else:
        if os.path.exists(path):
            raise SystemExit(f"REFUSED: {path} exists")
        for needed in (PLAN, "results/independent_set/seed_list.csv", "candor"):
            if not run.committed(needed):
                raise SystemExit(f"REFUSED: {needed} is not committed")
        run.SETS["independent"][2]()
        todo, done, t0 = [(i, d) for d in DEVICES for i, e in enumerate(run.circuits("independent")) if e["family"] in ("qaoa", "random")], {}, time.perf_counter()
        os.makedirs(OUT, exist_ok=True)
        if os.path.exists(partial):
            with open(partial, encoding="utf-8") as f:
                done = {tuple(k): r for k, r in map(json.loads, f)}
        with open(partial, "a", encoding="utf-8") as f, ProcessPoolExecutor(args.workers) as pool:
            waiting = {pool.submit(job, *t): t for t in todo if t not in done}
            for n, future in enumerate(as_completed(waiting), 1):
                done[waiting[future]] = future.result()
                f.write(json.dumps([waiting[future], future.result()]) + "\n"); f.flush()
                if n % 50 == 0:
                    print(f"  {n}/{len(waiting)} after {time.perf_counter() - t0:.0f} s", flush=True)
        rows = [r for t in todo for r in done[t]]
        write_csv(path, rows)
        os.remove(partial)
        print(f"{path}: {len(rows)} rows, all checked, after {time.perf_counter() - t0:.0f} s")
        return
    compared, ratios, shares = analyse(rows)
    write_csv(f"{OUT}/comparisons.csv", compared), write_csv(f"{OUT}/ratio.csv", ratios), write_csv(f"{OUT}/error_share.csv", shares + synthetic_shares()), write_csv(f"{OUT}/devices.csv", device_rows())


if __name__ == "__main__":
    main()
