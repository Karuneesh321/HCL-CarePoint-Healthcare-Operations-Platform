
import pandas as pd

from src.validation.quality_checks import validate_dataframe
from src.validation.referential_checks import validate_foreign_key
from src.validation.scorecard import generate_scorecard


def test_complete_healthcare_validation_pipeline():

    patients = pd.DataFrame({
        "patient_id": ["P001", "P002", "P003"]
    })

    appointments = pd.DataFrame({
        "appointment_id": ["A001", "A002", "A003", "A004"],
        "patient_id": ["P001", "P002", "P999", "P003"],
        "status": ["BOOKED", "COMPLETED", "BOOKED", "INVALID"]
    })

    # Step 1: Validate appointment data quality
    quality = validate_dataframe(
        appointments,
        required_columns=["appointment_id", "patient_id", "status"],
        duplicate_subset=["appointment_id"],
        allowed_values={
            "status": ["BOOKED", "COMPLETED", "CANCELLED"]
        }
    )

    # Step 2: Validate patient references
    references = validate_foreign_key(
        quality["accepted"],
        patients,
        "patient_id",
        "patient_id"
    )

    # Step 3: Generate batch scorecard
    scorecard = generate_scorecard({
        "appointments": {
            "total_records": len(appointments),
            "accepted_records": len(references["accepted"]),
            "rejected_records": (
                len(appointments) - len(references["accepted"])
            ),
            "critical_count": (
                quality["critical_count"]
                + len(references["issues"])
            ),
            "warning_count": quality["warning_count"],
            "quality_status": (
                "FAILED"
                if quality["critical_count"]
                or references["issues"]
                else "PASSED"
            )
        }
    })

    assert quality["rejected_records"] == 1
    assert references["rejected_records"] == 1
    assert scorecard["summary"]["total_records"] == 4
    assert scorecard["summary"]["accepted_records"] == 2
    assert scorecard["summary"]["rejected_records"] == 2
    assert scorecard["publication_allowed"] is False
