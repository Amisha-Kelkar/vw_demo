USE vw_demo;

DROP TABLE IF EXISTS stg_vehicle_recalls;
DROP TABLE IF EXISTS vehicle_recalls;

CREATE TABLE vehicle_recalls (
    recall_id VARCHAR(100) PRIMARY KEY,
    manufacturer VARCHAR(255),
    nhtsa_campaign_number VARCHAR(100),
    report_received_date DATE,
    component VARCHAR(255),
    summary TEXT,
    consequence TEXT,
    remedy TEXT,
    notes TEXT,

    source_system VARCHAR(50),
    source_api VARCHAR(500),
    batch_id VARCHAR(100),
    created_at_pipeline DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at_pipeline DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE stg_vehicle_recalls (
    recall_id VARCHAR(100),
    manufacturer VARCHAR(255),
    nhtsa_campaign_number VARCHAR(100),
    report_received_date DATE,
    component VARCHAR(255),
    summary TEXT,
    consequence TEXT,
    remedy TEXT,
    notes TEXT,

    source_system VARCHAR(50),
    source_api VARCHAR(500),
    batch_id VARCHAR(100),
    loaded_at_pipeline DATETIME
);

CREATE INDEX idx_vehicle_recalls_component
ON vehicle_recalls(component);

CREATE INDEX idx_vehicle_recalls_report_date
ON vehicle_recalls(report_received_date);

CREATE INDEX idx_vehicle_recalls_batch_id
ON vehicle_recalls(batch_id);


USE vw_demo;

ALTER TABLE vehicle_recalls
ADD COLUMN row_hash VARCHAR(64);

ALTER TABLE stg_vehicle_recalls
ADD COLUMN row_hash VARCHAR(64);

CREATE INDEX idx_vehicle_recalls_row_hash
ON vehicle_recalls(row_hash);