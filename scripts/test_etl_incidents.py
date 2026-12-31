"""Validate mandatory CarePoint ETL recovery incidents."""

from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
import json

import pandas as pd
from sqlalchemy import text

from src.etl.database import get_engine
from src.etl.orchestrator import run_pipeline
from src.etl.incremental import get_watermark

import os

SOURCE = Path(
    os.environ.get(
        "CAREPOINT_SOURCE_DIR",
        "data/processed",
    )
)
REPORT = Path("reports/etl/incident_validation.json")
results = []


def query(engine, sql, params=None):
    with engine.connect() as conn:
        return conn.execute(
            text(sql), params or {}
        ).scalar()


def watermark(engine, dataset):
    with engine.connect() as conn:
        return get_watermark(conn, dataset)


def payment_snapshot(engine):
    with engine.connect() as conn:
        row = conn.execute(text("""
            SELECT COUNT(*),
                   COALESCE(SUM(amount), 0),
                   COUNT(DISTINCT transaction_reference)
            FROM payment
        """)).one()

        return tuple(row)


def execute(engine, folder, dataset, batch, fail=None):
    return run_pipeline(
        engine,
        source_dir=str(folder),
        mode="incremental",
        datasets=[dataset],
        batch_id=batch,
        fail_dataset=fail,
    )[0]


def passed(incident, checks):
    results.append({
        "incident": incident,
        "status": "PASS",
        "checks": checks,
    })

    print(f"\n{incident}: PASS")

    for check in checks:
        print(f"  PASS - {check}")


