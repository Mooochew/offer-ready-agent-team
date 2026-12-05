import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p01 import find_invalid_rows

import pytest


def test_empty_input_returns_empty_list():
    assert find_invalid_rows([]) == []


def test_clean_rows_are_valid():
    rows = [{"visit_id": "A1"}, {"visit_id": "B2"}]
    assert find_invalid_rows(rows) == []


def test_missing_none_and_blank_ids_are_flagged():
    rows = [{"visit_id": None}, {}, {"visit_id": "   "}, {"visit_id": "C3"}]
    assert find_invalid_rows(rows) == [0, 1, 2]


def test_duplicates_flag_later_occurrences_only():
    rows = [{"visit_id": "A1"}, {"visit_id": " A1 "}, {"visit_id": "A1"}, {"visit_id": "B2"}]
    assert find_invalid_rows(rows) == [1, 2]


def test_comparison_is_case_sensitive():
    rows = [{"visit_id": "a1"}, {"visit_id": "A1"}]
    assert find_invalid_rows(rows) == []


def test_non_string_value_raises_type_error():
    with pytest.raises(TypeError):
        find_invalid_rows([{"visit_id": 7}])
