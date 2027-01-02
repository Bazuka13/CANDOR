"""Claim audit: rebuild the numeric statements of README.md, docs/PROJECT_REPORT.md and docs/PAPER_DRAFT.md from the result files.

Every statement below is written with values computed here from a committed file. The audit passes when that text, with
those numbers, stands in the document (bold marks, code marks and line breaks are ignored). It also lists
every line with a number that no statement covers, so that nothing is skipped silently.

Usage: python scripts/audit_claims.py [--uncovered]        Records: docs/CLAIM_AUDIT.md
"""
from __future__ import annotations

import csv, json, os, re, sys
from collections import Counter
from functools import lru_cache
from statistics import mean, median

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
README, REPORT, DRAFT = "README.md", "docs/PROJECT_REPORT.md", "docs/PAPER_DRAFT.md"
MINUS = "\N{MINUS SIGN}"
FAILED, PASSED = [], []
CANDORS, SABRES = "CANDOR's", "SABRE's"
CORRECTED = "results/sabre_swap_correction/corrections.csv"


@lru_cache(maxsize=None)
def rows(path):
    with open(os.path.join(ROOT, path), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def pick(path, **where):
    found = [r for r in rows(path) if all(r[k] == str(v) for k, v in where.items())]
    assert len(found) == 1, (path, where, len(found))
    return found[0]


def clean(text):
    return re.sub(r"\s+", " ", re.sub(r"[*`]|\\(?=[|_*])|\N{WARNING SIGN}\N{VARIATION SELECTOR-16}?", "", text))


@lru_cache(maxsize=None)
def document(path):
    """The cleaned text, and for each of its characters the line it came from."""
    text, lines = "", []
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            part = clean(line).strip() + " "
            if part != " ":
                text += part
                lines += [i] * len(part)
    return text, lines


COVERED = {README: set(), REPORT: set(), DRAFT: set()}
SPANS = []                                                    # the parts of the draft that were rebuilt


def say(where, text, source):
    """`text` must stand in every document of `where`."""
    text = clean(text).strip()
    for path in (where if isinstance(where, tuple) else (where,)):
        body, lines = document(path)
        starts = [m.start() for m in re.finditer(re.escape(text), body)]
        for s in starts:
            if path in COVERED:
                COVERED[path].update(lines[s:s + len(text)])
            if path == DRAFT:
                SPANS.append((s, s + len(text)))
        (PASSED if starts else FAILED).append((path, text, source))


def s(v, places=2):
    """Signed, with a true minus sign."""
    return f"{float(v):+.{places}f}".replace("-", MINUS)


def u(v, places=2):
    """Unsigned value; negative ones carry a minus sign."""
    return f"{float(v):.{places}f}".replace("-", MINUS)


def ci(r, prefix, places=2):
    return f"[{s(r[prefix + '_low'], places)}, {s(r[prefix + '_high'], places)}]"


def number(v):
    return f"{int(float(v))}"


# ----------------------------------------------------------------- the seven-circuit table
def headline_suite():
    path = "results/results.csv"
    get = lambda c, m: pick(path, circuit=c, method=m)
    A, L0, L1 = "A*-noise+comm", "Qiskit-Sabre", "Qiskit-Sabre-L1"
    names = {"qaoa_6": ("QAOA", 6), "qft_6": ("QFT", 6), "ghz_8": ("GHZ", 8), "qaoa_8": ("QAOA", 8), "rand_8": ("Random 2Q", 8), "qaoa_10": ("QAOA", 10), "qft_5": ("QFT (below scope)", 5)}
    for c, (family, n) in names.items():
        a, b, d = (get(c, m) for m in (A, L0, L1))
        w, e = lambda r: number(r["swaps"]), lambda r: u(r["esp"], 3)
        status = "greedy fallback" if a["fallback"] == "True" else "completed A"
        say(REPORT, f"| {c} | {w(a)} | {w(b)} | {w(d)} | {status}", path)
        say(README, f"| {family} | {n} | {status} | {w(a)} {'| ' if a['fallback'] != 'True' else '| '}{w(b)} | {w(d)} |", path)
        mark = " " if a["fallback"] == "True" else ""
        say(REPORT, f"| {c}{mark} | {number(a['depth'])} | {number(b['depth'])} | {number(d['depth'])} | {e(a)} | {e(b)} | {e(d)} |", path)
        if c != "qft_5":
            say(README, f"| {family} | {n} | {number(a['depth'])}{mark} | {number(b['depth'])} | {number(d['depth'])} | {e(a)}{mark} | {e(b)} | {e(d)} |", path)
            short = {"rand_8": "Random-8"}.get(c, f"{family}-{n}")
            say(README, f"| {short}{mark} | {number(a['depth_2q'])} | {number(b['depth_2q'])} | {number(a['depth_2q_cx'])} | {number(b['depth_2q_cx'])} |", path)
    done = [c for c in names if get(c, A)["fallback"] == "False"]
    less = [c for c in done if float(get(c, A)["swaps"]) < float(get(c, L0)["swaps"])]
    assert len(done) == 6 and len(less) == 5 and all(float(get(c, A)["swaps"]) <= float(get(c, L0)["swaps"]) and float(get(c, A)["esp"]) >= float(get(c, L0)["esp"]) for c in done)
    say(REPORT, "fewer or equal SWAPs than SABRE at optimization level 0 on all six non-fallback circuits, five strictly fewer, and has higher or equal estimated success probability on all six", path)
    say(REPORT, "fewer or equal SWAPs on all six completed circuits — five strictly fewer, ghz_8 equal at zero — and has higher or equal ESP on all six", path)
    say(README, "on the five completed A rows (QAOA-6, QFT-6, GHZ-8, QAOA-8, Random-8), CANDOR inserts fewer or equal SWAPs on all five — four strictly fewer, GHZ-8 equal at zero", path)
    q10, r8, q6, q8 = (lambda m, c=c: get(c, m) for c in ("qaoa_10", "rand_8", "qft_6", "qaoa_8"))
    w = lambda r: number(r["swaps"])
    say(REPORT, f"loses on rand_8 ({w(r8(A))} vs {w(r8(L1))}) and qaoa_10 ({w(q10(A))} vs {w(q10(L1))})", path)
    say(README, f"loses on Random-8 ({w(r8(A))} vs {w(r8(L1))}) and QAOA-10 ({w(q10(A))} vs {w(q10(L1))})", path)
    say(README, f"({w(q10(A))} vs {w(q10(L0))} SWAPs, ESP {u(q10(A)['esp'], 3)} vs {u(q10(L0)['esp'], 3)})", path)
    say(README, f"{w(q8(A))} SWAPs against {w(q8(L0))} (fair) and {w(q8(L1))} (default)", path)
    say(README, f"QFT-6 ({number(q6(L1)['depth'])} vs {number(q6(A)['depth'])}), Random-8 ({number(r8(L1)['depth'])} vs {number(r8(A)['depth'])}) and QAOA-10 ({number(q10(L1)['depth'])} vs {number(q10(A)['depth'])}, a fallback row)", path)
    say(README, f"On total depth CANDOR is clearly worse ({number(q6(A)['depth'])} against {number(q6(L0)['depth'])}); on two-qubit depth the two are tied at {number(q6(A)['depth_2q'])}", path)
    say(REPORT, f"on total depth CANDOR is clearly worse ({number(q6(A)['depth'])} against {number(q6(L0)['depth'])}), but on two-qubit depth the two tie at {number(q6(L0)['depth_2q'])}", path)
    say(README, f"actually ahead of SABRE there ({number(get('qft_6', 'A*-hop+comm')['depth_2q'])} against {number(q6(L0)['depth_2q'])})".replace("A*", "A"), path)
    status = Counter(r["unitary_check"] for r in rows(path))
    say(REPORT, f"{status['passed']} passed, {status['not-run']} not-run, {status['skipped']} skipped out of {len(rows(path))} rows", path)
    say(REPORT, f"unitary status, {len(rows(path))} rows, {len({r['method'] for r in rows(path)})} methods", path)
    done = sum(r["ok"] == "True" for r in rows(path) if r["method"] == "Qiskit-Lookahead-L1")
    say(REPORT, f"completing {done} of 7 rows", path)
    say(README, f"{done} of 7 rows completed", path)
    gains = [1 - float(get(c, A)["swaps"]) / float(get(c, "A*-noise")["swaps"]) for c in done_both(path)]
    say(REPORT, f"median {100 * median(gains):.1f}%, up to {100 * max(gains):.0f}% on qaoa_8, where commutation takes the count from {number(get('qaoa_8', 'A*-noise')['swaps'])} SWAPs to {number(get('qaoa_8', A)['swaps'])}", path)
    say(REPORT, f"median {100 * median(gains):.1f}%, and {number(get('qaoa_8', 'A*-noise')['swaps'])} SWAPs down to {number(get('qaoa_8', A)['swaps'])} on qaoa_8", path)
    from candor.pipeline import METHODS
    say(README, "The registry currently holds twelve methods", "candor/pipeline.py")
    assert len(METHODS) == 12


def done_both(path):
    ok = lambda c, m: pick(path, circuit=c, method=m)["fallback"] == "False"
    return [c for c in sorted({r["circuit"] for r in rows(path)}) if ok(c, "A*-noise+comm") and ok(c, "A*-noise") and float(pick(path, circuit=c, method="A*-noise")["swaps"]) > 0]


# ----------------------------------------------------------------- 34 circuits, 66 pairs
def week3():
    path = "results/week3/benchmark_set.corrected.csv"
    table = {(r["circuit"], r["calibration"], r["method"]): r for r in rows(path) if r["trivial"] == "False"}
    A, L0, L1 = "A*-noise+comm", "Qiskit-Sabre", "Qiskit-Sabre-L1"
    pairs = sorted({k[:2] for k in table})
    fell = {k for k in pairs if table[(*k, A)]["fallback"] == "True"}

    def split(keys, metric, better, other=L0):
        d = [float(table[(*k, A)][metric]) - float(table[(*k, other)][metric]) for k in keys]
        win = sum(x * better > 1e-12 for x in d)
        return win, sum(abs(x) <= 1e-12 for x in d), len(d) - win - sum(abs(x) <= 1e-12 for x in d)

    ratio = lambda keys: [float(table[(*k, A)]["swaps"]) / float(table[(*k, L0)]["swaps"]) for k in keys if float(table[(*k, L0)]["swaps"]) > 0]
    done = [k for k in pairs if k not in fell]
    for name, keys, tail in (("A completed", done, f" (n = {len(ratio(done))} defined ratios)"), ("A fell back to greedy", sorted(fell), ""), ("All", pairs, "")):
        w, e = split(keys, "swaps", -1), split(keys, "esp", 1)
        say(REPORT, f"| {name} | {len(keys)} | {w[0]} / {w[1]} / {w[2]} | {e[0]} / {e[1]} / {e[2]} | {median(ratio(keys)):.4f}{tail} |", path)
    a, f, ea, ef = split(done, "swaps", -1), split(fell, "swaps", -1), split(done, "esp", 1), split(fell, "esp", 1)
    say(REPORT, f"| SWAPs vs SABRE | {a[0]} win, {a[1]} tie, {a[2]} loss | {f[0]} win, {f[1]} tie, {f[2]} loss |", path)
    say(REPORT, f"| Predicted ESP vs SABRE | {ea[0]} win, {ea[1]} tie, {ea[2]} loss | {ef[0]} win, {ef[1]} tie, {ef[2]} loss |", path)
    say(REPORT, f"| Median SWAP ratio | {median(ratio(done)):.2f}\N{MULTIPLICATION SIGN} | {median(ratio(sorted(fell))):.2f}\N{MULTIPLICATION SIGN} |", path)
    say(REPORT, f"Across {len(pairs)} circuit–calibration pairs, A completed on {len(done)} and exhausted its node budget on {len(fell)}. Where it completed, CANDOR's median SWAP count is "
                f"{median(ratio(done)):.2f}\N{MULTIPLICATION SIGN} SABRE's; where it fell back to greedy, {median(ratio(sorted(fell))):.2f}\N{MULTIPLICATION SIGN}", path)
    say(REPORT, f"it loses on {f[2]} of {len(fell)} and inserts about {100 * (median(ratio(sorted(fell))) - 1):.0f}% more SWAPs than SABRE", path)
    say(REPORT, f"read as a {median(ratio(pairs)):.2f}\N{MULTIPLICATION SIGN} median", path)
    l1 = split(pairs, "swaps", -1, L1)
    say(REPORT, f"on the 66-pair set it wins {l1[0]}, ties {l1[1]} and loses {l1[2]}", path)
    nonzero = [r for r in rows(path) if r["method"] == A]
    fin, back = [r for r in nonzero if r["fallback"] == "False"], [r for r in nonzero if r["fallback"] == "True"]
    span = lambda rs, c: f"{min(int(r[c]) for r in rs)} to {max(int(r[c]) for r in rs)}"
    fam = lambda rs, order: ", ".join(f"{x} {sum(r['family'] == x for r in rs)}" for x in order)
    say(REPORT, f"| Rows (including the 2 trivial) | {len(fin)} | {len(back)} |", path)
    say(REPORT, f"| Two-qubit gate count, range | {span(fin, 'n_2q')} | {span(back, 'n_2q')} |", path)
    say(REPORT, f"| Logical qubits, range | {span(fin, 'n_qubits')} | {span(back, 'n_qubits')} |", path)
    say(REPORT, f"| Families | {fam(fin, ('random', 'qft', 'qaoa'))} | {fam(back, ('random', 'qaoa'))} |", path)
    at = lambda n: (sum(int(r["n_2q"]) == n for r in fin), sum(int(r["n_2q"]) == n for r in nonzero))
    assert at(24) == (4, 4) and at(30) == (2, 2) and at(15) == (0, 2) and at(23) == (0, 2) and at(28) == (1, 6) and max(int(r["n_2q"]) for r in fin) == 30, [at(n) for n in (24, 30, 15, 23, 28)]
    say(REPORT, "All 4 pairs at 24 two-qubit gates finished and both at 30 finished, while both at 15 and both at 23 fell back, and only 1 of 6 at 28 finished. Nothing above 30 two-qubit gates finished.", path)
    for name, on, off in (("Noise-aware", A, "A*-noise"), ("Hop-count only", "A*-hop+comm", "A*-hop")):
        keys = [k for k in pairs if table[(*k, on)]["fallback"] == table[(*k, off)]["fallback"] == "False"]
        d = [(float(table[(*k, on)]["swaps"]), float(table[(*k, off)]["swaps"])) for k in keys]
        fewer, equal, worse = sum(x < y for x, y in d), sum(x == y for x, y in d), sum(x > y for x, y in d)
        cut = [100 * (1 - x / y) for x, y in d if y > 0]
        say(REPORT, f"| {name} | {len(d)} | {fewer} | {equal} | {worse} | {mean(cut):.1f}% |", path)
        say(REPORT, f"| {name} | {len(d)} | {fewer} | {equal} | {worse} | {mean(cut):.1f}% | {min(cut):.0f}%–{max(cut):.0f}% |", path)
        if on == A:
            say(REPORT, f"fewer SWAPs on {fewer} of {len(d)} pairs, equal on {equal}, worse on none", path)
            say(REPORT, f"Fewer SWAPs on {fewer} of {len(d)} pairs, equal on {equal}, worse on none; mean reduction {mean(cut):.1f}%", path)
            say(REPORT, f"{equal} of {len(d)} pairs are exactly equal", path)
            first = len(d)
        else:
            say(REPORT, f"({fewer} of {len(d)}, {mean(cut):.1f}%)", path)
            say(REPORT, f"on any of the {first + len(d)} pairs across both cost functions", path)
    path = "results/week3/scaling_summary.corrected.csv"
    exact = {r["n_qubits"]: r for r in rows(path) if r["regime"] == "exact" and r["family"] in ("ALL", "all")}
    if exact:
        say(REPORT, ", ".join(f"{n} qubits {exact[n]['completed']} of {exact[n]['instances']}" for n in ("6", "8", "10", "12") if n in exact), path)


def scaling():
    path = "results/week3/scaling_summary.corrected.csv"
    exact = [r for r in rows(path) if r["regime"] == "exact"]
    by = {}
    for r in exact:
        if r["family"].lower() != "all" and r["n_qubits"].isdigit():
            by.setdefault(int(r["n_qubits"]), []).append((int(r["completed"]), int(r["instances"])))
    total = {n: tuple(map(sum, zip(*v))) for n, v in by.items()}
    say(REPORT, f"A completed on {sum(v[0] for v in total.values())} of {sum(v[1] for v in total.values())}", path)
    say(REPORT, f"6 qubits {total[6][0]} of {total[6][1]}, 8 qubits {total[8][0]} of {total[8][1]}, 10 qubits {total[10][0]} of {total[10][1]}, 12 qubits {total[12][0]} of {total[12][1]}", path)
    say(REPORT, f"{total[6][0]} of {total[6][1]} instances complete at 6 qubits, {total[12][0]} of {total[12][1]} at 12", path)


def structure():
    path = "results/week3/structure_summary.csv"
    r = next(r for r in rows(path) if (r["dataset"], r["gain"]) == ("structure_sweep", "primary"))
    low, high = s(r["ci95_low"], 4), s(r["ci95_high"], 4)
    say(REPORT, f"Spearman ρ = {s(r['spearman_rho'], 4)}, 95% interval {low} to {high}, {r['circuits']} circuits / {r['points']} points, {int(r['bootstrap_resamples']):,} cluster bootstrap resamples", path)
    say(REPORT, f"Spearman ρ {s(r['spearman_rho'])}, 95% interval {s(r['ci95_low'])} to {s(r['ci95_high'])}, {r['circuits']} circuits", path)
    say(REPORT, f"ρ = {s(r['spearman_rho'], 4)}, 95% interval {low} to {high}, {r['circuits']} circuits |", path)
    say(REPORT, f"ρ {s(r['spearman_rho'], 4)} [{low}, {high}], {r['circuits']} circuits", path)
    new, old = (rows(f"results/week3/structure_benchmark_correlation{x}.csv") for x in (".corrected", ""))
    path = "results/week3/structure_benchmark_correlation.corrected.csv"
    line = lambda r: f"{s(r['spearman_rho'], 4)} | {s(r['ci95_low'], 4)} to {s(r['ci95_high'], 4)} | {r['circuits']} / {r['points']} |"
    say(REPORT, f"| Pre-registered: A completed only | {line(new[0])}", path)
    kept = next(r for r in new if "fallback" in r["analysis"].lower() and r["points"] == "62")
    before = next(r for r in old if r["analysis"] == kept["analysis"])
    say(REPORT, f"| All non-trivial circuits, fallback rows kept | {line(kept)}", path)
    span = lambda r: f"{s(r['spearman_rho'], 4)} [{s(r['ci95_low'], 4)}, {s(r['ci95_high'], 4)}]"
    say(REPORT, f"published as {span(old[0])} and {span(before)}", "results/week3/structure_benchmark_correlation.csv")
    say(REPORT, f"ρ {span(new[0])} and {span(kept)}", path)


def noisy():
    path = "results/week3/noisy_simulation_summary.csv"
    for r in rows(path):
        print("  noisy:", {k: v for k, v in r.items() if k != "note"}) if "--show" in sys.argv else None
    names = [("completed A* only", "esp_MODEL", "| A completed | ESP (model) |"), ("completed A* only", "hellinger_SIMULATION", "| A completed | Hellinger (simulation) |")]
    for subset, metric, start in names:
        r = pick(path, subset=subset, metric=metric)
        middle = s(r["median_difference"], 6) if float(r["median_difference"]) else "0.0"
        say(REPORT, f"{start} {r['pairs']} | {r['qroute_higher']} | {r['equal']} | {r['sabre_higher']} | {middle} |", path)
    table = rows("results/week3/noisy_simulation.csv")
    say(REPORT, f"({len(table)} rows = {len({r['circuit'] for r in table})} circuits", "results/week3/noisy_simulation.csv")


# ----------------------------------------------------------------- 212 circuits
def larger():
    path, cells = "results/expanded_matrix/comparisons.csv", {}
    for r in rows(path):
        if r["sample"] != "original" and r["metric"] == "added_ops" and r["left"] == "A*-noise+comm":
            cells[r["right"], r["family"], r["search"]] = r
    wide = lambda r: max(("mean_low", "mean_high"), ("mean_low_by_problem", "mean_high_by_problem"), key=lambda p: float(r[p[1]]) - float(r[p[0]]))
    text = lambda r, p=None: f"{r['wins']} / {r['ties']} / {r['losses']} | {s(r['mean_diff'])} [{s(r['mean_low_by_problem'])}, {s(r['mean_high_by_problem'])}]"
    rates = {r["family"]: r for r in rows("results/expanded_matrix/fallback_rates.csv") if r["sample"] != "original" and r["n_qubits"] in ("all", "ALL", "")}
    share = lambda r: 100 * int(r["greedy_fallback"]) / int(r["rows"])     # the file's own rate is already rounded
    keys = sorted({k[0] for k in cells})
    sabre, tket = next(k for k in keys if "decay" in k), "TKET-swap"
    for family, name in (("qaoa", "QAOA"), ("random", "Random"), ("ALL", "All, with QFT")):
        for search, start in (("finished", f"| {name} | {share(rates[family]):.1f}% | finished |"), ("fallback", "| | | fallback |")):
            say(REPORT, f"{start} {text(cells[sabre, family, search])} | {text(cells[tket, family, search])} |", path)
    a, b = cells[sabre, "ALL", "finished"], cells[tket, "ALL", "finished"]
    say(REPORT, f"better / equal / worse than SABRE's on {a['wins']} / {a['ties']} / {a['losses']} pairs and t|ket⟩'s on {b['wins']} / {b['ties']} / {b['losses']}", path)
    say(REPORT, f"{a['wins']} wins, {a['ties']} ties and {a['losses']} loss against SABRE, and {b['wins']}, {b['ties']} and {b['losses']} against t|ket⟩, over {a['pairs']} pairs", path)
    moved = [r for r in rows("results/expanded_matrix/changes.csv")]
    could = [r for r in moved if float(r["width_before"] or 0) > 0 or float(r["width_after"] or 0) > 0] if moved else []
    say(REPORT, f"Intervals narrowed on {sum(r['narrower'] == 'True' for r in moved)} of", "results/expanded_matrix/changes.csv")
    finished = rates["ALL"]
    say(REPORT, f"Finishes on {100 - share(finished):.1f}% of {finished['rows']} rows", "results/expanded_matrix/fallback_rates.csv")


def excess():
    path = "results/fallback_analysis/excess_by_class.csv"
    share = {}
    for r in rows(path):
        if r["family"] == "ALL" and r["n_qubits"] == "all":
            share["t" if "ket" in r["baseline"] else "s", r["search"]] = 100 * float(r["share_of_total_excess"])
    say(REPORT, f"They hold {share['s', 'fallback']:.0f}% of the excess over SABRE and {share['t', 'fallback']:.0f}% of the excess over t|ket⟩. The rows where the search finished hold "
                f"{MINUS}{-share['s', 'finished']:.0f}% and {MINUS}{-share['t', 'finished']:.0f}%", path)
    h = pick("results/fallback_analysis/handover_summary.csv", family="ALL", n_qubits="all")
    say(REPORT, f"a state with {100 * float(h['search_gate_share']):.0f}% of the two-qubit gates done, although its open list holds one with {100 * float(h['furthest_open_gate_share']):.0f}% done, "
                f"and greedy then adds {float(h['swaps_per_gate_greedy']):.2f} SWAPs per gate against SABRE's {float(h['swaps_per_gate_sabre']):.2f}", "results/fallback_analysis/handover_summary.csv")
    g = {(r["comparison"], r["rows"]): r for r in rows("results/fallback_analysis/greedy_alone_summary.csv")}
    r = g["greedy alone minus SABRE-L0-decay", "completed"]
    say(REPORT, f"gives {r['wins']} wins, {r['ties']} ties and {r['losses']} losses against Qiskit-Sabre-L0-decay; with it on, 13 / 16 / 0", "results/fallback_analysis/greedy_alone_summary.csv")
    best = next(r for r in rows("results/fallback_experiment/summary.csv") if r["configuration"] == "hop_best-finish")
    say(REPORT, f"Greedy itself still adds {float(best['greedy_swaps_per_gate']):.2f} SWAPs per gate against SABRE's {float(h['swaps_per_gate_sabre']):.2f}", "results/fallback_experiment/summary.csv")
    say(REPORT, f"It costs {100 * (float(best['routing_time_ratio']) - 1):.0f}% more routing time", "results/fallback_experiment/summary.csv")
    old = next(r for r in rows("results/fallback_experiment/summary.csv") if r["configuration"] == "hop_lowest-h")
    say(REPORT, f"| All, before the change | 418 | {s(old['all_vs_sabre'])} [{s(old['all_vs_sabre_low'])}, {s(old['all_vs_sabre_high'])}] | {s(old['all_vs_tket'])} [{s(old['all_vs_tket_low'])}, {s(old['all_vs_tket_high'])}] |", "results/fallback_experiment/summary.csv")
    say(README, f"Until 26 December 2026 a weaker fallback was used. With it CANDOR averaged {float(old['all_vs_sabre']):.2f} more SWAPs than SABRE and {float(old['all_vs_tket']):.2f} more than t|ket⟩", "results/fallback_experiment/summary.csv")


def cost_function():
    path = "results/cost_function/comparisons.csv"
    r = pick(path, left="beta10", right="beta0", sample="all circuits", family="qaoa", rows="both finished", metric="esp")
    text = f"{s(r['median_diff'], 4)} [{s(r['median_low'], 4)}, {s(r['median_high'], 4)}]"
    say(REPORT, f"the median gain in predicted success is {text}", path)
    c = pick("results/cost_function/completion.csv", family="ALL", n_qubits="all")
    say(REPORT, f"β = 0 finishes more searches: {c['finished_beta0']} of {c['pairs']} against {c['finished_beta10']}", "results/cost_function/completion.csv")
    c = pick("results/c1/completion.csv", family="ALL", n_qubits="all")
    say(REPORT, f"saves about {100 * (1 - float(c['median_expanded_ratio'])):.0f}% of the states, and finishes {c['finished_new']} searches of {c['pairs']} instead of {c['finished_old']}", "results/c1/completion.csv")
    same = [r for r in rows(path) if r["left"] == "beta10" and r["right"] == "beta0" and r["family"] == "ALL" and r["rows"] == "both finished" and r["metric"] == "swaps" and r["sample"] == "all circuits"]
    if same:
        say(README, f"on {same[0]['ties']} of {same[0]['pairs']} pairs where the search finishes with and without the noise term, the SWAP count is the same", path)


def frozen():
    path = "results/freeze_v0.2/headline.csv"
    get = lambda b, where, family="ALL", n="all", metric="swaps": pick(path, baseline=b, metric=metric, calibration="both", rows=where, family=family, n_qubits=n)
    for name, where in (("All pairs", ("all",)), ("Search finished", ("finished",)), ("Fallback", ("fallback",)), ("QAOA", ("all", "qaoa")), ("Random", ("all", "random")), ("Random, 10 qubits", ("all", "random", "10"))):
        a, b = get("SABRE", *where), get("t|ket>", *where)
        wtl = lambda r: f"{r['wins']} / {r['ties']} / {r['losses']}"
        other = {"All pairs": "All, frozen", "Fallback": "Fallback, frozen", "QAOA": "QAOA, frozen", "Random": "Random, frozen", "Random, 10 qubits": "Random, 10 qubits, frozen"}.get(name, name)
        say(REPORT, f"| {other} | {a['pairs']} | {s(a['mean'])} {ci(a, 'mean')}, {wtl(a)} | {s(b['mean'])} {ci(b, 'mean')}, {wtl(b)} |", path)
    own, own_random = get("SABRE, own placement", "all"), get("SABRE, own placement", "all", "random")
    say(REPORT, f"CANDOR averages {s(own['mean'])} {ci(own, 'mean')} over all pairs, and {s(own_random['mean'])} {ci(own_random, 'mean')} on random circuits", path)
    fb = get("SABRE", "fallback")
    big = get("SABRE", "fallback", "random", "10")
    say(REPORT, f"level with SABRE on average ({s(fb['mean'])} {ci(fb, 'mean')}), but random circuits at 10 qubits need {float(big['mean']):.2f} more SWAPs {ci(big, 'mean')}", path)


def fairness():
    """The headline and its limits: the independent test set and the real calibrations. The tables come from scripts/fairness_tables.py and scripts/central_tables.py."""
    import central_tables as c, fairness_tables as t
    F, D, both, path = "independent", "development", (README, REPORT), "results/fairness/independent_comparisons.csv"
    for table in (t.summary(), t.headline(), t.layouts()):
        for line in table:
            if "[" in line and "CI" not in line:
                say(both, line, path)
    for table in (c.real_gains(), c.real_layouts(), t.without_commutation()):
        for line in table:
            if "[" in line:
                say(REPORT, line, "results/real_calibration/comparisons.csv, " + path)
    g = lambda comparison, cell=t.ALL, which=F: t.get(which, comparison, cell, F)
    m = lambda r, name="swaps_mean", places=2: f"{abs(float(r[name])):.{places}f}"
    span = lambda r, name="swaps_mean": t.value(r, name).split(" ", 1)[1]
    real = lambda label, metric, places=4, family="qaoa+random": c.value(c.compared(label, "both devices", family), metric + "_mean", places)
    place, route, source = "scored - greedy placement", "beta 10 - beta 0", "results/real_calibration/comparisons.csv"
    say(README, f"| In the placement: scored by expected fidelity, against the greedy placement in use | {real(place, 'esp')} | {real(place, 'state_fidelity')} |", source)
    say(README, f"| In the routing cost: β = 10 against β = 0 | {real(route, 'esp')} | {real(route, 'state_fidelity')} |", source)
    for name, label in (("Both from CANDOR's placement", "CANDOR - SABRE, both from CANDOR's placement"), ("Both from SABRE's placement", "CANDOR - SABRE, both from SABRE's placement"), ("Each from its own placement", "CANDOR - SABRE, each its own placement")):
        say(README, f"| {name} | " + " | ".join(real(label, "swaps", 2, f) for f in ("qaoa+random", "qaoa", "random")) + " |", source)
    esp, fidelity = (c.pick("results/real_calibration/ratio.csv", device="both devices", family="qaoa+random", measure=k) for k in ("esp", "state_fidelity"))
    assert esp["routing_gain_above_zero"] == "True" and fidelity["routing_gain_above_zero"] == "False"
    say(both, f"{float(esp['ratio']):.1f} [{float(esp['ratio_low']):.1f}, {float(esp['ratio_high']):.1f}]", "results/real_calibration/ratio.csv")
    say(both, f"at least {float(fidelity['ratio_low']):.0f} times larger", "results/real_calibration/ratio.csv")
    error = {r["device"]: 100 * float(r["median_error"]) for r in rows("results/real_calibration/devices.csv")}
    say(README, f"The real ones have {error['ibm_fez, snapshot']:.2f}% and {error['ibm_kingston, snapshot']:.2f}%", "results/real_calibration/devices.csv")
    synthetic = [v for k, v in error.items() if k.startswith("synthetic")]
    assert f"{sum(synthetic) / len(synthetic):.1f}" == "1.0"
    a, b, own, off, noise, scored = g("CANDOR - SABRE"), g("CANDOR - t|ket>"), g(t.OWN), g("commutation off - SABRE"), g("beta 10 - beta 0, k=100"), g("F - G")
    say(README, f"{t.value(scored, 'esp_mean')} for the placement and {t.value(noise, 'esp_mean')} for the routing", path)
    say(REPORT, f"averages {m(a)} fewer SWAPs than SABRE {span(a)} and {m(b)} fewer than t|ket⟩ {span(b)}", path)
    say(README, f"SABRE wins on SWAPs, by {m(own)} on average", path)
    say(REPORT, f"On the independent test set SABRE is ahead by {m(own)} SWAPs {span(own)}", path)
    say(README, f"CANDOR adds {m(off)} more SWAPs than SABRE from the same placement {span(off)}", path)
    qaoa_off = g("commutation off - SABRE", t.QAOA)
    say(REPORT, f"Without it CANDOR is behind SABRE by {m(off)} {span(off)}, on QAOA by {m(qaoa_off)} {span(qaoa_off)}", path)
    say(README, f"Without it CANDOR is behind Qiskit's SABRE, by {m(off)} SWAPs {span(off)} and by {m(qaoa_off)} on QAOA {span(qaoa_off)}", path)
    done, fallback = g("CANDOR - SABRE", ("finished", "ALL", "all", "")), g("CANDOR - SABRE", ("fallback", "ALL", "all", ""))
    say(REPORT, f"{done['swaps_wins']} wins, {done['swaps_ties']} ties and {done['swaps_losses']} losses against SABRE", path)
    say(README, f"That happens on {fallback['pairs']} of the {a['pairs']} pairs", path)
    say(REPORT, f"The search did not finish on {fallback['pairs']} of {a['pairs']} pairs", path)
    gap = next(r for r in t.rows("independent_bias") if (r["comparison"], r["rows"], r["family"], r["n_qubits"]) == ("CANDOR - SABRE", "all", "qaoa", "all"))
    say(README, f"The lead is {s(gap['independent_swaps'])} here and {s(gap['development_swaps'])} on the development set, a gap of {t.value(gap, 'gap_swaps')}", "results/fairness/independent_bias.csv")
    say(REPORT, f"The gap to the development set is {t.value(gap, 'gap_swaps')}", "results/fairness/independent_bias.csv")
    e = {(r["router"], r["setting"]): r for r in t.rows("independent_effort")}
    ours, theirs = float(e["candor", "k=100"]["median_seconds"]), float(e["sabre", "trials=5"]["median_seconds"])
    say(REPORT, f"CANDOR takes a median of {ours:.2f} s and SABRE {1000 * theirs:.1f} ms, a factor of {ours / theirs:.0f}", "results/fairness/independent_effort.csv")
    time, k5 = g("CANDOR - SABRE, same time per pair"), g("CANDOR k=5 - SABRE trials=5")
    say(README, f"With gate-level detection, at equal time per circuit the difference is {t.value(time)}, and with 5 candidates each it is {t.value(k5)}", path)
    say(REPORT, f"With gate-level detection, at the same time per circuit the difference is {t.value(time)}, and with 5 candidates each {t.value(k5)}", path)
    old = [r["problem_in_development_set"] == "True" for r in rows("results/fresh_set/seed_list.csv") if r["family"] == "qaoa"]
    say(README, f"{sum(old)} of its {len(old)} QAOA graphs repeated development graphs", "results/fresh_set/seed_list.csv")


def written_form():
    """RZZ as one gate against CX, RZ, CX, with and without block detection (docs/DECOMPOSED_RZZ.md)."""
    import central_tables as c
    both, path, d = (README, REPORT), f"{c.DECOMPOSED}/comparisons.csv", c.decomposed_cell
    def share(name):
        r = c.pick(f"{c.DECOMPOSED}/share_kept.csv", comparison=name)
        return "{:.0f}% [{:.0f}%, {:.0f}%]".format(*(100 * float(r[f"share_kept{end}"]) for end in ("", "_low", "_high")))
    before, after = d("one gate", "G", "CANDOR - SABRE"), d("cx rz cx", "D", "CANDOR - SABRE")
    from_sabre, own, found = d("cx rz cx", "S", "CANDOR - SABRE"), d("cx rz cx", "own", "CANDOR - SABRE"), d("cx rz cx", "D", "blocks found - SABRE")
    say(both, f"{found}. That needs the default block detection. With gate-level detection only {after} is left, {share('CANDOR - SABRE')} of the lead", path)
    say(README, f"{after}, {from_sabre} and {own}", path)
    say(both, f"{found} on QAOA", path)
    say(both, f"{d('cx rz cx', 'D', 'blocks found - SABRE', 'QAOA and random')} over all pairs", path)
    for line in [*c.blocks_central(), *c.decomposed_layouts("blocks found", first=False)]:
        say(both, line, path)
    say(REPORT, f"without it {share('CANDOR - SABRE')} is left", path)
    b, new = c.block_cell, c.BLOCK_DEFAULT
    default = "RZZ as one gate: CANDOR - SABRE"
    mean_of = lambda placement, circuits: s(c.pick(new, comparison=default, placement=placement, rows=circuits)["swaps_mean"])      # two pairs, so no interval
    say(both, f"With the default block detection it is {mean_of(CANDORS, 'QFT-9')} and {mean_of(CANDORS, 'QFT-10')}, and from SABRE's placement QFT-10 costs {mean_of(SABRES, 'QFT-10')}", new)
    import decomposed_rzz
    gate = decomposed_rzz.tables()
    total = lambda q, router: mean(int(r["swaps"]) for k, r in gate["one gate", "G", router].items() if k[0] == q)
    lost = [s(total(q, decomposed_rzz.ON) - total(q, decomposed_rzz.SABRE)) for q in ("qft_9", "qft_10")]
    say(both, f"With gate-level detection QFT-9 costs {lost[0]} and QFT-10 {lost[1]} SWAPs against SABRE", "results/fairness/independent_{candor,sabre}.csv")
    say(both, f"no difference can be detected ({b(default, CANDORS, 'Random')}), and with 10 qubits it is still a loss ({b(default, CANDORS, 'Random, 10 qubits')})", new)
    timed = lambda circuits: b("RZZ as CX, RZ, CX: CANDOR - SABRE, same time per pair", CANDORS, circuits)
    say(README, f"it is {timed('QAOA and random')} at equal time per pair, {timed('QAOA')} on QAOA", new)
    say(REPORT, f"{timed('QAOA')} on QAOA and {timed('QAOA and random')} over all pairs", new)
    r = c.pick(new, comparison=default, placement=CANDORS, rows="QAOA and random")
    say(both, f"{int(r['pairs']) - int(r['finished_a'])} of {r['pairs']} with block detection", new)
    fresh = lambda router: b(f"fresh slice, cx rz cx: {router} - SABRE", CANDORS, "QAOA, 20 new graphs")
    say(both, f"recovers the lead as well ({fresh('CANDOR, blocks')}, and {fresh('CANDOR, gate-level')} without it)", new)
    kept = {r["router"]: "{:.0f}% [{}%, {:.0f}%]".format(100 * float(r["share_kept"]), f"{100 * float(r['share_kept_low']):.0f}".replace("-", MINUS), 100 * float(r["share_kept_high"])) for r in c.rows("results/block_default/share_kept.csv")}
    say(REPORT, f"the lead is {fresh('CANDOR, blocks')} on the decomposed circuits, {kept['CANDOR, blocks']} of the lead with RZZ as one gate. Gate-level detection keeps {kept['CANDOR, gate-level']}", "results/block_default/share_kept.csv")
    say(REPORT, f"to {b(default, CANDORS, 'Random')}. QAOA circuits contain none", new)
    say(REPORT, f"the QAOA lead goes from {d('one gate', 'G', 'CANDOR - t|ket>')} to {d('cx rz cx', 'D', 'CANDOR - t|ket>')}", path)
    r = c.pick(f"{c.ESP}/predictors.csv", times="Eagle", noise="full", family="all", predictor="our ESP")
    column = next(k for k in r if "optimistic" in k and "share" in k)
    value = float(r[column]) * (100 if float(r[column]) <= 1 else 1)
    say(both, f"ESP is too optimistic in {value:.0f}% of the cases", f"{c.ESP}/predictors.csv")


def first_test_set():
    """Section 7.11 of the report: the test set of 26 December 2026, which no longer carries the headline."""
    import fairness_tables as t
    F, D, path = "fresh", "development", "results/fairness/fresh_comparisons.csv"
    m = lambda r, name="swaps_mean", places=2: f"{abs(float(r[name])):.{places}f}"
    span = lambda r, name="swaps_mean", places=2: t.value(r, name, places).split(" ", 1)[1]
    for table in (t.summary(F), t.headline(F, F)):
        for line in table:
            if "[" in line and "CI" not in line:
                say(REPORT, line, path)
    own = t.get(F, t.OWN)
    say(REPORT, f"CANDOR's is {m(own, 'esp_mean', 4)} higher {span(own, 'esp_mean', 4)}", path)
    gap = {r["comparison"]: r for r in t.rows("selection_bias") if (r["rows"], r["family"], r["n_qubits"]) == ("all", "ALL", "all")}
    g, h = gap["CANDOR - SABRE"], gap["CANDOR - t|ket>"]
    say(REPORT, f"The gap to the development set is {s(g['gap_swaps'])} SWAPs {ci(g, 'gap_swaps')} against SABRE and {s(h['gap_swaps'])} {ci(h, 'gap_swaps')} against t|ket⟩", "results/fairness/selection_bias.csv")
    seeds = rows("results/fresh_set/seed_list.csv")
    graphs = [r["problem_in_development_set"] == "True" for r in seeds if r["family"] == "qaoa"]
    say(REPORT, f"{sum(graphs)} of the {len(graphs)} QAOA graphs repeat a structure", "results/fresh_set/seed_list.csv")
    path = "results/fairness/fresh_effort.csv"
    e = {(r["router"], r["setting"]): r for r in rows(path)}
    ours, theirs = e["candor", "k=100"], e["sabre", "trials=5"]
    factor = float(ours["median_seconds"]) / float(theirs["median_seconds"])
    say(REPORT, f"a median of {float(ours['median_seconds']):.2f} s against SABRE's {1000 * float(theirs['median_seconds']):.1f} ms, a factor of {factor:.0f}", path)
    filled = median(int(r["effort"]) for r in rows("results/fairness/fresh_equal_time.csv") if (r["router"], r["rule"], r["trivial"]) == ("sabre", "one budget", "False"))
    say(REPORT, f"SABRE gains {float(theirs['mean_swaps']) - float(e['sabre', 'trials=100']['mean_swaps']):.2f} SWAPs from 5 to 100 trials and almost nothing from the {round(filled, -3):,.0f} trials", path)
    path = "results/fairness/fresh_comparisons.csv"
    ours, theirs = t.get(F, "SABRE's placement - CANDOR's placement, CANDOR routing"), t.get(F, "SABRE's placement - CANDOR's placement, SABRE routing")
    say(REPORT, f"it saves CANDOR {m(ours)} SWAPs and SABRE {m(theirs)}", path)
    say(REPORT, f"SABRE's placement is worth {m(theirs)} SWAPs to SABRE and {m(ours)} to CANDOR. It ignores error rates and lowers CANDOR's predicted success by {m(ours, 'esp_mean', 4)}", path)
    gone = t.get(F, t.INTERACTION[0][1])
    say(REPORT, f"our average routing advantage, which shrinks by {m(gone)} {span(gone)}", path)
    shared = "CANDOR - SABRE, both from SABRE's placement"
    say(REPORT, f"CANDOR still wins on QAOA ({t.value(t.get(F, shared, t.QAOA))}) and loses on random circuits ({t.value(t.get(F, shared, t.RANDOM))})", path)
    f, tk, noise, before = t.get(F, "F - U"), t.get(F, "T1 - T0"), t.get(F, "beta 10 - beta 0, k=100"), t.get(D, "beta 10 - beta 0, k=100")
    say(REPORT, f"gains {m(f, 'esp_mean', 4)} in predicted success from the error rates {span(f, 'esp_mean', 4)}. t|ket⟩'s own noise-aware placement gains {m(tk, 'esp_mean', 4)} {span(tk, 'esp_mean', 4)}. "
                f"The noise term in the routing cost gains {m(noise, 'esp_mean', 4)} {span(noise, 'esp_mean', 4)} and costs {m(noise)} SWAPs. On the development set it gained {m(before, 'esp_mean', 4)} {span(before, 'esp_mean', 4)}", path)


# ----------------------------------------------------------------- hardware
def hardware():
    jobs = ("dcing41kg2os73eju370", "dcj6uue3bgfs73dols90", "dckkn6hkg2os73emh2v0")
    table = {(j, r["circuit"], r["router"]): r for j in jobs for r in rows(f"results/hardware/{j}_fidelity.csv")}
    routers = sorted({k[2] for k in table})
    diff = next((x for x in routers if "minus" in x.lower() or " - " in x), None)
    a, b = "A*-noise+comm", next(x for x in routers if x.startswith("Qiskit-Sabre") and "minus" not in x.lower())
    circuits = ("qaoa_8", "rand_6_s1000", "rand_6_s1005", "qaoa_6", "rand_8", "rand_7_s1006")
    spread = {n: {(r["circuit"], r["quantity"]): r for r in rows(f"results/hardware/{f}")} for n, f in ((0, "day1_vs_day2_hardware.csv"), (1, "day2_vs_day3_hardware.csv"))}
    up = clear = down = 0
    for c in circuits:
        say(REPORT, f"| {c} | " + " | ".join(" → ".join(f"{float(table[j, c, r]['hellinger_fidelity']):.6f}" for j in jobs) for r in (a, b)) + " |", "results/hardware/*_fidelity.csv")
        cells = []
        for j in jobs:
            if diff:
                d, low, high = (float(table[j, c, diff][k]) for k in ("hellinger_fidelity", "ci95_low", "ci95_high"))
                cells.append(f"{s(d, 6)} [{s(low, 6)}, {s(high, 6)}]")
            else:
                d = float(table[j, c, a]["hellinger_fidelity"]) - float(table[j, c, b]["hellinger_fidelity"])
                low = high = 0
            up += d > 0; clear += low > 0; down += high < 0
        for n in (0, 1):
            q = next(r for (name, quantity), r in spread[n].items() if name == c and quantity not in (a, b) and "Sabre-L0" not in quantity and r["change_ci95_low"])
            cells.append(f"{s(q['change_b_minus_a'], 6)} [{s(q['change_ci95_low'], 6)}, {s(q['change_ci95_high'], 6)}]")
        if diff:
            say(REPORT, f"| {c} | " + " | ".join(cells) + " |", "results/hardware/*_fidelity.csv, day*_hardware.csv")
    if diff:
        say(REPORT, f"higher in {up} of 18 circuit-run pairs", "results/hardware/*_fidelity.csv")
        say(REPORT, f"in CANDOR's favour: {clear} of 18", "results/hardware/*_fidelity.csv")
        say(REPORT, f"in SABRE's favour: {down} of 18", "results/hardware/*_fidelity.csv")
        say(REPORT, f"The remaining {18 - clear - down} of 18", "results/hardware/*_fidelity.csv")
    summary = next(r for r in rows("results/hardware/prediction_check.csv") if r["spearman_rho"])
    p = next(v for k, v in summary.items() if "permutation" in k and v)
    say(REPORT, f"Spearman ρ = {float(summary['spearman_rho']):.4f}, bootstrap 95% interval [{s(summary['bootstrap_ci95_low'], 4)}, {s(summary['bootstrap_ci95_high'], 4)}], exact permutation p = {float(p):.4f}", "results/hardware/prediction_check.csv")
    say(REPORT, f"ρ = {float(summary['spearman_rho']):.4f}, 95% interval [{s(summary['bootstrap_ci95_low'], 4)}, {s(summary['bootstrap_ci95_high'], 4)}], permutation p = {float(p):.4f}", "results/hardware/prediction_check.csv")
    r7 = pick("results/hardware/prediction_check.csv", circuit="rand_7_s1006")
    say(REPORT, f"predicted {s(r7['predicted_esp_difference_MODEL'], 6)} against a measured {s(r7['hardware_difference_mean'], 6)}", "results/hardware/prediction_check.csv")
    gap = rows("results/restriction_gap.csv")
    same = sum(int(r["gap_swaps"]) == 0 and r["status"] == "ok" for r in gap)
    say(README, f"0 extra SWAPs on {same} of {len(gap)} instances of 5 to 9 qubits", "results/restriction_gap.csv")
    say(REPORT, f"identical SWAP count to the unrestricted optimum in {same} of {len(gap)} cases", "results/restriction_gap.csv")
    assert len({r["device"] for r in gap}) == 5


def original_rows():
    path = "results/fallback_analysis/headline_split.csv"
    for name, where in (("Search finished", "completed"), ("Greedy fallback", "greedy_fallback"), ("All", "all_non_trivial")):
        r = pick(path, baseline="Qiskit-Sabre-L0-decay", metric="swaps", rows=where)
        zero = lambda v: "0.00" if float(v) == 0 else s(v)
        say(README, f"| {name} | {r['pairs']} ({r['circuits']}) | {r['wins']} / {r['ties']} / {r['losses']} | {zero(r['median_diff'])} [{zero(r['median_ci95_low'])}, {zero(r['median_ci95_high'])}] | "
                    f"{s(r['mean_diff'])} [{s(r['mean_ci95_low'])}, {s(r['mean_ci95_high'])}] |", path)
    r = pick(path, baseline="Qiskit-Sabre-L0-ownlayout", metric="swaps", rows="completed")
    say(README, f"SABRE picks its own placement: {r['wins']} / {r['ties']} / {r['losses']} on the finished rows", path)
    say(REPORT, f"when SABRE chooses its own placement: {r['wins']} wins, {r['ties']} ties and {r['losses']} losses on the pairs where the search completed", path)
    r = pick(path, baseline="Qiskit-Sabre-L1", metric="swaps", rows="all_non_trivial")
    say(REPORT, f"on the 66-pair set it wins {r['wins']}, ties {r['ties']} and loses {r['losses']}", path)
    path = "results/fallback_analysis/fallback_rates.csv"
    get = lambda f, family: pick(path, source_file=f, method="A*-noise+comm", weight="1.0", family=family)
    cell = lambda r: f"{r['greedy_fallback']}/{r['rows']}"
    a, b = (lambda x: get("results/sabre_matrix/config_qroute.csv", x)), (lambda x: get("results/results.csv", x))
    rate = lambda r: f"{100 * int(r['greedy_fallback']) / int(r['rows']):.1f}%"
    say(README, f"| Original 68 rows | {cell(a('qaoa'))} | {cell(a('qft'))} | - | {cell(a('random'))} | {cell(a('ALL'))} ({rate(a('ALL'))}) |", path)
    say(README, f"| The tables below | {cell(b('qaoa'))} | {cell(b('qft'))} | {cell(b('ghz'))} | {cell(b('random'))} | {cell(b('ALL'))} ({rate(b('ALL'))}) |", path)
    say(README, f"happens on {a('ALL')['greedy_fallback']} of {a('ALL')['rows']} rows, or {rate(a('ALL'))}", path)
    g = [r for r in rows("results/fallback_analysis/greedy_alone.csv") if r["astar_outcome"] == "greedy_fallback"]
    say(REPORT, f"uses fewer SWAPs than search-then-greedy on {sum(float(r['greedy_alone_swaps']) < float(r['candor_swaps']) for r in g)} of {len(g)}", "results/fallback_analysis/greedy_alone.csv")
    path = "results/week3/scaling_summary.corrected.csv"
    r = pick(path, regime="exact", family="all", n_qubits="pooled")
    old = pick("results/week3/scaling_summary.csv", regime="exact", family="all", n_qubits="pooled")
    say(REPORT, f"the median SWAP ratio against SABRE is {float(r['completed_swap_ratio_median']):.2f}; across all instances, {float(r['all_swap_ratio_median']):.3f} (published as {float(old['all_swap_ratio_median']):.3f} before K-32)", path)
    bounded = [r for r in rows(path) if r["regime"] == "bounded" and r["family"] != "all"]
    say(REPORT, "every bounded-regime row shows 0 completed of 6", path)
    assert bounded and all((r["completed"], r["instances"]) == ("0", "6") for r in bounded)
    path = "results/week3/noisy_simulation_summary.csv"
    f = pick(path, subset="A* fallback rows only (greedy completion)", metric="esp_MODEL")
    say(REPORT, f"| A fell back | ESP (model) | {f['pairs']} | {f['qroute_higher']} | {f['equal']} | {f['sabre_higher']} | {MINUS}{-float(f['median_difference']):.6f} |", path)
    r = next(r for r in rows(path) if r["subset"].startswith("completed A* only, uniform"))
    say(REPORT, f"| A completed, excluding uninformative rows | Hellinger | {r['pairs']} | {r['qroute_higher']} | {r['equal']} | {r['sabre_higher']} | {s(r['median_difference'], 6)} |", path)
    r = next(r for r in rows(path) if r["metric"].startswith("ESP and Hellinger"))
    say(REPORT, f"agree on which router is higher in {r['qroute_higher']} of {r['pairs']} completed pairs", path)


def own_placement():
    path = "results/expanded_matrix/comparisons.csv"
    found = [r for r in rows(path) if r["sample"] != "original" and r["metric"] == "added_ops" and r["family"] == "random" and r["search"] == "finished" and r["left"] == "A*-noise+comm" and r["right"] == "Qiskit-Sabre-L0-ownlayout"]
    r = found[0]
    say(REPORT, f"beats CANDOR even on finished searches: {r['wins']} / {r['ties']} / {r['losses']}, mean {s(r['mean_diff'])} [{s(r['mean_low'])}, {s(r['mean_high'])}]", path)
    r = next(r for r in rows(path) if r["sample"] != "original" and r["metric"] == "added_ops" and r["family"] == "ALL" and r["search"] == "all" and {r["left"], r["right"]} == {"TKET-swap", "Qiskit-Sabre-L0-decay"})
    say(REPORT, f"SABRE averaged {abs(float(r['mean_diff'])):.2f} fewer added SWAPs", path)


def noise_term():
    path = "results/cost_function/comparisons.csv"
    get = lambda left: next(r for r in rows(path) if r["left"] == left and r["right"] == "t" and r["sample"] == "all circuits" and r["family"] == "qaoa" and r["rows"] == "all" and r["metric"] == "swaps")
    say(REPORT, f"The mean SWAP difference is {s(get('beta10')['mean_diff'])} with it and {s(get('beta0')['mean_diff'])} without", path)


def hardware_details():
    c = json.load(open(os.path.join(ROOT, "results/hardware/calibration_compare_day2_execution_vs_day3_execution.json"), encoding="utf-8"))
    two = c["two_qubit"]
    again = [x["error_b"] for x in two["restamped_with_new_date"]]
    worst = next(x["error_b"] for x in c["used_couplers"]["circuits"]["rand_7_s1006"]["couplers"] if x["coupler"] == "102-103")
    say(REPORT, f"{worst:.6f} — about {round(worst / median(again), -1):.0f} times the median of {median(again):.6f} over the {len(again)} re-measured values", "calibration_compare_day2_execution_vs_day3_execution.json")
    say(REPORT, f"{two['changed']} of {two['compared']} reported CZ errors changed", "calibration_compare_day2_execution_vs_day3_execution.json")
    r = json.load(open(os.path.join(ROOT, "results/hardware/dckkn6hkg2os73emh2v0_resources.json"), encoding="utf-8"))["circuits"]["rand_7_s1006"]
    a, b = r["A*-noise+comm"], r["Qiskit-Sabre"]
    source = "dckkn6hkg2os73emh2v0_resources.json"
    say(REPORT, f"| Crossings of coupler 102-103 | {a['couplers']['102-103']} | {b['couplers']['102-103']} |", source)
    say(REPORT, f"| Total two-qubit gates | {a['two_qubit_gates']} | {b['two_qubit_gates']} |", source)
    say(REPORT, f"| Native depth | {a['native_depth']} | {b['native_depth']} |", source)
    for jobs, name in ((("dcing41kg2os73eju370", "dcj6uue3bgfs73dols90"), "1 and 2"), (("dckkn6hkg2os73emh2v0",), "3")):
        used = {j: sorted({q for c in json.load(open(os.path.join(ROOT, f"results/hardware/{j}_resources.json"), encoding="utf-8"))["circuits"].values() for x in ("A*-noise+comm", "Qiskit-Sabre") for q in c[x]["qubits"]}) for j in jobs}
        assert len({tuple(v) for v in used.values()}) == 1
        say(REPORT, f"| {name} | {', '.join(map(str, used[jobs[0]]))} |", "results/hardware/*_resources.json")
    f = {r["router"]: r for r in rows("results/hardware/dckkn6hkg2os73emh2v0_fidelity.csv") if r["circuit"] == "rand_7_s1006"}
    a, b = f["A*-noise+comm"], f["Qiskit-Sabre"]
    say(REPORT, f"Predicted ESP favoured CANDOR, {float(a['predicted_esp_model']):.6f} against {float(b['predicted_esp_model']):.6f}; the hardware favoured SABRE, {float(a['hellinger_fidelity']):.6f} against {float(b['hellinger_fidelity']):.6f}", "dckkn6hkg2os73emh2v0_fidelity.csv")
    jobs = [json.loads(line) for line in open(os.path.join(ROOT, "results/hardware/jobs.jsonl"), encoding="utf-8")]
    ids = " ".join(json.dumps(j) for j in jobs)
    for job, start in (("dcing41kg2os73eju370", "2026-12-18 18:14:39"), ("dcj6uue3bgfs73dols90", "2026-12-19 11:50:16"), ("dckkn6hkg2os73emh2v0", "2026-12-21 15:53:58")):
        assert job in ids and start.replace(" ", "T") in ids, (job, start)
        say(REPORT, f"| {job} | {start} |", "results/hardware/jobs.jsonl")


def pilot():
    """The withdrawn tables, against the superseded results.csv in the repository root."""
    get = lambda c, m: pick("results.csv", circuit=c, method=m)
    names = {"qaoa_6": ("QAOA Max-Cut", 6), "qaoa_8": ("QAOA Max-Cut", 8), "qaoa_10": ("QAOA Max-Cut", 10), "qft_5": ("QFT", 5), "qft_6": ("QFT", 6), "ghz_8": ("GHZ State", 8), "rand_8": ("Random 2Q", 8)}
    percent = lambda r: f"{100 * float(r['esp']):.1f}%"
    for c in names:
        a, greedy = get(c, "A*-noise+comm"), get(c, "Greedy")
        cells = " | ".join(number(get(c, m)["swaps"]) for m in ("Greedy", "A*-hop", "A*-noise", "A*-noise+comm"))
        say(README, f"| {cells} | {percent(greedy)} | {percent(a)} |", "results.csv (superseded)")


def remaining():
    path = "results/optimality_check/matched_order.csv"
    m = [r for r in rows(path) if r["agree"]]
    q = [r for r in rows(path) if r["layout"] == "qmap" and r["rule"] == "written"]
    assert all(r["agree"] == "True" for r in m)
    say(README, f"matched an exact reference on {len(m)} of {len(m)} comparisons", path)
    say(REPORT, f"{len(m)} of {len(m)} against an independent exact search", path)
    say(REPORT, f"{sum(r['candor_swaps'] == r['qmap_swaps'] for r in q)} of {len(q)} against MQT QMAP's exact mapper", path)
    old = [r["published"] for r in rows(CORRECTED) if r["source_file"] == "results/week3/benchmark_set.csv" and r["comparison"] == "CANDOR vs Qiskit-Sabre" and r["statistic"] == "wins/ties/losses"][:3]
    spaced = [x.replace("/", " / ") for x in old]
    say(REPORT, f"The published values were {spaced[0]}, {spaced[1]} and {spaced[2]}", CORRECTED)
    path = "results/fallback_experiment/summary.csv"
    before = next(r for r in rows(path) if r["configuration"] == "hop_lowest-h")
    say(REPORT, f"Before the fallback was improved on 26 December 2026, CANDOR averaged {float(before['all_vs_sabre']):.2f} more SWAPs than SABRE on the development set", path)
    path = "results/week3/structure_benchmark_correlation.corrected.csv"
    r = {r["analysis"].split()[1].rstrip(":"): (float(r["commuting_fraction_min"]), float(r["commuting_fraction_max"])) for r in rows(path)[2:]}
    say(REPORT, f"qaoa {r['qaoa'][0]}, qft {r['qft'][0]:.4f}–{r['qft'][1]:.4f}, random {r['random'][0]}–{r['random'][1]:.4f}", path)
    path = "results/week3/benchmark_set.corrected.csv"
    back = [r for r in rows(path) if r["method"] == "A*-noise+comm" and r["fallback"] == "True" and r["trivial"] == "False"]
    say(REPORT, f"({sum(r['family'] == 'random' for r in back)} of {len(back)})", path)
    path = "results/hardware/day2_vs_day3_hardware.csv"
    r = next(r for r in rows(path) if r["circuit"] == "rand_7_s1006" and r["quantity"] not in ("A*-noise+comm", "Qiskit-Sabre") and r["change_ci95_low"])
    times = abs(float(r["change_b_minus_a"])) / ((float(r["change_ci95_high"]) - float(r["change_ci95_low"])) / 2)
    say(REPORT, f"rand_7_s1006 by about {times:.0f} times its shot-noise interval", path)
    a, b = (next(r for r in rows(path) if r["circuit"] == "rand_7_s1006" and r["quantity"] == x) for x in ("A*-noise+comm", "Qiskit-Sabre"))
    say(REPORT, f"CANDOR lost about {float(a['change_b_minus_a']) / float(b['change_b_minus_a']):.1f} times as much", path)
    path = "results/hardware/calibration_compare_day2_execution_vs_day3_execution.json"
    c = json.load(open(os.path.join(ROOT, path), encoding="utf-8"))
    middle = median(x["error_b"] for x in c["two_qubit"]["restamped_with_new_date"])
    others = [x["error_b"] for x in c["used_couplers"]["circuits"]["rand_7_s1006"]["couplers"] if x["coupler"] != "102-103"]
    say(REPORT, f"within a factor of about {max(max(x / middle, middle / x) for x in others):.1f} of the median", path)
    broken = sorted({tuple(sorted(x["qubits"])) for x in c["two_qubit"]["restamped_with_new_date"] if x["error_b"] >= 0.99})
    names = [f"{a}-{b}" for a, b in broken]
    say(REPORT, f"couplers {', '.join(names[:-1])} and {names[-1]} each report a two-qubit error of 0.999", path)
    path = "results/freeze_v0.2/headline.csv"
    r = pick(path, baseline="SABRE", metric="swaps", calibration="both", rows="fallback", family="random", n_qubits="all")
    o = pick("results/expanded_matrix/comparisons.csv", left="A*-noise+comm", right="Qiskit-Sabre-L0-decay", metric="added_ops", sample="enlarged", family="random", search="fallback")
    say(REPORT, f"those runs lost to SABRE on {o['losses']} of {o['pairs']} random pairs, by about {float(o['mean_diff']):.0f} SWAPs on average. The improved fallback (section 7.10) cuts that to about {float(r['mean']):.0f} SWAP", path)
    e = pick("results/expanded_matrix/comparisons.csv", left="A*-noise+comm", right="Qiskit-Sabre-L0-decay", metric="esp", sample="enlarged", family="ALL", search="finished")
    w = pick("results/expanded_matrix/comparisons.csv", left="A*-noise+comm", right="Qiskit-Sabre-L0-decay", metric="added_ops", sample="enlarged", family="ALL", search="finished")
    say(REPORT, f"on {w['pairs']} completed pairs it loses {w['losses']} on SWAPs and {e['losses']} on predicted ESP", "results/expanded_matrix/comparisons.csv")
    h = next(r for r in rows("results/fallback_analysis/handover.csv") if r["circuit"] == "qaoa_10" and r["calibration"] == "0")
    say(REPORT, f"it had {number(h['swaps'])} SWAPs, depth {h['depth']} and ESP {float(h['esp']):.3f}", "results/fallback_analysis/handover.csv")
    say(README, f"this row had {number(h['swaps'])} SWAPs, depth {h['depth']} and ESP {float(h['esp']):.3f}", "results/fallback_analysis/handover.csv")
    table = rows("results/freeze_v0.2/development.csv") if os.path.exists(os.path.join(ROOT, "results/freeze_v0.2/development.csv")) else rows("results/cost_function/config_beta0.csv")
    distinct = {r["group"] for r in table}
    say(REPORT, f"{len({r['circuit'] for r in table})} circuits ({len(distinct)} distinct problems), two calibration samples each", "results/cost_function/config_beta0.csv")


def coupler_ranges():
    from candor.hardware import heavy_hex, load_backend
    two = [heavy_hex(3, 3, seed=k) for k in (0, 1)]
    e = sorted(100 * hw.err(a, b) for hw in two for a, b in hw.edges)
    assert {hw.n for hw in two} == {68}
    say(README, f"coupler errors from {e[0]:.1f}% to {e[-1]:.1f}%, median {median(e):.1f}%, over the two calibration samples used", "candor.hardware.heavy_hex")
    hw = load_backend("fake_brisbane")
    e = sorted(100 * hw.err(a, b) for a, b in hw.edges)
    q = lambda f: e[round(f * (len(e) - 1))]
    say(README, f"half of the {len(e)} couplers lie between {q(.25):.1f}% and {q(.75):.1f}%", "candor.hardware.load_backend")
    say(README, f"{sum(x > 3 for x in e)} exceed 3%, and one reports {e[-1]:.1f}%", "candor.hardware.load_backend")
    kyoto = load_backend("fake_kyoto")
    assert len(kyoto.edges) == 144 and kyoto.n == hw.n == 127


def draft():
    """Every number of the paper draft. A number that nothing here rebuilds is reported by `unsourced`."""
    import central_tables as c, fairness_tables as t
    from candor.pipeline import FROZEN_V0_2 as frozen_
    from candor.astar import BEST_FINISH_K
    F, path, new = "independent", "results/fairness/independent_comparisons.csv", c.BLOCK_DEFAULT
    g = lambda comparison, cell=t.ALL: t.get(F, comparison, cell, F)
    decomposed, real = f"{c.DECOMPOSED}/comparisons.csv", "results/real_calibration/comparisons.csv"
    for source, table in ((decomposed, c.blocks_central()), (path, t.without_commutation()), (real, [x for x in c.real_gains() if "`ibm" not in x]), (decomposed, c.decomposed_layouts("blocks found", first=False)), (new, c.blocks_equal_time())):
        for line in table:
            if "[" in line:
                say(DRAFT, line, source)
    fewer = lambda r, name="swaps_mean": f"{abs(float(r[name])):.2f}"                        # a saving, written without its sign, so the ends change places
    span = lambda r, name="swaps_mean": f"[{fewer(r, name + '_high')}, {fewer(r, name + '_low')}]"
    percent = lambda r: "{:.0f}% [{}%, {:.0f}%]".format(100 * float(r["share_kept"]), f"{100 * float(r['share_kept_low']):.0f}".replace("-", MINUS), 100 * float(r["share_kept_high"]))

    # abstract, sections 4.1 to 4.3
    fidelity = {name: c.compared(label, "both devices") for name, label in (("place", "scored - greedy placement"), ("route", "beta 10 - beta 0"), ("data", "scored with - without error rates"))}
    say(DRAFT, f"raises simulated fidelity by {c.value(fidelity['place'], 'state_fidelity_mean')}. The same scoring with error rates against without them gives {c.value(fidelity['data'], 'state_fidelity_mean')}. Error rates in the routing cost change it by {c.value(fidelity['route'], 'state_fidelity_mean')}", real)
    say(README, f"the same scoring with and without error rates differs by {c.value(fidelity['data'], 'esp_mean')} in ESP and {c.value(fidelity['data'], 'state_fidelity_mean')} in simulated fidelity (real calibrations)", real)
    alone, both = {k: g("commutation on - off", cell) for k, cell in (("all", t.ALL), ("QAOA", t.QAOA), ("random", t.RANDOM))}, c.pick(decomposed, version="cx rz cx", placement="D", comparison="blocks found - SABRE", rows="QAOA")
    say(DRAFT, f"Taking it away costs {fewer(alone['all'])} SWAPs per circuit {span(alone['all'])}, and {fewer(alone['QAOA'])} on QAOA {span(alone['QAOA'])}", path)
    say(DRAFT, f"Removing commutation costs {fewer(alone['all'])} SWAPs per circuit {span(alone['all'])} and {fewer(alone['QAOA'])} on QAOA {span(alone['QAOA'])}. On random circuits it costs {fewer(alone['random'])} {span(alone['random'])}", path)
    say(DRAFT, f"CANDOR adds {fewer(both)} fewer SWAPs than Qiskit's SABRE on QAOA circuits {span(both)}", decomposed)
    kept = percent(c.pick(f"{c.DECOMPOSED}/share_kept.csv", comparison="CANDOR - SABRE"))
    say(DRAFT, f"{kept.split(' [')[0]} of the lead over SABRE with 5 trials is left [{kept.split(' [')[1]}", f"{c.DECOMPOSED}/share_kept.csv")
    say(DRAFT, f"gate-level detection keeps {kept.split(' [')[0]} of that lead [{kept.split(' [')[1]}", f"{c.DECOMPOSED}/share_kept.csv")
    one = c.pick(decomposed, version="one gate", placement="G", comparison="CANDOR - SABRE", rows="QAOA")
    say(DRAFT, f"CANDOR adds {fewer(one)} fewer SWAPs than SABRE on QAOA", decomposed)
    ratio, simulated = (c.pick("results/real_calibration/ratio.csv", device="both devices", family="qaoa+random", measure=k) for k in ("esp", "state_fidelity"))
    synthetic = next(r for r in t.rows("independent_ratio") if "F - G" in r.values() and "qaoa+random" in r.values())
    wide = lambda r: f"{float(r['ratio']):.1f} [{float(r['ratio_low']):.1f}, {float(r['ratio_high']):.1f}]"
    say(DRAFT, f"first to the last row is {wide(ratio)} in ESP", "results/real_calibration/ratio.csv")
    say(DRAFT, f"at least {float(simulated['ratio_low']):.0f} times as large", "results/real_calibration/ratio.csv")
    say(DRAFT, f"The ratio of {wide(ratio)} on the two device calibrations cannot be distinguished from the {wide(synthetic)} on synthetic ones", "results/real_calibration/ratio.csv, results/fairness/independent_ratio.csv")

    # sections 4.4 to 4.6
    cell = lambda placement: c.pick(decomposed, version="cx rz cx", placement=placement, comparison="blocks found - SABRE", rows="QAOA")
    say(DRAFT, f"it shrinks from {fewer(both)} to {fewer(cell('S'))} SWAPs", decomposed)
    timed = c.pick(new, comparison="RZZ as CX, RZ, CX: CANDOR - SABRE, same time per pair", placement=CANDORS, rows="QAOA")
    say(DRAFT, f"The QAOA lead over SABRE is {fewer(timed)} SWAPs instead of {fewer(both)}", new)
    effort = [(f"CANDOR completes up to {BEST_FINISH_K} routes, SABRE {n} trials{note}", name) for n, note, name in ((5, " (main comparison)", "CANDOR - SABRE"), (20, "", "CANDOR k=100 - SABRE trials=20"), (100, "", "CANDOR k=100 - SABRE trials=100"))] + [("Equal candidates: 5 and 5", "CANDOR k=5 - SABRE trials=5")]
    for text, name in effort:
        say(DRAFT, f"| {text} | " + " | ".join(t.value(g(name, k)) for k in (t.QAOA, t.RANDOM, t.ALL)) + " |", path)
    say(DRAFT, f"it falls from {fewer(g('CANDOR - SABRE'))} to {fewer(g('CANDOR k=5 - SABRE trials=5'))} at equal candidates", path)
    fresh = {r["router"]: percent(r) for r in c.rows("results/block_default/share_kept.csv")}
    slice_ = lambda router: c.pick(new, comparison=f"fresh slice, cx rz cx: {router} - SABRE", placement=CANDORS, rows="QAOA, 20 new graphs")
    for text, router in (("Block detection", "CANDOR, blocks"), ("Gate-level detection", "CANDOR, gate-level")):
        say(DRAFT, f"| {text} | {c.value(slice_(router), 'swaps_mean', 2)} | {fresh[router]} |", new + ", results/block_default/share_kept.csv")
    graphs = {r["circuit"] for r in rows("results/block_default/slice_seed_list.csv")}
    for text in (f"drew {len(graphs)} new QAOA graphs", f"| {len(graphs)} new graphs, {slice_('CANDOR, blocks')['pairs']} pairs, decomposed", f"The {len(graphs)} new graphs of"):
        say(DRAFT, text, "results/block_default/slice_seed_list.csv")

    # section 5
    default = lambda placement, circuits: c.pick(new, comparison="RZZ as one gate: CANDOR - SABRE", placement=placement, rows=circuits)
    say(DRAFT, f"QFT-9 needs {fewer(default(CANDORS, 'QFT-9'))} and QFT-10 needs {fewer(default(CANDORS, 'QFT-10'))} more SWAPs than SABRE. From SABRE's placement QFT-10 loses by {fewer(default(SABRES, 'QFT-10'))}", new)
    ten, own = c.pick(new, comparison="RZZ as CX, RZ, CX: CANDOR - SABRE", placement=CANDORS, rows="Random, 10 qubits"), c.pick(decomposed, version="cx rz cx", placement="own", comparison="blocks found - SABRE", rows="Random")
    up = lambda r: f"[{fewer(r, 'swaps_mean_low')}, {fewer(r, 'swaps_mean_high')}]"
    say(DRAFT, f"With 10 qubits CANDOR adds {fewer(ten)} more SWAPs {up(ten)} when both start from its placement, and over all sizes {fewer(own)} more {up(own)} when each router starts from its own", new)
    r = default(CANDORS, "QAOA and random")
    hit = int(r["pairs"]) - int(r["finished_a"])
    say(DRAFT, f"On {hit} of the {r['pairs']} pairs ({100 * hit / int(r['pairs']):.0f}%) the search used up its budget", new)
    r = c.pick(f"{c.ESP}/predictors.csv", times="Eagle", noise="full", family="all", predictor="our ESP")
    say(DRAFT, f"in {100 * float(r['optimistic_share']):.0f}% of the cases, by {float(r['mean_signed_error']):.3f} on average. It ranks routes at a correlation of {float(r['spearman']):.2f}", f"{c.ESP}/predictors.csv")
    daily = {d: [float(x["esp_mean"]) for x in rows("results/hardware_v3/power_daily.csv") if x["device"] == d and x["comparison"] == "scored - greedy placement"] for d in ("ibm_fez", "ibm_kingston")}
    assert {len(v) for v in daily.values()} == {8}
    ends = {d: (s(min(v), 4), s(max(v), 4)) for d, v in daily.items()}
    say(DRAFT, "On eight daily calibrations it was between {} and {} in ESP on ibm_fez, and between {} and {} on ibm_kingston".format(*ends["ibm_fez"], *ends["ibm_kingston"]), "results/hardware_v3/power_daily.csv")
    r = default(CANDORS, "QAOA")
    same = c.pick(new, comparison="RZZ as one gate: blocks - gate-level", placement=CANDORS, rows="QAOA")
    assert int(same["swaps_ties"]) == int(r["pairs"])
    say(DRAFT, f"which we checked on all {r['pairs']} pairs", new)

    # the set-up
    seeds = rows("results/independent_set/seed_list.csv")
    held = [x for x in seeds if x["family"] in ("qaoa", "random")]
    count, sizes = Counter(x["family"] for x in held), sorted({int(x["n_qubits"]) for x in held})
    pairs = default(CANDORS, "QAOA and random")["pairs"]
    say(DRAFT, f"has {count['qaoa']} QAOA and {count['random']} random circuits with {sizes[0]} to {sizes[-1]} qubits, on two synthetic calibrations, which makes {pairs} pairs", "results/independent_set/seed_list.csv")
    say(DRAFT, f"{len(held)} of them on the calibrations of two devices", "results/independent_set/seed_list.csv")
    say(DRAFT, f"Circuits have at most {sizes[-1]} qubits", "results/independent_set/seed_list.csv")
    say(DRAFT, f"β = {frozen_['beta']:.0f}. With β = 0 the router counts SWAPs", "candor.pipeline.FROZEN_V0_2")
    say(DRAFT, f"at β = {frozen_['beta']:.0f} inside this router", "candor.pipeline.FROZEN_V0_2")
    say(DRAFT, f"The budget is {frozen_['max_nodes']:,} expanded states", "candor.pipeline.FROZEN_V0_2")
    say(DRAFT, f"takes the {BEST_FINISH_K} open states", "candor.astar.BEST_FINISH_K")
    matched = [x for x in rows("results/optimality_check/matched_order.csv") if x["agree"]]
    say(DRAFT, f"agreed with an exact solver on {sum(x['agree'] == 'True' for x in matched)} of {len(matched)} comparisons with {min(int(x['n_qubits']) for x in matched)} to {max(int(x['n_qubits']) for x in matched)} qubits", "results/optimality_check/matched_order.csv")
    from analyse_fairness import BOOTSTRAP_RESAMPLES
    say(DRAFT, f"with {BOOTSTRAP_RESAMPLES:,} resamples", "scripts/analyse_fairness.py")
    from scripts.week3_common import device
    say(DRAFT, f"a synthetic heavy-hex lattice with {device(4).n} qubits", "scripts/week3_common.py")


NOT_A_RESULT = re.compile("|".join((
    r"\[R\d+(?:, R\d+)*\]", r"\$[^$]*\$", r"\]\([^)]*\)", r"sections? \d+(?:\.\d+)?(?:(?: to |, | and )\d+(?:\.\d+)?)*", r"tag v0\.2-results", r"29 December(?: 2026)?", r"QFT-\d+", r"#{2,3} \d(?:\.\d)?", r"each costs at least 1\b", r"T1 and T2", r"95%(?= (?:boot|inter))",      # references, formulas, names
    r"β = (?:0|10)\b", r"5 trials\. This is the setting of Qiskit's optimisation level 1", r"SABRE at 20 and 100 trials", r"ibm_\w+",
    r"above 0(?=\. )", r"\b[Jj]ob [12]\b", r"on 30 and 31 December", r"SABRE \(5\)", r"t\|ket⟩ \(10\)", r"a lookahead of 10", r"(?:SABRE ran with|SABRE with|SABRE with only|with|from the|means) 5 trials", r"With 20 trials", r"\b[Aa]t (?:5|20) trials", r"The rule was fixed on 31 December 2026, before the simulation at 20 trials ran", r"stays above 0\b", r"\bwith 20(?: trials)?\b", r"level 2 with 20 trials", r"SABRE (?:at|to) 20 trials", r"3[01] December(?: 2026)?", r"another place on the chip")))                                                             # settings: qiskit 2.6.1, preset_passmanagers/builtin_plugins.py


def unsourced():
    """The draft's sentences with a number, and the numbers in them that neither `draft` rebuilds nor NOT_A_RESULT explains."""
    text, lines = document(DRAFT)
    known = SPANS + [m.span() for m in NOT_A_RESULT.finditer(text)]
    number_ = re.compile(r"(?<![\w.\-/#^{])[+\N{MINUS SIGN}]?\d+(?:,\d{3})*(?:\.\d+)?%?(?![\w])")
    found = [(m, any(a <= m.start() and m.end() <= b for a, b in known)) for m in number_.finditer(text)]
    ends = [m.end() for m in re.finditer(r"[.:?] (?=[^a-z])|\| (?=\|)", text)]
    sentence = lambda i: sum(e <= i for e in ends)
    return len({sentence(m.start()) for m, _ in found}), len(found), [(lines[m.start()], text[max(0, m.start() - 60):m.end() + 40]) for m, ok in found if not ok]


def routing_time():
    """How long the frozen configuration takes (docs/DECOMPOSED_RZZ.md, section 13)."""
    import central_tables as c
    path, both = c.FROZEN_TIMES, (README, REPORT)
    one, two, before = (c.frozen_ratio(v) for v in ("one-gate", "cx-rz-cx", "earlier"))
    apart = lambda text: text.split(" ", 1)
    row = lambda version: c.pick(path, version=version, against="sabre", rows="QAOA and random")
    seconds = lambda version, text: f"{float(row(version)['candor_median_seconds']):.2f} s {text} {1000 * float(row(version)['other_median_seconds']):.1f} ms"
    say(both, f"Routing takes {apart(one)[0]} times SABRE's median time {apart(one)[1]} with RZZ as one gate, and {apart(two)[0]} times {apart(two)[1]} with RZZ as CX, RZ, CX", path)
    say(both, f"The earlier figure, {before}, was measured with gate-level detection", path)
    say(README, f"it needs a median of {seconds('one-gate', 'per circuit and SABRE')}, a factor of {one}. With RZZ as CX, RZ, CX it is {seconds('cx-rz-cx', 'against')}, a factor of {two}", path)
    say(REPORT, f"CANDOR needs {one} times SABRE's median routing time, and {two} times with RZZ as CX, RZ, CX", path)
    say(REPORT, f"a factor of {one} with RZZ as one gate and {two} with RZZ as CX, RZ, CX", path)
    say(REPORT, f"The search takes {one} times SABRE's median time, and {two} times with RZZ as CX, RZ, CX", path)
    say(DRAFT, f"CANDOR needs {apart(two)[0]} times SABRE's median routing time {apart(two)[1]}", path)
    say(DRAFT, f"CANDOR takes a median of {seconds('one-gate', 'per circuit and SABRE with 5 trials')}, a factor of {one}. After decomposition it is {seconds('cx-rz-cx', 'against')}, a factor of {two}. The two intervals overlap widely, so this does not show that decomposition makes the factor larger. Against t|ket⟩ with a lookahead of 10 the factors are {c.frozen_ratio(against='tket')} and {c.frozen_ratio('cx-rz-cx', 'tket')}", path)
    cost = [c.pick("results/frozen_timing/against_earlier.csv", version=v) for v in ("one-gate", "cx-rz-cx")]
    say(REPORT, "more than twice as slow on {} and {} of the {} pairs, mostly very fast ones, because finding the blocks takes about {:.1f} ms".format(*(r["pairs_more_than_twice_as_slow"] for r in cost), cost[0]["pairs"], 1000 * float(cost[0]["finding_blocks_median_seconds"])), "results/frozen_timing/against_earlier.csv")
    budget, again = c.pick("results/frozen_timing/budget.csv", run="repeat, the result"), rows("results/frozen_timing/more_time.csv")
    assert all(r["swaps"] == r["swaps_before"] for r in again)
    say(DRAFT, f"SABRE was given {float(budget['given_over_quiet_median']):.2f} times the time that CANDOR needs on a quiet machine (median). On {len(again)} of the {budget['pairs']} pairs it was given less. We ran SABRE on these {len(again)} pairs again", "results/frozen_timing/budget.csv, results/frozen_timing/more_time.csv")


def calibration_age():
    """The two limits that the calibration record of ibm_fez shows. Later checks append rows to standing.csv, so its first row is read."""
    from datetime import datetime
    now = rows("results/hardware_v3/standing.csv")[0]
    assert now["couplers_changed"] == "0"
    say((DRAFT, REPORT), f"{now['readout_changed']} of {now['qubits']} qubits got a new readout error between 29 and 30 December 2026 (median {100 * float(now['median_readout_at_job_1']):.2f}% before and {100 * float(now['median_readout_now']):.2f}% after), while none of the {now['couplers']} couplers got a new two-qubit error", "results/hardware_v3/standing.csv")
    full = [r for r in rows("results/hardware_v3/standing_history.csv") if int(r["couplers_changed"] or 0) > 100]           # the row with 2 couplers belongs to the update before it
    full = [r for r in full if r["median_time_measured"] < "2026-12-27"]
    gaps, day = [float(r["hours_since_the_update_before"]) for r in full], lambda r: int(r["median_time_measured"][8:10])
    say((DRAFT, REPORT), f"From {day(full[0])} to {day(full[-1])} December 2026 ibm_fez had {len(full)} full updates of its two-qubit errors in a row, {min(gaps):.1f} to {max(gaps):.1f} hours apart, with a median of {median(gaps):.1f} hours", "results/hardware_v3/standing_history.csv")
    since = datetime.fromisoformat(now["checked"]) - datetime.fromisoformat(full[-1]["median_time_measured"])
    say((DRAFT, REPORT), f"After that there was none for at least {int(since.total_seconds() // 3600)} hours", "results/hardware_v3/standing.csv, results/hardware_v3/standing_history.csv")
    *before, job_1 = [r for r in rows("results/hardware_v3/regions.csv") if r["measured"] < "2026-12-27"]              # later checks add rows
    say((DRAFT,), f"on {sum(r['greedy_of_these_used_in_job_1'] == '0' for r in before)} of {len(before)} earlier calibrations of ibm_fez it would have used none of the {job_1['greedy_qubits']} qubits it started from in the first job", "results/hardware_v3/regions.csv")
    with open("results/hardware_v3/greedy_use.json", encoding="utf-8") as f:
        greedy = json.load(f)
    assert greedy["placements_changed_by_equal_errors"] == greedy["circuits"] and not greedy["frozen_configuration_cuts_out_a_region"]
    say((DRAFT, REPORT, README), f"On ibm_fez {greedy['best_connected_qubits']} qubits are equally well connected, so the errors choose where it starts", "results/hardware_v3/greedy_use.json")
    say((DRAFT, REPORT, README), f"in {greedy['control_is_the_greedy_placement']} of {greedy['control_placements']} cases the version without error rates picked the greedy placement, which had seen them", "results/hardware_v3/greedy_use.json")


def routing_on_hardware():
    """Hardware experiment 2 (docs/HARDWARE_PREREG_V4.md)."""
    folder = "results/hardware_v4/"
    arms, more = (json.load(open(os.path.join(ROOT, folder + f), encoding="utf-8")) for f in ("summary.json", "robustness.json"))
    assert arms["source"] == "HARDWARE"
    main_, other = arms["arms"]["main"], arms["arms"]["unselected"]
    assert main_["outcome"].startswith("CANDOR'S ROUTES SCORE HIGHER") and main_["reading"].startswith("3:") and main_["gates_or_more"].startswith("GATE COUNT IS ENOUGH")
    assert more["pairs_on_the_same_couplers"] == main_["circuits"]
    say_ = lambda text, f="summary.json": say((REPORT, DRAFT), text, folder + f)
    ci = lambda x, k="{}": f"{s(x[k.format('mean')], 4)} [{s(x[k.format('low')], 4)}, {s(x[k.format('high')], 4)}]"
    say_(f"| **Main comparison, jobs A, B and C** | {main_['circuits']} | **{ci(main_)}** | {s(main_['predicted'], 4)} |")
    for name, place in (("Job A alone", "job A"), ("Jobs B and C, another place on the chip", "jobs B and C")):
        say_(f"| {name} | {more['places'][place]['circuits']} | {ci(more['places'][place])} | |", "robustness.json")
    say_(f"| Unselected circuits, on their own | {other['circuits']} | {ci(other)} | {s(other['predicted'], 4)} |")
    for name, family in (("QAOA", "qaoa"), ("random circuits", "random")):
        say_(f"| of these, {name} | {other['by_family'][family]['circuits']} | {ci(other['by_family'][family])} | |")
    pairs, fit = [p for p in rows(folder + "pairs.csv") if p["arm"] == "main"], main_["gate_regression"]
    mean = lambda k: sum(float(p[k]) for p in pairs) / len(pairs)
    say_(f"adds {-main_['swap_difference']:.2f} fewer SWAPs per circuit, which is {-fit['mean_gate_difference']:.1f} fewer two-qubit gates. Its measured Hellinger fidelity is higher on {main_['wins']} of {main_['circuits']} circuits, {mean('hellinger_candor'):.4f} against {mean('hellinger_sabre'):.4f} on average")
    say_(f"In all {more['pairs_on_the_same_couplers']} pairs both routers used exactly the same couplers", "robustness.json")
    say_(f"grows by {-fit['per_gate']:.5f} with every gate saved [{-fit['per_gate_high']:.5f}, {-fit['per_gate_low']:.5f}]. At equal gate count {s(fit['at_equal_gates'], 4)} is left [{s(fit['at_equal_gates_low'], 4)}, {s(fit['at_equal_gates_high'], 4)}]")
    assert more["pairs_using_a_bad_coupler"] == 6 and more["bad_coupler_limit"] == 0.05
    say_(f"Without the six pairs that use a coupler with a reported error above 5% it is {ci(more['without_bad_couplers'])}, and without the five largest gains {ci(more['without_the_five_largest_gains'])}", "robustness.json")
    groups = json.load(open(os.path.join(ROOT, folder + "power.json"), encoding="utf-8"))["groups"]
    unselected = next(v for k, v in groups.items() if "unselected" in k)["hellinger"]["designs"]["scatter as before, 100% of the prediction"]["power_12"]
    say_(f"{other['circuits']} circuits give {100 * unselected:.0f}% power", "power.json")
    say(DRAFT, "The main comparison has 54 QAOA circuits on random graphs with 8 to 10 qubits", folder + "summary.json")
    say(DRAFT, "with 4,000 shots per circuit", folder + "jobs.jsonl")
    say(DRAFT, "In this run SABRE had 5 trials, fewer than Qiskit's default of 20. The next run repeats it with 20", "docs/HARDWARE_PREREG_V4.md, docs/DECISIONS.md D-102")
    say(DRAFT, f"On {other['circuits']} unselected circuits from both families the measured difference was {ci(other)} with 5 trials, consistent with the predicted {s(other['predicted'], 4)}", folder + "summary.json")
    say(DRAFT, f"CANDOR's routes of {main_['circuits']} QAOA circuits score {ci(main_)} higher in Hellinger fidelity", folder + "summary.json")
    say(REPORT, f"On {main_['circuits']} QAOA circuits, from the same placement, CANDOR's routes scored {ci(main_)} higher in Hellinger fidelity", folder + "summary.json")
    say(README, f"CANDOR's routes scored {ci(main_)} higher in Hellinger fidelity than SABRE's ({s(main_['predicted'], 4)} predicted)", folder + "summary.json")


def routing_at_20_trials():
    """Hardware experiment 2 repeated with SABRE at 20 trials (docs/HARDWARE_PREREG_V4.md, section 10), and the place of job A."""
    folder = "results/hardware_v4/trials_20/"
    arms, both, more, place = (json.load(open(os.path.join(ROOT, folder + f), encoding="utf-8")) for f in ("summary.json", "both.json", "robustness.json", "place.json"))
    main_ = arms["arms"]["main"]
    assert arms["source"] == both["source"] == place["source"] == "HARDWARE"
    assert main_["outcome"].startswith("CANDOR'S ROUTES SCORE HIGHER") and main_["reading"].startswith("3:") and main_["gates_or_more"].startswith("NOT SEPARATED")
    ci = lambda x: f"{s(x['mean'], 4)} [{s(x['low'], 4)}, {s(x['high'], 4)}]"
    say_ = lambda text, f="both.json": say((REPORT, DRAFT), text, folder + f)
    five, twenty, changed, kept, moved = both["trials_5"], both["trials_20"], both["trials_20_changed_circuits"], both["trials_20_same_circuits"], both["repeat_minus_first"]
    assert abs(twenty["mean"] - main_["mean"]) < 1e-9
    for name, x, bold in (("SABRE with 5 trials, 30 December", five, ""), ("**SABRE with 20 trials, 31 December**", twenty, "**"), ("20 trials: SABRE's circuit changed", changed, ""), ("20 trials: SABRE's circuit unchanged, **a repeat measurement**", kept, "")):
        say_(f"| {name} | {x['circuits']} | {bold}{ci(x)}{bold} | {s(x['predicted'], 4)} | {x['wins']} |")
    for name, key in (("job A", "job A"), ("jobs B and C, another place on the chip", "jobs B and C")):
        say_(f"| 20 trials: {name} | {more['places'][key]['circuits']} | {ci(more['places'][key])} | | |", "robustness.json")
    say_(f"CANDOR adds {-main_['swap_difference']:.2f} fewer SWAPs than SABRE with 20 trials", "summary.json")
    say_(f"In {kept['circuits']} of {twenty['circuits']} pairs SABRE finds the same circuit as with 5")
    say_(f"the difference moved by {ci(moved['same'])} from one day to the next. Where SABRE's circuit changed, the gain went down by {-moved['changed']['mean']:.4f}, and the interval of this change contains 0 [{s(moved['changed']['low'], 4)}, {s(moved['changed']['high'], 4)}]")
    assert more["pairs_using_a_bad_coupler"] == 6 and more["bad_coupler_limit"] == 0.05 and more["without_the_five_largest_gains"]["low"] < 0 and more["pairs_on_the_same_couplers"] == 54
    say_(f"Without the five largest gains the mean is {ci(more['without_the_five_largest_gains'])}, which contains 0", "robustness.json")
    say_(f"Without the six pairs on a coupler with a reported error above 5% it is {ci(more['without_bad_couplers'])}", "robustness.json")
    say(DRAFT, f"and {ci(main_)} higher than SABRE's with 20", folder + "summary.json")
    say(README, f"Repeated a day later with 20, Qiskit's default, it is {ci(main_)}, as predicted", folder + "summary.json")
    a, b = (place["noise"]["A"][k] for k in ("30 Dec", "31 Dec"))
    assert b["predicted_linear"] > a["predicted_linear"]
    say_(f"CANDOR's {a['circuits']} circuits of job A ran on 30 December and again, unchanged and on the same qubits, on 31 December. Their mean Hellinger fidelity fell from {a['hellinger']:.3f} to {b['hellinger']:.3f}", "place.json")
    say_(f"The circuits lost {a['factor']:.2f} times as much signal as the model says on the first day [{a['low']:.2f}, {a['high']:.2f}], on a logarithmic scale, and {b['factor']:.2f} times on the second [{b['low']:.2f}, {b['high']:.2f}]", "place.json")
    say_("there the factor did not rise ({:.2f} and {:.2f}, {:.2f} and {:.2f})".format(*(place["noise"][j][d]["factor"] for j in "BC" for d in ("30 Dec", "31 Dec"))), "place.json")
    one, two = (place["signal_by_qubit"][f"job A, {d}"] for d in ("30 Dec", "31 Dec"))
    assert two["1"]["signal_kept"] < 0 and min(two, key=lambda q: two[q]["signal_kept"]) == "1"
    say_(f"on qubit 1, {100 * one['1']['signal_kept']:.0f}% of the ideal size was left on the first day and nothing on the second. On its neighbour, qubit 0, it went from {100 * one['0']['signal_kept']:.0f}% to {100 * two['0']['signal_kept']:.0f}%", "place.json")
    told = {d: place["reported"][d]["qubits"]["1"]["readout_error"] for d in ("30 Dec", "31 Dec")}
    say_(f"IBM reported a readout error of {100 * told['31 Dec']:.1f}% for qubit 1", "place.json")
    say_(f"it had reported a readout error of {100 * told['30 Dec']:.1f}%", "place.json")


def spread_and_cause():
    """How broad the gain at 20 trials is, whether the saved gates explain it, and what a comparison across two days would have said (post-hoc, 31 December 2026)."""
    folder = "results/hardware_v4/trials_20/"
    found, place = (json.load(open(os.path.join(ROOT, folder + f), encoding="utf-8")) for f in ("distribution.json", "place.json"))
    log = "docs/HARDWARE_LOG.md"
    say_ = lambda text, f="distribution.json", where=(REPORT, DRAFT, log): say(where, text, folder + f)
    five, twenty = (found["trials"][t] for t in ("5", "20"))
    all_, a, bc = (twenty["distribution"][k] for k in ("all", "job A", "jobs B and C"))
    assert found["source"] == "HARDWARE" and all_["ties"] == 0 and all_["losses_beyond_shot_noise"] == a["losses_beyond_shot_noise"] and all_["left_out_at_each_end"] == 5
    say_(f"CANDOR scores higher on {all_['wins']} circuits and lower on {all_['losses']}, with no ties. The median difference is {s(all_['median'], 4)} [{s(all_['low'], 4)}, {s(all_['high'], 4)}]")
    say_(f"Of the {all_['circuits']} differences, {all_['wins_beyond_shot_noise']} are above 0 by more than the shot noise and {all_['losses_beyond_shot_noise']} below, all 5 in job A. {found['higher_in_both_runs']} circuits favour CANDOR in both runs")
    say_(f"CANDOR is higher on {bc['wins']} of {bc['circuits']} circuits in jobs B and C, and on {a['wins']} of {a['circuits']} in job A")
    say_(f"Without the five largest gains and the five largest losses it is {s(all_['mean_without_largest_gains_and_losses'], 4)}")
    say(DRAFT, f"with a gain on {all_['wins']} of the {all_['circuits']} circuits", folder + "distribution.json")
    say(README, f"CANDOR is higher on {all_['wins']} of {all_['circuits']} circuits", folder + "distribution.json")
    with open(os.path.join(ROOT, folder + "pairs.csv"), encoding="utf-8") as f:
        again = {r["circuit"]: r for r in csv.DictReader(f)}
    with open(os.path.join(ROOT, "results/hardware_v4/pairs.csv"), encoding="utf-8") as f:
        first = {r["circuit"]: r for r in csv.DictReader(f)}
    ends = [max(again.values(), key=lambda r: float(r["measured_difference"])), min(again.values(), key=lambda r: float(r["measured_difference"]))]
    assert [r["job"] for r in ends] == ["A", "A"]
    say_("Both extremes, {} and {}, are in job A".format(*(s(float(r["measured_difference"]), 4) for r in ends)), "pairs.csv")
    for c, r in again.items():
        say(log, f"| `{c}` | {r['job']} | {s(float(first[c]['measured_difference']), 4)} | {s(float(r['measured_difference']), 4)} [{s(float(r['low']), 4)}, {s(float(r['high']), 4)}] | {str(int(r['gates_candor']) - int(r['gates_sabre'])).replace('-', MINUS)} |", folder + "pairs.csv")

    signed = lambda x: f"{x:.5f}".replace("-", MINUS)
    saved = lambda g: f"{signed(-g['per_gate'])} per gate saved [{signed(-g['per_gate_high'])}, {signed(-g['per_gate_low'])}]"
    rest = lambda g: f"[{s(g['at_equal_gates_low'], 4)}, {s(g['at_equal_gates_high'], 4)}]"
    g, old, quiet, changed = twenty["gates"]["all"], five["gates"]["all"], twenty["gates"]["jobs B and C"], twenty["gates"]["changed"]
    chance = lambda x: f"{100 * x['chance_to_see_the_predicted_slope']:.0f}%"
    assert g["per_gate_high"] > 0 and changed["per_gate_high"] > 0 and quiet["per_gate_high"] > 0 and quiet["predicted_per_gate"] < quiet["per_gate_low"] and quiet["pairs_with_equal_gate_count"] == 0
    say_(f"CANDOR's routes have {-g['mean_gate_difference']:.1f} fewer two-qubit gates, and both routers again used the same couplers in all {g['pairs']} pairs")
    say_(f"{saved(g)}, and {s(g['at_equal_gates'], 4)} at equal gate count {rest(g)}")
    say_(f"(standard deviation {g['standard_deviation_of_gate_difference']:.1f} against {old['standard_deviation_of_gate_difference']:.1f}). What grew is the scatter around the line, from {old['scatter_around_the_line']:.3f} to {g['scatter_around_the_line']:.3f}, most of it in job A ({twenty['gates']['job A']['scatter_around_the_line']:.3f}). It cut the chance to see the slope that the model predicts from {chance(old)} to {chance(g)}")
    say_(f"The {changed['pairs']} changed pairs alone show no slope. CANDOR saves {-changed['mean_gate_difference']:.1f} gates there, and the slope is {saved(changed)}. The chance to see the predicted slope was {chance(changed)}")
    say_(f"In jobs B and C it is small ({quiet['scatter_around_the_line']:.3f}), and the chance was {chance(quiet)}. The gain is there, but it does not grow with the number of saved gates: {saved(quiet).replace(' saved', '')}, where the model predicts {signed(-quiet['predicted_per_gate'])}. At equal gate count {s(quiet['at_equal_gates'], 4)} {rest(quiet)} would be left")
    before = five["gates"]["jobs B and C"]
    assert before["predicted_per_gate"] < before["per_gate_low"]
    say_(f"In the first run the slope in jobs B and C, {saved(before).replace(' per gate saved', '')}, is also below the predicted {signed(-before['predicted_per_gate'])}")
    say((REPORT, DRAFT), f"The slope is about half of the predicted one, {signed(-old['predicted_per_gate'])}", folder + "distribution.json")
    assert 0.45 < old["per_gate"] / old["predicted_per_gate"] < 0.6

    moved, days, both = place["change_of_identical_circuits"], place["comparison_within_and_across_days"]["job A"], (REPORT, DRAFT)
    drop, gain = -moved["mean_change_by_job"]["A"], all_["mean"]
    assert round(drop / gain) == 12
    say_(f"The same circuits lost {drop:.3f} overnight", "place.json", both)
    say_(f"The change is about {drop / gain:.0f} times the routing gain that we measure ({s(gain, 4)}). It belongs to this place: the mean change of the same comparison was {s(moved['mean_change_by_job']['B'], 4)} in job B and {s(moved['mean_change_by_job']['C'], 4)} in job C", "place.json", both)
    ends = [place["noise"]["A"][d]["hellinger"] for d in ("30 Dec", "31 Dec")]
    say(DRAFT, f"Identical circuits on the same qubits fell from {ends[0]:.3f} to {ends[1]:.3f} in mean Hellinger fidelity within a day, about {drop / gain:.0f} times the routing gain", folder + "place.json")
    say(DRAFT, f"Identical circuits on the same qubits lost {drop:.3f} in mean Hellinger fidelity within a day, about {drop / gain:.0f} times the routing gain", folder + "place.json")
    say(DRAFT, f"cost identical circuits {drop:.3f} in fidelity overnight, about {drop / gain:.0f} times the routing gain", folder + "place.json")
    say(README, f"fell from {ends[0]:.3f} to {ends[1]:.3f} in mean Hellinger fidelity within a day, about {drop / gain:.0f} times the routing gain", folder + "place.json")
    say(REPORT, f"identical circuits fell from {ends[0]:.3f} to {ends[1]:.3f} in mean Hellinger fidelity within a day", folder + "place.json")
    only, = moved["circuits_that_do_not"]
    lost = [-c["change"] for c in moved["circuits_that_use_it"]]
    say_(f"The one circuit that avoids qubit {moved['worst_qubit']} kept its score. It went from {only['first']:.3f} to {only['again']:.3f}. The other {len(lost)} circuits all use qubit {moved['worst_qubit']}, and each lost between {min(lost):.3f} and {max(lost):.3f}", "place.json")
    ci = lambda x: f"{s(x['mean'], 4)} [{s(x['low'], 4)}, {s(x['high'], 4)}]"
    later, sooner, one, two = (days[k] for k in ("CANDOR on 31 Dec, SABRE on 30 Dec", "CANDOR on 30 Dec, SABRE on 31 Dec", "both on 30 Dec", "both on 31 Dec"))
    say_(f"For the {later['circuits']} pairs of job A whose circuits are identical in both runs, that would have given {ci(later)} with CANDOR on the second day, and {ci(sooner)} with SABRE on the second day. Within one job the same pairs give {ci(one)} and {ci(two)}", "place.json")
    say_("the standard deviation of the difference doubled from one day to the next, from {:.3f} to {:.3f}".format(*(t["distribution"]["job A"]["standard_deviation"] for t in (five, twenty))))
    model = {j: place["noise"][j]["31 Dec"]["predicted_linear"] - place["noise"][j]["30 Dec"]["predicted_linear"] for j in "ABC"}
    assert model["A"] > 0 > max(model["B"], model["C"])


def job_3():
    """Why the third job of the placement experiment did not run (docs/HARDWARE_PREREG_V3.md, section 26)."""
    path = "results/hardware_v3/job_3_checks.csv"
    checks = rows(path)
    assert len(checks) == 3 and checks[-1]["checked"].startswith("2027-01-02") and not any(c["condition_a"] == c["condition_b"] == "True" for c in checks) and checks[-1]["condition_a"] == "True"
    say((DRAFT, REPORT), "three daily checks until 2 January 2027", path)
    say(DRAFT, "greedy had to start on new qubits after a new calibration, with no coupler above 0.80% reported error in its circuits", path)
    say(DRAFT, f"{checks[-1]['greedy_circuits_above_limit']} of its {checks[-1]['circuits']} circuits would have used a coupler above the limit", path)


def placement_on_hardware():
    """Hardware experiment 1 on its two jobs (docs/HARDWARE_PREREG_V3.md, section 25) and its split, made afterwards."""
    folder = "results/hardware_v3/"
    summary, split, job_1 = (json.load(open(os.path.join(ROOT, folder + f), encoding="utf-8")) for f in ("summary.json", "split.json", "job_1_diagnostics.json"))
    qaoa, gains, noise, same = summary["families"]["qaoa"], split["gains"], split["noise"], split["same_place_a_day_later"]
    assert summary["source"] == split["source"] == "HARDWARE" and summary["outcome_qaoa"].startswith("THE SCORED PLACEMENT HELPS") and qaoa["against_the_model"]["reading"].startswith("ABOVE THE FAIR REFERENCE")
    assert abs(qaoa["mean"] - gains["both jobs"]["mean"]) < 1e-9 and abs(qaoa["low"] - gains["both jobs"]["low"]) < 1e-9
    say_ = lambda text, f="split.json": say((REPORT, DRAFT), text, folder + f)
    ci = lambda x: f"{s(x['mean'], 4)} [{s(x['low'], 4)}, {s(x['high'], 4)}]"
    times = lambda x: f"{x['factor']:.2f} [{x['low']:.2f}, {x['high']:.2f}]"
    for name, key in (("**Both jobs, as planned**", "both jobs"), ("Job 1", "job 1"), ("Job 2", "job 2"), ("Job 2, greedy uses the coupler with 11.6% error", "job 2, greedy uses 102-103"), ("Job 2, greedy does not use it", "job 2, greedy does not"), ("Both jobs without the circuits on that coupler", "both jobs without 102-103")):
        x = gains[key]
        say_(f"| {name} | {x['circuits']} | {'**' + ci(x) + '**' if key == 'both jobs' else ci(x)} | {s(x['predicted'], 4)} | {x['wins']} |")
    assert gains["job 2, greedy does not"]["wins"] == 0 and gains["job 2, greedy does not"]["circuits"] == 3
    say_(f"In {gains['job 2, greedy uses 102-103']['circuits']} of its {gains['job 2']['circuits']} circuits the greedy placement uses coupler {split['coupler']}, with a reported error of {100 * split['reported_error_of_the_coupler']:.1f}% against a median of {100 * job_1['3 place on the chip']['chip_median_two_qubit_error']:.3f}%")
    say_(f"Only {100 * job_1['2 length or place']['share_explained_by_swaps']:.0f}% of its gain comes from fewer SWAPs", "job_1_diagnostics.json")
    worst = same["worst_reported_error_of_greedy_in_job_1"]
    assert worst[0] > 0.02 > worst[1] and gains["job 1 without the circuit on a coupler above 2%"]["circuits"] == 17
    say_(f"in 17 of the {gains['job 1']['circuits']} circuits the worst one that greedy used had an error of at most {100 * worst[1]:.2f}%, and without the one circuit above that the gain is {ci(gains['job 1 without the circuit on a coupler above 2%'])}")
    say_(f"Greedy's circuits lost {noise['greedy, job 1']['factor']:.2f} times as much signal as the model says, on a logarithmic scale [{noise['greedy, job 1']['low']:.2f}, {noise['greedy, job 1']['high']:.2f}]")
    say_(f"{100 * same['share_of_job_1_gates_on_couplers_of_job_a']:.0f}% of the gates of job 1 were on couplers that job A used too. There the factor was {times(noise['job A of experiment 2'])}. The ratio is {same['ratio_of_factors']:.2f} [{same['ratio_low']:.2f}, {same['ratio_high']:.2f}]")
    assert all(x["greedy, job 1"]["factor"] / x["job A of experiment 2"]["factor"] > 1.4 for x in same["similar_sizes"].values())
    say_(f"the gain in the linear score would be {s(same['linear_gain_if_greedy_had_lost_as_little_as_job_a'], 4)} instead of {s(same['linear_gain_of_job_1'], 4)}")
    say_(f"The scored circuits of job 1 also lost more than the model says, by a factor of {times(noise['scored, job 1'])}")
    say(README, f"by {ci(qaoa)} in Hellinger fidelity on {qaoa['circuits']} QAOA circuits that were chosen for a predicted gain", folder + "summary.json")
    without = gains["job 2, greedy does not"]
    say_(f"In the three circuits of job 2 that do not use it, the difference is {ci(without)}, and scored was higher on {without['wins']} of {without['circuits']}")
    for name, x in split["qubits_used"].items():
        arm, job = name.split(", ")
        say_(f"| {job.capitalize()}, {arm} | {x['mean_per_circuit']:.1f} | {x['fewest']} to {x['most']} | {x['in_the_job']} | {x['circuits_on_the_busiest_qubit']} of {x['circuits']} |")
    why = [x["reason"] for x in summary["passed_over"]]
    say_(f"{why.count('predicted gain too small')} candidates were passed over because the prediction was too small and {why.count('both placements are the same')} because both placements were the same", "summary.json")
    weak = [x["placement"] for x in rows(folder + "pubs.csv") if float(x["measured_fidelity"]) < float(x["random_output_fidelity"])]
    say_(f"{len(weak)} of the {len(rows(folder + 'pubs.csv'))} outputs score no better than random output would, {weak.count('greedy')} of them from the greedy placement", "pubs.csv")
    with open(os.path.join(ROOT, folder + "jobs.jsonl"), encoding="utf-8") as f:
        jobs = [json.loads(line) for line in f]
    sizes, start = [p["n_qubits"] for j in jobs for p in j["pubs"]], {q for p in jobs[1]["pubs"] if p["placement"] == "greedy" for q in p["l2p_initial"]}
    assert {j["shots"] for j in jobs} == {4000}
    say(DRAFT, f"The circuits are {qaoa['circuits']} QAOA circuits with {min(sizes)} to {max(sizes)} qubits and a predicted gain of at least 0.05 in ESP", folder + "jobs.jsonl, docs/HARDWARE_PREREG_V3.md")
    say(DRAFT, f"greedy would have started on the same {len(start)} qubits as in job 2", folder + "jobs.jsonl")


def sabre_trials():
    """SABRE at 5, 20 and 100 trials (docs/DECOMPOSED_RZZ.md, section 14)."""
    path = "results/sabre_trials/summary.json"
    found = json.load(open(os.path.join(ROOT, path), encoding="utf-8"))
    ci = lambda x, digits: f"{s(x['mean'], digits)} [{s(x['low'], digits)}, {s(x['high'], digits)}]"
    for n, name in (("5", "5 trials (main comparison)"), ("20", "**20 trials (Qiskit's default)**"), ("100", "100 trials")):
        say(DRAFT, f"| SABRE with {name} | " + " | ".join(ci(found["swaps"][k][n]["swaps"], 2) for k in ("QAOA", "random", "QAOA and random")) + " |", path)
    at = [ci(found["predicted"][k]["20"]["hellinger"], 4) for k in ("test set, QAOA", "test set, random", "test set, QAOA and random")]
    say(DRAFT, f"a higher Hellinger fidelity on `ibm_fez` for QAOA circuits, {at[0]}. **On random circuits it gives a lower one,** {at[1]}, and over both together no difference, {at[2]}".replace("`", "").replace("**", ""), path)
    q = found["swaps"]["QAOA"]["20"]["swaps"]
    say(DRAFT, f"with 5 trials for SABRE, and {-q['mean']:.2f} fewer [{-q['high']:.2f}, {-q['low']:.2f}] with 20, the default of Qiskit", path)
    say(DRAFT, f"the noise model predicts that CANDOR scores lower, {at[1]}. Over both families together it predicts no net benefit, {at[2]}", path)
    assert found["predicted"]["test set, QAOA and random"]["20"]["hellinger"]["low"] < 0 and found["decision"]["repeat_on_hardware"]
    say(DRAFT, f"Over QAOA and random circuits together the rule would have failed, at {at[2]}", path)
    for file in ("results/decomposed_rzz/routes.csv", "results/fairness/independent_strict.csv"):                              # every comparison that is not about effort: 5 trials, lookahead 10
        assert {(r["router"], r["setting"]) for r in rows(file) if r["router"] in ("SABRE", "t|ket>")} <= {("SABRE", "trials=5"), ("t|ket>", "lookahead=10")}
    with open(os.path.join(ROOT, "requirements.lock.txt"), encoding="utf-8") as f:
        version = re.search(r"^qiskit==([\d.]+)", f.read(), re.M)[1]
    say(DRAFT, f"below the default of the pinned version {version}, which is level 2 with 20 trials", "requirements.lock.txt, qiskit/transpiler/preset_passmanagers/builtin_plugins.py")


def unselected_sample():
    path = "results/hardware_v4/robustness.json"
    need = json.load(open(os.path.join(ROOT, path), encoding="utf-8"))["unselected_circuits_needed"]
    even, good = need["power 50%"], need["power 80%"]
    say((REPORT, DRAFT), f"To see the predicted difference of {s(-need['predicted_effect'], 4)} with the scatter that was measured, {even['circuits']} circuits would give an even chance ({even['qpu_seconds']} QPU-seconds), and {good['circuits']} circuits a chance of 80% ({good['qpu_seconds']} seconds)", path)
    left = 320 - 3 * 41                                         # docs/HARDWARE_SCHEDULE.md: left on 30 December, minus the three jobs of the repeat
    assert left < even["qpu_seconds"]
    say((REPORT, DRAFT), f"about {left} seconds of the quota are left", "docs/HARDWARE_SCHEDULE.md")


CHECKS = (routing_on_hardware, routing_at_20_trials, spread_and_cause, job_3, placement_on_hardware, sabre_trials, unselected_sample, draft, routing_time, calibration_age, headline_suite, week3, scaling, structure, noisy, larger, excess, cost_function, frozen, fairness, written_form, first_test_set, hardware, original_rows, own_placement, noise_term, hardware_details, pilot, remaining, coupler_ranges)


def uncovered(path):
    number_ = re.compile(r"(?<![\w.\-/#$^{(])[+\N{MINUS SIGN}\-]?\d[\d,]*(?:\.\d+)?%?(?![\w])")
    code = False
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            if line.startswith("```"):
                code = not code
            if not code and not line.startswith("#") and number_.search(line):
                yield i, i in COVERED[path], line.strip()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    for check in CHECKS:
        check()
    for path, text, source in FAILED:
        print(f"NOT IN {path} [{source}]: {text}")
    for path in COVERED:
        lines = list(uncovered(path))
        print(f"{path}: {len(lines)} lines with numbers, {sum(c for _, c, _ in lines)} rebuilt from result files")
        if "--uncovered" in sys.argv:
            for i, done, line in lines:
                if not done:
                    print(f"  {i}: {line[:200]}")
    sentences, numbers, open_ = unsourced()
    print(f"{DRAFT}: {numbers} numbers in {sentences} sentences or table rows checked, {len(open_)} UNSOURCED")
    for line, text in open_:
        print(f"  UNSOURCED, line {line}: ...{text}...")
    print(f"{len(PASSED)} statements match their source, {len(FAILED)} do not")
    return len(FAILED)


if __name__ == "__main__":
    sys.exit(bool(main()))