def main():
    engine = get_engine()
    token = uuid4().hex[:8]

    try:
        with TemporaryDirectory() as directory:
            folder = Path(directory)

            labs = pd.read_csv(
                SOURCE / "lab_orders.csv",
                dtype="string",
            )

            payments = pd.read_csv(
                SOURCE / "payments.csv",
                dtype="string",
            )

            # INC-02: Historical laboratory correction
            print("\n===== INC-02: LATE LAB RESULT =====")

            row = labs.dropna(
                subset=["result_ready_at"]
            ).iloc[[0]].copy()

            lab_id = row.iloc[0]["lab_order_id"]

            original = row.copy()
            modified = row.copy()

            old_result = pd.Timestamp(
                row.iloc[0]["result_ready_at"]
            )

            new_result = old_result + pd.Timedelta(hours=1)

            modified.loc[:, "result_ready_at"] = (
                new_result.strftime("%Y-%m-%d %H:%M:%S")
            )

            before_count = query(
                engine, "SELECT COUNT(*) FROM lab_order"
            )

            before_watermark = watermark(
                engine, "lab_orders"
            )

            assert before_watermark is not None
            assert new_result < pd.Timestamp(before_watermark)

            modified.to_csv(
                folder / "lab_orders.csv", index=False
            )

            try:
                result = execute(
                    engine, folder, "lab_orders",
                    f"INC02_{token}"
                )

                assert result["updated"] == 1
                assert result["inserted"] == 0
                assert result["rejected"] == 0

                actual = query(engine, """
                    SELECT result_ready_at
                    FROM lab_order
                    WHERE lab_order_id = :id
                """, {"id": lab_id})

                assert pd.Timestamp(actual) == new_result

                assert query(
                    engine, "SELECT COUNT(*) FROM lab_order"
                ) == before_count

                assert watermark(
                    engine, "lab_orders"
                ) == before_watermark

                passed("INC-02", [
                    "Historical laboratory result updated",
                    "No duplicate laboratory records",
                    "Database value verified",
                    "Watermark unchanged",
                ])

            finally:
                original.to_csv(
                    folder / "lab_orders.csv", index=False
                )

                execute(
                    engine, folder, "lab_orders",
                    f"RESTORE02_{token}"
                )

            # INC-03: Duplicate payment file
            print("\n===== INC-03: DUPLICATE PAYMENT FILE =====")

            payments.to_csv(
                folder / "payments.csv", index=False
            )

            before = payment_snapshot(engine)

            first = execute(
                engine, folder, "payments",
                f"INC03_{token}"
            )

            second = execute(
                engine, folder, "payments",
                f"INC03_{token}"
            )

            after = payment_snapshot(engine)

            assert first["inserted"] == 0
            assert second["inserted"] == 0
            assert second["updated"] == 0
            assert second["rejected"] == 0
            assert second["unchanged"] == len(payments)
            assert before == after

            print("Payment records:", after[0])
            print("Payment amount total:", after[1])

            passed("INC-03", [
                "Duplicate payment file replayed",
                "Zero duplicate insertions",
                "All replayed payments unchanged",
                "Payment amount total unchanged",
                "Distinct transaction references unchanged",
            ])

            # INC-05: Failure after warehouse write
            print("\n===== INC-05: PARTIAL ETL FAILURE =====")

            original = labs.dropna(
                subset=["result_ready_at"]
            ).iloc[[0]].copy()

            modified = original.copy()
            lab_id = original.iloc[0]["lab_order_id"]

            original_time = pd.Timestamp(
                original.iloc[0]["result_ready_at"]
            )

            changed_time = (
                original_time + pd.Timedelta(hours=2)
            )

            modified.loc[:, "result_ready_at"] = (
                changed_time.strftime("%Y-%m-%d %H:%M:%S")
            )

            modified.to_csv(
                folder / "lab_orders.csv", index=False
            )

            before_watermark = watermark(
                engine, "lab_orders"
            )

            before_count = query(
                engine, "SELECT COUNT(*) FROM lab_order"
            )

            batch = f"INC05_{token}"

            try:
                try:
                    execute(
                        engine, folder, "lab_orders",
                        batch, fail="lab_orders"
                    )

                except RuntimeError as exc:
                    assert "INC-05" in str(exc)
                    print("Expected failure captured.")

                else:
                    raise AssertionError(
                        "Failure injection did not execute"
                    )

                actual = query(engine, """
                    SELECT result_ready_at
                    FROM lab_order
                    WHERE lab_order_id = :id
                """, {"id": lab_id})

                assert pd.Timestamp(actual) == original_time

                assert watermark(
                    engine, "lab_orders"
                ) == before_watermark

                failed = query(engine, """
                    SELECT COUNT(*)
                    FROM etl_run_control
                    WHERE batch_id LIKE :batch
                      AND execution_status = 'FAILED'
                """, {"batch": batch + "%"})

                assert failed == 1

                recovery = execute(
                    engine, folder, "lab_orders", batch
                )

                assert recovery["updated"] == 1
                assert recovery["inserted"] == 0
                assert recovery["rejected"] == 0

                actual = query(engine, """
                    SELECT result_ready_at
                    FROM lab_order
                    WHERE lab_order_id = :id
                """, {"id": lab_id})

                assert pd.Timestamp(actual) == changed_time

                replay = execute(
                    engine, folder, "lab_orders", batch
                )

                assert replay["unchanged"] == 1
                assert replay["inserted"] == 0
                assert replay["updated"] == 0

                assert query(
                    engine, "SELECT COUNT(*) FROM lab_order"
                ) == before_count

                passed("INC-05", [
                    "Injected failure captured",
                    "Warehouse transaction rolled back",
                    "Watermark preserved during failure",
                    "Durable FAILED run-control record",
                    "Restart completed successfully",
                    "Recovered database value verified",
                    "Recovery replay remained idempotent",
                ])

            finally:
                original.to_csv(
                    folder / "lab_orders.csv", index=False
                )

                execute(
                    engine, folder, "lab_orders",
                    f"RESTORE05_{token}"
                )

        REPORT.parent.mkdir(
            parents=True, exist_ok=True
        )

        REPORT.write_text(
            json.dumps(results, indent=2)
        )

        print("\n" + "=" * 65)
        print("CAREPOINT INCIDENT VALIDATION SUMMARY")
        print("=" * 65)

        for result in results:
            print(
                result["incident"],
                result["status"],
                f"({len(result['checks'])} checks)"
            )

        print("Incidents passed:", f"{len(results)}/3")
        print("Total checks:", sum(
            len(result["checks"])
            for result in results
        ))

        print("Report:", REPORT)
        print("BASELINE LAB RECORDS RESTORED")
        print("INCIDENT VALIDATION: PASS")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
