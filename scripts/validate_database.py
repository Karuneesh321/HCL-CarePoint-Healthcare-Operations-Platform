
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from sqlalchemy import text
from src.database.connection import engine

EXPECTED_TABLES = {
    "patient", "patient_source_xref", "department", "doctor",
    "appointment", "visit", "lab_order", "prescription",
    "pharmacy_dispensing", "admission", "bill", "payment",
    "staging_records", "etl_run_control", "etl_watermark",
    "data_load_audit"
}

with engine.connect() as connection:
    rows = connection.execute(text("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = DATABASE()
    """)).fetchall()

    actual_tables = {row[0] for row in rows}
    missing = EXPECTED_TABLES - actual_tables

    print("DATABASE VALIDATION")
    print("-------------------")
    print(f"Expected tables: {len(EXPECTED_TABLES)}")
    print(f"Found tables: {len(actual_tables)}")

    if missing:
        print("Missing tables:", sorted(missing))
    else:
        print("All 16 expected tables exist.")

    fk_count = connection.execute(text("""
        SELECT COUNT(*)
        FROM information_schema.table_constraints
        WHERE constraint_schema = DATABASE()
          AND constraint_type = 'FOREIGN KEY'
    """)).scalar_one()

    print(f"Foreign key constraints: {fk_count}")

    print("RESULT:", "PASS" if not missing else "FAIL")
