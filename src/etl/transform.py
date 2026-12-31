"""CarePoint source-to-target transformation."""

from datetime import datetime
from decimal import Decimal
import pandas as pd


TABLE_MAPPING = {
    "patient_master": "patient",
    "department_master": "department",
    "patient_cross_reference": "patient_source_xref",
    "appointments": "appointment",
    "visits": "visit",
    "lab_orders": "lab_order",
    "prescriptions": "prescription",
    "pharmacy_dispensing": "pharmacy_dispensing",
    "admissions_discharge": "admission",
    "bills": "bill",
    "payments": "payment",
}

LOAD_ORDER = [
    "patient_master",
    "department_master",
    "doctors",
    "patient_cross_reference",
    "appointments",
    "visits",
    "lab_orders",
    "prescriptions",
    "pharmacy_dispensing",
    "admissions_discharge",
    "bills",
    "payments",
]

BUSINESS_KEYS = {
    "patient": ("canonical_patient_id",),
    "department": ("department_id",),
    "doctor": ("doctor_id",),
    "patient_source_xref": (
        "source_system", "source_patient_id"
    ),
    "appointment": ("appointment_id",),
    "visit": ("visit_id",),
    "lab_order": ("lab_order_id",),
    "prescription": ("prescription_id",),
    "pharmacy_dispensing": ("dispense_id",),
    "admission": ("admission_id",),
    "bill": ("bill_id",),
    "payment": ("payment_id",),
}


def nullable(value):
    if value is None or pd.isna(value):
        return None

    if isinstance(value, str):
        value = value.strip()
        return value or None

    return value


def as_datetime(value):
    value = nullable(value)

    if value is None:
        return None

    return pd.Timestamp(value).to_pydatetime()


def as_date(value):
    value = as_datetime(value)
    return value.date() if value is not None else None


def as_decimal(value):
    """Normalize numeric values to warehouse decimal precision."""
    from decimal import Decimal, ROUND_HALF_UP

    value = nullable(value)

    if value is None:
        return None

    result = Decimal(str(value))

    if not result.is_finite():
        raise ValueError("Non-finite decimal value")

    return result.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )


def as_boolean(value):
    value = nullable(value)

    if value is None:
        return None

    normalized = str(value).lower()

    if normalized in {"1", "true", "yes"}:
        return True

    if normalized in {"0", "false", "no"}:
        return False

    raise ValueError(f"Invalid boolean: {value}")


def resolve_key(lookup, table, value, required=True):
    value = nullable(value)

    if value is None:
        if required:
            raise ValueError(f"Missing required {table} identifier")
        return None

    result = lookup.get(table, {}).get(value)

    if result is None:
        raise ValueError(
            f"Unresolved {table} identifier: {value}"
        )

    return result


def derive_doctors(appointments):
    """Derive doctor identities without inventing attributes."""

    doctors = []

    valid = appointments.dropna(subset=["doctor_id"])

    for doctor_id, group in valid.groupby("doctor_id"):
        departments = group["department_id"].dropna().unique()

        doctors.append({
            "doctor_id": str(doctor_id),
            "doctor_name": None,
            "department_id": (
                str(departments[0])
                if len(departments) == 1
                else None
            ),
        })

    return pd.DataFrame(doctors)


