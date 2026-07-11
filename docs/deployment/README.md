# Deployment

## 1. Purpose of This Folder

This deployment documentation explains how to run, restart, refresh, and troubleshoot the deployed version of the Autobahn Freight Risk Intelligence project on the server.

The main project documentation explains what the project does.

This deployment README explains how to operate it.

It covers:

- Streamlit Docker deployment
- PostgreSQL dependency
- Airflow collection checks
- dbt refresh workflow
- Container restart commands
- App health checks
- Common troubleshooting steps
- Recommended deployment workflow

This file is meant to be used as a practical runbook.

---

## 2. Deployment Overview

The deployed project works through the following flow:

```text
Autobahn API
    ↓
Airflow DAGs collect snapshots
    ↓
PostgreSQL stores raw API data
    ↓
dbt transforms raw data into staging, prep, and marts
    ↓
Streamlit reads final mart tables
    ↓
User opens the dashboard in browser
```

The Streamlit app does not collect data directly.

The app depends on the database and dbt marts being available.

---

## 3. Main Deployed Components

| Component | Purpose |
|---|---|
| PostgreSQL | Stores raw, staging, prep, and mart tables |
| Airflow | Runs API collection DAGs |
| dbt | Builds cleaned and business-ready models |
| Streamlit | Displays the final Freight Risk Command Centre |
| Docker | Runs the Streamlit app and other services |
| GitHub | Stores source code and documentation |

---

## 4. Important Container Names

The main Streamlit container name is:

```text
autobahn-streamlit
```

The Streamlit Docker image name is usually:

```text
autobahn-streamlit-app
```

The exact PostgreSQL and Airflow container names can be checked with:

```bash
docker ps
```

or:

```bash
docker ps -a
```

---

## 5. Main Application Port

The Streamlit application runs on port:

```text
8501
```

When the app is running, it can usually be opened at:

```text
http://localhost:8501
```

If the app runs on a remote server, access may depend on SSH tunnelling, server networking, or browser forwarding.

---

## 6. Locate the Streamlit Application Folder

If the exact folder path is unknown, locate it with:

```bash
find ~ -type d -name streamlit_app 2>/dev/null
```

Then move into the folder:

```bash
cd <path-to-streamlit_app>
```

Example:

```bash
cd ~/geocloud-airflow-local/streamlit_app
```

The folder should contain:

```text
app.py
Dockerfile
requirements.txt
```

It may also contain:

```text
autobahn_network.geojson
```

---

## 7. Check If Streamlit Is Already Running

Run:

```bash
docker ps -a | grep autobahn-streamlit || true
```

If the output contains:

```text
Up
```

then the app container is already running.

If it shows:

```text
Exited
```

then the app container exists but is stopped or crashed.

If nothing appears, the Streamlit container does not currently exist.

---

## 8. Start an Existing Streamlit Container

If the container exists but is stopped, start it with:

```bash
docker start autobahn-streamlit
```

Then check the status:

```bash
docker ps -a | grep autobahn-streamlit || true
```

---

## 9. Restart the Streamlit App

If the app is running but needs a restart:

```bash
docker restart autobahn-streamlit
```

Then refresh the browser:

```text
http://localhost:8501
```

Restarting the app is useful after:

- dbt marts are refreshed
- app cache needs clearing
- the dashboard appears stuck
- the container has been running for a long time
- environment variables were updated through a redeploy

---

## 10. Stop the Streamlit App

To stop the Streamlit container:

```bash
docker stop autobahn-streamlit
```

This stops the dashboard but does not delete the container.

---

## 11. Remove the Streamlit Container

To remove the existing Streamlit container:

```bash
docker rm -f autobahn-streamlit
```

Use this when rebuilding or redeploying the app from a new image.

---

## 12. Build the Streamlit Docker Image

From the Streamlit app folder, run:

```bash
docker build -t autobahn-streamlit-app .
```

This builds the Docker image using the `Dockerfile` in the current folder.

Use this after changing:

- `app.py`
- `requirements.txt`
- Dockerfile
- App assets needed inside the container

---

