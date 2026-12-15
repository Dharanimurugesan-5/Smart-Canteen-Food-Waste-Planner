-- =============================================================================
-- Smart Canteen Food Waste Planner (ML-05)
-- Complete MySQL 8.0 Database Schema
-- =============================================================================

CREATE DATABASE IF NOT EXISTS smart_canteen_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE smart_canteen_db;

-- 1. Users (Canteen Managers & Admins)
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(64) NOT NULL UNIQUE,
    email VARCHAR(120) NOT NULL UNIQUE,
    full_name VARCHAR(120) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(32) NOT NULL DEFAULT 'manager',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Food Items (Menu Master Table)
CREATE TABLE IF NOT EXISTS food_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    item_code VARCHAR(32) NOT NULL UNIQUE,
    item_name VARCHAR(120) NOT NULL,
    category VARCHAR(64) NOT NULL,
    unit_cost DECIMAL(10, 2) NOT NULL,
    selling_price DECIMAL(10, 2) NOT NULL,
    price_band ENUM('Budget', 'Standard', 'Premium') NOT NULL DEFAULT 'Standard',
    perishability ENUM('High', 'Medium', 'Low') NOT NULL DEFAULT 'Medium',
    shelf_life_hours INT NOT NULL DEFAULT 5,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 3. Campus / Canteen Events Calendar
CREATE TABLE IF NOT EXISTS events (
    id INT AUTO_INCREMENT PRIMARY KEY,
    event_date DATE NOT NULL,
    event_name VARCHAR(140) NOT NULL,
    event_type VARCHAR(64) NOT NULL DEFAULT 'Campus Event',
    expected_boost_pct DECIMAL(5, 2) NOT NULL DEFAULT 25.00,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_cancelled BOOLEAN NOT NULL DEFAULT FALSE,
    notes VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_events_date (event_date)
) ENGINE=InnoDB;

-- 4. Unusual Closure Days (NFR-03)
CREATE TABLE IF NOT EXISTS closure_days (
    id INT AUTO_INCREMENT PRIMARY KEY,
    closure_date DATE NOT NULL UNIQUE,
    reason VARCHAR(200) NOT NULL,
    is_closed BOOLEAN NOT NULL DEFAULT TRUE,
    corrected_by_manager BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 5. Cost & Policy Assumptions Settings
CREATE TABLE IF NOT EXISTS cost_settings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    setting_key VARCHAR(64) NOT NULL UNIQUE,
    shortage_penalty_multiplier DECIMAL(5, 2) NOT NULL DEFAULT 1.50,
    waste_penalty_multiplier DECIMAL(5, 2) NOT NULL DEFAULT 1.00,
    high_perishability_max_overprep_pct DECIMAL(5, 2) NOT NULL DEFAULT 12.00,
    medium_perishability_max_overprep_pct DECIMAL(5, 2) NOT NULL DEFAULT 25.00,
    low_perishability_max_overprep_pct DECIMAL(5, 2) NOT NULL DEFAULT 40.00,
    currency_symbol VARCHAR(8) NOT NULL DEFAULT 'INR',
    time_horizon_label VARCHAR(64) NOT NULL DEFAULT 'Next single meal service',
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 6. Inventory Records (FR-01 Reconciliation + FR-03 Stock-out Censoring)
CREATE TABLE IF NOT EXISTS inventory_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    service_date DATE NOT NULL,
    meal_slot ENUM('Breakfast', 'Lunch', 'Snacks', 'Dinner') NOT NULL,
    item_id INT NOT NULL,
    units_prepared INT NOT NULL,
    units_sold INT NOT NULL,
    leftover_units INT NOT NULL,
    other_disposal_units INT NOT NULL DEFAULT 0,
    disposal_notes VARCHAR(255) NULL,
    reconciliation_status ENUM('MATCHED', 'DOCUMENTED_DISPOSAL', 'MISMATCH') NOT NULL DEFAULT 'MATCHED',
    reconciliation_diff INT NOT NULL DEFAULT 0,
    stockout_censored BOOLEAN NOT NULL DEFAULT FALSE,
    data_origin VARCHAR(32) NOT NULL DEFAULT 'MANAGER_ENTRY',
    is_synthetic BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_inv_item FOREIGN KEY (item_id) REFERENCES food_items(id) ON DELETE CASCADE,
    UNIQUE KEY uq_inv_service_item (service_date, meal_slot, item_id),
    INDEX idx_inv_date (service_date)
) ENGINE=InnoDB;

