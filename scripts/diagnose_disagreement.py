"""Explain the one instance where CANDOR used fewer SWAPs than MQT QMAP's exact mapper.

qft_6 on a 2x3 grid, both from QMAP's own layout: CANDOR 5, QMAP 6. An exact solver cannot be
beaten on its own problem, so either CANDOR is wrong or the problems differ. This script
reproduces the instance, verifies CANDOR's circuit, tests four candidate explanations, then
tests the one that holds: QMAP keeps the two-qubit gates in the order the circuit lists them,
CANDOR only in dependency order.

Everything is written to results/optimality_check/disagreement/.
Usage: python scripts/diagnose_disagreement.py      (about 30 s; needs mqt.qmap)
"""
from __future__ import annotations

import io, itertools, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mqt.core.plugins.qiskit import mqt_to_qiskit, qiskit_to_mqt  # noqa: E402
from mqt.qmap import sc  # noqa: E402
from qiskit import QuantumCircuit, qasm2  # noqa: E402
from qiskit.quantum_info import Operator  # noqa: E402

from candor.pipeline import build_routed_circuit, route  # noqa: E402
from candor.verify import check_physical_circuit, check_unitary_transpiled  # noqa: E402
from scripts.recheck_optimality import exact_min_swaps, gate_list, predecessor_masks  # noqa: E402
from scripts.verify_optimality import instances  # noqa: E402

NAME, OUT = "qft_6@grid_2x3", "results/optimality_check/disagreement"


def save(name, text):
    with io.open(f"{OUT}/{name}", "w", encoding="utf-8", newline="\n") as f:
        f.write(text if text.endswith("\n") else text + "\n")


def signature(circ):
    return [(o.name, tuple(round(float(p), 12) for p in o.params), q) for o, q in gate_list(circ)]


def qmap_exact(circ, hw):
    cfg = sc.Configuration()
    cfg.method, cfg.timeout, cfg.use_subsets = sc.Method.exact, 90_000, False
    cfg.pre_mapping_optimizations = cfg.post_mapping_optimizations = False
    coupling = {(int(a), int(b)) for u, v in hw.edges for a, b in ((u, v), (v, u))}
    given = qiskit_to_mqt(circ)
    mapped, res = sc.map_(given, sc.Architecture(hw.n, coupling), cfg)
    return given, mapped, res


def main():
    os.makedirs(OUT, exist_ok=True)
    inst = next(i for i in instances(6, 6) if i["instance"] == NAME)
    circ, hw = inst["circuit"], inst["hw"]
    edges = [(int(a), int(b)) for a, b in hw.edges]
    given, mapped, res = qmap_exact(circ, hw)
    p2l = {int(k): int(v) for k, v in mapped.initial_layout.items()}
    l2p = tuple(next(p for p, l in p2l.items() if l == q) for q in range(circ.num_qubits))
    out_perm = {int(k): int(v) for k, v in mapped.output_permutation.items()}
    qmap_qc = mqt_to_qiskit(mapped)
    n_swaps = sum(i.operation.name == "swap" for i in qmap_qc.data)

    r, info = route(circ, hw, method="A*-noise", beta=0.0, weight=1.0, restrict_swaps=False,
                    max_nodes=300_000, time_limit=None, placement="greedy", initial_layout=l2p, verify=True)
    phys = build_routed_circuit(r, info)
    check_physical_circuit(phys, hw, label=NAME)                 # raises if illegal
    unitary = check_unitary_transpiled(circ, phys, tuple(r.l2p_init), tuple(r.l2p_final))

    gates = gate_list(circ)
    every = list(itertools.permutations(range(circ.num_qubits)))
    exact = {}
    for rule in ("written", "dependency"):
        m = predecessor_masks(gates, rule)
        exact[rule] = {"from_qmap_layout": exact_min_swaps(gates, m, edges, [l2p])[0],
                       "over_all_720_layouts": exact_min_swaps(gates, m, edges, every)[0]}

    # Hand QMAP the same circuit with its gates listed in the order CANDOR executed them.
    dag = info["dag"]
    order = [op[1] for op in r.ops if op[0] != "swap"]
    reordered = QuantumCircuit(circ.num_qubits, global_phase=circ.global_phase)
    for k in order:
        reordered.append(dag.gates[k].op, list(dag.gates[k].qubits))
    same_unitary = bool(Operator(reordered).equiv(Operator(circ)))
    _, _, res2 = qmap_exact(reordered, hw)

    report = {
        "instance": NAME, "qmap_layout_logical_to_physical": list(l2p),
        "qmap_swaps": int(res.output.swaps), "candor_swaps": int(r.swaps),
        "candor_output": {
            "swap_gates_in_circuit": sum(i.operation.name == "swap" for i in phys.data),
            "check_physical_circuit": "passed", "check_unitary_transpiled": unitary.label,
            "unitary_reason": unitary.reason, "optimal_flag": bool(r.optimal), "fallback": bool(r.fallback)},
        "hypotheses": {
            "a_final_permutation": {
                "holds": out_perm == p2l, "qmap_initial_layout": p2l, "qmap_output_permutation": out_perm,
                "finding": "QMAP also leaves the qubits permuted, so neither tool pays to restore them."},
            "b_counting": {
                "holds": n_swaps != int(res.output.swaps), "qmap_reported_swaps": int(res.output.swaps),
                "swap_gates_in_qmap_circuit": n_swaps, "finding": "Both tools count inserted SWAP gates."},
            "c_not_run_exact": {
                "holds": bool(res.timeout) or exact["written"]["over_all_720_layouts"] != int(res.output.swaps),
                "timeout": bool(res.timeout), "independent_minimum_for_qmaps_problem": exact["written"]["over_all_720_layouts"],
                "finding": "QMAP finished, and an independent search confirms 6 is the true minimum of its problem."},
            "d_different_input": {
                "holds": not signature(circ) == signature(mqt_to_qiskit(given)) == signature(info["circ"]),
                "gates": len(gates), "finding": "Both tools received the same gates, angles and qubits in the same order."}},
        "explanation_gate_order": {
            "holds": exact["written"]["from_qmap_layout"] == int(res.output.swaps)
                     and exact["dependency"]["from_qmap_layout"] == int(r.swaps)
                     and int(res2.output.swaps) == int(r.swaps) and same_unitary,
            "independent_exact_minimum": exact,
            "qmap_on_candors_gate_order": {"swaps": int(res2.output.swaps), "same_unitary_as_original": same_unitary}}}
    save("diagnosis.json", json.dumps(report, indent=2))
    save("circuit.qasm", qasm2.dumps(circ))
    save("circuit_in_candor_order.qasm", qasm2.dumps(reordered))
    save("candor_routed.qasm", qasm2.dumps(phys))
    save("qmap_routed.qasm", qasm2.dumps(qmap_qc))
    save("coupling_map.json", json.dumps({"device": "grid_2x3", "qubits": hw.n, "edges": edges}))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
