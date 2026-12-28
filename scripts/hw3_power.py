"""Power calculation for the third hardware series (docs/HARDWARE_PREREG_V3.md, section 11). SIMULATION with stored calibrations; no account.

For every device the instance offers (results/hardware_v3/devices.json, read on the day named there):
  * how much one measured difference scatters: shot noise by width, and the scatter between jobs, from the three hardware days on record;
  * how large the predicted difference between scored and greedy placement is, over all candidates and over those that pass the rule
    (predicted ESP gain of MIN_GAIN or more on the latest calibration);
  * how the gain changes from day to day, on the QAOA circuits of the independent test set: power_daily.csv;
  * how much of the predicted gain is lost because the circuits were chosen for it: the routes planned on one day are scored again with the next
    calibration. Days on which IBM kept every coupler error unchanged are left out, because they could not show a loss;
  * what the run can detect, with the same circuits every day and with different ones.

Writes results/hardware_v3/power_circuits.csv, power_day_to_day.csv, power_daily.csv and power.json. Rows that power_circuits.csv already holds are kept,
and only missing ones are simulated. Usage: python scripts/hw3_power.py [--workers 6]
"""
from __future__ import annotations

import argparse, csv, json, math, os, sys, warnings
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
os.environ.setdefault("OMP_NUM_THREADS", "1")
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import networkx as nx  # noqa: E402
import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

DIR, SHOTS, RESAMPLES, SEED = "results/hardware_v3", 4000, 400, 20270102
ARMS = {"greedy": ("G", 10.0), "scored": ("F", 10.0), "beta0": ("G", 0.0)}
METRICS = ("hellinger", "linear")
HARDWARE_JOBS = ("dcing41kg2os73eju370", "dcj6uue3bgfs73dols90", "dckkn6hkg2os73emh2v0")
COLLAPSED = "rand_7_s1006"                                    # on day 3, for both routers (docs/HARDWARE_LOG.md)
SECONDS_PER_CIRCUIT_AT_4000_SHOTS = 15 / 12                   # IBM's job records of the three earlier days, copied by hand into docs/HARDWARE_LOG.md


@lru_cache(maxsize=None)
def stored():
    with open(f"{DIR}/devices.json", encoding="utf-8") as f, open(f"{DIR}/calibration_history.json", encoding="utf-8") as g:
        return json.load(f), json.load(g)["devices"]


@lru_cache(maxsize=None)
def calibration(name, day):
    """The usable device on one stored day, with the readout error of every qubit that is left."""
    from candor.hardware import Hardware
    from hw3_run import usable_part
    record, graph = stored()[1][name][day], nx.Graph()
    graph.add_nodes_from(range(len(record["readout_errors"])))
    graph.add_edges_from((*map(int, c.split("-")), dict(error=e)) for c, e in record["coupler_errors"].items())
    hw, _ = usable_part(Hardware(name, graph, synthetic_noise=False))
    return hw, [record["readout_errors"][q] for q in hw.origin]


@lru_cache(maxsize=1)
def circuits():
    """(name, how to build it): the independent test set first, then the new circuits of the hardware list."""
    from hw3_circuits import builders
    return list(builders().items())


@lru_cache(maxsize=1)
def tested():
    """How many of them are in the independent test set."""
    from scripts.independent_set import independent_set
    return len(independent_set())


def esp_on(routed, hw, errors):
    """ESP of a finished route with another calibration of the same device."""
    from candor.circuit import CX_COUNT
    total = 0.0
    for inst in routed.data:
        if len(inst.qubits) == 2 and inst.operation.name != "barrier":
            pair = sorted(hw.origin[routed.find_bit(q).index] for q in inst.qubits)
            total += CX_COUNT.get(inst.operation.name, 2) * math.log1p(-min(errors.get("-".join(map(str, pair)), 0.999), 0.999))
    return math.exp(total)


