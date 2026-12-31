# CarePoint Reconciliation

## 1. Purpose

The reconciliation layer checks whether related healthcare operational records agree across the patient journey and financial/clinical operations. It turns data from separate source systems into comparable results, highlights exceptions, and provides a basis for operational reporting.

The project uses synthetic data only. Reconciliation is an operational data-quality and consistency function; it is not a clinical diagnosis or treatment recommendation system.

## 2. Scope

The reconciliation work covers four related areas:

1. **Pharmacy reconciliation** — compares prescribed medicine quantities with quantities recorded as dispensed.
2. **Billing and payment reconciliation** — compares a bill's net amount with successful payments recorded against that bill.
3. **Laboratory turnaround monitoring** — calculates the time between a lab order and its result, while identifying pending, late, or chronologically invalid records.
4. **Patient journey assembly** — combines appointment, visit, lab, prescription, and admission information into a patient/visit-oriented operational view and identifies identity mismatches.

These checks complement, rather than replace, source profiling, ETL validation, database constraints, and the quality-testing workstream.

## 3. Inputs and relationships

| Reconciliation area | Main inputs                                                 | Relationship used                                                                                        |
| ------------------- | ----------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| Pharmacy            | Prescriptions, pharmacy dispensing                          | Dispensing records are grouped by prescription; dispensed quantity is compared with prescribed quantity. |
| Billing             | Bills, payments                                             | Payments are grouped by bill; only successful payments contribute to the paid amount.                    |
| Lab turnaround      | Lab orders                                                  | Order and result timestamps are compared.                                                                |
| Patient journey     | Appointments, visits, lab orders, prescriptions, admissions | Records are associated through patient, appointment, and visit identifiers.                              |

The exact column names and status values are determined by the source datasets and the implemented module. The checks should be run after the relevant datasets have been cleaned and their keys resolved.

## 4. How reconciliation works

### 4.1 Pharmacy reconciliation

The pharmacy check aggregates dispensing quantities for each prescription and compares the total with the prescribed quantity.

Conceptual calculation:

```text
total_dispensed_quantity = SUM(dispensed_quantity for a prescription)
difference = total_dispensed_quantity - prescribed_quantity
```

The implementation classifies the result into the following outcomes:

| Status                          | Meaning                                                 |
| ------------------------------- | ------------------------------------------------------- |
| `MATCHED`                       | Dispensed quantity equals prescribed quantity.          |
| `UNDER_DISPENSED`               | Dispensed quantity is less than prescribed quantity.    |
| `OVER_DISPENSED`                | Dispensed quantity is greater than prescribed quantity. |
| `INVALID_PRESCRIPTION_QUANTITY` | The prescribed quantity is invalid for comparison.      |

This makes incomplete and excessive dispensing visible for operational follow-up. It does not infer whether a prescription is medically appropriate.

### 4.2 Billing and payment reconciliation

The billing check aggregates successful payment amounts for each bill and compares the paid total with the bill's `net_amount`.

Conceptual calculation:

```text
successful_paid_amount = SUM(payment_amount where payment status is successful)
balance = bill_net_amount - successful_paid_amount
```

The implementation uses these outcomes:

| Status                | Meaning                                                   |
| --------------------- | --------------------------------------------------------- |
| `FULLY_PAID`          | Successful payments equal the bill's net amount.          |
| `UNPAID`              | No successful payment has been recorded against the bill. |
| `PARTIALLY_PAID`      | Successful payments are below the net amount.             |
| `OVERPAID`            | Successful payments exceed the net amount.                |
| `INVALID_BILL_AMOUNT` | The bill amount is invalid for reconciliation.            |

Failed, pending, or otherwise non-successful payments must not be counted as settled money. This check supports outstanding-balance and overpayment analysis. Any tolerance for currency rounding should be explicit and consistent with the database's decimal precision.

### 4.3 Late laboratory results

The lab check compares the lab order timestamp with the result timestamp and calculates turnaround time in hours.

Conceptual calculation:

```text
turnaround_hours = result_timestamp - order_timestamp
late_result = turnaround_hours > threshold_hours
```

The implemented function accepts a configurable `threshold_hours` value (default: 24 hours). It also distinguishes records that are still pending from records with invalid chronology, such as a result timestamp earlier than the order timestamp.

