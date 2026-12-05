import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p04 import top_products


def test_aggregates_and_ranks_products():
    assert top_products([("Tea", 4), ("Coffee", 5), ("Tea", 3)], 2) == [
        ("Tea", 7),
        ("Coffee", 5),
    ]


def test_ties_use_case_sensitive_product_name_order():
    assert top_products([("b", 2), ("A", 2), ("a", 2)], 3) == [
        ("A", 2),
        ("a", 2),
        ("b", 2),
    ]


def test_invalid_rows_are_skipped():
    sales = [
        ("", 2),
        ("Tea", -1),
        ("Tea", True),
        ("Coffee", 1.5),
        ("Tea", 1),
    ]
    assert top_products(sales, 10) == [("Tea", 1)]


def test_empty_input_and_nonpositive_limit():
    assert top_products([], 3) == []
    assert top_products([("Tea", 2)], 0) == []
    assert top_products([("Tea", 2)], -1) == []


def test_zero_units_and_whitespace_name_are_valid():
    assert top_products([(" ", 0)], 1) == [(" ", 0)]
