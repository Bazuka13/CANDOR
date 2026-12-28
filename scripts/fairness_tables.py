"""Write docs/INDEPENDENT_TABLES.md (the independent test set, which carries the headline) and docs/FAIRNESS_TABLES.md (the first
test set of 26 December), straight from results/fairness/.

No number in those files is typed by hand. tests/test_fairness_tables.py fails if they differ from the result files, or if one of
the summary rows is missing from the README, the report or the freeze document.

Usage: python scripts/fairness_tables.py
"""
from __future__ import annotations

import csv, os
from functools import lru_cache

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES, MINUS = {"independent": "docs/INDEPENDENT_TABLES.md", "fresh": "docs/FAIRNESS_TABLES.md"}, "\N{MINUS SIGN}"
NAMES = {"independent": "Independent test set", "fresh": "Fresh test set", "development": "Development set"}
SHORT = {"independent": "Independent", "fresh": "Fresh"}
KS, TRIALS, LOOKAHEADS = (1, 5, 20, 100), (1, 5, 20, 100), (1, 5, 10, 20, 100)
ALL, QAOA, RANDOM, TEN = ("all", "ALL", "all", ""), ("all", "qaoa", "all", ""), ("all", "random", "all", ""), ("all", "random", "10", "")
CLASSES = (("All pairs", ALL), ("Search finished", ("finished", "ALL", "all", "")), ("Fallback", ("fallback", "ALL", "all", "")),
           ("QAOA", QAOA), ("Random", RANDOM), ("Random, 10 qubits", TEN))
OWN = "CANDOR from its own placement - SABRE from its own placement"
SUMMARY = (("Same placement, SABRE at its 5 trials (**headline**)", "CANDOR - SABRE", ALL),
           ("Same placement, same time per circuit", "CANDOR - SABRE, same time per pair", ALL),
           ("Same placement, 5 candidates each", "CANDOR k=5 - SABRE trials=5", ALL),
           ("**Each from its own placement**", OWN, ALL),
           ("Each from its own placement, SABRE with Qiskit's level-0 heuristic", OWN + " (basic)", ALL),
           ("Both from SABRE's placement", "CANDOR - SABRE, both from SABRE's placement", ALL),
           ("Random circuits, same placement", "CANDOR - SABRE", RANDOM),
           ("Random circuits with 10 qubits, same placement", "CANDOR - SABRE", TEN))


