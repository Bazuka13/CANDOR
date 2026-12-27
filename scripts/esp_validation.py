"""Check three success predictors against density-matrix simulation (docs/ESP_VALIDATION.md, fixed before the run). SIMULATION ONLY.

Routes the held-out circuits with at most 8 qubits of the independent test set again, in six configurations, checks that SWAPs and
ESP equal the committed rows, and simulates every routed circuit exactly. The ESP of the project is not changed.

Writes results/esp_validation/: instances.csv, predictors.csv (bias and rank correlation), comparisons.csv (does the predictor get
the sign of our claims right?). Usage: python scripts/esp_validation.py [--workers 6]
"""
from __future__ import annotations

import argparse, csv, math, os, sys
from concurrent.futures import ProcessPoolExecutor
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
from qiskit.quantum_info import Operator, Statevector  # noqa: E402

from candor.circuit import CX_COUNT, prepare_circuit  # noqa: E402

OUT, MAX_QUBITS = "results/esp_validation", 8
# Seconds: one two-qubit gate, T1, T2. Medians of the snapshots FakeBrisbane (Eagle) and FakeFez (Heron); tests/test_esp_validation.py checks them.
TIMES = {"Eagle": (660e-9, 231.953e-6, 150.040e-6), "Heron": (84e-9, 144.855e-6, 87.951e-6)}
NOISES = ("gates only", "Pauli", "full")
# name -> (placement, router, beta or trials), as in scripts/run_fairness.py
CONFIGS = {"frozen": ("candor", "G", 10.0), "beta 0": ("candor", "G", 0.0), "scored placement": ("candor", "F", 10.0),
           "SABRE": ("sabre", "G", 5), "SABRE, own placement": ("sabre", "S", 5), "t|ket>": ("tket", "G", 10)}
COMPARISONS = (("scored placement - greedy placement", "scored placement", "frozen"), ("beta 10 - beta 0", "frozen", "beta 0"), ("CANDOR - SABRE, same placement", "frozen", "SABRE"),
               ("CANDOR - SABRE, each its own placement", "frozen", "SABRE, own placement"), ("CANDOR - t|ket>, same placement", "frozen", "t|ket>"))
PREDICTORS = (("a", "our ESP"), ("b", "register-wide"), ("c", "per qubit"))


def relaxation(t, t1, t2):
    """One qubit for a time t, as a tensor [i', j', i, j] on rho_ij. With t1 = inf only the phase is lost (a Pauli channel)."""
    s, decay, phase = np.zeros((2, 2, 2, 2)), math.exp(-t / t1), math.exp(-t / t2)
    s[0, 0, 0, 0], s[1, 1, 1, 1], s[0, 0, 1, 1] = 1, decay, 1 - decay
    s[0, 1, 0, 1] = s[1, 0, 1, 0] = phase
    return s


def on_one(u):
    return np.einsum("ab,cd->acbd", u, u.conj())


def depolarize_one(p):
    mixed = np.zeros((2, 2, 2, 2))
    for a in (0, 1):
        for b in (0, 1):
            mixed[a, a, b, b] = 0.5
    return (1 - p) * np.einsum("ab,cd->acbd", np.eye(2), np.eye(2)) + p * mixed


def after(second, first):
    return np.einsum("abcd,cdef->abef", second, first)


def schedule(routed):
    """[(operation, device qubits, number of two-qubit gates, start, end)] as soon as possible, in units of one two-qubit gate, and the total."""
    free, out = {}, []
    for inst in routed.data:
        name, where = inst.operation.name, tuple(routed.find_bit(q).index for q in inst.qubits)
        if name in ("barrier", "measure"):
            continue
        gates = 0 if len(where) == 1 else 3 if name == "swap" else CX_COUNT.get(name, 2)
        start = max(free.get(p, 0) for p in where)
        out.append((inst.operation, where, gates, start, start + gates))
        free.update({p: start + gates for p in where})
    return out, max(free.values(), default=0)


