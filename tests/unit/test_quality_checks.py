
import pandas as pd
import pytest

from src.validation.quality_checks import validate_dataframe


def test_valid_records_are_accepted():
    df = pd.DataFrame({
        "patient_id": ["P001", "P002"],
        "status": ["ACTIVE", "ACTIVE"]
    })

    result = validate_dataframe(
        df,
        required_columns=["patient_id", "status"],
        duplicate_subset=["patient_id"],
        allowed_values={"status": ["ACTIVE", "INACTIVE"]}
    )

    assert result["accepted_records"] == 2
    assert result["rejected_records"] == 0
    assert result["quality_status"] == "PASSED"


def test_missing_required_value_is_rejected():
    df = pd.DataFrame({
        "patient_id": ["P001", None],
        "status": ["ACTIVE", "ACTIVE"]
    })

    result = validate_dataframe(
        df,
        required_columns=["patient_id", "status"]
    )

    assert result["accepted_records"] == 1
    assert result["rejected_records"] == 1
    assert result["quality_status"] == "FAILED"


def test_duplicate_patient_id_is_detected():
    df = pd.DataFrame({
        "patient_id": ["P001", "P001", "P002"]
    })

    result = validate_dataframe(
        df,
        required_columns=["patient_id"],
        duplicate_subset=["patient_id"]
    )

    assert result["rejected_records"] == 1
    assert result["accepted_records"] == 2


def test_invalid_status_is_rejected():
    df = pd.DataFrame({
        "patient_id": ["P001", "P002"],
        "status": ["ACTIVE", "UNKNOWN"]
    })

    result = validate_dataframe(
        df,
        required_columns=["patient_id", "status"],
        allowed_values={
            "status": ["ACTIVE", "INACTIVE"]
        }
    )

    assert result["rejected_records"] == 1
    assert result["accepted_records"] == 1


def test_missing_column_fails_validation():
    df = pd.DataFrame({
        "patient_id": ["P001"]
    })

    result = validate_dataframe(
        df,
        required_columns=["patient_id", "status"]
    )

    assert result["quality_status"] == "FAILED"
    assert result["accepted_records"] == 0


def test_original_dataframe_is_not_modified():
    df = pd.DataFrame({
        "patient_id": ["P001", "P001"]
    })

    original = df.copy(deep=True)

    validate_dataframe(
        df,
        required_columns=["patient_id"],
        duplicate_subset=["patient_id"]
    )

    pd.testing.assert_frame_equal(df, original)


def test_invalid_duplicate_column_raises_error():
    df = pd.DataFrame({
        "patient_id": ["P001"]
    })

    with pytest.raises(ValueError):
        validate_dataframe(
            df,
            duplicate_subset=["unknown_column"]
        )


def test_invalid_input_type_raises_error():
    with pytest.raises(TypeError):
        validate_dataframe(["P001"])
