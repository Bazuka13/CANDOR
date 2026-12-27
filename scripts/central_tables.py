"""The tables of docs/ESP_VALIDATION.md, docs/REAL_CALIBRATION.md and the headline, from the result files. Everything here is SIMULATION.

`python scripts/central_tables.py` prints them. tests/test_central_tables.py fails if a document holds another version of a row.
"""
from __future__ import annotations

import csv, os, sys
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


SECTIONS = {"docs/ESP_VALIDATION.md": [esp_predictors, esp_comparisons, lambda: esp_comparisons("Heron"), lambda: esp_comparisons(family="qaoa")],
            "docs/REAL_CALIBRATION.md": [real_gains, lambda: real_gains("qaoa"), lambda: real_gains("random"), real_ratios, real_layouts, shares, coupler_errors]}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    for document, tables in SECTIONS.items():
        print(f"\n===== {document}")
        for t in tables:
            print("\n".join(t()), "\n")


if __name__ == "__main__":
    main()
