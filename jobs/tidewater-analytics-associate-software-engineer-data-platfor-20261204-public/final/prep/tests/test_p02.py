import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p02 import monthly_region_totals


def test_groups_month_and_region():
    rows = [("2026-01-03", "North", 100), ("2026-01-29", "North", 250), ("2026-02-01", "North", 50)]
    assert monthly_region_totals(rows) == {("2026-01", "North"): 350, ("2026-02", "North"): 50}


def test_empty_input():
    assert monthly_region_totals([]) == {}


def test_zero_total_group_is_retained():
    assert monthly_region_totals([("2026-03-01", "South", 0)]) == {("2026-03", "South"): 0}


def test_regions_are_distinct_and_input_unchanged():
    rows = [("2026-03-01", "North", 2), ("2026-03-02", "South", 3)]
    original = list(rows)
    assert monthly_region_totals(rows) == {("2026-03", "North"): 2, ("2026-03", "South"): 3}
    assert rows == original
