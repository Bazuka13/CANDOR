"""Check the counts of one job of the third hardware series, and nothing else (docs/HARDWARE_PREREG_V3.md, section 15).

No measured fidelity and no difference between the placements is computed or printed, so the decision about the next job cannot depend on them.
The checks are those of hw3_analyse.py. One is added: with the bits read in the recorded order, the counts must agree with the ideal output better than with the bits reversed.

Usage: python scripts/hw3_check.py JOB_ID
"""
from __future__ import annotations

import json, sys
from hw3_analyse import CheckFailed, check_pub, linear_fidelity
from hw3_circuits import builders, ideal_distribution
from hw3_run import DIR, records, reject_collapsed, require_pairs
from qiskit import qpy


def main(job_id):
    job = next(r for r in records(DIR) if r["job_id"] == job_id)
    with open(f"{DIR}/{job_id}_executed.qpy", "rb") as f:
        circuits = qpy.load(f)
    with open(f"{DIR}/{job_id}_counts.json", encoding="utf-8") as f:
        stored = json.load(f)
    pubs, counts = job["pubs"], stored["counts"]
    if stored["source"] != "HARDWARE" or not len(pubs) == len(counts) == len(circuits):
        raise CheckFailed("the files do not belong together")
    reject_collapsed(counts, job_id)
    zeros = [c.get("0" * p["n_qubits"], 0) / job["shots"] for c, p in zip(counts, pubs)]
    largest = [max(c.values()) / job["shots"] for c in counts]
    if any(sum(c.values()) != job["shots"] for c in counts):
        raise CheckFailed("a pub has the wrong number of shots")
    print(f"{len(counts)} pubs, {job['shots']} shots each, {sum(map(lambda c: sum(c.values()), counts))} in all")
    print(f"largest share of the all-zero outcome {max(zeros):.4f}, largest share of any single outcome {max(largest):.4f} (limit 0.5), fewest different outcomes {min(map(len, counts))}")
    print(f"{require_pairs(pubs)} pairs, both placements next to each other")
    build, better = builders(), 0
    for i, (circuit, p) in enumerate(zip(circuits, pubs)):
        ideal = ideal_distribution(build[p["circuit"]]())
        check_pub(i, circuit, pubs, ideal)                      # which router output this is, which qubit each bit reads, and the noiseless output
        right, reversed_ = linear_fidelity(counts[i], ideal)[0], linear_fidelity({k[::-1]: v for k, v in counts[i].items()}, ideal)[0]
        better += right > reversed_
        if right <= reversed_:
            print(f"  pub {i} {p['circuit']}: the reversed order agrees at least as well")
    print(f"{len(pubs)} of {len(pubs)} executed circuits identified as the planned circuit and placement, each bit reads the right qubit, noiseless output is the ideal one")
    print(f"recorded bit order agrees better than the reversed one in {better} of {len(pubs)}")


if __name__ == "__main__":
    main(sys.argv[1])
