from decimal import Decimal

import pandas as pd
import pytest

from src.etl.transform import (
    as_date,
    as_decimal,
    as_boolean,
    derive_doctors,
    resolve_key,
    transform_dataset,
    transform_record,
)


def test_date_conversion():
    assert str(as_date("2026-03-30 10:23:00")) == "2026-03-30"


def test_decimal_precision():
    assert as_decimal("1183.25") == Decimal("1183.25")


def test_boolean_conversion():
    assert as_boolean("1") is True
    assert as_boolean("0") is False


def test_null_conversion():
    assert as_decimal(pd.NA) is None


def test_foreign_key_resolution():
    lookup = {"visit": {"VIS001": 100}}
    assert resolve_key(lookup, "visit", "VIS001") == 100


def test_missing_required_foreign_key():
    with pytest.raises(ValueError):
        resolve_key({}, "visit", None)


def test_unresolved_foreign_key():
    with pytest.raises(ValueError):
        resolve_key({}, "visit", "INVALID")


def test_optional_foreign_key():
    assert resolve_key({}, "visit", None, False) is None


def test_multi_department_doctor():
    df = pd.DataFrame({
        "doctor_id": ["DOC001", "DOC001"],
        "department_id": ["DEP001", "DEP002"],
    })

    result = derive_doctors(df)

    assert len(result) == 1
    assert result.iloc[0]["department_id"] is None


def test_single_department_doctor():
    df = pd.DataFrame({
        "doctor_id": ["DOC001", "DOC001"],
        "department_id": ["DEP001", "DEP001"],
    })

    result = derive_doctors(df)

    assert result.iloc[0]["department_id"] == "DEP001"


def test_payment_transformation():
    record = {
        "payment_id": "PAY001",
        "bill_id": "BILL001",
        "amount": "1200.50",
        "transaction_reference": "TXN001",
    }

    result = transform_record(
        "payments",
        record,
        {"bill": {"BILL001": 10}},
    )

    assert result["bill_key"] == 10
    assert result["amount"] == Decimal("1200.50")


def test_pending_lab_result():
    result = transform_record(
        "lab_orders",
        {
            "lab_order_id": "LAB001",
            "visit_id": "VIS001",
            "result_ready_at": None,
        },
        {"visit": {"VIS001": 20}},
    )

    assert result["visit_key"] == 20
    assert result["result_ready_at"] is None


def test_invalid_record_rejection():
    df = pd.DataFrame([{
        "lab_order_id": "LAB001",
        "visit_id": "INVALID",
    }])

    accepted, rejected = transform_dataset(
        "lab_orders", df, {}
    )

    assert len(accepted) == 0
    assert len(rejected) == 1


def test_missing_business_key_rejection():
    df = pd.DataFrame([{
        "payment_id": None,
        "amount": "100",
    }])

    accepted, rejected = transform_dataset(
        "payments", df, {}
    )

    assert len(accepted) == 0
    assert len(rejected) == 1