## 13. Run the Streamlit Container

A typical deployment command is:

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

This command:

- Runs the app in detached mode
- Names the container `autobahn-streamlit`
- Restarts it automatically unless manually stopped
- Uses host networking
- Provides PostgreSQL connection details
- Runs Streamlit on port `8501`

---

## 14. Full Streamlit Redeployment Flow

Use this when the app code has changed.

```bash
cd <path-to-streamlit_app>

docker build -t autobahn-streamlit-app .

docker rm -f autobahn-streamlit 2>/dev/null || true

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

After deployment, check:

```bash
docker ps -a | grep autobahn-streamlit || true
docker logs --tail 80 autobahn-streamlit
```

---

## 15. Streamlit Logs

To view recent Streamlit logs:

```bash
docker logs --tail 80 autobahn-streamlit
```

To follow live logs:

```bash
docker logs -f autobahn-streamlit
```

Logs are useful for checking:

- Database connection errors
- Missing Python packages
- Streamlit startup errors
- Missing files
- SQL query errors
- App crashes

---

## 16. PostgreSQL Dependency

The Streamlit app needs PostgreSQL.

The app reads final dbt mart tables from the database.

If PostgreSQL is not running or unreachable, the app may fail to load.

Check PostgreSQL containers:

```bash
docker ps | grep postgres
```

If the PostgreSQL container name is unknown, run:

```bash
docker ps
```

Then look for a container related to PostgreSQL.

---

## 17. Connect to PostgreSQL

Use this pattern:

```bash
docker exec -it <postgres-container-name> psql -U airflow -d airflow
```

Example:

```bash
docker exec -it postgres psql -U airflow -d airflow
```

The actual container name may be different.

Inside `psql`, check tables with:

```sql
\dt
```

Or check schemas:

```sql
select schema_name
from information_schema.schemata
order by schema_name;
```

Exit `psql` with:

```sql
\q
```

---

## 18. Check Final Mart Tables

The Streamlit app depends mainly on the final mart tables.

Check whether they exist:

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

Then check row counts:

```sql
select count(*) from autobahn_marts.mart_event_surface_latest;
select count(*) from autobahn_marts.mart_disruption_windows_upcoming;
select count(*) from autobahn_marts.mart_corridor_intelligence_latest;
select count(*) from autobahn_marts.mart_dashboard_overview_latest;
select count(*) from autobahn_marts.mart_map_layers_latest;
```

If the schema is not `autobahn_marts`, check the dbt target schema.

---

## 19. Airflow Dependency

Airflow is responsible for collecting data from the Autobahn API.

The main DAGs are:

```text
autobahn_risk_events_snapshot
autobahn_support_infrastructure_snapshot
```

The risk DAG collects:

```text
roadworks
warning
closure
```

The support DAG collects:

```text
parking_lorry
electric_charging_station
```

The Streamlit app does not call these endpoints directly.

---

## 20. Check Airflow Containers

Check running Airflow containers:

```bash
docker ps | grep airflow
```

If nothing appears, check all containers:

```bash
docker ps -a | grep airflow
```

Airflow service names may include:

- scheduler
- webserver
- api-server
- dag-processor

The exact names depend on the Docker Compose file.

---

## 21. List Airflow DAGs

First identify the Airflow container name:

```bash
docker ps
```

Then run:

```bash
docker exec -it <airflow-container-name> airflow dags list
```

Expected DAGs should include:

```text
autobahn_risk_events_snapshot
autobahn_support_infrastructure_snapshot
```

---

## 22. Trigger Airflow DAGs Manually

Trigger the risk-events DAG:

```bash
docker exec -it <airflow-container-name> airflow dags trigger autobahn_risk_events_snapshot
```

Trigger the support-infrastructure DAG:

```bash
docker exec -it <airflow-container-name> airflow dags trigger autobahn_support_infrastructure_snapshot
```

After triggering DAGs, wait for them to complete before running dbt.

---

## 23. Check Raw API Collection

After Airflow collection, check the raw table.

Connect to PostgreSQL and run:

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

This confirms whether raw records exist for each endpoint.

---

## 24. Check API Collection Log

Run:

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

This confirms whether the Airflow collection tasks logged their runs.

---

## 25. dbt Dependency

dbt transforms raw data into usable models.

The normal dbt flow is:

```text
Raw tables
    ↓
