"""What was missing when block detection became the default (docs/DECOMPOSED_RZZ.md, section 10, committed before the runs).

  spot        the frozen router on RZZ as one gate: the 120 QAOA pairs (must match the record), and the 148 random pairs with RZZ
  equal-time  decomposed circuits: SABRE and t|ket> get the time CANDOR took. One process, nothing else running
  slice       writes the seed list of 20 QAOA circuits on graphs that nothing in the project used. Nothing is routed
  slice-run   routes them once
  analyse     writes results/block_default/{comparisons,share_kept}.csv

All other results with block detection are in results/decomposed_rzz/ and are read from there. SIMULATION, synthetic calibrations. Needs pytket.
Usage: python scripts/block_default.py spot
"""
from __future__ import annotations

import csv, itertools, os, sys, time
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import networkx as nx  # noqa: E402

from scripts import decomposed_rzz as rzz, decomposed_set as decomposed, independent_set as independent, run_fairness as fair  # noqa: E402
from candor.circuit import merge_zz_blocks, prepare_circuit  # noqa: E402
from candor.verify import circuit_operator  # noqa: E402
from scripts.week3_common import device, write_csv  # noqa: E402

DIR, PLAN = "results/block_default", rzz.PLAN
SPOT, EQUAL, SLICE, SLICE_ROUTES, COMPARISONS, SHARE = (f"{DIR}/{n}.csv" for n in ("one_gate", "equal_time", "slice_seed_list", "slice_routes", "comparisons", "share_kept"))
BLOCKS, GATE = "CANDOR, blocks", "CANDOR, gate-level"
SLICE_CALIBRATIONS, FIRST_SEED = (6, 7), 9000                   # samples and seeds that no earlier experiment used
SLICE_KINDS = (("4-regular", independent.regular(4), {10: 4}), ("5-regular", independent.regular(5), {10: 4}),
               *((f"random p={p}", independent.density(p), {7: 1, 8: 1, 9: 1, 10: 1}) for p in (0.25, 0.5, 0.75)))


def refuse_unless_new(target, *needed):
    if os.path.exists(target):
        raise SystemExit(f"REFUSED: {target} exists")
    for path in (PLAN, "candor", "scripts/block_default.py", *needed):
        if not fair.committed(path):
            raise SystemExit(f"REFUSED: {path} is not committed")
    os.makedirs(DIR, exist_ok=True)


def candor(circuit, hw, layout, expected, blocks=True):
    row, = fair.candor_rows(circuit, hw, layout, 10.0, expected, grid=False, method="A*-noise+comm", merge_blocks=blocks)
    return row


# --- the spot check -----------------------------------------------------------------------------------------------------------------

def spot_job(index, cal):
    entry, hw = independent.independent_set()[index], device(cal)
    circuit, out = prepare_circuit(entry["build"]()), []
    described = fair.describe("independent", index, cal, entry, circuit)
    for placement in ("G", "S")[:1 if entry["family"] == "qaoa" else 2]:
        layout = fair.place(placement, circuit, hw)
        out.append(dict(described, router=BLOCKS, placement=placement, **candor(circuit, hw, layout, fair.reference("independent", index)), layout=",".join(map(str, layout))))
    return out


def spot(workers=6):
    refuse_unless_new(SPOT)
    independent.check_against_committed()
    todo = [(i, cal) for cal in independent.CALIBRATION_SEEDS for i, e in enumerate(independent.independent_set())
            if e["family"] == "qaoa" or e["family"] == "random" and decomposed.rzz_gates(e["name"])]
    with ProcessPoolExecutor(workers) as pool:
        rows = [r for part in pool.map(spot_job, *zip(*todo), chunksize=2) for r in part]
    write_csv(SPOT, rows)
    record = {(r["circuit"], int(r["calibration"])): r for r in rzz.read("results/fairness/independent_candor.csv") if (r["placement"], r["beta"], r["setting"]) == ("G", "10.0", "k=100")}
    mine = [r for r in rows if r["family"] == "qaoa"]
    same = sum(all(str(r[c]) == record[r["circuit"], r["calibration"]][c] for c in ("swaps", "esp", "depth", "layout", "expanded")) for r in mine)
    print(f"{len(rows)} routes, all checked. QAOA: {same} of {len(mine)} pairs equal the record in SWAPs, ESP, depth, placement and states expanded")


# --- equal time ---------------------------------------------------------------------------------------------------------------------

