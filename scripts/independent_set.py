"""The independent test set of docs/INDEPENDENT_TEST_SET.md: circuits, independence check and seed list.

The first test set (scripts/fresh_set.py) reused the generator of the development set, and 53 of its 60 QAOA
circuits turned out to be development graphs again. Here every circuit is compared with every circuit used before:

  QAOA    the graphs must not be isomorphic. Exact test (VF2), not a hash.
  random  the circuits must not have the same two-qubit gates in the same dependency order after any renaming of the
          qubits. Gate names, angles and one-qubit gates are ignored, so near copies are caught as well.

QFT and GHZ have no seed: QFT on 5 qubits is always the same circuit. No held-out test is possible for them. They are run at
widths nobody used before, marked held_out = False, and never pooled with the other two families.

A candidate that fails is removed and the next seed is tried. Nothing is routed here, so no choice depends on a result.

Usage: python scripts/independent_set.py          writes results/independent_set/{seed_list,removed,overlap}.csv
       python scripts/independent_set.py --check  repeats every comparison and compares with the committed files
"""
from __future__ import annotations

import csv, itertools, os, random, sys
from functools import lru_cache
import networkx as nx
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from qiskit import QuantumCircuit  # noqa: E402

from candor.benchmarks import SUITE, ghz, qaoa_maxcut, qft, random_cx  # noqa: E402
from candor.circuit import prepare_circuit  # noqa: E402
from scripts import expanded_set as development, fresh_set as first_test  # noqa: E402
from scripts.week3_common import RANDOM_SET_DEPTH, RANDOM_SET_WIDTHS, n_2q_gates, write_csv  # noqa: E402

OUT_DIR = "results/independent_set"
SEED_LIST, REMOVED, OVERLAP = (os.path.join(OUT_DIR, f"{n}.csv") for n in ("seed_list", "removed", "overlap"))
CALIBRATION_SEEDS = (4, 5)
FIRST_GRAPH_SEED, FIRST_RANDOM_SEED, PER_WIDTH = 6000, 5000, 30
NO_SEED = (("qft", qft, (8, 9, 10)), ("ghz", ghz, (9, 10)))      # deterministic families, at unused widths

