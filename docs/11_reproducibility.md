# Reproducibility

## 1. Purpose

The goal is to make the project understandable and repeatable for another developer, reviewer, recruiter, or future version of myself.

The project includes:

- Autobahn API data collection
- Airflow orchestration
- PostgreSQL raw data storage
- dbt transformation models
- Business logic marts
- Streamlit application
- Docker-based deployment
- Documentation

Reproducibility means that another person should be able to understand the project structure, install the required tools, run the pipeline, rebuild the dbt models, start the Streamlit app, and validate that the final outputs are working.

This document focuses on practical reproduction steps.

---

## 2. Project Reproducibility Scope

This project can be reproduced at two levels.

### 2.1 Full pipeline reproduction

Full reproduction means running the complete flow:

```text
Autobahn API
    ↓
Airflow snapshot collection
    ↓
PostgreSQL raw storage
    ↓
dbt staging and transformation
    ↓
dbt marts
    ↓
Streamlit application
```

This requires Airflow, PostgreSQL, dbt, Docker, and the Streamlit app to work together.

### 2.2 Application-only reproduction

Application-only reproduction means running the Streamlit app against an already prepared PostgreSQL database that contains the final mart tables.

This is useful when the pipeline has already been executed and the user only wants to view the app.

---

## 3. Main Technologies Required

The project uses the following main tools.

| Tool | Purpose |
|---|---|
| Python | API collection scripts, Streamlit application, data handling |
| Apache Airflow | Scheduled API snapshot collection |
| PostgreSQL | Raw, staging, preparation, and mart storage |
| dbt | SQL transformations and modelling |
| Docker | Running Airflow, PostgreSQL, and Streamlit services |
| Streamlit | Final interactive application |
| Git | Version control |
| GitHub | Remote repository hosting |

---

## 4. Required Knowledge Before Reproducing

A user reproducing this project should be comfortable with:

- Basic terminal commands
- Git and branches
- Docker and Docker containers
- Python virtual environments
- PostgreSQL connection details
- dbt commands
- Streamlit commands
- Reading error logs

The project is not a simple single-notebook analysis. It is an end-to-end data application.

---

## 5. Repository Structure

The repository contains several important folders.

A simplified structure is:

```text
autobahn-freight-risk-intelligence/
│
├── airflow/
│   └── dags/
│       ├── autobahn_risk_events_snapshot.py
│       └── autobahn_support_infrastructure_snapshot.py
│
├── dbt_autobahn/
│   └── autobahn_dbt/
│       ├── models/
│       │   ├── staging/
│       │   ├── prep/
│       │   └── marts/
│       ├── dbt_project.yml
│       └── profiles.yml
│
├── streamlit_app/
│   ├── app.py
│   ├── Dockerfile
│   ├── requirements.txt
│   └── autobahn_network.geojson
│
├── docs/
│   ├── 01_problem_statement.md
│   ├── 02_users_scope_and_expectations.md
│   ├── 03_data_source_and_collection.md
│   ├── 04_pipeline_architecture.md
│   ├── 05_raw_and_staging_layer.md
│   ├── 06_business_logic_and_indexes.md
│   ├── 07_streamlit_application.md
│   ├── 08_findings.md
│   ├── 09_data_quality_and_validation.md
│   ├── 10_limitations.md
│   ├── 11_reproducibility.md
│   └── 12_interview_walkthrough.md
│
├── assets/
│   └── architecture/
│       └── pipeline_architecture.png
│
├── docker-compose.local.yaml
└── README.md
```

The exact local folder structure may vary slightly depending on cleanup and deployment decisions.

The important point is that the project is organised around four main parts:

```text
Airflow collection
dbt transformation
Streamlit application
Documentation
```

---

## 6. Clone the Repository

To reproduce the project from GitHub, first clone the repository.

```bash
git clone git@github.com:Deekshithrd7/autobahn-freight-risk-intelligence.git
cd autobahn-freight-risk-intelligence
```

If using HTTPS instead of SSH:

```bash
git clone https://github.com/Deekshithrd7/autobahn-freight-risk-intelligence.git
cd autobahn-freight-risk-intelligence
```

If the documentation and cleanup work is on a separate branch, check out the correct branch.

```bash
git checkout repository-cleanup
```

Confirm the current branch:

```bash
git branch --show-current
```

Expected output:

```text
repository-cleanup
```

---

