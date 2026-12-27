"""Power calculation for the third hardware series (docs/HARDWARE_PREREG_V3.md, section 10). SIMULATION and stored data only.

Three questions, answered before the design is fixed:
  1. How much does the Hellinger fidelity of one circuit scatter at 4,000 shots, for each width?
  2. How large are the two effects in Hellinger fidelity, on the device the job would run on? The published gains (+0.1444 ESP for the
     placement, +0.0203 for beta) belong to the synthetic calibration, whose couplers are worse than those of ibm_fez.
  3. How many circuits and shots does each effect need?

Every QAOA circuit of the independent test set is routed on two Heron snapshots with the greedy and the scored placement (beta = 10) and with
beta = 0, and simulated exactly with coupler errors, T1, T2 and readout errors (scripts/esp_validation.py). The scatter between runs beyond
shot noise comes from the three hardware days in results/hardware/. No account is used and nothing is submitted.

Writes results/hardware_v3/power_circuits.csv and power.json. Usage: python scripts/hw3_power.py [--workers 6]
"""
from __future__ import annotations

import argparse, csv, json, math, os, sys, warnings
from concurrent.futures import ProcessPoolExecutor
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

DIR, SHOTS, RESAMPLES, SEED = "results/hardware_v3", 4000, 400, 20270102
SNAPSHOTS = ("FakeFez", "FakeKingston")                        # median CZ error 0.0039 (2025) and 0.0018 (2026). ibm_fez reported about 0.0025 in December 2026
ARMS = {"greedy": ("G", 10.0), "scored": ("F", 10.0), "beta0": ("G", 0.0)}
DETECT = 1.959964 + 0.841621                                  # two-sided 5% test, 80% power


def snapshot(name):
    import qiskit_ibm_runtime.fake_provider as fake
    from hw3_run import usable_device
    backend = getattr(fake, name)()
    hw, _ = usable_device(backend)
    readout = [backend.target["measure"][(hw.origin[p],)].error for p in range(hw.n)]
    return hw, readout


def read_out(probabilities, errors):
    """Flip every bit with its qubit's readout error. `errors[q]` belongs to logical qubit q, the q-th bit from the right."""
    n = len(errors)
    p = probabilities.reshape((2,) * n)
    for q, e in enumerate(errors):
        axis = n - 1 - q
        p = (1 - e) * p + e * np.flip(p, axis)
    return p.ravel()


def job(index, name):
    from qiskit.quantum_info import Statevector
    from candor.circuit import prepare_circuit
    from scripts.esp_validation import TIMES, routed_by, simulate
    from scripts.independent_set import independent_set
    warnings.filterwarnings("ignore")
    entry, (hw, readout) = independent_set()[index], snapshot(name)
    circuit = prepare_circuit(entry["build"]())
    ideal = np.abs(Statevector(circuit).data) ** 2
    root, rng, rows = np.sqrt(ideal), np.random.default_rng([SEED, index]), []
    for arm, (placement, beta) in ARMS.items():
        res, routed = routed_by("candor", placement, beta, circuit, hw)
        rho, total = simulate(routed, res.l2p_init, res.l2p_final, hw.err, TIMES["Heron"], "full")
        noisy = read_out(np.clip(np.diag(rho).real, 0, None), [readout[p] for p in res.l2p_final])
        noisy /= noisy.sum()
        sampled = np.sqrt(rng.multinomial(SHOTS, noisy, size=RESAMPLES) / SHOTS) @ root
        rows.append(dict(snapshot=name, circuit=entry["name"], kind=entry["kind"], n_qubits=entry["n"], arm=arm, fallback=bool(res.fallback), swaps=res.swaps, layout=" ".join(str(hw.origin[p]) for p in res.l2p_init),
                         predicted_esp=round(res.esp, 6), state_fidelity=round(float((Statevector(circuit).data.conj() @ rho @ Statevector(circuit).data).real), 6), hellinger=round(float((np.sqrt(noisy) @ root) ** 2), 6),
                         shot_noise_se=round(float((sampled ** 2).std(ddof=1)), 6), uniform_vs_ideal_F=round(float((root.sum() / 2 ** (entry["n"] / 2)) ** 2), 4)))
    return rows


