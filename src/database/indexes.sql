
-- ============================================================
-- CAREPOINT HEALTHCARE
-- Mission C: Database Performance Indexes
-- MySQL 8.0+
-- ============================================================

USE carepoint_healthcare;

-- PATIENT
CREATE INDEX idx_patient_registration
ON patient(registration_date);

-- APPOINTMENT
CREATE INDEX idx_appointment_patient
ON appointment(patient_key);

CREATE INDEX idx_appointment_department_date
ON appointment(department_key, appointment_datetime);

CREATE INDEX idx_appointment_status_date
ON appointment(status, appointment_datetime);

-- VISIT
CREATE INDEX idx_visit_patient
ON visit(patient_key);

CREATE INDEX idx_visit_department_date
ON visit(department_key, checkin_time);

CREATE INDEX idx_visit_appointment
ON visit(appointment_key);

-- LAB ORDER
CREATE INDEX idx_lab_visit
ON lab_order(visit_key);

CREATE INDEX idx_lab_status_result
ON lab_order(lab_status, result_ready_at);

-- PRESCRIPTION
CREATE INDEX idx_prescription_visit
ON prescription(visit_key);

CREATE INDEX idx_prescription_medicine
ON prescription(medicine_code);

-- PHARMACY DISPENSING
CREATE INDEX idx_dispensing_prescription
ON pharmacy_dispensing(prescription_key);

CREATE INDEX idx_dispensing_medicine
ON pharmacy_dispensing(medicine_code);

-- ADMISSION
CREATE INDEX idx_admission_patient
ON admission(patient_key);

CREATE INDEX idx_admission_dates
ON admission(admitted_at, discharged_at);

-- BILL
CREATE INDEX idx_bill_visit
ON bill(visit_key);

CREATE INDEX idx_bill_date_status
ON bill(bill_date, bill_status);

-- PAYMENT
CREATE INDEX idx_payment_bill
ON payment(bill_key);

CREATE INDEX idx_payment_status_date
ON payment(payment_status, payment_datetime);

-- PATIENT SOURCE CROSS-REFERENCE
CREATE INDEX idx_xref_patient
ON patient_source_xref(patient_key);

