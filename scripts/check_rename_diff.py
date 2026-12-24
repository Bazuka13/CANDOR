"""Verify that the QRoute -> CANDOR rename changed labels and nothing else.

The rename (docs/DECISIONS.md D-42) touched two method labels that are written into
`results/results.csv`. It must not have touched a single routed circuit. This script is
the check: it compares a regenerated CSV against the version committed before the rename
and insists that every difference lives in the `method` column.

What counts as an allowed difference:

  * the `method` cell, and only where the old value maps onto the new one through
    `candor.pipeline.LEGACY_METHOD_NAMES`;
  * `runtime_s` and `mem_kb`, which measure the machine rather than the routing and
    change on every run (README, "What should and should not reproduce"). They are
    reported, never treated as agreement or as failure;
  * `timing_source`, which records how a row was measured rather than what it measured;
  * the free-text `note` cell, and only where applying the rename to the old text reproduces
    the new text exactly. `note` embeds the project name ("layout=matched to QRoute"), so a
    label change shows up there too. Any other change to `note` is reported as a real
    difference, which is why the comparison is a rewrite-and-match rather than a skip.

Everything else -- swaps, depth, depth_2q, depth_2q_cx, noise_cost, esp, expanded,
generated, ok, fallback, unitary_check, sim_fidelity -- must be byte-identical,
and the rows must appear in the same order. A difference in any of those means the
rename changed behaviour, which it must not.

Row additions and removals are reported separately and loudly. They are not a rename
effect: a method added to `candor.pipeline.METHODS` by an earlier commit shows up here
as added rows, because `run_benchmarks.py` benchmarks the whole registry.

Usage:
    python scripts/check_rename_diff.py                       # HEAD vs the working tree
    python scripts/check_rename_diff.py --old-rev f56f865
    python scripts/check_rename_diff.py --old old.csv --new results/results.csv

Exit status is 0 only when every shared row agrees on every result column.
"""

from __future__ import annotations

import argparse
import csv
import io
import os
import subprocess
import sys
from typing import Dict, List, Optional, Sequence, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from candor.pipeline import LEGACY_METHOD_NAMES, canonical_method_name  # noqa: E402

# Columns that measure the machine or the instrumentation, not the routing.
VOLATILE = ("runtime_s", "mem_kb", "timing_source")
# Free-text columns that embed the project name. Compared by rewriting the old text, never
# by skipping it: an unrelated change to a note must still be caught.
LABEL_BEARING = ("note",)
KEY = ("circuit", "method")

# The same rename the sweep applied, so an old note can be rewritten and matched exactly.
RENAME_TOKENS = (("QROUTE", "CANDOR"), ("QRoute", "CANDOR"), ("qroute", "candor"))


def apply_rename(text: str) -> str:
    for a, b in RENAME_TOKENS:
        text = text.replace(a, b)
    return text


def read_rows(text: str) -> List[Dict[str, str]]:
    return list(csv.DictReader(io.StringIO(text)))


def from_git(rev: str, path: str) -> str:
    out = subprocess.run(
        ["git", "show", f"{rev}:{path}"],
        capture_output=True, text=True, check=True,
    )
    return out.stdout


def row_key(row: Dict[str, str]) -> Tuple[str, str]:
    """Key a row by circuit and by its CURRENT method name.

    Canonicalising here is the whole point: a row labelled 'QRoute-Randomized' in the
    old file and 'CANDOR-Randomized' in the new one is the same measurement and must
    line up, or every cell in it would be reported as a difference.
    """
    return (row["circuit"], canonical_method_name(row["method"]))