@lru_cache(maxsize=None)
def rows(name):
    with open(f"{ROOT}/results/fairness/{name}.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def here(cell, test):
    """The rows that count as "all": everything for the first test set, QAOA and random circuits for the independent one."""
    return tuple("qaoa+random" if part == "ALL" and test == "independent" else part for part in cell)


def get(which, comparison, cell=ALL, test="fresh"):
    cell = here(cell, test)
    found = [r for r in rows(f"{which}_comparisons") if r["comparison"] == comparison and (r["rows"], r["family"], r["n_qubits"], r["note"]) == cell]
    if len(found) != 1:                                       # not an assert: commutation() relies on it, also under -O
        raise LookupError((which, comparison, cell, len(found)))
    return found[0]


def signed(v, places=2):
    return f"{float(v):+.{places}f}".replace("-", MINUS)


def value(r, name="swaps_mean", places=None):
    """Mean or median with its 95% interval."""
    places = places if places is not None else 4 if "esp" in name else 2
    return f"{signed(r[name], places)} [{signed(r[name + '_low'], places)}, {signed(r[name + '_high'], places)}]"


def wtl(r, metric="swaps"):
    return f"{r[metric + '_wins']} / {r[metric + '_ties']} / {r[metric + '_losses']}"


def summary(test="independent"):
    """The comparison with SABRE under every condition. The rows of the independent set stand in the README, the report and the freeze document."""
    pairs = [get(which, "CANDOR - SABRE", ALL, test)["pairs"] for which in (test, "development")]
    yield f"| CANDOR minus SABRE, added SWAPs per circuit | {NAMES[test]}, {pairs[0]} pairs | Development set, {pairs[1]} pairs |"
    yield "|---|---:|---:|"
    for name, comparison, cell in SUMMARY:
        yield f"| {name} | {value(get(test, comparison, cell, test))} | {value(get('development', comparison, cell, test))} |"


LAYOUTS = (("Both from CANDOR's", "CANDOR - SABRE"), ("Both from SABRE's", "CANDOR - SABRE, both from SABRE's placement"), ("Each from its own", OWN))


def reading(low, high):
    return "CANDOR adds fewer SWAPs" if float(high) < 0 else "SABRE adds fewer SWAPs" if float(low) > 0 else "no detectable difference"


def layouts(test="independent"):
    """Who is ahead depends on the starting placement, and on the family. "All" alone hides that QAOA and random circuits go opposite ways."""
    yield "| Starting placement | Circuits | Added SWAPs, CANDOR minus SABRE | Predicted success (ESP), CANDOR minus SABRE | SWAPs |"
    yield "|---|---|---:|---:|---|"
    for name, comparison in LAYOUTS:
        for label, cell in (("**All**", ALL), ("QAOA", QAOA), ("Random", RANDOM)):
            r = get(test, comparison, cell, test)
            yield f"| {name} | {label} | {value(r)} | {value(r, 'esp_mean')} | {reading(r['swaps_mean_low'], r['swaps_mean_high'])} |"


def errors(test="independent"):
    """Error data at placement against error data in the routing."""
    yield "| Where error rates are used | Predicted success (ESP) | Added SWAPs |"
    yield "|---|---:|---:|"
    for name, comparison in (("Placement: scored by fidelity, minus the greedy placement in use", "F - G"), ("Placement: scored with error rates, minus scored without", "F - U"),
                             ("Placement by t\\|ket⟩: noise-aware minus graph placement", "T1 - T0"), ("Routing: β = 10 minus β = 0", "beta 10 - beta 0, k=100")):
        r = get(test, comparison, ALL, test)
        yield f"| {name} | {value(r, 'esp_mean')} | {value(r)} |"


def ratio(which="independent", effect="F - G", family="qaoa+random"):
    r = next(r for r in rows(f"{which}_ratio") if (r["placement_effect"], r["family"]) == (effect, family))
    return f"{float(r['ratio']):.1f} [{float(r['ratio_low']):.1f}, {float(r['ratio_high']):.1f}]" if r["ratio_low"] else f"{float(r['ratio']):.1f} (no finite interval)"


def commutation(test="independent"):
    yield "| Set | Rows | Pairs | SWAPs, mean | SWAPs W / T / L | Total SWAPs on / off | Depth, mean | ESP, mean | Finished on / off | States expanded, median difference |"
    yield "|---|---|---:|---:|:---:|:---:|---:|---:|:---:|---:|"
    for which in (test, "development"):
        for name, cell in (*CLASSES[:5], ("QFT, not held out", ("all", "qft", "all", "")), ("GHZ, not held out", ("all", "ghz", "all", ""))):
            try:
                r = get(which, "commutation on - off", cell, test)
            except LookupError:
                continue                                      # development has no GHZ circuit
            expanded = value(r, "expanded_median", 0) if r["expanded_median_low"] else signed(r["expanded_median"], 0)
            swaps, depth, esp = (value(r, m) if r[m + "_low"] else signed(r[m], 4 if "esp" in m else 2) for m in ("swaps_mean", "depth_mean", "esp_mean"))
            yield (f"| {which.capitalize()} | {name} | {r['pairs']} | {swaps} | {wtl(r)} | {r['swaps_total_a']} / {r['swaps_total_b']} | {depth} | {esp} | {r['finished_a']} / {r['finished_b']} | {expanded} |")


def without_commutation(test="independent"):
    yield "| Rows | CANDOR minus SABRE | The same without commutation |"
    yield "|---|---:|---:|"
    for name, cell in (CLASSES[0], *CLASSES[3:]):
        yield f"| {name} | {value(get(test, 'CANDOR - SABRE', cell, test))} | {value(get(test, 'commutation off - SABRE', cell, test))} |"


def saving(r):
    a, b = int(r["swaps_total_a"]), int(r["swaps_total_b"])
    return f"{a} / {b} ({signed(100 * (a / b - 1), 1)}%)"


def kinds():
    """QAOA by kind of graph, on the independent set."""
    yield "| QAOA graphs | Pairs | CANDOR minus SABRE | W / T / L | Total SWAPs, CANDOR / SABRE |"
    yield "|---|---:|---:|:---:|---:|"
    order = ["regular graphs", "random graphs", "structured graphs"] + list(dict.fromkeys(r["kind"] for r in seeds() if r["family"] == "qaoa"))
    for kind in order:
        r = get("independent", "CANDOR - SABRE", ("all", "qaoa", "all", kind))
        shown = f"**{kind}**" if kind.endswith("graphs") else kind
        yield f"| {shown} | {r['pairs']} | {value(r) if r['swaps_mean_low'] else signed(r['swaps_mean'])} | {wtl(r)} | {saving(r)} |"


def cubic():
    yield "| Cubic graphs that were not in development | Pairs | Distinct graphs | CANDOR minus SABRE |"
    yield "|---|---:|---:|---:|"
    for r in rows("unseen_cubic_graphs"):
        yield f"| {r['source'].capitalize()} | {r['pairs']} | {r['distinct_graphs']} | {value(r)} |"


def no_seed():
    """QFT and GHZ: one circuit per width, so there is nothing to hold out."""
    yield "| Deterministic family, no independent test | Pairs | vs SABRE: W / T / L | Mean SWAP difference | vs t\\|ket⟩: W / T / L | Mean SWAP difference |"
    yield "|---|---:|:---:|---:|:---:|---:|"
    for which, family, width in (("development", "qft", "5"), ("development", "qft", "6"), ("independent", "qft", "8"), ("independent", "qft", "9"), ("independent", "qft", "10"), ("independent", "ghz", "9"), ("independent", "ghz", "10")):
        a, b = (get(which, f"CANDOR - {base}", ("all", family, width, "")) for base in ("SABRE", "t|ket>"))
        yield f"| {family.upper()}-{width}{', development circuit' if which == 'development' else ', new width'} | {a['pairs']} | {wtl(a)} | {signed(a['swaps_mean'])} | {wtl(b)} | {signed(b['swaps_mean'])} |"


def seeds():
    with open(f"{ROOT}/results/independent_set/seed_list.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def headline(which="independent", test="independent"):
    """CANDOR against both routers, all from CANDOR's placement."""
    yield "| CANDOR's placement for all | Pairs | vs SABRE: W / T / L | mean [95% CI] | vs t\\|ket⟩: W / T / L | mean [95% CI] |"
    yield "|---|:---:|:---:|:---:|:---:|:---:|"
    for name, cell in CLASSES:
        a, b = get(which, "CANDOR - SABRE", cell, test), get(which, "CANDOR - t|ket>", cell, test)
        yield f"| {name} | {a['pairs']} | {wtl(a)} | {value(a)} | {wtl(b)} | {value(b)} |"


def bias(test="independent"):
    yield f"| Baseline | Rows | Development | {SHORT[test]} | Gap, {SHORT[test].lower()} minus development |"
    yield "|---|---|---:|---:|---:|"
    for base in ("SABRE", "t|ket>"):
        for name, cell in CLASSES:
            r = next(r for r in rows("selection_bias" if test == "fresh" else "independent_bias") if r["comparison"] == f"CANDOR - {base}" and (r["rows"], r["family"], r["n_qubits"]) == here(cell, test)[:3])
            shown = base.replace("|ket>", "\\|ket⟩")
            yield f"| {shown} | {name} | {signed(r['development_swaps'])} | {signed(r[test + '_swaps'])} | {value(r, 'gap_swaps')} |"


def grid(which, router, test="fresh"):
    setting, values = ("trials", TRIALS) if router == "SABRE" else ("lookahead", LOOKAHEADS)
    yield f"| CANDOR k | {router.replace('|ket>', chr(92) + '|ket⟩')} {setting} | Mean [95% CI] | Median [95% CI] | W / T / L |"
    yield "|---:|---:|---:|---:|:---:|"
    for k in KS:
        for v in values:
            r = get(which, f"CANDOR k={k} - {router} {setting}={v}", ALL, test)
            yield f"| {k} | {v} | {value(r)} | {value(r, 'swaps_median')} | {wtl(r)} |"


def times(which):
    yield "| Router | Setting | Mean SWAPs | Minus SABRE at 5 trials | Median time | Mean time |"
    yield "|---|---|---:|---:|---:|---:|"
    for r in rows(f"{which}_effort"):
        name = {"candor": "CANDOR", "sabre": "SABRE", "tket": "t\\|ket⟩"}[r["router"]]
        shown = "0 (reference)" if (r["router"], r["setting"]) == ("sabre", "trials=5") else value(r, "minus_sabre5")
        setting = "as much as fits in CANDOR's median time" if r["setting"] == "one budget" else r["setting"].replace("=", " = ")
        yield f"| {name} | {setting} | {float(r['mean_swaps']):.2f} | {shown} | {1000 * float(r['median_seconds']):.1f} ms | {1000 * float(r['mean_seconds']):.1f} ms |"


def both(comparisons, cells=(("All", ALL), ("QAOA", QAOA), ("Random", RANDOM)), metric="swaps_mean", test="fresh"):
    yield f"| Comparison | Rows | Development | {SHORT[test]} |"
    yield "|---|---|---:|---:|"
    for name, comparison in comparisons:
        for label, cell in cells:
            yield f"| {name} | {label} | {value(get('development', comparison, cell, test), metric)} | {value(get(test, comparison, cell, test), metric)} |"


EQUAL = tuple((f"{b.replace('|ket>', chr(92) + '|ket⟩')}, {label}", comparison) for b, label, comparison in (
    ("SABRE", "5 candidates each", "CANDOR k=5 - SABRE trials=5"), ("SABRE", "1 candidate each", "CANDOR k=1 - SABRE trials=1"),
    ("t|ket>", "1 candidate each", "CANDOR k=1 - t|ket> lookahead=10"),
    ("SABRE", "one time budget for all circuits", "CANDOR - SABRE, one budget"), ("SABRE", "same time on each circuit", "CANDOR - SABRE, same time per pair"),
    ("t|ket>", "one time budget for all circuits", "CANDOR - t|ket>, one budget"), ("t|ket>", "same time on each circuit", "CANDOR - t|ket>, same time per pair")))
TWO = (("Both from CANDOR's placement", "CANDOR - SABRE"), ("Both from SABRE's placement", "CANDOR - SABRE, both from SABRE's placement"),
       ("Each from its own", OWN), ("Each from its own, SABRE with `basic`", OWN + " (basic)"),
       ("SABRE's placement minus CANDOR's, CANDOR routing", "SABRE's placement - CANDOR's placement, CANDOR routing"),
       ("SABRE's placement minus CANDOR's, SABRE routing", "SABRE's placement - CANDOR's placement, SABRE routing"))
INTERACTION = (("Interaction", "interaction: routing advantage from SABRE's placement minus from CANDOR's"),)
ARMS = (("F − G, scored placement minus the frozen one", "F - G"), ("**F − U, what error data adds to it**", "F - U"), ("U − G, more candidates without error data", "U - G"),
        ("**T1 − T0, t\\|ket⟩ with and without error data**", "T1 - T0"), ("β = 10 minus β = 0, error data in the routing", "beta 10 - beta 0, k=100"))
EFFECTS = (("(F − U) − β effect", "(F - U) - (beta 10 - beta 0)"), ("(T1 − T0) − β effect", "(T1 - T0) - (beta 10 - beta 0)"))


def beta(test="fresh"):
    yield "| Set | Rows | Pairs | ESP, median | ESP, mean | ESP W / T / L | SWAPs, mean | Depth, mean | Finished at β = 10 / β = 0 |"
    yield "|---|---|---:|---:|---:|:---:|---:|---:|:---:|"
    for which in ("development", test):
        for name, cell in CLASSES[:5]:
            r = get(which, "beta 10 - beta 0, k=100", cell, test)
            yield (f"| {which.capitalize()} | {name} | {r['pairs']} | {value(r, 'esp_median')} | {value(r, 'esp_mean')} | {wtl(r, 'esp')} | {value(r)} | "
                   f"{value(r, 'depth_mean')} | {r['finished_a']} / {r['finished_b']} |")


def text(test):
    new = test == "independent"
    lines = [f"# Tables of the {'independent test set' if new else 'fairness experiments'}", "",
             "*Generated by `scripts/fairness_tables.py` from `results/fairness/`. Do not edit. The rules, the reading and the limits are in*",
             "*[`INDEPENDENT_TEST_SET.md`](INDEPENDENT_TEST_SET.md).*" if new else "*[`FAIRNESS_EXPERIMENTS.md`](FAIRNESS_EXPERIMENTS.md).*", "",
             "Everything here is simulation on synthetic calibrations. Differences are CANDOR minus the baseline unless a row says otherwise, so a",
             "negative SWAP difference favours CANDOR. Brackets are 95% intervals. ESP is a success probability predicted by a model."]
    lines += ["\"All pairs\" are the QAOA and random circuits. QFT and GHZ have no seed, so they cannot be held out, and they are in section 11 only."] if new else ["This test set carried the headline until 27 December 2026. The one that does now: [`INDEPENDENT_TABLES.md`](INDEPENDENT_TABLES.md)."]
    lines += ["How far ESP can be trusted: [`ESP_VALIDATION.md`](ESP_VALIDATION.md)."]
    def add(title, *tables):
        lines.extend(["", f"## {title}"])
        for caption, table in tables:
            lines.extend(["", caption, ""] if caption else [""])
            lines.extend(table)
    add("1. Summary: against SABRE under every condition", ("", summary(test)))
    add("2. Headline, both routers", (f"{NAMES[test]}:", headline(test, test)), ("Development set:", headline("development", test)))
    add("3. Selection bias", (f"Mean SWAP difference on the set used to choose the configuration, and on the {SHORT[test].lower()} one:", bias(test)),
        *([("QAOA by kind of graph:", kinds()), ("The only graphs of the development kind:", cubic())] if new else []))
    for n, which in ((4, test), (5, "development")):
        add(f"{n}. Effort grid, {which} set", ("Against SABRE:", grid(which, "SABRE", test)), ("Against t\\|ket⟩, whose only effort setting is its lookahead:", grid(which, "t|ket>", test)),
            ("SWAPs and routing time per pair, median of three passes, one thread:", times(which)))
    add("6. Equal candidates and equal time", ("", both(EQUAL, (("All", ALL), ("QAOA", QAOA), ("Random", RANDOM), ("Random, 10 qubits", TEN)), test=test)))
    add("7. Placement: the two-by-two", *([("The three conditions:", layouts(test))] if new else []), ("Added SWAPs:", both(TWO + INTERACTION, test=test)), ("Predicted success (ESP), here positive favours CANDOR:", both(TWO, metric="esp_mean", test=test)))
    add("8. Error data at placement and in the routing", *([("", errors(test)), ("How many times larger the ESP gain at the placement is than the gain in the routing, QAOA and random together:", ratios(test))] if new else []),
        ("Predicted success (ESP), positive favours the first arm:", both(ARMS + EFFECTS, metric="esp_mean", test=test)), ("Added SWAPs:", both(ARMS, test=test)))
    add("9. β = 10 minus β = 0, new fallback", ("", beta(test)))
    if new:
        add("10. Commutation on minus commutation off", ("", commutation(test)), ("How much of the difference to SABRE is commutation:", without_commutation(test)))
        add("11. QFT and GHZ: no independent test possible", ("", no_seed()))
    return "\n".join(lines) + "\n"


def current():
    """The table files whose test set has results."""
    return {test: path for test, path in FILES.items() if os.path.exists(f"{ROOT}/results/fairness/{test}_comparisons.csv")}


def ratios(test="independent"):
    yield "| Gain at the placement | Independent | Development |"
    yield "|---|---:|---:|"
    for name, effect in (("F − G, scored minus the greedy placement in use", "F - G"), ("F − U, scored with minus without error rates", "F - U"), ("T1 − T0, t\\|ket⟩ with and without error rates", "T1 - T0")):
        yield f"| {name} | {ratio(test, effect)} | {ratio('development', effect)} |"


if __name__ == "__main__":
    for test, path in current().items():
        with open(f"{ROOT}/{path}", "w", encoding="utf-8", newline="\n") as f:
            f.write(text(test))
        print(path)
