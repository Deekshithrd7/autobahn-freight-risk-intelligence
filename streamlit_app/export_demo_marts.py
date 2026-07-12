import json
import os
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import create_engine, inspect

OUTPUT_DIR = Path(__file__).resolve().parent / "data"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TABLES = [
    "mart_dashboard_overview_latest",
    "mart_corridor_intelligence_latest",
    "mart_event_surface_latest",
    "mart_disruption_windows_upcoming",
    "mart_map_layers_latest",
]


def make_parquet_safe(dataframe: pd.DataFrame) -> pd.DataFrame:
    """
    Convert columns containing lists, dictionaries, or tuples into JSON strings.

    PyArrow requires each column to have one consistent data type. Some map
    columns contain a mixture of nested coordinates and plain values.
    """
    dataframe = dataframe.copy()

    for column in dataframe.columns:
        if dataframe[column].dtype != "object":
            continue

        contains_nested_values = dataframe[column].map(
            lambda value: isinstance(value, (list, dict, tuple))
        ).any()

        if not contains_nested_values:
            continue

        def serialize(value: Any) -> str | None:
            if value is None:
                return None

            try:
                if pd.isna(value):
                    return None
            except (TypeError, ValueError):
                pass

            if isinstance(value, tuple):
                value = list(value)

            if isinstance(value, (list, dict)):
                return json.dumps(value, ensure_ascii=False)

            if isinstance(value, str):
                return value

            return json.dumps(value, ensure_ascii=False, default=str)

        dataframe[column] = dataframe[column].map(serialize)
        print(f"Converted nested column to JSON text: {column}")

    return dataframe


engine = create_engine(
    "postgresql+psycopg2://"
    f"{os.getenv('POSTGRES_USER', 'airflow')}:"
    f"{os.getenv('POSTGRES_PASSWORD', 'airflow')}@"
    f"{os.getenv('POSTGRES_HOST', 'localhost')}:"
    f"{os.getenv('POSTGRES_PORT', '5432')}/"
    f"{os.getenv('POSTGRES_DB', 'airflow')}"
)

inspector = inspect(engine)
schemas = inspector.get_schema_names()

try:
    for table_name in TABLES:
        schema = next(
            (
                candidate
                for candidate in schemas
                if inspector.has_table(table_name, schema=candidate)
            ),
            None,
        )

        if schema is None:
            raise RuntimeError(f"Table not found: {table_name}")

        query = f'SELECT * FROM "{schema}"."{table_name}"'
        dataframe = pd.read_sql(query, engine)
        dataframe = make_parquet_safe(dataframe)

        output_path = OUTPUT_DIR / f"{table_name}.parquet"
        dataframe.to_parquet(output_path, index=False)

        print(
            f"Exported {schema}.{table_name}: "
            f"{len(dataframe):,} rows -> {output_path}"
        )
finally:
    engine.dispose()