def compare(
    old: List[Dict[str, str]],
    new: List[Dict[str, str]],
    old_cols: Sequence[str],
    new_cols: Sequence[str],
) -> int:
    problems = 0

    # --- columns ------------------------------------------------------------
    if list(old_cols) != list(new_cols):
        added = [c for c in new_cols if c not in old_cols]
        removed = [c for c in old_cols if c not in new_cols]
        print(f"COLUMNS DIFFER: added {added}, removed {removed}")
        problems += 1
    else:
        print(f"columns          : identical ({len(new_cols)} columns)")

    old_by = {row_key(r): r for r in old}
    new_by = {row_key(r): r for r in new}

    only_old = [k for k in old_by if k not in new_by]
    only_new = [k for k in new_by if k not in old_by]

    print(f"rows old / new   : {len(old)} / {len(new)}")
    if only_old:
        print(f"ROWS REMOVED ({len(only_old)}): a measurement present before is now gone")
        for k in only_old:
            print(f"   - {k[0]:10s} {k[1]}")
        problems += 1
    if only_new:
        # Not a failure by itself: see the module docstring.
        methods = sorted({k[1] for k in only_new})
        print(f"rows added ({len(only_new)}): methods {methods}")
        print("   NOTE: added rows are NOT a rename effect. They appear when the method")
        print("   registry gained an entry, because run_benchmarks.py benchmarks all of it.")

    shared = [k for k in new_by if k in old_by]
    print(f"shared rows      : {len(shared)}")

    # --- ordering of the shared rows ----------------------------------------
    old_order = [k for k in (row_key(r) for r in old) if k in new_by]
    new_order = [k for k in (row_key(r) for r in new) if k in old_by]
    if old_order != new_order:
        print("ROW ORDER DIFFERS for the shared rows")
        for a, b in zip(old_order, new_order):
            if a != b:
                print(f"   first mismatch: old {a} vs new {b}")
                break
        problems += 1
    else:
        print("row order        : identical for every shared row")

    # --- cell by cell --------------------------------------------------------
    compared_cols = [c for c in new_cols
                    if c in old_cols and c not in VOLATILE and c not in LABEL_BEARING
                    and c != "method"]
    label_cols = [c for c in new_cols if c in old_cols and c in LABEL_BEARING]
    differing: List[str] = []
    relabelled_notes = 0
    volatile_changed: Dict[str, int] = {c: 0 for c in VOLATILE}
    renamed = 0
    unexpected_method_change: List[str] = []

    for k in shared:
        o, n = old_by[k], new_by[k]
        for c in compared_cols:
            if (o.get(c) or "") != (n.get(c) or ""):
                differing.append(f"{k[0]} / {k[1]} / {c}: {o.get(c)!r} -> {n.get(c)!r}")
        for c in label_cols:
            ov, nv = (o.get(c) or ""), (n.get(c) or "")
            if ov == nv:
                continue
            if apply_rename(ov) == nv:
                relabelled_notes += 1
            else:
                differing.append(
                    f"{k[0]} / {k[1]} / {c}: {ov!r} -> {nv!r} "
                    f"(NOT explained by the rename)")
        for c in VOLATILE:
            if c in o and c in n and (o[c] or "") != (n[c] or ""):
                volatile_changed[c] += 1
        if o["method"] != n["method"]:
            if LEGACY_METHOD_NAMES.get(o["method"]) == n["method"]:
                renamed += 1
            else:
                unexpected_method_change.append(f"{k[0]}: {o['method']!r} -> {n['method']!r}")

    print(f"method renames   : {renamed} row(s) relabelled through LEGACY_METHOD_NAMES")
    print(f"note relabelling : {relabelled_notes} row(s) whose note changed by the rename alone "
          f"(columns: {', '.join(label_cols) or 'none'})")
    if unexpected_method_change:
        print(f"UNEXPECTED METHOD RELABELLING ({len(unexpected_method_change)}):")
        for line in unexpected_method_change:
            print(f"   - {line}")
        problems += 1

    print(f"result columns   : {len(compared_cols)} compared "
          f"({', '.join(compared_cols)})")
    if differing:
        print(f"RESULT VALUES DIFFER in {len(differing)} cell(s) -- the rename changed behaviour:")
        for line in differing[:40]:
            print(f"   - {line}")
        if len(differing) > 40:
            print(f"   ... and {len(differing) - 40} more")
        problems += 1
    else:
        print(f"result values    : 0 differing cells across {len(shared)} shared rows")

    for c, n_changed in volatile_changed.items():
        print(f"volatile {c:14s}: {n_changed} row(s) changed (expected; not a result column)")

    print()
    if problems:
        print(f"FAILED: {problems} problem(s). Revert the regeneration and investigate.")
    else:
        print("PASSED: every difference is a method label or a machine measurement.")
    return problems


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--old", default=None, help="path to the pre-rename CSV")
    ap.add_argument("--old-rev", default="HEAD",
                    help="git revision to read the pre-rename CSV from (default HEAD)")
    ap.add_argument("--new", default="results/results.csv", help="path to the regenerated CSV")
    args = ap.parse_args(argv)

    if args.old:
        old_text = io.open(args.old, encoding="utf-8").read()
        old_src = args.old
    else:
        old_text = from_git(args.old_rev, "results/results.csv")
        old_src = f"{args.old_rev}:results/results.csv"
    new_text = io.open(args.new, encoding="utf-8").read()

    print(f"old: {old_src}")
    print(f"new: {args.new}")
    print()

    old_rows = read_rows(old_text)
    new_rows = read_rows(new_text)
    old_cols = list(csv.reader(io.StringIO(old_text)))[0]
    new_cols = list(csv.reader(io.StringIO(new_text)))[0]
    return 1 if compare(old_rows, new_rows, old_cols, new_cols) else 0


if __name__ == "__main__":
    raise SystemExit(main())
