"""The fairness tables, and what the documents quote from them, equal the committed result files."""
import json, os, re, sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import central_tables as central
import fairness_tables as t

HEADLINE = next(iter(t.current()))                            # the independent test set as soon as it has results
INTERVAL = re.compile(r"\[[+\N{MINUS SIGN}]?\d+\.\d+, [+\N{MINUS SIGN}]?\d+\.\d+\]")


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def intervals():
    """Every interval of the result files, written with two and with four decimals."""
    tables = [r for which in ("development", *t.current()) for r in t.rows(f"{which}_comparisons") + t.rows(f"{which}_effort")] + t.rows("selection_bias")
    tables += t.rows("independent_bias") + t.rows("unseen_cubic_graphs") if HEADLINE == "independent" else []
    tables += central.rows("results/real_calibration/comparisons.csv") + central.rows("results/real_calibration/ratio.csv") + central.rows("results/esp_validation/comparisons.csv")
    for r in tables:
        for low in (k for k in r if k.endswith("_low") and r[k]):
            for places in (2, 4):
                yield f"[{t.signed(r[low], places)}, {t.signed(r[low[:-3] + 'high'], places)}]".replace("+0.0000", "0.0000")
    for r in central.rows("results/decomposed_rzz/comparisons.csv"):
        yield from (f"[{t.signed(r[f'{m}_mean_low'], places)}, {t.signed(r[f'{m}_mean_high'], places)}]" for m, places in (("swaps", 2), ("esp", 4)))
    for r in central.rows("results/block_default/comparisons.csv"):
        if r["swaps_mean_low"]:
            yield from (f"[{t.signed(r[f'{m}_mean_low'], places)}, {t.signed(r[f'{m}_mean_high'], places)}]" for m, places in (("swaps", 2), ("esp", 4)))
    for run in ("dry_run/", "interim_after_job_1/", ""):
        qaoa = json.loads(read(f"results/hardware_v3/{run}summary.json"))["families"]["qaoa"]
        for r in (qaoa, qaoa["linear_fidelity"]):
            yield f"[{t.signed(r['low'], 4)}, {t.signed(r['high'], 4)}]"
    for arm in json.loads(read("results/hardware_v4/summary.json"))["arms"].values():
        yield f"[{t.signed(arm['low'], 4)}, {t.signed(arm['high'], 4)}]"
    repeat = json.loads(read("results/hardware_v4/trials_20/summary.json"))["arms"]["main"]
    yield f"[{t.signed(repeat['low'], 4)}, {t.signed(repeat['high'], 4)}]"
    for trials in json.loads(read("results/sabre_trials/summary.json"))["predicted"].values():
        for r in trials.values():
            yield f"[{t.signed(r['hellinger']['low'], 4)}, {t.signed(r['hellinger']['high'], 4)}]"
    for r in central.rows("results/real_calibration/ratio.csv") + (t.rows("independent_ratio") if HEADLINE == "independent" else []):
        if r["ratio_low"] and r["ratio_high"] not in ("", "inf"):
            yield f"[{float(r['ratio_low']):.1f}, {float(r['ratio_high']):.1f}]"


@pytest.mark.parametrize("test, path", t.current().items())
def test_generated_file_is_current(test, path):
    if read(path) != t.text(test):
        raise AssertionError(f"{path} is out of date: run python scripts/fairness_tables.py")


@pytest.mark.parametrize("document, test", (("README.md", HEADLINE), ("docs/PROJECT_REPORT.md", HEADLINE), ("docs/FREEZE_v0.2.md", HEADLINE), ("docs/FAIRNESS_EXPERIMENTS.md", "fresh")))
def test_the_limits_stand_next_to_the_headline(document, test):
    body = read(document).replace("**All pairs**", "All pairs")
    missing = [line for line in (*t.summary(test), *(() if "EXPERIMENTS" in document else t.headline(test, test))) if line not in body]
    if missing:
        raise AssertionError(f"{document} lacks {missing}")


@pytest.mark.parametrize("document, start, end", (
    ("docs/FAIRNESS_EXPERIMENTS.md", "\n# Results", None), ("docs/FREEZE_v0.2.md", "## 2. Final headline", "## 3."),
    ("docs/COST_FUNCTION_EXPERIMENT.md", "## 14. ", None), ("docs/DECISIONS.md", "**D-77.", None)))
def test_every_quoted_interval_is_in_a_result_file(document, start, end):
    body = read(document)
    body = body[body.index(start):]
    body = body[:body.index(end)] if end else body
    known, quoted = set(intervals()), [q.replace("+0.0000", "0.0000") for q in INTERVAL.findall(body)]
    wrong = sorted({q for q in quoted if q not in known})
    if wrong or len(quoted) < 5:
        raise AssertionError(f"{document}: {len(quoted)} intervals, not in a result file: {wrong}")


LIMITS = ("−0.89 [−1.54, −0.17]", "44% of the searches", "180 times", "251 times", "+0.43 [+0.03, +0.86]", "94% of the cases", "−6.87 [−8.18, −5.60]", "+4.50", "+15.00", "23.7 [14.2, 62.7]", "cannot be held out", "Block detection was added after", "cannot be told apart")


@pytest.mark.parametrize("document", ("README.md", "docs/PROJECT_REPORT.md", "docs/FREEZE_v0.2.md"))
def test_the_two_part_claim_carries_its_limits(document):
    """Every limit the owner asked for stands within the same section as the claim."""
    body = read(document)
    start = body.index({"README.md": "## 🏁 Main result", "docs/PROJECT_REPORT.md": "**The central result (section", "docs/FREEZE_v0.2.md": "**2.1 The central claim"}[document])
    missing = [text for text in LIMITS[:-1] if text not in body[start:start + 9000]] + [LIMITS[-1]] * (LIMITS[-1] not in body)
    if missing:
        raise AssertionError(f"{document} lacks {missing}")
