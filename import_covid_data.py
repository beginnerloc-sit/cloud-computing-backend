#!/usr/bin/env python3
"""
COVID-19 Data Import Script
Reads CSV files and imports data into the database.
Supports both MySQL and PostgreSQL databases.
"""

import pandas as pd
import mysql.connector
from mysql.connector import Error
from datetime import datetime
import os
from pathlib import Path

# Database configuration
DB_CONFIG = {
    'host': 'localhost',
    'database': 'covid19_db',
    'user': 'your_username',
    'password': 'your_password',
    'port': 3306  # 3306 for MySQL, 5432 for PostgreSQL
}

# For PostgreSQL, uncomment and use psycopg2:
# import psycopg2
# from psycopg2 import Error

def get_db_connection():
    """Establish database connection."""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        
        # For PostgreSQL, use this instead:
        # connection = psycopg2.connect(
        #     host=DB_CONFIG['host'],
        #     database=DB_CONFIG['database'],
        #     user=DB_CONFIG['user'],
        #     password=DB_CONFIG['password'],
        #     port=DB_CONFIG['port']
        # )
        
        if connection.is_connected():
            print("Successfully connected to database")
            return connection
    except Error as e:
        print(f"Error connecting to database: {e}")
        return None

def import_icu_bed_utilisation(connection, data_dir):
    """Import ICU bed utilisation data."""
    print("\nImporting ICU bed utilisation data...")
    file_path = data_dir / "Average daily adult ICU bed utilisation by Epi-week.csv"
    
    df = pd.read_csv(file_path)
    cursor = connection.cursor()
    
    query = """
    INSERT INTO icu_bed_utilisation (epi_year, epi_week, status, count)
    VALUES (%s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE count = VALUES(count)
    """
    
    # For PostgreSQL, use this query instead:
    # query = """
    # INSERT INTO icu_bed_utilisation (epi_year, epi_week, status, count)
    # VALUES (%s, %s, %s, %s)
    # ON CONFLICT (epi_year, epi_week, status) 
    # DO UPDATE SET count = EXCLUDED.count
    # """
    
    records = 0
    for _, row in df.iterrows():
        cursor.execute(query, (
            int(row['epi_year']),
            row['epi_week'],
            row['status'],
            float(row['count'])
        ))
        records += 1
    
    connection.commit()
    print(f"✓ Imported {records} records into icu_bed_utilisation")
    cursor.close()

def import_hospitalised_cases(connection, data_dir):
    """Import hospitalised cases by age data."""
    print("\nImporting hospitalised cases by age...")
    file_path = data_dir / "Average daily hospitalised ! ICU cases by Epi-week.csv"
    
    df = pd.read_csv(file_path)
    cursor = connection.cursor()
    
    query = """
    INSERT INTO hospitalised_cases_by_age 
    (epi_year, epi_week, clinical_status, age_groups, count)
    VALUES (%s, %s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE count = VALUES(count)
    """
    
    records = 0
    for _, row in df.iterrows():
        cursor.execute(query, (
            int(row['epi_year']),
            row['epi_week'],
            row['clinical_status'],
            row['age_groups'],
            float(row['count'])
        ))
        records += 1
    
    connection.commit()
    print(f"✓ Imported {records} records into hospitalised_cases_by_age")
    cursor.close()

def import_covid_deaths(connection, data_dir):
    """Import COVID-19 deaths by month data."""
    print("\nImporting COVID-19 deaths by month...")
    
    # Import from both files (they have the same structure)
    file_paths = [
        data_dir / "Number of COVID-19 deaths by month.csv",
        data_dir / "NumberofCOVID19deathsbymonth.csv"
    ]
    
    cursor = connection.cursor()
    query = """
    INSERT INTO covid_deaths_by_month (as_of_month, age_groups, count)
    VALUES (%s, %s, %s)
    ON DUPLICATE KEY UPDATE count = VALUES(count)
    """
    
    total_records = 0
    for file_path in file_paths:
        if file_path.exists():
            df = pd.read_csv(file_path)
            for _, row in df.iterrows():
                cursor.execute(query, (
                    row['as_of_month'],
                    row['age_groups'],
                    int(row['count'])
                ))
                total_records += 1
    
    connection.commit()
    print(f"✓ Imported {total_records} records into covid_deaths_by_month")
    cursor.close()

def import_covid_infections(connection, data_dir):
    """Import COVID-19 infections by week data."""
    print("\nImporting COVID-19 infections by week...")
    file_path = data_dir / "Number of COVID-19 infections by Epi-week.csv"
    
    df = pd.read_csv(file_path)
    cursor = connection.cursor()
    
    query = """
    INSERT INTO covid_infections_by_week (epi_year, epi_week, est_count)
    VALUES (%s, %s, %s)
    ON DUPLICATE KEY UPDATE est_count = VALUES(est_count)
    """
    
    records = 0
    for _, row in df.iterrows():
        cursor.execute(query, (
            int(row['epi_year']),
            row['epi_week'],
            int(row['est_count'])
        ))
        records += 1
    
    connection.commit()
    print(f"✓ Imported {records} records into covid_infections_by_week")
    cursor.close()

