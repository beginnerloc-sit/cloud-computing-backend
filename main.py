"""
FastAPI Backend for COVID-19 Data Analytics and Visualization
Provides endpoints for data analytics, visualization, and async data uploads via AWS Lambda
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import Optional, List, Dict, Any
from datetime import datetime, date
import pandas as pd
import io
import json
import boto3
from botocore.exceptions import ClientError
import mysql.connector
from mysql.connector import Error
from pydantic import BaseModel
import logging
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="COVID-19 Analytics API",
    description="API for COVID-19 data analytics, visualization, and data management",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database configuration from environment
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'database': os.getenv('DB_DATABASE', 'covid19_db'),
    'user': os.getenv('DB_USER', 'your_username'),
    'password': os.getenv('DB_PASSWORD', 'your_password'),
    'port': int(os.getenv('DB_PORT', 3306))
}

# AWS Lambda configuration from environment
AWS_CONFIG = {
    'region': os.getenv('AWS_REGION', 'us-east-1'),
    'lambda_function_name': os.getenv('AWS_LAMBDA_FUNCTION_NAME', 'covid19-data-processor'),
    'access_key_id': os.getenv('AWS_ACCESS_KEY_ID', ''),
    'secret_access_key': os.getenv('AWS_SECRET_ACCESS_KEY', '')
}

# Initialize AWS Lambda client
lambda_client = boto3.client(
    'lambda',
    region_name=AWS_CONFIG['region'],
    aws_access_key_id=AWS_CONFIG['access_key_id'],
    aws_secret_access_key=AWS_CONFIG['secret_access_key']
)

# Pydantic models
class UploadResponse(BaseModel):
    status: str
    message: str
    request_id: str
    records_received: int

class AnalyticsQuery(BaseModel):
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    age_group: Optional[str] = None
    epi_week: Optional[str] = None

# Database connection helper
def get_db_connection():
    """Get database connection"""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Error as e:
        logger.error(f"Database connection error: {e}")
        raise HTTPException(status_code=500, detail=f"Database connection failed: {str(e)}")

# Health check endpoint
@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "COVID-19 Analytics API",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat()
    }

# ============================================================================
# ANALYTICS ENDPOINTS
# ============================================================================

@app.get("/api/analytics/infections/weekly")
async def get_weekly_infections(
    epi_year: Optional[int] = None,
    limit: int = 50
):
    """Get COVID-19 infections by epidemiological week"""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        query = """
        SELECT epi_year, epi_week, est_count
        FROM covid_infections_by_week
        """
        params = []
        
        if epi_year:
            query += " WHERE epi_year = %s"
            params.append(epi_year)
        
        query += " ORDER BY epi_year DESC, epi_week DESC LIMIT %s"
        params.append(limit)
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        total_infections = sum(r['est_count'] for r in results)
        
        return {
            "data": results,
            "summary": {
                "total_records": len(results),
                "total_infections": total_infections,
                "average_weekly": round(total_infections / len(results), 2) if results else 0
            }
        }
    finally:
        cursor.close()
        connection.close()

@app.get("/api/analytics/hospitalizations/trend")
async def get_hospitalization_trend(
    clinical_status: Optional[str] = None,
    age_group: Optional[str] = None
):
    """Get hospitalization trends over time"""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        query = """
        SELECT epi_year, epi_week, clinical_status, age_groups, 
               SUM(count) as total_count
        FROM hospitalised_cases_by_age
        """
        conditions = []
        params = []
        
        if clinical_status:
            conditions.append("clinical_status = %s")
            params.append(clinical_status)
        
        if age_group:
            conditions.append("age_groups = %s")
            params.append(age_group)
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " GROUP BY epi_year, epi_week, clinical_status, age_groups"
        query += " ORDER BY epi_year DESC, epi_week DESC"
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        return {
            "data": results,
            "summary": {
                "total_records": len(results),
                "total_cases": sum(r['total_count'] for r in results)
            }
        }
    finally:
        cursor.close()
        connection.close()

@app.get("/api/analytics/deaths/monthly")
async def get_monthly_deaths(month: Optional[str] = None):
    """Get COVID-19 deaths by month"""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        query = """
        SELECT as_of_month, age_groups, SUM(count) as total_deaths
        FROM covid_deaths_by_month
        """
        params = []
        
        if month:
            query += " WHERE as_of_month = %s"
            params.append(month)
        
        query += " GROUP BY as_of_month, age_groups ORDER BY as_of_month DESC"
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        total_deaths = sum(r['total_deaths'] for r in results)
        
        return {
            "data": results,
            "summary": {
                "total_records": len(results),
                "total_deaths": total_deaths
            }
        }
    finally:
        cursor.close()
        connection.close()

@app.get("/api/analytics/icu/utilization")
async def get_icu_utilization(epi_week: Optional[str] = None):
    """Get ICU bed utilization statistics"""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        query = """
        SELECT epi_year, epi_week, status, AVG(count) as avg_beds
        FROM icu_bed_utilisation
        """
        params = []
        
        if epi_week:
            query += " WHERE epi_week = %s"
            params.append(epi_week)
        
        query += " GROUP BY epi_year, epi_week, status"
        query += " ORDER BY epi_year DESC, epi_week DESC"
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        return {
            "data": results,
            "summary": {
                "total_records": len(results)
            }
        }
    finally:
        cursor.close()
        connection.close()

@app.get("/api/analytics/vaccination/progress")
async def get_vaccination_progress(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = 100
):
    """Get vaccination progress over time"""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        query = """
        SELECT vacc_date, received_at_least_one_dose, full_regimen, 
               minimum_protection, received_one_dose_pcttakeup,
               full_regimen_pcttakeup, minimum_protection_pcttakeup
        FROM vaccination_progress
        """
        conditions = []
        params = []
        
        if start_date:
            conditions.append("vacc_date >= %s")
            params.append(start_date)
        
        if end_date:
            conditions.append("vacc_date <= %s")
            params.append(end_date)
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY vacc_date DESC LIMIT %s"
        params.append(limit)
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        # Convert date objects to strings
        for r in results:
            if isinstance(r['vacc_date'], date):
                r['vacc_date'] = r['vacc_date'].isoformat()
        
        return {
            "data": results,
            "summary": {
                "total_records": len(results)
            }
        }
    finally:
        cursor.close()
        connection.close()

@app.get("/api/analytics/vaccination/by-age")
async def get_vaccination_by_age():
    """Get vaccination status by age group"""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("""
        SELECT age, no_minimum_protection, minimum_protection
        FROM vaccination_status_by_age
        ORDER BY age
        """)
        results = cursor.fetchall()
        
        return {
            "data": results,
            "summary": {
                "total_age_groups": len(results),
                "overall_protected": sum(r['minimum_protection'] for r in results),
                "overall_unprotected": sum(r['no_minimum_protection'] for r in results)
            }
        }
    finally:
        cursor.close()
        connection.close()

@app.get("/api/analytics/clinics")
async def get_vaccination_clinics(search: Optional[str] = None):
    """Get list of vaccination clinics"""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        query = "SELECT name, address, vaccine FROM public_health_clinics"
        params = []
        
        if search:
            query += " WHERE name LIKE %s OR address LIKE %s"
            search_param = f"%{search}%"
            params.extend([search_param, search_param])
        
        query += " ORDER BY name"
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        return {
            "data": results,
            "summary": {
                "total_clinics": len(results)
            }
        }
    finally:
        cursor.close()
        connection.close()

# ============================================================================
# VISUALIZATION ENDPOINTS
# ============================================================================

@app.get("/api/viz/infections/timeseries")
async def viz_infections_timeseries():
    """Get time series data for infections visualization"""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("""
        SELECT epi_year, epi_week, est_count
        FROM covid_infections_by_week
        ORDER BY epi_year, epi_week
        """)
        results = cursor.fetchall()
        
        return {
            "chart_type": "line",
            "x_axis": [f"{r['epi_week']}" for r in results],
            "y_axis": [r['est_count'] for r in results],
            "title": "COVID-19 Infections by Epi-week",
            "data": results
        }
    finally:
        cursor.close()
        connection.close()

@app.get("/api/viz/deaths/by-age")
async def viz_deaths_by_age():
    """Get deaths by age group for visualization"""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("""
        SELECT age_groups, SUM(count) as total_deaths
        FROM covid_deaths_by_month
        GROUP BY age_groups
        ORDER BY total_deaths DESC
        """)
        results = cursor.fetchall()
        
        return {
            "chart_type": "bar",
            "labels": [r['age_groups'] for r in results],
            "values": [r['total_deaths'] for r in results],
            "title": "COVID-19 Deaths by Age Group",
            "data": results
        }
    finally:
        cursor.close()
        connection.close()

@app.get("/api/viz/icu/status-distribution")
async def viz_icu_status():
    """Get ICU bed status distribution"""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("""
        SELECT status, AVG(count) as avg_count
        FROM icu_bed_utilisation
        GROUP BY status
        """)
        results = cursor.fetchall()
        
        return {
            "chart_type": "pie",
            "labels": [r['status'] for r in results],
            "values": [float(r['avg_count']) for r in results],
            "title": "ICU Bed Status Distribution",
            "data": results
        }
    finally:
        cursor.close()
        connection.close()

@app.get("/api/viz/vaccination/uptake-trend")
async def viz_vaccination_uptake():
    """Get vaccination uptake trend"""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("""
        SELECT vacc_date, full_regimen_pcttakeup, minimum_protection_pcttakeup
        FROM vaccination_progress
        ORDER BY vacc_date
        LIMIT 200
        """)
        results = cursor.fetchall()
        
        # Convert dates to strings
        for r in results:
            if isinstance(r['vacc_date'], date):
                r['vacc_date'] = r['vacc_date'].isoformat()
        
        return {
            "chart_type": "line",
            "x_axis": [r['vacc_date'] for r in results],
            "series": [
                {
                    "name": "Full Regimen",
                    "data": [float(r['full_regimen_pcttakeup']) for r in results]
                },
                {
                    "name": "Minimum Protection",
                    "data": [float(r['minimum_protection_pcttakeup']) for r in results]
                }
            ],
            "title": "Vaccination Uptake Trend (%)",
            "data": results
        }
    finally:
        cursor.close()
        connection.close()

@app.get("/api/viz/hospitalizations/heatmap")
async def viz_hospitalization_heatmap():
    """Get hospitalization data for heatmap visualization"""
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    
    try:
        cursor.execute("""
        SELECT epi_week, age_groups, SUM(count) as total_count
        FROM hospitalised_cases_by_age
        WHERE clinical_status = 'Hospitalised'
        GROUP BY epi_week, age_groups
        ORDER BY epi_week, age_groups
        """)
        results = cursor.fetchall()
        
        # Organize data for heatmap
        weeks = sorted(list(set(r['epi_week'] for r in results)))
        age_groups = sorted(list(set(r['age_groups'] for r in results)))
        
        heatmap_data = []
        for week in weeks:
            week_data = []
            for age in age_groups:
                value = next((r['total_count'] for r in results 
                            if r['epi_week'] == week and r['age_groups'] == age), 0)
                week_data.append(float(value))
            heatmap_data.append(week_data)
        
        return {
            "chart_type": "heatmap",
            "x_labels": age_groups,
            "y_labels": weeks,
            "data_matrix": heatmap_data,
            "title": "Hospitalizations by Week and Age Group",
            "raw_data": results
        }
    finally:
        cursor.close()
        connection.close()

# ============================================================================
# DATA UPLOAD ENDPOINTS (AWS Lambda Integration)
# ============================================================================

async def invoke_lambda(data_type: str, csv_content: str, filename: str) -> Dict[str, Any]:
    """Invoke AWS Lambda function for async data processing"""
    try:
        payload = {
            "data_type": data_type,
            "csv_content": csv_content,
            "filename": filename,
            "timestamp": datetime.now().isoformat(),
            "db_config": DB_CONFIG
        }
        
        response = lambda_client.invoke(
            FunctionName=AWS_CONFIG['lambda_function_name'],
            InvocationType='Event',  # Async invocation
            Payload=json.dumps(payload)
        )
        
        return {
            "status": "success",
            "request_id": response['ResponseMetadata']['RequestId'],
            "status_code": response['StatusCode']
        }
    except ClientError as e:
        logger.error(f"Lambda invocation error: {e}")
        raise HTTPException(status_code=500, detail=f"Lambda invocation failed: {str(e)}")

@app.post("/api/upload/icu-utilization", response_model=UploadResponse)
async def upload_icu_utilization(file: UploadFile = File(...)):
    """Upload ICU bed utilization data"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")
    
    content = await file.read()
    csv_content = content.decode('utf-8')
    
    # Validate CSV structure
    df = pd.read_csv(io.StringIO(csv_content))
    required_columns = ['epi_year', 'epi_week', 'status', 'count']
    if not all(col in df.columns for col in required_columns):
        raise HTTPException(status_code=400, detail=f"CSV must contain columns: {required_columns}")
    
    # Invoke Lambda
    result = await invoke_lambda('icu_utilization', csv_content, file.filename)
    
    return UploadResponse(
        status="processing",
        message="Data upload initiated. Processing asynchronously via Lambda.",
        request_id=result['request_id'],
        records_received=len(df)
    )

