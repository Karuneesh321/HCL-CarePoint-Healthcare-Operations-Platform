# CarePoint Healthcare Operations & Patient Journey Intelligence Platform — Architecture

## 1. Architecture overview

CarePoint is a local, modular healthcare operations data platform that brings together operational records from multiple synthetic source datasets. It profiles and cleans source data, resolves patient identity references, loads structured entities into a MySQL warehouse, performs reconciliation and quality checks, and exposes operational insights through SQL analytics and a Streamlit dashboard.

The architecture is designed around clear separation of responsibilities:

- **Data sources** provide the operational records.
- **Profiling and cleaning** assess source structure and prepare reliable records.
- **ETL** extracts, transforms, validates, and loads data, including incremental processing.
- **MySQL** provides the relational warehouse and audit/run-control persistence.
- **Reconciliation and quality controls** identify inconsistent relationships and prevent unsafe publication.
- **Analytics and dashboard** present operational and financial indicators.

The platform is designed for local execution with Python, Pandas, SQL, MySQL, and Streamlit. Cloud services and paid external APIs are not required. All project data is synthetic.

## 2. High-level architecture

```mermaid
flowchart TD
    A[Ten synthetic source datasets] --> B[Source profiling and discovery]
    B --> C[Cleaning and standardisation]
    C --> D[Patient identity resolution and cross-reference mapping]
    D --> E[ETL extraction]
    E --> F[Transformation and validation]
    F --> G[Staging and run control]
    G --> H[MySQL operational warehouse]
    H --> I[Reconciliation]
    H --> J[SQL business analytics]
    I --> J
    I --> K[Data quality results and exception outputs]
    K --> L[Publication / reporting checks]
    J --> M[Streamlit dashboard]
    L --> M
```

## 3. Source data layer

The platform integrates the following ten source datasets:

| Dataset                    | Purpose                                             |
| -------------------------- | --------------------------------------------------- |
| `patient_master.csv`       | Patient master and demographic/identity attributes. |
| `appointments.csv`         | Appointment bookings and scheduling outcomes.       |
| `visits.csv`               | Actual patient visits and encounter details.        |
| `lab_orders.csv`           | Laboratory orders and result information.           |
| `prescriptions.csv`        | Prescribed medicines and quantities.                |
| `pharmacy_dispensing.csv`  | Pharmacy dispensing transactions.                   |
| `bills.csv`                | Patient billing and bill amounts.                   |
| `payments.csv`             | Payment transactions against bills.                 |
| `admissions_discharge.csv` | Admission and discharge events.                     |
| `department_master.csv`    | Department reference information.                   |

The ETL implementation also derives or handles supporting entities such as doctors and patient cross-reference mappings. These are warehouse/interface entities, not additional claims about the original ten source files.

Source data is synthetic and is stored under the repository's data directories. Raw source records should remain unchanged; cleaning and transformation should create downstream representations rather than silently overwrite the original input.

## 4. Profiling, cleaning, and identity resolution

The profiling and cleaning layer examines source availability, structure, required fields, key uniqueness, data types, valid values, chronology, and referential relationships.

Its responsibilities include:

- checking that expected source files and columns are available;
- identifying missing required values and duplicate business/primary keys;
- standardising data types, dates, timestamps, and numeric values;
- detecting invalid chronology and invalid quantities or amounts;
- checking foreign-key references across source datasets;
- separating invalid records for quarantine/review;
- resolving patient aliases or source-specific identifiers through a canonical patient mapping and cross-reference entity.

Patient identity resolution is important because one person may be represented by different source-system identifiers. The platform uses canonical patient identity and source cross-reference information to connect records without assuming that two similar-looking records necessarily represent the same person.

## 5. ETL architecture

The ETL layer is modular. Its main responsibilities are separated into extraction, transformation, staging, loading, incremental processing, run control, and orchestration.

```mermaid
flowchart TD
    A[Pipeline entry point] --> B[Orchestrator]
    B --> C[Extract source data]
    C --> D[Transform and standardise]
    D --> E[Validate keys and business rules]
    E --> F{Valid records?}
    F -->|Yes| G[Stage and load]
    F -->|No| H[Reject / quarantine and audit]
    G --> I[Insert, update, or unchanged]
    I --> J[Update run control and watermark]
    H --> J
    J --> K[Run summary and ETL report]
```

### 5.1 Extraction

Extraction reads configured source datasets and records the number of rows read. The pipeline handles the source-to-target mapping needed to load the relevant warehouse entities.

### 5.2 Transformation

Transformation standardises source values and prepares target records. This includes data-type conversion, date/time handling, numeric precision, null handling, business-key handling, and foreign-key resolution. Records that fail required validation are rejected rather than being loaded as valid warehouse rows.

