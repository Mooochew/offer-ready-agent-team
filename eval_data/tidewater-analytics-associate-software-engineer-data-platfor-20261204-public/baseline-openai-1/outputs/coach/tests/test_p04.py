import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p04 import quality_metrics

import pytest


def test_calculates_rejection_fraction():
    assert quality_metrics(75, 25) == {
        "loaded": 75,
        "rejected": 25,
        "rejection_rate": 0.25,
    }


def test_zero_records_have_zero_rejection_rate():
    assert quality_metrics(0, 0) == {
        "loaded": 0,
        "rejected": 0,
        "rejection_rate": 0.0,
    }


def test_all_rejected_has_rate_one():
    assert quality_metrics(0, 8)["rejection_rate"] == 1.0


@pytest.mark.parametrize("loaded,rejected", [
    (-1, 0),
    (0, -1),
    (True, 0),
    (0, False),
    (1.5, 2),
])
def test_invalid_counts_raise_value_error(loaded, rejected):
    with pytest.raises(ValueError):
        quality_metrics(loaded, rejected)
