
-- ============================================================
-- CAREPOINT HEALTHCARE DATA WAREHOUSE
-- Mission C: MySQL Database Implementation
-- MySQL Version: 8.0+
-- ============================================================

CREATE DATABASE IF NOT EXISTS carepoint_healthcare
CHARACTER SET utf8mb4
COLLATE utf8mb4_0900_ai_ci;

USE carepoint_healthcare;

-- 1. PATIENT
CREATE TABLE IF NOT EXISTS patient (
    patient_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    canonical_patient_id VARCHAR(50) NOT NULL UNIQUE,
    name_token VARCHAR(150),
    dob DATE,
    gender_code VARCHAR(20),
    phone_token VARCHAR(50),
    city VARCHAR(100),
    registration_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- Supporting table: Patient source identity mapping
CREATE TABLE IF NOT EXISTS patient_source_xref (
    xref_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    patient_key BIGINT NOT NULL,
    source_system VARCHAR(100) NOT NULL,
    source_patient_id VARCHAR(100) NOT NULL,
    match_status VARCHAR(30) DEFAULT 'CONFIRMED',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_xref_patient
        FOREIGN KEY (patient_key)
        REFERENCES patient(patient_key),

    CONSTRAINT uq_patient_source
        UNIQUE (source_system, source_patient_id)
) ENGINE=InnoDB;

-- 2. DEPARTMENT
CREATE TABLE IF NOT EXISTS department (
    department_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    department_id VARCHAR(50) NOT NULL UNIQUE,
    department_name VARCHAR(150) NOT NULL,
    department_type VARCHAR(100),
    active_flag BOOLEAN DEFAULT TRUE
) ENGINE=InnoDB;

-- 3. DOCTOR
CREATE TABLE IF NOT EXISTS doctor (
    doctor_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    doctor_id VARCHAR(50) NOT NULL UNIQUE,
    doctor_name VARCHAR(150),
    department_key BIGINT,

    CONSTRAINT fk_doctor_department
        FOREIGN KEY (department_key)
        REFERENCES department(department_key)
) ENGINE=InnoDB;

-- 4. APPOINTMENT
CREATE TABLE IF NOT EXISTS appointment (
    appointment_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    appointment_id VARCHAR(100) NOT NULL UNIQUE,
    patient_key BIGINT NOT NULL,
    department_key BIGINT NOT NULL,
    doctor_key BIGINT,
    appointment_datetime DATETIME,
    status VARCHAR(40),
    source_system VARCHAR(100),
    source_record_id VARCHAR(100),

    CONSTRAINT fk_appointment_patient
        FOREIGN KEY (patient_key)
        REFERENCES patient(patient_key),

    CONSTRAINT fk_appointment_department
        FOREIGN KEY (department_key)
        REFERENCES department(department_key),

    CONSTRAINT fk_appointment_doctor
        FOREIGN KEY (doctor_key)
        REFERENCES doctor(doctor_key)
) ENGINE=InnoDB;

-- 5. VISIT
CREATE TABLE IF NOT EXISTS visit (
    visit_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    visit_id VARCHAR(100) NOT NULL UNIQUE,
    appointment_key BIGINT,
    patient_key BIGINT NOT NULL,
    department_key BIGINT NOT NULL,
    checkin_time DATETIME,
    consultation_start DATETIME,
    consultation_end DATETIME,
    visit_status VARCHAR(40),

    CONSTRAINT fk_visit_appointment
        FOREIGN KEY (appointment_key)
        REFERENCES appointment(appointment_key),

    CONSTRAINT fk_visit_patient
        FOREIGN KEY (patient_key)
        REFERENCES patient(patient_key),

    CONSTRAINT fk_visit_department
        FOREIGN KEY (department_key)
        REFERENCES department(department_key)
) ENGINE=InnoDB;

-- 6. LAB ORDER
CREATE TABLE IF NOT EXISTS lab_order (
    lab_order_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    lab_order_id VARCHAR(100) NOT NULL UNIQUE,
    visit_key BIGINT NOT NULL,
    test_code VARCHAR(100),
    ordered_at DATETIME,
    sample_collected_at DATETIME,
    result_ready_at DATETIME,
    lab_status VARCHAR(40),

    CONSTRAINT fk_lab_visit
        FOREIGN KEY (visit_key)
        REFERENCES visit(visit_key)
) ENGINE=InnoDB;

-- 7. PRESCRIPTION
CREATE TABLE IF NOT EXISTS prescription (
    prescription_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    prescription_id VARCHAR(100) NOT NULL UNIQUE,
    visit_key BIGINT NOT NULL,
    medicine_code VARCHAR(100),
    prescribed_quantity DECIMAL(12,2) NOT NULL,
    prescribed_at DATETIME,
    prescription_status VARCHAR(40),

    CONSTRAINT fk_prescription_visit
        FOREIGN KEY (visit_key)
        REFERENCES visit(visit_key),

    CONSTRAINT chk_prescribed_quantity
        CHECK (prescribed_quantity >= 0)
) ENGINE=InnoDB;

-- 8. PHARMACY DISPENSING
CREATE TABLE IF NOT EXISTS pharmacy_dispensing (
    dispense_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    dispense_id VARCHAR(100) NOT NULL UNIQUE,
    prescription_key BIGINT,
    medicine_code VARCHAR(100),
    dispensed_quantity DECIMAL(12,2) NOT NULL,
    dispensed_at DATETIME,
    dispense_status VARCHAR(40),

    CONSTRAINT fk_dispensing_prescription
        FOREIGN KEY (prescription_key)
        REFERENCES prescription(prescription_key),

    CONSTRAINT chk_dispensed_quantity
        CHECK (dispensed_quantity >= 0)
) ENGINE=InnoDB;

-- 9. ADMISSION
CREATE TABLE IF NOT EXISTS admission (
    admission_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    admission_id VARCHAR(100) NOT NULL UNIQUE,
    patient_key BIGINT NOT NULL,
    visit_key BIGINT,
    ward_id VARCHAR(50),
    admitted_at DATETIME,
    discharged_at DATETIME,
    discharge_status VARCHAR(40),

    CONSTRAINT fk_admission_patient
        FOREIGN KEY (patient_key)
        REFERENCES patient(patient_key),

    CONSTRAINT fk_admission_visit
        FOREIGN KEY (visit_key)
        REFERENCES visit(visit_key)
) ENGINE=InnoDB;

-- 10. BILL
CREATE TABLE IF NOT EXISTS bill (
    bill_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    bill_id VARCHAR(100) NOT NULL UNIQUE,
    visit_key BIGINT NOT NULL,
    bill_date DATE,
    consultation_charge DECIMAL(14,2) DEFAULT 0,
    lab_charge DECIMAL(14,2) DEFAULT 0,
    pharmacy_charge DECIMAL(14,2) DEFAULT 0,
    discount DECIMAL(14,2) DEFAULT 0,
    net_amount DECIMAL(14,2) NOT NULL,
    bill_status VARCHAR(40),

    CONSTRAINT fk_bill_visit
        FOREIGN KEY (visit_key)
        REFERENCES visit(visit_key),

    CONSTRAINT chk_bill_amount
        CHECK (net_amount >= 0)
) ENGINE=InnoDB;

-- 11. PAYMENT
CREATE TABLE IF NOT EXISTS payment (
    payment_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    payment_id VARCHAR(100) NOT NULL UNIQUE,
    bill_key BIGINT,
    payment_datetime DATETIME,
    amount DECIMAL(14,2) NOT NULL,
    payment_mode VARCHAR(50),
    payment_status VARCHAR(40),
    transaction_reference VARCHAR(150) UNIQUE,

    CONSTRAINT fk_payment_bill
        FOREIGN KEY (bill_key)
        REFERENCES bill(bill_key),

    CONSTRAINT chk_payment_amount
        CHECK (amount >= 0)
) ENGINE=InnoDB;


