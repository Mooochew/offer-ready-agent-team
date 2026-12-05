import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "outputs" / "coach" / "solutions"))
from p02 import monthly_region_totals


def test_empty_input_returns_empty_dict():
    assert monthly_region_totals([]) == {}


def test_zero_total_group_still_present():
    rows = [("2026-03-05", "West", 0), ("2026-03-06", "West", 0)]
    assert monthly_region_totals(rows) == {("2026-03", "West"): 0}


def test_region_is_case_and_spelling_exact():
    rows = [("2026-01-01", "North", 1), ("2026-01-01", "north", 2)]
    assert monthly_region_totals(rows) == {("2026-01", "North"): 1, ("2026-01", "north"): 2}


def test_month_boundary_dec_to_jan_separate_groups():
    rows = [("2025-12-31", "N", 7), ("2026-01-01", "N", 9)]
    assert monthly_region_totals(rows) == {("2025-12", "N"): 7, ("2026-01", "N"): 9}


def test_input_not_mutated():
    rows = [("2026-01-03", "North", 100)]
    snapshot = list(rows)
    monthly_region_totals(rows)
    assert rows == snapshot


def test_leap_day_grouped_into_february():
    rows = [("2028-02-29", "E", 4)]
    assert monthly_region_totals(rows) == {("2028-02", "E"): 4}
