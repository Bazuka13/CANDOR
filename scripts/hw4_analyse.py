"""Check and analyse hardware experiment 2 as docs/HARDWARE_PREREG_V4.md fixes it. Written before any job was sent. Reads files only.

    python scripts/hw4_analyse.py --check JOB_ID [--dir DIR]     counts checks only, no score is computed
    python scripts/hw4_analyse.py [--dir DIR]                    all jobs: pairs.csv and summary.json in DIR

Every difference is CANDOR minus SABRE. Jobs A, B and C are the main comparison. Job U, the unselected circuits, is reported on its own and never pooled with them.
"""
from __future__ import annotations

import argparse, json, math, os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import numpy as np  # noqa: E402
from qiskit import qpy  # noqa: E402
from qiskit.quantum_info import hellinger_fidelity  # noqa: E402
from scipy import stats  # noqa: E402

from analyse_ibm_job import CheckFailed, _boot_fidelities, _measured_map, _noiseless_distribution  # noqa: E402
from hw3_analyse import FINGERPRINT, GRAPH_SEED, RESAMPLES, SHOT_SEED, family_interval, linear_fidelity  # noqa: E402
from hw3_circuits import ideal_distribution, uniform_fidelity  # noqa: E402
from hw3_run import identity, records, reject_collapsed  # noqa: E402
from hw4_circuits import builders  # noqa: E402
from hw4_run import DIR, require_pairs  # noqa: E402
from scripts.week3_common import write_csv  # noqa: E402


def load(directory, job):
    with open(f"{directory}/{job['job_id']}_executed.qpy", "rb") as f:
        circuits = qpy.load(f)
    with open(f"{directory}/{job['job_id']}_counts.json", encoding="utf-8") as f:
        stored = json.load(f)
    return circuits, stored


def checked(directory, job, build):
    """Counts and ideal outputs of one job, after every check of the plan. Any failure stops, before a score exists."""
    circuits, stored = load(directory, job)
    pubs, counts = job["pubs"], stored["counts"]
    if stored["source"] != job["source"] or not len(pubs) == len(counts) == len(circuits):
        raise CheckFailed(f"{job['job_id']}: the files do not belong together")
    reject_collapsed(counts, job["job_id"])
    require_pairs(pubs)
    ideals = {p["circuit"]: ideal_distribution(build[p["circuit"]]()) for p in pubs}
    for i, (circuit, p) in enumerate(zip(circuits, pubs)):
        seen, measured = identity(circuit), _measured_map(circuit)
        matches = [(q["circuit"], q["router"]) for q in pubs if all(q[k] == seen[k] for k in FINGERPRINT)]
        if matches != [(p["circuit"], p["router"])]:
            raise CheckFailed(f"pub {i}: the executed circuit matches {matches}, expected {(p['circuit'], p['router'])}")
        if measured != dict(enumerate(p["l2p_final"])):
            raise CheckFailed(f"pub {i}: measurements read {measured}, expected {p['l2p_final']}")
        noiseless = hellinger_fidelity(_noiseless_distribution(circuit, measured), ideals[p["circuit"]])
        if noiseless < 1 - 1e-9:
            raise CheckFailed(f"pub {i}: without noise the executed circuit scores {noiseless}")
        if sum(counts[i].values()) != job["shots"]:
            raise CheckFailed(f"pub {i}: {sum(counts[i].values())} shots, expected {job['shots']}")
    return counts, ideals


def check(directory, job_id):
    job = next(r for r in records(directory) if r["job_id"] == job_id)
    counts, ideals = checked(directory, job, builders())
    pubs, shots = job["pubs"], job["shots"]
    zeros, largest = [c.get("0" * p["n_qubits"], 0) / shots for c, p in zip(counts, pubs)], [max(c.values()) / shots for c in counts]
    print(f"[{job['source']}] job {job['job']}, {job_id}: {len(pubs)} pubs, {shots} shots each, {require_pairs(pubs)} pairs next to each other")
    print(f"all-zero outcome at most {max(zeros):.4f} of the shots, any single outcome at most {max(largest):.4f} (limit 0.5), at least {min(map(len, counts))} different outcomes")
    better = [linear_fidelity(c, ideals[p["circuit"]])[0] > linear_fidelity({k[::-1]: v for k, v in c.items()}, ideals[p["circuit"]])[0] for c, p in zip(counts, pubs)]
    print(f"{len(pubs)} of {len(pubs)} executed circuits identified by router; each bit reads the planned qubit; without noise the output is the ideal one")
    print(f"the recorded bit order agrees better than the reversed one in {sum(better)} of {len(pubs)}" + "".join(f"; not pub {i}" for i, b in enumerate(better) if not b))