@app.post("/api/upload/hospitalizations", response_model=UploadResponse)
async def upload_hospitalizations(file: UploadFile = File(...)):
    """Upload hospitalization data"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")
    
    content = await file.read()
    csv_content = content.decode('utf-8')
    
    df = pd.read_csv(io.StringIO(csv_content))
    required_columns = ['epi_year', 'epi_week', 'clinical_status', 'age_groups', 'count']
    if not all(col in df.columns for col in required_columns):
        raise HTTPException(status_code=400, detail=f"CSV must contain columns: {required_columns}")
    
    result = await invoke_lambda('hospitalizations', csv_content, file.filename)
    
    return UploadResponse(
        status="processing",
        message="Data upload initiated. Processing asynchronously via Lambda.",
        request_id=result['request_id'],
        records_received=len(df)
    )

@app.post("/api/upload/deaths", response_model=UploadResponse)
async def upload_deaths(file: UploadFile = File(...)):
    """Upload COVID-19 deaths data"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")
    
    content = await file.read()
    csv_content = content.decode('utf-8')
    
    df = pd.read_csv(io.StringIO(csv_content))
    required_columns = ['as_of_month', 'age_groups', 'count']
    if not all(col in df.columns for col in required_columns):
        raise HTTPException(status_code=400, detail=f"CSV must contain columns: {required_columns}")
    
    result = await invoke_lambda('deaths', csv_content, file.filename)
    
    return UploadResponse(
        status="processing",
        message="Data upload initiated. Processing asynchronously via Lambda.",
        request_id=result['request_id'],
        records_received=len(df)
    )

