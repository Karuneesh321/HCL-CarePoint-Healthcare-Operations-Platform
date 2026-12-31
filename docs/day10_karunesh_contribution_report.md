# Day 10 Contribution Report

**Author:** Karunesh Pandey  
**Role:** Team Lead | Integration Lead | SQL Analytics & Dashboard Developer  
**Project:** CarePoint Healthcare Operations & Patient Journey Intelligence Platform  
**Date:** 31 December 2026

## Contribution scope and evidence

This report records work attributable to Karunesh Pandey and separates it from work delivered by teammates. Evidence reviewed includes the implementation, tests, reports, screenshots, documentation, and Git history available in the repository on 31 December 2026. The current checkout is `feature/journey-analytics`. Git history shows integration merges into `develop` through pull requests #4, #5, #6, and #7; the journey analytics branch itself has not been shown as merged to `develop` in the available history.

The repository has local uncommitted changes to `dashboard/app.py` and untracked evidence/report artifacts. These working-tree items are described as local work where relevant; their presence does not establish that they were merged or delivered through a PR. Git history attributes the journey analytics and reconciliation implementation, architecture/reconciliation documentation, and associated evidence commits to Karunesh. The history also shows the following teammates as contributors: Kushi-14 (profiling, cleaning, identity resolution), ankith-tech (MySQL warehouse), PrajnaBR24 (quality and database referential-integrity work), and Deekshith R (ETL pipeline and incident reliability). This attribution is based on repository commit authorship and workstream content.

## Team leadership and integration

As team lead and integration lead, I established the initial repository and project structure, set the modular technical direction, and coordinated the feature-branch/PR workflow represented in repository history. The architecture connects profiling and cleaning, patient identity resolution, the MySQL warehouse, ETL, reconciliation, quality checks, SQL analytics, and the Streamlit presentation layer through shared data and warehouse contracts.

