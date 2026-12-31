
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
QUARANTINE = ROOT / "data" / "quarantine"
REPORTS = ROOT / "reports" / "quality"

for folder in [PROCESSED, QUARANTINE, REPORTS]:
    folder.mkdir(parents=True, exist_ok=True)

KEYS = {
    "department_master": "department_id",
    "patient_master": "patient_id",
    "appointments": "appointment_id",
    "visits": "visit_id",
    "lab_orders": "lab_order_id",
    "prescriptions": "prescription_id",
    "pharmacy_dispensing": "dispense_id",
    "bills": "bill_id",
    "payments": "payment_id",
    "admissions_discharge": "admission_id"
}

STATUSES = {
    "status": ["COMPLETED", "CANCELLED", "NO_SHOW"],
    "visit_status": ["COMPLETED"],
    "lab_status": ["COMPLETED", "PENDING"],
    "prescription_status": ["ACTIVE"],
    "dispense_status": ["DISPENSED"],
    "bill_status": ["ISSUED"],
    "payment_status": ["SUCCESS", "FAILED"],
    "discharge_status": ["ADMITTED", "DISCHARGED"]
}

REQUIRED_FIELDS = {
    "department_master": [
        "department_id", "department_name",
        "department_type", "active_flag"
    ],
    "patient_master": [
        "patient_id", "name_token", "dob",
        "gender_code", "phone_token",
        "registration_date", "updated_at",
        "source_system"
    ],
    "appointments": [
        "appointment_id", "patient_id",
        "department_id", "doctor_id",
        "appointment_datetime", "status",
        "source_system"
    ],
    "visits": [
        "visit_id", "appointment_id", "patient_id",
        "department_id", "checkin_time",
        "consultation_start", "consultation_end",
        "visit_status"
    ],
    "lab_orders": [
        "lab_order_id", "visit_id", "test_code",
        "ordered_at", "sample_collected_at",
        "lab_status"
    ],
    "prescriptions": [
        "prescription_id", "visit_id",
        "medicine_code", "prescribed_quantity",
        "prescribed_at", "prescription_status"
    ],
    "pharmacy_dispensing": [
        "dispense_id", "prescription_id",
        "medicine_code", "dispensed_quantity",
        "dispensed_at", "dispense_status"
    ],
    "bills": [
        "bill_id", "visit_id", "bill_date",
        "consultation_charge", "lab_charge",
        "pharmacy_charge", "discount",
        "net_amount", "bill_status"
    ],
    "payments": [
        "payment_id", "bill_id", "payment_datetime",
        "amount", "payment_mode", "payment_status",
        "transaction_reference"
    ],
    "admissions_discharge": [
        "admission_id", "patient_id", "visit_id",
        "ward_id", "admitted_at", "discharge_status"
    ]
}

DATE_COLUMNS = {
    "dob", "registration_date", "updated_at",
    "appointment_datetime", "checkin_time",
    "consultation_start", "consultation_end",
    "ordered_at", "sample_collected_at",
    "result_ready_at", "prescribed_at",
    "dispensed_at", "bill_date", "payment_datetime",
    "admitted_at", "discharged_at"
}

cleaned = {}
summary = []
exceptions = {}
findings = []


def reject(df, mask, reason, dataset):
    mask = mask.fillna(False)

    rejected = df.loc[mask].copy()

    if not rejected.empty:
        rejected["rejection_reason"] = reason

        rejected["record_classification"] = (
            "UNRESOLVED"
            if reason == "PATIENT_IDENTITY_COLLISION"
            else "REJECTED"
        )

        exceptions[dataset].append(rejected)

    return df.loc[~mask].copy()


def standardise(df):
    df = df.copy()

    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    for col in df.columns:
        if pd.api.types.is_object_dtype(df[col]) or \
           pd.api.types.is_string_dtype(df[col]):
            df[col] = df[col].astype("string").str.strip()

        if (
            col.endswith("_id")
            or col.endswith("_code")
            or col.endswith("_status")
            or col in [
                "status", "source_system",
                "payment_mode", "transaction_reference",
                "name_token", "phone_token"
            ]
        ):
            df[col] = df[col].astype("string").str.upper()

        if col in DATE_COLUMNS:
            original = df[col].copy()

            df[col] = pd.to_datetime(
                df[col], errors="coerce", format="mixed"
            )

            df[f"_invalid_{col}"] = (
                original.notna() & df[col].isna()
            )

    return df