def import_new_admissions(connection, data_dir):
    """Import new hospitalisations and ICU admissions data."""
    print("\nImporting new hospitalisations and ICU admissions...")
    file_path = data_dir / "Number_of_new_COVID_19_hospitalisations_!_ICU_admissions_by_Epi.csv"
    
    df = pd.read_csv(file_path)
    cursor = connection.cursor()
    
    query = """
    INSERT INTO new_hospitalisations_icu_admissions 
    (epi_year, epi_week, new_admission_type, count)
    VALUES (%s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE count = VALUES(count)
    """
    
    records = 0
    for _, row in df.iterrows():
        cursor.execute(query, (
            int(row['epi_year']),
            row['epi_week'],
            row['new_admisison_type'],  # Note: typo in CSV column name
            int(row['count'])
        ))
        records += 1
    
    connection.commit()
    print(f"✓ Imported {records} records into new_hospitalisations_icu_admissions")
    cursor.close()

def import_vaccination_progress(connection, data_dir):
    """Import vaccination progress data."""
    print("\nImporting vaccination progress...")
    file_path = data_dir / "ProgressofCOVID19vaccination.csv"
    
    df = pd.read_csv(file_path)
    cursor = connection.cursor()
    
    query = """
    INSERT INTO vaccination_progress 
    (vacc_date, received_at_least_one_dose, full_regimen, minimum_protection,
     received_one_dose_pcttakeup, full_regimen_pcttakeup, minimum_protection_pcttakeup)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE 
        received_at_least_one_dose = VALUES(received_at_least_one_dose),
        full_regimen = VALUES(full_regimen),
        minimum_protection = VALUES(minimum_protection),
        received_one_dose_pcttakeup = VALUES(received_one_dose_pcttakeup),
        full_regimen_pcttakeup = VALUES(full_regimen_pcttakeup),
        minimum_protection_pcttakeup = VALUES(minimum_protection_pcttakeup)
    """
    
    records = 0
    for _, row in df.iterrows():
        # Parse date in DD/MM/YYYY format
        vacc_date = datetime.strptime(row['vacc_date'], '%d/%m/%Y').date()
        
        cursor.execute(query, (
            vacc_date,
            int(row['received_at_least_one_dose']),
            int(row['full_regimen']),
            int(row['minimum_protection']),
            float(row['received_one_dose_pcttakeup']),
            float(row['full_regimen_pcttakeup']),
            float(row['minimum_protection_pcttakeup'])
        ))
        records += 1
    
    connection.commit()
    print(f"✓ Imported {records} records into vaccination_progress")
    cursor.close()

def import_public_health_clinics(connection, data_dir):
    """Import public health clinics data."""
    print("\nImporting public health clinics...")
    file_path = data_dir / "PublicHealthPreparednessClinicPHPC.csv"
    
    df = pd.read_csv(file_path)
    cursor = connection.cursor()
    
    # Clear existing data first (as clinics might change)
    cursor.execute("DELETE FROM public_health_clinics")
    
    query = """
    INSERT INTO public_health_clinics (name, address, vaccine)
    VALUES (%s, %s, %s)
    """
    
    records = 0
    for _, row in df.iterrows():
        cursor.execute(query, (
            row['name'],
            row['address'],
            row['vaccine']
        ))
        records += 1
    
    connection.commit()
    print(f"✓ Imported {records} records into public_health_clinics")
    cursor.close()

def import_vaccination_status_by_age(connection, data_dir):
    """Import vaccination status by age group data."""
    print("\nImporting vaccination status by age group...")
    file_path = data_dir / "Vaccinationstatusbyagegroup.csv"
    
    df = pd.read_csv(file_path)
    cursor = connection.cursor()
    
    query = """
    INSERT INTO vaccination_status_by_age 
    (age, no_minimum_protection, minimum_protection)
    VALUES (%s, %s, %s)
    ON DUPLICATE KEY UPDATE 
        no_minimum_protection = VALUES(no_minimum_protection),
        minimum_protection = VALUES(minimum_protection)
    """
    
    records = 0
    for _, row in df.iterrows():
        cursor.execute(query, (
            row['age'],
            int(row['no_minimum_protection']),
            int(row['minimum_protection'])
        ))
        records += 1
    
    connection.commit()
    print(f"✓ Imported {records} records into vaccination_status_by_age")
    cursor.close()

def main():
    """Main function to orchestrate data import."""
    print("=" * 60)
    print("COVID-19 Data Import Script")
    print("=" * 60)
    
    # Get data directory
    script_dir = Path(__file__).parent
    data_dir = script_dir / "data"
    
    if not data_dir.exists():
        print(f"Error: Data directory not found at {data_dir}")
        return
    
    # Connect to database
    connection = get_db_connection()
    if not connection:
        print("Failed to connect to database. Please check your configuration.")
        return
    
    try:
        # Import all datasets
        import_icu_bed_utilisation(connection, data_dir)
        import_hospitalised_cases(connection, data_dir)
        import_covid_deaths(connection, data_dir)
        import_covid_infections(connection, data_dir)
        import_new_admissions(connection, data_dir)
        import_vaccination_progress(connection, data_dir)
        import_public_health_clinics(connection, data_dir)
        import_vaccination_status_by_age(connection, data_dir)
        
        print("\n" + "=" * 60)
        print("✓ All data imported successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n✗ Error during import: {e}")
        connection.rollback()
    finally:
        if connection and connection.is_connected():
            connection.close()
            print("\nDatabase connection closed.")

if __name__ == "__main__":
    main()
