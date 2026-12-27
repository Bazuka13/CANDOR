"""Every generated row of the central result must stand in its document exactly as the result files give it."""
import os, sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts")]

import central_tables as t  # noqa: E402


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


@pytest.mark.parametrize("path", t.SECTIONS)
def test_documents_hold_the_current_tables(path):
    text = read(path)
    missing = [row for table in t.SECTIONS[path] for row in table() if row not in text]
    assert not missing, f"{path}: run scripts/central_tables.py; missing {missing[:3]}"


@pytest.mark.parametrize("a, simulated, expected", [((0.1, 0.2), (0.01, 0.3), True), ((0.1, 0.2), (-0.01, 0.3), False), ((-0.2, -0.1), (-0.3, -0.01), True), ((-0.2, -0.1), (0.1, 0.2), False), ((-0.1, 0.1), (0.1, 0.2), None)])
def test_the_rule_for_a_supported_comparison(a, simulated, expected):
    row = dict(zip(("predictor_a_mean_low", "predictor_a_mean_high", "simulated_mean_low", "simulated_mean_high"), map(str, (*a, *simulated))))
    assert t.supported(row) is expected


def test_only_the_beta_comparison_fails_under_the_primary_noise():
    found = {r["comparison"]: t.supported(r) for r in t.rows(f"{t.ESP}/comparisons.csv") if (r["times"], r["noise"], r["family"]) == ("Eagle", "full", "all")}
    assert len(found) == 5 and [name for name, ok in found.items() if not ok] == ["beta 10 - beta 0"]


def test_a_ratio_with_an_uncertain_denominator_keeps_a_valid_lower_limit():
    """If the smaller effect can be 0 in a resample, the upper limit is open and the lower one still holds."""
    from scripts.analyse_fairness import ratio
    keys = [(i, 0) for i in range(40)]
    top, group = [(k, 1.0) for k in keys], {k: k[0] for k in keys}
    unsure = [(k, 0.1 if k[0] % 2 else -0.05) for k in keys]     # mean 0.025, sometimes 0 or less
    assert ratio(top, unsure, group)[1:] == (None, None)
    point, low, high = ratio(top, unsure, group, open_ended=True)
    assert point == pytest.approx(40) and 15 < low < point and high > 100
    sure = [(k, 0.2 + 0.01 * (k[0] % 3)) for k in keys]
    assert ratio(top, sure, group) == ratio(top, sure, group, open_ended=True)


def test_the_esp_document_quotes_the_real_calibration_run():
    text = read("docs/ESP_VALIDATION.md")
    for label, column in (("beta 10 - beta 0", "esp_mean"), ("beta 10 - beta 0", "state_fidelity_mean")):
        assert t.value(t.compared(label, "both devices"), column) in text
    gain = t.compared("scored - greedy placement", "both devices")
    assert f"{t.signed(gain['esp_mean'])} and {t.signed(gain['state_fidelity_mean'])}" in text


def test_every_document_with_an_esp_value_points_to_the_validation():
    documents = [f"docs/{name}" for name in os.listdir(os.path.join(ROOT, "docs")) if name.endswith(".md") and name not in ("REFERENCES.md", "ESP_VALIDATION.md")] + ["README.md"]
    missing = [path for path in documents if "ESP" in read(path) and "ESP_VALIDATION" not in read(path)]
    assert not missing


def test_the_later_checks_of_beta_are_quoted_as_they_are():
    text = read("docs/COST_FUNCTION_EXPERIMENT.md")
    for times in ("Eagle", "Heron"):
        r = t.pick(f"{t.ESP}/comparisons.csv", times=times, noise="full", comparison="beta 10 - beta 0", family="all")
        assert f"| {t.value(r, 'predictor_a_mean')} | {t.value(r, 'simulated_mean')} |" in text
    r = t.compared("beta 10 - beta 0", "both devices")
    assert f"| {t.value(r, 'esp_mean')} | {t.value(r, 'state_fidelity_mean')} |" in text


def test_the_known_issue_quotes_the_gate_error_gap():
    r = t.pick(f"{t.ESP}/predictors.csv", times="Eagle", noise="gates only", family="all", predictor="our ESP")
    assert f"differ by {float(r['mean_signed_error']):.3f} on average and by up to {abs(float(r['largest_signed_error'])):.3f}" in read("docs/KNOWN_ISSUES.md")