def foreign_key(df, column, parent, parent_key, dataset):
    valid = set(cleaned[parent][parent_key].dropna())

    return reject(
        df,
        ~df[column].isin(valid),
        f"INVALID_{column.upper()}",
        dataset
    )


def chronology(df, earlier, later, dataset):
    return reject(
        df,
        df[earlier].notna()
        & df[later].notna()
        & (df[later] < df[earlier]),
        "INVALID_CHRONOLOGY",
        dataset
    )


def resolve_patients(df):
    dataset = "patient_master"

    df["gender_code"] = df["gender_code"].replace({
        "FEMALE": "F",
        "MALE": "M",
        "OTHER": "O"
    })

    df = reject(
        df,
        df["dob"].isna()
        | df["registration_date"].isna(),
        "MISSING_PATIENT_DATE",
        dataset
    )

    df = chronology(
        df, "dob", "registration_date", dataset
    )

    df = reject(
        df,
        ~df["gender_code"].isin(["M", "F", "O"]),
        "INVALID_GENDER_CODE",
        dataset
    )

    df = reject(
        df,
        df["source_system"].isna(),
        "MISSING_SOURCE_SYSTEM",
        dataset
    )

    identity = ["name_token", "dob", "phone_token"]

    # Never merge based on name alone.
    df = reject(
        df,
        df[identity].isna().any(axis=1),
        "INSUFFICIENT_IDENTITY_ATTRIBUTES",
        dataset
    )

    # Detect reused patient IDs with conflicting identities.
    conflicting = (
        df.groupby("patient_id")[identity]
        .nunique()
        .gt(1)
        .any(axis=1)
    )

    collision_ids = set(
        conflicting[conflicting].index
    )

    df = reject(
        df,
        df["patient_id"].isin(collision_ids),
        "PATIENT_IDENTITY_COLLISION",
        dataset
    )

    # Deterministic matching using all three identity fields.
    df = df.sort_values(
        ["patient_id", "source_system"],
        kind="stable"
    ).copy()

    df["canonical_patient_key"] = (
        df.groupby(identity, sort=True)
        .ngroup()
        .add(1)
        .map(lambda x: f"CP{x:06d}")
    )

    df["canonical_patient_id"] = (
        df.groupby("canonical_patient_key")["patient_id"]
        .transform("min")
    )

    mapping = df[[
        "source_system",
        "patient_id",
        "canonical_patient_key",
        "canonical_patient_id"
    ]].drop_duplicates()

    mapping.to_csv(
        PROCESSED / "patient_cross_reference.csv",
        index=False
    )

    # Retain one canonical master record per identity.
    df = reject(
        df,
        df.duplicated(
            subset=["canonical_patient_key"],
            keep="first"
        ),
        "RESOLVED_PATIENT_ALIAS",
        dataset
    )

    return df, mapping


def map_patient(df, mapping, dataset):
    lookup = (
        mapping.drop_duplicates("patient_id")
        .set_index("patient_id")["canonical_patient_id"]
    )

    df["source_patient_id"] = df["patient_id"]

    df["patient_id"] = df["patient_id"].map(lookup)

    df = reject(
        df,
        df["patient_id"].isna(),
        "UNKNOWN_OR_UNRESOLVED_PATIENT",
        dataset
    )

    return df


