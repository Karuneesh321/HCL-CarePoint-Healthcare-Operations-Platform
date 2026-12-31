
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
REPORTS = ROOT / "reports" / "profiling"

REPORTS.mkdir(parents=True, exist_ok=True)

KEYS = {
    "patient_master": "patient_id",
    "appointments": "appointment_id",
    "visits": "visit_id",
    "lab_orders": "lab_order_id",
    "prescriptions": "prescription_id",
    "pharmacy_dispensing": "dispense_id",
    "bills": "bill_id",
    "payments": "payment_id",
    "admissions_discharge": "admission_id",
    "department_master": "department_id"
}


def profile_dataset(name, df):
    key = KEYS[name]

    columns = []

    for col in df.columns:
        columns.append({
            "column_name": col,
            "data_type": str(df[col].dtype),
            "null_count": int(df[col].isna().sum()),
            "null_percentage": round(
                df[col].isna().mean() * 100, 2
            ),
            "distinct_values": int(df[col].nunique())
        })

    return {
        "dataset": name,
        "total_records": len(df),
        "total_columns": len(df.columns),
        "duplicate_rows": int(df.duplicated().sum()),
        "duplicate_business_keys": int(
            df.duplicated(subset=[key]).sum()
        ),
        "business_key": key,
        "distinct_business_keys": int(df[key].nunique()),
        "missing_business_keys": int(df[key].isna().sum()),
        "columns": columns
    }


def main():
    reports = []
    summary = []
    column_details = []

    for name in KEYS:
        path = RAW / f"{name}.csv"

        if not path.exists():
            raise FileNotFoundError(path)

        df = pd.read_csv(path)
        report = profile_dataset(name, df)

        reports.append(report)

        summary.append({
            k: v for k, v in report.items()
            if k != "columns"
        })

        for column in report["columns"]:
            column_details.append({
                "dataset": name,
                **column
            })

        print(
            f"{name}: {len(df):,} rows | "
            f"Duplicates: {report['duplicate_rows']} | "
            f"Duplicate keys: "
            f"{report['duplicate_business_keys']}"
        )

    with open(
        REPORTS / "source_profiling_report.json",
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(reports, f, indent=4)

    pd.DataFrame(summary).to_csv(
        REPORTS / "profiling_summary.csv",
        index=False
    )

    pd.DataFrame(column_details).to_csv(
        REPORTS / "column_profiling.csv",
        index=False
    )

    print("\nSOURCE PROFILING COMPLETED")
    print(f"Datasets profiled: {len(reports)}")
    print(
        f"Total records: "
        f"{sum(r['total_records'] for r in reports):,}"
    )
    print(f"Reports saved to: {REPORTS}")


if __name__ == "__main__":
    main()