def full_speed():
    """Windows may slow down a process without a window. This one asks for high priority and no throttling, for itself only."""
    if os.name != "nt":
        return
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.SetPriorityClass.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel.SetProcessInformation.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
    me, state = kernel.GetCurrentProcess(), (wintypes.ULONG * 3)(1, 1, 0)      # version, "execution speed", off
    if not (kernel.SetPriorityClass(me, 0x80) and kernel.SetProcessInformation(me, 4, state, ctypes.sizeof(state))):
        raise ctypes.WinError(ctypes.get_last_error())


def equal_time(workers=6):
    """The rule 'same time per pair' of scripts/run_fairness.py. The allowance is what CANDOR took on this pair, just before, with the time to find the blocks."""
    refuse_unless_new(EQUAL)
    full_speed()
    recorded = {(r["circuit"], int(r["calibration"])): r for r in rzz.read(rzz.MERGED) if r["placement"] == "D"}
    entries, out, jobs, t0 = decomposed.decomposed_set(), [], [], time.perf_counter()
    todo = [(i, cal) for cal in decomposed.CALIBRATION_SEEDS for i, e in enumerate(entries) if e["family"] in ("qaoa", "random")]
    for turn, (i, cal) in enumerate(todo[:1] + todo):         # the first one warms up and is not kept
        entry, hw = entries[i], device(cal)
        circuit = prepare_circuit(entry["build"]())
        layout = fair.place("G", circuit, hw)
        start = time.perf_counter()
        merge_zz_blocks(circuit)
        finding = time.perf_counter() - start
        res, info, _ = fair.candor_search(circuit, hw, layout, 10.0, old_rule=False, merge_blocks=True)
        swaps = fair.evaluate(info["hw"], info["dag"], res.l2p_init, res.ops, beta=10.0)["swaps"]
        if str(swaps) != recorded[entry["name"], cal]["swaps"]:
            raise SystemExit(f"{entry['name']}, calibration {cal}: the timed route differs from the record")
        allowed = res.runtime + finding
        for router, spend in (("sabre", fair.sabre_in), ("tket", fair.tket_in)):
            effort, used, (found, more) = spend(circuit, hw, layout, allowed)
            if turn:
                out.append(dict(fair.describe("decomposed", i, cal, entry, circuit), rule="same time per pair", seconds_allowed=round(allowed, 6), router=router, effort=effort, seconds_used=round(used, 6)))
                jobs.append(("decomposed", i, cal, router, layout, found, more["routed_qc"]))
        if turn % 50 == 0 and turn:
            print(f"  {turn}/{len(todo)} after {time.perf_counter() - t0:.0f} s", flush=True)
    with ProcessPoolExecutor(workers) as pool:
        out = [{**row, **found} for row, found in zip(out, pool.map(fair.checked, *zip(*jobs), chunksize=16))]
    write_csv(EQUAL, out)
    for router in ("sabre", "tket"):
        share = sorted(r["seconds_used"] / r["seconds_allowed"] for r in out if r["router"] == router)
        print(f"  {router}: time used / allowed, median {fair.median(share):.2f}, 5% to 95% {share[len(share) // 20]:.2f} to {share[-len(share) // 20]:.2f}")
    print(f"{len(out)} rows, all checked, after {time.perf_counter() - t0:.0f} s")


# --- the fresh slice ----------------------------------------------------------------------------------------------------------------

@lru_cache(maxsize=1)
def slice_set():
    """20 connected graphs, none isomorphic to a graph of the project: everything used before, the independent test set, the hardware list, this slice."""
    from hw3_circuits import new_circuits
    graphs, _ = independent.known()
    for source, entries in (("independent test set", [e for e in independent.independent_set() if e["family"] == "qaoa"]), ("hardware list", new_circuits())):
        for e in entries:
            graphs.add(independent.graph_of(e["build"]()), (source, e["name"]))
    known, out, removed = sum(map(len, graphs.seen.values())), [], 0
    for kind, make, widths in SLICE_KINDS:
        for n, wanted in widths.items():
            seeds, found = itertools.count(FIRST_SEED), 0
            while found < wanted:
                s = next(seeds)
                edges = independent.relabelled(make(n, s), s)
                g = nx.Graph(edges)
                g.add_nodes_from(range(n))
                if not nx.is_connected(g):
                    continue
                if graphs.match(g):
                    removed += 1
                    continue
                name = f"slice_{n}_{kind.replace(' ', '-').replace('=', '')}_s{s}"
                graphs.add(g, ("this slice", name))
                out.append(dict(name=name, kind=kind, n=n, seed=s, edges=" ".join(f"{u}-{v}" for u, v in edges), build=lambda n=n, edges=tuple(edges): independent.qaoa_on(n, edges)))
                found += 1
    return out, known, removed