## 7. Check Repository Status

Before running or changing anything, check the Git status.

```bash
git status --short
```

If the command returns no output, the working directory is clean.

If files are listed, review them before continuing.

---

## 8. Required Local Configuration

The project needs database connection settings.

The Streamlit app and dbt models expect access to PostgreSQL.

Typical local values used during development were:

```text
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=airflow
POSTGRES_USER=airflow
POSTGRES_PASSWORD=airflow
```

These values may be stored in:

- Docker environment variables
- A local `.env` file
- dbt `profiles.yml`
- Streamlit app configuration
- Docker run command

Sensitive credentials should not be committed to GitHub.

---

## 9. Start Docker Services

The project uses Docker for local services.

From the repository root, start the local services.

```bash
docker compose -f docker-compose.local.yaml up -d
```

Check running containers:

```bash
docker ps
```

Expected services can include:

- PostgreSQL
- Airflow API server or webserver
- Airflow scheduler
- Airflow DAG processor
- Streamlit app container if already deployed

The exact container names depend on the Docker Compose configuration.

---

## 10. Check PostgreSQL Container

Check whether PostgreSQL is running.

```bash
docker ps | grep postgres
```

If PostgreSQL is not running, inspect Docker Compose logs:

```bash
docker compose -f docker-compose.local.yaml logs postgres
```

The Streamlit application and dbt models depend on PostgreSQL.

If PostgreSQL is down, the rest of the project cannot load data correctly.

---

## 11. Check Airflow Containers

Check whether Airflow services are running.

```bash
docker ps | grep airflow
```

Useful services may include:

- Airflow scheduler
- Airflow API server or webserver
- Airflow DAG processor

Check Airflow logs if needed:

```bash
docker compose -f docker-compose.local.yaml logs scheduler
```

or:

```bash
docker compose -f docker-compose.local.yaml logs airflow-scheduler
```

The exact service name depends on the Docker Compose file.

---

## 12. Airflow DAGs

The main Airflow DAGs are:

```text
autobahn_risk_events_snapshot
autobahn_support_infrastructure_snapshot
```

The risk events DAG collects:

```text
roadworks
warnings
closures
```

The support infrastructure DAG collects:

```text
parking_lorry
electric_charging_station
```

The purpose of these DAGs is to collect snapshots from the Autobahn API and store the records in PostgreSQL.

---

## 13. Validate Airflow DAG Visibility

Inside the Airflow environment, list DAGs.

```bash
docker exec -it <airflow-container-name> airflow dags list
```

If the correct container name is unknown, first run:

```bash
docker ps
```

Expected DAGs should include:

```text
autobahn_risk_events_snapshot
autobahn_support_infrastructure_snapshot
```

If the DAGs are not visible, check:

- DAG files are in the correct Airflow DAG folder
- Python imports are valid
- Airflow scheduler is running
- DAG parsing errors are not present

---

## 14. Run API Collection DAGs

The DAGs can be triggered from the Airflow UI or from the terminal.

Example terminal command:

```bash
docker exec -it <airflow-container-name> airflow dags trigger autobahn_risk_events_snapshot
```

Trigger support infrastructure collection:

```bash
docker exec -it <airflow-container-name> airflow dags trigger autobahn_support_infrastructure_snapshot
```

Wait for the DAGs to complete before running dbt.

---

## 15. Validate Raw Data Collection

After the DAGs run, connect to PostgreSQL and check raw records.

Example using `psql`:

```bash
docker exec -it <postgres-container-name> psql -U airflow -d airflow
```

Then run:

```sql
select
    endpoint,
    count(*) as records,
    min(collected_at) as first_collection,
    max(collected_at) as latest_collection
from autobahn_raw.raw_autobahn_items
group by endpoint
order by endpoint;
```

This confirms whether raw records were collected.

Expected endpoint groups include:

```text
roadworks
warning
closure
parking_lorry
electric_charging_station
```

Exact endpoint names may depend on the collection implementation.

---

## 16. Validate API Collection Log

Check the collection log table.

```sql
select
    endpoint,
    count(*) as collection_runs,
    min(collected_at) as first_run,
    max(collected_at) as latest_run
from autobahn_raw.api_collection_log
group by endpoint
order by endpoint;
```

This helps confirm that the API collection tasks executed and wrote logs.

---

## 17. dbt Project Location

The dbt project is located in the dbt folder.

A typical path is:

