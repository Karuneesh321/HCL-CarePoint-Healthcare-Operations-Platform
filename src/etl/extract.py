"""Extract cleaned healthcare datasets without modifying source files."""

from pathlib import Path
import hashlib
import logging

import pandas as pd

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = {
    "patient_master": [
        "patient_id", "canonical_patient_key"
    ],
    "department_master": ["department_id"],
    "patient_cross_reference": [
        "source_system", "patient_id",
        "canonical_patient_key"
    ],
    "appointments": [
        "appointment_id", "patient_id",
        "department_id", "doctor_id"
    ],
    "visits": ["visit_id", "patient_id"],
    "lab_orders": ["lab_order_id", "visit_id"],
    "prescriptions": ["prescription_id", "visit_id"],
    "pharmacy_dispensing": [
        "dispense_id", "prescription_id"
    ],
    "bills": ["bill_id", "visit_id", "net_amount"],
    "payments": [
        "payment_id", "bill_id", "amount",
        "transaction_reference"
    ],
    "admissions_discharge": [
        "admission_id", "patient_id", "visit_id"
    ],
}


def file_checksum(file_path):
    digest = hashlib.sha256()

    with Path(file_path).open("rb") as source:
        for chunk in iter(lambda: source.read(65536), b""):
            digest.update(chunk)

    return digest.hexdigest()


def extract_dataset(dataset_name, source_dir="data/processed"):
    if dataset_name not in REQUIRED_COLUMNS:
        raise ValueError(f"Unknown dataset: {dataset_name}")

    path = Path(source_dir) / f"{dataset_name}.csv"

    if not path.is_file():
        raise FileNotFoundError(f"Source file missing: {path}")

    checksum = file_checksum(path)

    dataframe = pd.read_csv(
        path,
        dtype="string",
        keep_default_na=True,
    )

    missing = set(REQUIRED_COLUMNS[dataset_name]) - set(
        dataframe.columns
    )

    if missing:
        raise ValueError(
            f"{dataset_name}: Missing columns {sorted(missing)}"
        )

    metadata = {
        "source_name": dataset_name,
        "source_file": str(path),
        "rows_read": len(dataframe),
        "checksum": checksum,
    }

    logger.info(
        "Extracted %s: %d rows",
        dataset_name,
        len(dataframe),
    )

    return dataframe, metadata


def extract_all(source_dir="data/processed"):
    return {
        name: extract_dataset(name, source_dir)
        for name in REQUIRED_COLUMNS
    }
