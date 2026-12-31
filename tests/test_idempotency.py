import pytest

from src.etl import load


class FakeConnection:
    pass


def setup_fake_loader(monkeypatch, initial_records=None):
    state = dict(initial_records or {})

    monkeypatch.setattr(
        load,
        "get_existing_records",
        lambda connection, table: state,
    )

    def fake_insert(connection, table, record):
        keys = load.BUSINESS_KEYS[table]
        state[tuple(record[key] for key in keys)] = dict(record)

    def fake_update(connection, table, record):
        keys = load.BUSINESS_KEYS[table]
        state[tuple(record[key] for key in keys)] = dict(record)

    monkeypatch.setattr(load, "insert_record", fake_insert)
    monkeypatch.setattr(load, "update_record", fake_update)

    return state


def test_replaying_identical_records_is_idempotent(monkeypatch):
    state = setup_fake_loader(monkeypatch)
    connection = FakeConnection()

    records = [
        {"canonical_patient_id": "PAT001", "name": "Asha"}
    ]

    first_counts, _ = load.load_records(
        connection, "patient", records
    )
    second_counts, _ = load.load_records(
        connection, "patient", records
    )

    assert first_counts["inserted"] == 1
    assert second_counts["inserted"] == 0
    assert second_counts["unchanged"] == 1
    assert len(state) == 1


def test_changed_record_updates_existing_record(monkeypatch):
    state = setup_fake_loader(monkeypatch)
    connection = FakeConnection()

    original = {
        "canonical_patient_id": "PAT002",
        "name": "Asha",
    }
    changed = {
        "canonical_patient_id": "PAT002",
        "name": "Asha Patel",
    }

    load.load_records(connection, "patient", [original])
    counts, _ = load.load_records(
        connection, "patient", [changed]
    )

    assert counts["inserted"] == 0
    assert counts["updated"] == 1
    assert state[("PAT002",)]["name"] == "Asha Patel"


def test_duplicate_payment_reference_is_rejected(monkeypatch):
    existing = {
        ("PAY001",): {
            "payment_id": "PAY001",
            "transaction_reference": "TXN100",
        }
    }

    setup_fake_loader(monkeypatch, existing)
    connection = FakeConnection()

    records = [{
        "payment_id": "PAY002",
        "transaction_reference": "TXN100",
    }]

    counts, rejections = load.load_records(
        connection, "payment", records
    )

    assert counts["rejected"] == 1
    assert counts["inserted"] == 0
    assert rejections[0]["reason"] == "DUPLICATE_PAYMENT_REFERENCE"