def slice_rows():
    entries, known, removed = slice_set()
    return [dict(circuit=e["name"], kind=e["kind"], n_qubits=e["n"], seed=e["seed"], rzz_gates=len(e["edges"].split()), density=round(2 * len(e["edges"].split()) / e["n"] / (e["n"] - 1), 4),
                 compared_with=known, removed_in_total=removed, edges=e["edges"]) for e in entries]


def slice_list():
    if os.path.exists(SLICE):
        raise SystemExit(f"REFUSED: {SLICE} exists")
    os.makedirs(DIR, exist_ok=True)
    rows = slice_rows()
    write_csv(SLICE, rows)
    print(f"{len(rows)} circuits on new graphs, compared with {rows[0]['compared_with']} graphs, {rows[0]['removed_in_total']} candidates removed as duplicates")


def slice_job(row, cal):
    hw, out = device(cal), []
    edges = [tuple(map(int, e.split("-"))) for e in row["edges"].split()]
    one = independent.qaoa_on(int(row["n_qubits"]), edges)
    for version, circuit in (("one gate", prepare_circuit(one)), ("cx rz cx", prepare_circuit(decomposed.decomposed(one)))):
        layout, expected = fair.place("G", circuit, hw), circuit_operator(circuit)
        for router in (BLOCKS, GATE, rzz.SABRE):
            found = fair.baseline_row("sabre", circuit, hw, layout, 5, expected) if router == rzz.SABRE else candor(circuit, hw, layout, expected, router == BLOCKS)
            out.append(dict(circuit=row["circuit"], kind=row["kind"], n_qubits=row["n_qubits"], calibration=cal, version=version, router=router, fallback=found.get("fallback", ""),
                            **{c: found[c] for c in ("swaps", "esp", "depth", "physical_check", "unitary_check")}, layout=",".join(map(str, layout))))
    return out


def slice_run(workers=6):
    refuse_unless_new(SLICE_ROUTES, SLICE)
    rows = rzz.read(SLICE)
    if [{k: str(v) for k, v in r.items()} for r in slice_rows()] != rows:
        raise SystemExit(f"the circuits no longer match {SLICE}")
    todo = [(r, cal) for cal in SLICE_CALIBRATIONS for r in rows]
    with ProcessPoolExecutor(workers) as pool:
        out = [r for part in pool.map(slice_job, *zip(*todo)) for r in part]
    write_csv(SLICE_ROUTES, out)
    print(f"{len(out)} routes, all checked")


# --- the tables ---------------------------------------------------------------------------------------------------------------------

def summary(name, start, rows, a, b, keys, group):
    from scripts.analyse_fairness import interval
    row = dict(comparison=name, placement=start, rows=rows, pairs=len(keys))
    for metric, sign in (("swaps", -1), ("esp", 1), ("depth", -1)):
        d = [(k, float(a[k][metric]) - float(b[k][metric])) for k in keys]
        row.update({f"{metric}_wins": sum(v * sign > 0 for _, v in d), f"{metric}_ties": sum(v == 0 for _, v in d), f"{metric}_losses": sum(v * sign < 0 for _, v in d)})
        row.update({f"{metric}_mean{end}": "" if v is None else round(v, 6) for end, v in zip(("", "_low", "_high"), interval(d, group))})
    return dict(row, swaps_total_a=sum(int(a[k]["swaps"]) for k in keys), swaps_total_b=sum(int(b[k]["swaps"]) for k in keys),
                finished_a=sum(a[k].get("fallback") == "False" for k in keys) if a[keys[0]].get("fallback") else "")