def line(pairs, y):
    """The regression of section 6: a difference in fidelity on the difference in two-qubit gates."""
    x, v = np.array([p["gates_candor"] - p["gates_sabre"] for p in pairs], float), np.array([p[y] for p in pairs], float)
    if len(set(x)) < 3:
        return None
    fit, t = stats.linregress(x, v), stats.t.ppf(0.975, len(x) - 2)
    return dict(per_gate=float(fit.slope), per_gate_low=float(fit.slope - t * fit.stderr), per_gate_high=float(fit.slope + t * fit.stderr), at_equal_gates=float(fit.intercept),
                at_equal_gates_low=float(fit.intercept - t * fit.intercept_stderr), at_equal_gates_high=float(fit.intercept + t * fit.intercept_stderr), pearson=float(fit.rvalue), pearson_p=float(fit.pvalue), mean_gate_difference=float(x.mean()))


def outcome(low, high, predicted):
    if low > 0:
        return "CANDOR'S ROUTES SCORE HIGHER: the interval is entirely above 0"
    if high < 0:
        return "CANDOR'S ROUTES SCORE LOWER: the interval is entirely below 0"
    if -predicted < low and high < predicted:
        return "NULL, WITH A LIMIT: no detectable difference, and one as large as predicted is excluded"
    return "INCONCLUSIVE: the interval contains 0 and an effect as large as predicted"


def reading(low, high, predicted, noisier):
    """Section 5. The rows are read in this order, and the first that applies is the answer."""
    if low <= 0:
        return "1: NOT SHOWN TO BE REAL"
    if high < predicted:
        return "2: REAL, SMALLER THAN PREDICTED"
    if low <= predicted:
        return "3: AS PREDICTED"
    if low <= noisier:
        return "4: LARGER THAN THE CALIBRATION PREDICTS, no larger than the extra noise seen in job 1 of experiment 1 predicts"
    return "5: LARGER THAN BOTH PREDICTIONS, not explained"


def gates_or_more(fit):
    if fit is None:
        return "NO REGRESSION: too few different gate counts"
    if fit["at_equal_gates_low"] > 0:
        return "MORE THAN GATE COUNT: CANDOR scores higher at equal gate count as well"
    if fit["at_equal_gates_high"] < 0:
        return "LESS THAN GATE COUNT: CANDOR scores lower at equal gate count"
    if fit["per_gate_high"] < 0:
        return "GATE COUNT IS ENOUGH: fewer gates go with a higher fidelity, and nothing is left at equal gate count"
    return "NOT SEPARATED: neither the slope nor the rest at equal gate count is clear of 0"


def noise_factors(pairs):
    """ln(measured signal) / ln(predicted signal) for each router: 1 if the model is right, above 1 if the device is noisier. And their ratio."""
    table = np.array([[p[f"{k}_{r}"] for r in ("candor", "sabre") for k in ("linear", "predicted_linear")] for p in pairs], float)
    logs = lambda t: np.log(np.clip(t.mean(-2), 1e-6, None))
    of = lambda t: (logs(t)[..., 0] / logs(t)[..., 1], logs(t)[..., 2] / logs(t)[..., 3])
    draws = np.random.default_rng(GRAPH_SEED).integers(0, len(table), (RESAMPLES, len(table)))
    (a, b), (many, others) = of(table), of(table[draws])
    low, high = np.percentile(many / others, (2.5, 97.5))
    return dict(candor=float(a), sabre=float(b), ratio=float(a / b), ratio_low=float(low), ratio_high=float(high))


