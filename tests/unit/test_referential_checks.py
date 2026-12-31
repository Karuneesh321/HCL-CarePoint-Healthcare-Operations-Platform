
import pandas as pd
import pytest

from src.validation.referential_checks import (
    validate_primary_key,
    validate_foreign_key
)


def test_primary_key_valid_records():
    df = pd.DataFrame({
        "patient_id": ["P001", "P002", "P003"]
    })

    result = validate_primary_key(df, "patient_id")

    assert result["accepted_records"] == 3
    assert result["rejected_records"] == 0
    assert result["status"] == "PASSED"


def test_primary_key_detects_duplicates():
    df = pd.DataFrame({
        "patient_id": ["P001", "P001", "P002"]
    })

    result = validate_primary_key(df, "patient_id")

    assert result["accepted_records"] == 2
    assert result["rejected_records"] == 1
    assert result["status"] == "FAILED"


def test_primary_key_detects_null_values():
    df = pd.DataFrame({
        "patient_id": ["P001", None, "P003"]
    })

    result = validate_primary_key(df, "patient_id")

    assert result["rejected_records"] == 1
    assert result["accepted_records"] == 2


def test_foreign_key_valid_records():
    patients = pd.DataFrame({
        "patient_id": ["P001", "P002"]
    })

    appointments = pd.DataFrame({
        "appointment_id": ["A001", "A002"],
        "patient_id": ["P001", "P002"]
    })

    result = validate_foreign_key(
        appointments, patients, "patient_id", "patient_id"
    )

    assert result["accepted_records"] == 2
    assert result["rejected_records"] == 0
    assert result["status"] == "PASSED"


def test_foreign_key_detects_orphan_records():
    patients = pd.DataFrame({
        "patient_id": ["P001", "P002"]
    })

    appointments = pd.DataFrame({
        "appointment_id": ["A001", "A002"],
        "patient_id": ["P001", "P999"]
    })

    result = validate_foreign_key(
        appointments, patients, "patient_id", "patient_id"
    )

    assert result["accepted_records"] == 1
    assert result["rejected_records"] == 1
    assert result["status"] == "FAILED"


def test_foreign_key_detects_missing_references():
    patients = pd.DataFrame({
        "patient_id": ["P001"]
    })

    appointments = pd.DataFrame({
        "patient_id": ["P001", None]
    })

    result = validate_foreign_key(
        appointments, patients, "patient_id", "patient_id"
    )

    assert result["rejected_records"] == 1


def test_missing_primary_key_column_raises_error():
    df = pd.DataFrame({"id": [1, 2]})

    with pytest.raises(ValueError):
        validate_primary_key(df, "patient_id")


def test_missing_foreign_key_column_raises_error():
    child = pd.DataFrame({"id": [1]})
    parent = pd.DataFrame({"patient_id": ["P001"]})

    with pytest.raises(ValueError):
        validate_foreign_key(
            child, parent, "patient_id", "patient_id"
        )