@app.post("/api/upload/infections", response_model=UploadResponse)
async def upload_infections(file: UploadFile = File(...)):
    """Upload COVID-19 infections data"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")
    
    content = await file.read()
    csv_content = content.decode('utf-8')
    
    df = pd.read_csv(io.StringIO(csv_content))
    required_columns = ['epi_year', 'epi_week', 'est_count']
    if not all(col in df.columns for col in required_columns):
        raise HTTPException(status_code=400, detail=f"CSV must contain columns: {required_columns}")
    
    result = await invoke_lambda('infections', csv_content, file.filename)
    
    return UploadResponse(
        status="processing",
        message="Data upload initiated. Processing asynchronously via Lambda.",
        request_id=result['request_id'],
        records_received=len(df)
    )

@app.post("/api/upload/new-admissions", response_model=UploadResponse)
async def upload_new_admissions(file: UploadFile = File(...)):
    """Upload new hospitalization and ICU admission data"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")
    
    content = await file.read()
    csv_content = content.decode('utf-8')
    
    df = pd.read_csv(io.StringIO(csv_content))
    required_columns = ['epi_year', 'epi_week', 'new_admisison_type', 'count']
    if not all(col in df.columns for col in required_columns):
        raise HTTPException(status_code=400, detail=f"CSV must contain columns: {required_columns}")
    
    result = await invoke_lambda('new_admissions', csv_content, file.filename)
    
    return UploadResponse(
        status="processing",
        message="Data upload initiated. Processing asynchronously via Lambda.",
        request_id=result['request_id'],
        records_received=len(df)
    )