def analyse(directory):
    jobs = sorted(records(directory), key=lambda r: r["job"])
    if len({j["source"] for j in jobs}) != 1:
        raise CheckFailed("hardware and simulated jobs are mixed in one directory")
    build, rng, pairs = builders(), np.random.default_rng(SHOT_SEED), []
    for job in jobs:
        counts, ideals = checked(directory, job, build)
        for i in range(0, len(counts), 2):
            both = {}
            for j in (i, i + 1):
                p, ideal = job["pubs"][j], ideals[job["pubs"][j]["circuit"]]
                linear, linear_se = linear_fidelity(counts[j], ideal)
                both[p["router"]] = p, hellinger_fidelity(counts[j], ideal), _boot_fidelities(counts[j], ideal, rng), linear, linear_se
            (a, fa, ba, la, ea), (b, fb, bb, lb, eb) = both["candor"], both["sabre"]
            se = float((ba - bb).std(ddof=1))
            pairs.append(dict(source=job["source"], job_id=job["job_id"], job=job["job"], arm="unselected" if job["job"] == "U" else "main", circuit=a["circuit"], distinct_problem=a["circuit"], family=a["family"], n_qubits=a["n_qubits"], swaps_candor=a["swaps"], swaps_sabre=b["swaps"],
                              gates_candor=sum(a["couplers"].values()), gates_sabre=sum(b["couplers"].values()), candor_search_finished=a["search_finished"], hellinger_candor=round(fa, 6), hellinger_sabre=round(fb, 6), measured_difference=round(fa - fb, 6), low=round(fa - fb - 1.96 * se, 6), high=round(fa - fb + 1.96 * se, 6), shot_noise_se=round(se, 6),
                              linear_candor=round(la, 6), linear_sabre=round(lb, 6), linear_difference=round(la - lb, 6), linear_se=round(math.hypot(ea, eb), 6), predicted_linear_candor=a["predicted_linear"], predicted_linear_sabre=b["predicted_linear"], random_output=round(uniform_fidelity(ideals[a["circuit"]], a["n_qubits"]), 6),
                              **{f"predicted_{m}_difference{k}": round(a[f"predicted_{m}{k}"] - b[f"predicted_{m}{k}"], 6) for m in ("hellinger", "linear") for k in ("", "_noisier")}))
    arms = {}
    for arm in ("main", "unselected"):
        mine = [p for p in pairs if p["arm"] == arm]
        if not mine:
            continue
        found, mean = family_interval(mine), lambda key: float(np.mean([p[key] for p in mine]))
        predicted, noisier, fit = mean("predicted_hellinger_difference"), mean("predicted_hellinger_difference_noisier"), line(mine, "measured_difference")
        arms[arm] = dict(found, wins=sum(p["measured_difference"] > 0 for p in mine), losses=sum(p["measured_difference"] < 0 for p in mine), predicted=predicted, predicted_if_noisier=noisier, swap_difference=float(np.mean([p["swaps_candor"] - p["swaps_sabre"] for p in mine])),
                         by_job={j: float(np.mean([p["measured_difference"] for p in mine if p["job"] == j])) for j in sorted({p["job"] for p in mine})}, linear=dict(family_interval(mine, "linear_difference"), predicted=mean("predicted_linear_difference"), predicted_if_noisier=mean("predicted_linear_difference_noisier")),
                         gate_regression=fit, gate_regression_of_the_prediction=line(mine, "predicted_hellinger_difference"), noise_factors=noise_factors(mine))
        if arm == "main":
            arms[arm].update(outcome=outcome(found["low"], found["high"], predicted), reading=reading(found["low"], found["high"], predicted, noisier), gates_or_more=gates_or_more(fit))
        else:
            arms[arm]["by_family"] = {f: family_interval([p for p in mine if p["family"] == f]) for f in ("qaoa", "random")}
    return pairs, dict(source=jobs[0]["source"], jobs=[j["job_id"] for j in jobs], comparison="CANDOR minus SABRE from the same placement, Hellinger fidelity", arms=arms)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=DIR)
    ap.add_argument("--check", metavar="JOB_ID")
    args = ap.parse_args()
    if args.check:
        return check(args.dir, args.check)
    pairs, summary = analyse(args.dir)
    write_csv(f"{args.dir}/pairs.csv", pairs)
    with open(f"{args.dir}/summary.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, indent=1)
        f.write("\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
