"""Experiment 2 with SABRE at 5 and at 20 trials, next to each other. Written and committed before the repeat was scored (docs/HARDWARE_PREREG_V4.md, section 10).

Nothing is pooled. Gives both results, the repeat split into pairs whose SABRE circuit changed and pairs where 20 trials gave the circuit of 5 trials again, and the difference between the runs on the same circuits.
The runs were on different days, so that difference is not only the effect of the trials: the unchanged pairs show how much a repeat alone moves.
Reads files only. Writes results/hardware_v4/trials_20/both.json.
"""
from __future__ import annotations

import csv, json, os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

from hw3_analyse import family_interval  # noqa: E402

FIRST = "results/hardware_v4"
REPEAT = f"{FIRST}/trials_20"


def pairs(directory):
    with open(f"{directory}/pairs.csv", encoding="utf-8") as f:
        return {r["circuit"]: dict(r, **{k: float(r[k]) for k in ("measured_difference", "predicted_hellinger_difference", "hellinger_candor", "hellinger_sabre", "swaps_candor", "swaps_sabre")}) for r in csv.DictReader(f) if r["arm"] == "main"}


def gain(rows):
    found = family_interval(rows)
    return dict(circuits=len(rows), **{k: found[k] for k in ("mean", "low", "high")}, predicted=sum(r["predicted_hellinger_difference"] for r in rows) / len(rows), swaps=sum(r["swaps_candor"] - r["swaps_sabre"] for r in rows) / len(rows), wins=sum(r["measured_difference"] > 0 for r in rows))


def main():
    a, b = pairs(FIRST), pairs(REPEAT)
    if set(a) != set(b):
        raise SystemExit("the two runs do not hold the same circuits")
    with open(f"{REPEAT}/jobs.jsonl", encoding="utf-8") as f:
        same = {p["circuit"]: p["same_circuit_as_with_5_trials"] for line in f for p in json.loads(line)["pubs"] if p["router"] == "sabre"}
    changed, kept = [c for c in b if not same[c]], [c for c in b if same[c]]
    moved = lambda names: {k: v for k, v in family_interval([dict(b[c], measured_difference=b[c]["measured_difference"] - a[c]["measured_difference"]) for c in names]).items() if k in ("mean", "low", "high")}
    out = dict(source="HARDWARE", trials_5=gain(list(a.values())), trials_20=gain(list(b.values())),
               trials_20_changed_circuits=gain([b[c] for c in changed]), trials_20_same_circuits=gain([b[c] for c in kept]), trials_5_on_the_changed_circuits=gain([a[c] for c in changed]), trials_5_on_the_same_circuits=gain([a[c] for c in kept]),
               repeat_minus_first=dict(all=moved(list(b)), changed=moved(changed), same=moved(kept)))
    with open(f"{REPEAT}/both.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
