"""CarePoint full and incremental ETL orchestration."""

import hashlib
import logging
from uuid import uuid4

from sqlalchemy import text

from src.etl.extract import extract_dataset
from src.etl.transform import (
    LOAD_ORDER,
    TABLE_MAPPING,
    derive_doctors,
    transform_dataset,
)
from src.etl.load import build_lookup, load_records
from src.etl.run_control import (
    start_run,
    finish_run,
    record_audit,
    mark_failed,
)
from src.etl.incremental import (
    INCREMENTAL_DATASETS,
    get_watermark,
    save_watermark,
    calculate_watermark,
    prepare_incremental,
)
from src.etl.staging import (
    stage_records,
    finalize_staging,
)

logger = logging.getLogger(__name__)


def process_dataset(
    engine,
    dataset,
    dataframe,
    batch_id,
    fail_after_load=False,
):
    table = (
        "doctor" if dataset == "doctors"
        else TABLE_MAPPING[dataset]
    )

    run_id = start_run(
        engine,
        batch_id,
        dataset,
        len(dataframe),
    )

    try:
        with engine.begin() as connection:
            stage_records(
                connection,
                batch_id,
                dataset,
                dataframe,
            )

            lookup = build_lookup(connection)

            records, transform_rejections = transform_dataset(
                dataset,
                dataframe,
                lookup,
                include_row_numbers=True,
            )

            counts, load_rejections = load_records(
                connection,
                table,
                records,
            )

            counts["rejected"] += len(transform_rejections)

            rejections = (
                transform_rejections + load_rejections
            )

            if fail_after_load:
                raise RuntimeError(
                    "INC-05: Injected partial-load failure"
                )

            finalize_staging(
                connection,
                batch_id,
                dataset,
                rejections,
            )

            if dataset in INCREMENTAL_DATASETS:
                previous = get_watermark(
                    connection,
                    dataset,
                )

                rejected_rows = {
                    item["row_number"]
                    for item in rejections
                }

                accepted_df = dataframe.iloc[
                    [
                        i for i in range(len(dataframe))
                        if i + 1 not in rejected_rows
                    ]
                ]

                watermark = calculate_watermark(
                    dataset,
                    accepted_df,
                    previous,
                )

                save_watermark(
                    connection,
                    dataset,
                    watermark,
                    run_id,
                )

            assert len(dataframe) == sum(counts.values()), (
                f"Reconciliation failed for {dataset}"
            )

            for operation, count in counts.items():
                record_audit(
                    connection,
                    run_id,
                    table,
                    operation.upper(),
                    count,
                )

            status = (
                "SUCCESS_WITH_REJECTIONS"
                if counts["rejected"]
                else "SUCCESS"
            )

            finish_run(
                connection,
                run_id,
                status,
                counts,
            )

        result = {
            "run_id": run_id,
            "batch_id": batch_id,
            "source_name": dataset,
            "target_table": table,
            "rows_read": len(dataframe),
            **counts,
            "status": status,
        }

        logger.info("ETL completed: %s", result)

        return result

    except Exception as exc:
        mark_failed(engine, run_id, exc)
        logger.exception("ETL failed: %s", dataset)
        raise


def run_pipeline(
    engine,
    source_dir="data/processed",
    mode="full",
    datasets=None,
    batch_id=None,
    fail_dataset=None,
):
    if mode not in {"full", "incremental"}:
        raise ValueError(f"Invalid mode: {mode}")

    batch_id = batch_id or f"{mode.upper()}_{uuid4().hex}"

    if datasets is None:
        datasets = (
            LOAD_ORDER if mode == "full"
            else list(INCREMENTAL_DATASETS)
        )

    results = []

    # Serialise cooperating ETL pipeline executions.
    with engine.connect() as lock_connection:
        acquired = lock_connection.execute(text(
            "SELECT GET_LOCK('carepoint_etl_pipeline', 30)"
        )).scalar()

        if acquired != 1:
            raise RuntimeError("Another ETL execution is active")

        try:
            for dataset in datasets:
                if dataset == "doctors":
                    appointments, metadata = extract_dataset(
                        "appointments",
                        source_dir,
                    )

                    dataframe = derive_doctors(appointments)

                    checksum = hashlib.sha256(
                        dataframe.to_csv(index=False).encode()
                    ).hexdigest()

                else:
                    dataframe, metadata = extract_dataset(
                        dataset,
                        source_dir,
                    )

                    checksum = metadata["checksum"]

                if mode == "incremental":
                    dataframe = prepare_incremental(
                        dataset,
                        dataframe,
                    )

                # Content-specific staging identity prevents
                # different source versions overwriting each other.
                source_batch = (
                    f"{batch_id[:30]}_{checksum}"
                )

                result = process_dataset(
                    engine,
                    dataset,
                    dataframe,
                    source_batch,
                    fail_after_load=(
                        dataset == fail_dataset
                    ),
                )

                results.append(result)

        finally:
            lock_connection.execute(text(
                "SELECT RELEASE_LOCK('carepoint_etl_pipeline')"
            ))

    return results
