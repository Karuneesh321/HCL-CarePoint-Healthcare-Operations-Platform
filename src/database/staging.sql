
-- ============================================================
-- CAREPOINT HEALTHCARE
-- Mission C: Staging and ETL Audit Tables
-- MySQL 8.0+
-- ============================================================

USE carepoint_healthcare;

-- 1. Generic staging table for all 10 source datasets
CREATE TABLE IF NOT EXISTS staging_records (
    staging_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    batch_id VARCHAR(100) NOT NULL,
    source_name VARCHAR(100) NOT NULL,
    source_system VARCHAR(100),
    source_record_id VARCHAR(150),

    source_payload JSON NOT NULL,

    record_status VARCHAR(30) DEFAULT 'PENDING',
    rejection_reason VARCHAR(500),

    received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed_at DATETIME,

    CONSTRAINT uq_staging_record
        UNIQUE (batch_id, source_name, source_record_id),

    CONSTRAINT chk_staging_status
        CHECK (record_status IN (
            'PENDING',
            'ACCEPTED',
            'REJECTED',
            'QUARANTINED',
            'UNRESOLVED'
        ))
) ENGINE=InnoDB;


-- 2. ETL run-control table
CREATE TABLE IF NOT EXISTS etl_run_control (
    run_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    batch_id VARCHAR(100) NOT NULL,
    source_name VARCHAR(100) NOT NULL,

    start_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    end_time DATETIME,

    execution_status VARCHAR(30) NOT NULL DEFAULT 'RUNNING',

    rows_read BIGINT DEFAULT 0,
    inserted_records BIGINT DEFAULT 0,
    updated_records BIGINT DEFAULT 0,
    rejected_records BIGINT DEFAULT 0,

    error_summary TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    INDEX idx_etl_batch (batch_id),
    INDEX idx_etl_status (execution_status)
) ENGINE=InnoDB;


-- 3. ETL watermark management
CREATE TABLE IF NOT EXISTS etl_watermark (
    watermark_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    source_name VARCHAR(100) NOT NULL UNIQUE,

    last_processed_value VARCHAR(150),

    last_successful_run_id BIGINT,

    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_watermark_run
        FOREIGN KEY (last_successful_run_id)
        REFERENCES etl_run_control(run_id)
) ENGINE=InnoDB;


-- 4. Data load audit table
CREATE TABLE IF NOT EXISTS data_load_audit (
    audit_id BIGINT AUTO_INCREMENT PRIMARY KEY,

    run_id BIGINT NOT NULL,
    target_table VARCHAR(100) NOT NULL,

    operation_type VARCHAR(30),
    affected_records BIGINT DEFAULT 0,

    audit_message TEXT,

    audit_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_audit_run
        FOREIGN KEY (run_id)
        REFERENCES etl_run_control(run_id),

    INDEX idx_audit_target (target_table)
) ENGINE=InnoDB;

