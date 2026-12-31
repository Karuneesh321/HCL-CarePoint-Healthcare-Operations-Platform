# CarePoint Healthcare - Mission D Testing Summary

## Project Information

- Project: CarePoint Healthcare Operations & Patient Journey Intelligence Platform
- Contributor: Deekshith R
- Date: 31 December 2026
- Mission: D - Modular ETL Pipeline
- Branch: feature/etl-pipeline

## 1. Baseline Execution

| Metric | Result |
|---|---:|
| Original source datasets | 11 |
| Logical datasets | 12 |
| Cleaned source records | 59,780 |
| Derived doctor records | 50 |
| Total records read | 59,830 |
| Inserted records | 59,830 |
| Updated records | 0 |
| Rejected records | 0 |
| Successful datasets | 12/12 |

## 2. Final Idempotency Validation

| Metric | Result |
|---|---:|
| Records read | 59,830 |
| Inserted | 0 |
| Updated | 0 |
| Unchanged | 59,830 |
| Rejected | 0 |
| Replay consistency | 100% |

## 3. Automated Regression Tests

| Category | Passed |
|---|---:|
| Transformation tests | 14 |
| Incremental processing tests | 11 |
| Decimal precision regression tests | 12 |
| Total | 37 |

Final execution: 37 passed in 0.63 seconds.

## 4. Mandatory Incident Validation

| Incident | Checks | Status |
|---|---:|---|
| INC-02 Late laboratory result | 4 | PASS |
| INC-03 Duplicate payment file | 5 | PASS |
| INC-05 Partial ETL failure | 7 | PASS |
| Total | 16 | PASS |

## 5. Defect Identification and Resolution

Duplicate payment replay initially produced unnecessary
updates for 16 records due to floating-point precision
artifacts in the source monetary values.

Decimal normalization using ROUND_HALF_UP and a
two-decimal scale resolved the issue.

The final full pipeline replay confirmed zero inserts,
zero updates and 59,830 unchanged records.

## 6. Reliability Features

- Business-key-based inserts and updates.
- Duplicate payment reference protection.
- Transactional dataset loading.
- Durable run-control records.
- Staging and rejection tracking.
- Incremental laboratory and payment processing.
- Non-regressing event-time watermarks.
- Failure injection and transactional rollback.
- Safe restart and idempotent replay.
- Structured execution reports and logging.

## 7. Execution Commands

Full pipeline:

    python -m scripts.run_pipeline --mode full --source-dir data/processed

Incremental pipeline:

    python -m scripts.run_pipeline --mode incremental --source-dir data/processed

Incident validation:

    python -m scripts.test_etl_incidents

Regression tests:

    python -m pytest tests/unit/test_etl_transform.py tests/unit/test_etl_incremental.py tests/unit/test_etl_decimal_precision.py -q

## 8. Evidence

- reports/etl/full_20261231_131355_658956.csv
- reports/etl/full_20261231_131822_195571.csv
- reports/etl/incident_validation.json
- screenshots/etl/

## 9. Implementation Boundaries

Incremental processing compares incoming records using
business keys rather than exclusively filtering by event
timestamps. This preserves late-arriving corrections.

Transactions are committed per dataset. A failed dataset
is rolled back without reversing previously committed
datasets.

Incident validation requires a populated synthetic
baseline warehouse and processed source files.
The source directory defaults to data/processed and
can be overridden using CAREPOINT_SOURCE_DIR.

## 10. Final Result

All 37 dedicated automated regression tests passed.
All three assigned incidents passed 16 validation checks.
Full pipeline replay achieved 100% record consistency.

Mission D technical acceptance verification: PASS.