Staging models
    ↓
Preparation models
    ↓
Mart models
```

The Streamlit app should read from mart models, not raw API tables.

---

## 26. Locate the dbt Project

If the exact dbt folder is unknown, locate it with:

```bash
find ~ -name dbt_project.yml 2>/dev/null
```

Then move into the dbt project folder:

```bash
cd <path-containing-dbt_project.yml>
```

Example:

```bash
cd ~/geocloud-airflow-local/dbt_autobahn/autobahn_dbt
```

---

## 27. Test dbt Connection

Run:

```bash
dbt debug
```

This checks whether dbt can connect to PostgreSQL.

If it fails, check:

- PostgreSQL is running
- dbt profile exists
- Database host is correct
- Port is correct
- Username and password are correct
- Target schema is correct

---

## 28. Run dbt Models

Run all dbt models:

```bash
dbt run
```

Run only marts:

```bash
dbt run --select marts
```

Run a specific mart:

```bash
dbt run --select mart_event_surface_latest
```

After dbt finishes successfully, refresh the Streamlit app.

---

## 29. Run dbt Tests

If dbt tests are configured:

```bash
dbt test
```

If tests are not fully configured, use manual SQL validation queries from:

```text
docs/09_data_quality_and_validation.md
```

---

## 30. Normal Data Refresh Workflow

Use this workflow when refreshing the project data:

```text
1. Trigger Airflow DAGs
2. Confirm raw data was collected
3. Run dbt models
4. Confirm mart tables were refreshed
5. Restart or refresh Streamlit
6. Check dashboard values
```

Command-style version:

```bash
# 1. Trigger Airflow DAGs
docker exec -it <airflow-container-name> airflow dags trigger autobahn_risk_events_snapshot
docker exec -it <airflow-container-name> airflow dags trigger autobahn_support_infrastructure_snapshot

# 2. Run dbt
cd <path-containing-dbt_project.yml>
dbt run

# 3. Restart Streamlit
docker restart autobahn-streamlit

# 4. Check logs
docker logs --tail 80 autobahn-streamlit
```

---

## 31. App-Only Restart Workflow

Use this when the data is already current and only the app needs a restart.

```bash
docker restart autobahn-streamlit
docker logs --tail 80 autobahn-streamlit
```

Then open:

```text
http://localhost:8501
```

---

## 32. App Code Change Workflow

Use this when `app.py` or app dependencies changed.

```bash
cd <path-to-streamlit_app>

docker build -t autobahn-streamlit-app .

docker rm -f autobahn-streamlit 2>/dev/null || true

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

docker logs --tail 80 autobahn-streamlit
```

---

## 33. dbt Code Change Workflow

Use this when SQL models changed.

```bash
cd <path-containing-dbt_project.yml>

dbt debug
dbt run
dbt test

docker restart autobahn-streamlit
```

If the app still shows old data, refresh the browser or clear Streamlit cache if implemented in the app.

---

## 34. Documentation Change Workflow

Use this when only documentation changed.

```bash
cd ~/geocloud-airflow-local

git status --short

git add docs/deployment/README.md

git commit -m "docs: add deployment runbook"

