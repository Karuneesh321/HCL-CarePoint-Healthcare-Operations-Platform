"""Durable ETL execution tracking and audit records."""

from sqlalchemy import text


def start_run(engine, batch_id, source_name, rows_read):
    with engine.begin() as connection:
        result = connection.execute(text("""
            INSERT INTO etl_run_control (
                batch_id,
                source_name,
                execution_status,
                rows_read
            )
            VALUES (
                :batch_id,
                :source_name,
                'RUNNING',
                :rows_read
            )
        """), {
            "batch_id": batch_id,
            "source_name": source_name,
            "rows_read": rows_read,
        })

        return result.lastrowid


def finish_run(
    connection,
    run_id,
    status,
    counts,
    error_summary=None,
):
    connection.execute(text("""
        UPDATE etl_run_control
        SET end_time = CURRENT_TIMESTAMP,
            execution_status = :status,
            inserted_records = :inserted,
            updated_records = :updated,
            rejected_records = :rejected,
            error_summary = :error_summary
        WHERE run_id = :run_id
    """), {
        "run_id": run_id,
        "status": status,
        "inserted": counts.get("inserted", 0),
        "updated": counts.get("updated", 0),
        "rejected": counts.get("rejected", 0),
        "error_summary": error_summary,
    })


def record_audit(
    connection,
    run_id,
    table,
    operation,
    count,
    message=None,
):
    connection.execute(text("""
        INSERT INTO data_load_audit (
            run_id,
            target_table,
            operation_type,
            affected_records,
            audit_message
        )
        VALUES (
            :run_id,
            :table,
            :operation,
            :count,
            :message
        )
    """), {
        "run_id": run_id,
        "table": table,
        "operation": operation,
        "count": count,
        "message": message,
    })


def mark_failed(engine, run_id, error):
    with engine.begin() as connection:
        finish_run(
            connection,
            run_id,
            "FAILED",
            {},
            str(error)[:2000],
        )
