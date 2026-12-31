import pandas as pd
import pytest

from src.etl.incremental import (
    calculate_watermark,
    prepare_incremental,
    is_incremental_dataset,
)


def test_lab_incremental_supported():
    assert is_incremental_dataset("lab_orders")


def test_payment_incremental_supported():
    assert is_incremental_dataset("payments")


def test_unsupported_dataset():
    assert not is_incremental_dataset("patient_master")


def test_lab_watermark():
    df = pd.DataFrame({
        "result_ready_at": [
            "2026-07-01 10:00:00",
            "2026-07-02 12:00:00",
        ]
    })

    assert calculate_watermark(
        "lab_orders", df
    ) == "2026-07-02 12:00:00"


def test_payment_watermark():
    df = pd.DataFrame({
        "payment_datetime": [
            "2026-07-01 10:00:00",
            "2026-07-03 12:00:00",
        ]
    })

    assert calculate_watermark(
        "payments", df
    ) == "2026-07-03 12:00:00"


def test_watermark_never_moves_backwards():
    df = pd.DataFrame({
        "result_ready_at": ["2026-06-01 10:00:00"]
    })

    assert calculate_watermark(
        "lab_orders",
        df,
        "2026-07-01 10:00:00",
    ) == "2026-07-01 10:00:00"


def test_pending_lab_results():
    df = pd.DataFrame({
        "result_ready_at": [None, None]
    })

    assert calculate_watermark(
        "lab_orders", df
    ) is None


def test_late_lab_result_preserved():
    df = pd.DataFrame({
        "lab_order_id": ["LAB001", "LAB002"],
        "result_ready_at": [
            "2026-01-01 10:00:00",
            "2026-07-01 10:00:00",
        ],
    })

    result = prepare_incremental("lab_orders", df)

    assert len(result) == 2
    assert "LAB001" in result.lab_order_id.values


def test_duplicate_payment_rows_preserved_for_loader():
    df = pd.DataFrame({
        "payment_id": ["PAY001", "PAY001"],
        "amount": ["100", "100"],
    })

    result = prepare_incremental("payments", df)

    assert len(result) == 2


def test_incremental_does_not_modify_source():
    df = pd.DataFrame({"payment_id": ["PAY001"]})

    result = prepare_incremental("payments", df)
    result.loc[0, "payment_id"] = "CHANGED"

    assert df.loc[0, "payment_id"] == "PAY001"


def test_invalid_incremental_dataset():
    with pytest.raises(ValueError):
        prepare_incremental(
            "patient_master",
            pd.DataFrame(),
        )