This check helps surface delayed results and invalid event sequences. The 24-hour default is an operational threshold used by this project, not a clinical service-level standard.

### 4.4 Patient journey assembly

The journey builder combines the appointment and visit context with related lab orders, prescriptions, and admissions. It provides a visit-centred view of the operational events associated with a patient.

The journey logic includes an identity-consistency check between the appointment and visit context. A patient identity mismatch is flagged rather than silently treated as a valid journey. Related lab orders, prescriptions, and admissions are counted or associated with the relevant visit so that downstream analytics can examine the flow of activity.

The assembled journey is intended for operational analytics such as visit activity, service utilisation, and downstream reconciliation. It should not be interpreted as a complete clinical record.

## 5. Module and execution

The reconciliation implementation is maintained in:

```text
src/
└── reconciliation/
    └── reconcile.py
```

The module exposes the reconciliation operations:

- `reconcile_pharmacy(prescriptions, dispensing)`
- `reconcile_billing(bills, payments)`
- `detect_late_lab_results(lab_orders, threshold_hours=24)`
- `build_patient_journey(appointments, visits, lab_orders, prescriptions, admissions)`

The functions operate on the supplied dataframes and return reconciliation/journey results for use by analytics, validation, tests, or reporting. The module is separate from the ETL orchestration layer: ETL is responsible for extracting, transforming, and loading data; reconciliation evaluates relationships and consistency after the required data is available.

Example invocation pattern (adapt input loading to the project's configured data source):

```python
from src.reconciliation.reconcile import (
    reconcile_pharmacy,
    reconcile_billing,
    detect_late_lab_results,
    build_patient_journey,
)

pharmacy_result = reconcile_pharmacy(prescriptions, dispensing)
billing_result = reconcile_billing(bills, payments)
lab_result = detect_late_lab_results(lab_orders, threshold_hours=24)
journey_result = build_patient_journey(
    appointments, visits, lab_orders, prescriptions, admissions
)
```

## 6. Validation and testing

The reconciliation work has focused unit tests in:

```text
tests/
└── reconciliation/
    └── test_reconciliation.py
```

The tests cover the pharmacy comparison, billing/payment comparison, and late laboratory result detection. The recorded local run for this module passed all three tests.

The wider repository test suite also includes tests for source profiling and cleaning, referential integrity, ETL transformations, incremental processing, quality checks, scorecard behaviour, and incident scenarios. Those broader tests validate neighbouring components and should not be represented as tests authored by the reconciliation module itself.

## 7. Outputs and how to interpret exceptions

Reconciliation results should be treated as exception-oriented operational data:

- matched records provide evidence that the compared values agree;
- under-/over-dispensing indicates a quantity difference requiring review;
- unpaid or partially paid bills indicate outstanding balances;
- overpaid bills indicate a possible excess payment or correction scenario;
- late lab results indicate turnaround beyond the configured threshold;
- pending lab results are not automatically late until the threshold and relevant timestamps support that conclusion;
- invalid chronology or identity mismatches indicate records that should be investigated or quarantined by the appropriate data-quality process.

An exception is a signal for review, not proof of wrongdoing or a clinical conclusion.

## 8. Relationship to the wider platform

The reconciliation layer sits after source ingestion and transformation and before or alongside business analytics:

1. Source files are profiled and cleaned.
2. ETL resolves keys and loads operational entities into the MySQL warehouse.
3. Reconciliation compares related entities and produces exception classifications.
4. SQL analytics and the Streamlit dashboard can use reconciled results to explain operational and financial performance.
5. The quality/testing workstream validates rules, edge cases, and publication controls.

This separation keeps ingestion, persistence, consistency checks, and presentation responsibilities distinct.

## 9. Known boundaries

- Reconciliation depends on correct key mapping and valid source timestamps.
- It cannot establish the truth of a source record when two systems disagree; it identifies the disagreement.
- The lab threshold is configurable and should be aligned with the organisation's operational policy before real-world use.
- Payment reconciliation must use the agreed successful-payment status and currency precision.
- The patient journey view is limited to the entities and relationships supplied to the function.
- The project uses synthetic data and is intended as a demonstration platform, not a production healthcare system.