regular = lambda d: lambda n, s: nx.random_regular_graph(d, n, seed=s)
density = lambda p: lambda n, s: nx.gnp_random_graph(n, p, seed=s)
ladder, square = (lambda n, s: nx.ladder_graph(n // 2)), (lambda n, s: nx.grid_2d_graph(3, 3))
barbell = lambda n, s: nx.barbell_graph(n // 2, n % 2)        # two complete graphs, joined directly or through one vertex
# (kind, group of kinds, generator, {width: how many graphs}). Fixed before anything was routed: 20 + 30 + 10 = 60.
KINDS = (("3-regular", "regular", regular(3), {10: 4}),         # all connected ones that no earlier experiment used
         ("4-regular", "regular", regular(4), {7: 2, 8: 3, 9: 3, 10: 4}),
         ("5-regular", "regular", regular(5), {8: 2, 10: 2}),
         *((f"random p={p}", "random graph", density(p), {7: 2, 8: 2, 9: 3, 10: 3}) for p in (0.25, 0.5, 0.75)),
         ("cycle", "structured", lambda n, s: nx.cycle_graph(n), {8: 1, 9: 1, 10: 1}),
         ("ladder", "structured", ladder, {8: 1, 10: 1}),
         ("barbell", "structured", barbell, {7: 1, 8: 1, 9: 1, 10: 1}),
         ("3x3 grid", "structured", square, {9: 1}))


def relabelled(graph, seed):
    """The same graph with shuffled vertex numbers and edges, so that no numbering follows the structure."""
    rng, names = random.Random(seed), list(range(len(graph)))
    rng.shuffle(names)
    number = dict(zip(sorted(graph), names))
    edges = [(number[u], number[v]) for u, v in graph.edges]
    rng.shuffle(edges)
    return edges


def qaoa_on(n, edges, gamma=0.7, beta=0.4):
    """`qaoa_maxcut` with one layer, on a given graph instead of a random regular one."""
    qc = QuantumCircuit(n)
    qc.h(range(n))
    for u, v in edges:
        qc.rzz(2.0 * gamma, u, v)
    qc.rx(2.0 * beta, range(n))
    return qc


def graph_of(circuit):
    """The interaction graph of a QAOA circuit."""
    g = nx.Graph([tuple(circuit.find_bit(q).index for q in i.qubits) for i in circuit.data if i.operation.name == "rzz"])
    g.add_nodes_from(range(circuit.num_qubits))
    return g


def dependencies(circuit):
    """Two-qubit gates only. An edge says that both gates act on one qubit, one directly after the other."""
    g, last = nx.MultiDiGraph(), {}
    for k, inst in enumerate(i for i in circuit.data if len(i.qubits) == 2):
        g.add_node(k)
        for q in inst.qubits:
            if q in last:
                g.add_edge(last[q], k)
            last[q] = k
    return g


class Known:
    """What has been used, and the first match of a new graph among it. Only pairs that agree on cheap invariants reach VF2."""

    def __init__(self):
        self.seen, self.compared, self.exact = {}, 0, 0

    @staticmethod
    def key(g):
        """Equal for isomorphic graphs: sizes, and per vertex its degrees, or its triangles and distances to the others."""
        if g.is_directed():
            return len(g), g.number_of_edges(), tuple(sorted((g.in_degree(v), g.out_degree(v)) for v in g))
        triangles, far = nx.triangles(g), dict(nx.all_pairs_shortest_path_length(g))
        return len(g), g.number_of_edges(), tuple(sorted((triangles[v], tuple(sorted(far[v].values()))) for v in g))

    def match(self, g):
        self.compared += sum(map(len, self.seen.values()))
        for where, other in self.seen.get(self.key(g), ()):
            self.exact += 1
            if nx.is_isomorphic(g, other):
                return where
        return None

    def add(self, g, where):
        self.seen.setdefault(self.key(g), []).append((where, g))


@lru_cache(maxsize=1)
def used_before():
    """(source, name, family, circuit) of everything routed earlier. The development set comes first, so matches name it first."""
    out = [("development", e["name"], e["family"], e["build"]) for e in development.expanded_set()]
    out += [("first test set", e["name"], e["family"], e["build"]) for e in first_test.fresh_set()]
    out += [("benchmark suite", k, "qaoa" if k.startswith("qaoa") else "other", f) for k, f in SUITE.items()]
    out += [("scaling sweep", f"qaoa_{n}_s{s}", "qaoa", lambda n=n, s=s: qaoa_maxcut(n, p=1, degree=3, seed=s)) for n in (6, 8, 10) for s in (0, 1, 2)]
    out += [("scaling sweep", f"rand_{n}_s{s}", "random", lambda n=n, s=s: random_cx(n, depth=6, seed=s)) for n in (6, 8, 10) for s in (2000, 2001, 2002)]
    out += [("optimality check", f"qaoa_{n}", "qaoa", lambda n=n: qaoa_maxcut(n, p=1, degree=3 if n % 2 == 0 else 2, seed=1)) for n in range(5, 11)]
    out += [("optimality check", f"rand_{n}", "random", lambda n=n: random_cx(n, depth=6, seed=1)) for n in range(5, 11)]
    out += [("optimality check", f"{family}_{n}", family, lambda n=n, make=make: make(n)) for family, make, _ in NO_SEED for n in (5, 6, 7)]
    return [(source, name, family, prepare_circuit(build())) for source, name, family, build in out]


def known(sources=None):
    graphs, circuits = Known(), Known()
    for source, name, family, circuit in used_before():
        if sources is None or source in sources:
            (graphs if family == "qaoa" else circuits).add(graph_of(circuit) if family == "qaoa" else dependencies(circuit), (source, name))
    return graphs, circuits


@lru_cache(maxsize=1)
def generated():
    """The entries, the removed candidates and the number of comparisons."""
    graphs, circuits = known()
    entries, removed = [], []
    for kind, kinds, make, widths in KINDS:
        for n, wanted in widths.items():
            seeds, found = itertools.count(FIRST_GRAPH_SEED), 0
            while found < wanted:
                s = next(seeds)
                assert s < FIRST_GRAPH_SEED + 20_000, f"no unused {kind} graph on {n} vertices left"
                edges = relabelled(make(n, s), s)
                name, g = f"qaoa_{n}_{kind.replace(' ', '-').replace('=', '')}_s{s}", nx.Graph(edges)
                g.add_nodes_from(range(n))
                clash = ("", "") if nx.is_connected(g) else ("not connected", "")
                clash = clash if clash[0] else graphs.match(g) or ("", "")
                if clash[0]:
                    removed.append(dict(candidate=name, family="qaoa", kind=kind, n_qubits=n, seed=s, reason="not connected" if clash[0] == "not connected" else "same graph",
                                        used_in=clash[0] if clash[1] else "", same_as=clash[1]))
                    continue
                graphs.add(g, ("this set", name))
                entries.append(dict(name=name, family="qaoa", kind=kind, kinds=kinds, n=n, seed=s, edges=" ".join(f"{u}-{v}" for u, v in edges),
                                    build=lambda n=n, edges=tuple(edges): qaoa_on(n, edges)))
                found += 1
    for family, make, widths in NO_SEED:
        for n in widths:
            circuit = prepare_circuit(make(n))
            assert circuits.match(dependencies(circuit)) is None, f"{family} on {n} qubits was used before"
            circuits.add(dependencies(circuit), ("this set", f"{family}_{n}"))
            entries.append(dict(name=f"{family}_{n}", family=family, kind=family, kinds="no seed", n=n, seed=None, edges="", build=lambda n=n, make=make: make(n)))
    for i, w in enumerate(RANDOM_SET_WIDTHS):
        seeds, found = itertools.count(FIRST_RANDOM_SEED + 100 * i), 0
        while found < PER_WIDTH:
            s = next(seeds)
            g, name = dependencies(prepare_circuit(random_cx(w, depth=RANDOM_SET_DEPTH, seed=s))), f"rand_{w}_s{s}"
            clash = circuits.match(g)
            if clash:
                removed.append(dict(candidate=name, family="random", kind="random", n_qubits=w, seed=s, reason="same two-qubit gates in the same order" if len(g) else "no two-qubit gate",
                                    used_in=clash[0], same_as=clash[1]))
                continue
            circuits.add(g, ("this set", name))
            entries.append(dict(name=name, family="random", kind="random", kinds="random", n=w, seed=s, edges="", build=lambda w=w, s=s: random_cx(w, depth=RANDOM_SET_DEPTH, seed=s)))
            found += 1
    return entries, removed, dict(graph_pairs=graphs.compared, graph_pairs_tested_exactly=graphs.exact, circuit_pairs=circuits.compared, circuit_pairs_tested_exactly=circuits.exact)


def independent_set():
    return generated()[0]


def seed_rows():
    rows = []
    for e in independent_set():
        circuit = prepare_circuit(e["build"]())
        pairs = len(graph_of(circuit).edges) if e["family"] == "qaoa" else None
        rows.append(dict(circuit=e["name"], family=e["family"], held_out=e["family"] in ("qaoa", "random"), kind=e["kind"], kinds=e["kinds"], n_qubits=e["n"], seed=e["seed"], group=e["name"],
                         n_2q=n_2q_gates(circuit), density=None if pairs is None else round(2 * pairs / e["n"] / (e["n"] - 1), 4), edges=e["edges"], sha256_16=development.fingerprint(circuit)))
    return rows


def overlap_rows():
    """Test circuits found among the development circuits, and among everything used before: this set, and the first one with the same test."""
    out, old = [], [(e["name"], e["family"], prepare_circuit(e["build"]())) for e in first_test.fresh_set()]
    new = [(e["name"], e["family"], prepare_circuit(e["build"]())) for e in independent_set()]
    everything = tuple(dict.fromkeys(s for s, *_ in used_before()))
    for test, circuits, against, sources in (("first test set", old, "development", ("development",)), ("independent test set", new, "development", ("development",)),
                                             ("independent test set", new, "everything used before", everything)):
        graphs, others = known(sources)
        for family in ("qaoa", "random", "qft", "ghz"):
            mine = [(name, graph_of(c) if family == "qaoa" else dependencies(c)) for name, f, c in circuits if f == family]
            if not mine:
                continue
            table, trivial = graphs if family == "qaoa" else others, sum(len(g) == 0 for _, g in mine)
            start = table.compared
            hits = sum(table.match(g) is not None for _, g in mine)
            out.append(dict(test_set=test, compared_with=against, family=family, circuits=len(mine), comparisons=table.compared - start, duplicates=hits, duplicates_without_two_qubit_gates=trivial if hits else 0))
    return out


def committed_rows(path=SEED_LIST):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check_against_committed():
    text = lambda rows: [{k: "" if v is None else str(v) for k, v in r.items()} for r in rows]
    if text(seed_rows()) != committed_rows() or text(generated()[1]) != committed_rows(REMOVED):
        raise SystemExit(f"the circuits no longer match {SEED_LIST}")


if __name__ == "__main__":
    rows, removed, overlap = seed_rows(), generated()[1], overlap_rows()
    if "--check" in sys.argv:
        check_against_committed()
        assert [{k: str(v) for k, v in r.items()} for r in overlap] == committed_rows(OVERLAP)
        print("circuits, removed candidates and comparisons match the committed files")
    else:
        write_csv(SEED_LIST, rows), write_csv(REMOVED, removed), write_csv(OVERLAP, overlap)
    assert len({r["sha256_16"] for r in rows}) == len(rows)
    assert not any(r["duplicates"] for r in overlap if r["test_set"] == "independent test set")
    for r in overlap:
        print(r)
    count = lambda *k: sum(all(r[a] == b for a, b in k) for r in removed)
    print("removed:", {(f, why, src): count(("family", f), ("reason", why), ("used_in", src)) for f, why, src in sorted({(r["family"], r["reason"], r["used_in"]) for r in removed})})
    print("comparisons while generating:", generated()[2])
    for kind in dict.fromkeys(r["kind"] for r in rows):
        mine = [r for r in rows if r["kind"] == kind]
        print(f"  {kind:14s} {len(mine):3d} circuits, widths {sorted({r['n_qubits'] for r in mine})}, two-qubit gates {min(r['n_2q'] for r in mine)}-{max(r['n_2q'] for r in mine)}, "
              f"density {min((r['density'] or 0) for r in mine):.2f}-{max((r['density'] or 0) for r in mine):.2f}")
    print("total", len(rows))
