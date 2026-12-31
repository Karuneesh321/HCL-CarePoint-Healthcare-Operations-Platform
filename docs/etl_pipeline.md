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