### 5.3 Staging and loading

Staging provides an intermediate persistence point for incoming records and supports auditability and controlled loading. The loader applies business-key-based insert/update/unchanged logic so that repeated processing does not create duplicate warehouse records.

### 5.4 Run control and audit

Run-control records track pipeline execution and dataset-level processing outcomes. Audit information supports investigation of what was processed and whether a run succeeded or failed. The warehouse also contains watermark state for supported incremental datasets.

### 5.5 Incremental processing

Incremental processing is implemented for **lab orders** and **payments**. Watermarks track progress so later runs can focus on newly eligible or changed source records rather than reprocessing every record as new. Watermarks must not move backwards. The implementation also accounts for late laboratory results and duplicate payment replay scenarios.

### 5.6 Idempotency and recovery

The loader compares incoming records with existing target records using business keys and the implementation's change-detection logic. A repeated full load of the same input should result in records being classified as unchanged, rather than inserted again.

The local integration run on 31 December 2026 processed 59,830 rows on the initial full load. A subsequent full run read the same 59,830 rows and reported 0 inserted, 0 updated, 59,830 unchanged, and 0 rejected. This is evidence of idempotent behaviour for that tested dataset and environment.

The ETL implementation includes run-control and recovery handling intended to support controlled restart after failures. Recovery behaviour should be assessed with the corresponding tests and incident evidence rather than inferred solely from a successful full load.

## 6. MySQL warehouse layer

MySQL is the relational persistence layer. The core warehouse entities include:

- `patient`
- `patient_source_xref`
- `department`
- `doctor`
- `appointment`
- `visit`
- `lab_order`
- `prescription`
- `pharmacy_dispensing`
- `admission`
- `bill`
- `payment`

Supporting ETL/staging tables include:

- `staging_records`
- `etl_run_control`
- `etl_watermark`
- `data_load_audit`

Primary keys identify records, foreign keys enforce supported relationships, and indexes support joins and common query patterns. The schema is designed to represent the operational journey from appointment and visit through laboratory, prescription, pharmacy, admission, billing, and payment activity.

A simplified relationship view:

```mermaid
erDiagram
    PATIENT ||--o{ APPOINTMENT : books
    PATIENT ||--o{ VISIT : attends
    DEPARTMENT ||--o{ APPOINTMENT : schedules
    DEPARTMENT ||--o{ VISIT : handles
    DOCTOR ||--o{ APPOINTMENT : assigned
    DOCTOR ||--o{ VISIT : attends
    APPOINTMENT ||--o| VISIT : results_in
    VISIT ||--o{ LAB_ORDER : generates
    VISIT ||--o{ PRESCRIPTION : creates
    PRESCRIPTION ||--o{ PHARMACY_DISPENSING : dispensed_as
    VISIT ||--o{ BILL : billed_as
    BILL ||--o{ PAYMENT : settled_by
    VISIT ||--o{ ADMISSION : may_lead_to
    PATIENT ||--o{ ADMISSION : admitted
    PATIENT ||--o{ PATIENT_SOURCE_XREF : identified_by
```

This diagram is a conceptual view of the principal relationships. The actual SQL schema and foreign-key definitions are authoritative for exact cardinality and column names.

## 7. Reconciliation layer

The reconciliation module compares related operational records after the required datasets are available. Its main functions cover:

- prescription quantity versus pharmacy dispensing quantity;
- bill net amount versus successful payment totals;
- laboratory order-to-result turnaround and invalid chronology;
- patient journey assembly across appointments, visits, lab orders, prescriptions, and admissions.

Reconciliation results classify matched records and exceptions such as under-dispensing, over-dispensing, unpaid/partially paid/overpaid bills, late lab results, invalid bill or prescription quantities, and patient identity mismatches.

The reconciliation layer identifies inconsistencies for operational review. It does not independently correct source data or make clinical decisions.

## 8. Data quality and publication controls

Quality checks cover required fields, valid values, primary-key uniqueness, foreign-key integrity, chronology, numeric constraints, and reconciliation consistency.

The quality framework calculates dataset-level outcomes and a scorecard. Critical failures can block publication, while warning-level issues can be reported for review according to configured rules. Quarantined/rejected records and audit information preserve visibility into data that was not accepted.

The quality/testing workstream owns the broader test suite and publication-gate validation. Reconciliation provides domain-specific comparison results that can feed those controls.

## 9. Analytics and presentation

### 9.1 SQL analytics

The business analytics layer contains twelve planned business queries in `src/analytics/business_queries.sql`. The query topics cover:

1. patient registration;
2. appointment distribution;
3. department appointment volume;
4. patient journey;
5. waiting time;
6. laboratory turnaround;
7. prescription versus dispensing;
8. bill versus payment reconciliation;
9. department revenue;
10. admission length of stay;
11. monthly completed visits;
12. outstanding bills.