def simulate(routed, l2p_init, l2p_final, error, times, noise):
    """The noisy final state of the logical qubits, as a 2^n x 2^n matrix in Qiskit's order.

    `error(u, v)` is the coupler's average gate error. SWAPs are followed: a depolarizing channel commutes with the gates on its
    qubits, so three noisy gates are the SWAP and one stronger channel, and an empty partner only leaves its share on the qubit that moves.
    """
    n, (gate_time, t1, t2) = len(l2p_init), times
    t1 = math.inf if noise == "Pauli" else t1
    steps, total = schedule(routed)
    idle = (lambda t: relaxation(t * gate_time, t1, t2)) if noise != "gates only" else (lambda t: on_one(np.eye(2)))
    rho = np.zeros((2,) * (2 * n), complex)
    rho[(0,) * (2 * n)] = 1
    held, waiting, since = {p: q for q, p in enumerate(l2p_init)}, [on_one(np.eye(2)) for _ in range(n)], [0] * n
    for op, where, gates, start, end in steps:
        if len(where) == 1:
            q = held[where[0]]
            waiting[q] = after(on_one(Operator(op).data), waiting[q])
            continue
        p = min(4 * error(*where) / 3, 15 / 16)
        p, here = 1 - (1 - p) ** gates, [held.get(w) for w in where]
        for q in here:
            if q is not None:
                waiting[q], since[q] = after(idle(start - since[q]), waiting[q]), end
        if op.name == "swap":
            held = {w: q for w, q in held.items() if w not in where} | {w: q for w, q in zip(where[::-1], here) if q is not None}
            if None in here:
                for q in (q for q in here if q is not None):
                    waiting[q] = after(idle(gates), after(depolarize_one(p), waiting[q]))
                continue
            u = np.eye(4).reshape(2, 2, 2, 2)                 # the contents have moved, so nothing else happens to them
        else:
            u = Operator(op).data.reshape(2, 2, 2, 2).transpose(1, 0, 3, 2)      # Qiskit writes the second qubit first
        a, b = here
        gate = np.einsum("abcd,efgh->abefcdgh", u, u.conj())  # [a' b' | a'* b'* | a b | a* b*]
        mixed = np.einsum("ae,bf,cg,dh->abefcdgh", *(np.eye(2),) * 4) / 4
        s = (1 - p) * gate + p * np.einsum("abefcdgh,cdghijkl->abefijkl", mixed, gate)
        s = np.einsum("abefcdgh,cgik,dhjl->abefijkl", s, waiting[a], waiting[b])
        rest = idle(gates)
        s = np.einsum("aeAE,bfBF,ABEFijkl->abefijkl", rest, rest, s)
        waiting[a] = waiting[b] = on_one(np.eye(2))
        axes = [a, b, n + a, n + b]
        rho = np.moveaxis(np.tensordot(s, rho, axes=([4, 5, 6, 7], axes)), [0, 1, 2, 3], axes)
    for q in range(n):
        s = after(idle(total - since[q]), waiting[q])
        rho = np.moveaxis(np.tensordot(s, rho, axes=([2, 3], [q, n + q])), [0, 1], [q, n + q])
    order = [held[p] for p in l2p_final[:n]][::-1]            # logical qubit n-1 first, as Qiskit numbers states
    return rho.transpose(order + [n + q for q in order]).reshape(2 ** n, 2 ** n), total


def score(circuit, rho):
    """Fidelity with the ideal state, and Hellinger fidelity of the output distributions (exact, no shots)."""
    psi = Statevector(circuit).data
    return float((psi.conj() @ rho @ psi).real), float(np.sqrt(np.abs(psi) ** 2 * np.clip(np.diag(rho).real, 0, None)).sum() ** 2)


def predictors(esp, total, n, times):
    gate_time, _, t2 = times
    kept = math.exp(-total * gate_time / t2)
    return dict(a=esp, b=esp * kept, c=esp * ((1 + kept) / 2) ** n)


def routed_by(router, placement, effort, circuit, hw):
    from candor.pipeline import build_routed_circuit
    from scripts import run_fairness as run
    layout = run.place(placement, circuit, hw)
    if router == "candor":
        res, info, _ = run.candor_search(circuit, hw, layout, effort, old_rule=False)
        return res, build_routed_circuit(res, info)
    res, info = run.baseline(router, circuit, hw, layout, effort)
    return res, info["routed_qc"]