def transform_record(dataset, record, lookup):
    r = {
        key: nullable(value)
        for key, value in record.items()
    }

    def fields(*names):
        return {name: r.get(name) for name in names}

    def fk(table, column, required=True):
        return resolve_key(
            lookup, table, r.get(column), required
        )

    def patient_fk():
        return resolve_key(
            lookup,
            "patient",
            r.get("canonical_patient_id") or r.get("patient_id")
        )

    if dataset == "patient_master":
        return {
            **fields(
                "canonical_patient_id", "name_token",
                "gender_code", "phone_token", "city"
            ),
            "dob": as_date(r.get("dob")),
            "registration_date": as_date(
                r.get("registration_date")
            ),
        }

    if dataset == "department_master":
        return {
            **fields(
                "department_id", "department_name",
                "department_type"
            ),
            "active_flag": as_boolean(r.get("active_flag")),
        }

    if dataset == "doctors":
        return {
            **fields("doctor_id", "doctor_name"),
            "department_key": fk(
                "department", "department_id", False
            ),
        }

    if dataset == "patient_cross_reference":
        return {
            "patient_key": patient_fk(),
            "source_system": r.get("source_system"),
            "source_patient_id": r.get("patient_id"),
            "match_status": "CONFIRMED",
        }

    if dataset == "appointments":
        return {
            **fields(
                "appointment_id", "status", "source_system"
            ),
            "patient_key": patient_fk(),
            "department_key": fk(
                "department", "department_id"
            ),
            "doctor_key": fk("doctor", "doctor_id", False),
            "appointment_datetime": as_datetime(
                r.get("appointment_datetime")
            ),
            "source_record_id": r.get("appointment_id"),
        }

    if dataset == "visits":
        return {
            **fields("visit_id", "visit_status"),
            "appointment_key": fk(
                "appointment", "appointment_id", False
            ),
            "patient_key": patient_fk(),
            "department_key": fk(
                "department", "department_id"
            ),
            "checkin_time": as_datetime(r.get("checkin_time")),
            "consultation_start": as_datetime(
                r.get("consultation_start")
            ),
            "consultation_end": as_datetime(
                r.get("consultation_end")
            ),
        }

    if dataset == "lab_orders":
        return {
            **fields(
                "lab_order_id", "test_code", "lab_status"
            ),
            "visit_key": fk("visit", "visit_id"),
            "ordered_at": as_datetime(r.get("ordered_at")),
            "sample_collected_at": as_datetime(
                r.get("sample_collected_at")
            ),
            "result_ready_at": as_datetime(
                r.get("result_ready_at")
            ),
        }

    if dataset == "prescriptions":
        return {
            **fields(
                "prescription_id", "medicine_code",
                "prescription_status"
            ),
            "visit_key": fk("visit", "visit_id"),
            "prescribed_quantity": as_decimal(
                r.get("prescribed_quantity")
            ),
            "prescribed_at": as_datetime(
                r.get("prescribed_at")
            ),
        }

    if dataset == "pharmacy_dispensing":
        return {
            **fields(
                "dispense_id", "medicine_code",
                "dispense_status"
            ),
            "prescription_key": fk(
                "prescription", "prescription_id", False
            ),
            "dispensed_quantity": as_decimal(
                r.get("dispensed_quantity")
            ),
            "dispensed_at": as_datetime(
                r.get("dispensed_at")
            ),
        }

    if dataset == "admissions_discharge":
        return {
            **fields(
                "admission_id", "ward_id", "discharge_status"
            ),
            "patient_key": patient_fk(),
            "visit_key": fk("visit", "visit_id", False),
            "admitted_at": as_datetime(r.get("admitted_at")),
            "discharged_at": as_datetime(
                r.get("discharged_at")
            ),
        }

    if dataset == "bills":
        return {
            **fields("bill_id", "bill_status"),
            "visit_key": fk("visit", "visit_id"),
            "bill_date": as_date(r.get("bill_date")),
            **{
                name: as_decimal(r.get(name))
                for name in [
                    "consultation_charge", "lab_charge",
                    "pharmacy_charge", "discount",
                    "net_amount"
                ]
            },
        }

    if dataset == "payments":
        return {
            **fields(
                "payment_id", "payment_mode",
                "payment_status", "transaction_reference"
            ),
            "bill_key": fk("bill", "bill_id", False),
            "payment_datetime": as_datetime(
                r.get("payment_datetime")
            ),
            "amount": as_decimal(r.get("amount")),
        }

    raise ValueError(f"Unsupported dataset: {dataset}")


def transform_dataset(dataset, dataframe, lookup, include_row_numbers=False):
    accepted = []
    rejected = []

    table = (
        "doctor" if dataset == "doctors"
        else TABLE_MAPPING[dataset]
    )

    for index, record in enumerate(
        dataframe.to_dict("records")
    ):
        try:
            result = transform_record(
                dataset, record, lookup
            )

            for key in BUSINESS_KEYS[table]:
                if result.get(key) is None:
                    raise ValueError(
                        f"Missing business key: {key}"
                    )

            if include_row_numbers:
                result["_source_row_number"] = index + 1

            accepted.append(result)

        except (ValueError, TypeError, ArithmeticError) as exc:
            rejected.append({
                "source_name": dataset,
                "row_number": index + 1,
                "reason": str(exc),
            })

    return accepted, rejected
