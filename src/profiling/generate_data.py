
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

BASE = pd.Timestamp("2026-01-01")


def ids(prefix, count):
    return [f"{prefix}{i:06d}" for i in range(1, count + 1)]


def dates(count, days=180):
    return BASE + pd.to_timedelta(
        rng.integers(0, days, count), unit="D"
    )


def save(df, filename):
    df.to_csv(RAW / filename, index=False)
    print(f"{filename}: {len(df):,} records")


# 1. DEPARTMENT MASTER

departments = pd.DataFrame({
    "department_id": ids("DEP", 10),
    "department_name": [
        "General Medicine", "Cardiology",
        "Orthopedics", "Neurology",
        "Pediatrics", "Emergency",
        "Laboratory", "Pharmacy",
        "Surgery", "Radiology"
    ],
    "department_type": [
        "OPD", "OPD", "OPD", "OPD", "OPD",
        "Emergency", "Diagnostic", "Pharmacy",
        "IPD", "Diagnostic"
    ],
    "active_flag": [1] * 9 + [0]
})

save(departments, "department_master.csv")

# 2. PATIENT MASTER

n = 5000
registration = dates(n, 30)

patients = pd.DataFrame({
    "patient_id": ids("PAT", n),
    "name_token": ids("NAME", n),
    "dob": pd.Timestamp("1945-01-01") +
           pd.to_timedelta(
               rng.integers(0, 27000, n), unit="D"
           ),
    "gender_code": rng.choice(["M", "F", "O"], n),
    "phone_token": ids("PHONE_TOKEN_", n),
    "city": rng.choice(
        ["Bengaluru", "Mysuru", "Mangaluru", "Hubballi"], n
    ),
    "registration_date": registration,
    "updated_at": registration + pd.Timedelta(days=1),
    "source_system": "HIS"
})

# Exact duplicates
duplicates = patients.iloc[:20].copy()

# Same person with another source identifier
aliases = patients.iloc[20:30].copy()
aliases["patient_id"] = ids("ALIAS", 10)

# INC-01: Same ID, different synthetic person
collision = patients.iloc[[0]].copy()
collision["name_token"] = "NAME_COLLISION"
collision["phone_token"] = "PHONE_COLLISION"
collision["dob"] = pd.Timestamp("1999-05-10")
collision["source_system"] = "LEGACY"

patients_raw = pd.concat(
    [patients, duplicates, aliases, collision],
    ignore_index=True
)

patients_raw.loc[50:59, "city"] = None
patients_raw.loc[60:69, "gender_code"] = " female "
patients_raw.loc[70, "dob"] = "2030-01-01"

save(patients_raw, "patient_master.csv")

# 3. APPOINTMENTS

n = 8000
patient_indices = rng.integers(0, len(patients), n)

appointments = pd.DataFrame({
    "appointment_id": ids("APT", n),
    "patient_id": patients.iloc[
        patient_indices
    ]["patient_id"].to_numpy(),
    "department_id": rng.choice(
        departments["department_id"].iloc[:9], n
    ),
    "doctor_id": rng.choice(ids("DOC", 50), n),
    "appointment_datetime": dates(n) +
        pd.Timedelta(days=31) +
        pd.to_timedelta(rng.integers(8, 17, n), unit="h"),
    "status": (
        ["COMPLETED"] * 6000 +
        ["CANCELLED"] * 1000 +
        ["NO_SHOW"] * 1000
    ),
    "source_system": "HIS"
})

appointments_raw = pd.concat(
    [appointments, appointments.iloc[:15]],
    ignore_index=True
)

appointments_raw.loc[10:19, "status"] = " completed "
appointments_raw.loc[20:24, "patient_id"] = "PAT_UNKNOWN"
appointments_raw.loc[25:29, "department_id"] = "DEP_UNKNOWN"

save(appointments_raw, "appointments.csv")

# 4. VISITS

n = 6000
linked = appointments.iloc[:n].reset_index(drop=True)

checkin = linked["appointment_datetime"] - pd.Timedelta(minutes=10)

start = checkin + pd.to_timedelta(
    rng.integers(5, 60, n), unit="m"
)

end = start + pd.to_timedelta(
    rng.integers(10, 45, n), unit="m"
)

visits = pd.DataFrame({
    "visit_id": ids("VIS", n),
    "appointment_id": linked["appointment_id"],
    "patient_id": linked["patient_id"],
    "department_id": linked["department_id"],
    "checkin_time": checkin,
    "consultation_start": start,
    "consultation_end": end,
    "visit_status": "COMPLETED"
})

visits_raw = visits.copy()

# INC-07: Invalid chronology
visits_raw.loc[0:4, "consultation_end"] = (
    visits_raw.loc[0:4, "consultation_start"]
    - pd.Timedelta(minutes=30)
)

visits_raw.loc[10:14, "appointment_id"] = "APT_UNKNOWN"

save(visits_raw, "visits.csv")

# 5. LAB ORDERS

n = 7000
linked = visits.sample(
    n=n, replace=True, random_state=42
).reset_index(drop=True)

ordered = linked["consultation_end"]
collected = ordered + pd.Timedelta(hours=1)

labs = pd.DataFrame({
    "lab_order_id": ids("LAB", n),
    "visit_id": linked["visit_id"],
    "test_code": rng.choice(
        ["TEST01", "TEST02", "TEST03", "TEST04"], n
    ),
    "ordered_at": ordered,
    "sample_collected_at": collected,
    "result_ready_at": collected + pd.to_timedelta(
        rng.integers(2, 48, n), unit="h"
    ),
    "lab_status": "COMPLETED"
})