def committed_rows():
    """(configuration, circuit, calibration) -> the row of the test-set run."""
    out = {}
    for router in ("candor", "sabre", "tket"):
        with open(f"results/fairness/independent_{router}.csv", newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                for name, (who, placement, effort) in CONFIGS.items():
                    setting = {"candor": "k=100", "sabre": f"trials={effort}", "tket": f"lookahead={effort}"}[who]
                    if (r["router"], r["placement"], r["setting"]) == (who, placement, setting) and (who != "candor" or float(r["beta"]) == effort):
                        out[name, r["circuit"], int(r["calibration"])] = r
    return out


def job(index, cal, expected):
    from scripts.independent_set import independent_set
    from scripts.week3_common import device
    entry, hw, rows = independent_set()[index], device(cal), []
    circuit = prepare_circuit(entry["build"]())
    for name, (router, placement, effort) in CONFIGS.items():
        res, routed = routed_by(router, placement, effort, circuit, hw)
        if (str(res.swaps), res.l2p_init) != (expected[name]["swaps"], tuple(map(int, expected[name]["layout"].split(",")))) or abs(res.esp - float(expected[name]["esp"])) > 1e-9:
            raise SystemExit(f"{entry['name']}, {name}: not the route of the test-set run")
        for device_times, times in TIMES.items():
            for noise in NOISES:
                if noise == "gates only" and device_times != "Eagle":
                    continue                                  # does not depend on the times
                rho, total = simulate(routed, res.l2p_init, res.l2p_final, hw.err, times, noise)
                if abs(np.trace(rho) - 1) > 1e-9:
                    raise SystemExit(f"{entry['name']}, {name}: trace {np.trace(rho)}")
                state, output = score(circuit, rho)
                rows.append(dict(circuit=entry["name"], family=entry["family"], n_qubits=entry["n"], calibration=cal, configuration=name, times=device_times, noise=noise, swaps=res.swaps,
                                 duration_gates=total, simulated_fidelity=round(state, 9), simulated_hellinger=round(output, 9),
                                 **{f"predictor_{k}": round(v, 9) for k, v in predictors(res.esp, total, entry["n"], times).items()}))
    return rows


def analyse(rows):
    from scipy.stats import spearmanr
    from scripts.analyse_fairness import interval
    summary, compared = [], []
    for times, noise in dict.fromkeys((r["times"], r["noise"]) for r in rows):
        cell = [r for r in rows if (r["times"], r["noise"]) == (times, noise)]
        for family in ("all", "qaoa", "random"):
            mine = [r for r in cell if family in ("all", r["family"])]
            truth = np.array([r["simulated_fidelity"] for r in mine])
            for key, name in PREDICTORS:
                p = np.array([r[f"predictor_{key}"] for r in mine])
                gap = p - truth
                summary.append(dict(times=times, noise=noise, family=family, predictor=name, instances=len(mine), optimistic_share=round(float((gap > 1e-9).mean()), 4),
                                    mean_signed_error=round(float(gap.mean()), 6), largest_signed_error=round(float(gap[np.abs(gap).argmax()]), 6), most_optimistic=round(float(gap.max()), 6), most_pessimistic=round(float(gap.min()), 6),
                                    spearman=round(float(spearmanr(p, truth)[0]), 6), spearman_with_hellinger=round(float(spearmanr(p, [r["simulated_hellinger"] for r in mine])[0]), 6)))
        found = {(r["configuration"], r["circuit"], r["calibration"]): r for r in cell}
        for label, a, b in COMPARISONS:
            for family in ("all", "qaoa", "random"):
                keys = sorted({(r["circuit"], r["calibration"]) for r in cell if family in ("all", r["family"])})
                diff = lambda column: [(k, found[(a, *k)][column] - found[(b, *k)][column]) for k in keys]
                group, row = {k: k[0] for k in keys}, dict(times=times, noise=noise, comparison=label, family=family, pairs=len(keys))
                truth = dict(diff("simulated_fidelity"))
                for column, name in (("simulated_fidelity", "simulated"), ("simulated_hellinger", "simulated_hellinger"), *((f"predictor_{k}", f"predictor_{k}") for k, _ in PREDICTORS)):
                    row.update({f"{name}_mean{e}": round(v, 6) for e, v in zip(("", "_low", "_high"), interval(diff(column), group))})
                for key, _ in PREDICTORS:
                    moved = [(v, truth[k]) for k, v in diff(f"predictor_{key}") if abs(v) > 1e-12 and abs(truth[k]) > 1e-12]
                    row.update({f"differ_{key}": len(moved), f"same_sign_{key}": sum(v * t > 0 for v, t in moved)})
                compared.append(row)
    return summary, compared


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=6); args = ap.parse_args()
    from scripts.independent_set import check_against_committed, independent_set
    from scripts.week3_common import write_csv
    check_against_committed()
    expected = committed_rows()
    todo = [(i, cal, {c: expected[c, e["name"], cal] for c in CONFIGS}) for cal in (4, 5) for i, e in enumerate(independent_set()) if e["family"] in ("qaoa", "random") and e["n"] <= MAX_QUBITS]
    with ProcessPoolExecutor(args.workers) as pool:
        rows = [r for part in pool.map(job, *zip(*todo), chunksize=2) for r in part]
    summary, compared = analyse(rows)
    write_csv(f"{OUT}/instances.csv", rows), write_csv(f"{OUT}/predictors.csv", summary), write_csv(f"{OUT}/comparisons.csv", compared)
    print(f"{len(todo)} circuit-calibration pairs, {len(todo) * len(CONFIGS)} instances, {len(rows)} simulations; every route equals the test-set run")


if __name__ == "__main__":
    main()
