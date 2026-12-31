
# CarePoint Healthcare Data Warehouse
## Database Data Dictionary

Database: carepoint_healthcare  
Engine: MySQL 8.0  
Storage Engine: InnoDB

## 1. Core Tables

| Table | Purpose | Primary Key |
|---|---|---|
| patient | Stores central patient information | patient_key |
| patient_source_xref | Maps source patient IDs to canonical patients | xref_id |
| department | Stores hospital departments | department_key |
| doctor | Stores doctor details and department mapping | doctor_key |
| appointment | Stores patient appointment information | appointment_key |
| visit | Stores patient visit and consultation details | visit_key |
| lab_order | Stores laboratory test orders and status | lab_order_key |
| prescription | Stores prescriptions issued during visits | prescription_key |
| pharmacy_dispensing | Stores medicine dispensing records | dispense_key |
| admission | Stores patient admission and discharge details | admission_key |
| bill | Stores visit billing information | bill_key |
| payment | Stores payment transactions | payment_key |

## 2. Staging and Audit Tables

| Table | Purpose | Primary Key |
|---|---|---|
| staging_records | Temporarily stores incoming source records | staging_id |
| etl_run_control | Tracks ETL execution and record counts | run_id |
| etl_watermark | Tracks incremental processing position | watermark_id |
| data_load_audit | Records ETL data loading operations | audit_id |

## 3. Key Relationships

- Patient → Appointment
- Patient → Visit
- Patient → Admission
- Department → Doctor
- Department → Appointment
- Department → Visit
- Doctor → Appointment
- Appointment → Visit
- Visit → Lab Order
- Visit → Prescription
- Prescription → Pharmacy Dispensing
- Visit → Admission
- Visit → Bill
- Bill → Payment
- Patient → Patient Source Cross-reference

## 4. Database Validation

- Total tables: 16
- Foreign key constraints: 17
- MySQL version: 8.0.46
- Database connection: Successful
- Validation result: PASS
