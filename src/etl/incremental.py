"""Replay-safe incremental processing and watermark management."""

from sqlalchemy import text

INCREMENTAL_DATASETS = {
    "lab_orders": "result_ready_at",
    "payments": "payment_datetime",
}


def get_watermark(connection, source_name):
    return connection.execute(text("""
        SELECT last_processed_value
        FROM etl_watermark
        WHERE source_name = :source_name
    """), {
        "source_name": source_name,
    }).scalar_one_or_none()


def save_watermark(
    connection,
    source_name,
    value,
    run_id,
):
    connection.execute(text("""
        INSERT INTO etl_watermark (
            source_name,
            last_processed_value,
            last_successful_run_id
        )
        VALUES (
            :source_name,
            :value,
            :run_id
        )
        ON DUPLICATE KEY UPDATE
            last_processed_value = :value,
            last_successful_run_id = :run_id
    """), {
        "source_name": source_name,
        "value": value,
        "run_id": run_id,
    })


def calculate_watermark(
    dataset,
    dataframe,
    previous=None,
):
    column = INCREMENTAL_DATASETS.get(dataset)

    if column is None or column not in dataframe.columns:
        return previous

    values = dataframe[column].dropna()

    candidates = [
        str(value)
        for value in values
        if str(value).strip()
    ]

    if previous is not None:
        candidates.append(str(previous))

    return max(candidates) if candidates else None


def prepare_incremental(dataset, dataframe):
    """Retain late arrivals and historical corrections.

    Event timestamps are tracked for monitoring.
    Business-key comparison in the loader determines
    inserts, updates and unchanged records.
    """

    if dataset not in INCREMENTAL_DATASETS:
        raise ValueError(
            f"Incremental processing unsupported: {dataset}"
        )

    return dataframe.copy()


def is_incremental_dataset(dataset):
    return dataset in INCREMENTAL_DATASETS
