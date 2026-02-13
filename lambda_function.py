"""
AWS Lambda Function for COVID-19 Data Processing
Processes uploaded CSV data asynchronously and stores it in the database
"""

import json
import io
import logging
from datetime import datetime
import pandas as pd
import pymysql
from typing import Dict, Any

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    """
    Main Lambda handler function
    
    Expected event structure:
    {
        "data_type": "icu_utilization|hospitalizations|deaths|infections|new_admissions|vaccination_progress|vaccination_by_age|clinics",
        "csv_content": "CSV file content as string",
        "filename": "original_filename.csv",
        "timestamp": "ISO format timestamp",
        "db_config": {
            "host": "...",
            "database": "...",
            "user": "...",
            "password": "...",
            "port": 3306
        }
    }
    """
    
    try:
        logger.info(f"Lambda invoked at {datetime.now().isoformat()}")
        logger.info(f"Processing data type: {event.get('data_type')}")
        
        data_type = event['data_type']
        csv_content = event['csv_content']
        filename = event['filename']
        db_config = event['db_config']
        
        # Parse CSV content
        df = pd.read_csv(io.StringIO(csv_content))
        logger.info(f"Parsed CSV with {len(df)} records")
        
        # Connect to database
        connection = pymysql.connect(
            host=db_config['host'],
            user=db_config['user'],
            password=db_config['password'],
            database=db_config['database'],
            port=db_config['port'],
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        
        # Process based on data type
        processor_map = {
            'icu_utilization': process_icu_utilization,
            'hospitalizations': process_hospitalizations,
            'deaths': process_deaths,
            'infections': process_infections,
            'new_admissions': process_new_admissions,
            'vaccination_progress': process_vaccination_progress,
            'vaccination_by_age': process_vaccination_by_age,
            'clinics': process_clinics
        }
        
        if data_type not in processor_map:
            raise ValueError(f"Unknown data type: {data_type}")
        
        # Process the data
        records_processed = processor_map[data_type](connection, df)
        
        connection.close()
        
        logger.info(f"Successfully processed {records_processed} records")
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'status': 'success',
                'message': f'Processed {records_processed} records',
                'data_type': data_type,
                'filename': filename,
                'timestamp': datetime.now().isoformat()
            })
        }
        
    except Exception as e:
        logger.error(f"Error processing data: {str(e)}", exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({
                'status': 'error',
                'message': str(e),
                'timestamp': datetime.now().isoformat()
            })
        }

def process_icu_utilization(connection, df: pd.DataFrame) -> int:
    """Process ICU bed utilization data"""
    cursor = connection.cursor()
    
    query = """
    INSERT INTO icu_bed_utilisation (epi_year, epi_week, status, count)
    VALUES (%s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE count = VALUES(count)
    """
    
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
    cursor.close()
    return records

def process_hospitalizations(connection, df: pd.DataFrame) -> int:
    """Process hospitalization data"""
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
    cursor.close()
    return records

def process_deaths(connection, df: pd.DataFrame) -> int:
    """Process COVID-19 deaths data"""
    cursor = connection.cursor()
    
    query = """
    INSERT INTO covid_deaths_by_month (as_of_month, age_groups, count)
    VALUES (%s, %s, %s)
    ON DUPLICATE KEY UPDATE count = VALUES(count)
    """
    
    records = 0
    for _, row in df.iterrows():
        cursor.execute(query, (
            row['as_of_month'],
            row['age_groups'],
            int(row['count'])
        ))
        records += 1
    
    connection.commit()
    cursor.close()
    return records

def process_infections(connection, df: pd.DataFrame) -> int:
    """Process COVID-19 infections data"""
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
    cursor.close()
    return records

def process_new_admissions(connection, df: pd.DataFrame) -> int:
    """Process new admissions data"""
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
            row['new_admisison_type'],  # Note: typo in original CSV
            int(row['count'])
        ))
        records += 1
    
    connection.commit()
    cursor.close()
    return records

def process_vaccination_progress(connection, df: pd.DataFrame) -> int:
    """Process vaccination progress data"""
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
        vacc_date = pd.to_datetime(row['vacc_date'], format='%d/%m/%Y').date()
        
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
    cursor.close()
    return records

def process_vaccination_by_age(connection, df: pd.DataFrame) -> int:
    """Process vaccination by age data"""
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
    cursor.close()
    return records

def process_clinics(connection, df: pd.DataFrame) -> int:
    """Process public health clinics data"""
    cursor = connection.cursor()
    
    # Clear existing data first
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
    cursor.close()
    return records