def job(index, name, day):
    from qiskit.quantum_info import Statevector
    from candor.circuit import prepare_circuit
    from hw3_run import noisy_output, two_scores
    from scripts.esp_validation import routed_by
    warnings.filterwarnings("ignore")
    (circuit_name, build), (hw, readout), days = circuits()[index], calibration(name, day), stored()[1][name]
    today, d = day == len(days) - 1, stored()[0]["devices"][name]
    circuit = prepare_circuit(build())
    psi = Statevector(circuit).data
    ideal = np.abs(psi) ** 2
    root, weight, scale = np.sqrt(ideal), len(ideal) * ideal, len(ideal) * (ideal ** 2).sum() - 1
    rng, rows = np.random.default_rng([SEED, index]), []
    for arm, (placement, beta) in ARMS.items():
        if arm == "beta0" and (not today or index >= tested()):
            continue
        res, routed = routed_by("candor", placement, beta, circuit, hw)
        row = dict(device=name, day=day, calibration=days[day]["calibration"], circuit=circuit_name, family="qaoa", n_qubits=circuit.num_qubits, arm=arm, fallback=bool(res.fallback), swaps=res.swaps,
                   layout=" ".join(str(hw.origin[p]) for p in res.l2p_init), predicted_esp=round(res.esp, 6), esp_next_day="" if today else round(esp_on(routed, hw, days[day + 1]["coupler_errors"]), 6))
        if abs(esp_on(routed, hw, days[day]["coupler_errors"]) - res.esp) > 1e-9:
            raise SystemExit(f"{circuit_name}: ESP recomputed from the routed circuit differs")
        noisy = None
        if today:
            rho, noisy = noisy_output(routed, res, hw, (d["gate_seconds"], d["median_t1"], d["median_t2"]), readout)
            hellinger, linear = two_scores(noisy, ideal)
            sampled = rng.multinomial(SHOTS, noisy, size=RESAMPLES) / SHOTS
        row.update({c: "" if noisy is None else round(float(v()), 6) for c, v in dict(state_fidelity=lambda: (psi.conj() @ rho @ psi).real, hellinger=lambda: hellinger, linear=lambda: linear,
                    hellinger_se=lambda: ((np.sqrt(sampled) @ root) ** 2).std(ddof=1), linear_se=lambda: ((sampled @ weight - 1) / scale).std(ddof=1)).items()})
        rows.append(row)
    return rows


def day_to_day():
    """CANDOR minus SABRE for the six circuits of each hardware day, in both metrics, with shot noise. From stored counts."""
    from hw3_analyse import linear_fidelity
    out = []
    for day, name in enumerate(HARDWARE_JOBS, 1):
        with open(f"results/hardware/{name}_counts.json", encoding="utf-8") as f:
            counts = [p["counts"] for p in json.load(f)["pubs"]]
        with open(f"results/hardware/{name}_fidelity.csv", newline="", encoding="utf-8") as f:
            rows = {(r["circuit"], r["router"]): r for r in csv.DictReader(f) if r["pub"] and r["source"] == "HARDWARE"}
        for circuit in sorted({c for c, _ in rows}):
            with open(f"results/hardware/{circuit}_ideal.json", encoding="utf-8") as f:
                ideal = json.load(f)["probabilities"]
            a, b = (rows[circuit, r] for r in ("A*-noise+comm", "Qiskit-Sabre"))
            (la, sa), (lb, sb) = (linear_fidelity(counts[int(r["pub"])], ideal) for r in (a, b))
            out.append(dict(source="HARDWARE", job_id=name, day=day, circuit=circuit, hellinger=round(float(a["hellinger_fidelity"]) - float(b["hellinger_fidelity"]), 6),
                            hellinger_se=round(math.hypot(float(a["shot_noise_se"]), float(b["shot_noise_se"])), 6), linear=round(la - lb, 6), linear_se=round(math.hypot(sa, sb), 6),
                            **{f"{metric}_{arm}{end}": round(float(v), 6) for arm, r, l, s in (("candor", a, la, sa), ("sabre", b, lb, sb))
                               for metric, end, v in (("hellinger", "", r["hellinger_fidelity"]), ("hellinger", "_se", r["shot_noise_se"]), ("linear", "", l), ("linear", "_se", s))}))
    return out


def between_jobs(days, metric, leave_out=()):
    """Variance of one circuit's difference from job to job, beyond shot noise."""
    by = {(r["circuit"], r["day"]): r for r in days if r["circuit"] not in leave_out}
    steps = [(by[c, d], by[c, d + 1]) for c, d in by if (c, d + 1) in by]
    return max(0.0, float(np.mean([((b[metric] - a[metric]) ** 2 - a[metric + "_se"] ** 2 - b[metric + "_se"] ** 2) / 2 for a, b in steps])))


def between_jobs_if_split(days, metric, leave_out=()):
    """The same variance if the two versions of a circuit had run in different jobs: nothing the jobs share cancels, so the two versions add up."""
    return sum(between_jobs(days, f"{metric}_{arm}", leave_out) for arm in ("candor", "sabre"))