-- 7. Demand Records (Canonical ML-05 Schema)
CREATE TABLE IF NOT EXISTS demand_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    service_date DATE NOT NULL,
    meal_slot ENUM('Breakfast', 'Lunch', 'Snacks', 'Dinner') NOT NULL,
    item_id INT NOT NULL,
    units_prepared INT NOT NULL,
    units_sold INT NOT NULL,
    leftover_units INT NOT NULL,
    price_band ENUM('Budget', 'Standard', 'Premium') NOT NULL,
    event_flag TINYINT(1) NOT NULL DEFAULT 0,
    day_type ENUM('Weekday', 'Weekend', 'Exam', 'Holiday') NOT NULL DEFAULT 'Weekday',
    closure_flag BOOLEAN NOT NULL DEFAULT FALSE,
    stockout_censored BOOLEAN NOT NULL DEFAULT FALSE,
    estimated_unconstrained_demand DECIMAL(10, 2) NOT NULL,
    data_origin VARCHAR(32) NOT NULL DEFAULT 'SYNTHETIC',
    is_synthetic BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_dem_item FOREIGN KEY (item_id) REFERENCES food_items(id) ON DELETE CASCADE,
    UNIQUE KEY uq_dem_service_item (service_date, meal_slot, item_id),
    INDEX idx_dem_date (service_date)
) ENGINE=InnoDB;

-- 8. ML Forecasts (FR-02 & FR-05)
CREATE TABLE IF NOT EXISTS forecasts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    service_date DATE NOT NULL,
    meal_slot ENUM('Breakfast', 'Lunch', 'Snacks', 'Dinner') NOT NULL,
    item_id INT NOT NULL,
    model_name VARCHAR(64) NOT NULL,
    model_version VARCHAR(64) NOT NULL,
    predicted_demand DECIMAL(10, 2) NOT NULL,
    baseline_demand DECIMAL(10, 2) NOT NULL,
    ci_lower DECIMAL(10, 2) NOT NULL,
    ci_upper DECIMAL(10, 2) NOT NULL,
    event_flag TINYINT(1) NOT NULL DEFAULT 0,
    day_type ENUM('Weekday', 'Weekend', 'Exam', 'Holiday') NOT NULL DEFAULT 'Weekday',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_fc_item FOREIGN KEY (item_id) REFERENCES food_items(id) ON DELETE CASCADE,
    INDEX idx_fc_date (service_date)
) ENGINE=InnoDB;

-- 9. Preparation Recommendations (FR-03 & NFR-01)
CREATE TABLE IF NOT EXISTS preparation_recommendations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    forecast_id INT NULL,
    item_id INT NOT NULL,
    service_date DATE NOT NULL,
    meal_slot ENUM('Breakfast', 'Lunch', 'Snacks', 'Dinner') NOT NULL,
    policy ENUM('conservative', 'balanced', 'high_service') NOT NULL DEFAULT 'balanced',
    recommended_qty INT NOT NULL,
    shelf_life_capped BOOLEAN NOT NULL DEFAULT FALSE,
    expected_waste_units DECIMAL(10, 2) NOT NULL,
    expected_shortage_units DECIMAL(10, 2) NOT NULL,
    expected_waste_cost DECIMAL(10, 2) NOT NULL,
    expected_lost_sales_cost DECIMAL(10, 2) NOT NULL,
    total_expected_cost DECIMAL(10, 2) NOT NULL,
    explanation TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_rec_fc FOREIGN KEY (forecast_id) REFERENCES forecasts(id) ON DELETE SET NULL,
    CONSTRAINT fk_rec_item FOREIGN KEY (item_id) REFERENCES food_items(id) ON DELETE CASCADE,
    INDEX idx_rec_date (service_date)
) ENGINE=InnoDB;

-- 10. Manager Overrides (FR-05)
CREATE TABLE IF NOT EXISTS manager_overrides (
    id INT AUTO_INCREMENT PRIMARY KEY,
    recommendation_id INT NULL,
    item_id INT NOT NULL,
    user_id INT NULL,
    service_date DATE NOT NULL,
    meal_slot ENUM('Breakfast', 'Lunch', 'Snacks', 'Dinner') NOT NULL,
    original_recommended_qty INT NOT NULL,
    override_qty INT NOT NULL,
    override_reason VARCHAR(255) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_ov_rec FOREIGN KEY (recommendation_id) REFERENCES preparation_recommendations(id) ON DELETE SET NULL,
    CONSTRAINT fk_ov_item FOREIGN KEY (item_id) REFERENCES food_items(id) ON DELETE CASCADE,
    CONSTRAINT fk_ov_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_ov_date (service_date)
) ENGINE=InnoDB;
