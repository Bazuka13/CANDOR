"""Analyse the third hardware series exactly as docs/HARDWARE_PREREG_V3.md, sections 15 and 16, fix it.

Written before any job was sent. It reads files only: no account, no network, nothing submitted.

    python scripts/hw3_analyse.py                                    # real counts
    python scripts/hw3_analyse.py --dir results/hardware_v3/dry_run  # simulated counts

Input, per job in <dir>/jobs.jsonl: <job>_executed.qpy and <job>_counts.json.
Output, in the same directory, every row marked HARDWARE or SIMULATION:
  pubs.csv      measured fidelity of every pub, its predicted ESP and the gap between them
  pairs.csv     scored minus greedy placement for every circuit
  summary.json  the pre-registered outcome for QAOA, the comparison with the model, and the circuits passed over

Each pub is identified from the circuit that was executed, not from its position alone. Any failed
check stops the analysis before a score is computed.
"""
from __future__ import annotations

import argparse, json, os, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402
from qiskit import qpy  # noqa: E402
from qiskit.quantum_info import hellinger_fidelity  # noqa: E402
from scipy import stats  # noqa: E402

from analyse_ibm_job import CheckFailed, _boot_fidelities, _ceiling, _measured_map, _noiseless_distribution  # noqa: E402
from hw3_circuits import builders, ideal_distribution, uniform_fidelity  # noqa: E402
from hw3_run import DIR, identity, reject_collapsed, require_pairs  # noqa: E402
from scripts.week3_common import write_csv  # noqa: E402

SHOT_SEED, GRAPH_SEED, RESAMPLES = 20261218, 20270101, 2000
LIMIT, POWER, AFTER = 0.01, "results/hardware_v3/power.json", "results/hardware_v3/calibration_after.json"
FINGERPRINT = ("native_ops", "native_depth", "measured_qubits", "couplers")


def check_pub(i, circuit, pubs, ideal):
    """Section 15's checks: which pub this is, which qubit each bit reads, and the noiseless output."""
    seen, expected = identity(circuit), pubs[i]
    matches = [(p["circuit"], p["placement"]) for p in pubs if all(p[k] == seen[k] for k in FINGERPRINT)]
    if matches != [(expected["circuit"], expected["placement"])]:
        raise CheckFailed(f"pub {i}: the executed circuit matches {matches}, expected {(expected['circuit'], expected['placement'])}")
    measured = _measured_map(circuit)
    if measured != dict(enumerate(expected["l2p_final"])):
        raise CheckFailed(f"pub {i}: measurements read {measured}, expected {expected['l2p_final']}")
    noiseless = hellinger_fidelity(_noiseless_distribution(circuit, measured), ideal)
    if noiseless < 1 - 1e-9:
        raise CheckFailed(f"pub {i}: without noise the executed circuit scores {noiseless} against its ideal output")
    return noiseless


def linear_fidelity(counts, ideal):
    """Share of the signal that is left: 1 for the ideal output, 0 for uniform noise. Linear in the counts, so unbiased. With its shot-noise SE."""
    size, shots = 2 ** len(next(iter(ideal))), sum(counts.values())
    scale = size * sum(p * p for p in ideal.values()) - 1
    weight, times = np.array([size * ideal.get(k, 0.0) for k in counts]), np.array(list(counts.values()))
    mean = float(weight @ times / shots)
    return (mean - 1) / scale, float((((weight - mean) ** 2 @ times) / (shots - 1) / shots) ** 0.5 / scale)


