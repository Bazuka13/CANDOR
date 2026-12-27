"""The independent test set shares no problem with anything used before, and the check behind that claim can fail."""
from __future__ import annotations

import os, random, sys

import networkx as nx
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from candor.benchmarks import qaoa_maxcut, random_cx  # noqa: E402
from candor.circuit import prepare_circuit  # noqa: E402
from scripts import expanded_set as development, independent_set as independent  # noqa: E402


@pytest.fixture(autouse=True)
def in_root(monkeypatch):
    monkeypatch.chdir(ROOT)


def committed_graph(row):
    g = nx.Graph([tuple(map(int, e.split("-"))) for e in row["edges"].split()])
    g.add_nodes_from(range(int(row["n_qubits"])))
    return g


def test_the_circuits_match_the_committed_seed_list():
    independent.check_against_committed()


def test_no_committed_graph_is_a_development_graph():
    """Without the shortcuts of the script: every committed edge list against every development graph."""
    rows = [r for r in independent.committed_rows() if r["family"] == "qaoa"]
    mine = [committed_graph(r) for r in rows]
    used = [independent.graph_of(prepare_circuit(e["build"]())) for e in development.expanded_set() if e["family"] == "qaoa"]
    assert len(mine) == len(used) == 60 and all(nx.is_connected(g) for g in mine)
    assert not any(nx.is_isomorphic(g, h) for g in mine for h in used)
    assert not any(nx.is_isomorphic(g, h) for i, g in enumerate(mine) for h in mine[:i])


def test_only_seeded_families_are_held_out():
    rows = independent.committed_rows()
    assert {r["family"] for r in rows if r["held_out"] == "True"} == {"qaoa", "random"}
    assert {(r["family"], r["n_qubits"]) for r in rows if r["held_out"] == "False"} == {("qft", "8"), ("qft", "9"), ("qft", "10"), ("ghz", "9"), ("ghz", "10")}


def test_renamed_copies_are_found():
    graphs, circuits = independent.known(("development",))
    for entry in (e for e in development.expanded_set() if e["name"] in ("qaoa_10", "rand_8_s1002")):
        circuit = prepare_circuit(entry["build"]())
        order = list(range(circuit.num_qubits))
        random.Random(1).shuffle(order)
        copy = circuit.copy_empty_like()
        for inst in circuit.data:
            copy.append(inst.operation, [order[circuit.find_bit(q).index] for q in inst.qubits])
        found = graphs.match(independent.graph_of(copy)) if entry["family"] == "qaoa" else circuits.match(independent.dependencies(copy))
        assert found is not None and found[0] == "development"


def test_order_of_gates_matters_for_random_circuits():
    circuit = prepare_circuit(random_cx(8, depth=6, seed=1002))
    pairs = [i for i in circuit.data if len(i.qubits) == 2]
    changed = circuit.copy_empty_like()
    for inst in reversed(pairs):
        changed.append(inst.operation, inst.qubits)
    assert not nx.is_isomorphic(independent.dependencies(circuit), independent.dependencies(changed))


def test_a_graph_gives_the_circuit_of_the_development_generator():
    edges = list(nx.random_regular_graph(3, 10, seed=3).edges)
    text = lambda qc: [(i.operation.name, tuple(i.operation.params), tuple(qc.find_bit(q).index for q in i.qubits)) for i in qc.data]
    assert text(independent.qaoa_on(10, edges)) == text(qaoa_maxcut(10, p=1, degree=3, seed=3))
