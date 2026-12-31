
import pandas as pd

from src.validation.quality_checks import validate_dataframe


def test_inc01_patient_identity_collision():
    """Detect duplicate canonical patient identifiers."""

    patients = pd.DataFrame({
        "patient_id": ["P001", "P002", "P001"],
        "source_system": ["REGISTRATION", "REGISTRATION", "LEGACY"],
        "patient_name": ["Patient A", "Patient B", "Patient C"]
    })

    result = validate_dataframe(
        patients,
        required_columns=["patient_id"],
        duplicate_subset=["patient_id"]
    )

    assert result["rejected_records"] == 1
    assert "DUPLICATE_RECORD" in (
        result["rejected"].iloc[0]["rejection_reason"]
    )

    # Quarantined record does not enter accepted output.
    assert result["accepted"]["patient_id"].is_unique


def test_inc03_duplicate_payment_file():
    """Detect duplicate payment transaction IDs."""

    payments = pd.DataFrame({
        "payment_id": ["PAY001", "PAY002", "PAY001"],
        "amount": [1000, 1500, 1000],
        "status": ["SUCCESS", "SUCCESS", "SUCCESS"]
    })

    result = validate_dataframe(
        payments,
        required_columns=["payment_id", "amount"],
        duplicate_subset=["payment_id"]
    )

    assert result["accepted_records"] == 2
    assert result["rejected_records"] == 1
    assert result["accepted"]["payment_id"].is_unique


def test_inc04_prescription_mismatch():
    """Detect prescribed versus dispensed quantity mismatches."""

    prescriptions = pd.DataFrame({
        "prescription_id": ["RX001", "RX002", "RX003"],
        "prescribed_quantity": [10, 20, 15]
    })

    dispensing = pd.DataFrame({
        "prescription_id": ["RX001", "RX002", "RX003"],
        "dispensed_quantity": [10, 15, 18]
    })

    reconciliation = prescriptions.merge(
        dispensing,
        on="prescription_id",
        how="left",
        validate="one_to_one"
    )

    reconciliation["difference"] = (
        reconciliation["dispensed_quantity"]
        - reconciliation["prescribed_quantity"]
    )

    reconciliation["status"] = reconciliation["difference"].map(
        lambda value: (
            "MATCHED" if value == 0
            else "PARTIAL" if value < 0
            else "EXCESS"
        )
    )

    assert (reconciliation["status"] == "MATCHED").sum() == 1
    assert (reconciliation["status"] == "PARTIAL").sum() == 1
    assert (reconciliation["status"] == "EXCESS").sum() == 1


def test_inc07_invalid_timestamp_chronology():
    """Detect visits occurring before their appointments."""

    records = pd.DataFrame({
        "appointment_id": ["A001", "A002", "A003"],
        "appointment_time": [
            "2026-12-31 09:00:00",
            "2026-12-31 10:00:00",
            "2026-12-31 11:00:00"
        ],
        "visit_time": [
            "2026-12-31 09:30:00",
            "2026-12-31 09:45:00",
            "2026-12-31 11:30:00"
        ]
    })

    records["appointment_time"] = pd.to_datetime(
        records["appointment_time"]
    )

    records["visit_time"] = pd.to_datetime(
        records["visit_time"]
    )

    invalid = records[
        records["visit_time"] < records["appointment_time"]
    ]

    valid = records[
        records["visit_time"] >= records["appointment_time"]
    ]

    assert len(invalid) == 1
    assert invalid.iloc[0]["appointment_id"] == "A002"
    assert len(valid) == 2


def test_incident_rerun_does_not_modify_source():
    """Verify repeated duplicate validation preserves source data."""

    payments = pd.DataFrame({
        "payment_id": ["PAY001", "PAY002", "PAY001"]
    })

    original = payments.copy(deep=True)

    first = validate_dataframe(
        payments,
        duplicate_subset=["payment_id"]
    )

    second = validate_dataframe(
        payments,
        duplicate_subset=["payment_id"]
    )

    assert first["rejected_records"] == 1
    assert second["rejected_records"] == 1

    pd.testing.assert_frame_equal(payments, original)
