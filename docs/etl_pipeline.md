# CarePoint Modular ETL Pipeline

## Mission D - Python ETL Engineering

Author: Deekshith R

## Extraction Module

- Supports ten departmental datasets and patient cross-reference.
- Validates source file availability and required columns.
- Preserves identifiers using string-based CSV ingestion.
- Calculates SHA-256 checksums for source traceability.
- Captures source filename and extracted record counts.
- Preserves original source files without modification.

## Integration

Consumes cleaned datasets produced by Mission A and B.
The target warehouse follows the Mission C MySQL schema.

## Planned Reliability Controls

- Transactional database loading.
- Incremental processing.
- Watermark management.
- Idempotent upserts.
- Durable run-control.
- Partial-load failure recovery.

## Transformation Module

- Implements source-to-target mappings for all warehouse tables.
- Resolves business identifiers into numeric surrogate keys.
- Converts date, datetime, decimal and boolean values.
- Separates accepted records from transformation rejections.
- Preserves nullable laboratory result timestamps.
- Derives doctor identities from appointment records.

### Patient Identity Validation

- Unique canonical patient keys: 4,998.
- Unique canonical patient IDs: 4,998.
- Maximum canonical IDs per canonical key: 1.

### Doctor Relationship Handling

All 50 doctors are associated with multiple departments.
Doctor department keys are left NULL to avoid assigning
incorrect department ownership. Appointment-level
department relationships are preserved.

### Database Connectivity

- MySQL Server: 8.4.11.
- Database: carepoint_healthcare.
- Warehouse tables: 12.
- Python-to-MySQL connectivity: PASS.

## Transactional Loading

- Uses SQLAlchemy and MySQL InnoDB transactions.
- Resolves warehouse surrogate keys dynamically.
- Inserts new business identifiers.
- Updates modified records.
- Skips unchanged records during replay.
- Rejects conflicting payment transaction references.
- Rolls back transactions on unexpected database failures.

## ETL Execution Tracking

Reuses Mission C supporting tables:

- staging_records
- etl_run_control
- etl_watermark
- data_load_audit

Run-control records are created in independent transactions
so failed executions can be recorded after load rollback.

Successful load counts and audit updates will be committed
with warehouse changes by the pipeline orchestrator.

## Incremental ETL Strategy

Supported incremental datasets:

1. Laboratory orders.
2. Payments.

The pipeline uses business-key comparison to identify
new, modified and unchanged records.

Event-time watermarks are maintained for monitoring,
but are not used as exclusive extraction filters.

This prevents late-arriving laboratory results and
historical corrections from being silently skipped.

Watermarks must advance only after successful loading
and must never move backwards.

## Staging and Rejection Tracking

- Preserves source records as JSON payloads.
- Associates records with batch and source identifiers.
- Tracks accepted and rejected records.
- Persists rejection reasons for investigation.
- Supports transactional processing and replay.

## Full Pipeline Execution

Execution date: 31 December 2026
Batch: BASELINE_001

- Source datasets: 11
- Logical datasets including derived doctors: 12
- Cleaned source records: 59,780
- Derived doctor records: 50
- Total records processed: 59,830
- Inserted records: 59,830
- Updated records: 0
- Unchanged records: 0
- Rejected records: 0
- Successful datasets: 12/12
- Insertion success rate: 100%

Execution report:
reports/etl/full_20261231_131355_658956.csv

The baseline execution successfully loaded all
cleaned healthcare records into the MySQL warehouse.

## Decimal Precision Defect and Resolution

During INC-03 duplicate payment replay validation,
16 payment records were incorrectly classified as
updated despite containing equivalent monetary values.

Example:
- Source value: 5379.599999999999
- MySQL stored value: 5379.60

Root cause:
Floating-point precision artifacts in source data
were retained during Decimal conversion.

Solution:
Normalize decimal values to two decimal places
using Decimal.quantize and ROUND_HALF_UP before
warehouse comparison and loading.

This aligns transformed values with the MySQL
DECIMAL column scale and prevents unnecessary
updates during identical file replay.

Dedicated decimal precision regression tests
were added to prevent recurrence.