@app.post("/api/upload/vaccination-progress", response_model=UploadResponse)
async def upload_vaccination_progress(file: UploadFile = File(...)):
    """Upload vaccination progress data"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")
    
    content = await file.read()
    csv_content = content.decode('utf-8')
    
    df = pd.read_csv(io.StringIO(csv_content))
    required_columns = ['vacc_date', 'received_at_least_one_dose', 'full_regimen', 
                       'minimum_protection', 'received_one_dose_pcttakeup',
                       'full_regimen_pcttakeup', 'minimum_protection_pcttakeup']
    if not all(col in df.columns for col in required_columns):
        raise HTTPException(status_code=400, detail=f"CSV must contain columns: {required_columns}")
    
    result = await invoke_lambda('vaccination_progress', csv_content, file.filename)
    
    return UploadResponse(
        status="processing",
        message="Data upload initiated. Processing asynchronously via Lambda.",
        request_id=result['request_id'],
        records_received=len(df)
    )

@app.post("/api/upload/vaccination-by-age", response_model=UploadResponse)
async def upload_vaccination_by_age(file: UploadFile = File(...)):
    """Upload vaccination status by age data"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")
    
    content = await file.read()
    csv_content = content.decode('utf-8')
    
    df = pd.read_csv(io.StringIO(csv_content))
    required_columns = ['age', 'no_minimum_protection', 'minimum_protection']
    if not all(col in df.columns for col in required_columns):
        raise HTTPException(status_code=400, detail=f"CSV must contain columns: {required_columns}")
    
    result = await invoke_lambda('vaccination_by_age', csv_content, file.filename)
    
    return UploadResponse(
        status="processing",
        message="Data upload initiated. Processing asynchronously via Lambda.",
        request_id=result['request_id'],
        records_received=len(df)
    )

@app.post("/api/upload/clinics", response_model=UploadResponse)
async def upload_clinics(file: UploadFile = File(...)):
    """Upload public health clinics data"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted")
    
    content = await file.read()
    csv_content = content.decode('utf-8')
    
    df = pd.read_csv(io.StringIO(csv_content))
    required_columns = ['name', 'address', 'vaccine']
    if not all(col in df.columns for col in required_columns):
        raise HTTPException(status_code=400, detail=f"CSV must contain columns: {required_columns}")
    
    result = await invoke_lambda('clinics', csv_content, file.filename)
    
    return UploadResponse(
        status="processing",
        message="Data upload initiated. Processing asynchronously via Lambda.",
        request_id=result['request_id'],
        records_received=len(df)
    )

if __name__ == "__main__":
    import uvicorn
    host = os.getenv('API_HOST', '0.0.0.0')
    port = int(os.getenv('API_PORT', 8000))
    uvicorn.run(app, host=host, port=port)
