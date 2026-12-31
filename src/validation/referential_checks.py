
"""Primary-key and foreign-key validation for CarePoint."""

import pandas as pd


def validate_primary_key(
    df: pd.DataFrame,
    key_column: str
) -> dict:
    """Check missing and duplicate primary-key values."""

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if key_column not in df.columns:
        raise ValueError(f"Missing primary-key column: {key_column}")

    missing = df[key_column].isna()
    duplicate = (
        df[key_column].notna()
        & df.duplicated(subset=[key_column], keep="first")
    )

    rejected_mask = missing | duplicate

    rejected = df.loc[rejected_mask].copy()
    accepted = df.loc[~rejected_mask].copy()

    reasons = []

    for index in rejected.index:
        row_reasons = []

        if missing.loc[index]:
            row_reasons.append("MISSING_PRIMARY_KEY")

        if duplicate.loc[index]:
            row_reasons.append("DUPLICATE_PRIMARY_KEY")

        reasons.append("|".join(row_reasons))

    rejected["rejection_reason"] = reasons

    issues = []

    for index in df.index[missing]:
        issues.append({
            "row_index": index,
            "reason_code": "MISSING_PRIMARY_KEY",
            "column": key_column
        })

    for index in df.index[duplicate]:
        issues.append({
            "row_index": index,
            "reason_code": "DUPLICATE_PRIMARY_KEY",
            "column": key_column
        })

    return {
        "accepted": accepted,
        "rejected": rejected,
        "issues": issues,
        "total_records": len(df),
        "accepted_records": len(accepted),
        "rejected_records": len(rejected),
        "status": "FAILED" if issues else "PASSED"
    }


def validate_foreign_key(
    child_df: pd.DataFrame,
    parent_df: pd.DataFrame,
    child_key: str,
    parent_key: str
) -> dict:
    """Identify child records with missing or invalid parent references."""

    if not isinstance(child_df, pd.DataFrame):
        raise TypeError("Child input must be a pandas DataFrame.")

    if not isinstance(parent_df, pd.DataFrame):
        raise TypeError("Parent input must be a pandas DataFrame.")

    if child_key not in child_df.columns:
        raise ValueError(f"Missing child key column: {child_key}")

    if parent_key not in parent_df.columns:
        raise ValueError(f"Missing parent key column: {parent_key}")

    valid_parent_keys = set(
        parent_df[parent_key].dropna().tolist()
    )

    missing = child_df[child_key].isna()

    orphan = (
        child_df[child_key].notna()
        & ~child_df[child_key].isin(valid_parent_keys)
    )

    rejected_mask = missing | orphan

    accepted = child_df.loc[~rejected_mask].copy()
    rejected = child_df.loc[rejected_mask].copy()

    reasons = []

    for index in rejected.index:
        if missing.loc[index]:
            reasons.append("MISSING_FOREIGN_KEY")
        else:
            reasons.append("INVALID_FOREIGN_KEY")

    rejected["rejection_reason"] = reasons

    issues = []

    for index in child_df.index[missing]:
        issues.append({
            "row_index": index,
            "reason_code": "MISSING_FOREIGN_KEY",
            "column": child_key
        })

    for index in child_df.index[orphan]:
        issues.append({
            "row_index": index,
            "reason_code": "INVALID_FOREIGN_KEY",
            "column": child_key
        })

    return {
        "accepted": accepted,
        "rejected": rejected,
        "issues": issues,
        "total_records": len(child_df),
        "accepted_records": len(accepted),
        "rejected_records": len(rejected),
        "status": "FAILED" if issues else "PASSED"
    }
