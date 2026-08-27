-- ============================================================
-- Workforce Productivity Trend Dashboard - Star Schema
-- Domain: Management Consulting
-- Load order: dim_departments -> dim_employees -> fact_productivity_monthly
-- ============================================================

CREATE DATABASE IF NOT EXISTS workforce_productivity;
USE workforce_productivity;

DROP TABLE IF EXISTS fact_productivity_monthly;
DROP TABLE IF EXISTS dim_employees;
DROP TABLE IF EXISTS dim_departments;

-- ------------------------------------------------------------
-- DIMENSION: DEPARTMENTS
-- ------------------------------------------------------------
CREATE TABLE dim_departments (
    department_id   INT PRIMARY KEY,
    department_name VARCHAR(100) NOT NULL,
    division         VARCHAR(50) NOT NULL
);

-- ------------------------------------------------------------
-- DIMENSION: EMPLOYEES
-- Note: source CSV intentionally contains a few duplicate rows
-- and messy text casing/spacing for data-cleaning practice.
-- Do NOT enforce UNIQUE on employee_id at import time if you
-- want to practice de-duplication in Python/SQL first.
-- ------------------------------------------------------------
CREATE TABLE dim_employees (
    employee_id       INT NOT NULL,
    first_name        VARCHAR(50),
    last_name         VARCHAR(50),
    department_id     INT,
    role_title         VARCHAR(50),
    employment_type    VARCHAR(20),
    hire_date          DATE,
    termination_date   DATE NULL,
    manager_id          INT NULL,
    status              VARCHAR(20),
    hourly_cost_rate    DECIMAL(8,2),
    FOREIGN KEY (department_id) REFERENCES dim_departments(department_id)
);

-- ------------------------------------------------------------
-- FACT: MONTHLY PRODUCTIVITY
-- Grain: one row per employee per month
-- ------------------------------------------------------------
CREATE TABLE fact_productivity_monthly (
    fact_id                  INT PRIMARY KEY,
    employee_id               INT NOT NULL,
    department_id             INT NOT NULL,
    period_date                DATE NOT NULL,          -- first day of the month
    planned_hours               DECIMAL(6,1),
    actual_hours                DECIMAL(6,1),
    overtime_hours               DECIMAL(6,1),
    pto_hours                    DECIMAL(6,1),
    billable_hours                DECIMAL(6,1),
    utilization_rate               DECIMAL(5,3),          -- billable_hours / planned_hours
    deliverables_assigned           INT,
    deliverables_completed          INT,
    absence_days                     INT,
    revenue_generated                 DECIMAL(10,2),
    total_cost                         DECIMAL(10,2),
    engagement_score                    DECIMAL(3,1),        -- 1-10 scale
    FOREIGN KEY (employee_id) REFERENCES dim_employees(employee_id),
    FOREIGN KEY (department_id) REFERENCES dim_departments(department_id)
);

-- ------------------------------------------------------------
-- Suggested indexes for Power BI / trend queries
-- ------------------------------------------------------------
CREATE INDEX idx_fact_period ON fact_productivity_monthly(period_date);
CREATE INDEX idx_fact_employee ON fact_productivity_monthly(employee_id);
CREATE INDEX idx_fact_department ON fact_productivity_monthly(department_id);

-- ------------------------------------------------------------
-- Import via MySQL client (adjust path as needed), or use
-- MySQL Workbench's Table Data Import Wizard.
-- LOCAL INFILE must be enabled on the server for this to work.
-- ------------------------------------------------------------
-- LOAD DATA LOCAL INFILE 'dim_departments.csv'
-- INTO TABLE dim_departments
-- FIELDS TERMINATED BY ',' ENCLOSED BY '"'
-- LINES TERMINATED BY '\n'
-- IGNORE 1 ROWS;

-- LOAD DATA LOCAL INFILE 'dim_employees.csv'
-- INTO TABLE dim_employees
-- FIELDS TERMINATED BY ',' ENCLOSED BY '"'
-- LINES TERMINATED BY '\n'
-- IGNORE 1 ROWS
-- (employee_id, first_name, last_name, department_id, role_title, employment_type,
--  hire_date, @term, manager_id, status, hourly_cost_rate)
-- SET termination_date = NULLIF(@term, '');

-- LOAD DATA LOCAL INFILE 'fact_productivity_monthly.csv'
-- INTO TABLE fact_productivity_monthly
-- FIELDS TERMINATED BY ',' ENCLOSED BY '"'
-- LINES TERMINATED BY '\n'
-- IGNORE 1 ROWS;