def analyse():
    from scripts.analyse_fairness import ratio
    key = lambda r: (r["circuit"], int(r["calibration"]))
    data, seeds = rzz.tables(), {r["circuit"]: r for r in decomposed.committed_rows()}
    spot_rows, equal = rzz.read(SPOT), rzz.read(EQUAL)
    for r in spot_rows + equal + rzz.read(SLICE_ROUTES):
        if (r["physical_check"], r["unitary_check"]) != ("passed", "passed"):
            raise SystemExit(f"unchecked route: {r}")
    blocks = {p: data["cx rz cx", q, rzz.BLOCKS] for p, q in (("G", "D"), ("S", "S"))}
    keys = sorted(blocks["G"])
    group, family = {k: k[0] for k in keys}, {k: seeds[k[0]]["family"] for k in keys}
    # The frozen router on RZZ as one gate. No RZZ: the decomposed circuit is the same circuit. QAOA holds no block, so only its G rows were routed again.
    one = {p: {k: r for k, r in blocks[p].items() if seeds[k[0]]["rzz_gates"] == "0"} for p in "GS"}
    for r in spot_rows:
        one[r["placement"]][key(r)] = r
    one["S"].update({k: r for k, r in data["one gate", "S", rzz.ON].items() if family[k] == "qaoa"})
    if any(set(one[p]) != set(keys) for p in "GS"):
        raise SystemExit("the one-gate table does not cover the test set")
    old = {p: data["one gate", p, rzz.ON] for p in "GS"}
    sabre, tket = {p: data["one gate", p, rzz.SABRE] for p in "GS"}, data["one gate", "G", rzz.TKET]
    held = [k for k in keys if family[k] in ("qaoa", "random")]
    random_rows = [k for k in keys if family[k] == "random"]
    rows_of = {"QAOA": [k for k in keys if family[k] == "qaoa"], "Random": random_rows, "Random, 10 qubits": [k for k in random_rows if seeds[k[0]]["n_qubits"] == "10"], "QAOA and random": held,
               **{name.upper().replace("_", "-"): [k for k in keys if k[0] == name] for name in dict.fromkeys(k[0] for k in keys) if family[(name, keys[0][1])] in ("qft", "ghz")}}
    out = []
    for rows, mine in rows_of.items():
        fixed = "RZZ as one gate: "
        out += [summary(fixed + "CANDOR - SABRE", "CANDOR's", rows, one["G"], sabre["G"], mine, group), summary(fixed + "CANDOR - SABRE", "SABRE's", rows, one["S"], sabre["S"], mine, group),
                summary(fixed + "CANDOR - SABRE", "own", rows, one["G"], sabre["S"], mine, group), summary(fixed + "CANDOR - t|ket>", "CANDOR's", rows, one["G"], tket, mine, group),
                summary(fixed + "blocks - gate-level", "CANDOR's", rows, one["G"], old["G"], mine, group)]
        out.append(summary("RZZ as CX, RZ, CX: CANDOR - SABRE", "CANDOR's", rows, blocks["G"], data["cx rz cx", "D", rzz.SABRE], mine, group))
        if set(mine) <= set(held):
            for router, name in (("sabre", "SABRE"), ("tket", "t|ket>")):
                table = {key(r): r for r in equal if r["router"] == router}
                out.append(summary(f"RZZ as CX, RZ, CX: CANDOR - {name}, same time per pair", "CANDOR's", rows, blocks["G"], table, mine, group))
    fresh = {}
    for r in rzz.read(SLICE_ROUTES):
        fresh.setdefault((r["version"], r["router"]), {})[key(r)] = r
    mine = sorted(fresh["one gate", BLOCKS])
    own = {k: k[0] for k in mine}
    for version, router in itertools.product(("one gate", "cx rz cx"), (BLOCKS, GATE)):
        out.append(summary(f"fresh slice, {version}: {router} - SABRE", "CANDOR's", "QAOA, 20 new graphs", fresh[version, router], fresh[version, rzz.SABRE], mine, own))
    write_csv(COMPARISONS, out)
    lead = lambda version, router: [(k, float(fresh[version, rzz.SABRE][k]["swaps"]) - float(fresh[version, router][k]["swaps"])) for k in mine]
    share = []
    for router in (BLOCKS, GATE):
        value, low, high = ratio(lead("cx rz cx", router), lead("one gate", GATE), own)
        share.append(dict(rows="QAOA, 20 new graphs", router=router, pairs=len(mine), share_kept=round(value, 6), share_kept_low="" if low is None else round(low, 6), share_kept_high="" if high is None else round(high, 6),
                          pairs_with_the_same_swaps_as_one_gate=sum(fresh["cx rz cx", router][k]["swaps"] == fresh["one gate", GATE][k]["swaps"] for k in mine)))
    write_csv(SHARE, share)
    for r in out:
        print(f"{r['comparison']:62s} {r['placement']:9s} {r['rows']:20s} {r['pairs']:4d}  {r['swaps_mean']:+.2f} [{r['swaps_mean_low'] or 0:+.2f}, {r['swaps_mean_high'] or 0:+.2f}]  {r['swaps_wins']}/{r['swaps_ties']}/{r['swaps_losses']}  ESP {r['esp_mean']:+.4f}  finished {r['finished_a']}")
    print(*share, sep="\n")


if __name__ == "__main__":
    parts = {"spot": spot, "equal-time": equal_time, "slice": slice_list, "slice-run": slice_run, "analyse": analyse}
    if len(sys.argv) != 2 or sys.argv[1] not in parts:
        raise SystemExit(__doc__)
    parts[sys.argv[1]]()