def excess_variance():
    """Variance of one circuit's router difference between hardware jobs, beyond shot noise. From the day-to-day changes on record.

    With every circuit, and without rand_7_s1006, which collapsed on day 3 for both routers (docs/HARDWARE_LOG.md).
    """
    found = []
    for path in ("day1_vs_day2_hardware", "day2_vs_day3_hardware"):
        with open(f"results/hardware/{path}.csv", newline="", encoding="utf-8") as f:
            found += [(r["circuit"], float(r["change_b_minus_a"]), float(r["change_se"])) for r in csv.DictReader(f) if " minus " in r["quantity"] and r["circuit"] != "ALL"]
    variance = lambda rows: max(0.0, float(np.mean([(c * c - se * se) / 2 for _, c, se in rows])))
    return variance(found), variance([r for r in found if r[0] != "rand_7_s1006"]), len(found)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=6); args = ap.parse_args()
    from scripts.independent_set import independent_set
    from scripts.week3_common import write_csv
    todo = [(i, s) for s in SNAPSHOTS for i, e in enumerate(independent_set()) if e["family"] == "qaoa"]
    with ProcessPoolExecutor(args.workers) as pool:
        rows = [r for part in pool.map(job, *zip(*todo), chunksize=2) for r in part]
    write_csv(f"{DIR}/power_circuits.csv", rows)
    worst, between, changes = excess_variance()
    by = {(r["snapshot"], r["circuit"], r["arm"]): r for r in rows}
    out = dict(shots=SHOTS, test="two-sided 5%, 80% power", detect_factor=round(DETECT, 4), between_jobs_sd_beyond_shot_noise=round(math.sqrt(between), 6), between_jobs_sd_with_the_collapsed_circuit=round(math.sqrt(worst), 6), from_day_to_day_changes=changes, widths={}, effects=[])
    for n in sorted({r["n_qubits"] for r in rows}):
        se = float(np.mean([r["shot_noise_se"] for r in rows if r["n_qubits"] == n and r["snapshot"] == SNAPSHOTS[0]]))
        out["widths"][n] = dict(shot_noise_se_of_one_fidelity=round(se, 5), se_of_one_difference=round(se * 2 ** 0.5, 5), detectable_in_one_pair=round(DETECT * se * 2 ** 0.5, 5))
    for name in SNAPSHOTS:
        for label, a, b in (("placement: scored - greedy", "scored", "greedy"), ("routing: beta 10 - beta 0", "greedy", "beta0")):
            pairs = [(by[name, c, a], by[name, c, b]) for c in dict.fromkeys(r["circuit"] for r in rows)]
            d = lambda column: np.array([x[column] - y[column] for x, y in pairs])
            effect, esp = d("hellinger"), d("predicted_esp")
            shot = float(np.mean([x["shot_noise_se"] ** 2 + y["shot_noise_se"] ** 2 for x, y in pairs]))
            spread, floor = float(effect.var(ddof=1)), between + float(effect.var(ddof=1))
            mean = float(effect.mean())
            detectable = {str(k): round(DETECT * math.sqrt((shot + floor) / k), 5) for k in (4, 8, 12, 16, 24, 36, 48)}
            with_a_collapse = {str(k): round(DETECT * math.sqrt((shot + floor - between + worst) / k), 5) for k in (4, 8, 12, 16, 24, 36, 48)}
            needed = DETECT ** 2 * (shot + floor) / mean ** 2 if mean else math.inf
            out["effects"].append(dict(snapshot=name, comparison=label, circuits=len(pairs), same_circuit_executed=sum(x["layout"] == y["layout"] and x["swaps"] == y["swaps"] and x["predicted_esp"] == y["predicted_esp"] for x, y in pairs),
                                       mean_esp_difference=round(float(esp.mean()), 6), mean_state_fidelity_difference=round(float(d("state_fidelity").mean()), 6), mean_hellinger_difference=round(mean, 6), share_positive=round(float((effect > 0).mean()), 4), sd_between_circuits=round(math.sqrt(spread), 6),
                                       hellinger_per_esp=round(mean / float(esp.mean()), 4) if esp.mean() else None, detectable_mean_difference_by_number_of_circuits=detectable, detectable_with_the_collapsed_circuit=with_a_collapse, circuits_needed_at_4000_shots=math.ceil(needed) if needed < 1e6 else None))
    with open(f"{DIR}/power.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1); f.write("\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