def power(mean, one, circuits):
    """Of the two-sided 5% t-test over circuits. Above 200 circuits the t distribution is a normal one, and SciPy's noncentral t returns nan there."""
    shift = abs(mean) / math.sqrt(one / circuits)
    if circuits > 200:
        edge = stats.norm.ppf(0.975)
        return float(stats.norm.sf(edge - shift) + stats.norm.cdf(-edge - shift))
    edge = stats.t.ppf(0.975, circuits - 1)
    found = float(stats.ncf.sf(edge ** 2, 1, circuits - 1, shift ** 2)) if shift < 30 else 1.0
    if not 0 <= found <= 1:
        raise ArithmeticError(f"no power for {mean}, {one}, {circuits}")
    return found


def detectable(one, circuits):
    """The smallest mean difference found with 80% power."""
    low, high = 0.0, 10 * math.sqrt(one)
    for _ in range(60):
        middle = (low + high) / 2
        low, high = (low, middle) if power(middle, one, circuits) >= 0.8 else (middle, high)
    return high


def one_circuit(se):
    """The smallest difference between two scores of one circuit that shot noise alone would let us see with 80% power, in one job."""
    return float((stats.norm.ppf(0.975) + stats.norm.ppf(0.8)) * math.sqrt(2) * se)


def needed(mean, one, most=100_000):
    """The number of circuits for 80% power."""
    if power(mean, one, most) < 0.8:
        return None
    low, high = 2, most
    while low < high:
        middle = (low + high) // 2
        low, high = (low, middle) if power(mean, one, middle) >= 0.8 else (middle + 1, high)
    return high


def design(effects, shot, between, circuits, days, shots, kept):
    """What a run can see. Repeats average shot noise and the scatter between jobs, not the spread between circuits. `kept` is the share of the prediction that survives the choice."""
    spread, mean = float(np.var(effects, ddof=1)), float(np.mean(effects)) * kept
    one = spread + (shot * SHOTS / shots + between) / days
    return dict(circuits=circuits, days=days, shots=shots, predicted=round(mean, 6), detectable=round(detectable(one, circuits), 6), power=round(power(mean, one, circuits), 4), circuits_needed=needed(mean, one),
                qpu_seconds_estimate=round(2 * circuits * days * SECONDS_PER_CIRCUIT_AT_4000_SHOTS * shots / SHOTS, 1))


def shrinkage(rows, name, minimum):
    """Gain planned on one day and the gain of the same routes with the next calibration, for the circuits chosen by the rule and for all."""
    days = stored()[1][name]
    moved = [d for d in range(len(days) - 1) if days[d]["coupler_errors"] != days[d + 1]["coupler_errors"]]
    plan = {(r["day"], r["circuit"], r["arm"]): r for r in rows if r["device"] == name and r["esp_next_day"] != "" and r["day"] in moved}
    pairs = [(d, c, float(plan[d, c, "scored"]["predicted_esp"]) - float(plan[d, c, "greedy"]["predicted_esp"]), float(plan[d, c, "scored"]["esp_next_day"]) - float(plan[d, c, "greedy"]["esp_next_day"])) for d, c, a in plan if a == "scored"]
    out = dict(calibration_changes_used=len(moved), calibration_changes_without_any_new_coupler_error=len(days) - 1 - len(moved))
    for label, chosen in (("chosen by the rule", [p for p in pairs if p[2] >= minimum]), ("all circuits", pairs)):
        if not chosen:
            out[label] = dict(pairs=0)
            continue
        planned, later, found = np.array([p[2] for p in chosen]), np.array([p[3] for p in chosen]), sorted({p[0] for p in chosen})
        by_day = [later[[p[0] == d for p in chosen]].sum() / planned[[p[0] == d for p in chosen]].sum() for d in found]
        out[label] = dict(pairs=len(chosen), days=len(found), planned_gain=round(float(planned.mean()), 6), gain_with_next_calibration=round(float(later.mean()), 6), share_kept=round(float(later.sum() / planned.sum()), 4),
                          smallest_and_largest_day=[round(float(min(by_day)), 4), round(float(max(by_day)), 4)], share_still_positive=round(float((later > 0).mean()), 4))
    return out


def mean_interval(values, seed=SEED):
    """Mean with a 95% bootstrap interval over circuits."""
    values = np.asarray(values, float)
    low, high = np.percentile(np.random.default_rng(seed).choice(values, (2000, len(values))).mean(1), (2.5, 97.5))
    return round(float(values.mean()), 6), round(float(low), 6), round(float(high), 6)