```bash
cd dbt_autobahn/autobahn_dbt
```

From this folder, the project should contain:

```text
dbt_project.yml
models/
```

Check the folder:

```bash
ls
```

Expected files or folders:

```text
dbt_project.yml
models
```

---

## 18. dbt Profile Configuration

dbt needs a valid profile to connect to PostgreSQL.

The profile should point to the same PostgreSQL database used by Airflow.

Typical connection values:

```yaml
host: localhost
port: 5432
user: airflow
password: airflow
dbname: airflow
schema: autobahn_prep
```

The exact schema and target configuration may vary depending on the local setup.

Do not commit private passwords or environment-specific credentials to the repository.

---

## 19. Test dbt Connection

From the dbt project folder, run:

```bash
dbt debug
```

A successful result confirms that dbt can connect to the database and find the project configuration.

If `dbt debug` fails, check:

- PostgreSQL is running
- Host and port are correct
- Username and password are correct
- Database exists
- dbt profile name matches `dbt_project.yml`
- Python environment has dbt installed

---

## 20. Run dbt Models

After raw data is collected, run the dbt models.

```bash
dbt run
```

This builds the staging, preparation, and mart models.

The main output marts should include:

```text
mart_event_surface_latest
mart_disruption_windows_upcoming
mart_corridor_intelligence_latest
mart_dashboard_overview_latest
mart_map_layers_latest
```

If only specific marts need to be rebuilt, use dbt selection syntax.

Example:

```bash
dbt run --select mart_event_surface_latest
```

or:

```bash
dbt run --select marts
```

The exact selection depends on the dbt folder structure.

---

## 21. Run dbt Tests

If dbt tests are configured, run:

```bash
dbt test
```

Recommended tests include:

- Not-null tests
- Accepted-value tests
- Score-range tests
- Relationship tests
- Source freshness tests

If tests are not fully implemented yet, manual validation queries from `09_data_quality_and_validation.md` can be used.

---

## 22. Validate dbt Output Tables

Connect to PostgreSQL and check whether final marts exist.

```sql
select
    table_schema,
    table_name
from information_schema.tables
where table_name in (
    'mart_event_surface_latest',
    'mart_disruption_windows_upcoming',
    'mart_corridor_intelligence_latest',
    'mart_dashboard_overview_latest',
    'mart_map_layers_latest'
)
order by table_schema, table_name;
```

Then check row counts.

```sql
select count(*) from autobahn_marts.mart_event_surface_latest;
select count(*) from autobahn_marts.mart_disruption_windows_upcoming;
select count(*) from autobahn_marts.mart_corridor_intelligence_latest;
select count(*) from autobahn_marts.mart_dashboard_overview_latest;
select count(*) from autobahn_marts.mart_map_layers_latest;
```

The exact schema name may be different depending on the dbt configuration.

If the schema is not `autobahn_marts`, check the target schema used in the dbt project.

---

## 23. Validate Core Mart Counts

A useful validation query for the event surface mart is:

```sql
select
    object_type,
    count(*) as records
from autobahn_marts.mart_event_surface_latest
group by object_type
order by records desc;
```

Expected object types include:

```text
roadwork
closure
warning
lorry_parking
charging_station
```

A useful validation query for corridor intelligence is:

```sql
select
    count(*) as rows,
    count(distinct road_id) as distinct_roads
from autobahn_marts.mart_corridor_intelligence_latest;
```

The number of rows should match the number of distinct roads.

---

## 24. Streamlit Application Location

The Streamlit application is located in the app folder.

A typical path is:

```bash
cd streamlit_app
```

The main application file is:

```text
app.py
```

The folder may also include:

```text
Dockerfile
requirements.txt
autobahn_network.geojson
```

---

## 25. Run Streamlit Locally Without Docker

If running directly with Python:

```bash
cd streamlit_app
streamlit run app.py
```

The app will normally open at:

```text
http://localhost:8501
```

The app requires access to PostgreSQL and the final dbt mart tables.

If the app cannot connect, check the database connection settings.

---

## 26. Build the Streamlit Docker Image

From the Streamlit app folder:

```bash
docker build -t autobahn-streamlit-app .
```

This builds the Docker image for the Streamlit app.

---

## 27. Run the Streamlit Docker Container

A typical Docker run command is:

