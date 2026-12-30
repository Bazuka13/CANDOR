"""What does the greedy placement take from the calibration? (docs/DECISIONS.md, D-108.) Reads files only. Writes results/hardware_v3/greedy_use.json.

The 18 circuits of hardware job 1 are placed twice: with the reported two-qubit errors, and with all errors equal. The errors are those of results/hardware_v4/calibration.json,
whose two-qubit values are the ones job 1 ran on. The last entry counts how often the placement "scored without error rates" of results/real_calibration/rows.csv is the greedy one.
"""
from __future__ import annotations

import csv, json, os, sys
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

from candor.circuit import DependencyDAG, prepare_circuit  # noqa: E402
from candor.pipeline import FROZEN_V0_2  # noqa: E402
from candor.placement import _construct, greedy_placement  # noqa: E402
from hw3_circuits import builders  # noqa: E402
from hw4_power import stored_device  # noqa: E402


def main():
    hw, build = stored_device()[0], builders()
    with open("results/hardware_v3/jobs.jsonl", encoding="utf-8") as f:
        sent = {p["circuit"]: p["l2p_initial"] for p in json.loads(f.readline())["pubs"] if p["placement"] == "greedy"}
    dags = {c: DependencyDAG(prepare_circuit(build[c]())) for c in sent}
    reported, equal = ({c: place(d) for c, d in dags.items()} for place in (lambda d: greedy_placement(d, hw), lambda d: _construct(d, hw, None, lambda p: 0.0)))
    if any([hw.origin[p] for p in reported[c]] != sent[c] for c in sent):
        raise SystemExit("the placements of job 1 are not reproduced")
    most = max(map(len, hw.adj))
    with open("results/real_calibration/rows.csv", newline="", encoding="utf-8") as f:
        rows = {(r["circuit"], r["device"], r["configuration"]): r["layout"] for r in csv.DictReader(f)}
    control = [(c, d) for c, d, k in rows if k == "scored without errors"]
    out = dict(device="ibm_fez", usable_qubits=hw.n, best_connected_qubits=sum(len(a) == most for a in hw.adj), circuits=len(sent), placements_changed_by_equal_errors=sum(reported[c] != equal[c] for c in sent),
               frozen_configuration_cuts_out_a_region=FROZEN_V0_2["region"], control_placements=len(control), control_is_the_greedy_placement=sum(rows[c, d, "scored without errors"] == rows[c, d, "frozen"] for c, d in control))
    with open("results/hardware_v3/greedy_use.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(out)


if __name__ == "__main__":
    main()