def family_interval(pairs, column="measured_difference"):
    """Mean over circuits with the wider of a t-interval and a bootstrap. A circuit measured on several days counts once, with its mean."""
    groups = {}
    for p in pairs:
        groups.setdefault(p["distinct_problem"], []).append(p[column])
    d = np.array([np.mean(g) for _, g in sorted(groups.items())])
    mean = float(d.mean())
    if len(d) < 2:
        return dict(pairs=len(pairs), circuits=len(d), mean=mean, low=None, high=None, interval="not defined for one circuit")
    half = float(stats.t.ppf(0.975, len(d) - 1) * d.std(ddof=1) / len(d) ** 0.5)
    boot = tuple(float(x) for x in np.percentile(np.random.default_rng(GRAPH_SEED).choice(d, size=(RESAMPLES, len(d))).mean(axis=1), (2.5, 97.5)))
    t = (mean - half, mean + half)
    low, high = max((t, boot), key=lambda i: i[1] - i[0])
    return dict(pairs=len(pairs), circuits=len(d), mean=mean, low=low, high=high, interval="t over circuits" if (low, high) == t else "bootstrap over circuits", t_interval=t, bootstrap_interval=boot)


def outcome(low, high):
    """Section 16. The first three answer the question; the fourth does not."""
    if low is None:
        return "INCONCLUSIVE: one circuit has no interval"
    if low > 0:
        return "THE SCORED PLACEMENT HELPS: the interval is entirely above 0"
    if high < 0:
        return "THE SCORED PLACEMENT HURTS: the interval is entirely below 0"
    if low >= -LIMIT and high <= LIMIT:
        return f"NULL, WITH A LIMIT: no detectable difference, and any effect is smaller than {LIMIT}"
    return f"INCONCLUSIVE: the interval contains 0 and reaches beyond {LIMIT}"


def share_kept(backend):
    """How much of a predicted gain is left with the next day's calibration, for circuits chosen because the prediction was high (section 14)."""
    with open(POWER, encoding="utf-8") as f:
        devices = json.load(f)["devices"]
    return devices[backend.replace("fake_", "ibm_")]["shrinkage"]["chosen by the rule"]["share_kept"]


def shortfall(low, high, raw, kept):
    """Section 14: the measured gain is compared with the prediction after selection is allowed for, never with the raw one alone."""
    fair = raw * kept
    found = dict(raw_prediction=raw, share_kept=kept, fair_reference=fair)
    if low is None:
        return dict(found, reading="no interval, no reading")
    if high < fair:
        reading = "BELOW THE FAIR REFERENCE: the gain is smaller than the model predicts, by more than the choice of circuits explains"
    elif low > fair:
        reading = "ABOVE THE FAIR REFERENCE: the gain is larger than the model predicts"
    elif low <= raw <= high:
        reading = "CONSISTENT with the model, with and without the allowance for the choice of circuits"
    else:
        reading = "CONSISTENT with the model once the choice of circuits is allowed for. The gap to the raw prediction is not evidence against the model"
    return dict(found, reading=reading)


def signal_kept(pairs):
    """How much of the predicted signal each placement keeps, measured over predicted linear score, and the ratio of the two shares (section 21).

    An error the model misses in the same way for both placements shrinks both shares alike, and the ratio stays 1. A ratio below 1 means that the model
    overrates the scored placement in particular. The linear score is used because it is proportional to the signal; the Hellinger fidelity is not.
    """
    table = np.array([[p[c] for c in ("linear_scored", "predicted_linear_scored", "linear_greedy", "predicted_linear_greedy")] for p in pairs], float)
    shares = lambda t: (t[..., 0].sum(-1) / t[..., 1].sum(-1), t[..., 2].sum(-1) / t[..., 3].sum(-1))
    draws = np.random.default_rng(GRAPH_SEED).integers(0, len(table), (RESAMPLES, len(table)))
    (scored, greedy), (many, others) = shares(table), shares(table[draws])
    out = dict(scored=float(scored), greedy=float(greedy), ratio=float(scored / greedy))
    if len(table) > 1:
        out.update(zip(("ratio_low", "ratio_high"), map(float, np.percentile(many / others, (2.5, 97.5)))))
    return out


