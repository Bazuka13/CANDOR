"""CANDOR, SABRE and t|ket> on circuits whose RZZ gates are written as CX, RZ, CX (docs/DECOMPOSED_RZZ.md, committed before the first run).

  routes    routes the decomposed set. Writes results/decomposed_rzz/routes.csv, once.
  merged    routes it again with CANDOR and block detection (section 8). Writes routes_merged.csv, once.
  analyse   writes results/decomposed_rzz/comparisons.csv and share_kept.csv

Same code, checks and statistics as scripts/run_fairness.py and scripts/analyse_fairness.py. Needs pytket.
Usage: python scripts/decomposed_rzz.py routes [--workers 6]; python scripts/decomposed_rzz.py merged; python scripts/decomposed_rzz.py analyse
"""
from __future__ import annotations

import argparse, csv, os, sys, time
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts import decomposed_set as decomposed, independent_set as independent, run_fairness as fair  # noqa: E402
from candor.circuit import merge_zz_blocks, prepare_circuit  # noqa: E402
from scripts.week3_common import device, write_csv  # noqa: E402

DIR, PLAN = decomposed.DIR, "docs/DECOMPOSED_RZZ.md"
ROUTES, MERGED, COMPARISONS, SHARE = (f"{DIR}/{n}.csv" for n in ("routes", "routes_merged", "comparisons", "share_kept"))
fair.SETS["decomposed"] = (decomposed.decomposed_set, decomposed.committed_rows, decomposed.check_against_committed, decomposed.CALIBRATION_SEEDS)

# D: greedy placement from the decomposed circuit. O: greedy placement from the version with RZZ as one gate. S: SABRE's own.
ON, OFF, SABRE, TKET, BLOCKS = "commutation on", "commutation off", "SABRE", "t|ket>", "blocks found"
ROUTERS = {"D": (ON, OFF, SABRE, TKET), "O": (ON, OFF, SABRE, TKET), "S": (ON, SABRE)}


def one_route(router, circuit, hw, layout, expected):
    if router in (ON, OFF):
        row, = fair.candor_rows(circuit, hw, layout, 10.0, expected, grid=False, method="A*-noise+comm" if router == ON else "A*-noise")
        return row
    return dict(setting="trials=5" if router == SABRE else "lookahead=10", **fair.baseline_row("sabre" if router == SABRE else "tket", circuit, hw, layout, 5 if router == SABRE else 10, expected))


def job(index, cal):
    """Every router and placement on one decomposed circuit and one calibration sample."""
    entry, hw = decomposed.decomposed_set()[index], device(cal)
    circuit, expected = prepare_circuit(entry["build"]()), fair.reference("decomposed", index)
    layouts = dict(D=fair.place("G", circuit, hw), O=fair.place("G", prepare_circuit(independent.independent_set()[index]["build"]()), hw), S=fair.place("S", circuit, hw))
    described, out = fair.describe("decomposed", index, cal, entry, circuit), []
    for placement, routers in ROUTERS.items():
        for router in routers:
            if placement == "O" and layouts["O"] == layouts["D"]:          # the same start: the same route
                row = next({k: v for k, v in r.items()} for r in out if (r["placement"], r["router"]) == ("D", router))
                out.append(dict(row, placement="O"))
                continue
            out.append(dict(described, router=router, placement=placement, **one_route(router, circuit, hw, layouts[placement], expected), layout=",".join(map(str, layouts[placement]))))
    return out


def merged_job(index, cal):
    """CANDOR with block detection on one decomposed circuit, from the two placements that the other routers had."""
    entry, hw = decomposed.decomposed_set()[index], device(cal)
    circuit, expected = prepare_circuit(entry["build"]()), fair.reference("decomposed", index)
    described, out = dict(fair.describe("decomposed", index, cal, entry, circuit), blocks=circuit.count_ops().get("cx", 0) - merge_zz_blocks(circuit).count_ops().get("cx", 0) >> 1), []
    for placement, kind in (("D", "G"), ("S", "S")):
        layout = fair.place(kind, circuit, hw)
        row, = fair.candor_rows(circuit, hw, layout, 10.0, expected, grid=False, method="A*-noise+comm", merge_blocks=True)
        out.append(dict(described, router=BLOCKS, placement=placement, **row, layout=",".join(map(str, layout))))
    return out


