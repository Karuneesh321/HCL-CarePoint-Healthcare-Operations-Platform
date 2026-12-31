
import pandas as pd

from src.validation.referential_checks import (
    validate_primary_key,
    validate_foreign_key,
)


def test_patient_primary_key_is_unique():
    patients = pd.DataFrame({
        "patient_key": [1, 2, 3]
    })

    result = validate_primary_key(patients, "patient_key")

    assert result["status"] == "PASSED"
    assert result["accepted_records"] == 3
    assert result["rejected_records"] == 0


def test_duplicate_patient_primary_key_is_rejected():
    patients = pd.DataFrame({
        "patient_key": [1, 2, 2, 3]
    })

    result = validate_primary_key(patients, "patient_key")

    assert result["rejected_records"] == 1
    assert result["accepted_records"] == 3
    assert result["issues"][0]["reason_code"] == "DUPLICATE_PRIMARY_KEY"


def test_appointment_patient_foreign_key():
    patients = pd.DataFrame({
        "patient_key": [1, 2, 3]
    })

    appointments = pd.DataFrame({
        "appointment_key": [101, 102, 103],
        "patient_key": [1, 2, 5]
    })

    result = validate_foreign_key(
        appointments, patients, "patient_key", "patient_key"
    )

    assert result["rejected_records"] == 1
    assert result["accepted_records"] == 2
    assert result["issues"][0]["reason_code"] == "INVALID_FOREIGN_KEY"


def test_visit_patient_foreign_key():
    patients = pd.DataFrame({
        "patient_key": [1, 2]
    })

    visits = pd.DataFrame({
        "visit_key": [201, 202, 203],
        "patient_key": [1, 2, 9]
    })

    result = validate_foreign_key(
        visits, patients, "patient_key", "patient_key"
    )

    assert result["rejected_records"] == 1
    assert result["accepted_records"] == 2


def test_prescription_visit_foreign_key():
    visits = pd.DataFrame({
        "visit_key": [10, 20, 30]
    })

    prescriptions = pd.DataFrame({
        "prescription_key": [101, 102, 103],
        "visit_key": [10, 20, 99]
    })

    result = validate_foreign_key(
        prescriptions, visits, "visit_key", "visit_key"
    )

    assert result["rejected_records"] == 1
    assert result["accepted_records"] == 2


def test_payment_bill_foreign_key():
    bills = pd.DataFrame({
        "bill_key": [1, 2, 3]
    })

    payments = pd.DataFrame({
        "payment_key": [11, 12, 13],
        "bill_key": [1, 2, 8]
    })

    result = validate_foreign_key(
        payments, bills, "bill_key", "bill_key"
    )

    assert result["rejected_records"] == 1
    assert result["accepted_records"] == 2
