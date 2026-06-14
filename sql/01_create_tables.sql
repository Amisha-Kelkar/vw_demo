USE vw_demo;

DROP TABLE IF EXISTS stg_service_orders;
DROP TABLE IF EXISTS service_orders;
DROP TABLE IF EXISTS vehicles;
DROP TABLE IF EXISTS dealers;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    customer_id INT PRIMARY KEY,
    customer_name VARCHAR(100),
    customer_state VARCHAR(50),
    created_at DATETIME,

    source_system VARCHAR(50),
    source_file VARCHAR(255),
    batch_id VARCHAR(100),
    created_at_pipeline DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at_pipeline DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE vehicles (
    vehicle_id INT PRIMARY KEY,
    customer_id INT,
    vin VARCHAR(50),
    make VARCHAR(50),
    model VARCHAR(50),
    model_year INT,
    created_at DATETIME,

    source_system VARCHAR(50),
    source_file VARCHAR(255),
    batch_id VARCHAR(100),
    created_at_pipeline DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at_pipeline DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE TABLE dealers (
    dealer_id INT PRIMARY KEY,
    dealer_name VARCHAR(100),
    dealer_state VARCHAR(50),
    created_at DATETIME,

    source_system VARCHAR(50),
    source_file VARCHAR(255),
    batch_id VARCHAR(100),
    created_at_pipeline DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at_pipeline DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE service_orders (
    service_order_id INT PRIMARY KEY,
    vehicle_id INT,
    dealer_id INT,
    service_date DATE,
    service_type VARCHAR(100),
    status VARCHAR(50),
    amount DECIMAL(10,2),
    updated_at DATETIME,

    source_system VARCHAR(50),
    source_file VARCHAR(255),
    batch_id VARCHAR(100),
    created_at_pipeline DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at_pipeline DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (vehicle_id) REFERENCES vehicles(vehicle_id),
    FOREIGN KEY (dealer_id) REFERENCES dealers(dealer_id)
);

CREATE TABLE stg_service_orders (
    service_order_id INT,
    vehicle_id INT,
    dealer_id INT,
    service_date DATE,
    service_type VARCHAR(100),
    status VARCHAR(50),
    amount DECIMAL(10,2),
    updated_at DATETIME,

    source_system VARCHAR(50),
    source_file VARCHAR(255),
    batch_id VARCHAR(100),
    loaded_at_pipeline DATETIME
);
CREATE INDEX idx_service_orders_vehicle_id
ON service_orders(vehicle_id);

CREATE INDEX idx_service_orders_dealer_id
ON service_orders(dealer_id);

CREATE INDEX idx_service_orders_service_date
ON service_orders(service_date);

CREATE INDEX idx_service_orders_updated_at
ON service_orders(updated_at);