"""Execute CarePoint ETL from the command line."""

import argparse
import logging
from datetime import datetime
from pathlib import Path

import pandas as pd

from src.etl.database import get_engine
from src.etl.orchestrator import run_pipeline


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--mode",
        choices=["full", "incremental"],
        default="full",
    )

    parser.add_argument(
        "--source-dir",
        default="data/processed",
    )

    parser.add_argument("--batch-id")
    parser.add_argument("--datasets", nargs="+")
    parser.add_argument("--fail-dataset")

    args = parser.parse_args()

    Path("logs/etl").mkdir(parents=True, exist_ok=True)
    Path("reports/etl").mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.FileHandler("logs/etl/pipeline.log"),
            logging.StreamHandler(),
        ],
    )

    engine = get_engine()

    try:
        results = run_pipeline(
            engine,
            source_dir=args.source_dir,
            mode=args.mode,
            datasets=args.datasets,
            batch_id=args.batch_id,
            fail_dataset=args.fail_dataset,
        )

        df = pd.DataFrame(results)

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        report = (
            f"reports/etl/{args.mode}_{timestamp}.csv"
        )

        df.to_csv(report, index=False)

        columns = [
            "source_name",
            "rows_read",
            "inserted",
            "updated",
            "unchanged",
            "rejected",
            "status",
        ]

        print("\n" + "=" * 90)
        print("CAREPOINT ETL EXECUTION SUMMARY")
        print("=" * 90)
        print(df[columns].to_string(index=False))

        print("\nTOTALS")

        for column in columns[1:-1]:
            print(f"{column:20}: {df[column].sum():,}")

        print("Report:", report)
        print("PIPELINE EXECUTION: COMPLETED")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
