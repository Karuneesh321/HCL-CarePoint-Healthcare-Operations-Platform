
import pytest

from src.validation.scorecard import generate_scorecard


def test_scorecard_calculates_totals():
    results = {
        "patients": {
            "total_records": 100,
            "accepted_records": 90,
            "rejected_records": 10
        },
        "appointments": {
            "total_records": 50,
            "accepted_records": 45,
            "rejected_records": 5
        }
    }

    scorecard = generate_scorecard(results)

    assert scorecard["summary"]["total_records"] == 150
    assert scorecard["summary"]["accepted_records"] == 135
    assert scorecard["summary"]["rejected_records"] == 15


def test_scorecard_calculates_percentages():
    results = {
        "patients": {
            "total_records": 100,
            "accepted_records": 80,
            "rejected_records": 20
        }
    }

    scorecard = generate_scorecard(results)

    assert scorecard["accepted_percentage"] == 80.0
    assert scorecard["rejected_percentage"] == 20.0


def test_critical_failure_blocks_publication():
    results = {
        "patients": {
            "total_records": 10,
            "accepted_records": 8,
            "rejected_records": 2,
            "critical_count": 1,
            "quality_status": "FAILED"
        }
    }

    scorecard = generate_scorecard(results)

    assert scorecard["overall_quality_status"] == "FAILED"
    assert scorecard["publication_allowed"] is False


def test_additional_counts_are_aggregated():
    results = {
        "patients": {
            "total_records": 10,
            "accepted_records": 9,
            "rejected_records": 1
        }
    }

    extra = {
        "patients": {
            "duplicates": 2,
            "unresolved": 1,
            "late_arriving": 3
        }
    }

    scorecard = generate_scorecard(results, additional_counts=extra)

    assert scorecard["summary"]["duplicates"] == 2
    assert scorecard["summary"]["unresolved"] == 1
    assert scorecard["summary"]["late_arriving"] == 3


def test_inconsistent_counts_raise_error():
    results = {
        "patients": {
            "total_records": 10,
            "accepted_records": 8,
            "rejected_records": 1
        }
    }

    with pytest.raises(ValueError):
        generate_scorecard(results)


def test_empty_dataset_results_raise_error():
    with pytest.raises(ValueError):
        generate_scorecard({})


def test_negative_counts_raise_error():
    results = {
        "patients": {
            "total_records": 10,
            "accepted_records": -1,
            "rejected_records": 11
        }
    }

    with pytest.raises(ValueError):
        generate_scorecard(results)


def test_missing_dataset_fields_raise_error():
    results = {
        "patients": {
            "total_records": 10
        }
    }

    with pytest.raises(ValueError):
        generate_scorecard(results)
