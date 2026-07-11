from __future__ import annotations

import os

import pendulum
from airflow import DAG
from airflow.operators.python import PythonOperator


BASE_URL = "https://verkehr.autobahn.de/o/autobahn"

SUPPORT_ENDPOINTS = {
    "parking_lorry": "parking_lorry",
    "electric_charging_station": "electric_charging_station",
    "webcam": "webcam",
}

POSTGRES_CONFIG = {
    "host": os.getenv("POSTGRES_HOST", "postgres"),
    "port": int(os.getenv("POSTGRES_PORT", "5432")),
    "dbname": os.getenv("POSTGRES_DB", "airflow"),
    "user": os.getenv("POSTGRES_USER", "airflow"),
    "password": os.environ["POSTGRES_PASSWORD"],
}


def collect_support_infrastructure() -> None:
    import requests
    import psycopg2
    from psycopg2.extras import Json

    snapshot_time = pendulum.now("Europe/Berlin")
    snapshot_id = snapshot_time.strftime("%Y%m%dT%H%M%S%z")

    conn = psycopg2.connect(**POSTGRES_CONFIG)

    setup_sql = """
        CREATE SCHEMA IF NOT EXISTS autobahn_raw;

        CREATE TABLE IF NOT EXISTS autobahn_raw.raw_autobahn_items (
            id BIGSERIAL PRIMARY KEY,
            snapshot_id TEXT NOT NULL,
            snapshot_time TIMESTAMPTZ NOT NULL,
            road_id TEXT NOT NULL,
            endpoint TEXT NOT NULL,
            identifier TEXT NOT NULL,
            display_type TEXT,
            raw_json JSONB NOT NULL,
            inserted_at TIMESTAMPTZ DEFAULT NOW()
        );

        CREATE UNIQUE INDEX IF NOT EXISTS uq_raw_autobahn_items_snapshot_event
        ON autobahn_raw.raw_autobahn_items
        (snapshot_id, road_id, endpoint, identifier);

        CREATE TABLE IF NOT EXISTS autobahn_raw.api_collection_log (
            id BIGSERIAL PRIMARY KEY,
            snapshot_id TEXT NOT NULL,
            snapshot_time TIMESTAMPTZ NOT NULL,
            road_id TEXT,
            endpoint TEXT NOT NULL,
            status TEXT NOT NULL,
            records_found INTEGER,
            records_inserted INTEGER,
            error_message TEXT,
            inserted_at TIMESTAMPTZ DEFAULT NOW()
        );
    """

    insert_item_sql = """
        INSERT INTO autobahn_raw.raw_autobahn_items
        (
            snapshot_id,
            snapshot_time,
            road_id,
            endpoint,
            identifier,
            display_type,
            raw_json
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (snapshot_id, road_id, endpoint, identifier)
        DO NOTHING;
    """

    insert_log_sql = """
        INSERT INTO autobahn_raw.api_collection_log
        (
            snapshot_id,
            snapshot_time,
            road_id,
            endpoint,
            status,
            records_found,
            records_inserted,
            error_message
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
    """

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(setup_sql)

        roads_response = requests.get(f"{BASE_URL}/", timeout=30)
        roads_response.raise_for_status()

        roads_raw = roads_response.json().get("roads", [])
        roads = sorted(set(road.strip() for road in roads_raw if road and road.strip()))

        print(f"Snapshot ID: {snapshot_id}")
        print(f"Snapshot time: {snapshot_time}")
        print(f"Roads found: {len(roads)}")
        print(f"Endpoints: {list(SUPPORT_ENDPOINTS.keys())}")

        for road_id in roads:
            for endpoint, response_key in SUPPORT_ENDPOINTS.items():
                url = f"{BASE_URL}/{road_id}/services/{endpoint}"

                print("=" * 80)
                print(f"Calling API: {url}")

                records_found = 0
                records_inserted = 0

                try:
                    response = requests.get(url, timeout=30)

                    if response.status_code == 204:
                        records = []
                    else:
                        response.raise_for_status()
                        records = response.json().get(response_key, [])

                    records_found = len(records)

                    with conn:
                        with conn.cursor() as cur:
                            for record in records:
                                identifier = record.get("identifier")

                                if not identifier:
                                    print(f"Skipping record without identifier: {road_id} / {endpoint}")
                                    continue

                                display_type = record.get("display_type")

                                cur.execute(
                                    insert_item_sql,
                                    (
                                        snapshot_id,
                                        snapshot_time,
                                        road_id,
                                        endpoint,
                                        identifier,
                                        display_type,
                                        Json(record),
                                    ),
                                )

                                if cur.rowcount == 1:
                                    records_inserted += 1

                            cur.execute(
                                insert_log_sql,
                                (
                                    snapshot_id,
                                    snapshot_time,
                                    road_id,
                                    endpoint,
                                    "success",
                                    records_found,
                                    records_inserted,
                                    None,
                                ),
                            )

                    print(f"{road_id} / {endpoint}: found={records_found}, inserted={records_inserted}")

                except Exception as error:
                    error_message = str(error)
                    print(f"ERROR {road_id} / {endpoint}: {error_message}")

                    conn.rollback()

                    with conn:
                        with conn.cursor() as cur:
                            cur.execute(
                                insert_log_sql,
                                (
                                    snapshot_id,
                                    snapshot_time,
                                    road_id,
                                    endpoint,
                                    "failed",
                                    records_found,
                                    records_inserted,
                                    error_message,
                                ),
                            )

    finally:
        conn.close()
        print("PostgreSQL connection closed.")


with DAG(
    dag_id="autobahn_support_infrastructure_snapshot",
    description="Collect parking, charging stations, and webcam metadata once per day for all Autobahn roads.",
    start_date=pendulum.datetime(2026, 5, 24, tz="Europe/Berlin"),
    end_date=pendulum.datetime(2026, 6, 22, 23, 59, tz="Europe/Berlin"),
    schedule="0 20 * * *",
    catchup=False,
    max_active_runs=1,
    tags=["autobahn", "support_infrastructure", "production"],
) as dag:

    collect_task = PythonOperator(
        task_id="collect_support_infrastructure",
        python_callable=collect_support_infrastructure,
    )