```bash
docker run -d \
  --name autobahn-streamlit \
  --restart unless-stopped \
  --network host \
  -e POSTGRES_HOST=localhost \
  -e POSTGRES_PORT=5432 \
  -e POSTGRES_DB=airflow \
  -e POSTGRES_USER=airflow \
  -e POSTGRES_PASSWORD=airflow \
  autobahn-streamlit-app \
  streamlit run app.py \
  --server.port=8501 \
  --server.address=0.0.0.0 \
  --server.headless=true \
  --browser.gatherUsageStats=false
```

If a container with the same name already exists, remove it first:

```bash
docker rm -f autobahn-streamlit
```

Then run the container again.

---

## 28. Check Streamlit Container Status

Check whether the Streamlit container is running.

```bash
docker ps -a | grep autobahn-streamlit || true
```

Expected output should show:

```text
autobahn-streamlit
```

with a status such as:

```text
Up
```

If the status is `Exited`, check the logs.

```bash
docker logs --tail 80 autobahn-streamlit
```

---

## 29. Open the Streamlit App

When the container is running, open:

```text
http://localhost:8501
```

If using a remote server, access may depend on SSH tunnelling or server network configuration.

The app should show the Freight Risk Intelligence dashboard.

---

## 30. Restart the Streamlit App

If the app is already deployed and only needs a restart:

```bash
docker restart autobahn-streamlit
```

Then refresh the browser.

---

## 31. Refresh App Data

The Streamlit app reads from the database.

If new API data has been collected, the normal refresh flow is:

```text
Run Airflow DAGs
    ↓
Run dbt models
    ↓
Restart or refresh Streamlit
```

Commands:

```bash
cd dbt_autobahn/autobahn_dbt
dbt run
docker restart autobahn-streamlit
```

The app itself does not collect fresh API data.

---

## 32. Reproducibility Checklist

Use this checklist to reproduce the full project.

### 32.1 Repository

- Repository cloned
- Correct branch checked out
- Working directory clean
- Documentation available

### 32.2 Docker

- Docker installed
- Docker Compose available
- Required containers running
- PostgreSQL running
- Airflow running
- Streamlit container running if app is deployed

### 32.3 Airflow

- DAGs visible
- Risk-event DAG available
- Support-infrastructure DAG available
- DAGs can be triggered
- Collection logs are written
- Raw API records are stored

### 32.4 PostgreSQL

- Database accessible
- Raw schema exists
- Raw table contains records
- Collection log exists
- dbt output schemas exist
- Final marts contain rows

### 32.5 dbt

- `dbt debug` works
- `dbt run` completes
- `dbt test` runs if tests are configured
- Staging models are built
- Preparation models are built
- Mart models are built

### 32.6 Streamlit

- App file exists
- Required Python packages installed
- Docker image builds
- Container starts
- App opens on port 8501
- KPI cards load
- Maps load
- Filters work
- Route page loads
- Methodology page is visible

---

## 33. Expected Final Outputs

After a successful reproduction, the project should produce:

- Raw API data in PostgreSQL
- Staging models
- Preparation models
- Event surface mart
- Disruption window mart
- Corridor intelligence mart
- Dashboard overview mart
- Map layer mart
- Streamlit Freight Risk Command Centre
- Documentation files in the `docs/` folder

The final app should allow the user to explore:

- Network-level overview
- Road-level intelligence
- Route-level command centre
- Methodology and limitations

---

## 34. Common Problems and Fixes

## 34.1 Streamlit container is not running

Check:

```bash
docker ps -a | grep autobahn-streamlit || true
```

If it exists but is stopped:

```bash
docker start autobahn-streamlit
```

If it keeps exiting:

```bash
docker logs --tail 80 autobahn-streamlit
```

---

## 34.2 Streamlit app cannot connect to database

Check:

- PostgreSQL is running
- Correct host is used
- Correct port is used
- Correct database name is used
- Correct username and password are used
- Docker network configuration is correct
- dbt marts exist

Useful command:

```bash
docker logs --tail 80 autobahn-streamlit
```

---

## 34.3 dbt cannot connect to PostgreSQL

Run:

```bash
dbt debug
```

Check:

- `profiles.yml`
- Database credentials
- PostgreSQL container status
- Host and port
- Target schema
- Python environment

---

## 34.4 Airflow DAGs are missing

Check:

- DAG files are in the correct folder
- Airflow scheduler is running
- DAG import errors
- Python dependencies
- Docker volume mounting