I coordinated five contributors across the workstreams evidenced in the repository: profiling/cleaning and identity resolution; MySQL schema and warehouse; broader data-quality and integration testing; ETL extraction, transformation, loading, incremental processing and reliability; and journey analytics/reconciliation. I synchronized feature work with `develop`, integrated the warehouse, quality, profiling/cleaning, and ETL PRs (#4–#7), and reviewed cross-workstream readiness against the shared schema and pipeline interfaces. Git history records the merge commits under my name. The ETL feature branch's own implementation commits are authored by Deekshith R; the quality and profiling feature commits are authored by PrajnaBR24/Kushi-14, and the warehouse implementation commits by ankith-tech. I do not claim those teammate implementations as my individual coding work.

The repository contains end-to-end ETL reports, integration screenshots, and a final acceptance screenshot. Those artifacts support the existence of coordinated integration and validation, while each workstream's code and test artifacts remain attributable to its author. Coordination includes integrating the branches and reviewing shared interfaces; it does not mean I personally implemented every upstream component.

## SQL business analytics

I implemented the twelve MySQL business queries in `src/analytics/business_queries.sql` and executed and verified all twelve in MySQL Workbench against the populated `carepoint_healthcare` database. The query file uses warehouse tables and business keys, groups results at the relevant operational level, and presents records or aggregates for management review:

| Query | Business purpose and implementation | Output |
|---|---|---|
| Q01 — Patient registration summary | Counts patient rows and distinct gender codes and cities. | Total patients, gender categories, cities covered. |
| Q02 — Appointment status distribution | Groups appointments by their stored `status` and orders the groups by size. | Appointment count per status. |
| Q03 — Department-wise appointment volume | Starts from `department`, left-joins appointments so departments with no appointments remain represented, and uses conditional sums for completed and cancelled counts. | Total, completed, and cancelled appointments by department. |
| Q04 — Patient journey: appointment and visit details | Joins patient to appointments, left-joins visits and visit department. The optional joins preserve appointments without a linked visit. | Patient identifier, appointment/time/status, visit/check-in/consultation details, visit status, department. |
| Q05 — Average patient waiting time by department | Joins visits to departments; computes check-in to consultation-start minutes and excludes missing or reverse-chronology timestamps. | Visit count and two-decimal average wait in minutes by department. |
| Q06 — Laboratory turnaround time | Groups lab orders by `lab_status`; averages ordered-to-result-ready hours and counts rows with no ready timestamp. | Order count, average turnaround hours, pending-result count by status. |
| Q07 — Prescription versus pharmacy dispensing reconciliation | Left-joins dispensing to prescriptions, sums only `DISPENSED` quantities, treats absent qualifying dispensing as zero, and compares totals with prescribed quantity. | Prescribed and dispensed quantities, difference, `MATCHED`, `UNDER_DISPENSED`, or `OVER_DISPENSED` per prescription. |
| Q08 — Bill versus successful payment reconciliation | Left-joins payments to bills, sums only `SUCCESS` payments, computes bill less successful paid amount, and classifies settlement. | Billed, paid, outstanding amounts, and `FULLY_PAID`, `UNPAID`, `PARTIALLY_PAID`, or `OVERPAID` per bill. |
| Q09 — Department-wise successful revenue | Joins departments through visits and bills to payments; counts distinct bills and sums only successful payment amounts. | Bill count and successful revenue by department. |
| Q10 — Inpatient admission and length-of-stay analysis | Joins admission records to patient and calculates elapsed hours divided by 24 for discharged admissions; undisclosed discharge time yields null length of stay. | Admission/patient/ward/timing/status details and length of stay in days where calculable. |
| Q11 — Monthly completed visit trend | Filters completed visits with a check-in time and groups by formatted year-month. | Chronologically ordered completed visit counts by month. |
| Q12 — Outstanding bills requiring payment follow-up | Left-joins payment to bills, sums only successful payments, and filters grouped bills with positive net amount less paid amount. | Bill/date/status, net amount, paid amount, and outstanding amount for follow-up. |

A MySQL Workbench screenshot in `docs/Execution_evidences/04_SQL_Bussiness_queries_verified.png` shows the status aggregation result against the populated database. The verified values were:

| Dataset | Status | Records |
|---|---:|---:|
| Appointment | CANCELLED | 999 |
| Appointment | COMPLETED | 5,986 |
| Appointment | NO_SHOW | 999 |
| Lab order | COMPLETED | 6,963 |
| Lab order | PENDING | 10 |
| Payment | FAILED | 50 |
| Payment | SUCCESS | 6,385 |
| Pharmacy dispensing | DISPENSED | 7,465 |

This confirms the actual status values relevant to the SQL logic, especially `SUCCESS` and `DISPENSED`. All twelve business queries were executed successfully as reported for the MySQL Workbench session; the status screenshot specifically substantiates these grouped values. This verification is not a claim that every possible business edge case was exhaustively tested.

## Reconciliation implementation

I implemented the dataframe-based reconciliation functions in `src/reconciliation/reconcile.py`:

- `reconcile_pharmacy` validates required input columns, converts quantities to numeric values, filters dispensing rows to `DISPENSED`, sums dispensed quantity per prescription, left-joins those totals to prescriptions, calculates prescribed-minus-dispensed difference, and classifies `MATCHED`, `UNDER_DISPENSED`, `OVER_DISPENSED`, or `INVALID_PRESCRIPTION_QUANTITY`.
- `reconcile_billing` validates bill/payment columns, converts monetary fields to numeric values, includes only `SUCCESS` payment rows in each bill's paid total, and computes outstanding amount. It classifies `FULLY_PAID`, `UNPAID`, `PARTIALLY_PAID`, `OVERPAID`, or `INVALID_BILL_AMOUNT`.
- `detect_late_lab_results` parses timestamps, calculates elapsed turnaround hours, applies a configurable threshold (default 24 hours), and identifies `WITHIN_THRESHOLD`, `RESULT_PENDING`, `INVALID_CHRONOLOGY`, or `LATE_RESULT`.
- `build_patient_journey` creates a visit-centred output by connecting visits to appointment patient identifiers, checks patient identity agreement, and adds per-visit counts of lab orders, prescriptions, and admissions. It validates required appointment and visit fields and the expected visit identifiers for the associated datasets.

These functions report domain exceptions; they do not repair source data or make clinical decisions. The test file `tests/reconciliation/test_reconciliation.py` contains three focused tests: pharmacy matching/under-dispensing, bill fully/partially/unpaid outcomes, and lab within-threshold/late/pending outcomes. It does not contain a direct test of `build_patient_journey`, nor does it explicitly test every classification branch such as over-dispensing, overpayment, invalid quantities/amounts, or invalid chronology.

Prajana's wider quality-testing and incident-testing responsibility is distinct. `tests/unit/`, `tests/integration/`, and `tests/incidents/` contain broader quality, referential integrity, and incident scenarios. Their implementation and reported execution results belong to the relevant workstream; they are not represented here as my reconciliation tests.

## Architecture and reconciliation documentation

I authored the architecture and reconciliation documentation in the journey analytics workstream. `docs/architecture.md` describes the source-data layer, profiling and cleaning, patient identity resolution, modular ETL, staging, run control and audit, incremental watermarks, MySQL warehouse, reconciliation, data quality/publication checks, SQL analytics, and Streamlit presentation. It also describes integration boundaries and the limits of the local synthetic-data demonstration.

The reconciliation documentation was committed at `reports/reconciliation/reconciliation.md`. It covers the business rules and calculations, statuses, module functions, input/output expectations, tests, and implementation boundaries. The requested path `docs/reconciliation.md` is not present in the repository at this checkout; the delivered reconciliation document is at the `reports/` path above. This report preserves that distinction rather than implying the absent path exists.

## Dashboard contribution and evidence

The current working tree contains a dashboard implementation in `dashboard/app.py` that connects to MySQL and presents executive KPIs, appointment distribution, department activity, monthly completed visits, laboratory status/turnaround, pharmacy and bill reconciliation summaries, and latest ETL run-control information. It uses cached SQL reads, a refresh control, and explicit connection/query error handling. The file is locally modified/untracked relative to Git history (its tracked base is empty); therefore this report identifies it as current workspace work, not as a committed or PR-integrated contribution. Screenshots under `docs/Execution_evidences/` record dashboard and section views, including patient flow, trends, reconciliation, and pipeline health.

## Day 10 integration evidence and limits

The repository includes ETL run reports under `reports/etl/`, incident-validation output, test evidence, and screenshots under `screenshots/etl/`. The architecture documentation records a local full-load run of 59,830 rows followed by a replay with 59,830 unchanged and zero inserted, updated, or rejected records. Those are integration results recorded by the project documentation and ETL artifacts; they are not SQL-query test counts. I coordinated the integrated-project review and the query/reconciliation work described above. No claim is made here that every dashboard page, every SQL edge case, or every production failure mode was exhaustively validated.