def daily(rows, minimum):
    """Mean gain of the scored placement on every stored calibration, over the QAOA circuits of the independent test set. On the latest one also in simulated fidelity, and for beta."""
    out, names = [], {c for c, _ in circuits()[:tested()]}
    for name, days in stored()[1].items():
        for day in range(len(days)):
            by = {(r["circuit"], r["arm"]): r for r in rows if r["device"] == name and r["day"] == day and r["circuit"] in names}
            chosen, today = sorted({c for c, _ in by}), day == len(days) - 1
            for label, a, b in (("scored - greedy placement", "scored", "greedy"), ("beta 10 - beta 0", "greedy", "beta0")):
                if a == "greedy" and not today:
                    continue
                row = dict(source="SIMULATION", device=name, calibration=days[day]["calibration"], coupler_errors_unchanged_since_the_day_before=day > 0 and days[day]["coupler_errors"] == days[day - 1]["coupler_errors"], comparison=label, circuits=len(chosen))
                used = [q for c in chosen for q in by[c, "greedy"]["layout"].split()]
                row.update(qubits_used_by_greedy=len(set(used)), of_these_in_80_percent_of_the_circuits=sum(used.count(q) >= 0.8 * len(chosen) for q in set(used)))
                for metric, column in (("esp", "predicted_esp"), ("state_fidelity", "state_fidelity")):
                    gains = [float(by[c, a][column]) - float(by[c, b][column]) for c in chosen] if metric == "esp" or today else None
                    row.update(zip((f"{metric}_mean", f"{metric}_mean_low", f"{metric}_mean_high"), mean_interval(gains) if gains else ("",) * 3))
                    if metric == "esp":
                        row.update(largest_esp_gain=round(max(gains), 6), circuits_with_a_clear_gain=sum(g >= minimum for g in gains))
                out.append(row)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    from hw3_analyse import LIMIT                              # noqa: F401  imported first, so that a broken import cannot waste the simulation
    from hw3_circuits import MIN_GAIN, PATH, PER_JOB
    from scripts.week3_common import write_csv
    rows, store = [], f"{DIR}/power_circuits.csv"
    if os.path.exists(store):
        with open(store, newline="", encoding="utf-8") as f:
            rows = [dict(r, day=int(r["day"]), n_qubits=int(r["n_qubits"])) for r in csv.DictReader(f)]
    with open(PATH, encoding="utf-8") as f:
        planned = {e["circuit"] for e in json.load(f)["candidates"]["qaoa"]}
    rows, last = [r for r in rows if r["circuit"] in planned], {name: len(days) - 1 for name, days in stored()[1].items()}
    done = {(r["circuit"], r["device"], r["day"]) for r in rows}
    todo = [(i, name, day) for name in last for i, (c, _) in enumerate(circuits()) if c in planned for day in range(last[name] + 1) if (i < tested() or day == last[name]) and (c, name, day) not in done]
    print(f"{len(rows)} rows on file, {len(todo)} circuits left to simulate", flush=True)
    if todo:
        with ProcessPoolExecutor(args.workers) as pool:
            for k, part in enumerate(pool.map(job, *zip(*todo), chunksize=4), 1):
                rows += part
                if k % 100 == 0:
                    print(f"  {k}/{len(todo)}", flush=True)
        place = {c: i for i, (c, _) in enumerate(circuits())}
        rows.sort(key=lambda r: (r["device"], r["day"], place[r["circuit"]], list(ARMS).index(r["arm"])))
        write_csv(store, rows)
    write_csv(f"{DIR}/power_daily.csv", daily(rows, MIN_GAIN))
    days = day_to_day()
    write_csv(f"{DIR}/power_day_to_day.csv", days)
    out = dict(source="SIMULATION with stored calibrations; the scatter between jobs comes from HARDWARE counts of ibm_fez", test="two-sided 5% t-test over circuits, 80% power", minimum_predicted_gain=MIN_GAIN,
               job_to_job_sd={m: dict(used=round(math.sqrt(between_jobs(days, m, (COLLAPSED,))), 6), with_the_collapsed_circuit=round(math.sqrt(between_jobs(days, m)), 6), if_pairs_were_split=round(math.sqrt(between_jobs_if_split(days, m, (COLLAPSED,))), 6),
                                          if_pairs_were_split_with_the_collapsed_circuit=round(math.sqrt(between_jobs_if_split(days, m)), 6)) for m in METRICS}, devices={})
    new = 3 * PER_JOB["qaoa"]                                    # different circuits in three jobs
    for name in sorted(stored()[1]):
        by = {(r["circuit"], r["arm"]): r for r in rows if r["device"] == name and r["day"] == last[name]}
        gain = lambda c, column, a="scored", b="greedy": float(by[c, a][column]) - float(by[c, b][column])
        lost, found = shrinkage(rows, name, MIN_GAIN), {}
        kept = lost["chosen by the rule"].get("share_kept", 1.0)
        widths = {}
        for n in sorted({r["n_qubits"] for r in by.values()}):
            mine = [r for r in by.values() if r["n_qubits"] == n and r["arm"] != "beta0"]
            widths[n] = dict(circuits=len(mine) // 2, **{m: dict(shot_noise_se_of_one_score=round(se, 6), smallest_difference_for_one_circuit_in_one_job=round(one_circuit(se), 6)) for m in METRICS for se in [float(np.mean([float(r[m + "_se"]) for r in mine]))]})
        everything = [c for c, a in by if a == "greedy"]
        for label, a, b, rule, chosen in (("placement: scored - greedy", "scored", "greedy", "all circuits", everything), ("placement: scored - greedy", "scored", "greedy", f"predicted gain of {MIN_GAIN} or more", [c for c in everything if gain(c, "predicted_esp") >= MIN_GAIN]),
                                          ("routing: beta 10 - beta 0", "greedy", "beta0", "all circuits", [c for c in everything if (c, "beta0") in by])):
            row = dict(comparison=label, rule=rule, circuits=len(chosen))
            if len(chosen) > 2:
                row.update(mean_esp_difference=round(float(np.mean([gain(c, "predicted_esp", a, b) for c in chosen])), 6), mean_state_fidelity_difference=round(float(np.mean([gain(c, "state_fidelity", a, b) for c in chosen])), 6))
                for m in METRICS:
                    effects, shot = [gain(c, m, a, b) for c in chosen], float(np.mean([float(by[c, a][m + "_se"]) ** 2 + float(by[c, b][m + "_se"]) ** 2 for c in chosen]))
                    normal, bad, share = between_jobs(days, m, (COLLAPSED,)), between_jobs(days, m), kept if "or more" in rule else 1.0
                    row[m] = dict(median_effect=round(float(np.median(effects)), 6), sd_between_circuits=round(float(np.std(effects, ddof=1)), 6), share_positive=round(float(np.mean([e > 0 for e in effects])), 4),
                                  first_plan=design(effects, shot, normal, 14, 3, SHOTS, share), first_plan_four_times_the_shots=design(effects, shot, normal, 14, 3, 4 * SHOTS, share), first_plan_six_days=design(effects, shot, normal, 14, 6, SHOTS, share),
                                  final_plan=design(effects, shot, normal, new, 1, SHOTS, share), final_plan_half_the_circuits=design(effects, shot, normal, new // 2, 1, SHOTS, share), final_plan_no_shrinkage=design(effects, shot, normal, new, 1, SHOTS, 1.0),
                                  final_plan_half_the_prediction=design(effects, shot, normal, new, 1, SHOTS, 0.5), final_plan_jobs_vary_as_on_day_3=design(effects, shot, bad, new, 1, SHOTS, share),
                                  final_plan_if_pairs_were_split=design(effects, shot, between_jobs_if_split(days, m, (COLLAPSED,)), new, 1, SHOTS, share),
                                  final_plan_if_pairs_were_split_jobs_vary_as_on_day_3=design(effects, shot, between_jobs_if_split(days, m), new, 1, SHOTS, share))
            found[f"{label} | {rule}"] = row
        out["devices"][name] = dict(calibration=stored()[1][name][last[name]]["calibration"], candidates=len(everything), widths=widths, shrinkage=lost, effects=found)
    with open(f"{DIR}/power.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1); f.write("\n")
    for name, d in out["devices"].items():
        print(name, d["calibration"], "| kept", d["shrinkage"])
        for label, e in d["effects"].items():
            print("  ", label, "|", e["circuits"], "circuits, ESP", e.get("mean_esp_difference"))
            for m in METRICS:
                if m in e:
                    print("     ", m, {k: (v["predicted"], v["detectable"], v["power"], v["circuits_needed"]) if isinstance(v, dict) else v for k, v in e[m].items()})


if __name__ == "__main__":
    main()
