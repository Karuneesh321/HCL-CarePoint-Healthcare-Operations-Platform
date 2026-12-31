
"""CarePoint patient journey and financial reconciliation."""

from __future__ import annotations

import pandas as pd


def reconcile_pharmacy(
    prescriptions: pd.DataFrame,
    dispensing: pd.DataFrame,
) -> pd.DataFrame:
    """Compare prescribed quantities with successful dispensing records."""

    required_prescription = {
        "prescription_id", "prescribed_quantity"
    }
    required_dispensing = {
        "prescription_id", "dispensed_quantity", "dispense_status"
    }

    if not required_prescription.issubset(prescriptions.columns):
        raise ValueError("Prescription dataset is missing required columns.")

    if not required_dispensing.issubset(dispensing.columns):
        raise ValueError("Dispensing dataset is missing required columns.")

    prescribed = prescriptions[
        ["prescription_id", "prescribed_quantity"]
    ].copy()

    prescribed["prescribed_quantity"] = pd.to_numeric(
        prescribed["prescribed_quantity"], errors="coerce"
    )

    successful = dispensing[
        dispensing["dispense_status"].astype(str).str.upper()
        == "DISPENSED"
    ].copy()

    successful["dispensed_quantity"] = pd.to_numeric(
        successful["dispensed_quantity"], errors="coerce"
    )

    dispensed = (
        successful.groupby("prescription_id", as_index=False)
        ["dispensed_quantity"].sum()
    )

    result = prescribed.merge(
        dispensed, on="prescription_id", how="left"
    )

    result["dispensed_quantity"] = (
        result["dispensed_quantity"].fillna(0)
    )

    result["quantity_difference"] = (
        result["prescribed_quantity"]
        - result["dispensed_quantity"]
    )

    result["reconciliation_status"] = "MATCHED"

    result.loc[
        result["dispensed_quantity"] < result["prescribed_quantity"],
        "reconciliation_status"
    ] = "UNDER_DISPENSED"

    result.loc[
        result["dispensed_quantity"] > result["prescribed_quantity"],
        "reconciliation_status"
    ] = "OVER_DISPENSED"

    result.loc[
        result["prescribed_quantity"].isna(),
        "reconciliation_status"
    ] = "INVALID_PRESCRIPTION_QUANTITY"

    return result


def reconcile_billing(
    bills: pd.DataFrame,
    payments: pd.DataFrame,
) -> pd.DataFrame:
    """Compare current bill amounts with successful payment totals."""

    required_bills = {"bill_id", "net_amount"}
    required_payments = {
        "bill_id", "amount", "payment_status"
    }

    if not required_bills.issubset(bills.columns):
        raise ValueError("Bill dataset is missing required columns.")

    if not required_payments.issubset(payments.columns):
        raise ValueError("Payment dataset is missing required columns.")

    bill_data = bills[["bill_id", "net_amount"]].copy()

    bill_data["net_amount"] = pd.to_numeric(
        bill_data["net_amount"], errors="coerce"
    )

    successful = payments[
        payments["payment_status"].astype(str).str.upper()
        == "SUCCESS"
    ].copy()

    successful["amount"] = pd.to_numeric(
        successful["amount"], errors="coerce"
    )

    paid = (
        successful.groupby("bill_id", as_index=False)["amount"]
        .sum()
        .rename(columns={"amount": "successful_paid_amount"})
    )

    result = bill_data.merge(paid, on="bill_id", how="left")

    result["successful_paid_amount"] = (
        result["successful_paid_amount"].fillna(0)
    )

    result["outstanding_amount"] = (
        result["net_amount"] - result["successful_paid_amount"]
    )

    result["reconciliation_status"] = "FULLY_PAID"

    result.loc[
        result["successful_paid_amount"] == 0,
        "reconciliation_status"
    ] = "UNPAID"

    result.loc[
        (result["successful_paid_amount"] > 0)
        & (result["outstanding_amount"] > 0),
        "reconciliation_status"
    ] = "PARTIALLY_PAID"

    result.loc[
        result["outstanding_amount"] < 0,
        "reconciliation_status"
    ] = "OVERPAID"

    result.loc[
        result["net_amount"].isna(),
        "reconciliation_status"
    ] = "INVALID_BILL_AMOUNT"

    return result


def detect_late_lab_results(
    lab_orders: pd.DataFrame,
    threshold_hours: int = 24,
) -> pd.DataFrame:
    """Identify lab results exceeding the configured turnaround time."""

    required = {
        "lab_order_id", "ordered_at", "result_ready_at"
    }

    if not required.issubset(lab_orders.columns):
        raise ValueError("Lab dataset is missing required columns.")

    if threshold_hours < 0:
        raise ValueError("Threshold must not be negative.")

    result = lab_orders.copy()

    result["ordered_at"] = pd.to_datetime(
        result["ordered_at"], errors="coerce"
    )

    result["result_ready_at"] = pd.to_datetime(
        result["result_ready_at"], errors="coerce"
    )

    result["turnaround_hours"] = (
        result["result_ready_at"] - result["ordered_at"]
    ).dt.total_seconds() / 3600

    result["lab_reconciliation_status"] = "WITHIN_THRESHOLD"

    result.loc[
        result["result_ready_at"].isna(),
        "lab_reconciliation_status"
    ] = "RESULT_PENDING"

    result.loc[
        result["turnaround_hours"] < 0,
        "lab_reconciliation_status"
    ] = "INVALID_CHRONOLOGY"

    result.loc[
        result["turnaround_hours"] > threshold_hours,
        "lab_reconciliation_status"
    ] = "LATE_RESULT"

    return result


def build_patient_journey(
    appointments: pd.DataFrame,
    visits: pd.DataFrame,
    lab_orders: pd.DataFrame,
    prescriptions: pd.DataFrame,
    admissions: pd.DataFrame,
) -> pd.DataFrame:
    """Build a visit-centred patient journey with operational counts."""

    required_appointments = {
        "appointment_id", "patient_id"
    }
    required_visits = {
        "visit_id", "appointment_id", "patient_id"
    }

    if not required_appointments.issubset(appointments.columns):
        raise ValueError("Appointment dataset is missing required columns.")

    if not required_visits.issubset(visits.columns):
        raise ValueError("Visit dataset is missing required columns.")

    journey = visits.merge(
        appointments[
            ["appointment_id", "patient_id"]
        ].rename(columns={"patient_id": "appointment_patient_id"}),
        on="appointment_id",
        how="left",
    )

    journey["patient_identity_match"] = (
        journey["patient_id"] == journey["appointment_patient_id"]
    )

    def count_by_visit(data: pd.DataFrame, id_column: str, name: str):
        if not {"visit_id", id_column}.issubset(data.columns):
            raise ValueError(f"{name} dataset is missing required columns.")

        return (
            data.groupby("visit_id")[id_column]
            .nunique()
            .rename(name)
        )

    journey = journey.join(
        count_by_visit(lab_orders, "lab_order_id", "lab_order_count"),
        on="visit_id",
    )

    journey = journey.join(
        count_by_visit(
            prescriptions, "prescription_id", "prescription_count"
        ),
        on="visit_id",
    )

    journey = journey.join(
        count_by_visit(admissions, "admission_id", "admission_count"),
        on="visit_id",
    )

    for column in [
        "lab_order_count",
        "prescription_count",
        "admission_count",
    ]:
        journey[column] = journey[column].fillna(0).astype(int)

    return journey
