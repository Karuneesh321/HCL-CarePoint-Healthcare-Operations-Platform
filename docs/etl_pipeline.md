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