def routes(workers, job=job, target=ROUTES):
    if os.path.exists(target):
        raise SystemExit(f"REFUSED: {target} exists")
    for needed in (PLAN, decomposed.CIRCUITS, decomposed.SEED_LIST, "candor"):
        if not fair.committed(needed):
            raise SystemExit(f"REFUSED: {needed} is not committed")
    decomposed.check_against_committed()
    todo, rows, t0 = [(i, cal) for cal in decomposed.CALIBRATION_SEEDS for i in range(len(decomposed.decomposed_set()))], [], time.perf_counter()
    with ProcessPoolExecutor(workers) as pool:
        for n, part in enumerate(pool.map(job, *zip(*todo), chunksize=2), 1):
            rows += part
            if n % 50 == 0:
                print(f"  {n}/{len(todo)} after {time.perf_counter() - t0:.0f} s", flush=True)
    write_csv(target, rows)
    print(f"{target}: {len(rows)} rows, all checked, after {time.perf_counter() - t0:.0f} s")


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def tables():
    """(version, placement, router) -> {(circuit, calibration): row}. Version 'one gate' is what is on record in results/fairness."""
    out = {}
    keep = lambda r: r["trivial"] != "True"
    for r in filter(keep, read(ROUTES) + (read(MERGED) if os.path.exists(MERGED) else [])):
        out.setdefault(("cx rz cx", r["placement"], r["router"]), {})[r["circuit"], int(r["calibration"])] = r
    recorded = {("candor", "G", "k=100"): ("G", ON), ("candor", "S", "k=100"): ("S", ON), ("candor", "G", "strict order"): ("G", OFF),
                ("sabre", "G", "trials=5"): ("G", SABRE), ("sabre", "S", "trials=5"): ("S", SABRE), ("tket", "G", "lookahead=10"): ("G", TKET)}
    for name in ("candor", "strict", "sabre", "tket"):
        for r in filter(keep, read(f"results/fairness/independent_{name}.csv")):
            where = recorded.get((r["router"], r["placement"], r["setting"]))
            if where and r.get("beta", "10.0") == "10.0":
                out.setdefault(("one gate", *where), {})[r["circuit"], int(r["calibration"])] = r
    return out


