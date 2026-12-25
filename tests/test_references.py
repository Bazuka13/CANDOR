"""docs/REFERENCES.md: one primary status per entry, and a summary table that matches."""

import re
from collections import Counter
from pathlib import Path

TEXT = (Path(__file__).resolve().parent.parent / "docs" / "REFERENCES.md").read_text(encoding="utf-8")
PRIMARY = ("VERIFIED", "NUMBERS UNVERIFIED", "IDENTIFIERS UNCONFIRMED")


def entries():
    """{entry number: entry text}. An entry ends at the next entry, rule or heading."""
    found = {}
    for match in re.finditer(r"^\*\*\[R(\d+)\]", TEXT, re.M):
        rest = TEXT[match.end():]
        end = re.search(r"^\*\*\[R\d+\]|^---$|^## ", rest, re.M)
        found[int(match.group(1))] = rest[: end.start() if end else len(rest)]
    return found


def statuses(entry):
    return re.findall(r"\*\*Status: ([^*]+)\*\*", entry)


def table_count(label):
    match = re.search(rf"^\| \**{re.escape(label)}\** \| \**(\d+)\** \|$", TEXT, re.M)
    assert match, f"no row for {label} in the counts table"
    return int(match.group(1))


def test_entries_are_numbered_without_gaps():
    assert sorted(entries()) == list(range(1, len(entries()) + 1))


def test_every_entry_has_exactly_one_primary_status():
    for number, entry in entries().items():
        found = statuses(entry)
        assert len(found) == 1 and found[0] in PRIMARY, (number, found)


def test_summary_table_matches_the_entries():
    counted = Counter(statuses(entry)[0] for entry in entries().values())
    for label in PRIMARY:
        assert table_count(label) == counted[label], label
    assert table_count("Total") == len(entries())
    assert sum(table_count(label) for label in PRIMARY) == len(entries())


def test_unread_flag_count_matches():
    unread = sum("FULL TEXT NOT OBTAINED" in entry for entry in entries().values())
    assert f"\n{unread} entries carry it." in TEXT
