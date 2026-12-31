"""Transactional warehouse loading and idempotent upserts."""

from collections import Counter

from sqlalchemy import text

from src.etl.transform import BUSINESS_KEYS


SURROGATE_KEYS = {
    "patient": "patient_key",
    "department": "department_key",
    "doctor": "doctor_key",
    "appointment": "appointment_key",
    "visit": "visit_key",
    "lab_order": "lab_order_key",
    "prescription": "prescription_key",
    "pharmacy_dispensing": "dispense_key",
    "admission": "admission_key",
    "bill": "bill_key",
    "payment": "payment_key",
}


def build_lookup(connection):
    lookup = {}

    for table, surrogate in SURROGATE_KEYS.items():
        business = BUSINESS_KEYS[table][0]

        rows = connection.execute(text(
            f"SELECT `{business}`, `{surrogate}` "
            f"FROM `{table}`"
        )).all()

        lookup[table] = {
            row[0]: row[1] for row in rows
        }

    return lookup


def get_existing_records(connection, table):
    if table not in BUSINESS_KEYS:
        raise ValueError(f"Unknown target table: {table}")

    keys = BUSINESS_KEYS[table]

    rows = connection.execute(
        text(f"SELECT * FROM `{table}`")
    ).mappings()

    return {
        tuple(row[key] for key in keys): dict(row)
        for row in rows
    }


def insert_record(connection, table, record):
    columns = ", ".join(
        f"`{column}`" for column in record
    )

    parameters = ", ".join(
        f":{column}" for column in record
    )

    connection.execute(
        text(
            f"INSERT INTO `{table}` ({columns}) "
            f"VALUES ({parameters})"
        ),
        record,
    )


def update_record(connection, table, record):
    keys = BUSINESS_KEYS[table]

    mutable = [
        column for column in record
        if column not in keys
    ]

    if not mutable:
        return

    assignments = ", ".join(
        f"`{column}` = :{column}"
        for column in mutable
    )

    conditions = " AND ".join(
        f"`{key}` = :{key}" for key in keys
    )

    connection.execute(
        text(
            f"UPDATE `{table}` "
            f"SET {assignments} "
            f"WHERE {conditions}"
        ),
        record,
    )


def load_records(connection, table, records):
    """Caller owns the transaction."""

    keys = BUSINESS_KEYS[table]
    existing = get_existing_records(connection, table)

    counts = Counter({
        "inserted": 0,
        "updated": 0,
        "unchanged": 0,
        "rejected": 0,
    })

    rejections = []

    references = {}

    if table == "payment":
        references = {
            row["transaction_reference"]: row["payment_id"]
            for row in existing.values()
            if row.get("transaction_reference")
        }

    for original_record in records:
        record = dict(original_record)
        row_number = record.pop("_source_row_number", None)
        key = tuple(record[column] for column in keys)
        old = existing.get(key)

        if table == "payment":
            reference = record.get("transaction_reference")
            payment_id = record["payment_id"]
            owner = references.get(reference)

            if reference and owner and owner != payment_id:
                counts["rejected"] += 1

                rejections.append({
                    "business_key": key,
                    "row_number": row_number,
                    "reason": "DUPLICATE_PAYMENT_REFERENCE",
                })

                continue

        if old is None:
            insert_record(connection, table, record)
            counts["inserted"] += 1

        elif all(
            old.get(column) == value
            for column, value in record.items()
        ):
            counts["unchanged"] += 1
            continue

        else:
            update_record(connection, table, record)
            counts["updated"] += 1

        existing[key] = dict(record)

        if table == "payment":
            previous_reference = (
                old.get("transaction_reference")
                if old else None
            )

            if previous_reference != reference:
                references.pop(previous_reference, None)

            if reference:
                references[reference] = payment_id

    return dict(counts), rejections


def transactional_load(engine, table, records):
    """Commit successful loads or roll back on failure."""

    with engine.begin() as connection:
        return load_records(
            connection,
            table,
            records,
        )