def process_dataset(name, mapping=None):
    original = pd.read_csv(RAW / f"{name}.csv")
    exceptions[name] = []

    df = standardise(original)
    key = KEYS[name]

    invalid_dates = [
        col for col in df.columns
        if col.startswith("_invalid_")
    ]

    if invalid_dates:
        df = reject(
            df,
            df[invalid_dates].any(axis=1),
            "INVALID_DATE_FORMAT",
            name
        )

        df = df.drop(columns=invalid_dates)

    df = reject(
        df,
        df[key].isna() | df[key].eq(""),
        "MISSING_PRIMARY_KEY",
        name
    )

    df = reject(
        df,
        df.duplicated(keep="first"),
        "DUPLICATE_RECORD",
        name
    )

    if name != "patient_master":
        df = reject(
            df,
            df.duplicated(subset=[key], keep=False),
            "CONFLICTING_BUSINESS_KEY",
            name
        )

    for column, allowed in STATUSES.items():
        if column in df.columns:
            df = reject(
                df,
                ~df[column].isin(allowed),
                "INVALID_STATUS",
                name
            )

    for field in REQUIRED_FIELDS[name]:
        df = reject(
            df,
            df[field].isna()
            | df[field].astype("string").str.strip().eq(""),
            f"MISSING_REQUIRED_{field.upper()}",
            name
        )

    if name == "lab_orders":
        df = reject(
            df,
            df["lab_status"].eq("COMPLETED")
            & df["result_ready_at"].isna(),
            "MISSING_COMPLETED_LAB_RESULT",
            name
        )

    if name == "admissions_discharge":
        df = reject(
            df,
            df["discharge_status"].eq("DISCHARGED")
            & df["discharged_at"].isna(),
            "MISSING_DISCHARGE_TIMESTAMP",
            name
        )


    if name == "patient_master":
        df, mapping = resolve_patients(df)

    if name in [
        "appointments", "visits",
        "admissions_discharge"
    ]:
        df = map_patient(df, mapping, name)

    if name in ["appointments", "visits"]:
        active = cleaned["department_master"]

        valid_departments = set(
            active.loc[
                active["active_flag"] == 1,
                "department_id"
            ]
        )

        df = reject(
            df,
            ~df["department_id"].isin(valid_departments),
            "INVALID_OR_INACTIVE_DEPARTMENT",
            name
        )

    if name == "visits":
        df = foreign_key(
            df, "appointment_id",
            "appointments", "appointment_id", name
        )

        df = chronology(
            df, "checkin_time",
            "consultation_start", name
        )

        df = chronology(
            df, "consultation_start",
            "consultation_end", name
        )

        appointment_lookup = (
            cleaned["appointments"]
            .set_index("appointment_id")
        )

        df = reject(
            df,
            df["patient_id"].ne(
                df["appointment_id"].map(
                    appointment_lookup["patient_id"]
                )
            )
            | df["department_id"].ne(
                df["appointment_id"].map(
                    appointment_lookup["department_id"]
                )
            ),
            "APPOINTMENT_VISIT_MISMATCH",
            name
        )

    if name in [
        "lab_orders", "prescriptions",
        "bills", "admissions_discharge"
    ]:
        df = foreign_key(
            df, "visit_id", "visits", "visit_id", name
        )

    if name == "lab_orders":
        df = chronology(
            df, "ordered_at",
            "sample_collected_at", name
        )

        df = chronology(
            df, "sample_collected_at",
            "result_ready_at", name
        )

        late = (
            df["result_ready_at"] - df["sample_collected_at"]
        ).dt.total_seconds().div(3600).gt(48)

        findings.append({
            "dataset": name,
            "finding": "LATE_LAB_RESULT",
            "records": int(late.sum())
        })

    if name == "prescriptions":
        df = reject(
            df,
            df["prescribed_quantity"].isna()
            | df["prescribed_quantity"].le(0),
            "INVALID_PRESCRIBED_QUANTITY",
            name
        )

    if name == "pharmacy_dispensing":
        df = foreign_key(
            df, "prescription_id",
            "prescriptions", "prescription_id", name
        )

        medicine_lookup = (
            cleaned["prescriptions"]
            .set_index("prescription_id")["medicine_code"]
        )

        df = reject(
            df,
            df["medicine_code"].ne(
                df["prescription_id"].map(medicine_lookup)
            ),
            "PRESCRIPTION_MEDICINE_MISMATCH",
            name
        )

        df = reject(
            df,
            df["dispensed_quantity"].isna()
            | df["dispensed_quantity"].lt(0),
            "INVALID_DISPENSED_QUANTITY",
            name
        )

    if name == "bills":
        amounts = [
            "consultation_charge", "lab_charge",
            "pharmacy_charge", "discount", "net_amount"
        ]

        df = reject(
            df,
            df[amounts].isna().any(axis=1)
            | df[amounts].lt(0).any(axis=1),
            "INVALID_BILL_AMOUNT",
            name
        )

        expected = (
            df["consultation_charge"]
            + df["lab_charge"]
            + df["pharmacy_charge"]
            - df["discount"]
        )

        df = reject(
            df,
            (df["net_amount"] - expected).abs().gt(0.01),
            "BILL_TOTAL_MISMATCH",
            name
        )

    if name == "payments":
        df = foreign_key(
            df, "bill_id", "bills", "bill_id", name
        )

        df = reject(
            df,
            df["amount"].isna() | df["amount"].lt(0),
            "INVALID_PAYMENT_AMOUNT",
            name
        )

        df = reject(
            df,
            df["transaction_reference"].isna()
            | df.duplicated(
                subset=["transaction_reference"],
                keep=False
            ),
            "INVALID_OR_DUPLICATE_TRANSACTION",
            name
        )

    if name == "admissions_discharge":
        df = chronology(
            df, "admitted_at", "discharged_at", name
        )

        visit_lookup = (
            cleaned["visits"]
            .set_index("visit_id")["patient_id"]
        )

        df = reject(
            df,
            df["patient_id"].ne(
                df["visit_id"].map(visit_lookup)
            ),
            "ADMISSION_PATIENT_MISMATCH",
            name
        )

    cleaned[name] = df

    df.to_csv(
        PROCESSED / f"{name}.csv",
        index=False
    )

    if exceptions[name]:
        rejected = pd.concat(
            exceptions[name], ignore_index=True
        )
    else:
        rejected = pd.DataFrame(
            columns=list(original.columns) + [
                "rejection_reason",
                "record_classification"
            ]
        )

    # Distinguish resolved aliases from rejected identities.
    rejected.loc[
        rejected["rejection_reason"].eq(
            "RESOLVED_PATIENT_ALIAS"
        ),
        "record_classification"
    ] = "RESOLVED_ALIAS"

    rejected.to_csv(
        QUARANTINE / f"{name}_quarantine.csv",
        index=False
    )

    unresolved = rejected[
        rejected["record_classification"].eq("UNRESOLVED")
    ]

    unresolved.to_csv(
        QUARANTINE / f"{name}_unresolved.csv",
        index=False
    )

    result = {
        "dataset": name,
        "source_count": len(original),
        "clean_count": len(df),
        "exception_count": len(rejected),
        "unresolved_count": len(unresolved),
        "reason_counts": {
            str(k): int(v)
            for k, v in rejected[
                "rejection_reason"
            ].value_counts().items()
        },
        "reconciliation_status": (
            "PASSED"
            if len(original) == len(df) + len(rejected)
            else "FAILED"
        )
    }

    summary.append(result)

    print(
        f"{name}: Source={len(original):,} | "
        f"Clean={len(df):,} | "
        f"Exceptions={len(rejected):,} | "
        f"{result['reconciliation_status']}"
    )

    return mapping


