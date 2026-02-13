-- COVID-19 Database Schema
-- This schema is designed to store COVID-19 related data for Singapore
-- Compatible with MySQL, PostgreSQL, and other SQL databases

-- Drop existing tables if they exist
DROP TABLE IF EXISTS icu_bed_utilisation;
DROP TABLE IF EXISTS hospitalised_cases_by_age;
DROP TABLE IF EXISTS covid_deaths_by_month;
DROP TABLE IF EXISTS covid_infections_by_week;
DROP TABLE IF EXISTS new_hospitalisations_icu_admissions;
DROP TABLE IF EXISTS vaccination_progress;
DROP TABLE IF EXISTS public_health_clinics;
DROP TABLE IF EXISTS vaccination_status_by_age;

-- Table 1: Average daily adult ICU bed utilisation by Epi-week
CREATE TABLE icu_bed_utilisation (
    id INT AUTO_INCREMENT PRIMARY KEY,
    epi_year INT NOT NULL,
    epi_week VARCHAR(10) NOT NULL,
    status VARCHAR(20) NOT NULL,
    count DECIMAL(10,2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_icu_bed (epi_year, epi_week, status)
);

CREATE INDEX idx_icu_epi_week ON icu_bed_utilisation(epi_year, epi_week);
CREATE INDEX idx_icu_status ON icu_bed_utilisation(status);

-- Table 2: Average daily hospitalised and ICU cases by Epi-week and age groups
CREATE TABLE hospitalised_cases_by_age (
    id INT AUTO_INCREMENT PRIMARY KEY,
    epi_year INT NOT NULL,
    epi_week VARCHAR(10) NOT NULL,
    clinical_status VARCHAR(20) NOT NULL,
    age_groups VARCHAR(50) NOT NULL,
    count DECIMAL(10,2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_hospitalised (epi_year, epi_week, clinical_status, age_groups)
);

CREATE INDEX idx_hosp_epi_week ON hospitalised_cases_by_age(epi_year, epi_week);
CREATE INDEX idx_hosp_clinical_status ON hospitalised_cases_by_age(clinical_status);
CREATE INDEX idx_hosp_age_groups ON hospitalised_cases_by_age(age_groups);

-- Table 3: Number of COVID-19 deaths by month
CREATE TABLE covid_deaths_by_month (
    id INT AUTO_INCREMENT PRIMARY KEY,
    as_of_month VARCHAR(10) NOT NULL,
    age_groups VARCHAR(50) NOT NULL,
    count INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_deaths (as_of_month, age_groups)
);

CREATE INDEX idx_deaths_month ON covid_deaths_by_month(as_of_month);
CREATE INDEX idx_deaths_age_groups ON covid_deaths_by_month(age_groups);

-- Table 4: Number of COVID-19 infections by Epi-week
CREATE TABLE covid_infections_by_week (
    id INT AUTO_INCREMENT PRIMARY KEY,
    epi_year INT NOT NULL,
    epi_week VARCHAR(10) NOT NULL,
    est_count INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_infections (epi_year, epi_week)
);

CREATE INDEX idx_infections_epi_week ON covid_infections_by_week(epi_year, epi_week);

-- Table 5: Number of new COVID-19 hospitalisations and ICU admissions by Epi-week
CREATE TABLE new_hospitalisations_icu_admissions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    epi_year INT NOT NULL,
    epi_week VARCHAR(10) NOT NULL,
    new_admission_type VARCHAR(20) NOT NULL,
    count INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_new_admissions (epi_year, epi_week, new_admission_type)
);

CREATE INDEX idx_new_adm_epi_week ON new_hospitalisations_icu_admissions(epi_year, epi_week);
CREATE INDEX idx_new_adm_type ON new_hospitalisations_icu_admissions(new_admission_type);

-- Table 6: Progress of COVID-19 vaccination
CREATE TABLE vaccination_progress (
    id INT AUTO_INCREMENT PRIMARY KEY,
    vacc_date DATE NOT NULL,
    received_at_least_one_dose INT NOT NULL,
    full_regimen INT NOT NULL,
    minimum_protection INT NOT NULL,
    received_one_dose_pcttakeup DECIMAL(10,2) NOT NULL,
    full_regimen_pcttakeup DECIMAL(10,2) NOT NULL,
    minimum_protection_pcttakeup DECIMAL(10,2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_vacc_date (vacc_date)
);

CREATE INDEX idx_vacc_date ON vaccination_progress(vacc_date);

-- Table 7: Public Health Preparedness Clinics (PHPC)
CREATE TABLE public_health_clinics (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    address TEXT NOT NULL,
    vaccine TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_clinic_name ON public_health_clinics(name);

-- Table 8: Vaccination status by age group
CREATE TABLE vaccination_status_by_age (
    id INT AUTO_INCREMENT PRIMARY KEY,
    age VARCHAR(20) NOT NULL,
    no_minimum_protection INT NOT NULL,
    minimum_protection INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY unique_vacc_age (age)
);

CREATE INDEX idx_vacc_status_age ON vaccination_status_by_age(age);

-- Comments explaining the schema
COMMENT ON TABLE icu_bed_utilisation IS 'Tracks daily average ICU bed utilisation by week, categorized by COVID, Non-COVID, and Empty beds';
COMMENT ON TABLE hospitalised_cases_by_age IS 'Tracks daily average of hospitalised and ICU cases by epidemiological week and age groups';
COMMENT ON TABLE covid_deaths_by_month IS 'Records COVID-19 deaths by month and age groups';
COMMENT ON TABLE covid_infections_by_week IS 'Tracks estimated COVID-19 infection counts by epidemiological week';
COMMENT ON TABLE new_hospitalisations_icu_admissions IS 'Records new COVID-19 hospitalisations and ICU admissions by week';
COMMENT ON TABLE vaccination_progress IS 'Tracks daily vaccination progress including dose counts and percentage uptake';
COMMENT ON TABLE public_health_clinics IS 'Directory of public health preparedness clinics offering COVID-19 vaccinations';
COMMENT ON TABLE vaccination_status_by_age IS 'Vaccination status breakdown by age group showing minimum protection coverage';