def explain(low, high, raw, fair, signal):
    """Section 21: which of the three explanations a gain below the prediction gets. Read in this order; the first that applies is the answer."""
    if low is None or "ratio_low" not in signal:
        return "NO INTERVAL, NO READING"
    if low <= 0:
        return "THE EFFECT IS NOT SHOWN TO BE REAL: the interval reaches 0. No allowance for optimism or for the choice of circuits changes that" + (
            ", and the gain is below the fair reference as well" if high < fair else "")
    if high >= raw:
        return "NO SHORTFALL: the interval reaches the raw prediction"
    if high >= fair:
        return "REGRESSION TO THE MEAN IS ENOUGH: the shortfall is no larger than the choice of circuits explains"
    if signal["ratio_high"] < 1:
        return "THE MODEL OVERRATES THE SCORED PLACEMENT: it keeps less of its predicted signal than the greedy one. The effect is real but smaller than predicted"
    if signal["scored"] < 1 and signal["greedy"] < 1:
        return "THE MODEL IS OPTIMISTIC FOR BOTH PLACEMENTS: both keep a similar share of the predicted signal, below 1. The effect is real but smaller than predicted"
    return "NOT EXPLAINED: the shortfall is larger than the choice of circuits explains, and neither placement lost signal"


def rescored(jobs, history):
    """The predicted ESP gain of the executed routes with the calibration of the day, and with the next one that has new coupler errors.

    The share that is left is the measured counterpart of `share_kept`. None if the history holds no later calibration for a job.
    """
    def esp(pub, errors):
        return float(np.exp(sum(n * np.log1p(-min(errors.get(c, 0.999), 0.999)) for c, n in pub["couplers"].items())))
    planned, later = [], []
    for job in jobs:
        days = history.get(job["backend"], [])
        now = next((d for d in days if d["calibration"] == job["calibration_timestamp"]), None)
        after = now and next((d for d in days[days.index(now) + 1:] if d["coupler_errors"] != now["coupler_errors"]), None)
        if not after:
            return None
        for a, b in zip(job["pubs"][::2], job["pubs"][1::2]):
            scored, greedy = (a, b) if a["placement"] == "scored" else (b, a)
            planned.append(esp(scored, now["coupler_errors"]) - esp(greedy, now["coupler_errors"]))
            later.append(esp(scored, after["coupler_errors"]) - esp(greedy, after["coupler_errors"]))
    return dict(planned=float(np.mean(planned)), later=float(np.mean(later)), share_kept=float(np.sum(later) / np.sum(planned)))