git push
```

Documentation changes do not require rebuilding Docker or rerunning dbt.

---

## 35. Git Workflow for Deployment Updates

Before editing:

```bash
git status --short
git branch --show-current
```

After editing:

```bash
git status --short
git diff --check
```

Then commit:

```bash
git add <changed-files>
git commit -m "clear commit message"
git push
```

If the branch is not tracking the remote branch yet:

```bash
git push -u origin repository-cleanup
```

After tracking is configured, normal `git push` is enough.

---

## 36. Health Check Commands

Use these commands after connecting to the server.

### 36.1 Check containers

```bash
docker ps
docker ps -a
```

### 36.2 Check Streamlit

```bash
docker ps -a | grep autobahn-streamlit || true
docker logs --tail 80 autobahn-streamlit
```

### 36.3 Check PostgreSQL

```bash
docker ps | grep postgres
```

### 36.4 Check Airflow

```bash
docker ps | grep airflow
```

### 36.5 Check project files

```bash
find ~ -type d -name streamlit_app 2>/dev/null
find ~ -name dbt_project.yml 2>/dev/null
```

### 36.6 Check Git

```bash
git status --short
git branch --show-current
```

---

## 37. Troubleshooting: Streamlit Page Does Not Open

Possible causes:

- Container is not running
- Port `8501` is not exposed or accessible
- Streamlit crashed
- Server networking or SSH tunnel is not active
- Browser is using the wrong address

Check:

```bash
docker ps -a | grep autobahn-streamlit || true
docker logs --tail 80 autobahn-streamlit
```

If stopped:

```bash
docker start autobahn-streamlit
```

If crashed repeatedly:

```bash
docker logs --tail 120 autobahn-streamlit
```

---

## 38. Troubleshooting: Streamlit Container Is Running but App Shows Error

Possible causes:

- PostgreSQL is not running
- Database credentials are wrong
- Mart tables are missing
- dbt has not been run
- Schema names changed
- SQL query in app references missing column
- App cache is stale

Check PostgreSQL:

```bash
docker ps | grep postgres
```

Check app logs:

```bash
docker logs --tail 120 autobahn-streamlit
```

Check mart tables:

```sql
select
    table_schema,
    table_name
from information_schema.tables
where table_name like 'mart_%'
order by table_schema, table_name;
```

Then rerun dbt:

```bash
cd <path-containing-dbt_project.yml>
dbt run
docker restart autobahn-streamlit
```

---

## 39. Troubleshooting: dbt Fails

Run:

```bash
dbt debug
```

Common causes:

- Wrong database credentials
- PostgreSQL not running
- Wrong dbt profile
- Wrong target schema
- SQL syntax error
- Missing upstream table
- Raw data not collected yet
- Column name changed

Check the error message carefully.

If the error says a source table is missing, confirm raw collection first.

If the error says a column is missing, check the upstream staging or prep model.

---

## 40. Troubleshooting: Airflow DAGs Are Missing

Possible causes:

- DAG files are not in Airflow DAG folder
- Airflow scheduler is not running
- DAG has Python import errors
- Docker volume mount is wrong
- DAG is paused or not parsed

Check containers:

```bash
docker ps | grep airflow
```

Check DAG list:

```bash
docker exec -it <airflow-container-name> airflow dags list
```

Check scheduler logs:

```bash
docker logs --tail 120 <airflow-scheduler-container-name>
```

---

## 41. Troubleshooting: No New Data Appears After Running Airflow

Possible causes:

- DAG run failed
- API returned no records
- Raw table did not receive records
- dbt was not rerun
- Streamlit still shows old mart data
- App cache needs refresh

Check collection log:

```sql
select
    endpoint,
    count(*) as collection_runs,
    max(collected_at) as latest_run
from autobahn_raw.api_collection_log
group by endpoint
order by endpoint;
```

Check raw records:

```sql
select
    endpoint,
    count(*) as records,
    max(collected_at) as latest_collection
from autobahn_raw.raw_autobahn_items
group by endpoint
order by endpoint;
```

Then run:

```bash
cd <path-containing-dbt_project.yml>
dbt run
docker restart autobahn-streamlit
```

---

## 42. Troubleshooting: App Shows Old Data

Possible causes:

- Airflow collected data but dbt was not run
- dbt failed
- App cache is still holding old data
- Browser did not refresh
- App is connected to different database
- Docker container has old environment variables

Run:

```bash
cd <path-containing-dbt_project.yml>
dbt run
docker restart autobahn-streamlit
```

Then hard refresh the browser.

Check app logs:

```bash
docker logs --tail 80 autobahn-streamlit
```

---

## 43. Troubleshooting: Folder Path Changed

If a saved command fails because the folder no longer exists, locate the folder again.

Find Streamlit app folder:

```bash
find ~ -type d -name streamlit_app 2>/dev/null
```

Find dbt project:

```bash
find ~ -name dbt_project.yml 2>/dev/null
```

Find documentation folder:

```bash
find ~ -type d -name docs 2>/dev/null
```

Use the returned path instead of relying on an old path.

---

## 44. Troubleshooting: Docker Image Is Old

If the app code changed but the app still looks old, rebuild the image.

```bash
cd <path-to-streamlit_app>