These queries convert the warehouse data into operational and financial measures for management analysis. They should be executed against the actual schema and validated against representative records before being treated as final dashboard metrics.

### 9.2 Streamlit dashboard

The dashboard is intended to provide a management-oriented view of the platform, including:

- headline operational KPI tiles;
- department-level comparisons;
- time-series trends;
- reconciliation and data-quality indicators;
- ETL freshness and latest successful run information.

The dashboard consumes warehouse/analytics outputs. It should not contain a second independent implementation of business rules that conflicts with the SQL and reconciliation layers.

## 10. Repository organisation

The main project areas are organised as follows:

```text
CarePoint/
├── config/                 # Pipeline, source mapping, and validation configuration
├── data/
│   ├── raw/                # Original synthetic source datasets
│   ├── staging/            # Intermediate data
│   ├── processed/          # Cleaned/transformed outputs
│   ├── quarantine/         # Invalid or rejected records
│   └── sample_batches/     # Incremental/test batches
├── src/
│   ├── profiling/          # Source discovery and profiling
│   ├── cleaning/           # Cleaning and identity preparation
│   ├── etl/                # Extraction, transformation, load, orchestration
│   ├── database/           # MySQL connection and SQL schema objects
│   ├── reconciliation/     # Journey and financial/operational reconciliation
│   ├── validation/         # Data-quality checks and scorecard logic
│   ├── analytics/          # SQL business queries
│   └── utils/              # Shared utilities
├── scripts/                # Pipeline and database entry points
├── dashboard/              # Streamlit application
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── reconciliation/
│   └── incidents/
├── reports/                # ETL, profiling, quality, and reconciliation outputs
├── docs/                   # Architecture, workflow, and technical documentation
└── requirements.txt
```

The exact files present in a given branch may evolve as team pull requests are merged.

## 11. Execution environment and configuration

The platform is designed to run locally:

- Python 3 for application and pipeline code;
- Pandas for dataframe processing;
- MySQL for relational persistence;
- SQL for warehouse and business analytics;
- Streamlit for the dashboard;
- pytest for automated tests.

Database connection values are supplied through local environment configuration. A template such as `.env.example` documents required variable names; the actual `.env` file and passwords must remain local and must never be committed. Credentials must not be embedded in source code, screenshots, reports, or documentation.

## 12. Failure handling and observability

The ETL pipeline records dataset-level processing outcomes and produces run summaries/reports. Run-control, staging, watermark, and audit structures provide visibility into execution and support investigation.

Important failure and exception scenarios include:

- patient identity collision;
- late laboratory result;
- duplicate payment file/replay;
- prescription and dispensing mismatch;
- partial ETL failure;
- billing correction after payment;
- invalid event chronology.

These scenarios are addressed through the corresponding implementation and test workstreams. A test passing demonstrates the tested behaviour under its test conditions; it does not imply that every possible production failure has been eliminated.

## 13. Security, privacy, and scope boundaries

- Only synthetic patient and transaction data is used.
- Credentials and local environment files are excluded from version control.
- The platform is an engineering demonstration and is not certified for production healthcare use.
- It is not a clinical decision-support or diagnostic system.
- Any real deployment would require security, privacy, access-control, audit, retention, resilience, and regulatory reviews beyond this project.

## 14. Architecture explanation and end-to-end flow

In simple terms, CarePoint receives operational data from different healthcare departments. The profiling and cleaning layer checks whether each source is structurally and logically usable and resolves patient identifiers. The ETL pipeline then transforms those records into consistent target entities and loads them into MySQL. Staging and run-control tables track processing, while watermarks support incremental lab-order and payment loads.

Once the data is in the warehouse, reconciliation compares related records—for example, whether dispensed quantities match prescriptions and whether successful payments settle bills. Quality checks identify invalid records and calculate data-quality outcomes. SQL queries derive business measures, and the Streamlit dashboard is intended to display the results for operational understanding.

The architecture is modular so each team workstream can develop and test its part independently, then integrate through shared source/target contracts and the common warehouse.

## 15. Verified implementation evidence and remaining validation

The following points were verified in the local integration environment on 31 December 2026:

- the full pytest suite collected and passed **143 tests**;
- the first full ETL execution loaded **59,830 records** with no rejected records;
- the subsequent full ETL execution read the same **59,830 records**, with **0 inserted, 0 updated, 59,830 unchanged, and 0 rejected**;
- the ETL pipeline completed successfully.

These results demonstrate successful integration and idempotent reprocessing for the tested local data and configuration. They do not by themselves prove that every dashboard page, every SQL query, or every possible incident scenario has been manually verified. Those items should be reported as complete only after their own execution evidence is available.