def analyse(directory):
    with open(f"{directory}/jobs.jsonl", encoding="utf-8") as f:
        jobs = sorted(map(json.loads, f), key=lambda r: r["day"])
    if len({j["source"] for j in jobs}) != 1:
        raise CheckFailed("hardware and simulated jobs are mixed in one directory")
    source = jobs[0]["source"]
    build = builders()
    rng = np.random.default_rng(SHOT_SEED)
    rows, pairs = [], []
    for job in jobs:
        with open(f"{directory}/{job['job_id']}_executed.qpy", "rb") as f:
            circuits = qpy.load(f)
        with open(f"{directory}/{job['job_id']}_counts.json", encoding="utf-8") as f:
            stored = json.load(f)
        pubs = job["pubs"]
        if stored["source"] != source or not len(circuits) == len(stored["counts"]) == len(pubs):
            raise CheckFailed(f"{job['job_id']}: files do not belong together")
        reject_collapsed(stored["counts"], job["job_id"])
        require_pairs(pubs)
        ideals = {p["circuit"]: ideal_distribution(build[p["circuit"]]()) for p in pubs}
        checks = [check_pub(i, c, pubs, ideals[pubs[i]["circuit"]]) for i, c in enumerate(circuits)]     # all, before any score
        scored = {}
        for i, (p, counts) in enumerate(zip(pubs, stored["counts"])):
            if sum(counts.values()) != job["shots"]:
                raise CheckFailed(f"{job['job_id']} pub {i}: {sum(counts.values())} shots, expected {job['shots']}")
            ideal = ideals[p["circuit"]]
            fidelity, resampled = hellinger_fidelity(counts, ideal), _boot_fidelities(counts, ideal, rng)
            se = float(resampled.std(ddof=1))
            linear, linear_se = linear_fidelity(counts, ideal)
            scored[p["circuit"], p["placement"]] = (fidelity, resampled, linear, linear_se)
            rows.append(dict(source=source, job_id=job["job_id"], day=job["day"], pub=i, family=p["family"], circuit=p["circuit"], placement=p["placement"], swaps=p["swaps"],
                             native_depth=p["native_depth"], two_qubit_gates=sum(p["couplers"].values()), worst_coupler_error=p["worst_coupler_error"],
                             measured_fidelity=round(fidelity, 6), low=round(fidelity - 1.96 * se, 6), high=round(fidelity + 1.96 * se, 6), linear_fidelity=round(linear, 6), linear_se=round(linear_se, 6),
                             random_output_fidelity=round(uniform_fidelity(ideal, p["n_qubits"]), 6), perfect_device_fidelity=round(float(np.median(_ceiling(ideal, job["shots"], rng))), 6), predicted_esp=p["predicted_esp"],
                             measured_minus_predicted=round(fidelity - p["predicted_esp"], 6), noiseless_check=round(checks[i], 9)))
        for name in dict.fromkeys(p["circuit"] for p in pubs):
            ours, base = (next(p for p in pubs if (p["circuit"], p["placement"]) == (name, c)) for c in ("scored", "greedy"))
            (f1, b1, l1, e1), (f0, b0, l0, e0) = scored[name, "scored"], scored[name, "greedy"]
            d, se = f1 - f0, float((b1 - b0).std(ddof=1))
            predicted = ours["predicted_esp"] - base["predicted_esp"]
            pairs.append(dict(source=source, job_id=job["job_id"], day=job["day"], family=ours["family"], circuit=name, distinct_problem=ours["distinct_problem"],
                              n_qubits=ours["n_qubits"], swaps_scored=ours["swaps"], swaps_greedy=base["swaps"], measured_scored=round(f1, 6), measured_greedy=round(f0, 6),
                              measured_difference=round(d, 6), low=round(d - 1.96 * se, 6), high=round(d + 1.96 * se, 6), shot_noise_se=round(se, 6), linear_difference=round(l1 - l0, 6), linear_se=round(float(np.hypot(e1, e0)), 6),
                              linear_scored=round(l1, 6), linear_greedy=round(l0, 6), predicted_linear_scored=ours["predicted_linear"], predicted_linear_greedy=base["predicted_linear"],
                              predicted_difference=round(predicted, 6), predicted_hellinger_difference=round(ours["predicted_hellinger"] - base["predicted_hellinger"], 6),
                              predicted_linear_difference=round(ours["predicted_linear"] - base["predicted_linear"], 6), same_sign=bool(d * predicted > 0)))

    families = {}
    for family in dict.fromkeys(p["family"] for p in pairs):
        mine = [p for p in pairs if p["family"] == family]
        gap = lambda placement: float(np.mean([r["measured_minus_predicted"] for r in rows if r["family"] == family and r["placement"] == placement]))
        days = {d: [p["measured_difference"] for p in mine if p["day"] == d] for d in sorted({p["day"] for p in mine})}      # the circuits of one day share a place on the device (section 19)
        families[family] = dict(family_interval(mine), by_day={d: dict(circuits=len(v), mean=float(np.mean(v))) for d, v in days.items()}, linear_fidelity=family_interval(mine, "linear_difference"), wins=sum(p["measured_difference"] > 0 for p in mine), losses=sum(p["measured_difference"] < 0 for p in mine),
                                mean_swap_difference=float(np.mean([p["swaps_scored"] - p["swaps_greedy"] for p in mine])),
                                mean_predicted_difference=float(np.mean([p["predicted_difference"] for p in mine])), same_sign=sum(p["same_sign"] for p in mine),
                                mean_measured_minus_predicted={c: gap(c) for c in ("scored", "greedy")})
    if "qaoa" in families:                                    # the comparison with the model, over the same circuit means as the measured interval
        mine, kept = [p for p in pairs if p["family"] == "qaoa"], share_kept(jobs[0]["backend"])
        for part, column in ((families["qaoa"], "predicted_hellinger_difference"), (families["qaoa"]["linear_fidelity"], "predicted_linear_difference")):
            part["against_the_model"] = shortfall(part["low"], part["high"], family_interval(mine, column)["mean"], kept)
        model, signal = families["qaoa"]["against_the_model"], signal_kept(mine)
        model.update(signal_kept=signal, explanation=explain(families["qaoa"]["low"], families["qaoa"]["high"], model["raw_prediction"], model["fair_reference"], signal))
        if os.path.exists(AFTER):
            with open(AFTER, encoding="utf-8") as f:
                model["same_routes_with_the_next_calibration"] = rescored(jobs, json.load(f)["devices"])
    passed_over = [dict(day=j["day"], **s) for j in jobs for s in j["passed_over"]]
    summary = dict(source=source, jobs=[j["job_id"] for j in jobs], backend=jobs[0]["backend"], router=jobs[0]["router"], comparison="scored minus greedy placement, Hellinger fidelity", pairing="both placements of every circuit next to each other in one job, checked",
                   outcome_qaoa=outcome(families["qaoa"]["low"], families["qaoa"]["high"]) if "qaoa" in families else "INCONCLUSIVE: no QAOA pair",
                   families=families, passed_over=passed_over, passed_over_by_reason=dict(Counter(f"{s['family']}: {s['reason']}" for s in passed_over)))
    return rows, pairs, summary


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dir", default=DIR); args = ap.parse_args()
    rows, pairs, summary = analyse(args.dir)
    write_csv(f"{args.dir}/pubs.csv", rows)
    write_csv(f"{args.dir}/pairs.csv", pairs)
    with open(f"{args.dir}/summary.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, indent=1)
        f.write("\n")
    print(f"[{summary['source']}] {len(rows)} pubs identified, bit order and noiseless output checked")
    for p in pairs:
        print(f"  day {p['day']} {p['circuit']:28s} scored {p['measured_scored']:.4f}  greedy {p['measured_greedy']:.4f}  difference {p['measured_difference']:+.4f} "
              f"[{p['low']:+.4f}, {p['high']:+.4f}]  predicted ESP {p['predicted_difference']:+.4f}  swaps {p['swaps_scored']}/{p['swaps_greedy']}")
    for name, f in summary["families"].items():
        interval = "no interval" if f["low"] is None else f"[{f['low']:+.4f}, {f['high']:+.4f}]"
        print(f"  {name}: mean {f['mean']:+.4f} {interval} over {f['pairs']} pairs; predicted {f['mean_predicted_difference']:+.4f}")
        print("    by day:", ", ".join(f"day {d}: {v['mean']:+.4f} over {v['circuits']}" for d, v in f["by_day"].items()))
        linear = f["linear_fidelity"]
        if linear["low"] is not None:
            print(f"    linear fidelity (secondary): {linear['mean']:+.4f} [{linear['low']:+.4f}, {linear['high']:+.4f}]")
        if "against_the_model" in f:
            m = f["against_the_model"]
            print(f"    model: raw prediction {m['raw_prediction']:+.4f}, fair reference {m['fair_reference']:+.4f} ({m['share_kept']:.0%} kept). {m['reading']}")
            s = m["signal_kept"]
            print(f"    share of the predicted signal kept: scored {s['scored']:.3f}, greedy {s['greedy']:.3f}, ratio {s['ratio']:.3f}. {m['explanation']}")
    print("  passed over:", summary["passed_over_by_reason"])
    for r in rows:                                          # a warning only: nothing is dropped
        if r["measured_fidelity"] < r["random_output_fidelity"]:
            print(f"  LOOK AT THE COUNTS: {r['job_id']} pub {r['pub']} ({r['circuit']}, {r['placement']}) scores {r['measured_fidelity']}, below random output")
    print(f"[{summary['source']}] QAOA outcome: {summary['outcome_qaoa']}")


if __name__ == "__main__":
    main()
