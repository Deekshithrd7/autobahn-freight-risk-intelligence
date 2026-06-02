# GeoCloud Airflow LocalExecutor Setup

This is the lighter Airflow setup for your VM.
It removes Redis and Celery Worker and uses LocalExecutor.

## What will run

- postgres
- airflow-apiserver
- airflow-scheduler
- airflow-dag-processor

## What was removed

- redis
- airflow-worker
- celery executor
- flower
- triggerer

## First-time setup

Run inside the project folder:

```bash
cp .env.example .env
mkdir -p dags logs plugins config
sudo chown -R deeks7:deeks7 dags logs plugins config
chmod -R 775 dags logs plugins config
```

Stop the old heavy stack:

```bash
docker compose down
```

Start the new light stack:

```bash
docker compose -f docker-compose.local.yaml up airflow-init

docker compose -f docker-compose.local.yaml up -d
```

Check status:

```bash
docker compose -f docker-compose.local.yaml ps
```

Open Airflow UI:

```text
http://100.103.186.31:8080
```

Login:

```text
Username: deeks7
Password: pipeline@101
```

## DBeaver connection

```text
Host: 100.103.186.31
Port: 5432
Database: airflow
Username: airflow
Password: airflow
```

If port 5432 is already busy, edit docker-compose.local.yaml and change:

```yaml
- "5432:5432"
```

to:

```yaml
- "5433:5432"
```

Then use port 5433 in DBeaver.

## Recommended DAG settings

Use this in API-pull DAGs to avoid overloading the VM:

```python
catchup=False
max_active_runs=1
```

For a schedule every 2 hours:

```python
schedule="0 */2 * * *"
```

## Useful commands

```bash
free -h
docker stats
docker compose -f docker-compose.local.yaml logs airflow-scheduler --tail=80
docker compose -f docker-compose.local.yaml logs airflow-apiserver --tail=80
```
