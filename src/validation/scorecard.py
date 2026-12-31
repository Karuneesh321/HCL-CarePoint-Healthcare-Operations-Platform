
"""Batch-level data quality scorecards for CarePoint."""

from datetime import datetime, timezone
from typing import Mapping, Any


def generate_scorecard(
    dataset_results: Mapping[str, Mapping[str, Any]],
    batch_id: str = "BATCH-001",
    additional_counts: Mapping[str, Mapping[str, int]] | None = None
) -> dict:
    """
    Aggregate validation results from multiple datasets.

    Each dataset result should contain:
    total_records, accepted_records and rejected_records.

    Optional additional_counts can track:
    duplicates, unresolved and late_arriving records.
    """

    if not isinstance(dataset_results, Mapping):
        raise TypeError("dataset_results must be a mapping.")

    if not dataset_results:
        raise ValueError("At least one dataset result is required.")

    additional_counts = additional_counts or {}

    totals = {
        "total_records": 0,
        "accepted_records": 0,
        "rejected_records": 0,
        "duplicates": 0,
        "unresolved": 0,
        "late_arriving": 0,
        "warning_count": 0,
        "critical_count": 0
    }

    dataset_summary = {}

    for dataset_name, result in dataset_results.items():

        if not isinstance(result, Mapping):
            raise TypeError(
                f"Invalid result for dataset '{dataset_name}'."
            )

        required = [
            "total_records",
            "accepted_records",
            "rejected_records"
        ]

        for field in required:
            if field not in result:
                raise ValueError(
                    f"Missing '{field}' in dataset '{dataset_name}'."
                )

        total = result["total_records"]
        accepted = result["accepted_records"]
        rejected = result["rejected_records"]

        if any(
            not isinstance(value, int)
            or isinstance(value, bool)
            or value < 0
            for value in (total, accepted, rejected)
        ):
            raise ValueError(
                f"Invalid record counts in '{dataset_name}'."
            )

        if accepted + rejected != total:
            raise ValueError(
                f"Record counts do not reconcile for '{dataset_name}'."
            )

        extra = additional_counts.get(dataset_name, {})

        counts = {
            "duplicates": extra.get("duplicates", 0),
            "unresolved": extra.get("unresolved", 0),
            "late_arriving": extra.get("late_arriving", 0)
        }

        for field, value in counts.items():
            if (
                not isinstance(value, int)
                or isinstance(value, bool)
                or value < 0
            ):
                raise ValueError(
                    f"Invalid {field} count for '{dataset_name}'."
                )

        warnings = result.get("warning_count", 0)
        critical = result.get("critical_count", 0)

        if any(
            not isinstance(value, int)
            or isinstance(value, bool)
            or value < 0
            for value in (warnings, critical)
        ):
            raise ValueError(
                f"Invalid issue counts for '{dataset_name}'."
            )

        dataset_summary[dataset_name] = {
            "total_records": total,
            "accepted_records": accepted,
            "rejected_records": rejected,
            **counts,
            "warning_count": warnings,
            "critical_count": critical,
            "quality_status": result.get(
                "quality_status",
                result.get("status", "UNKNOWN")
            )
        }

        totals["total_records"] += total
        totals["accepted_records"] += accepted
        totals["rejected_records"] += rejected
        totals["warning_count"] += warnings
        totals["critical_count"] += critical

        for field, value in counts.items():
            totals[field] += value

    total = totals["total_records"]

    accepted_percentage = (
        totals["accepted_records"] / total * 100
        if total else 0.0
    )

    rejected_percentage = (
        totals["rejected_records"] / total * 100
        if total else 0.0
    )

    critical_failure = (
        totals["critical_count"] > 0
        or any(
            item["quality_status"] == "FAILED"
            for item in dataset_summary.values()
        )
    )

    return {
        "batch_id": batch_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_datasets": len(dataset_summary),
        "summary": totals,
        "accepted_percentage": round(accepted_percentage, 2),
        "rejected_percentage": round(rejected_percentage, 2),
        "overall_quality_status": (
            "FAILED" if critical_failure else "PASSED"
        ),
        "publication_allowed": not critical_failure,
        "datasets": dataset_summary
    }
