"""Persist source records and ETL rejection evidence."""

import json

import pandas as pd
from sqlalchemy import text


def serialize_record(record):
    return json.dumps({
        key: None if pd.isna(value) else value
        for key, value in record.items()
    }, default=str)


def stage_records(
    connection,
    batch_id,
    source_name,
    dataframe,
):
    rows = []

    for index, record in enumerate(
        dataframe.to_dict("records"), start=1
    ):
        source_system = record.get("source_system")

        if pd.isna(source_system):
            source_system = None

        rows.append({
            "batch_id": batch_id,
            "source_name": source_name,
            "source_system": source_system,
            "source_record_id": str(index),
            "source_payload": serialize_record(record),
        })

    if not rows:
        return 0

    connection.execute(text("""
        INSERT INTO staging_records (
            batch_id,
            source_name,
            source_system,
            source_record_id,
            source_payload
        )
        VALUES (
            :batch_id,
            :source_name,
            :source_system,
            :source_record_id,
            :source_payload
        )
        ON DUPLICATE KEY UPDATE
            source_payload = VALUES(source_payload),
            record_status = 'PENDING',
            rejection_reason = NULL,
            processed_at = NULL
    """), rows)

    return len(rows)


def finalize_staging(
    connection,
    batch_id,
    source_name,
    rejections,
):
    connection.execute(text("""
        UPDATE staging_records
        SET record_status = 'ACCEPTED',
            processed_at = CURRENT_TIMESTAMP
        WHERE batch_id = :batch_id
          AND source_name = :source_name
    """), {
        "batch_id": batch_id,
        "source_name": source_name,
    })

    for rejection in rejections:
        connection.execute(text("""
            UPDATE staging_records
            SET record_status = 'REJECTED',
                rejection_reason = :reason,
                processed_at = CURRENT_TIMESTAMP
            WHERE batch_id = :batch_id
              AND source_name = :source_name
              AND source_record_id = :row_number
        """), {
            "batch_id": batch_id,
            "source_name": source_name,
            "row_number": str(rejection["row_number"]),
            "reason": rejection["reason"][:500],
        })
