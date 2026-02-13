# COVID-19 Data Analytics Platform

This project provides a complete analytics platform for COVID-19 data including:
- SQL database schema
- Data import scripts
- FastAPI REST API for analytics and visualization
- AWS Lambda integration for async data processing

## Project Structure

```
├── covid19_database_schema.sql       # Database schema
├── import_covid_data.py              # Initial data import script
├── main.py                           # FastAPI application
├── lambda_function.py                # AWS Lambda handler
├── api_requirements.txt              # FastAPI dependencies
├── lambda_requirements.txt           # Lambda dependencies
├── requirements.txt                  # Import script dependencies
├── .env.example                      # Environment variables template
├── deploy_lambda.sh                  # Lambda deployment script
├── API_Documentation.md              # Comprehensive API docs
└── data/                             # CSV data files
```

## Quick Start

### 1. Database Setup

Install Python dependencies:
```bash
pip install -r requirements.txt
```

### 2. Create the Database

First, create a database in MySQL or PostgreSQL:

**MySQL:**
```sql
CREATE DATABASE covid19_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

**PostgreSQL:**
```sql
CREATE DATABASE covid19_db ENCODING 'UTF8';
```

### 3. Create Database Tables

Run the schema file to create all tables:

**MySQL:**
```bash
mysql -u your_username -p covid19_db < covid19_database_schema.sql
```

**PostgreSQL:**
```bash
psql -U your_username -d covid19_db -f covid19_database_schema.sql
```

### 4. Configure Database Connection

Edit `import_covid_data.py` and update the `DB_CONFIG` dictionary with your database credentials:

```python
DB_CONFIG = {
    'host': 'localhost',
    'database': 'covid19_db',
    'user': 'your_username',
    'password': 'your_password',
    'port': 3306  # 3306 for MySQL, 5432 for PostgreSQL
}
```

**For PostgreSQL users:** Uncomment the PostgreSQL-specific sections in the script.

### 5. Run the Import Script

```bash
python import_covid_data.py
```

---

## FastAPI Backend Setup

### 1. Install API Dependencies

```bash
pip install -r api_requirements.txt
```

### 2. Configure Environment

Copy `.env.example` to `.env` and update with your credentials:

```bash
cp .env.example .env
```

Edit `.env`:
```env
DB_HOST=localhost
DB_DATABASE=covid19_db
DB_USER=your_username
DB_PASSWORD=your_password
AWS_LAMBDA_FUNCTION_NAME=covid19-data-processor
AWS_ACCESS_KEY_ID=your_access_key_id
AWS_SECRET_ACCESS_KEY=your_secret_access_key
```

### 3. Run the API Server

```bash
python main.py
# Or using uvicorn directly:
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- API: `http://localhost:8000`
- Interactive Docs: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## AWS Lambda Setup

### 1. Prepare Lambda Package

```bash
chmod +x deploy_lambda.sh
./deploy_lambda.sh
```

This creates `covid19-lambda-function.zip` with all dependencies.

### 2. Create IAM Role

Create an IAM role with:
- Lambda execution permissions
- VPC access (if database is in VPC)
- CloudWatch logs permissions

### 3. Deploy Lambda Function

Using AWS CLI:
```bash
aws lambda create-function \
  --function-name covid19-data-processor \
  --runtime python3.11 \
  --role arn:aws:iam::YOUR_ACCOUNT_ID:role/lambda-role \
  --handler lambda_function.lambda_handler \
  --zip-file fileb://covid19-lambda-function.zip \
  --timeout 300 \
  --memory-size 512
```

Or upload `covid19-lambda-function.zip` through AWS Console.

### 4. Update Existing Function

```bash
aws lambda update-function-code \
  --function-name covid19-data-processor \
  --zip-file fileb://covid19-lambda-function.zip
```

---

## API Features

### Analytics Endpoints

- **Weekly Infections**: `/api/analytics/infections/weekly`
- **Hospitalization Trends**: `/api/analytics/hospitalizations/trend`
- **Monthly Deaths**: `/api/analytics/deaths/monthly`
- **ICU Utilization**: `/api/analytics/icu/utilization`
- **Vaccination Progress**: `/api/analytics/vaccination/progress`
- **Vaccination by Age**: `/api/analytics/vaccination/by-age`
- **Clinic Directory**: `/api/analytics/clinics`

### Visualization Endpoints

- **Infections Time Series**: `/api/viz/infections/timeseries`
- **Deaths by Age**: `/api/viz/deaths/by-age`
- **ICU Status Distribution**: `/api/viz/icu/status-distribution`
- **Vaccination Uptake Trend**: `/api/viz/vaccination/uptake-trend`
- **Hospitalization Heatmap**: `/api/viz/hospitalizations/heatmap`

### Data Upload Endpoints

All upload endpoints accept CSV files and process them asynchronously via Lambda:

- `/api/upload/icu-utilization`
- `/api/upload/hospitalizations`
- `/api/upload/deaths`
- `/api/upload/infections`
- `/api/upload/new-admissions`
- `/api/upload/vaccination-progress`
- `/api/upload/vaccination-by-age`
- `/api/upload/clinics`

See [API_Documentation.md](API_Documentation.md) for complete API reference.

---

## Example Usage

### Query Analytics Data

```python
import requests

# Get weekly infections
response = requests.get('http://localhost:8000/api/analytics/infections/weekly?limit=10')
print(response.json())
```

### Upload New Data

```python
import requests

files = {'file': open('new_infections.csv', 'rb')}
response = requests.post('http://localhost:8000/api/upload/infections', files=files)
print(response.json())
```

### Get Visualization Data

```bash
curl http://localhost:8000/api/viz/infections/timeseries
```

## Database Tables

The schema includes 8 tables:

1. **icu_bed_utilisation** - ICU bed usage by epidemiological week
2. **hospitalised_cases_by_age** - Hospitalised and ICU cases by age group
3. **covid_deaths_by_month** - COVID-19 deaths by month and age
4. **covid_infections_by_week** - Estimated infections by week
5. **new_hospitalisations_icu_admissions** - New admissions by week
6. **vaccination_progress** - Daily vaccination statistics
7. **public_health_clinics** - Directory of vaccination clinics
8. **vaccination_status_by_age** - Vaccination coverage by age group

## CSV Files

The script imports data from the following CSV files in the `data/` directory:

- Average daily adult ICU bed utilisation by Epi-week.csv
- Average daily hospitalised ! ICU cases by Epi-week.csv
- Number of COVID-19 deaths by month.csv
- Number of COVID-19 infections by Epi-week.csv
- Number_of_new_COVID_19_hospitalisations_!_ICU_admissions_by_Epi.csv
- NumberofCOVID19deathsbymonth.csv
- ProgressofCOVID19vaccination.csv
- PublicHealthPreparednessClinicPHPC.csv
- Vaccinationstatusbyagegroup.csv

## Features

- Handles duplicate records using `ON DUPLICATE KEY UPDATE` (MySQL) or `ON CONFLICT` (PostgreSQL)
- Proper date parsing for vaccination progress data
- Error handling and transaction rollback on failure
- Progress messages for each import operation
- Supports both MySQL and PostgreSQL databases

## Troubleshooting

If you encounter errors:

1. Verify database credentials in `DB_CONFIG`
2. Ensure the database exists and schema is created
3. Check that all CSV files are in the `data/` directory
4. Verify Python dependencies are installed
5. For PostgreSQL, uncomment the PostgreSQL-specific code sections
