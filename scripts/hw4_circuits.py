"""The circuits of hardware experiment 2, CANDOR against SABRE (docs/HARDWARE_PREREG_V4.md). Nothing is routed here and no account is used.

  main        QAOA on random graphs: the last 180 entries of the committed list of experiment 1, which walks that list from the front. In list order.
  unselected  12 circuits drawn at random, 2 QAOA and 2 random ones on each of 8, 9 and 10 qubits. The draw sees no prediction of any kind.

Every circuit is used with each RZZ written as CX, RZ, CX. The only filter is that of experiment 1, on the ideal output: uniform noise must score below 0.90 and no outcome may
have more than 0.25, or there is nothing to measure. Writes results/hardware_v4/circuits.json. Usage: python scripts/hw4_circuits.py
"""
from __future__ import annotations

import json, os, random, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

from candor.circuit import prepare_circuit  # noqa: E402
from hw3_circuits import PATH as FIRST_LIST, PEAK_MAX, UNIFORM_MAX, builders as qaoa_builders, ideal_distribution, uniform_fidelity  # noqa: E402
from scripts.decomposed_set import decomposed  # noqa: E402
from scripts.expanded_set import fingerprint  # noqa: E402
from scripts.independent_set import committed_rows  # noqa: E402

DIR = "results/hardware_v4"
PATH, DRAW_SEED, WIDTHS, MAIN, POOL = f"{DIR}/circuits.json", 20261230, (8, 9, 10), 180, 60
PAIRS_PER_JOB = 18                                              # three jobs, 54 circuits: 97% power (HARDWARE_PREREG_V4.md, section 3)
NOISE_FACTOR = 1.94                                             # ln(0.3673) / ln(0.5964): the greedy versions of job 1 lost this much more signal than the model says (job_1_diagnostics.json)


def builders():
    return {name: (lambda build=build: decomposed(build())) for name, build in qaoa_builders().items()}


def main():
    build, families = builders(), {r["circuit"]: r["family"] for r in committed_rows()}
    with open(FIRST_LIST, encoding="utf-8") as f:
        listed = [e["circuit"] for e in json.load(f)["candidates"]["qaoa"]]

    def entry(name, family):
        circuit = build[name]()
        ideal = ideal_distribution(circuit)
        return dict(circuit=name, family=family, n_qubits=circuit.num_qubits, gate_list_sha256_16=fingerprint(prepare_circuit(circuit)), uniform_vs_ideal_F=round(uniform_fidelity(ideal, circuit.num_qubits), 4), likeliest_outcome=round(max(ideal.values()), 4))

    fits = lambda e: e["uniform_vs_ideal_F"] < UNIFORM_MAX and e["likeliest_outcome"] <= PEAK_MAX
    first = [entry(name, "qaoa") for name in listed[-MAIN:]]
    pools = dict(qaoa=[entry(name, "qaoa") for name in listed[-MAIN - POOL:-MAIN]], random=[e for e in (entry(name, "random") for name, family in sorted(families.items()) if family == "random") if fits(e)])
    rng, drawn = random.Random(DRAW_SEED), []
    for family, pool in pools.items():
        for n in WIDTHS:
            drawn += rng.sample([e for e in pool if e["n_qubits"] == n], 2)
    os.makedirs(DIR, exist_ok=True)
    with open(PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(rules="docs/HARDWARE_PREREG_V4.md", device="ibm_fez", shots=4000, pairs_per_job=PAIRS_PER_JOB, noise_factor_from_job_1=NOISE_FACTOR, draw_seed=DRAW_SEED, drawn_from={k: len(v) for k, v in pools.items()}, main=first, unselected=drawn), f, indent=1)
        f.write("\n")
    print(len(first), "main,", {k: len(v) for k, v in pools.items()}, "in the pools; drawn:", [e["circuit"] for e in drawn], "all fit:", all(map(fits, first + drawn)))


if __name__ == "__main__":
    main()
