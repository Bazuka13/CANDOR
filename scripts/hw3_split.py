"""Why did the scored placement win in jobs 1 and 2 of hardware experiment 1? Exploratory: written on 31 December 2026, after the results were known. HARDWARE.

1. Job 2 split by coupler 102-103, which IBM reports at 11.6% error.
2. How much signal the circuits lost against the noise model, by place and day. The greedy circuits of job 1 ran where job A of experiment 2 ran a day later, on the same reported errors.

The noise factor is ln(mean measured linear score) / ln(mean predicted one): 1 if the model is right, 2 if the device is twice as noisy. Intervals are 95%, bootstrap over circuits.
Reads files only. Needs the output of scripts/hw3_analyse.py and scripts/hw4_analyse.py. Writes results/hardware_v3/split.json.
"""
from __future__ import annotations

import csv, json, os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import numpy as np  # noqa: E402

from hw3_analyse import family_interval  # noqa: E402

ONE, TWO, BAD, SEED, RESAMPLES = "results/hardware_v3", "results/hardware_v4", "102-103", 20261231, 4000


def lines(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f] if path.endswith("l") else list(csv.DictReader(f))


def factor(rows):
    return float(np.log(np.mean([l for _, l in rows])) / np.log(np.mean([p["predicted_linear"] for p, _ in rows])))


def draws(rows):
    names = sorted({p["circuit"] for p, _ in rows})
    of = {n: [r for r in rows if r[0]["circuit"] == n] for n in names}
    rng = np.random.default_rng(SEED)
    return np.array([factor([r for i in rng.integers(0, len(names), len(names)) for r in of[names[i]]]) for _ in range(RESAMPLES)])


def limits(values):
    return dict(zip(("low", "high"), map(float, np.percentile(values, (2.5, 97.5)))))


def main():
    jobs, second = {r["day"]: r for r in lines(f"{ONE}/jobs.jsonl")}, {r["job"]: r for r in lines(f"{TWO}/jobs.jsonl")}
    pub = {(d, p["circuit"], p["placement"]): p for d, r in jobs.items() for p in r["pubs"]}
    pairs = [dict(p, day=int(p["day"]), **{k: float(p[k]) for k in ("measured_difference", "linear_difference", "predicted_hellinger_difference")}) for p in lines(f"{ONE}/pairs.csv")]
    uses = lambda p: BAD in pub[p["day"], p["circuit"], "greedy"]["couplers"]

    def gain(rows):
        f = family_interval(rows)
        return dict(circuits=len(rows), mean=f["mean"], low=f["low"], high=f["high"], predicted=float(np.mean([p["predicted_hellinger_difference"] for p in rows])), wins=sum(p["measured_difference"] > 0 for p in rows))
    first, later = ([p for p in pairs if p["day"] == d] for d in (1, 2))
    gains = {"both jobs": gain(pairs), "job 1": gain(first), "job 2": gain(later), "job 2, greedy uses 102-103": gain([p for p in later if uses(p)]), "job 2, greedy does not": gain([p for p in later if not uses(p)]),
             "both jobs without 102-103": gain([p for p in pairs if not uses(p)]), "job 1 without the circuit on a coupler above 2%": gain([p for p in first if pub[1, p["circuit"], "greedy"]["worst_coupler_error"] < 0.02])}

    measured = {(int(r["day"]), r["circuit"], r["placement"]): float(r["linear_fidelity"]) for r in lines(f"{ONE}/pubs.csv")}
    one = lambda day, arm: [(p, measured[day, p["circuit"], arm]) for p in jobs[day]["pubs"] if p["placement"] == arm]
    scores = {p["circuit"]: p for p in lines(f"{TWO}/pairs.csv")}
    two = lambda job: [(p, float(scores[p["circuit"]][f"linear_{p['router']}"])) for p in second[job]["pubs"]]
    groups = {"greedy, job 1": one(1, "greedy"), "job A of experiment 2": two("A"), "scored, job 1": one(1, "scored"), "greedy, job 2": one(2, "greedy"), "scored, job 2": one(2, "scored"), "job B of experiment 2": two("B"), "job C of experiment 2": two("C")}
    noise = {k: dict(circuits=len(rows), measured_linear=float(np.mean([l for _, l in rows])), predicted_linear=float(np.mean([p["predicted_linear"] for p, _ in rows])), factor=factor(rows), **limits(draws(rows))) for k, rows in groups.items()}
    a, b = groups["greedy, job 1"], groups["job A of experiment 2"]
    couplers = lambda rows: {c for p, _ in rows for c in p["couplers"]}
    total = sum(n for p, _ in a for n in p["couplers"].values())
    as_job_a = float(np.mean([p["predicted_linear"] ** factor(b) for p, _ in a]))
    scored, greedy = noise["scored, job 1"]["measured_linear"], noise["greedy, job 1"]["measured_linear"]
    same = dict(share_of_job_1_gates_on_couplers_of_job_a=sum(n for p, _ in a for c, n in p["couplers"].items() if c in couplers(b)) / total, ratio_of_factors=factor(a) / factor(b), **{f"ratio_{k}": v for k, v in limits(draws(a) / draws(b)).items()},
                linear_gain_of_job_1=scored - greedy, linear_gain_if_greedy_had_lost_as_little_as_job_a=scored - as_job_a, worst_reported_error_of_greedy_in_job_1=sorted((pub[1, p["circuit"], "greedy"]["worst_coupler_error"] for p in first), reverse=True)[:2])
    gates = lambda p: sum(p["couplers"].values())
    same["similar_sizes"] = {f"{low} to {high - 1} two-qubit gates": {name: dict(circuits=len(some), factor=factor(some)) for name, rows in (("greedy, job 1", a), ("job A of experiment 2", b)) for some in [[r for r in rows if low <= gates(r[0]) < high]]} for low, high in ((40, 80), (80, 130))}
    same["mean_gates"] = {"greedy, job 1": float(np.mean([gates(p) for p, _ in a])), "job A of experiment 2": float(np.mean([gates(p) for p, _ in b]))}
    def spread(day, arm):
        """Qubits that the circuits of one arm use: in one circuit, in the whole job, and how many circuits meet on the busiest qubit."""
        each = [set(p["l2p_initial"]) | set(p["l2p_final"]) | {int(q) for c in p["couplers"] for q in c.split("-")} for p in jobs[day]["pubs"] if p["placement"] == arm]
        return dict(circuits=len(each), mean_per_circuit=float(np.mean([len(q) for q in each])), fewest=min(map(len, each)), most=max(map(len, each)), in_the_job=len(set().union(*each)), circuits_on_the_busiest_qubit=max(sum(x in q for q in each) for x in set().union(*each)))
    qubits = {f"{arm}, job {day}": spread(day, arm) for day in (1, 2) for arm in ("greedy", "scored")}
    out = dict(source="HARDWARE", exploratory=True, coupler=BAD, reported_error_of_the_coupler=max(p["worst_coupler_error"] for p in jobs[2]["pubs"]), gains=gains, noise=noise, same_place_a_day_later=same, qubits_used=qubits)
    with open(f"{ONE}/split.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    for k, v in gains.items():
        print(f"{k:50s} {v['circuits']:2d}  {v['mean']:+.4f} [{v['low']:+.4f}, {v['high']:+.4f}]  predicted {v['predicted']:+.4f}  wins {v['wins']}")
    for k, v in noise.items():
        print(f"{k:28s} factor {v['factor']:.2f} [{v['low']:.2f}, {v['high']:.2f}]")
    print(same)
    for k, v in qubits.items():
        print(k, v)


if __name__ == "__main__":
    main()
