
"""Reusable data quality validation for CarePoint healthcare datasets."""

from typing import Any, Mapping, Sequence

import pandas as pd


CRITICAL = "CRITICAL"
WARNING = "WARNING"


def validate_dataframe(
    df: pd.DataFrame,
    required_columns: Sequence[str] = (),
    duplicate_subset: Sequence[str] | None = None,
    allowed_values: Mapping[str, Sequence[Any]] | None = None,
    critical_columns: Sequence[str] | None = None,
) -> dict:
    """
    Validate a DataFrame without modifying the original data.

    Returns accepted records, rejected records, issue details,
    and validation statistics.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    required_columns = list(required_columns)
    critical_columns = set(
        critical_columns if critical_columns is not None
        else required_columns
    )
    allowed_values = allowed_values or {}

    issues = []
    rejected_indices = set()

    # 1. Check required columns
    missing_columns = [
        column for column in required_columns
        if column not in df.columns
    ]

    for column in missing_columns:
        issues.append({
            "row_index": None,
            "column": column,
            "reason_code": "MISSING_COLUMN",
            "severity": CRITICAL,
            "message": f"Required column '{column}' is missing."
        })

    # A missing critical schema column prevents safe validation.
    if missing_columns:
        rejected = df.copy()
        rejected["rejection_reason"] = "MISSING_COLUMN"

        return {
            "accepted": df.iloc[0:0].copy(),
            "rejected": rejected,
            "issues": issues,
            "total_records": len(df),
            "accepted_records": 0,
            "rejected_records": len(df),
            "warning_count": 0,
            "critical_count": len(missing_columns),
            "quality_status": "FAILED"
        }

    # 2. Check null values in required columns
    for column in required_columns:
        null_indices = df.index[df[column].isna()]

        for index in null_indices:
            severity = (
                CRITICAL if column in critical_columns else WARNING
            )

            issues.append({
                "row_index": index,
                "column": column,
                "reason_code": "MISSING_REQUIRED_VALUE",
                "severity": severity,
                "message": f"Required value missing in '{column}'."
            })

            if severity == CRITICAL:
                rejected_indices.add(index)

    # 3. Check duplicate business keys
    if duplicate_subset:
        missing_keys = [
            column for column in duplicate_subset
            if column not in df.columns
        ]

        if missing_keys:
            raise ValueError(
                f"Duplicate key columns not found: {missing_keys}"
            )

        duplicate_mask = df.duplicated(
            subset=list(duplicate_subset),
            keep="first"
        )

        for index in df.index[duplicate_mask]:
            issues.append({
                "row_index": index,
                "column": ",".join(duplicate_subset),
                "reason_code": "DUPLICATE_RECORD",
                "severity": CRITICAL,
                "message": "Duplicate business key detected."
            })

            rejected_indices.add(index)

    # 4. Validate allowed values
    for column, valid_values in allowed_values.items():
        if column not in df.columns:
            raise ValueError(
                f"Allowed-value column '{column}' does not exist."
            )

        invalid_mask = (
            df[column].notna()
            & ~df[column].isin(valid_values)
        )

        for index in df.index[invalid_mask]:
            issues.append({
                "row_index": index,
                "column": column,
                "reason_code": "INVALID_VALUE",
                "severity": CRITICAL,
                "message": (
                    f"Invalid value '{df.at[index, column]}' "
                    f"for column '{column}'."
                )
            })

            rejected_indices.add(index)

    # 5. Separate accepted and rejected records
    rejected = df.loc[df.index.isin(rejected_indices)].copy()
    accepted = df.loc[~df.index.isin(rejected_indices)].copy()

    # Preserve all rejection reasons for each rejected row.
    reason_map = {}

    for issue in issues:
        index = issue["row_index"]

        if index in rejected_indices:
            reason_map.setdefault(index, []).append(
                issue["reason_code"]
            )

    rejected["rejection_reason"] = [
        "|".join(dict.fromkeys(reason_map.get(index, [])))
        for index in rejected.index
    ]

    critical_count = sum(
        issue["severity"] == CRITICAL for issue in issues
    )
    warning_count = sum(
        issue["severity"] == WARNING for issue in issues
    )

    return {
        "accepted": accepted,
        "rejected": rejected,
        "issues": issues,
        "total_records": len(df),
        "accepted_records": len(accepted),
        "rejected_records": len(rejected),
        "warning_count": warning_count,
        "critical_count": critical_count,
        "quality_status": (
            "FAILED" if critical_count else "PASSED"
        )
    }
