
-- ============================================================
-- CAREPOINT: 12 BUSINESS INTELLIGENCE QUERIES
-- Database: carepoint_healthcare
-- MySQL: 8.0+
-- ============================================================

USE carepoint_healthcare;

-- Q01. Patient registration summary
SELECT
    COUNT(*) AS total_patients,
    COUNT(DISTINCT gender_code) AS gender_categories,
    COUNT(DISTINCT city) AS cities_covered
FROM patient;


-- Q02. Appointment status distribution
SELECT
    status AS appointment_status,
    COUNT(*) AS total_appointments
FROM appointment
GROUP BY status
ORDER BY total_appointments DESC;


-- Q03. Department-wise appointment volume
SELECT
    d.department_name,
    COUNT(a.appointment_key) AS total_appointments,
    SUM(CASE WHEN a.status = 'COMPLETED' THEN 1 ELSE 0 END)
        AS completed_appointments,
    SUM(CASE WHEN a.status = 'CANCELLED' THEN 1 ELSE 0 END)
        AS cancelled_appointments
FROM department d
LEFT JOIN appointment a
    ON d.department_key = a.department_key
GROUP BY d.department_key, d.department_name
ORDER BY total_appointments DESC;


-- Q04. Patient journey: appointment and visit details
SELECT
    p.canonical_patient_id,
    a.appointment_id,
    a.appointment_datetime,
    a.status AS appointment_status,
    v.visit_id,
    v.checkin_time,
    v.consultation_start,
    v.consultation_end,
    v.visit_status,
    d.department_name
FROM patient p
JOIN appointment a
    ON p.patient_key = a.patient_key
LEFT JOIN visit v
    ON a.appointment_key = v.appointment_key
LEFT JOIN department d
    ON v.department_key = d.department_key
ORDER BY a.appointment_datetime DESC;


-- Q05. Average patient waiting time by department (minutes)
SELECT
    d.department_name,
    COUNT(v.visit_key) AS total_visits,
    ROUND(
        AVG(TIMESTAMPDIFF(
            MINUTE, v.checkin_time, v.consultation_start
        )), 2
    ) AS average_wait_minutes
FROM visit v
JOIN department d
    ON v.department_key = d.department_key
WHERE v.checkin_time IS NOT NULL
  AND v.consultation_start IS NOT NULL
  AND v.consultation_start >= v.checkin_time
GROUP BY d.department_key, d.department_name
ORDER BY average_wait_minutes DESC;


-- Q06. Laboratory turnaround time
SELECT
    lab_status,
    COUNT(*) AS total_lab_orders,
    ROUND(
        AVG(TIMESTAMPDIFF(
            HOUR, ordered_at, result_ready_at
        )), 2
    ) AS average_turnaround_hours,
    SUM(
        CASE
            WHEN result_ready_at IS NULL THEN 1
            ELSE 0
        END
    ) AS pending_results
FROM lab_order
GROUP BY lab_status
ORDER BY total_lab_orders DESC;


-- Q07. Prescription versus pharmacy dispensing reconciliation
SELECT
    p.prescription_id,
    p.medicine_code,
    p.prescribed_quantity,
    COALESCE(SUM(
        CASE
            WHEN pd.dispense_status = 'DISPENSED'
            THEN pd.dispensed_quantity
            ELSE 0
        END
    ), 0) AS total_dispensed_quantity,
    p.prescribed_quantity - COALESCE(SUM(
        CASE
            WHEN pd.dispense_status = 'DISPENSED'
            THEN pd.dispensed_quantity
            ELSE 0
        END
    ), 0) AS quantity_difference,
    CASE
        WHEN COALESCE(SUM(
            CASE
                WHEN pd.dispense_status = 'DISPENSED'
                THEN pd.dispensed_quantity
                ELSE 0
            END
        ), 0) = p.prescribed_quantity THEN 'MATCHED'
        WHEN COALESCE(SUM(
            CASE
                WHEN pd.dispense_status = 'DISPENSED'
                THEN pd.dispensed_quantity
                ELSE 0
            END
        ), 0) < p.prescribed_quantity THEN 'UNDER_DISPENSED'
        ELSE 'OVER_DISPENSED'
    END AS reconciliation_status
