import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p04 import latest_status_by_pipeline

import pytest


def test_empty_runs_returns_empty_dict():
    assert latest_status_by_pipeline([]) == {}


def test_last_run_wins_for_one_pipeline():
    assert latest_status_by_pipeline([("load", "failed"), ("load", "success")]) == {"load": "success"}


def test_multiple_pipelines_tracked_independently():
    runs = [("load", "success"), ("export", "failed"), ("load", "running")]
    assert latest_status_by_pipeline(runs) == {"load": "running", "export": "failed"}


def test_invalid_status_raises_value_error():
    with pytest.raises(ValueError):
        latest_status_by_pipeline([("load", "done")])


def test_empty_pipeline_name_raises_value_error():
    with pytest.raises(ValueError):
        latest_status_by_pipeline([("", "success")])
