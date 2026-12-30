"""The tables of docs/ESP_VALIDATION.md, docs/REAL_CALIBRATION.md and the headline, from the result files. Everything here is SIMULATION.

`python scripts/central_tables.py` prints them. tests/test_central_tables.py fails if a document holds another version of a row.
"""
from __future__ import annotations

import csv, json, os, sys
from functools import lru_cache

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAMILY = {"all": "All", "qaoa+random": "All", "qaoa": "QAOA", "random": "Random"}
PREDICTORS = {"our ESP": "(a) our ESP", "register-wide": "(b) register-wide", "per qubit": "(c) per qubit"}
PRIMARY = dict(times="Eagle", noise="full")


@lru_cache(maxsize=None)
def rows(path):
    with open(os.path.join(ROOT, path), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def pick(path, **where):
    found = [r for r in rows(path) if all(r[k] == v for k, v in where.items())]
    if len(found) != 1:
        raise LookupError(f"{path} {where}: {len(found)} rows")
    return found[0]


def signed(v, places=4):
    return f"{float(v):+.{places}f}".replace("-", "−")


def value(r, prefix, places=4):
    """Mean with its interval, from the columns prefix, prefix_low and prefix_high."""
    return f"{signed(r[prefix], places)} [{signed(r[prefix + '_low'], places)}, {signed(r[prefix + '_high'], places)}]"


def table(head, body):
    return [f"| {' | '.join(head)} |", "|" + "|".join(["---"] + ["---:"] * (len(head) - 1)) + "|", *(f"| {' | '.join(r)} |" for r in body)]


# ---- ESP against density-matrix simulation ---------------------------------
ESP = "results/esp_validation"


def esp_predictors():
    body = []
    for times, noise in (("Eagle", "full"), ("Heron", "full"), ("Eagle", "Pauli"), ("Heron", "Pauli"), ("Eagle", "gates only")):
        for key, label in PREDICTORS.items():
            r = pick(f"{ESP}/predictors.csv", times=times, noise=noise, family="all", predictor=key)
            q = pick(f"{ESP}/predictors.csv", times=times, noise=noise, family="qaoa", predictor=key)
            body.append([f"{times}, {noise}" + (" (**primary**)" if (times, noise) == ("Eagle", "full") else ""), label, f"{100 * float(r['optimistic_share']):.1f}%", f"{100 * float(q['optimistic_share']):.1f}%",
                         signed(r["mean_signed_error"], 3), signed(r["largest_signed_error"], 3), f"{float(r['spearman']):.3f}", f"{float(r['spearman_with_hellinger']):.3f}"])
    return table(["Noise", "Predictor", "Optimistic", "Optimistic, QAOA", "Mean error", "Largest error", "Rank correlation", "Rank correlation with Hellinger"], body)


def supported(r):
    """The rule of section 5: where the ESP interval excludes 0, the simulated one does too, on the same side."""
    low, high, below, above = (float(r[c]) for c in ("predictor_a_mean_low", "predictor_a_mean_high", "simulated_mean_low", "simulated_mean_high"))
    return None if low <= 0 <= high else (below > 0) if low > 0 else (above < 0)


def esp_comparisons(times="Eagle", noise="full", family="all"):
    body = []
    for r in rows(f"{ESP}/comparisons.csv"):
        if (r["times"], r["noise"], r["family"]) == (times, noise, family):
            verdict = {True: "supported", False: "**not supported**", None: "ESP shows no difference"}[supported(r)]
            body.append([r["comparison"].replace(" - ", " − ").replace("beta", "β =").replace("t|ket>", "t\\|ket⟩"), value(r, "predictor_a_mean"), value(r, "simulated_mean"), f"{r['same_sign_a']} of {r['differ_a']}", verdict])
    return table(["Comparison", "Our ESP", "Simulated fidelity", "Same sign", "By the rule"], body)


# ---- placement against routing on real calibrations ------------------------
REAL = "results/real_calibration"
WHERE = {"both devices": "Both", "ibm_fez": "`ibm_fez`", "ibm_kingston": "`ibm_kingston`"}
GAINS = (("Placement: scored by fidelity − greedy placement in use", "scored - greedy placement"), ("Placement: scored with − without error rates", "scored with - without error rates"), ("Routing: β = 10 − β = 0", "beta 10 - beta 0"))


def compared(label, device, family="qaoa+random"):
    return pick(f"{REAL}/comparisons.csv", comparison=label, device=device, family=family)


def real_gains(family="qaoa+random"):
    """The headline: what error rates bring at the placement and what they bring in the routing."""
    body = []
    for name, label in GAINS:
        for device, shown in WHERE.items():
            r = compared(label, device, family)
            body.append([name, shown, r["pairs"], value(r, "esp_mean"), value(r, "state_fidelity_mean"), value(r, "swaps_mean", 2)])
    return table(["Gain", "Device", "Pairs", "Predicted success (ESP)", "Simulated fidelity", "Added SWAPs"], body)


def times_larger(r):
    """A number only where the routing gain is above 0 (docs/REAL_CALIBRATION.md, section 4). Otherwise the lower limit alone."""
    if r["routing_gain_above_zero"] == "True":
        return f"{float(r['ratio']):.1f} [{float(r['ratio_low']):.1f}, {'no upper limit' if r['ratio_high'] == 'inf' else format(float(r['ratio_high']), '.1f')}]"
    return f"no number, routing gain not above 0; at least {float(r['ratio_low']):.0f}"


def real_ratios():
    body = []
    for device, shown in WHERE.items():
        for family in ("qaoa+random", "qaoa", "random"):
            cells = []
            for measure in ("esp", "state_fidelity"):
                r = pick(f"{REAL}/ratio.csv", device=device, family=family, measure=measure)
                cells += [value(r, "routing_gain"), times_larger(r)]
            body.append([shown, FAMILY[family], *cells])
    return table(["Device", "Circuits", "Routing gain, ESP", "Placement ÷ routing, ESP", "Routing gain, simulated fidelity", "Placement ÷ routing, simulated fidelity"], body)


def real_layouts():
    body = []
    for name, label in (("Both from CANDOR's", "CANDOR - SABRE, both from CANDOR's placement"), ("Both from SABRE's", "CANDOR - SABRE, both from SABRE's placement"), ("Each from its own", "CANDOR - SABRE, each its own placement")):
        for family in ("qaoa+random", "qaoa", "random"):
            r = compared(label, "both devices", family)
            body.append([name, FAMILY[family], value(r, "swaps_mean", 2), value(r, "esp_mean"), value(r, "state_fidelity_mean")])
    return table(["Starting placement", "Circuits", "Added SWAPs, CANDOR − SABRE", "Predicted success (ESP)", "Simulated fidelity"], body)


def shares():
    body = []
    for r in rows(f"{REAL}/error_share.csv"):
        if r["device"] != "both devices":
            percent = lambda c: f"{100 * float(r[c]):.1f}%".replace("-", "−")
            body.append([WHERE.get(r["device"], "synthetic device"), FAMILY[r["family"]], f"{float(r['mean_esp_frozen']):.3f}", f"{float(r['expected_errors_frozen']):.3f}", f"{float(r['expected_errors_scored']):.3f}", percent("share_removed_by_placement"), percent("share_removed_by_routing")])
    return table(["Device", "Circuits", "Mean ESP, frozen", "Expected errors, greedy placement", "Expected errors, scored placement", "Removed by the placement", "Removed by β = 10"], body)


def coupler_errors():
    return table(["Device", "Couplers", "Median error", "Mean error", "90th ÷ 10th percentile"], [[r["device"].replace("ibm_fez", "`ibm_fez`").replace("ibm_kingston", "`ibm_kingston`"), r["couplers"], f"{100 * float(r['median_error']):.2f}%", f"{100 * float(r['mean_error']):.2f}%", f"{float(r['spread_90_over_10']):.1f}"] for r in rows(f"{REAL}/devices.csv")])


POWER, RULE = "results/hardware_v3/power.json", "predicted gain of 0.05 or more"
DESIGNS = (("first_plan", "Same circuits every day"), ("first_plan_four_times_the_shots", "The same, four times the shots"), ("first_plan_six_days", "The same, six days"), ("final_plan", "**Different circuits every day**"),
           ("final_plan_half_the_circuits", "The same, if only half of the circuits are found"), ("final_plan_no_shrinkage", "The same, if the full prediction held"), ("final_plan_half_the_prediction", "The same, if only half of the prediction held"),
           ("final_plan_jobs_vary_as_on_day_3", "The same, if jobs vary as much as on day 3"))


def power_file():
    with open(os.path.join(ROOT, POWER), encoding="utf-8") as f:
        return json.load(f)


def power_effect(device, comparison="placement: scored - greedy", rule=RULE):
    return power_file()["devices"][device]["effects"][f"{comparison} | {rule}"]


def power_designs(device, metric="hellinger", **which):
    effect = power_effect(device, **which)[metric]
    yield "| Design | Circuits × days × shots | Predicted difference | Smallest detectable difference | Power | Circuits needed for 80% | QPU-seconds, estimate |"
    yield "|---|---:|---:|---:|---:|---:|---:|"
    for key, name in DESIGNS:
        d = effect[key]
        yield (f"| {name} | {d['circuits']} × {d['days']} × {d['shots']:,} | {signed(d['predicted'], 4)} | {d['detectable']:.4f} | {100 * d['power']:.0f}% | "
               f"{format(d['circuits_needed'], ',') if d['circuits_needed'] else 'more than 100,000'} | {d['qpu_seconds_estimate']:.0f} |")


DECOMPOSED = "results/decomposed_rzz"


def decomposed_cell(version, placement, comparison, circuits="QAOA", metric="swaps"):
    r = pick(f"{DECOMPOSED}/comparisons.csv", version=version, placement=placement, comparison=comparison, rows=circuits)
    return value(r, f"{metric}_mean", 4 if metric == "esp" else 2)


FAMILIES = ("QAOA and random", "QAOA", "Random", "Random with RZZ")


def decomposed_main(families=FAMILIES):
    """Both versions, commutation on and off, against both baselines, from CANDOR's placement."""
    yield "| CANDOR's commutation | Against | Circuits | RZZ as one gate | RZZ as CX, RZ, CX |"
    yield "|---|---|---|---:|---:|"
    for label, name in (("**On** (frozen)", "CANDOR"), ("Off", "commutation off")):
        for other, shown in (("SABRE", "SABRE"), ("t|ket>", "t\\|ket⟩")):
            for c in families:
                yield f"| {label} | {shown} | {c} | {decomposed_cell('one gate', 'G', f'{name} - {other}', c)} | {decomposed_cell('cx rz cx', 'D', f'{name} - {other}', c)} |"


def decomposed_layouts(name="CANDOR", first=True):
    yield "| Starting placement | Circuits | RZZ as one gate | RZZ as CX, RZ, CX |" if first else "| Starting placement | Circuits | RZZ as CX, RZ, CX, blocks found |"
    yield "|---|---|---:|---:|" if first else "|---|---|---:|"
    for label, one, two in (("Both from CANDOR's", "G", "D"), ("Both from SABRE's", "S", "S"), ("Each from its own", "own", "own")):
        for c in ("QAOA", "Random"):
            yield f"| {label} | {c} | " + (f"{decomposed_cell('one gate', one, 'CANDOR - SABRE', c)} | " if first else "") + f"{decomposed_cell('cx rz cx', two, f'{name} - SABRE', c)} |"


def decomposed_cost():
    yield "| Router | QAOA | Random |"
    yield "|---|---:|---:|"
    for name, shown in (("commutation on", "**CANDOR, frozen**"), ("commutation off", "CANDOR, commutation off"), ("SABRE", "SABRE"), ("t|ket>", "t\\|ket⟩")):
        yield f"| {shown} | {decomposed_cell('cx rz cx - one gate', 'O', name)} | {decomposed_cell('cx rz cx - one gate', 'O', name, 'Random')} |"


def decomposed_share(names=("CANDOR",)):
    yield "| Lead on QAOA | Share kept |"
    yield "|---|---:|"
    for r in rows(f"{DECOMPOSED}/share_kept.csv"):
        if r["comparison"].split(" - ")[0] in names:
            yield f"| {r['comparison'].replace('t|ket>', 't\\|ket⟩')} | {100 * float(r['share_kept']):.0f}% [{100 * float(r['share_kept_low']):.0f}%, {100 * float(r['share_kept_high']):.0f}%] |"


def decomposed_found():
    """With block detection, from CANDOR's placement, on the decomposed circuits."""
    yield "| CANDOR with detection, against | QAOA | Random | Random with RZZ | QAOA and random |"
    yield "|---|---:|---:|---:|---:|"
    for other, shown in (("SABRE", "SABRE"), ("t|ket>", "t\\|ket⟩"), ("commutation on", "CANDOR without detection")):
        yield f"| {shown} | " + " | ".join(decomposed_cell("cx rz cx", "D", f"blocks found - {other}", c) for c in ("QAOA", "Random", "Random with RZZ", "QAOA and random")) + " |"


BLOCK_DEFAULT = "results/block_default/comparisons.csv"


def blocks_central():
    """The central table of the paper: how RZZ is written, and what the router recognises."""
    yield "| Circuits | Detection | QAOA, against SABRE | Random | QAOA and random | QAOA, against t\\|ket⟩ |"
    yield "|---|---|---:|---:|---:|---:|"
    for text, found, version, start, name in (("RZZ as one gate", "Gate-level", "one gate", "G", "CANDOR"), ("RZZ as CX, RZ, CX", "Gate-level", "cx rz cx", "D", "CANDOR"), ("RZZ as CX, RZ, CX", "**Blocks** (default)", "cx rz cx", "D", "blocks found")):
        cells = [decomposed_cell(version, start, f"{name} - SABRE", c) for c in ("QAOA", "Random", "QAOA and random")] + [decomposed_cell(version, start, f"{name} - t|ket>")]
        yield f"| {text} | {found} | " + " | ".join(cells) + " |"


def block_cell(comparison, placement, circuits):
    return value(pick(BLOCK_DEFAULT, comparison=comparison, placement=placement, rows=circuits), "swaps_mean", 2)


def blocks_equal_time():
    yield "| CANDOR against | QAOA | Random | QAOA and random |"
    yield "|---|---:|---:|---:|"
    for other, shown in (("SABRE", "SABRE"), ("t|ket>", "t\\|ket⟩")):
        yield f"| {shown}, same time per pair | " + " | ".join(block_cell(f"RZZ as CX, RZ, CX: CANDOR - {other}, same time per pair", "CANDOR's", c) for c in ("QAOA", "Random", "QAOA and random")) + " |"


def blocks_one_gate():
    """The default router on circuits with RZZ as one gate."""
    yield "| RZZ as one gate, block detection on | QAOA | Random | Random, 10 qubits | QAOA and random |"
    yield "|---|---:|---:|---:|---:|"
    for start, label in (("CANDOR's", "Both from CANDOR's placement, against SABRE"), ("SABRE's", "Both from SABRE's"), ("own", "Each from its own")):
        yield f"| {label} | " + " | ".join(block_cell("RZZ as one gate: CANDOR - SABRE", start, c) for c in ("QAOA", "Random", "Random, 10 qubits", "QAOA and random")) + " |"
    yield "| Both from CANDOR's, against t\\|ket⟩ | " + " | ".join(block_cell("RZZ as one gate: CANDOR - t|ket>", "CANDOR's", c) for c in ("QAOA", "Random", "Random, 10 qubits", "QAOA and random")) + " |"


def blocks_slice():
    yield "| 20 new QAOA graphs, 40 pairs, CANDOR minus SABRE | RZZ as one gate | RZZ as CX, RZ, CX |"
    yield "|---|---:|---:|"
    for router, shown in (("CANDOR, blocks", "Block detection (default)"), ("CANDOR, gate-level", "Gate-level detection")):
        yield f"| {shown} | " + " | ".join(block_cell(f"fresh slice, {v}: {router} - SABRE", "CANDOR's", "QAOA, 20 new graphs") for v in ("one gate", "cx rz cx")) + " |"


FROZEN_TIMES = "results/frozen_timing/summary.csv"
WRITTEN = (("one-gate", "one gate"), ("cx-rz-cx", "CX, RZ, CX"))


def frozen_ratio(version="one-gate", against="sabre", circuits="QAOA and random"):
    """How many times the other router's median routing time the frozen configuration needs, with its interval."""
    r = pick(FROZEN_TIMES, version=version, against=against, rows=circuits)
    return "{:,.0f} [{:,.0f}, {:,.0f}]".format(*(float(r[k]) for k in ("ratio", "ratio_low", "ratio_high")))


def frozen_times():
    """Routing time per circuit of the frozen configuration (scripts/frozen_timing.py)."""
    yield "| RZZ written as | Circuits | CANDOR, median | SABRE, 5 trials, median | CANDOR / SABRE | Lowest and highest pass | t\\|ket⟩, median | CANDOR / t\\|ket⟩ |"
    yield "|---|---|---:|---:|---:|---:|---:|---:|"
    for version, text in WRITTEN:
        for circuits in ("QAOA and random", "QAOA", "Random"):
            s, k = (pick(FROZEN_TIMES, version=version, against=o, rows=circuits if " and " in circuits else circuits.lower()) for o in ("sabre", "tket"))
            yield (f"| {text} | {circuits} | {float(s['candor_median_seconds']):.2f} s | {1000 * float(s['other_median_seconds']):.1f} ms | {frozen_ratio(version, 'sabre', s['rows'])} | {float(s['lowest_pass']):,.0f} to {float(s['highest_pass']):,.0f} | "
                   f"{1000 * float(k['other_median_seconds']):.0f} ms | {frozen_ratio(version, 'tket', k['rows'])} |")


def power_pairing(device="ibm_fez", metric="hellinger", **which):
    """The planned design with both placements in one job, and as if they ran in different jobs."""
    effect, sd = power_effect(device, **which)[metric], power_file()["job_to_job_sd"][metric]
    yield "| Scatter between jobs | Both placements in one job (**the plan**): scatter of one difference | Power | In different jobs: scatter | Power |"
    yield "|---|---:|---:|---:|---:|"
    for name, one, two, same, split in (("As on the three hardware days, without the circuit that collapsed", "used", "if_pairs_were_split", "final_plan", "final_plan_if_pairs_were_split"),
                                        ("With that circuit (worst case)", "with_the_collapsed_circuit", "if_pairs_were_split_with_the_collapsed_circuit", "final_plan_jobs_vary_as_on_day_3", "final_plan_if_pairs_were_split_jobs_vary_as_on_day_3")):
        yield f"| {name} | {sd[one]:.4f} | **{100 * effect[same]['power']:.0f}%** | {sd[two]:.4f} | {100 * effect[split]['power']:.0f}% |"


def power_widths(device):
    yield "| Width | Circuits | Hellinger: shot noise of one score | Hellinger: smallest difference for one circuit | Linear: shot noise of one score | Linear: smallest difference for one circuit |"
    yield "|---:|---:|---:|---:|---:|---:|"
    for n, w in power_file()["devices"][device]["widths"].items():
        yield f"| {n} | {w['circuits']} | " + " | ".join(f"{w[m]['shot_noise_se_of_one_score']:.4f} | {w[m]['smallest_difference_for_one_circuit_in_one_job']:.4f}" for m in ("hellinger", "linear")) + " |"


def power_shrinkage():
    yield "| Device | Circuits | Pairs of days and circuits | Gain on the day of planning | Same routes, next day's calibration | Share kept | Lowest and highest day | Still positive |"
    yield "|---|---|---:|---:|---:|---:|---:|---:|"
    for name, d in power_file()["devices"].items():
        for label in ("chosen by the rule", "all circuits"):
            r = d["shrinkage"][label]
            if not r["pairs"]:
                yield f"| `{name}` | {label.capitalize()} | 0 | – | – | – | – | – |"
                continue
            yield (f"| `{name}` | {label.capitalize()} | {r['pairs']} | {signed(r['planned_gain'], 4)} | {signed(r['gain_with_next_calibration'], 4)} | {100 * r['share_kept']:.0f}% | "
                   f"{100 * r['smallest_and_largest_day'][0]:.0f}% to {100 * r['smallest_and_largest_day'][1]:.0f}% | {100 * r['share_still_positive']:.0f}% |")


DAILY = "results/hardware_v3/power_daily.csv"


def daily_gains():
    """The gain of the scored placement on each stored calibration, QAOA circuits of the independent test set."""
    yield "| Calibration | `ibm_fez`: gain in ESP | Circuits with a gain of 0.05 or more | `ibm_kingston`: gain in ESP | Circuits with a gain of 0.05 or more |"
    yield "|---|---:|---:|---:|---:|"
    of = {d: [r for r in rows(DAILY) if r["device"] == d and r["comparison"] == "scored - greedy placement"] for d in ("ibm_fez", "ibm_kingston")}
    for pair in zip(*of.values()):
        cells = [f"{value(r, 'esp_mean')}{' (same coupler errors as the day before)' if r['coupler_errors_unchanged_since_the_day_before'] == 'True' else ''} | {r['circuits_with_a_clear_gain']} of {r['circuits']}" for r in pair]
        if pair[0]["calibration"][:10] != pair[1]["calibration"][:10]:
            raise ValueError("the two devices are listed on different days")
        yield f"| {pair[0]['calibration'][:10]} | {cells[0]} | {cells[1]} |"


def daily_latest():
    """Both uses of the error rates on the latest calibration, in both measures."""
    yield "| Device, calibration of 27 December 2026 | Comparison | ESP | Simulated fidelity |"
    yield "|---|---|---:|---:|"
    for device in ("ibm_fez", "ibm_kingston"):
        for name, label in (("Scored minus greedy placement", "scored - greedy placement"), ("β = 10 minus β = 0", "beta 10 - beta 0")):
            r = [r for r in rows(DAILY) if r["device"] == device and r["comparison"] == label][-1]
            yield f"| `{device}` | {name} | {value(r, 'esp_mean')} | {value(r, 'state_fidelity_mean')} |"


SECTIONS = {"docs/ESP_VALIDATION.md": [esp_predictors, esp_comparisons, lambda: esp_comparisons("Heron"), lambda: esp_comparisons(family="qaoa")],
            "docs/REAL_CALIBRATION.md": [real_gains, lambda: real_gains("qaoa"), lambda: real_gains("random"), real_ratios, real_layouts, shares, coupler_errors, daily_gains, daily_latest],
            "docs/DECOMPOSED_RZZ.md": [frozen_times, decomposed_share, decomposed_main, decomposed_layouts, decomposed_cost, lambda: decomposed_share(("blocks found",)), decomposed_found, lambda: decomposed_layouts("blocks found", first=False), blocks_central, blocks_equal_time, blocks_one_gate, blocks_slice],
            "docs/PROJECT_REPORT.md": [decomposed_layouts],
            "docs/HARDWARE_PREREG_V3.md": [lambda: power_designs("ibm_fez"), lambda: power_widths("ibm_fez"), power_shrinkage, power_pairing]}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    for document, tables in SECTIONS.items():
        print(f"\n===== {document}")
        for t in tables:
            print("\n".join(t()), "\n")


if __name__ == "__main__":
    main()