FROM prescription p
LEFT JOIN pharmacy_dispensing pd
    ON p.prescription_key = pd.prescription_key
GROUP BY
    p.prescription_key,
    p.prescription_id,
    p.medicine_code,
    p.prescribed_quantity
ORDER BY p.prescription_id;


-- Q08. Bill versus successful payment reconciliation
SELECT
    b.bill_id,
    b.net_amount AS billed_amount,
    COALESCE(SUM(
        CASE
            WHEN p.payment_status = 'SUCCESS'
            THEN p.amount
            ELSE 0
        END
    ), 0) AS successful_paid_amount,
    b.net_amount - COALESCE(SUM(
        CASE
            WHEN p.payment_status = 'SUCCESS'
            THEN p.amount
            ELSE 0
        END
    ), 0) AS outstanding_amount,
    CASE
        WHEN COALESCE(SUM(
            CASE
                WHEN p.payment_status = 'SUCCESS'
                THEN p.amount
                ELSE 0
            END
        ), 0) = b.net_amount THEN 'FULLY_PAID'
        WHEN COALESCE(SUM(
            CASE
                WHEN p.payment_status = 'SUCCESS'
                THEN p.amount
                ELSE 0
            END
        ), 0) = 0 THEN 'UNPAID'
        WHEN COALESCE(SUM(
            CASE
                WHEN p.payment_status = 'SUCCESS'
                THEN p.amount
                ELSE 0
            END
        ), 0) < b.net_amount THEN 'PARTIALLY_PAID'
        ELSE 'OVERPAID'
    END AS payment_reconciliation_status
FROM bill b
LEFT JOIN payment p
    ON b.bill_key = p.bill_key
GROUP BY b.bill_key, b.bill_id, b.net_amount
ORDER BY outstanding_amount DESC;


-- Q09. Department-wise successful revenue
SELECT
    d.department_name,
    COUNT(DISTINCT b.bill_key) AS total_bills,
    ROUND(SUM(
        CASE
            WHEN p.payment_status = 'SUCCESS'
            THEN p.amount
            ELSE 0
        END
    ), 2) AS successful_revenue
FROM department d
JOIN visit v
    ON d.department_key = v.department_key
JOIN bill b
    ON v.visit_key = b.visit_key
LEFT JOIN payment p
    ON b.bill_key = p.bill_key
GROUP BY d.department_key, d.department_name
ORDER BY successful_revenue DESC;


-- Q10. Inpatient admission and length-of-stay analysis
SELECT
    a.admission_id,
    p.canonical_patient_id,
    a.ward_id,
    a.admitted_at,
    a.discharged_at,
    a.discharge_status,
    CASE
        WHEN a.discharged_at IS NOT NULL
        THEN ROUND(
            TIMESTAMPDIFF(
                HOUR, a.admitted_at, a.discharged_at
            ) / 24, 2
        )
        ELSE NULL
    END AS length_of_stay_days
FROM admission a
JOIN patient p
    ON a.patient_key = p.patient_key
ORDER BY a.admitted_at DESC;


-- Q11. Monthly completed visit trend
SELECT
    DATE_FORMAT(checkin_time, '%Y-%m') AS visit_month,
    COUNT(*) AS completed_visits
FROM visit
WHERE visit_status = 'COMPLETED'
  AND checkin_time IS NOT NULL
GROUP BY DATE_FORMAT(checkin_time, '%Y-%m')
ORDER BY visit_month;


-- Q12. Outstanding bills requiring payment follow-up
SELECT
    b.bill_id,
    b.bill_date,
    b.net_amount,
    COALESCE(SUM(
        CASE
            WHEN p.payment_status = 'SUCCESS'
            THEN p.amount
            ELSE 0
        END
    ), 0) AS amount_paid,
    b.net_amount - COALESCE(SUM(
        CASE
            WHEN p.payment_status = 'SUCCESS'
            THEN p.amount
            ELSE 0
        END
    ), 0) AS outstanding_amount,
    b.bill_status
FROM bill b
LEFT JOIN payment p
    ON b.bill_key = p.bill_key
GROUP BY
    b.bill_key,
    b.bill_id,
    b.bill_date,
    b.net_amount,
    b.bill_status
HAVING outstanding_amount > 0
ORDER BY outstanding_amount DESC;
