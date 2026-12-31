
from pathlib import Path
import json
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/raw"
CLEAN = ROOT / "data/processed"
QUARANTINE = ROOT / "data/quarantine"

KEYS = {
    "patient_master": "patient_id",
    "department_master": "department_id",
    "appointments": "appointment_id",
    "visits": "visit_id",
    "lab_orders": "lab_order_id",
    "prescriptions": "prescription_id",
    "pharmacy_dispensing": "dispense_id",
    "bills": "bill_id",
    "payments": "payment_id",
    "admissions_discharge": "admission_id"
}


def load(name):
    return pd.read_csv(CLEAN / f"{name}.csv")


@pytest.mark.parametrize("name", KEYS)
def test_source_exists(name):
    assert (RAW / f"{name}.csv").exists()


@pytest.mark.parametrize("name", KEYS)
def test_unique_primary_keys(name):
    df = load(name)
    key = KEYS[name]

    assert df[key].notna().all()
    assert df[key].is_unique


@pytest.mark.parametrize("name", KEYS)
def test_record_reconciliation(name):
    raw = pd.read_csv(RAW / f"{name}.csv")
    clean = load(name)

    rejected = pd.read_csv(
        QUARANTINE / f"{name}_quarantine.csv"
    )

    assert len(raw) == len(clean) + len(rejected)


def test_patient_identity_collision():
    df = pd.read_csv(
        QUARANTINE / "patient_master_unresolved.csv"
    )

    collisions = df[
        df["rejection_reason"] ==
        "PATIENT_IDENTITY_COLLISION"
    ]

    assert len(collisions) == 2
    assert collisions["source_system"].nunique() == 2

    patients = load("patient_master")

    assert "PAT000001" not in set(
        patients["patient_id"]
    )


def test_canonical_patient_mapping():
    mapping = load("patient_cross_reference")
    patients = load("patient_master")

    assert not mapping.duplicated(
        ["source_system", "patient_id"]
    ).any()

    assert mapping["canonical_patient_id"].isin(
        patients["patient_id"]
    ).all()

    assert patients["canonical_patient_key"].is_unique


def test_patient_alias_resolution():
    mapping = load("patient_cross_reference")

    aliases = mapping[
        mapping["patient_id"].str.startswith("ALIAS")
    ]

    assert len(aliases) == 10

    assert aliases["canonical_patient_key"].isin(
        mapping.loc[
            ~mapping["patient_id"].str.startswith("ALIAS"),
            "canonical_patient_key"
        ]
    ).all()


def test_patient_date_chronology():
    df = load("patient_master")

    assert (
        pd.to_datetime(df["dob"])
        <= pd.to_datetime(df["registration_date"])
    ).all()


def test_visit_chronology():
    df = load("visits")

    checkin = pd.to_datetime(df["checkin_time"])
    start = pd.to_datetime(df["consultation_start"])
    end = pd.to_datetime(df["consultation_end"])

    assert (checkin <= start).all()
    assert (start <= end).all()


def test_admission_chronology():
    df = load("admissions_discharge")
    df = df.dropna(subset=["discharged_at"])

    assert (
        pd.to_datetime(df["admitted_at"])
        <= pd.to_datetime(df["discharged_at"])
    ).all()


def test_invalid_visit_quarantine():
    df = pd.read_csv(
        QUARANTINE / "visits_quarantine.csv"
    )

    assert (
        df["rejection_reason"] ==
        "INVALID_CHRONOLOGY"
    ).sum() == 5


def test_invalid_admission_quarantine():
    df = pd.read_csv(
        QUARANTINE / "admissions_discharge_quarantine.csv"
    )

    assert (
        df["rejection_reason"] ==
        "INVALID_CHRONOLOGY"
    ).sum() == 5


REFERENCES = [
    ("appointments", "patient_id", "patient_master"),
    ("appointments", "department_id", "department_master"),
    ("visits", "patient_id", "patient_master"),
    ("visits", "appointment_id", "appointments"),
    ("visits", "department_id", "department_master"),
    ("lab_orders", "visit_id", "visits"),
    ("prescriptions", "visit_id", "visits"),
    ("pharmacy_dispensing", "prescription_id", "prescriptions"),
    ("bills", "visit_id", "visits"),
    ("payments", "bill_id", "bills"),
    ("admissions_discharge", "visit_id", "visits"),
    ("admissions_discharge", "patient_id", "patient_master")
]


@pytest.mark.parametrize(
    "child,column,parent", REFERENCES
)
def test_foreign_keys(child, column, parent):
    child_df = load(child)
    parent_df = load(parent)

    assert child_df[column].isin(
        parent_df[KEYS[parent]]
    ).all()


def test_payment_amounts():
    df = load("payments")

    assert df["amount"].notna().all()
    assert (df["amount"] >= 0).all()


def test_unique_payment_transactions():
    df = load("payments")

    assert df["transaction_reference"].notna().all()
    assert df["transaction_reference"].is_unique


def test_bill_calculation():
    df = load("bills")

    expected = (
        df["consultation_charge"]
        + df["lab_charge"]
        + df["pharmacy_charge"]
        - df["discount"]
    )

    assert (
        (df["net_amount"] - expected).abs() <= 0.01
    ).all()


def test_prescription_quantity():
    df = load("prescriptions")

    assert (df["prescribed_quantity"] > 0).all()


def test_dispensing_quantity():
    df = load("pharmacy_dispensing")

    assert (df["dispensed_quantity"] >= 0).all()


def test_pharmacy_medicine_match():
    pharmacy = load("pharmacy_dispensing")
    prescriptions = load("prescriptions")

    lookup = prescriptions.set_index(
        "prescription_id"
    )["medicine_code"]

    assert pharmacy["medicine_code"].eq(
        pharmacy["prescription_id"].map(lookup)
    ).all()


def test_overall_reconciliation():
    path = (
        ROOT / "reports/quality/"
        "cleaning_validation_report.json"
    )

    report = json.loads(path.read_text())

    assert report["datasets_processed"] == 10
    assert report["reconciliation_status"] == "PASSED"

    assert report["total_source"] == (
        report["total_clean"]
        + report["total_exceptions"]
    )

@pytest.mark.parametrize("name", KEYS)
def test_required_fields(name):
    from src.cleaning.clean_data import REQUIRED_FIELDS

    df = load(name)

    for field in REQUIRED_FIELDS[name]:
        assert df[field].notna().all(), field
        assert df[field].astype(str).str.strip().ne("").all()


def test_completed_lab_result_required():
    df = load("lab_orders")

    completed = df[df["lab_status"] == "COMPLETED"]

    assert completed["result_ready_at"].notna().all()


def test_discharged_timestamp_required():
    df = load("admissions_discharge")

    discharged = df[
        df["discharge_status"] == "DISCHARGED"
    ]

    assert discharged["discharged_at"].notna().all()


def test_missing_field_rejection():
    from src.cleaning.clean_data import reject, exceptions

    name = "test_missing_field"
    exceptions[name] = []

    try:
        df = pd.DataFrame({
            "patient_id": ["PAT001", None]
        })

        result = reject(
            df,
            df["patient_id"].isna(),
            "MISSING_REQUIRED_PATIENT_ID",
            name
        )

        assert len(result) == 1
        assert len(exceptions[name][0]) == 1
    finally:
        exceptions.pop(name, None)