def main():
    cleaned.clear()
    summary.clear()
    exceptions.clear()
    findings.clear()

    mapping = None

    for name in KEYS:
        mapping = process_dataset(name, mapping)

    report = {
        "datasets_processed": len(summary),
        "total_source": sum(
            r["source_count"] for r in summary
        ),
        "total_clean": sum(
            r["clean_count"] for r in summary
        ),
        "total_exceptions": sum(
            r["exception_count"] for r in summary
        ),
        "total_unresolved": sum(
            r["unresolved_count"] for r in summary
        ),
        "reconciliation_status": (
            "PASSED"
            if all(
                r["reconciliation_status"] == "PASSED"
                for r in summary
            )
            else "FAILED"
        ),
        "datasets": summary,
        "operational_findings": findings
    }

    with open(
        REPORTS / "cleaning_validation_report.json",
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(report, f, indent=4)

    pd.DataFrame([
        {
            k: v for k, v in row.items()
            if k != "reason_counts"
        }
        for row in summary
    ]).to_csv(
        REPORTS / "cleaning_summary.csv",
        index=False
    )

    print("\nCLEANING PIPELINE COMPLETED")
    print(f"Total source: {report['total_source']:,}")
    print(f"Total clean: {report['total_clean']:,}")
    print(f"Total exceptions: {report['total_exceptions']:,}")
    print(f"Total unresolved: {report['total_unresolved']:,}")
    print(f"Reconciliation: {report['reconciliation_status']}")


if __name__ == "__main__":
    main()