def analyse():
    from scripts.analyse_fairness import interval, ratio
    data, seeds = tables(), {r["circuit"]: r for r in decomposed.committed_rows()}
    new, old = (lambda p, r: data["cx rz cx", p, r]), (lambda p, r: data["one gate", p, r])
    keys = sorted(new("D", ON))
    group = {k: k[0] for k in keys}
    if any(set(t) != set(keys) for t in data.values()):
        raise SystemExit("the tables cover different circuits")
    for r in (r for t in data.values() for r in t.values()):
        if r["physical_check"] != "passed" or r["unitary_check"] != "passed":
            raise SystemExit(f"unchecked route: {r}")
    # The check of section 2: a circuit without RZZ must give the routes on record.
    same = [k for k in keys if seeds[k[0]]["rzz_gates"] == "0"]
    for p, before, router in (("D", "G", ON), ("D", "G", OFF), ("D", "G", SABRE), ("D", "G", TKET), ("S", "S", ON), ("S", "S", SABRE)):
        for k in same:
            for column in ("swaps", "esp", "depth", "layout"):
                if new(p, router)[k][column] != old(before, router)[k][column]:
                    raise SystemExit(f"{k}, {router}: {column} differs from the record although the circuit has no RZZ")
    print(f"{len(same)} pairs without an RZZ reproduce the routes on record")
    with_blocks = ("cx rz cx", "D", BLOCKS) in data
    if with_blocks and any(new(p, BLOCKS)[k]["layout"] != new(p, ON)[k]["layout"] for p in "DS" for k in keys):
        raise SystemExit("the runs with and without block detection started from different placements")
    held = [k for k in keys if seeds[k[0]]["family"] in ("qaoa", "random")]
    rows_of = {"QAOA": [k for k in keys if seeds[k[0]]["family"] == "qaoa"], "Random": [k for k in keys if seeds[k[0]]["family"] == "random"],
               "Random with RZZ": [k for k in keys if seeds[k[0]]["family"] == "random" and seeds[k[0]]["rzz_gates"] != "0"], "QAOA and random": held}
    for kinds in ("regular", "random graph", "structured"):
        rows_of[f"QAOA, {kinds.removesuffix(' graph')} graphs"] = [k for k in keys if seeds[k[0]]["kinds"] == kinds]
    pairs = []
    for version, get, places in (("cx rz cx", new, ("D", "O", "S")), ("one gate", old, ("G", "S"))):
        for p in places:
            pairs.append((version, p, "CANDOR - SABRE", get(p, ON), get(p, SABRE)))
            if p != "S":
                pairs += [(version, p, "CANDOR - t|ket>", get(p, ON), get(p, TKET)), (version, p, "commutation off - SABRE", get(p, OFF), get(p, SABRE)),
                          (version, p, "commutation off - t|ket>", get(p, OFF), get(p, TKET)), (version, p, "commutation on - off", get(p, ON), get(p, OFF))]
        pairs.append((version, "own", "CANDOR - SABRE", get(places[0], ON), get("S", SABRE)))
    for router in (ON, OFF, SABRE, TKET):                      # what the second version costs each router, from one placement
        pairs.append(("cx rz cx - one gate", "O", router, new("O", router), old("G", router)))
    if with_blocks:
        pairs += [("cx rz cx", "D", f"blocks found - {other}", new("D", BLOCKS), new("D", other)) for other in (SABRE, TKET, ON)]
        pairs += [("cx rz cx", "S", "blocks found - SABRE", new("S", BLOCKS), new("S", SABRE)), ("cx rz cx", "own", "blocks found - SABRE", new("D", BLOCKS), new("S", SABRE)),
                  ("cx rz cx - one gate", "D", "blocks found", new("D", BLOCKS), old("G", ON))]      # the placement differs on random circuits
    out = []
    for version, p, name, a, b in pairs:
        for label, mine in rows_of.items():
            row = dict(version=version, placement=p, comparison=name, rows=label, pairs=len(mine))
            for metric, sign in (("swaps", -1), ("esp", 1), ("depth", -1)):
                d = [(k, float(a[k][metric]) - float(b[k][metric])) for k in mine]
                row.update({f"{metric}_wins": sum(v * sign > 0 for _, v in d), f"{metric}_ties": sum(v == 0 for _, v in d), f"{metric}_losses": sum(v * sign < 0 for _, v in d)})
                row.update({f"{metric}_mean{end}": round(v, 6) for end, v in zip(("", "_low", "_high"), interval(d, group))})
            row.update(swaps_total_a=sum(int(a[k]["swaps"]) for k in mine), swaps_total_b=sum(int(b[k]["swaps"]) for k in mine),
                       finished_a=sum(a[k].get("fallback") == "False" for k in mine) if a[mine[0]].get("fallback") else "")
            out.append(row)
    write_csv(COMPARISONS, out)
    share = []
    for name, router, mine in [("CANDOR - SABRE", SABRE, ON), ("CANDOR - t|ket>", TKET, ON)] + [("blocks found - SABRE", SABRE, BLOCKS), ("blocks found - t|ket>", TKET, BLOCKS)] * with_blocks:
        lead = lambda get, p, ours: [(k, float(get(p, router)[k]["swaps"]) - float(get(p, ours)[k]["swaps"])) for k in rows_of["QAOA"]]
        value, low, high = ratio(lead(new, "D", mine), lead(old, "G", ON), group)
        share.append(dict(comparison=name, rows="QAOA", pairs=len(rows_of["QAOA"]), share_kept=round(value, 6), share_kept_low="" if low is None else round(low, 6), share_kept_high="" if high is None else round(high, 6)))
    write_csv(SHARE, share)
    for r in out:
        if r["rows"] in ("QAOA", "Random", "Random with RZZ", "QAOA and random"):
            print(f"{r['version']:20s} {r['placement']:4s} {r['comparison']:26s} {r['rows']:16s} {r['pairs']:4d}  {r['swaps_mean']:+.2f} [{r['swaps_mean_low']:+.2f}, {r['swaps_mean_high']:+.2f}]  {r['swaps_wins']}/{r['swaps_ties']}/{r['swaps_losses']}  ESP {r['esp_mean']:+.4f}  finished {r['finished_a']}")
    print(share)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("routes", "merged", "analyse"))
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    if args.what == "analyse":
        analyse()
    else:
        routes(args.workers, *((merged_job, MERGED) if args.what == "merged" else ()))
