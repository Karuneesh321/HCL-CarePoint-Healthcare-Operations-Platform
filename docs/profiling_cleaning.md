# Source Profiling and Patient Identity Resolution

## 1. Assigned Missions

- Mission A – Source Profiling and Data Discovery
- Mission B – Cleaning and Patient Identity Resolution

## 2. Source-to-Target Mapping and Business Grain

| Source file | Target table | Business grain | Business key |
|---|---|---|---|
| patient_master.csv | Patient | One canonical patient | patient_id |
| department_master.csv | Department | One department | department_id |
| appointments.csv | Appointment | One appointment | appointment_id |
| visits.csv | Visit | One patient visit | visit_id |
| lab_orders.csv | Lab_Order | One laboratory order | lab_order_id |
| prescriptions.csv | Prescription | One prescription record | prescription_id |
| pharmacy_dispensing.csv | Pharmacy_Dispensing | One dispensing transaction | dispense_id |
| bills.csv | Bill | One bill | bill_id |
| payments.csv | Payment | One payment transaction | payment_id |
| admissions_discharge.csv | Admission | One inpatient admission | admission_id |

Target table names are based on the problem statement and subject to warehouse integration confirmation.

## 3. Execution Commands

```bash
python src/profiling/generate_data.py
python src/profiling/profile_data.py
python src/cleaning/clean_data.py
python -m pytest tests/unit/test_profiling_cleaning.py -v
```

## 4. Output Locations

- Raw datasets: data/raw/
- Cleaned datasets: data/processed/
- Quarantined records: data/quarantine/
- Profiling reports: reports/profiling/
- Cleaning reports: reports/quality/
- Testing evidence: reports/evidence/

## 5. Patient Identity Resolution

Patient identities are matched using name token, date of birth and phone token together. Name-only matching is prohibited.

Conflicting patient IDs are quarantined. Confirmed aliases are mapped to canonical patient identifiers.

The patient_cross_reference.csv file contains:

- source_system
- patient_id
- canonical_patient_key
- canonical_patient_id

The cleaned patient master contains canonical_patient_key and canonical_patient_id. Appointments, visits and admissions contain source_patient_id alongside the resolved patient_id.

## 6. Validation Rules

- Mandatory-field validation
- Duplicate detection
- Primary-key uniqueness
- Foreign-key validation
- Timestamp chronology
- Status standardisation
- Patient identity collision detection
- Financial amount validation
- Prescription and dispensing validation
- Source record-count reconciliation

## 7. Execution Results

- Source datasets: 10
- Source records: 55,096
- Clean records: 54,772
- Exception records: 324
- Unresolved identities: 2
- Record-count reconciliation: PASSED
- Automated tests: 70 passed

## 8. Incident Verification

**INC-01 – Patient Identity Collision**

Two conflicting patient identities were detected and quarantined without unsafe merging.

**INC-07 – Invalid Chronology**

Five invalid consultation records and five invalid discharge records were detected and quarantined.

Repeated cleaning execution produced identical CSV outputs.

## 9. Integration Instructions

The ETL module should consume the ten cleaned departmental CSV files from data/processed/.

The patient cross-reference file is a supplementary identity mapping output and should be handled separately.

Quarantined records must not be loaded into trusted warehouse tables. Reconciliation modules may inspect these records to identify operational exceptions.

Valid partial payments, overpayments and dispensing quantity differences are preserved for business reconciliation.

## 10. Implementation Limitations

Canonical keys are deterministic for the same input batch but are not guaranteed to remain stable when new identities are introduced. Persistent identity mapping is recommended for incremental processing.

Final warehouse column mapping, doctor references and end-to-end integration require coordination with the database and ETL engineers.