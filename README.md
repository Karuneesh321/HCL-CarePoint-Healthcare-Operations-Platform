# CarePoint Healthcare Operations & Patient Journey Intelligence Platform

## Day 10 – HCL Data Engineering Hackathon

**Domain:** Healthcare Data Engineering  
**Organisation:** CarePoint Multi-Specialty Hospital Network  
**Project Type:** Centralised Healthcare Operations Data Platform

## 1. Project Overview

CarePoint Healthcare Operations & Patient Journey Intelligence Platform is a centralised data engineering solution designed to integrate operational data from multiple hospital departments.

The platform consolidates patient registration, appointments, visits, laboratory orders, prescriptions, pharmacy dispensing, billing, payments and inpatient admission records into a unified MySQL data warehouse.

It uses Python, Pandas, SQL and MySQL to perform data ingestion, profiling, cleaning, validation, transformation, reconciliation and management analytics.

The system is designed to provide reliable, traceable and repeatable data processing while preventing duplicate business records and maintaining data quality.

This project focuses exclusively on healthcare operations and data engineering, not medical diagnosis or clinical decision support.

## 2. Business Objectives

- Integrate multiple hospital departmental datasets.
- Establish a unified patient reference.
- Track the operational patient journey.
- Identify duplicate, incomplete and inconsistent records.
- Reconcile prescribed and dispensed medicine quantities.
- Reconcile billing amounts against successful payments.
- Implement repeatable and idempotent ETL processing.
- Generate reliable operational analytics and management KPIs.
- Maintain data quality, auditability and exception traceability.

## 3. Technology Stack

| Component       | Technology              |
| --------------- | ----------------------- |
| Programming     | Python 3                |
| Data Processing | Pandas                  |
| Database        | MySQL                   |
| Query Language  | SQL                     |
| ETL             | Modular Python Pipeline |
| Dashboard       | Streamlit               |
| Testing         | Pytest                  |
| Version Control | Git and GitHub          |
| Configuration   | YAML / JSON             |

All processing will run locally or through the team's available MySQL environment. No AWS, Azure, GCP, paid APIs or external cloud dependencies will be used.

## 4. Source Datasets

The platform integrates the following ten synthetic datasets:

1. patient_master.csv
2. appointments.csv
3. visits.csv
4. lab_orders.csv
5. prescriptions.csv
6. pharmacy_dispensing.csv
7. bills.csv
8. payments.csv
9. admissions_discharge.csv
10. department_master.csv

Synthetic records will include deliberate duplicates, missing values, invalid references, inconsistent statuses, late-arriving records and financial mismatches for testing.

## 5. System Architecture

The platform follows the following processing workflow:

1. Source Data Ingestion – Load departmental CSV datasets.
2. Source Profiling – Analyse row counts, data types, nulls, duplicates and business keys.
3. Data Cleaning – Standardise identifiers, dates, statuses and patient references.
4. Data Quality – Validate records and separate accepted, rejected and unresolved records.
5. ETL Processing – Extract, transform and load records using reusable Python modules.
6. MySQL Warehouse – Store integrated operational data using relational tables, constraints and indexes.
7. Reconciliation – Connect the patient journey and reconcile pharmacy, billing and payment records.
8. SQL Analytics – Generate operational and financial business intelligence.
9. Management Dashboard – Present KPIs, trends, data quality and pipeline freshness.
10. Testing and Recovery – Validate incremental loads, idempotency and operational failure scenarios.

## 6. Project Modules

- `src/profiling/` – Source profiling and discovery.
- `src/cleaning/` – Data standardisation and patient identity resolution.
- `src/etl/` – Extraction, transformation, loading and incremental processing.
- `src/database/` – MySQL connection, warehouse schema and indexes.
- `src/reconciliation/` – Patient journey, pharmacy and billing reconciliation.
- `src/validation/` – Data quality rules, referential checks and scorecards.
- `src/analytics/` – SQL business intelligence queries.
- `dashboard/` – Streamlit management dashboard.
- `tests/` – Unit, integration, reconciliation and incident testing.
- `reports/` – Profiling, quality, reconciliation and execution evidence.

## 7. Mandatory Engineering Requirements

- At least eight integrated source datasets, targeting all ten.
- Relational MySQL warehouse with primary and foreign keys.
- ER diagram and data dictionary.
- Modular Python ETL implementation with logging.
- Incremental loading for at least two datasets.
- Idempotent processing and duplicate prevention.
- Integrated patient journey and reconciliation.
- At least five mandatory incident scenarios demonstrated.
- At least twelve meaningful SQL business queries.
- Management dashboard with at least six KPIs and two trend charts.
- Data freshness and quality status reporting.

## 8. Git Branching Strategy

- `main` – Final stable submission branch.
- `develop` – Shared integration and validation branch.
- `feature/profiling-cleaning` – Data profiling and cleaning.
- `feature/mysql-warehouse` – MySQL warehouse engineering.
- `feature/etl-pipeline` – Python ETL and incremental processing.
- `feature/journey-analytics` – Patient journey and business analytics.
- `feature/quality-testing` – Data quality, incident simulations and testing.

All feature branches must raise Pull Requests against `develop`.

Direct pushes to `develop` and `main` are not permitted for feature implementation.

## 9. Reliability and Data Governance

- Preserve original raw source files.
- Maintain reason codes for quarantined records.
- Avoid unsafe patient identity merging.
- Maintain ETL execution logs and run identifiers.
- Prevent duplicate business records during reruns.
- Block trusted publication when critical validation rules fail.
- Use synthetic identifiers and never use real patient information.
- Never commit database credentials or secrets.

## 10. Expected Outcome

The final deliverable is an integrated healthcare operations data platform that demonstrates end-to-end data engineering capabilities, including source integration, cleaning, MySQL warehousing, modular ETL, patient journey reconciliation, SQL analytics, data quality controls and management reporting.

Every team member should be able to explain their implementation and how it contributes to the complete platform.