labs.loc[0:9, "result_ready_at"] += pd.Timedelta(days=5)
labs.loc[10:19, "result_ready_at"] = pd.NaT
labs.loc[10:19, "lab_status"] = "PENDING"
labs.loc[20:24, "visit_id"] = "VIS_UNKNOWN"

save(labs, "lab_orders.csv")

# 6. PRESCRIPTIONS

n = 8000
linked = visits.sample(
    n=n, replace=True, random_state=43
).reset_index(drop=True)

prescriptions = pd.DataFrame({
    "prescription_id": ids("PRE", n),
    "visit_id": linked["visit_id"],
    "medicine_code": rng.choice(ids("MED", 100), n),
    "prescribed_quantity": rng.integers(1, 30, n),
    "prescribed_at": linked["consultation_end"],
    "prescription_status": "ACTIVE"
})

prescriptions_raw = pd.concat(
    [prescriptions, prescriptions.iloc[:10]],
    ignore_index=True
)

prescriptions_raw.loc[10:14, "prescribed_quantity"] = -5

save(prescriptions_raw, "prescriptions.csv")

# 7. PHARMACY DISPENSING

n = 7500
linked = prescriptions.iloc[:n].reset_index(drop=True)

pharmacy = pd.DataFrame({
    "dispense_id": ids("DIS", n),
    "prescription_id": linked["prescription_id"],
    "medicine_code": linked["medicine_code"],
    "dispensed_quantity": linked["prescribed_quantity"],
    "dispensed_at": linked["prescribed_at"] +
        pd.Timedelta(hours=1),
    "dispense_status": "DISPENSED"
})

pharmacy.loc[0:9, "dispensed_quantity"] = 0
pharmacy.loc[10:19, "dispensed_quantity"] += 5
pharmacy.loc[20:24, "prescription_id"] = "PRE_UNKNOWN"
pharmacy.loc[25:29, "medicine_code"] = "MED_MISMATCH"

save(pharmacy, "pharmacy_dispensing.csv")

# 8. BILLS

n = 6000

bills = pd.DataFrame({
    "bill_id": ids("BILL", n),
    "visit_id": visits["visit_id"],
    "bill_date": visits["consultation_end"],
    "consultation_charge": rng.integers(300, 1500, n),
    "lab_charge": rng.integers(0, 3000, n),
    "pharmacy_charge": rng.integers(0, 2000, n),
    "discount": rng.integers(0, 200, n),
    "bill_status": "ISSUED"
})

bills["net_amount"] = (
    bills["consultation_charge"]
    + bills["lab_charge"]
    + bills["pharmacy_charge"]
    - bills["discount"]
)

bills_raw = pd.concat(
    [bills, bills.iloc[:10]],
    ignore_index=True
)

bills_raw.loc[10:19, "net_amount"] += 500

save(bills_raw, "bills.csv")

# 9. PAYMENTS

n = 6500

# Some bills receive multiple payments
linked = pd.concat(
    [bills.iloc[:5500], bills.iloc[:1000]],
    ignore_index=True
)

payments = pd.DataFrame({
    "payment_id": ids("PAY", n),
    "bill_id": linked["bill_id"],
    "payment_datetime": linked["bill_date"] +
        pd.Timedelta(hours=2),
    "amount": linked["net_amount"].astype(float),
    "payment_mode": rng.choice(
        ["CASH", "CARD", "UPI", "BANK_TRANSFER"], n
    ),
    "payment_status": "SUCCESS",
    "transaction_reference": ids("TXN", n)
})

payments.loc[0:999, "amount"] *= 0.5
payments.loc[5500:6499, "amount"] *= 0.5

payments.loc[1000:1099, "amount"] *= 0.5
payments.loc[1100:1199, "amount"] *= 1.2
payments.loc[1200:1249, "payment_status"] = "FAILED"
payments.loc[1250:1254, "bill_id"] = "BILL_UNKNOWN"
payments.loc[1255:1259, "amount"] = -100

payments_raw = pd.concat(
    [payments, payments.iloc[:20]],
    ignore_index=True
)

save(payments_raw, "payments.csv")

# 10. ADMISSIONS AND DISCHARGE

n = 1000

linked = visits.sample(
    n=n, random_state=44
).reset_index(drop=True)

admitted = linked["consultation_end"] + pd.Timedelta(hours=2)

admissions = pd.DataFrame({
    "admission_id": ids("ADM", n),
    "patient_id": linked["patient_id"],
    "visit_id": linked["visit_id"],
    "ward_id": rng.choice(ids("WARD", 10), n),
    "admitted_at": admitted,
    "discharged_at": admitted + pd.to_timedelta(
        rng.integers(1, 15, n), unit="D"
    ),
    "discharge_status": "DISCHARGED"
})

# INC-07: Discharge before admission
admissions.loc[0:4, "discharged_at"] = (
    admissions.loc[0:4, "admitted_at"]
    - pd.Timedelta(days=1)
)

admissions.loc[5:14, "discharged_at"] = pd.NaT
admissions.loc[5:14, "discharge_status"] = "ADMITTED"
admissions.loc[15:19, "visit_id"] = "VIS_UNKNOWN"

save(admissions, "admissions_discharge.csv")

print("\nAll 10 synthetic datasets generated successfully.")
print(f"Output directory: {RAW}")
