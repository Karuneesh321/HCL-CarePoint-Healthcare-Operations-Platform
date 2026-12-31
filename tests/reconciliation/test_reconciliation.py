
import pandas as pd

from src.reconciliation.reconcile import (
    reconcile_pharmacy,
    reconcile_billing,
    detect_late_lab_results,
)


def test_pharmacy_reconciliation():
    prescriptions = pd.DataFrame([
        {
            "prescription_id": "P1",
            "visit_id": "V1",
            "medicine_code": "MED1",
            "prescribed_quantity": 10,
        },
        {
            "prescription_id": "P2",
            "visit_id": "V1",
            "medicine_code": "MED2",
            "prescribed_quantity": 5,
        },
    ])

    dispensing = pd.DataFrame([
        {
            "dispense_id": "D1",
            "prescription_id": "P1",
            "medicine_code": "MED1",
            "dispensed_quantity": 10,
            "dispense_status": "DISPENSED",
        },
        {
            "dispense_id": "D2",
            "prescription_id": "P2",
            "medicine_code": "MED2",
            "dispensed_quantity": 3,
            "dispense_status": "DISPENSED",
        },
    ])

    result = reconcile_pharmacy(prescriptions, dispensing)
    statuses = result.set_index("prescription_id")["reconciliation_status"]

    assert statuses["P1"] == "MATCHED"
    assert statuses["P2"] == "UNDER_DISPENSED"


def test_billing_reconciliation():
    bills = pd.DataFrame([
        {"bill_id": "B1", "net_amount": 1000},
        {"bill_id": "B2", "net_amount": 1000},
        {"bill_id": "B3", "net_amount": 1000},
    ])

    payments = pd.DataFrame([
        {
            "payment_id": "PAY1",
            "bill_id": "B1",
            "amount": 1000,
            "payment_status": "SUCCESS",
        },
        {
            "payment_id": "PAY2",
            "bill_id": "B2",
            "amount": 500,
            "payment_status": "SUCCESS",
        },
    ])

    result = reconcile_billing(bills, payments)
    statuses = result.set_index("bill_id")["reconciliation_status"]

    assert statuses["B1"] == "FULLY_PAID"
    assert statuses["B2"] == "PARTIALLY_PAID"
    assert statuses["B3"] == "UNPAID"


def test_late_lab_result_detection():
    lab_orders = pd.DataFrame([
        {
            "lab_order_id": "L1",
            "ordered_at": "2026-12-30 09:00:00",
            "result_ready_at": "2026-12-30 12:00:00",
        },
        {
            "lab_order_id": "L2",
            "ordered_at": "2026-12-30 09:00:00",
            "result_ready_at": "2026-12-31 12:00:00",
        },
        {
            "lab_order_id": "L3",
            "ordered_at": "2026-12-30 09:00:00",
            "result_ready_at": None,
        },
    ])

    result = detect_late_lab_results(lab_orders, threshold_hours=24)
    statuses = result.set_index("lab_order_id")["lab_reconciliation_status"]

    assert statuses["L1"] == "WITHIN_THRESHOLD"
    assert statuses["L2"] == "LATE_RESULT"
    assert statuses["L3"] == "RESULT_PENDING"