Useful command:

```bash
docker logs --tail 100 <airflow-scheduler-container-name>
```

---

## 34.5 No data appears in the app

Possible reasons:

- API collection did not run
- Raw tables are empty
- dbt models were not run
- dbt marts are empty
- App is connected to the wrong database
- App cache needs refresh
- Filters are too restrictive

Check raw and mart row counts.

```sql
select count(*) from autobahn_raw.raw_autobahn_items;
select count(*) from autobahn_marts.mart_event_surface_latest;
```

---

## 34.6 Git branch confusion

Check current branch:

```bash
git branch --show-current
```

Check status:

```bash
git status --short
```

If needed, switch to the cleanup branch:

```bash
git checkout repository-cleanup
```

---

## 35. Reproducing Documentation Updates

Documentation files are stored in the `docs/` folder.

After editing a documentation file, check status:

```bash
git status --short
```

Add the file:

```bash
git add docs/11_reproducibility.md
```

Commit:

```bash
git commit -m "docs: add project reproducibility guide"
```

Push:

```bash
git push
```

If the branch is not already tracking the remote branch, use:

```bash
git push -u origin repository-cleanup
```

After tracking is configured once, normal `git push` is enough.

---

## 36. Reproducibility Limitations

The project is reproducible as a technical prototype, but some limitations remain.

### 36.1 API state changes

The Autobahn API changes over time.

Running the pipeline later may return different records than the original project run.

This is expected because roadworks, closures, warnings, parking data, and charging data can change.

### 36.2 Snapshot timing differences

Different collection times can produce different snapshots.

A warning may exist during one collection but disappear before another.

### 36.3 Environment differences

Different machines may have different versions of:

- Docker
- Python
- dbt
- PostgreSQL
- Streamlit
- Operating system packages

These differences can affect reproduction.

### 36.4 Route output differences

If route geometry depends on an external service or generated route logic, route results may vary.

The project should therefore describe route results as candidate-route evaluation rather than official route generation.

### 36.5 Credentials and secrets

Database passwords and environment variables are local configuration values.

They should not be committed to GitHub.

A new user may need to create their own local configuration.

---

## 37. Recommended Improvements for Reproducibility

Future improvements could make the project easier to reproduce.

Recommended improvements include:

- Add a complete `.env.example` file
- Add a clear setup script
- Add Makefile commands
- Add dbt tests
- Add Docker health checks
- Add automatic dbt run after collection
- Add seed data for demo reproduction
- Add a small sample dataset
- Add CI checks on GitHub
- Add a one-command local startup script
- Add screenshots of expected app output
- Add troubleshooting notes for common Docker errors

Example future Makefile commands could include:

```bash
make start
make collect
make dbt-run
make app
make validate
make stop
```

This would make reproduction easier for reviewers.

---

## 38. Minimum Reproduction Path

If the full pipeline is too heavy, the minimum reproduction path is:

```text
1. Start PostgreSQL
2. Ensure final mart tables exist
3. Build Streamlit Docker image
4. Run Streamlit container
5. Open localhost:8501
```

This reproduces the application layer but not the full data collection process.

---

## 39. Full Reproduction Path

The full reproduction path is:

```text
1. Clone repository
2. Check out the correct branch
3. Start Docker services
4. Confirm PostgreSQL is running
5. Confirm Airflow is running
6. Trigger API collection DAGs
7. Validate raw data was collected
8. Run dbt debug
9. Run dbt run
10. Validate mart outputs
11. Build Streamlit Docker image
12. Run Streamlit container
13. Open the app
14. Validate KPIs, maps, filters, and route page
```

This reproduces the end-to-end data product.

---

## 40. Summary

The Autobahn Freight Risk Intelligence project can be reproduced by running the same pipeline sequence used during development.

The reproducible flow is:

```text
API collection with Airflow
    ↓
Raw storage in PostgreSQL
    ↓
Transformation with dbt
    ↓
Application layer with Streamlit
    ↓
Validation through SQL checks and app review
```

The project is reproducible as a transparent analytical prototype.

The exact output values may change when the Autobahn API returns new data, but the pipeline structure, transformation logic, scoring framework, and Streamlit application can be rebuilt from the repository.

The most important reproducibility principle is:

```text
Do not only run the app.
Rebuild and validate the data behind the app.
```

This ensures that the final dashboard is not just visually available, but also supported by a working data pipeline.