docker build -t autobahn-streamlit-app .

docker rm -f autobahn-streamlit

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

---

## 45. Troubleshooting: Port 8501 Is Already in Use

Check what is using port `8501`:

```bash
sudo lsof -i :8501
```

or:

```bash
ss -ltnp | grep 8501
```

If another Streamlit process or container is using it, stop the old one:

```bash
docker stop autobahn-streamlit
```

or remove it:

```bash
docker rm -f autobahn-streamlit
```

Then redeploy.

---

## 46. Troubleshooting: Low Memory or Server Slowness

Check memory:

```bash
free -h
```

Check disk:

```bash
df -h
```

Check running containers:

```bash
docker ps
```

Check container resource usage:

```bash
docker stats
```

If the server is slow, stop unused containers or restart the Streamlit app.

```bash
docker restart autobahn-streamlit
```

---

## 47. Recommended Deployment Best Practices

For a more reliable production-style deployment, future improvements should include:

- `.env` file for environment variables
- No hardcoded credentials
- Docker Compose service for Streamlit
- Health checks
- Data freshness checks
- Automated dbt run after Airflow collection
- dbt tests before app refresh
- Streamlit cache invalidation strategy
- Logging and monitoring
- GitHub Actions deployment workflow
- Automated backup strategy
- Better secrets management

---

## 48. Current Deployment Limitations

The current deployment is suitable for a portfolio prototype.

It is not a production-grade deployment.

Current limitations may include:

- Manual dbt refresh
- Manual Docker rebuild
- Manual app restart
- Limited automated monitoring
- Limited alerting
- No user authentication
- No role-based access
- No production secrets manager
- No full CI/CD pipeline
- No automated freshness warning inside the deployment layer

These limitations are acceptable for the project context but should be improved before production use.

---

## 49. Quick Command Reference

### Check Streamlit

```bash
docker ps -a | grep autobahn-streamlit || true
```

### Start Streamlit

```bash
docker start autobahn-streamlit
```

### Restart Streamlit

```bash
docker restart autobahn-streamlit
```

### Stop Streamlit

```bash
docker stop autobahn-streamlit
```

### View Streamlit logs

```bash
docker logs --tail 80 autobahn-streamlit
```

### Rebuild Streamlit image

```bash
cd <path-to-streamlit_app>
docker build -t autobahn-streamlit-app .
```

### Remove Streamlit container

```bash
docker rm -f autobahn-streamlit
```

### Find Streamlit folder

```bash
find ~ -type d -name streamlit_app 2>/dev/null
```

### Find dbt project

```bash
find ~ -name dbt_project.yml 2>/dev/null
```

### Run dbt

```bash
cd <path-containing-dbt_project.yml>
dbt run
```

### Test dbt

```bash
dbt debug
dbt test
```

### Check Airflow

```bash
docker ps | grep airflow
```

### Check PostgreSQL

```bash
docker ps | grep postgres
```

### Check Git status

```bash
git status --short
```

---

## 50. Deployment Summary

The deployment setup runs the Autobahn Freight Risk Intelligence application as a Streamlit Docker container connected to PostgreSQL.

The deployed system depends on three operational layers:

```text
Airflow collects data
dbt transforms data
Streamlit displays data
```

A healthy deployment means:

- PostgreSQL is running
- Airflow can collect API data
- dbt can build the final marts
- Streamlit can connect to the database
- The app opens on port 8501
- The dashboard values match the latest mart data

The most important operational rule is:

```text
Restarting Streamlit is not the same as refreshing the data.
```

To refresh the data, run the collection and dbt transformation process first.

Then restart or refresh Streamlit.
