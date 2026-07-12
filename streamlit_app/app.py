import os
import json
import math
from pathlib import Path
from typing import Optional

import pandas as pd
import requests
import plotly.express as px
import pydeck as pdk
import folium
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium
from html import escape
import streamlit as st
from sqlalchemy import create_engine, text
from dotenv import load_dotenv


# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="Autobahn Freight Risk Intelligence",
    page_icon="🚛",
    layout="wide",
    initial_sidebar_state="expanded",
)


# HIDE_ROAD_INTELLIGENCE_PAGE_PATCH
st.markdown(
    """
    <style>
    /* Hide Road Intelligence from the top navigation only by position.
       Current top nav order:
       1 Network Overview
       2 Road Intelligence
       3 Route Command Centre
       4 Methodology
    */
    div[data-testid="stTabs"] button[data-baseweb="tab"]:nth-of-type(2) {
        display: none !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)



# MAIN_NAV_HIDE_OLD_PAGES_PATCH
st.markdown(
    """
    <style>
    /* Hide old top navigation pages: Event Explorer and Disruption Planner */
    div[data-testid="stTabs"] button[data-baseweb="tab"]:nth-of-type(3),
    div[data-testid="stTabs"] button[data-baseweb="tab"]:nth-of-type(4) {
        display: none !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# FINAL_PRESENTATION_UI_PATCH
st.markdown(
    """
    <style>
        [data-testid="stSidebar"] {
            display: none !important;
        }

        [data-testid="collapsedControl"] {
            display: none !important;
        }
.block-container {
            padding-top: 2rem !important;
            padding-left: 3.5rem !important;
            padding-right: 3.5rem !important;
            max-width: 1550px !important;
        }

        h1, h2, h3 {
            color: #f8fafc !important;
            letter-spacing: -0.02em;
        }

        p, span, div {
            font-size: 1rem;
        }

        .app-title {
            color: #f8fafc !important;
            font-size: 2.3rem !important;
            font-weight: 900 !important;
        }

        .app-subtitle {
            color: #cbd5e1 !important;
            font-size: 1.05rem !important;
        }

        .section-card,
        .section-card *,
        .kpi-card,
        .kpi-card * {
            color: #0f172a !important;
        }

        .kpi-note {
            color: #475569 !important;
        }

        .kpi-label {
            color: #64748b !important;
            font-size: 0.86rem !important;
            letter-spacing: 0.08em !important;
        }

        .clean-panel {
            background: #111827;
            border: 1px solid rgba(148,163,184,0.25);
            border-radius: 20px;
            padding: 22px 24px;
            box-shadow: 0 12px 28px rgba(0,0,0,0.25);
        }

        .method-card {
            background: #111827;
            border: 1px solid rgba(148,163,184,0.28);
            border-radius: 18px;
            padding: 22px 24px;
            color: #f8fafc !important;
            box-shadow: 0 10px 26px rgba(0,0,0,0.22);
            min-height: 150px;
        }

        .method-card h3 {
           0.22);
            min-height: 150px;
        }

        .method-card h3 {
            color: #ffffff !important;
            margin-top: 0;
            font-size: 1.35rem;
        }

        .method-card p,
        .method-card li {
            color: #d1d5db !important;
            font-size: 1rem;
            line-height: 1.55;
        }

        div[data-testid="stDataFrame"] {
            font-size: 1rem !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)



# FINAL CLEAN COMMAND CENTRE UI
st.markdown(
    """
    <style>
        [data-testid="stSidebar"] {
            display: none;
        }

        [data-testid="collapsedControl"] {
            display: none;
        }

        .block-container {
            padding-top: 2.2rem;
            padding-left: 4rem;
            padding-right: 4rem;
            max-width: 1580px;
        }

        div[data-testid="stVerticalBlock"] > div:has(.clean-section-card) {
            gap: 1rem;
        }

        .clean-section-card {
            background: #ffffff;
            border: 1px solid #e5e7eb;
            border-radius: 18px;
            padding: 18px 20px;
            box-shadow: 0 8px 24px rgba(15,23,42,0.08);
        }

        .clean-dark-card {
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
            color: white;
            border-radius: 20px;
            padding: 20px 24px;
            border: 1px solid rgba(255,255,255,0.12);
            box-shadow: 0 10px 28px rgba(0,0,0,0.28);
        }

        .clean-insight-card {
            background: #0f172a;
            color: white;
ffffff;
            border: 1px solid #e5e7eb;
            border-radius: 18px;
            padding: 18px 20px;
            box-shadow: 0 8px 24px rgba(15,23,42,0.08);
        }

        .clean-dark-card {
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
            color: white;
            border-radius: 20            border-radius: 18px;
            padding: 18px 22px;
            border-left: 5px solid #38bdf8;
            box-shadow: 0 10px 26px rgba(0,0,0,0.26);
        }

        .small-muted {
            color: #64748b;
            font-size: 0.85rem;
        }

        .section-divider {
            height: 1px;
            background: rgba(148,163,184,0.25);
            margin: 28px 0;
        }
    </style>
    """,
    unsafe_allow_html=True,
)



load_dotenv()

COLORBLIND_PALETTE = [
    "#0072B2",  # blue
    "#D55E00",  # vermillion
    "#009E73",  # green
    "#CC79A7",  # purple
    "#E69F00",  # orange
    "#56B4E9",  # sky blue
    "#F0E442",  # yellow
    "#999999",  # grey
]

px.defaults.template = "plotly_dark"
px.defaults.color_discrete_sequence = COLORBLIND_PALETTE



# ============================================================
# STYLING
# ============================================================

st.markdown(
    """
    <style>
        .main {
            background-color: #f7f8fb;
        }

        .block-container {
            padding-top: 1.2rem;
            padding-bottom: 2rem;
        }

        .app-title {
            font-size: 2.2rem;
            font-weight: 800;
            color: #111827;
            margin-bottom: 0.2rem;
        }

        .app-subtitle {
            font-size: 1rem;
            color: #6b7280;
            margin-bottom: 1.4rem;
        }

        .kpi-card {
            background: white;
            border: 1px solid #e5e7eb;
            border-radius: 16px;
            padding: 18px 18px;
            box-shadow: 0 4px 14px rgba(0,0,0,0.04);
            min-height: 112px;
        }

        .kpi-label {
            color: #6b7280;
            font-size: 0.82rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }

        .kpi-value {
            color: #111827;
            font-size: 2rem;
            font-weight: 800;
            line-height: 1.15;
            margin-top: 8px;
        }

        .kpi-note {
            color: #6b7280;
            font-size: 0.82rem;
            margin-top: 4px;
        }

        .section-card {
            background: white;
            border: 1px solid #e5e7eb;
            border-radius: 16px;
            padding: 18px;
            box-shadow: 0 4px 14px rgba(0,0,0,0.035);
            margin-bottom: 1rem;
        }

        .story-box {
            background: #111827;
            color: #f9fafb;
            border-radius: 16px;
            padding: 20px;
            margin-bottom: 1rem;
        }

        .story-box h3 {
            color: #ffffff;
            margin-top: 0;
        }

        .small-muted {
            color: #6b7280;
            font-size: 0.88rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# DATABASE CONNECTION AND PUBLIC SNAPSHOT MODE
# ============================================================

APP_DIR = Path(__file__).resolve().parent
SNAPSHOT_DATA_DIR = APP_DIR / "data"

# Local Docker provides POSTGRES_HOST, so it continues using PostgreSQL.
# Streamlit Community Cloud does not provide POSTGRES_HOST, so it uses
# the published Parquet mart snapshots.
APP_DATA_MODE = os.getenv(
    "APP_DATA_MODE",
    "database" if os.getenv("POSTGRES_HOST") else "snapshot",
).strip().lower()

SNAPSHOT_JSON_COLUMNS = {
    "geometry_coordinates",
    "streamlit_path_lnglat",
    "streamlit_point_lnglat",
    "warning_streamlit_path_lnglat",
    "map_payload_lnglat",
}


def decode_snapshot_json_columns(dataframe: pd.DataFrame) -> pd.DataFrame:
    dataframe = dataframe.copy()

    for column in SNAPSHOT_JSON_COLUMNS.intersection(dataframe.columns):
        def decode_value(value):
            if value is None:
                return None

            try:
                if pd.isna(value):
                    return None
            except (TypeError, ValueError):
                pass

            if isinstance(value, (list, dict)):
                return value

            if not isinstance(value, str):
                return value

            stripped = value.strip()

            if not stripped:
                return None

            if stripped[0] not in "[{":
                return value

            try:
                return json.loads(stripped)
            except (json.JSONDecodeError, TypeError):
                return value

        dataframe[column] = dataframe[column].map(decode_value)

    return dataframe


def load_snapshot_table(table_name: str) -> pd.DataFrame:
    parquet_path = SNAPSHOT_DATA_DIR / f"{table_name}.parquet"

    if not parquet_path.exists():
        return pd.DataFrame()

    dataframe = pd.read_parquet(parquet_path)
    return decode_snapshot_json_columns(dataframe)



@st.cache_resource
def get_engine():
    db_host = os.getenv("POSTGRES_HOST", "localhost")
    db_port = os.getenv("POSTGRES_PORT", "5432")
    db_name = os.getenv("POSTGRES_DB", "airflow")
    db_user = os.getenv("POSTGRES_USER", "airflow")
    db_password = os.getenv("POSTGRES_PASSWORD", "airflow")

    url = f"postgresql+psycopg2://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    return create_engine(url, pool_pre_ping=True)


@st.cache_data(ttl=300)
def find_table_schema(table_name: str) -> Optional[str]:
    if APP_DATA_MODE == "snapshot":
        parquet_path = SNAPSHOT_DATA_DIR / f"{table_name}.parquet"
        return "snapshot" if parquet_path.exists() else None

    engine = get_engine()
    query = text(
        """
        select table_schema
        from information_schema.tables
        where table_name = :table_name
          and table_schema not in ('pg_catalog', 'information_schema')
        order by
            case
                when table_schema = 'public' then 1
                when table_schema like '%mart%' then 2
                when table_schema like '%dbt%' then 3
                else 9
            end,
            table_schema
        limit 1
        """
    )
    with engine.connect() as conn:
        result = conn.execute(query, {"table_name": table_name}).fetchone()
    return result[0] if result else None


@st.cache_data(ttl=300)
def load_table(table_name: str) -> pd.DataFrame:
    if APP_DATA_MODE == "snapshot":
        return load_snapshot_table(table_name)

    schema = find_table_schema(table_name)
    if not schema:
        return pd.DataFrame()

    engine = get_engine()
    sql = f'SELECT * FROM "{schema}"."{table_name}"'
    return pd.read_sql(sql, engine)


@st.cache_data(ttl=300)
def load_latest_snapshot_table(table_name: str) -> pd.DataFrame:
    if APP_DATA_MODE == "snapshot":
        return load_snapshot_table(table_name)

    schema = find_table_schema(table_name)
    if not schema:
        return pd.DataFrame()

    engine = get_engine()

    column_query = text(
        """
        select column_name
        from information_schema.columns
        where table_schema = :schema_name
          and table_name = :table_name
        """
    )

    with engine.connect() as conn:
        columns = [
            row[0]
            for row in conn.execute(
                column_query,
                {"schema_name": schema, "table_name": table_name}
            ).fetchall()
        ]

    if "snapshot_id" in columns:
        sql = f"""
            SELECT *
            FROM "{schema}"."{table_name}"
            WHERE snapshot_id = (
                SELECT MAX(snapshot_id)
                FROM "{schema}"."{table_name}"
            )
        """
    elif "snapshot_date" in columns:
        sql = f"""
            SELECT *
            FROM "{schema}"."{table_name}"
            WHERE snapshot_date = (
                SELECT MAX(snapshot_date)
                FROM "{schema}"."{table_name}"
            )
        """
    else:
        sql = f'SELECT * FROM "{schema}"."{table_name}"'

    return pd.read_sql(sql, engine)



@st.cache_data(ttl=300)
def load_warning_persistence_summary() -> pd.DataFrame:
    if APP_DATA_MODE == "snapshot":
        return pd.DataFrame()

    schema = find_table_schema("prep_warnings")
    if not schema:
        return pd.DataFrame()

    engine = get_engine()

    sql = f"""
        select
            road_id,
            identifier as warning_identifier,
            coalesce(max(warning_category::text), max(display_type::text), 'unknown') as warning_category,
            count(distinct snapshot_id) as snapshot_appearances,
            min(snapshot_at) as first_seen,
            max(snapshot_at) as last_seen,
            round(
                (extract(epoch from (max(snapshot_at) - min(snapshot_at))) / 86400.0)::numeric,
                2
            ) as visibility_days
        from "{schema}"."prep_warnings"
        group by road_id, identifier
        having count(distinct snapshot_id) > 1
        order by snapshot_appearances desc
        limit 5000
    """

    try:
        return pd.read_sql(sql, engine)
    except Exception as e:
        print(f"Warning persistence query failed: {e}")
        return pd.DataFrame()


    engine = get_engine()

    sql = f"""
        select
            road_id,
            identifier as warning_identifier,
            coalesce(max(warning_category), max(display_type), 'unknown') as warning_category,
            count(distinct snapshot_id) as snapshot_appearances,
            min(snapshot_at) as first_seen,
            max(snapshot_at) as last_seen,
            round(
                extract(epoch from (max(snapshot_at) - min(snapshot_at))) / 86400.0,
                2
            ) as visibility_days
        from "{schema}"."prep_warnings"
        group by road_id, identifier
        order by snapshot_appearances desc
        limit 5000
    """

    try:
        return pd.read_sql(sql, engine)
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=300)
def load_schedule_persistence_summary(table_name: str, event_label: str) -> pd.DataFrame:
    if APP_DATA_MODE == "snapshot":
        return pd.DataFrame()

    schema = find_table_schema(table_name)
    if not schema:
        return pd.DataFrame()

    engine = get_engine()

    column_query = text(
        """
        select column_name
        from information_schema.columns
        where table_schema = :schema_name
          and table_name = :table_name
        """
    )

    with engine.connect() as conn:
        columns = [
            row[0]
            for row in conn.execute(
                column_query,
                {"schema_name": schema, "table_name": table_name}
            ).fetchall()
        ]

    if "snapshot_id" not in columns or "road_id" not in columns or "identifier" not in columns:
        return pd.DataFrame()

    snapshot_col = "snapshot_time" if "snapshot_time" in columns else "snapshot_at" if "snapshot_at" in columns else None
    start_col = "window_start_at" if "window_start_at" in columns else None
    end_col = "window_end_at" if "window_end_at" in columns else None
    title_col = "title" if "title" in columns else None
    freq_col = "frequency_type" if "frequency_type" in columns else None

    if not snapshot_col:
        return pd.DataFrame()

    title_expr = f"max({title_col}::text)" if title_col else "null::text"
    freq_expr = f"max({freq_col}::text)" if freq_col else "null::text"
    start_expr = f"min({start_col})" if start_col else "null::timestamp"
    end_min_expr = f"min({end_col})" if end_col else "null::timestamp"
    end_max_expr = f"max({end_col})" if end_col else "null::timestamp"
    end_versions_expr = f"count(distinct {end_col}::text)" if end_col else "0"

    sql = f"""
        select
            road_id,
            identifier,
            '{event_label}'::text as event_type,
            {title_expr} as event_title,
            {freq_expr} as frequency_type,
            count(distinct snapshot_id) as snapshot_appearances,
            min({snapshot_col}) as first_seen,
            max({snapshot_col}) as last_seen,
            {start_expr} as earliest_window_start,
            {end_min_expr} as earliest_recorded_end,
            {end_max_expr} as latest_recorded_end,
            {end_versions_expr} as end_date_versions,
            round(
                (extract(epoch from (max({snapshot_col}) - min({snapshot_col}))) / 86400.0)::numeric,
                2
            ) as visibility_days
        from "{schema}"."{table_name}"
        group by road_id, identifier
        having count(distinct snapshot_id) > 1
        order by end_date_versions desc, snapshot_appearances desc
        limit 5000
    """

    try:
        df = pd.read_sql(sql, engine)
    except Exception as e:
        print(f"{event_label} persistence query failed: {e}")
        return pd.DataFrame()

    if df.empty:
        return df

    df["repeated_event_signal"] = df.apply(
        lambda r: "Possible delayed/extended event"
        if pd.to_numeric(r.get("end_date_versions", 0), errors="coerce") > 1
        else "Repeated across snapshots",
        axis=1,
    )

    return df


def safe_num(value, decimals=0):
    if pd.isna(value):
        return "—"
    try:
        if decimals == 0:
            return f"{float(value):,.0f}"
        return f"{float(value):,.{decimals}f}"
    except Exception:
        return str(value)


def kpi_card(label, value, note=None):
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-note">{note or ""}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def section_header(title, subtitle=None):
    st.markdown(f"### {title}")
    if subtitle:
        st.markdown(f'<div class="small-muted">{subtitle}</div>', unsafe_allow_html=True)


# ============================================================
# LOAD DATA
# ============================================================

with st.spinner("Loading marts from PostgreSQL..."):
    overview_df = load_table("mart_dashboard_overview_latest")
    corridor_df = load_table("mart_corridor_intelligence_latest")
    event_df = load_table("mart_event_surface_latest")
    windows_df = load_table("mart_disruption_windows_upcoming")
    map_df = load_table("mart_map_layers_latest")
    # Latest-snapshot prep tables for richer Network Overview visuals.
    # These avoid loading full historical prep tables into Streamlit.
    prep_roadworks_df = load_latest_snapshot_table("prep_roadworks")
    prep_roadwork_windows_df = load_latest_snapshot_table("prep_roadwork_schedule_windows")
    prep_closures_df = load_latest_snapshot_table("prep_closures")
    prep_closure_windows_df = load_latest_snapshot_table("prep_closure_schedule_windows")
    prep_warnings_df = load_latest_snapshot_table("prep_warnings")
    prep_parking_df = load_latest_snapshot_table("prep_parking_lorry")
    prep_charging_df = load_latest_snapshot_table("prep_charging_stations")
    warning_persistence_df = load_warning_persistence_summary()
    roadwork_persistence_df = load_schedule_persistence_summary(
        "prep_roadwork_schedule_windows",
        "roadwork",
    )
    closure_persistence_df = load_schedule_persistence_summary(
        "prep_closure_schedule_windows",
        "closure",
    )



# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.title("🚛 Command Centre")
st.sidebar.caption("Autobahn Freight Risk Intelligence")

available_roads = []
if not corridor_df.empty and "road_id" in corridor_df.columns:
    available_roads = sorted(corridor_df["road_id"].dropna().unique().tolist())

selected_roads = st.sidebar.multiselect(
    "Filter corridors",
    options=available_roads,
    default=[],
)

st.sidebar.markdown("---")

if not event_df.empty and "object_type" in event_df.columns:
    object_types = sorted(event_df["object_type"].dropna().unique().tolist())
else:
    object_types = []

selected_object_types = st.sidebar.multiselect(
    "Object types",
    options=object_types,
    default=[],
)

st.sidebar.markdown("---")
st.sidebar.caption("Prototype status")
st.sidebar.success("Connected to dbt marts")


# Apply filters
corridor_view = corridor_df.copy()
event_view = event_df.copy()
windows_view = windows_df.copy()
map_view = map_df.copy()

if selected_roads:
    if "road_id" in corridor_view.columns:
        corridor_view = corridor_view[corridor_view["road_id"].isin(selected_roads)]
    if "road_id" in event_view.columns:
        event_view = event_view[event_view["road_id"].isin(selected_roads)]
    if "road_id" in windows_view.columns:
        windows_view = windows_view[windows_view["road_id"].isin(selected_roads)]
    if "road_id" in map_view.columns:
        map_view = map_view[map_view["road_id"].isin(selected_roads)]

if selected_object_types and "object_type" in event_view.columns:
    event_view = event_view[event_view["object_type"].isin(selected_object_types)]


# ============================================================
# HEADER
# ============================================================

st.markdown('<div class="app-title">Autobahn Freight Risk Intelligence</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="app-subtitle">A command-centre prototype translating German Autobahn disruptions into corridor-level freight decision pressure.</div>',
    unsafe_allow_html=True,
)


# ============================================================
# FAIL-SAFE IF TABLES NOT FOUND
# ============================================================

missing_tables = []
for name, df in {
    "mart_dashboard_overview_latest": overview_df,
    "mart_corridor_intelligence_latest": corridor_df,
    "mart_event_surface_latest": event_df,
    "mart_disruption_windows_upcoming": windows_df,
    "mart_map_layers_latest": map_df,
}.items():
    if df.empty:
        missing_tables.append(name)

if missing_tables:
    st.error("Some mart tables could not be loaded.")
    st.write(missing_tables)
    st.info("Check PostgreSQL host/user/password/database and confirm dbt created the marts.")
    st.stop()


overview = overview_df.iloc[0]



# ============================================================
# NETWORK OVERVIEW V2 HELPERS
# ============================================================

def first_existing_col(df, candidates):
    if df is None or df.empty:
        return None
    for col in candidates:
        if col in df.columns:
            return col
    return None


def filter_by_road(df, road_scope):
    if df is None or df.empty:
        return pd.DataFrame()

    out = df.copy()

    if road_scope == "All roads":
        return out

    if "road_id" in out.columns:
        return out[out["road_id"].astype(str) == str(road_scope)].copy()

    return out


def contains_any_text(df, columns, pattern):
    if df is None or df.empty:
        return pd.Series(False, index=[])

    cols = [c for c in columns if c in df.columns]

    if not cols:
        return pd.Series(False, index=df.index)

    combined = df[cols].astype(str).agg(" ".join, axis=1)
    return combined.str.contains(pattern, case=False, na=False)


def latest_event_mask(df, event_type):
    if df is None or df.empty:
        return pd.Series(False, index=[])

    cols = [
        "object_type",
        "object_group",
        "source_model",
        "display_type",
        "primary_category",
        "secondary_category",
        "dashboard_layer_type",
    ]

    if event_type == "roadwork":
        return contains_any_text(df, cols, "roadwork|roadworks|short_term_roadwork|short-term")
    if event_type == "closure":
        return contains_any_text(df, cols, "closure|closures")
    if event_type == "warning":
        return contains_any_text(df, cols, "warning|warnings")

    return pd.Series(False, index=df.index)


def count_active_latest_events(event_scope, event_type, fallback_value=0):
    if event_scope is None or event_scope.empty:
        return fallback_value

    subset = event_scope[latest_event_mask(event_scope, event_type)].copy()

    if subset.empty:
        return fallback_value

    if "is_future" in subset.columns:
        return int((subset["is_future"].fillna(False) == False).sum())

    return int(len(subset))


def get_scope_summary(overview_row, corridor_df, road_scope):
    if road_scope == "All roads":
        return {
            "risk_events": overview_row.get("total_risk_events", 0),
            "roadworks": overview_row.get("total_roadwork_events", 0),
            "closures": overview_row.get("total_closure_events", 0),
            "warnings": overview_row.get("total_warning_events", 0),
            "support_assets": overview_row.get("total_support_assets", 0),
            "parking_spaces": overview_row.get("total_lorry_parking_spaces", 0),
            "charging_points": overview_row.get("total_charging_points", 0),
            "critical_high_windows": overview_row.get("total_critical_pressure_windows", 0) + overview_row.get("total_high_pressure_windows", 0),
            "night_windows": overview_row.get("total_night_windows", 0),
            "top_risk_road": overview_row.get("top_risk_corridor", "—"),
            "top_gap_road": overview_row.get("top_gap_corridor", "—"),
        }

    if corridor_df is None or corridor_df.empty or "road_id" not in corridor_df.columns:
        return {
            "risk_events": 0,
            "roadworks": 0,
            "closures": 0,
            "warnings": 0,
            "support_assets": 0,
            "parking_spaces": 0,
            "charging_points": 0,
            "critical_high_windows": 0,
            "night_windows": 0,
            "top_risk_road": road_scope,
            "top_gap_road": road_scope,
        }

    road_row = corridor_df[corridor_df["road_id"].astype(str) == str(road_scope)].copy()

    if road_row.empty:
        return {
            "risk_events": 0,
            "roadworks": 0,
            "closures": 0,
            "warnings": 0,
            "support_assets": 0,
            "parking_spaces": 0,
            "charging_points": 0,
            "critical_high_windows": 0,
            "night_windows": 0,
            "top_risk_road": road_scope,
            "top_gap_road": road_scope,
        }

    row = road_row.iloc[0]

    return {
        "risk_events": row.get("total_risk_events", 0),
        "roadworks": row.get("roadwork_events", 0),
        "closures": row.get("closure_events", 0),
        "warnings": row.get("warning_events", 0),
        "support_assets": row.get("total_support_assets", 0),
        "parking_spaces": row.get("total_lorry_parking_spaces", 0),
        "charging_points": row.get("total_charging_points", 0),
        "critical_high_windows": row.get("critical_pressure_windows", 0) + row.get("high_pressure_windows", 0),
        "night_windows": row.get("night_windows", 0),
        "top_risk_road": road_scope,
        "top_gap_road": road_scope,
    }


def parse_datetime_series(series):
    parsed = pd.to_datetime(series, errors="coerce", utc=True)
    return parsed.dt.tz_convert(None)


def apply_time_status_to_windows(df, time_status):
    if df is None or df.empty:
        return pd.DataFrame()

    out = df.copy()

    if time_status == "All":
        return out

    if "planning_horizon_bucket" in out.columns:
        bucket = out["planning_horizon_bucket"].astype(str).str.lower()

        if time_status == "Active now":
            return out[bucket.str.contains("active|in_window|starts_today", na=False)].copy()

        if time_status == "Starting within 24h":
            return out[bucket.str.contains("next_24h|starts_today|active|in_window", na=False)].copy()

        if time_status == "Future scheduled":
            return out[
                bucket.str.contains("next_72h|next_7|next_14|next_30|future|beyond", na=False)
            ].copy()

    now_ts = pd.Timestamp.now()

    if "window_start_at" in out.columns:
        out["_window_start_tmp"] = parse_datetime_series(out["window_start_at"])
    else:
        out["_window_start_tmp"] = pd.NaT

    if "window_end_at" in out.columns:
        out["_window_end_tmp"] = parse_datetime_series(out["window_end_at"])
    else:
        out["_window_end_tmp"] = pd.NaT

    if time_status == "Active now":
        return out[
            (out["_window_start_tmp"].notna())
            & (out["_window_end_tmp"].notna())
            & (out["_window_start_tmp"] <= now_ts)
            & (out["_window_end_tmp"] >= now_ts)
        ].copy()

    if time_status == "Starting within 24h":
        return out[
            (out["_window_start_tmp"].notna())
            & (out["_window_start_tmp"] >= now_ts)
            & (out["_window_start_tmp"] <= now_ts + pd.Timedelta(hours=24))
        ].copy()

    if time_status == "Future scheduled":
        return out[
            (out["_window_start_tmp"].notna())
            & (out["_window_start_tmp"] > now_ts + pd.Timedelta(hours=24))
        ].copy()

    return out



def safe_cell_text(value):
    if value is None:
        return ""

    if isinstance(value, pd.Series):
        if value.empty:
            return ""
        value = value.iloc[0]

    if isinstance(value, (list, tuple, set)):
        return " ".join([safe_cell_text(v) for v in value])

    if isinstance(value, dict):
        return " ".join([safe_cell_text(v) for v in value.values()])

    try:
        missing = pd.isna(value)
        if isinstance(missing, bool) and missing:
            return ""
    except Exception:
        pass

    return str(value)


def classify_roadwork_dashboard_type(row):
    text_parts = []

    for col in [
        "roadwork_type",
        "roadwork_record_type",
        "display_type",
        "source_model",
        "object_type",
        "icon",
        "icon_code",
        "icon_id",
        "title",
        "subtitle",
        "description_text",
        "description",
    ]:
        if col in row.index:
            cell_text = safe_cell_text(row.get(col)).lower()
            if cell_text:
                text_parts.append(cell_text)

    text = " ".join(text_parts)

    if "short" in text or "warnkegel" in text or "cone" in text or "short_term" in text:
        return "Short-term roadworks"

    return "Long-term roadworks"


def classify_closure_dashboard_group(row):
    bool_checks = {
        "Main Highway Corridor": [
            "is_mainline_closure",
            "is_both_directions_full_closure",
        ],
        "Interchange Connections": [
            "is_connection_closure",
        ],
        "Local Town Ramps": [
            "is_entry_exit_closure",
            "is_entry_ramp_closure",
            "is_exit_ramp_closure",
            "is_access_road_closure",
        ],
    }

    for group, cols in bool_checks.items():
        for col in cols:
            if col in row.index:
                val_text = safe_cell_text(row.get(col)).strip().lower()
                if val_text in ["true", "1", "yes", "y"]:
                    return group

    text_parts = []

    for col in [
        "closure_record_type",
        "closure_scope",
        "closure_type",
        "route_section_group",
        "route_section_text",
        "title",
        "subtitle",
        "description_text",
    ]:
        if col in row.index:
            cell_text = safe_cell_text(row.get(col)).lower()
            if cell_text:
                text_parts.append(cell_text)

    text = " ".join(text_parts)

    if "mainline" in text or "directional" in text:
        return "Main Highway Corridor"

    if "connection" in text or "interchange" in text or "from_main" in text or "to_main" in text:
        return "Interchange Connections"

    if "ramp" in text or "entry_exit" in text or "access" in text:
        return "Local Town Ramps"

    return "Other / Unclassified"


def add_duration_days(df, start_candidates, end_candidates):
    if df is None or df.empty:
        return pd.DataFrame()

    out = df.copy()

    start_col = first_existing_col(out, start_candidates)
    end_col = first_existing_col(out, end_candidates)

    if not start_col or not end_col:
        out["duration_days"] = pd.NA
        return out

    out["_start_dt"] = parse_datetime_series(out[start_col])
    out["_end_dt"] = parse_datetime_series(out[end_col])

    out["duration_days"] = (out["_end_dt"] - out["_start_dt"]).dt.total_seconds() / 86400
    out.loc[out["duration_days"] < 0, "duration_days"] = pd.NA
    out.loc[out["duration_days"] > 3650, "duration_days"] = pd.NA

    return out


def roadwork_type_profile(prep_roadworks_scope, event_scope):
    if prep_roadworks_scope is not None and not prep_roadworks_scope.empty:
        base = prep_roadworks_scope.copy()
    else:
        base = event_scope[latest_event_mask(event_scope, "roadwork")].copy()

    if base.empty:
        return pd.DataFrame(columns=["roadwork_type", "count"])

    base["roadwork_type"] = base.apply(classify_roadwork_dashboard_type, axis=1)

    out = base["roadwork_type"].value_counts().reset_index()
    out.columns = ["roadwork_type", "count"]

    return out


def roadwork_duration_profile(prep_roadworks_scope, prep_roadwork_windows_scope):
    rows = []

    if prep_roadworks_scope is not None and not prep_roadworks_scope.empty:
        long_df = prep_roadworks_scope.copy()
        long_df["roadwork_type"] = long_df.apply(classify_roadwork_dashboard_type, axis=1)
        long_df = long_df[long_df["roadwork_type"] == "Long-term roadworks"].copy()

        long_df = add_duration_days(
            long_df,
            [
                "event_start_at",
                "description_begin_at",
                "start_at",
                "start_timestamp",
                "startTimestamp",
                "start_date",
                "api_start_at",
                "start_timestamp_raw",
            ],
            [
                "event_end_at",
                "description_end_at",
                "overall_measure_end_date",
                "overall_project_end_date",
                "end_at",
                "end_timestamp",
                "endTimestamp",
                "end_date",
            ],
        )

        avg_long = pd.to_numeric(long_df.get("duration_days", pd.Series(dtype=float)), errors="coerce").dropna()

        if not avg_long.empty:
            rows.append({
                "roadwork_type": "Long-term roadworks",
                "average_duration_days": avg_long.mean(),
                "basis": "Average parent event span",
            })

    if prep_roadwork_windows_scope is not None and not prep_roadwork_windows_scope.empty:
        short_df = prep_roadwork_windows_scope.copy()

        short_df = add_duration_days(
            short_df,
            ["window_start_at", "start_at", "schedule_start_at"],
            ["window_end_at", "end_at", "schedule_end_at"],
        )

        avg_short = pd.to_numeric(short_df.get("duration_days", pd.Series(dtype=float)), errors="coerce").dropna()

        if not avg_short.empty:
            rows.append({
                "roadwork_type": "Short-term / scheduled windows",
                "average_duration_days": avg_short.mean(),
                "basis": "Average disruption window span",
            })

    return pd.DataFrame(rows)


def closure_impact_profile(prep_closures_scope, event_scope):
    if prep_closures_scope is not None and not prep_closures_scope.empty:
        base = prep_closures_scope.copy()
    else:
        base = event_scope[latest_event_mask(event_scope, "closure")].copy()

    if base.empty:
        return pd.DataFrame(columns=["closure_group", "count"])

    base["closure_group"] = base.apply(classify_closure_dashboard_group, axis=1)

    out = base["closure_group"].value_counts().reset_index()
    out.columns = ["closure_group", "count"]

    return out


def build_timeline_df(df, time_status, max_rows=80):
    if df is None or df.empty:
        return pd.DataFrame()

    out = df.copy()
    out = apply_time_status_to_windows(out, time_status)

    if out.empty:
        return out

    if "window_start_at" not in out.columns or "window_end_at" not in out.columns:
        return pd.DataFrame()

    out["window_start_at"] = parse_datetime_series(out["window_start_at"])
    out["window_end_at"] = parse_datetime_series(out["window_end_at"])

    out = out.dropna(subset=["window_start_at", "window_end_at"])
    out = out[out["window_end_at"] > out["window_start_at"]].copy()

    if out.empty:
        return out

    if "freight_window_pressure_score" in out.columns:
        out = out.sort_values("freight_window_pressure_score", ascending=False)
    elif "closure_severity_score" in out.columns:
        out = out.sort_values("closure_severity_score", ascending=False)

    return out.head(max_rows)


def charging_speed_bucket_from_kw(value):
    try:
        kw = float(value)
    except Exception:
        return "Unknown power"

    if pd.isna(kw):
        return "Unknown power"

    if kw >= 150:
        return "Fast charging · 150 kW+"

    if kw >= 50:
        return "Medium charging · 50–149 kW"

    if kw > 0:
        return "Regular charging · below 50 kW"

    return "Unknown power"


def charging_speed_profile(prep_charging_scope, event_scope):
    if prep_charging_scope is not None and not prep_charging_scope.empty:
        base = prep_charging_scope.copy()
    else:
        base = event_scope[contains_any_text(event_scope, ["object_type", "dashboard_layer_type"], "charging")].copy()

    if base.empty:
        return pd.DataFrame(columns=["charging_speed", "stations", "charging_points", "share_pct", "avg_max_power_kw"])

    power_col = first_existing_col(base, ["max_power_kw", "maximum_power_kw", "charging_max_power_kw"])
    point_col = first_existing_col(base, ["charging_point_count", "number_of_charging_points", "charging_points"])

    if power_col:
        base["charging_speed"] = base[power_col].apply(charging_speed_bucket_from_kw)
        base["_max_power_kw"] = pd.to_numeric(base[power_col], errors="coerce")
    else:
        base["charging_speed"] = "Unknown power"
        base["_max_power_kw"] = pd.NA

    if point_col:
        base["_charging_points"] = pd.to_numeric(base[point_col], errors="coerce").fillna(0)
    else:
        base["_charging_points"] = 0

    result = (
        base
        .groupby("charging_speed", as_index=False)
        .agg(
            stations=("charging_speed", "size"),
            charging_points=("_charging_points", "sum"),
            avg_max_power_kw=("_max_power_kw", "mean"),
        )
    )

    total = result["stations"].sum()
    result["share_pct"] = result["stations"] / total * 100 if total else 0

    order = {
        "Fast charging · 150 kW+": 1,
        "Medium charging · 50–149 kW": 2,
        "Regular charging · below 50 kW": 3,
        "Unknown power": 4,
    }

    result["order"] = result["charging_speed"].map(order).fillna(99)
    result = result.sort_values("order")

    return result


def parking_amenity_profile(prep_parking_scope, event_scope):
    if prep_parking_scope is not None and not prep_parking_scope.empty:
        base = prep_parking_scope.copy()
    else:
        base = event_scope[contains_any_text(event_scope, ["object_type", "dashboard_layer_type"], "parking|lorry")].copy()

    if base.empty:
        return pd.DataFrame(columns=["amenity", "locations"])

    amenity_cols = {
        "Toilet / WC": ["has_toilet"],
        "Shower": ["has_shower"],
        "Fuel station": ["has_fuel_station"],
        "Restaurant / food": ["has_restaurant"],
        "Shop / kiosk": ["has_kiosk_or_shop", "has_shop", "has_kiosk"],
        "DocStop": ["has_docstop"],
        "Charging support": ["has_charging_station", "has_charging"],
        "Toll terminal": ["has_toll_terminal"],
        "Hotel / motel": ["has_hotel_or_motel"],
    }

    text_cols = [
        c for c in base.columns
        if base[c].dtype == "object" or str(base[c].dtype).startswith("string")
    ]

    if text_cols:
        combined_text = base[text_cols].astype(str).agg(" ".join, axis=1).str.lower()
    else:
        combined_text = pd.Series("", index=base.index)

    fallback_patterns = {
        "Toilet / WC": "toilet|wc|toilette",
        "Shower": "shower|dusche",
        "Fuel station": "fuel|tankstelle|petrol",
        "Restaurant / food": "restaurant|food|essen|raststätte",
        "Shop / kiosk": "shop|kiosk|geschäft|store",
        "DocStop": "docstop|doc stop",
        "Charging support": "charging|ladestation|electric",
        "Toll terminal": "toll|maut",
        "Hotel / motel": "hotel|motel",
    }

    rows = []

    for amenity, candidates in amenity_cols.items():
        existing = [c for c in candidates if c in base.columns]

        if existing:
            mask = pd.Series(False, index=base.index)
            for col in existing:
                mask = mask | base[col].astype(str).str.lower().isin(["true", "1", "yes", "y"])
            count = int(mask.sum())
        else:
            count = int(combined_text.str.contains(fallback_patterns[amenity], case=False, na=False).sum())

        rows.append({
            "amenity": amenity,
            "locations": count,
        })

    result = pd.DataFrame(rows)
    result = result.sort_values("locations", ascending=True)

    return result



# ============================================================
# TABS
# ============================================================

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Network Overview",
    "Road Intelligence",
    "Event Explorer",
    "Disruption Planner",
    "Route Command Centre",
    "Methodology",
])


# ============================================================
# TAB 1: EXECUTIVE OVERVIEW
# ============================================================



# ============================================================
# PRIORITY STORY HELPERS
# ============================================================

def priority_num(row, col, default=0):
    try:
        value = row.get(col, default)
        if isinstance(value, pd.Series):
            value = value.iloc[0] if not value.empty else default
        if pd.isna(value):
            return float(default)
        return float(value)
    except Exception:
        return float(default)


def priority_int(value):
    try:
        return f"{int(round(float(value))):,}"
    except Exception:
        return "0"


def review_priority_band(score):
    score = float(score or 0)
    if score >= 85:
        return "Very high review priority"
    if score >= 70:
        return "High review priority"
    if score >= 50:
        return "Moderate review priority"
    return "Lower review priority"


def support_gap_band(score):
    score = float(score or 0)
    if score >= 40:
        return "High risk, low visible support"
    if score >= 20:
        return "Some support gap visible"
    if score > 0:
        return "Small support gap"
    return "No visible support gap"


def support_readiness_band(score):
    score = float(score or 0)
    if score >= 80:
        return "Strong visible support"
    if score >= 50:
        return "Moderate visible support"
    if score > 0:
        return "Limited visible support"
    return "No visible support assets"


def build_priority_board(corridor_data, limit=10):
    if corridor_data is None or corridor_data.empty:
        return pd.DataFrame()

    df = corridor_data.copy()

    if "road_id" not in df.columns:
        return pd.DataFrame()

    required_defaults = {
        "corridor_freight_risk_score": 0,
        "risk_support_gap_score": 0,
        "support_shield_score": 0,
        "total_risk_events": 0,
        "roadwork_events": 0,
        "closure_events": 0,
        "warning_events": 0,
        "critical_pressure_windows": 0,
        "high_pressure_windows": 0,
        "night_windows": 0,
        "total_support_assets": 0,
        "total_lorry_parking_spaces": 0,
        "total_charging_points": 0,
    }

    for col, default in required_defaults.items():
        if col not in df.columns:
            df[col] = default
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(default)

    df["critical_high_windows"] = df["critical_pressure_windows"] + df["high_pressure_windows"]
    df["review_priority"] = df["corridor_freight_risk_score"].apply(review_priority_band)
    df["support_gap_signal"] = df["risk_support_gap_score"].apply(support_gap_band)
    df["support_readiness"] = df["support_shield_score"].apply(support_readiness_band)

    df["why_flagged"] = (
        df["total_risk_events"].round(0).astype(int).astype(str) + " risk events · "
        + df["closure_events"].round(0).astype(int).astype(str) + " closures · "
        + df["warning_events"].round(0).astype(int).astype(str) + " warnings · "
        + df["critical_high_windows"].round(0).astype(int).astype(str) + " critical/high windows · "
        + df["total_support_assets"].round(0).astype(int).astype(str) + " support assets"
    )

    df["review_sort_value"] = (
        df["corridor_freight_risk_score"]
        + (df["risk_support_gap_score"] * 0.20)
        + (df["critical_high_windows"].clip(upper=50) * 0.15)
    )

    return (
        df.sort_values(["review_sort_value", "corridor_freight_risk_score"], ascending=False)
        .head(limit)
        .copy()
    )


def road_priority_snapshot(corridor_data, selected_road):
    if corridor_data is None or corridor_data.empty or "road_id" not in corridor_data.columns:
        return None

    road_df = corridor_data[corridor_data["road_id"].astype(str) == str(selected_road)].copy()

    if road_df.empty:
        return None

    row = road_df.iloc[0]
    critical_high = priority_num(row, "critical_pressure_windows") + priority_num(row, "high_pressure_windows")

    return {
        "road_id": selected_road,
        "risk_events": priority_num(row, "total_risk_events"),
        "roadworks": priority_num(row, "roadwork_events"),
        "closures": priority_num(row, "closure_events"),
        "warnings": priority_num(row, "warning_events"),
        "critical_high_windows": critical_high,
        "night_windows": priority_num(row, "night_windows"),
        "support_assets": priority_num(row, "total_support_assets"),
        "parking_spaces": priority_num(row, "total_lorry_parking_spaces"),
        "charging_points": priority_num(row, "total_charging_points"),
        "review_priority": review_priority_band(priority_num(row, "corridor_freight_risk_score")),
        "support_gap_signal": support_gap_band(priority_num(row, "risk_support_gap_score")),
        "support_readiness": support_readiness_band(priority_num(row, "support_shield_score")),
    }


def priority_card(title, value, note):
    return (
        '<div class="section-card" style="min-height:142px;">'
        f'<div class="kpi-label">{title}</div>'
        f'<div style="font-size:1.65rem;font-weight:900;color:#020617;margin-top:10px;line-height:1.2;">{value}</div>'
        f'<div style="font-size:0.92rem;color:#475569;line-height:1.45;margin-top:10px;">{note}</div>'
        '</div>'
    )


def hot_headline_card(label, value, explanation):
    return (
        '<div style="background:#0f172a;border:1px solid rgba(56,189,248,0.28);'
        'border-radius:18px;padding:18px 18px;min-height:145px;box-shadow:0 10px 24px rgba(0,0,0,0.18);">'
        f'<div style="font-size:0.72rem;text-transform:uppercase;letter-spacing:0.11em;color:#93c5fd;font-weight:900;">{label}</div>'
        f'<div style="font-size:1.75rem;font-weight:950;color:#ffffff;margin-top:8px;">{value}</div>'
        f'<div style="font-size:0.94rem;color:#cbd5e1;line-height:1.45;margin-top:8px;">{explanation}</div>'
        '</div>'
    )


def explanation_panel():
    return (
        '<div class="section-card">'
        '<div class="kpi-label">How priority is decided</div>'
        '<div style="font-size:1rem;color:#111827;margin-top:14px;line-height:1.6;">'
        '<b>Very high review priority</b><br>'
        'A road is flagged very high when it combines several strong signals: many risk events, closures, warnings, '
        'critical/high disruption windows, night windows, or a high support-gap signal.<br><br>'
        '<b>Lower review priority</b><br>'
        'A road is lower priority when there are fewer disruption signals, fewer severe timing windows, '
        'or enough visible support to reduce planning pressure.<br><br>'
        '<b>High risk, low visible support</b><br>'
        'This means the road has disruption pressure, but the visible support layer does not look strong enough '
        'compared with that pressure. It does not mean the road is closed; it means planners should check it first.'
        '</div></div>'
    )


def planner_action_panel(title, items):
    body = ""
    for idx, item in enumerate(items, start=1):
        body += (
            '<div style="margin-bottom:18px;">'
            f'<b>{idx}. {item[0]}</b><br>'
            f'<span style="color:#111827;">{item[1]}</span>'
            '</div>'
        )

    return (
        '<div class="section-card">'
        f'<div class="kpi-label">{title}</div>'
        f'<div style="font-size:1rem;color:#111827;margin-top:14px;line-height:1.55;">{body}</div>'
        '</div>'
    )


# ============================================================
# PAGE 1 SCHEDULE + INFRASTRUCTURE DETAIL HELPERS
# ============================================================

def safe_count_true(df, col):
    if df is None or df.empty or col not in df.columns:
        return 0
    return int(df[col].astype(str).str.lower().isin(["true", "1", "yes", "y"]).sum())


def prepare_window_data_for_detail(window_df, time_status):
    if window_df is None or window_df.empty:
        return pd.DataFrame()

    out = apply_time_status_to_windows(window_df, time_status).copy()

    if out.empty:
        return out

    if "window_start_at" in out.columns:
        out["window_start_at"] = parse_datetime_series(out["window_start_at"])
    else:
        out["window_start_at"] = pd.NaT

    if "window_end_at" in out.columns:
        out["window_end_at"] = parse_datetime_series(out["window_end_at"])
    else:
        out["window_end_at"] = pd.NaT

    out = out.dropna(subset=["window_start_at"]).copy()

    if out.empty:
        return out

    if "is_recurring_window" in out.columns:
        recurring_mask = out["is_recurring_window"].astype(str).str.lower().isin(["true", "1", "yes", "y"])
    elif "frequency_type" in out.columns:
        recurring_mask = out["frequency_type"].astype(str).str.contains("daily|weekday|recurring", case=False, na=False)
    else:
        recurring_mask = pd.Series(False, index=out.index)

    out["schedule_type_clean"] = recurring_mask.map({
        True: "Recurring schedule",
        False: "Normal start/end window",
    })

    out["window_month"] = out["window_start_at"].dt.to_period("M").astype(str)
    out["window_date"] = out["window_start_at"].dt.date.astype(str)
    out["start_weekday"] = out["window_start_at"].dt.day_name()

    return out


def render_window_pattern_deep_dive(window_df, time_status, label):
    render_schedule_intelligence_v2(window_df, time_status, label)


def render_charging_infrastructure_insight(charging_scope, road_scope):
    if charging_scope is None or charging_scope.empty:
        return

    df = charging_scope.copy()

    if "max_power_kw" in df.columns:
        df["_max_power_kw"] = pd.to_numeric(df["max_power_kw"], errors="coerce")
    else:
        df["_max_power_kw"] = pd.NA

    if "charging_point_count" in df.columns:
        df["_charging_points"] = pd.to_numeric(df["charging_point_count"], errors="coerce").fillna(0)
    else:
        df["_charging_points"] = 0

    df["_is_fast"] = df["_max_power_kw"].fillna(0) >= 150

    total_locations = len(df)
    fast_locations = int(df["_is_fast"].sum())
    total_points = int(df["_charging_points"].sum())

    if road_scope == "All roads" and "road_id" in df.columns:
        road_summary = (
            df.groupby("road_id", as_index=False)
            .agg(
                charging_locations=("road_id", "size"),
                fast_locations=("_is_fast", "sum"),
                charging_points=("_charging_points", "sum"),
                max_power_kw=("_max_power_kw", "max"),
            )
        )

        top_fast = (
            road_summary
            .sort_values(["fast_locations", "charging_points"], ascending=False)
            .head(1)
        )

        if not top_fast.empty:
            top_road = str(top_fast.iloc[0]["road_id"])
            top_fast_count = int(top_fast.iloc[0]["fast_locations"])
            top_points = int(top_fast.iloc[0]["charging_points"])
        else:
            top_road = "—"
            top_fast_count = 0
            top_points = 0

        insight = (
            f"<b>{top_road}</b> has the strongest visible fast-charging support in this view "
            f"with <b>{top_fast_count}</b> fast-charging locations and <b>{top_points}</b> charging points. "
            f"Across the selected scope, <b>{fast_locations}</b> of <b>{total_locations}</b> charging locations are 150 kW or above."
        )

    else:
        max_power = df["_max_power_kw"].max()
        max_power_text = "unknown" if pd.isna(max_power) else f"{int(max_power)} kW"

        insight = (
            f"<b>{road_scope}</b> has <b>{total_locations}</b> charging locations, "
            f"<b>{fast_locations}</b> fast-charging locations and <b>{total_points}</b> charging points. "
            f"The highest visible charging power is <b>{max_power_text}</b>."
        )

    st.markdown(
        f"""
        <div class="clean-insight-card">
            <b>Charging insight:</b> {insight}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_parking_infrastructure_insight(parking_scope, road_scope):
    if parking_scope is None or parking_scope.empty:
        return

    df = parking_scope.copy()

    if "lorry_parking_spaces" in df.columns:
        df["_lorry_spaces"] = pd.to_numeric(df["lorry_parking_spaces"], errors="coerce").fillna(0)
    else:
        df["_lorry_spaces"] = 0

    amenity_cols = [
        "has_toilet",
        "has_shower",
        "has_fuel_station",
        "has_restaurant",
        "has_kiosk_or_shop",
        "has_docstop",
        "has_charging_station",
        "has_toll_terminal",
        "has_hotel_or_motel",
    ]

    existing_amenity_cols = [c for c in amenity_cols if c in df.columns]

    if existing_amenity_cols:
        amenity_score = pd.Series(0, index=df.index)
        for col in existing_amenity_cols:
            amenity_score = amenity_score + df[col].astype(str).str.lower().isin(["true", "1", "yes", "y"]).astype(int)
        df["_amenity_score"] = amenity_score
    else:
        df["_amenity_score"] = 0

    total_locations = len(df)
    total_spaces = int(df["_lorry_spaces"].sum())
    useful_amenity_locations = int((df["_amenity_score"] > 0).sum())

    if road_scope == "All roads" and "road_id" in df.columns:
        road_summary = (
            df.groupby("road_id", as_index=False)
            .agg(
                parking_locations=("road_id", "size"),
                lorry_spaces=("_lorry_spaces", "sum"),
                amenity_locations=("_amenity_score", lambda x: int((x > 0).sum())),
            )
        )

        top_spaces = (
            road_summary
            .sort_values(["lorry_spaces", "amenity_locations"], ascending=False)
            .head(1)
        )

        if not top_spaces.empty:
            top_road = str(top_spaces.iloc[0]["road_id"])
            top_space_count = int(top_spaces.iloc[0]["lorry_spaces"])
            top_amenity_count = int(top_spaces.iloc[0]["amenity_locations"])
        else:
            top_road = "—"
            top_space_count = 0
            top_amenity_count = 0

        insight = (
            f"<b>{top_road}</b> has the strongest visible lorry-parking capacity in this view "
            f"with <b>{top_space_count}</b> lorry spaces and <b>{top_amenity_count}</b> parking locations with at least one visible amenity. "
            f"Across the selected scope there are <b>{total_spaces}</b> visible lorry spaces."
        )

    else:
        insight = (
            f"<b>{road_scope}</b> has <b>{total_locations}</b> lorry-parking locations, "
            f"<b>{total_spaces}</b> visible lorry spaces and <b>{useful_amenity_locations}</b> locations with at least one visible amenity."
        )

    st.markdown(
        f"""
        <div class="clean-insight-card">
            <b>Lorry parking insight:</b> {insight}
        </div>
        """,
        unsafe_allow_html=True,
    )



# ============================================================
# PAGE 1 SCHEDULE INTELLIGENCE V2
# ============================================================


def extract_hour_from_time_value(series):
    if series is None:
        return pd.Series(dtype="Int64")

    s = series.astype(str).str.strip()

    # Handles values like:
    # 22:00:00
    # 22:00
    # 2026-06-16 22:00:00
    hour_text = s.str.extract(r'(?:^|\s)([01]?\d|2[0-3])(?=:)')[0]

    return pd.to_numeric(hour_text, errors="coerce").astype("Int64")


def get_today_reference():
    return pd.Timestamp.now().normalize()


def half_month_start(dt):
    dt = pd.Timestamp(dt)
    day = 1 if dt.day <= 15 else 16
    return pd.Timestamp(year=dt.year, month=dt.month, day=day)


def next_half_month_start(dt):
    dt = pd.Timestamp(dt)
    if dt.day == 1:
        return pd.Timestamp(year=dt.year, month=dt.month, day=16)
    if dt.month == 12:
        return pd.Timestamp(year=dt.year + 1, month=1, day=1)
    return pd.Timestamp(year=dt.year, month=dt.month + 1, day=1)


def half_month_label(start_dt):
    start_dt = pd.Timestamp(start_dt)
    if start_dt.day == 1:
        end_day = 15
    else:
        if start_dt.month == 12:
            next_month = pd.Timestamp(year=start_dt.year + 1, month=1, day=1)
        else:
            next_month = pd.Timestamp(year=start_dt.year, month=start_dt.month + 1, day=1)
        end_day = (next_month - pd.Timedelta(days=1)).day

    return f"{start_dt.strftime('%b')} {start_dt.day}-{end_day} {start_dt.year}"


def schedule_type_from_window_df(df):
    out = df.copy()

    if "is_recurring_window" in out.columns:
        recurring_mask = out["is_recurring_window"].astype(str).str.lower().isin(["true", "1", "yes", "y"])
    elif "frequency_type" in out.columns:
        recurring_mask = out["frequency_type"].astype(str).str.contains(
            "daily|weekday|recurring|specific_weekdays",
            case=False,
            na=False,
        )
    else:
        recurring_mask = pd.Series(False, index=out.index)

    out["schedule_type_clean"] = recurring_mask.map({
        True: "Recurring schedule",
        False: "Normal start/end window",
    })

    return out


def prepare_schedule_windows_v2(window_df, time_status):
    if window_df is None or window_df.empty:
        return pd.DataFrame()

    out = apply_time_status_to_windows(window_df, time_status).copy()

    if out.empty:
        return out

    if "window_start_at" in out.columns:
        out["window_start_at"] = parse_datetime_series(out["window_start_at"])
    else:
        out["window_start_at"] = pd.NaT

    if "window_end_at" in out.columns:
        out["window_end_at"] = parse_datetime_series(out["window_end_at"])
    else:
        out["window_end_at"] = pd.NaT

    out = out.dropna(subset=["window_start_at"]).copy()

    if out.empty:
        return out

    out = schedule_type_from_window_df(out)

    today = get_today_reference()

    out["window_status_now"] = "Ongoing schedule windows"
    out.loc[out["window_end_at"].notna() & (out["window_end_at"] < today), "window_status_now"] = "Completed schedule windows"
    out.loc[out["window_start_at"] > today, "window_status_now"] = "Future schedule windows"

    if "window_start_time" in out.columns:
        start_hour = extract_hour_from_time_value(out["window_start_time"])
    else:
        start_hour = pd.Series(pd.NA, index=out.index, dtype="Int64")

    fallback_hour = out["window_start_at"].dt.hour.astype("Int64")
    out["start_hour"] = start_hour.fillna(fallback_hour).astype("Int64")
    out["start_weekday"] = out["window_start_at"].dt.day_name()

    return out


def build_half_month_burden(detail):
    if detail is None or detail.empty:
        return pd.DataFrame()

    min_start = detail["window_start_at"].min()
    max_end = detail["window_end_at"].max()

    if pd.isna(max_end):
        max_end = detail["window_start_at"].max()

    start = half_month_start(min_start)
    end = half_month_start(max_end)

    periods = []
    cur = start

    while cur <= end:
        nxt = next_half_month_start(cur)
        periods.append({
            "period_start": cur,
            "period_end": nxt - pd.Timedelta(seconds=1),
            "period_label": half_month_label(cur),
        })
        cur = nxt

    rows = []

    for period in periods:
        p_start = period["period_start"]
        p_end = period["period_end"]

        for schedule_type in ["Normal start/end window", "Recurring schedule"]:
            subset = detail[detail["schedule_type_clean"] == schedule_type].copy()

            if subset.empty:
                count = 0
            else:
                overlap_mask = (
                    (subset["window_start_at"] <= p_end)
                    & (
                        subset["window_end_at"].fillna(subset["window_start_at"]) >= p_start
                    )
                )
                count = int(overlap_mask.sum())

            rows.append({
                "period_start": p_start,
                "period_label": period["period_label"],
                "schedule_type_clean": schedule_type,
                "active_windows": count,
            })

    return pd.DataFrame(rows)


def build_weekday_schedule_df(detail):
    if detail is None or detail.empty:
        return pd.DataFrame()

    weekday_cols = {
        "Monday": "applies_monday",
        "Tuesday": "applies_tuesday",
        "Wednesday": "applies_wednesday",
        "Thursday": "applies_thursday",
        "Friday": "applies_friday",
        "Saturday": "applies_saturday",
        "Sunday": "applies_sunday",
    }

    rows = []
    has_weekday_flags = any(col in detail.columns for col in weekday_cols.values())

    for schedule_type in ["Normal start/end window", "Recurring schedule"]:
        subset = detail[detail["schedule_type_clean"] == schedule_type].copy()

        if subset.empty:
            for day in weekday_cols.keys():
                rows.append({
                    "weekday": day,
                    "schedule_type_clean": schedule_type,
                    "windows": 0,
                })
            continue

        if has_weekday_flags:
            for day, col in weekday_cols.items():
                if col in subset.columns:
                    count = int(subset[col].astype(str).str.lower().isin(["true", "1", "yes", "y"]).sum())
                else:
                    count = 0

                rows.append({
                    "weekday": day,
                    "schedule_type_clean": schedule_type,
                    "windows": count,
                })
        else:
            counts = subset["start_weekday"].value_counts().to_dict()

            for day in weekday_cols.keys():
                rows.append({
                    "weekday": day,
                    "schedule_type_clean": schedule_type,
                    "windows": int(counts.get(day, 0)),
                })

    return pd.DataFrame(rows)


def render_schedule_intelligence_v2(window_df, time_status, label):
    detail = prepare_schedule_windows_v2(window_df, time_status)

    st.markdown(f"### {label} schedule intelligence")

    if detail.empty:
        st.info(f"No {label.lower()} schedule detail available for this scope and window status.")
        return

    today = get_today_reference()

    completed_count = int((detail["window_status_now"] == "Completed schedule windows").sum())
    ongoing_count = int((detail["window_status_now"] == "Ongoing schedule windows").sum())
    planned_count = int((detail["window_status_now"] == "Future schedule windows").sum())

    s1, s2, s3 = st.columns(3)

    with s1:
        st.markdown(
            priority_card(
                "Completed schedule windows",
                priority_int(completed_count),
                "Schedule windows whose end date is before today. This is not the same as event-object count.",
            ),
            unsafe_allow_html=True,
        )

    with s2:
        st.markdown(
            priority_card(
                "Ongoing schedule windows",
                priority_int(ongoing_count),
                "Schedule windows that have started and have not passed their end date.",
            ),
            unsafe_allow_html=True,
        )

    with s3:
        st.markdown(
            priority_card(
                "Future schedule windows",
                priority_int(planned_count),
                "Schedule windows whose start date is after today. One event can have multiple windows.",
            ),
            unsafe_allow_html=True,
        )

    st.markdown(
        """
        <div class="clean-insight-card">
            <b>Important:</b>
            the three cards above count <b>schedule windows</b>, not event objects.
            One roadwork or closure object can contain multiple date/time windows, especially when recurring schedules are present.
            That is why these counts do not match the latest roadwork or closure object KPIs at the top.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="clean-insight-card">
            <b>Schedule type meaning:</b>
            <b>Normal start/end window</b> means a fixed disruption period with a specific start and end date/time.
            <b>Recurring schedule</b> means the disruption repeats on specific days or time patterns, for example weekday nights.
            Recurring schedules matter more for planning because the same disruption pattern can affect multiple dispatch days.
        </div>
        """,
        unsafe_allow_html=True,
    )

    t1, t2, t3, t4 = st.tabs([
        "Half-month timeline",
        "Hour-of-day pattern",
        "Weekday pattern",
        "Repeated / changed end date",
    ])

    with t1:
        trend_df = build_half_month_burden(detail)

        fig_trend = px.line(
            trend_df,
            x="period_start",
            y="active_windows",
            color="schedule_type_clean",
            markers=True,
            title=f"{label}: active schedule burden by half-month period",
            labels={
                "period_start": "Planning period",
                "active_windows": "Windows active in period",
                "schedule_type_clean": "Schedule type",
            },
        )

        fig_trend.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Schedule type",
        )

        st.plotly_chart(fig_trend, use_container_width=True)

        st.markdown(
            """
            <div class="clean-insight-card">
                <b>How to read this:</b>
                the line shows how many schedule windows are active in each half-month period.
                The line shows schedule pressure across half-month periods. Use the three cards above to separate completed, ongoing and future schedule windows.
            </div>
            """,
            unsafe_allow_html=True,
        )

    with t2:
        hour_df = (
            detail
            .dropna(subset=["start_hour"])
            .groupby(["start_hour"], as_index=False)
            .size()
            .rename(columns={"size": "windows"})
            .sort_values("start_hour")
        )

        hour_df["event_type"] = label

        fig_hour = px.bar(
            hour_df,
            x="start_hour",
            y="windows",
            color="event_type",
            title=f"{label}: schedule-window start pattern by hour of day",
            labels={
                "start_hour": "Hour of day",
                "windows": "Number of schedule windows",
                "event_type": "Event type",
            },
        )

        fig_hour.update_xaxes(dtick=1)
        fig_hour.update_layout(
            height=400,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event type",
        )

        st.plotly_chart(fig_hour, use_container_width=True)

        st.markdown(
            """
            <div class="clean-insight-card">
                <b>How to read this:</b>
                this shows the hour of day when schedule windows usually start.
                It combines normal and recurring windows because the planning question here is simple:
                at what time of day does disruption pressure usually begin?
            </div>
            """,
            unsafe_allow_html=True,
        )

    with t3:
        weekday_df = build_weekday_schedule_df(detail)

        fig_weekday = px.bar(
            weekday_df,
            x="weekday",
            y="windows",
            color="schedule_type_clean",
            barmode="group",
            title=f"{label}: weekday pressure pattern",
            labels={
                "weekday": "Weekday",
                "windows": "Number of applicable windows",
                "schedule_type_clean": "Schedule type",
            },
        )

        fig_weekday.update_layout(
            height=400,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Schedule type",
        )

        st.plotly_chart(fig_weekday, use_container_width=True)

        st.markdown(
            """
            <div class="clean-insight-card">
                <b>Why this matters:</b>
                weekday patterns show whether disruption pressure is concentrated on working days,
                weekends, or recurring weekday schedules. This is useful for dispatch planning and buffer timing.
            </div>
            """,
            unsafe_allow_html=True,
        )

    with t4:
        if label.lower().startswith("roadwork"):
            persistence = roadwork_persistence_df.copy() if "roadwork_persistence_df" in globals() else pd.DataFrame()
        else:
            persistence = closure_persistence_df.copy() if "closure_persistence_df" in globals() else pd.DataFrame()

        if persistence.empty:
            st.info(f"No repeated {label.lower()} events found from the persistence aggregate.")
        else:
            if "road_id" in detail.columns and "road_id" in persistence.columns:
                roads_in_scope = detail["road_id"].dropna().astype(str).unique().tolist()
                persistence = persistence[persistence["road_id"].astype(str).isin(roads_in_scope)].copy()

            if persistence.empty:
                st.info(f"No repeated {label.lower()} events found for this selected scope.")
            else:
                road_persist = (
                    persistence
                    .groupby(["road_id", "repeated_event_signal"], as_index=False)
                    .agg(
                        snapshot_appearances=("snapshot_appearances", "sum"),
                        repeated_events=("identifier", "count"),
                        max_visibility_days=("visibility_days", "max"),
                    )
                    .sort_values("snapshot_appearances", ascending=False)
                    .head(15)
                )

                fig_persist = px.bar(
                    road_persist,
                    x="snapshot_appearances",
                    y="road_id",
                    color="repeated_event_signal",
                    orientation="h",
                    hover_data=["repeated_events", "max_visibility_days"],
                    title=f"{label}: repeated events and possible delay signals",
                    labels={
                        "snapshot_appearances": "Snapshot appearances",
                        "road_id": "Road",
                        "repeated_event_signal": "Repeated-event signal",
                    },
                )

                fig_persist.update_layout(
                    height=430,
                    yaxis={"categoryorder": "total ascending"},
                    margin=dict(l=20, r=20, t=60, b=20),
                    legend_title_text="Repeated-event signal",
                )

                st.plotly_chart(fig_persist, use_container_width=True)

                delayed = persistence[
                    persistence["repeated_event_signal"].astype(str).str.contains("delayed|extended", case=False, na=False)
                ].copy()

                if not delayed.empty:
                    table_cols = [
                        "road_id",
                        "identifier",
                        "event_title",
                        "snapshot_appearances",
                        "visibility_days",
                        "end_date_versions",
                        "earliest_recorded_end",
                        "latest_recorded_end",
                    ]
                    table_cols = [c for c in table_cols if c in delayed.columns]

                    st.dataframe(
                        delayed.sort_values(
                            ["end_date_versions", "snapshot_appearances"],
                            ascending=False,
                        )[table_cols].head(20),
                        use_container_width=True,
                        hide_index=True,
                    )

                st.markdown(
                    """
                    <div class="clean-insight-card">
                        <b>How to read repeated warnings:</b>
                        repeated events are events that appeared across multiple snapshots.
                        If the same event appears with more than one recorded end date, it is flagged as a possible delayed or extended event.
                        This is not a prediction; it is a historical consistency signal from the collected snapshots.
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


def render_warning_persistence_by_category(scope_warning_persistence):
    if scope_warning_persistence is None or scope_warning_persistence.empty:
        st.info("No repeated warning appearances found for this scope.")
        return

    df = scope_warning_persistence.copy()

    required = {"road_id", "warning_category", "snapshot_appearances"}
    if not required.issubset(df.columns):
        st.info("Repeated warning data is available, but category fields are missing.")
        return

    top_roads = (
        df.groupby("road_id", as_index=False)["snapshot_appearances"]
        .sum()
        .sort_values("snapshot_appearances", ascending=False)
        .head(10)["road_id"]
        .astype(str)
        .tolist()
    )

    chart_df = df[df["road_id"].astype(str).isin(top_roads)].copy()

    chart_grouped = (
        chart_df
        .groupby(["road_id", "warning_category"], as_index=False)
        .agg(
            snapshot_appearances=("snapshot_appearances", "sum"),
            persistent_warning_records=("warning_identifier", "count"),
            max_visibility_days=("visibility_days", "max"),
        )
    )

    fig = px.bar(
        chart_grouped,
        x="snapshot_appearances",
        y="road_id",
        color="warning_category",
        orientation="h",
        hover_data=["persistent_warning_records", "max_visibility_days"],
        title="Repeated warning appearances by road and warning type",
        labels={
            "snapshot_appearances": "Snapshot appearances",
            "road_id": "Road",
            "warning_category": "Warning type",
        },
    )

    fig.update_layout(
        height=430,
        yaxis={"categoryorder": "total ascending"},
        margin=dict(l=20, r=20, t=60, b=20),
        legend_title_text="Warning type",
    )

    st.plotly_chart(fig, use_container_width=True)

    if "visibility_days" in df.columns:
        long_df = (
            df.sort_values(["visibility_days", "snapshot_appearances"], ascending=False)
            .head(12)
            .copy()
        )

        table_cols = [
            "road_id",
            "warning_category",
            "warning_identifier",
            "snapshot_appearances",
            "visibility_days",
            "first_seen",
            "last_seen",
        ]
        table_cols = [c for c in table_cols if c in long_df.columns]

        st.dataframe(long_df[table_cols], use_container_width=True, hide_index=True)

    st.markdown(
        """
        <div class="clean-insight-card">
            <b>How to read this:</b>
            the colour shows the warning type. A higher snapshot count means the same warning appeared repeatedly across collected snapshots.
            Longer persistence days means the warning stayed visible for a longer time window.
        </div>
        """,
        unsafe_allow_html=True,
    )



# ============================================================
# FINAL SCHEDULE LEGEND OVERRIDE
# ============================================================

def assign_event_legend_for_schedule(detail, label):
    out = detail.copy()

    if label.lower().startswith("roadwork"):
        out["event_legend"] = out.apply(classify_roadwork_dashboard_type, axis=1)

        # Fallback: if row text does not expose the icon clearly, use known textual/icon hints.
        text_cols = [
            c for c in [
                "icon",
                "icon_code",
                "display_type",
                "frequency_type",
                "title",
                "subtitle",
                "description",
                "description_text",
            ]
            if c in out.columns
        ]

        if text_cols:
            combined = out[text_cols].astype(str).agg(" ".join, axis=1).str.lower()
            out.loc[
                combined.str.contains("warnkegel|cone|short", case=False, na=False),
                "event_legend",
            ] = "Short-term roadworks"
            out.loc[
                combined.str.contains("123", case=False, na=False),
                "event_legend",
            ] = "Long-term roadworks"

        return out

    if label.lower().startswith("closure"):
        out["event_legend"] = out.apply(classify_closure_dashboard_group, axis=1)
        return out

    out["event_legend"] = label
    return out


def build_half_month_burden_by_event(detail):
    if detail is None or detail.empty:
        return pd.DataFrame()

    min_start = detail["window_start_at"].min()
    max_end = detail["window_end_at"].max()

    if pd.isna(max_end):
        max_end = detail["window_start_at"].max()

    start = half_month_start(min_start)
    end = half_month_start(max_end)

    periods = []
    cur = start

    while cur <= end:
        nxt = next_half_month_start(cur)
        periods.append({
            "period_start": cur,
            "period_end": nxt - pd.Timedelta(seconds=1),
            "period_label": half_month_label(cur),
        })
        cur = nxt

    rows = []
    event_groups = detail["event_legend"].dropna().astype(str).unique().tolist()

    for period in periods:
        p_start = period["period_start"]
        p_end = period["period_end"]

        for event_group in event_groups:
            subset = detail[detail["event_legend"].astype(str) == event_group].copy()

            overlap_mask = (
                (subset["window_start_at"] <= p_end)
                & (
                    subset["window_end_at"].fillna(subset["window_start_at"]) >= p_start
                )
            )

            rows.append({
                "period_start": p_start,
                "period_label": period["period_label"],
                "event_legend": event_group,
                "active_windows": int(overlap_mask.sum()),
            })

    return pd.DataFrame(rows)


def build_weekday_by_event(detail):
    if detail is None or detail.empty:
        return pd.DataFrame()

    weekday_cols = {
        "Monday": "applies_monday",
        "Tuesday": "applies_tuesday",
        "Wednesday": "applies_wednesday",
        "Thursday": "applies_thursday",
        "Friday": "applies_friday",
        "Saturday": "applies_saturday",
        "Sunday": "applies_sunday",
    }

    rows = []
    has_weekday_flags = any(col in detail.columns for col in weekday_cols.values())
    event_groups = detail["event_legend"].dropna().astype(str).unique().tolist()

    for event_group in event_groups:
        subset = detail[detail["event_legend"].astype(str) == event_group].copy()

        if has_weekday_flags:
            for day, col in weekday_cols.items():
                if col in subset.columns:
                    count = int(
                        subset[col]
                        .astype(str)
                        .str.lower()
                        .isin(["true", "1", "yes", "y"])
                        .sum()
                    )
                else:
                    count = 0

                rows.append({
                    "weekday": day,
                    "event_legend": event_group,
                    "windows": count,
                })
        else:
            counts = subset["start_weekday"].value_counts().to_dict()

            for day in weekday_cols.keys():
                rows.append({
                    "weekday": day,
                    "event_legend": event_group,
                    "windows": int(counts.get(day, 0)),
                })

    return pd.DataFrame(rows)


def render_schedule_intelligence_v2(window_df, time_status, label):
    detail = prepare_schedule_windows_v2(window_df, time_status)

    st.markdown(f"### {label} schedule intelligence")

    if detail.empty:
        st.info(f"No {label.lower()} schedule detail available for this scope and window status.")
        return

    detail = assign_event_legend_for_schedule(detail, label)

    completed_count = int((detail["window_status_now"] == "Completed schedule windows").sum())
    ongoing_count = int((detail["window_status_now"] == "Ongoing schedule windows").sum())
    planned_count = int((detail["window_status_now"] == "Future schedule windows").sum())

    if completed_count == 0 and ongoing_count == 0 and planned_count == 0:
        completed_count = int((detail["window_end_at"].notna()) & (detail["window_end_at"] < get_today_reference())).sum()
        ongoing_count = int(((detail["window_start_at"] <= get_today_reference()) & ((detail["window_end_at"].isna()) | (detail["window_end_at"] >= get_today_reference()))).sum())
        planned_count = int((detail["window_start_at"] > get_today_reference()).sum())

    s1, s2, s3 = st.columns(3)

    with s1:
        st.markdown(
            priority_card(
                "Completed schedule windows",
                priority_int(completed_count),
                "Schedule windows whose end date is before today. This is not the same as event-object count.",
            ),
            unsafe_allow_html=True,
        )

    with s2:
        st.markdown(
            priority_card(
                "Ongoing schedule windows",
                priority_int(ongoing_count),
                "Schedule windows that have started and have not passed their end date.",
            ),
            unsafe_allow_html=True,
        )

    with s3:
        st.markdown(
            priority_card(
                "Future schedule windows",
                priority_int(planned_count),
                "Schedule windows whose start date is after today. One event can have multiple windows.",
            ),
            unsafe_allow_html=True,
        )

    st.markdown(
        """
        <div class="clean-insight-card">
            <b>Important:</b>
            the three cards above count <b>schedule windows</b>, not event objects.
            One roadwork or closure object can contain multiple date/time windows, especially when recurring schedules are present.
            That is why these counts do not match the latest roadwork or closure object KPIs at the top.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="clean-insight-card">
            <b>Schedule type meaning:</b>
            <b>Normal start/end window</b> means a fixed disruption period with a specific start and end date/time.
            <b>Recurring schedule</b> means the disruption repeats on specific days or time patterns, for example weekday nights.
            The charts below use operational event groups as legends, so the audience sees what kind of roadwork or closure is creating the pressure.
        </div>
        """,
        unsafe_allow_html=True,
    )

    t1, t2, t3, t4 = st.tabs([
        "Half-month timeline",
        "Hour-of-day pattern",
        "Weekday pattern",
        "Repeated / changed end date",
    ])

    with t1:
        trend_df = build_half_month_burden_by_event(detail)

        if trend_df.empty:
            st.info("No half-month trend available.")
        else:
            fig_trend = px.line(
                trend_df,
                x="period_start",
                y="active_windows",
                color="event_legend",
                markers=True,
                title=f"{label}: active schedule pressure by half-month period",
                labels={
                    "period_start": "Planning period",
                    "active_windows": "Windows active in period",
                    "event_legend": "Event group",
                },
            )

            fig_trend.update_layout(
                height=430,
                margin=dict(l=20, r=20, t=60, b=20),
                legend_title_text="Event group",
            )

            st.plotly_chart(fig_trend, use_container_width=True)

            st.markdown(
                """
                <div class="clean-insight-card">
                    <b>How to read this:</b>
                    this line chart shows how many schedule windows are active in each half-month period.
                    Use the road scope filter to focus on one Autobahn road. The legend shows the operational event group creating the pressure.
                </div>
                """,
                unsafe_allow_html=True,
            )

    with t2:
        hour_df = (
            detail
            .dropna(subset=["start_hour"])
            .groupby(["start_hour", "event_legend"], as_index=False)
            .size()
            .rename(columns={"size": "windows"})
            .sort_values("start_hour")
        )

        fig_hour = px.bar(
            hour_df,
            x="start_hour",
            y="windows",
            color="event_legend",
            barmode="group",
            title=f"{label}: schedule-window start pattern by hour of day",
            labels={
                "start_hour": "Hour of day",
                "windows": "Number of schedule windows",
                "event_legend": "Event group",
            },
        )

        fig_hour.update_xaxes(dtick=1)
        fig_hour.update_layout(
            height=400,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_hour, use_container_width=True)

        st.markdown(
            """
            <div class="clean-insight-card">
                <b>How to read this:</b>
                this shows what hour of the day schedule windows usually start.
                For roadworks, the legend separates long-term and short-term roadworks.
                For closures, the legend separates main highway, interchange and ramp/access closures.
            </div>
            """,
            unsafe_allow_html=True,
        )

    with t3:
        weekday_df = build_weekday_by_event(detail)

        fig_weekday = px.bar(
            weekday_df,
            x="weekday",
            y="windows",
            color="event_legend",
            barmode="group",
            title=f"{label}: weekday schedule pressure pattern",
            labels={
                "weekday": "Weekday",
                "windows": "Number of applicable schedule windows",
                "event_legend": "Event group",
            },
        )

        fig_weekday.update_layout(
            height=400,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_weekday, use_container_width=True)

        st.markdown(
            """
            <div class="clean-insight-card">
                <b>How to read this:</b>
                this shows which weekdays carry more scheduled disruption pressure.
                It is useful for freight planning because weekday concentration can affect driver planning,
                night movement, delivery buffers and dispatch timing.
            </div>
            """,
            unsafe_allow_html=True,
        )

    with t4:
        if label.lower().startswith("roadwork"):
            persistence = roadwork_persistence_df.copy() if "roadwork_persistence_df" in globals() else pd.DataFrame()
        else:
            persistence = closure_persistence_df.copy() if "closure_persistence_df" in globals() else pd.DataFrame()

        if persistence.empty:
            st.info(f"No repeated {label.lower()} events found from the persistence aggregate.")
        else:
            if "road_id" in detail.columns and "road_id" in persistence.columns:
                roads_in_scope = detail["road_id"].dropna().astype(str).unique().tolist()
                persistence = persistence[persistence["road_id"].astype(str).isin(roads_in_scope)].copy()

            if persistence.empty:
                st.info(f"No repeated {label.lower()} events found for this selected scope.")
            else:
                signal_col = "repeated_event_signal" if "repeated_event_signal" in persistence.columns else "persistence_signal" if "persistence_signal" in persistence.columns else None
                days_col = "visibility_days" if "visibility_days" in persistence.columns else "persistence_days" if "persistence_days" in persistence.columns else None

                if not signal_col:
                    persistence["repeated_event_signal"] = "Repeated across snapshots"
                    signal_col = "repeated_event_signal"

                agg_dict = {
                    "snapshot_appearances": ("snapshot_appearances", "sum"),
                    "repeated_events": ("identifier", "count"),
                }

                if days_col:
                    agg_dict["max_visibility_days"] = (days_col, "max")

                road_persist = (
                    persistence
                    .groupby(["road_id", signal_col], as_index=False)
                    .agg(**agg_dict)
                    .sort_values("snapshot_appearances", ascending=False)
                    .head(15)
                )

                fig_persist = px.bar(
                    road_persist,
                    x="snapshot_appearances",
                    y="road_id",
                    color=signal_col,
                    orientation="h",
                    hover_data=[c for c in ["repeated_events", "max_visibility_days"] if c in road_persist.columns],
                    title=f"{label}: repeated events and changed end-date signals",
                    labels={
                        "snapshot_appearances": "Snapshot appearances",
                        "road_id": "Road",
                        signal_col: "Repeated-event signal",
                    },
                )

                fig_persist.update_layout(
                    height=430,
                    yaxis={"categoryorder": "total ascending"},
                    margin=dict(l=20, r=20, t=60, b=20),
                    legend_title_text="Repeated-event signal",
                )

                st.plotly_chart(fig_persist, use_container_width=True)

                st.markdown(
                    """
                    <div class="clean-insight-card">
                        <b>How to read this:</b>
                        repeated events appeared across multiple collected snapshots.
                        If the same event appears with more than one recorded end date, it can indicate a changed or extended disruption window.
                        This is not a prediction; it is a signal from the collected historical snapshots.
                    </div>
                    """,
                    unsafe_allow_html=True,
                )



# ============================================================
# FINAL PAGE 1 SCHEDULE PATTERN OVERRIDE
# ============================================================

WEEKDAY_ORDER_FINAL = [
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
]

DAY_TOKEN_MAP_FINAL = {
    "mon": "Monday", "monday": "Monday",
    "tue": "Tuesday", "tues": "Tuesday", "tuesday": "Tuesday",
    "wed": "Wednesday", "wednesday": "Wednesday",
    "thu": "Thursday", "thur": "Thursday", "thurs": "Thursday", "thursday": "Thursday",
    "fri": "Friday", "friday": "Friday",
    "sat": "Saturday", "saturday": "Saturday",
    "sun": "Sunday", "sunday": "Sunday",
}


def final_existing_col(df, candidates):
    if df is None or df.empty:
        return None
    for col in candidates:
        if col in df.columns:
            return col
    return None


def final_datetime_from_candidates(df, candidates):
    col = final_existing_col(df, candidates)
    if not col:
        return pd.Series(pd.NaT, index=df.index)
    return parse_datetime_series(df[col])


def final_safe_text(value):
    if value is None:
        return ""
    if isinstance(value, pd.Series):
        value = value.iloc[0] if not value.empty else ""
    try:
        missing = pd.isna(value)
        if isinstance(missing, bool) and missing:
            return ""
    except Exception:
        pass
    return str(value)


def final_row_text(row):
    parts = []
    for col in row.index:
        val = final_safe_text(row.get(col))
        if val:
            parts.append(val.lower())
    return " ".join(parts)


def final_classify_roadwork(row, force_parent=False):
    text_value = final_row_text(row)

    if "warnkegel" in text_value or "cone" in text_value or "short" in text_value or "short_term" in text_value:
        return "Short-term roadworks"

    if "123" in text_value:
        return "Long-term roadworks"

    # Parent roadwork rows normally represent the long-term event span.
    if force_parent:
        return "Long-term roadworks"

    # Schedule-window rows without parent icon are usually short operational windows.
    return "Short-term roadworks"


def final_classify_closure(row):
    try:
        return classify_closure_dashboard_group(row)
    except Exception:
        text_value = final_row_text(row)

        if "mainline" in text_value or "both_directions" in text_value or "directional" in text_value:
            return "Main Highway Corridor"
        if "connection" in text_value or "interchange" in text_value or "motorway" in text_value:
            return "Interchange Connections"
        if "ramp" in text_value or "entry" in text_value or "exit" in text_value or "access" in text_value:
            return "Local Town Ramps"

        return "Other / Unclassified"


def final_prepare_roadwork_schedule(window_df):
    rows = []

    if window_df is not None and not window_df.empty:
        win = window_df.copy()
        win["window_start_dt"] = final_datetime_from_candidates(
            win,
            ["window_start_at", "start_at", "start_time", "start_date", "window_start_dt"],
        )
        win["window_end_dt"] = final_datetime_from_candidates(
            win,
            ["window_end_at", "end_at", "end_time", "end_date", "window_end_dt"],
        )
        win = win[win["window_start_dt"].notna()].copy()
        if not win.empty:
            win["window_end_dt"] = win["window_end_dt"].fillna(win["window_start_dt"])
            win["event_group"] = win.apply(lambda r: final_classify_roadwork(r, force_parent=False), axis=1)
            rows.append(win[["window_start_dt", "window_end_dt", "event_group"]].copy())

    parent = globals().get("scope_roadworks", pd.DataFrame())
    if parent is not None and not parent.empty:
        par = parent.copy()
        par["window_start_dt"] = final_datetime_from_candidates(
            par,
            [
                "event_start_at", "description_begin_at", "api_start_at",
                "phase_start_at", "start_at", "start_timestamp", "start_date"
            ],
        )
        par["window_end_dt"] = final_datetime_from_candidates(
            par,
            [
                "event_end_at", "description_end_at", "overall_measure_end_date",
                "overall_project_end_date", "phase_end_at", "end_at", "end_timestamp", "end_date"
            ],
        )
        par = par[par["window_start_dt"].notna()].copy()
        if not par.empty:
            par["window_end_dt"] = par["window_end_dt"].fillna(par["window_start_dt"])
            par["event_group"] = par.apply(lambda r: final_classify_roadwork(r, force_parent=True), axis=1)
            rows.append(par[["window_start_dt", "window_end_dt", "event_group"]].copy())

    if not rows:
        return pd.DataFrame(columns=["window_start_dt", "window_end_dt", "event_group"])

    out = pd.concat(rows, ignore_index=True)
    out = out[out["window_start_dt"].notna()].copy()
    out["window_end_dt"] = out["window_end_dt"].fillna(out["window_start_dt"])
    out = out[out["window_end_dt"] >= out["window_start_dt"]].copy()

    return out


def final_prepare_closure_schedule(window_df):
    rows = []

    if window_df is not None and not window_df.empty:
        win = window_df.copy()
        win["window_start_dt"] = final_datetime_from_candidates(
            win,
            ["window_start_at", "start_at", "start_time", "start_date", "window_start_dt"],
        )
        win["window_end_dt"] = final_datetime_from_candidates(
            win,
            ["window_end_at", "end_at", "end_time", "end_date", "window_end_dt"],
        )
        win = win[win["window_start_dt"].notna()].copy()
        if not win.empty:
            win["window_end_dt"] = win["window_end_dt"].fillna(win["window_start_dt"])
            win["event_group"] = win.apply(final_classify_closure, axis=1)
            rows.append(win[["window_start_dt", "window_end_dt", "event_group"]].copy())

    if not rows:
        return pd.DataFrame(columns=["window_start_dt", "window_end_dt", "event_group"])

    out = pd.concat(rows, ignore_index=True)
    out = out[out["window_start_dt"].notna()].copy()
    out["window_end_dt"] = out["window_end_dt"].fillna(out["window_start_dt"])
    out = out[out["window_end_dt"] >= out["window_start_dt"]].copy()

    return out


def final_build_weekday_rows(detail):
    if detail is None or detail.empty:
        return pd.DataFrame()

    out = detail.copy()
    out["weekday"] = out["window_start_dt"].dt.day_name()

    rows = []

    for _, row in out.iterrows():
        rows.append({
            "weekday": row.get("weekday", "Unknown"),
            "event_group": row.get("event_group", "Unknown"),
        })

    result = pd.DataFrame(rows)

    if result.empty:
        return result

    result["weekday"] = pd.Categorical(
        result["weekday"],
        categories=WEEKDAY_ORDER_FINAL,
        ordered=True,
    )

    return result.sort_values("weekday")


def final_render_schedule_patterns(window_df, label):
    if label.lower().startswith("roadwork"):
        detail = final_prepare_roadwork_schedule(window_df)
    else:
        detail = final_prepare_closure_schedule(window_df)

    st.markdown(f"### {label} schedule intelligence")

    if detail.empty:
        st.info(f"No {label.lower()} schedule windows available for this scope.")
        return

    today = pd.Timestamp.now().normalize()

    completed_count = int((detail["window_end_dt"] < today).sum())
    ongoing_count = int(((detail["window_start_dt"] <= today) & (detail["window_end_dt"] >= today)).sum())
    future_count = int((detail["window_start_dt"] > today).sum())

    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown(
            priority_card(
                "Completed schedule windows",
                priority_int(completed_count),
                "Schedule windows whose end date is before today. This is not the same as event-object count.",
            ),
            unsafe_allow_html=True,
        )

    with c2:
        st.markdown(
            priority_card(
                "Ongoing schedule windows",
                priority_int(ongoing_count),
                "Schedule windows that have started and have not passed their end date.",
            ),
            unsafe_allow_html=True,
        )

    with c3:
        st.markdown(
            priority_card(
                "Future schedule windows",
                priority_int(future_count),
                "Schedule windows whose start date is after today. One event can have multiple windows.",
            ),
            unsafe_allow_html=True,
        )

    st.markdown(
        """
        <div class="clean-insight-card">
            <b>Important:</b>
            the three cards above count <b>schedule windows</b>, not event objects.
            One roadwork or closure object can contain multiple date/time windows, especially when recurring schedules are present.
            That is why these counts do not match the latest roadwork or closure object KPIs at the top.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="clean-insight-card">
            <b>Schedule type meaning:</b>
            a schedule window is one planned time period inside a roadwork or closure record.
            A normal window has a fixed start and end time.
            A recurring window repeats across selected days or time patterns.
            The chart legends below show the operational event group creating the timing pressure.
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_time, tab_hour, tab_weekday = st.tabs([
        "Over-time pattern",
        "Hour-of-day pattern",
        "Weekday pattern",
    ])

    plot_df = detail.copy()
    plot_df["period_month"] = plot_df["window_start_dt"].dt.to_period("M").dt.to_timestamp()
    plot_df["hour_of_day"] = plot_df["window_start_dt"].dt.hour

    with tab_time:
        time_agg = (
            plot_df.groupby(["period_month", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "schedule_windows"})
            .sort_values("period_month")
        )

        fig_time = px.line(
            time_agg,
            x="period_month",
            y="schedule_windows",
            color="event_group",
            markers=True,
            title=f"{label}: schedule pressure over time",
            labels={
                "period_month": "Planning period",
                "schedule_windows": "Schedule windows",
                "event_group": "Event group",
            },
        )

        fig_time.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_time, use_container_width=True)

        st.markdown(
            """
            <div class="clean-insight-card">
                <b>How to read this:</b>
                this line chart shows how many schedule windows begin over time.
                Use the road scope filter to focus on one Autobahn road.
                The legend shows which event group is creating the timing pressure.
            </div>
            """,
            unsafe_allow_html=True,
        )

    with tab_hour:
        hour_agg = (
            plot_df.groupby(["hour_of_day", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "schedule_windows"})
            .sort_values("hour_of_day")
        )

        fig_hour = px.bar(
            hour_agg,
            x="hour_of_day",
            y="schedule_windows",
            color="event_group",
            barmode="group",
            title=f"{label}: schedule-window start pattern by hour of day",
            labels={
                "hour_of_day": "Hour of day",
                "schedule_windows": "Number of schedule windows",
                "event_group": "Event group",
            },
        )

        fig_hour.update_xaxes(dtick=1)
        fig_hour.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_hour, use_container_width=True)

        st.markdown(
            """
            <div class="clean-insight-card">
                <b>How to read this:</b>
                this shows when schedule windows usually start during the day.
                For roadworks, the legend separates long-term and short-term roadworks.
                For closures, the legend separates main highway, interchange and ramp/access closures.
            </div>
            """,
            unsafe_allow_html=True,
        )

    with tab_weekday:
        weekday_df = final_build_weekday_rows(plot_df)

        weekday_agg = (
            weekday_df.groupby(["weekday", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "schedule_windows"})
        )

        fig_weekday = px.bar(
            weekday_agg,
            x="weekday",
            y="schedule_windows",
            color="event_group",
            barmode="group",
            title=f"{label}: schedule pressure by weekday",
            labels={
                "weekday": "Weekday",
                "schedule_windows": "Number of schedule windows",
                "event_group": "Event group",
            },
        )

        fig_weekday.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_weekday, use_container_width=True)

        st.markdown(
            """
            <div class="clean-insight-card">
                <b>How to read this:</b>
                this shows which weekdays carry more scheduled disruption pressure.
                This helps freight planners understand whether timing pressure is concentrated on working days, weekends or recurring weekday patterns.
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_window_pattern_deep_dive(window_df, time_status, label):
    final_render_schedule_patterns(window_df, label)


# ============================================================
# FINAL SCHEDULE RADIO SELECTOR OVERRIDE
# ============================================================

def final_render_schedule_patterns(window_df, label):
    if label.lower().startswith("roadwork"):
        detail = final_prepare_roadwork_schedule(window_df)
    else:
        detail = final_prepare_closure_schedule(window_df)

    st.markdown(f"### {label} schedule intelligence")

    if detail.empty:
        st.info(f"No {label.lower()} schedule windows available for this scope.")
        return

    today = pd.Timestamp.now().normalize()

    completed_count = int((detail["window_end_dt"] < today).sum())
    ongoing_count = int(((detail["window_start_dt"] <= today) & (detail["window_end_dt"] >= today)).sum())
    future_count = int((detail["window_start_dt"] > today).sum())

    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown(
            priority_card(
                "Completed schedule windows",
                priority_int(completed_count),
                "Schedule windows whose end date is before today. This is not the same as event-object count.",
            ),
            unsafe_allow_html=True,
        )

    with c2:
        st.markdown(
            priority_card(
                "Ongoing schedule windows",
                priority_int(ongoing_count),
                "Schedule windows that have started and have not passed their end date.",
            ),
            unsafe_allow_html=True,
        )

    with c3:
        st.markdown(
            priority_card(
                "Future schedule windows",
                priority_int(future_count),
                "Schedule windows whose start date is after today. One event can have multiple windows.",
            ),
            unsafe_allow_html=True,
        )

    st.markdown(
        """
        <div class="clean-insight-card">
            <b>Important:</b>
            the three cards above count <b>schedule windows</b>, not event objects.
            One roadwork or closure object can contain multiple date/time windows, especially when recurring schedules are present.
            That is why these counts do not match the latest roadwork or closure object KPIs at the top.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="clean-insight-card">
            <b>Schedule type meaning:</b>
            a schedule window is one planned time period inside a roadwork or closure record.
            A normal window has a fixed start and end time.
            A recurring window repeats across selected days or time patterns.
            The chart legends below show the operational event group creating the timing pressure.
        </div>
        """,
        unsafe_allow_html=True,
    )

    view_choice = st.radio(
        "Schedule view",
        ["Over-time pattern", "Hour-of-day pattern", "Weekday pattern"],
        horizontal=True,
        key=f"{label.lower().replace(' ', '_')}_schedule_view_radio",
    )

    plot_df = detail.copy()
    plot_df["period_month"] = plot_df["window_start_dt"].dt.to_period("M").dt.to_timestamp()
    plot_df["hour_of_day"] = plot_df["window_start_dt"].dt.hour

    if view_choice == "Over-time pattern":
        time_agg = (
            plot_df.groupby(["period_month", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "schedule_windows"})
            .sort_values("period_month")
        )

        fig_time = px.line(
            time_agg,
            x="period_month",
            y="schedule_windows",
            color="event_group",
            markers=True,
            title=f"{label}: schedule pressure over time",
            labels={
                "period_month": "Planning period",
                "schedule_windows": "Schedule windows",
                "event_group": "Event group",
            },
        )

        fig_time.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_time, use_container_width=True)

        st.markdown(
            """
            <div class="clean-insight-card">
                <b>How to read this:</b>
                this line chart shows how many schedule windows begin over time.
                Use the road scope filter to focus on one Autobahn road.
                The legend shows which event group is creating the timing pressure.
            </div>
            """,
            unsafe_allow_html=True,
        )

    elif view_choice == "Hour-of-day pattern":
        hour_agg = (
            plot_df.groupby(["hour_of_day", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "schedule_windows"})
            .sort_values("hour_of_day")
        )

        fig_hour = px.bar(
            hour_agg,
            x="hour_of_day",
            y="schedule_windows",
            color="event_group",
            barmode="group",
            title=f"{label}: schedule-window start pattern by hour of day",
            labels={
                "hour_of_day": "Hour of day",
                "schedule_windows": "Number of schedule windows",
                "event_group": "Event group",
            },
        )

        fig_hour.update_xaxes(dtick=1)
        fig_hour.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_hour, use_container_width=True)

        st.markdown(
            """
            <div class="clean-insight-card">
                <b>How to read this:</b>
                this shows when schedule windows usually start during the day.
                For roadworks, the legend separates long-term and short-term roadworks.
                For closures, the legend separates main highway, interchange and ramp/access closures.
            </div>
            """,
            unsafe_allow_html=True,
        )

    else:
        weekday_df = final_build_weekday_rows(plot_df)

        if weekday_df.empty:
            st.info("No weekday pattern available for this selected scope.")
            return

        weekday_agg = (
            weekday_df.groupby(["weekday", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "schedule_windows"})
        )

        fig_weekday = px.bar(
            weekday_agg,
            x="weekday",
            y="schedule_windows",
            color="event_group",
            barmode="group",
            title=f"{label}: schedule pressure by weekday",
            labels={
                "weekday": "Weekday",
                "schedule_windows": "Number of schedule windows",
                "event_group": "Event group",
            },
        )

        fig_weekday.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_weekday, use_container_width=True)

        st.markdown(
            """
            <div class="clean-insight-card">
                <b>How to read this:</b>
                this shows which weekdays carry more scheduled disruption pressure.
                This helps freight planners understand whether timing pressure is concentrated on working days, weekends or recurring weekday patterns.
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_window_pattern_deep_dive(window_df, time_status, label):
    final_render_schedule_patterns(window_df, label)


# ============================================================
# FINAL EVENT LIFECYCLE TIMELINE OVERRIDE
# ============================================================

def final_render_schedule_patterns(window_df, label):
    if label.lower().startswith("roadwork"):
        detail = final_prepare_roadwork_schedule(window_df)
    else:
        detail = final_prepare_closure_schedule(window_df)

    st.markdown(f"### {label} timeline intelligence")

    if detail is None or detail.empty:
        st.info(f"No {label.lower()} schedule windows available for this scope.")
        return

    detail = detail.copy()
    detail["window_start_dt"] = pd.to_datetime(detail["window_start_dt"], errors="coerce")
    detail["window_end_dt"] = pd.to_datetime(detail["window_end_dt"], errors="coerce")
    detail = detail[detail["window_start_dt"].notna()].copy()
    detail["window_end_dt"] = detail["window_end_dt"].fillna(detail["window_start_dt"])

    if detail.empty:
        st.info(f"No valid {label.lower()} timeline records available for this scope.")
        return

    today = pd.Timestamp.now().normalize()

    def lifecycle_status(row):
        start = row.get("window_start_dt")
        end = row.get("window_end_dt")

        if pd.isna(start):
            return "Unknown timing"

        if pd.notna(end) and end < today:
            return "Ended before today"

        if start <= today and (pd.isna(end) or end >= today):
            return "Started before today and still running"

        if start > today:
            return "Future planned"

        return "Unknown timing"

    detail["lifecycle_status"] = detail.apply(lifecycle_status, axis=1)
    detail["duration_days"] = (
        detail["window_end_dt"] - detail["window_start_dt"]
    ).dt.total_seconds() / 86400
    detail["duration_days"] = detail["duration_days"].clip(lower=0)

    detail["remaining_days"] = (
        detail["window_end_dt"] - today
    ).dt.total_seconds() / 86400

    if "event_group" not in detail.columns:
        detail["event_group"] = label

    ended_count = int((detail["lifecycle_status"] == "Ended before today").sum())
    active_count = int((detail["lifecycle_status"] == "Started before today and still running").sum())
    future_count = int((detail["lifecycle_status"] == "Future planned").sum())
    long_future_count = int(
        (
            (detail["lifecycle_status"] == "Started before today and still running")
            & (detail["remaining_days"] >= 365)
        ).sum()
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric("Ended before today", ended_count)

    with c2:
        st.metric("Started before today & still running", active_count)

    with c3:
        st.metric("Still running 1+ year ahead", long_future_count)

    with c4:
        st.metric("Future planned", future_count)

    st.markdown(
        """
        <div class="clean-insight-card">
            <b>Timeline logic:</b>
            this section is not only counting schedule windows by month.
            It explains the lifecycle of disruption timing: what is already finished,
            what started in the past but is still active, what will continue far into the future,
            and what is planned ahead.
        </div>
        """,
        unsafe_allow_html=True,
    )

    view_choice = st.radio(
        "Timeline view",
        ["Lifecycle insight", "Hour-of-day pattern", "Weekday pattern"],
        horizontal=True,
        key=f"{label.lower().replace(' ', '_')}_timeline_view_radio_v2",
    )

    if view_choice == "Lifecycle insight":
        lifecycle_order = [
            "Ended before today",
            "Started before today and still running",
            "Future planned",
            "Unknown timing",
        ]

        lifecycle_agg = (
            detail
            .groupby(["lifecycle_status", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "timeline_records"})
        )

        fig_lifecycle = px.bar(
            lifecycle_agg,
            x="lifecycle_status",
            y="timeline_records",
            color="event_group",
            barmode="group",
            category_orders={"lifecycle_status": lifecycle_order},
            title=f"{label}: lifecycle status of timeline records",
            labels={
                "lifecycle_status": "Timeline status",
                "timeline_records": "Timeline records",
                "event_group": "Event group",
            },
        )

        fig_lifecycle.update_traces(
            texttemplate="%{y}",
            textposition="outside",
            textfont=dict(size=14, color="#ffffff"),
            cliponaxis=False,
        )

        fig_lifecycle.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=45),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_lifecycle, use_container_width=True)

        long_running = detail[
            (detail["lifecycle_status"] == "Started before today and still running")
            & (detail["duration_days"].notna())
        ].copy()

        long_running = long_running.sort_values("duration_days", ascending=False).head(12)

        if not long_running.empty:
            long_running["timeline_label"] = (
                long_running["event_group"].astype(str)
                + " | started "
                + long_running["window_start_dt"].dt.strftime("%Y-%m-%d")
            )

            long_running["duration_days_display"] = long_running["duration_days"].round(0)

            fig_long = px.bar(
                long_running.sort_values("duration_days_display", ascending=True),
                x="duration_days_display",
                y="timeline_label",
                orientation="h",
                color="event_group",
                title=f"{label}: longest records that started before today and are still running",
                labels={
                    "duration_days_display": "Total timeline length in days",
                    "timeline_label": "",
                    "event_group": "Event group",
                },
            )

            fig_long.update_traces(
                texttemplate="%{x:.0f} days",
                textposition="outside",
                textfont=dict(size=13, color="#ffffff"),
                cliponaxis=False,
            )

            fig_long.update_layout(
                height=520,
                margin=dict(l=20, r=130, t=60, b=35),
                showlegend=False,
            )

            st.plotly_chart(fig_long, use_container_width=True)

            st.markdown(
                """
                <div class="clean-insight-card">
                    <b>Insight use:</b>
                    this highlights disruption records that are not just short temporary events.
                    If an item started before today and continues for months or years, it represents persistent corridor planning pressure.
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.info("No long-running active timeline records found for this selected scope.")

    elif view_choice == "Hour-of-day pattern":
        plot_df = detail.copy()
        plot_df["hour_of_day"] = plot_df["window_start_dt"].dt.hour

        hour_agg = (
            plot_df.groupby(["hour_of_day", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "schedule_windows"})
            .sort_values("hour_of_day")
        )

        fig_hour = px.bar(
            hour_agg,
            x="hour_of_day",
            y="schedule_windows",
            color="event_group",
            barmode="group",
            title=f"{label}: schedule-window start pattern by hour of day",
            labels={
                "hour_of_day": "Hour of day",
                "schedule_windows": "Number of timeline records",
                "event_group": "Event group",
            },
        )

        fig_hour.update_xaxes(dtick=1)
        fig_hour.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_hour, use_container_width=True)

    else:
        plot_df = detail.copy()
        plot_df["weekday"] = plot_df["window_start_dt"].dt.day_name()

        weekday_order = [
            "Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday",
        ]

        weekday_agg = (
            plot_df.groupby(["weekday", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "schedule_windows"})
        )

        fig_weekday = px.bar(
            weekday_agg,
            x="weekday",
            y="schedule_windows",
            color="event_group",
            barmode="group",
            category_orders={"weekday": weekday_order},
            title=f"{label}: timeline pressure by weekday",
            labels={
                "weekday": "Weekday",
                "schedule_windows": "Number of timeline records",
                "event_group": "Event group",
            },
        )

        fig_weekday.update_traces(
            texttemplate="%{y}",
            textposition="outside",
            cliponaxis=False,
        )

        fig_weekday.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_weekday, use_container_width=True)


def render_window_pattern_deep_dive(window_df, time_status, label):
    final_render_schedule_patterns(window_df, label)



# ============================================================
# FINAL EVENT OBJECT LIFECYCLE OVERRIDE V2
# ============================================================

def final_event_object_lifecycle_source(label, window_df):
    today = pd.Timestamp.now().normalize()

    def blank_value(value):
        try:
            if pd.isna(value):
                return True
        except Exception:
            pass
        return str(value).strip() in ["", "nan", "None", "NaT", "<NA>"]

    def text_value(value):
        return "" if blank_value(value) else str(value)

    def choose_dt(df, candidates):
        for col in candidates:
            if col in df.columns:
                return pd.to_datetime(df[col], errors="coerce")
        return pd.Series(pd.NaT, index=df.index)

    def first_value(row, candidates, default="—"):
        for col in candidates:
            if col in row.index and not blank_value(row.get(col)):
                return row.get(col)
        return default

    is_roadwork = label.lower().startswith("roadwork")

    if is_roadwork:
        source = globals().get("scope_roadworks", pd.DataFrame()).copy()
        start_candidates = [
            "event_start_at",
            "description_begin_at",
            "api_start_at",
            "phase_start_at",
            "start_at",
            "start_timestamp",
            "start_date",
        ]
        end_candidates = [
            "event_end_at",
            "description_end_at",
            "overall_measure_end_date",
            "overall_project_end_date",
            "phase_end_at",
            "end_at",
            "end_timestamp",
            "end_date",
        ]

        def group_func(row):
            for col in ["roadwork_dashboard_class", "roadwork_type"]:
                if col in row.index and not blank_value(row.get(col)):
                    value = text_value(row.get(col)).lower()
                    if "short" in value or "warnkegel" in value or "cone" in value:
                        return "Short-term roadworks"
                    if "long" in value or "123" in value:
                        return "Long-term roadworks"

            classifier = globals().get("classify_roadwork_dashboard_type")
            if classifier:
                try:
                    return classifier(row)
                except Exception:
                    pass

            row_text = " ".join([text_value(row.get(c)).lower() for c in row.index])
            if "warnkegel" in row_text or "cone" in row_text or "short" in row_text:
                return "Short-term roadworks"
            return "Long-term roadworks"

    else:
        source = globals().get("scope_closures", pd.DataFrame()).copy()
        start_candidates = [
            "event_start_at",
            "api_start_at",
            "description_begin_at",
            "window_start_at",
            "start_at",
            "start_timestamp",
            "start_date",
        ]
        end_candidates = [
            "event_end_at",
            "api_end_at",
            "description_end_at",
            "window_end_at",
            "end_at",
            "end_timestamp",
            "end_date",
        ]

        def group_func(row):
            classifier = globals().get("classify_closure_dashboard_group")
            if classifier:
                try:
                    return classifier(row)
                except Exception:
                    pass

            final_classifier = globals().get("final_classify_closure")
            if final_classifier:
                try:
                    return final_classifier(row)
                except Exception:
                    pass

            row_text = " ".join([text_value(row.get(c)).lower() for c in row.index])
            if "mainline" in row_text or "both_directions" in row_text or "directional" in row_text:
                return "Main Highway Corridor"
            if "connection" in row_text or "interchange" in row_text or "motorway" in row_text:
                return "Interchange Connections"
            if "ramp" in row_text or "entry" in row_text or "exit" in row_text or "access" in row_text:
                return "Local Town Ramps"
            return "Other / Unclassified"

    if source is None or source.empty:
        source = pd.DataFrame()

    if not source.empty:
        out = source.copy()
        out["timeline_start_dt"] = choose_dt(out, start_candidates)
        out["timeline_end_dt"] = choose_dt(out, end_candidates)
        out["event_group"] = out.apply(group_func, axis=1)
        out["road_id_display"] = out.apply(lambda r: first_value(r, ["road_id"], "—"), axis=1)
        out["event_title_display"] = out.apply(
            lambda r: first_value(r, ["title", "display_name", "subtitle", "identifier"], "Untitled event"),
            axis=1,
        )
    else:
        out = pd.DataFrame()

    # Fallback to schedule windows only if parent event timing is not usable.
    if out.empty or out["timeline_start_dt"].notna().sum() == 0:
        try:
            if is_roadwork:
                fallback = final_prepare_roadwork_schedule(window_df)
            else:
                fallback = final_prepare_closure_schedule(window_df)
        except Exception:
            fallback = pd.DataFrame()

        if fallback is not None and not fallback.empty:
            out = fallback.copy()
            out["timeline_start_dt"] = pd.to_datetime(out["window_start_dt"], errors="coerce")
            out["timeline_end_dt"] = pd.to_datetime(out["window_end_dt"], errors="coerce")
            out["event_group"] = out["event_group"] if "event_group" in out.columns else label
            out["road_id_display"] = out["road_id"] if "road_id" in out.columns else "—"
            out["event_title_display"] = "Schedule window"

    if out is None or out.empty:
        return pd.DataFrame()

    out = out[out["timeline_start_dt"].notna()].copy()
    out["timeline_end_dt"] = pd.to_datetime(out["timeline_end_dt"], errors="coerce")

    def status_func(row):
        start = row.get("timeline_start_dt")
        end = row.get("timeline_end_dt")

        if pd.isna(start):
            return "Unknown timing"

        if pd.notna(end) and end < today:
            return "Ended before today"

        if start <= today and pd.notna(end) and end >= today:
            return "Started before today and still running"

        if start <= today and pd.isna(end):
            return "Started before today, end unknown"

        if start > today:
            return "Future planned"

        return "Unknown timing"

    out["lifecycle_status"] = out.apply(status_func, axis=1)
    out["duration_days"] = (
        out["timeline_end_dt"] - out["timeline_start_dt"]
    ).dt.total_seconds() / 86400
    out["duration_days"] = out["duration_days"].clip(lower=0)
    out["remaining_days"] = (
        out["timeline_end_dt"] - today
    ).dt.total_seconds() / 86400

    out["started_before_today"] = out["timeline_start_dt"] <= today
    out["runs_one_year_ahead"] = (
        (out["lifecycle_status"] == "Started before today and still running")
        & (out["remaining_days"] >= 365)
    )

    out["timeline_label"] = (
        out["road_id_display"].astype(str)
        + " | "
        + out["event_group"].astype(str)
        + " | "
        + out["event_title_display"].astype(str).str.slice(0, 55)
    )

    return out


def final_render_schedule_patterns(window_df, label):
    detail = final_event_object_lifecycle_source(label, window_df)

    st.markdown(f"### {label} lifecycle intelligence")

    if detail is None or detail.empty:
        st.info(f"No {label.lower()} event timeline records available for this scope.")
        return

    ended_count = int((detail["lifecycle_status"] == "Ended before today").sum())
    active_count = int((detail["lifecycle_status"] == "Started before today and still running").sum())
    long_ahead_count = int(detail["runs_one_year_ahead"].sum())
    future_count = int((detail["lifecycle_status"] == "Future planned").sum())

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric("Ended before today", ended_count)

    with c2:
        st.metric("Started before today & still running", active_count)

    with c3:
        st.metric("Running 1+ year ahead", long_ahead_count)

    with c4:
        st.metric("Future planned", future_count)

    st.markdown(
        """
        <div class="clean-insight-card">
            <b>Timeline logic:</b>
            this is now based on event lifecycle, not only monthly schedule counts.
            It separates records that already ended, records that started in the past and are still running,
            records that continue far into the future, and records planned for later.
        </div>
        """,
        unsafe_allow_html=True,
    )

    view_choice = st.radio(
        "Timeline view",
        ["Lifecycle insight", "Long-running records", "Hour-of-day pattern", "Weekday pattern"],
        horizontal=True,
        key=f"{label.lower().replace(' ', '_')}_object_lifecycle_view_v2",
    )

    if view_choice == "Lifecycle insight":
        lifecycle_order = [
            "Ended before today",
            "Started before today and still running",
            "Started before today, end unknown",
            "Future planned",
            "Unknown timing",
        ]

        lifecycle_agg = (
            detail
            .groupby(["lifecycle_status", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "event_records"})
        )

        fig_lifecycle = px.bar(
            lifecycle_agg,
            x="lifecycle_status",
            y="event_records",
            color="event_group",
            barmode="group",
            category_orders={"lifecycle_status": lifecycle_order},
            title=f"{label}: event lifecycle status",
            labels={
                "lifecycle_status": "Lifecycle status",
                "event_records": "Event records",
                "event_group": "Event group",
            },
        )

        fig_lifecycle.update_traces(
            texttemplate="%{y}",
            textposition="outside",
            textfont=dict(size=15, color="#ffffff", family="Arial Black"),
            cliponaxis=False,
        )

        fig_lifecycle.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=70),
            legend_title_text="Event group",
            xaxis_tickangle=-15,
        )

        st.plotly_chart(fig_lifecycle, use_container_width=True)

        st.markdown(
            """
            <div class="clean-insight-card">
                <b>Why this matters:</b>
                a past-started event that is still running is different from a future planned event.
                For freight planning, long-running active records behave like persistent corridor constraints,
                not one-off short disruptions.
            </div>
            """,
            unsafe_allow_html=True,
        )

    elif view_choice == "Long-running records":
        long_running = detail[
            (
                detail["lifecycle_status"].isin([
                    "Started before today and still running",
                    "Started before today, end unknown",
                ])
            )
        ].copy()

        long_running = long_running.sort_values(
            ["runs_one_year_ahead", "duration_days", "timeline_start_dt"],
            ascending=[False, False, True],
        ).head(15)

        if long_running.empty:
            st.info("No past-started running records found for this selected scope.")
        else:
            chart_df = long_running[long_running["duration_days"].notna()].copy()

            if not chart_df.empty:
                chart_df["duration_days_display"] = chart_df["duration_days"].round(0)

                fig_long = px.bar(
                    chart_df.sort_values("duration_days_display", ascending=True),
                    x="duration_days_display",
                    y="timeline_label",
                    orientation="h",
                    color="event_group",
                    title=f"{label}: longest past-started records still relevant",
                    labels={
                        "duration_days_display": "Total timeline length in days",
                        "timeline_label": "",
                        "event_group": "Event group",
                    },
                )

                fig_long.update_traces(
                    texttemplate="%{x:.0f} days",
                    textposition="outside",
                    textfont=dict(size=13, color="#ffffff"),
                    cliponaxis=False,
                )

                fig_long.update_layout(
                    height=560,
                    margin=dict(l=20, r=150, t=60, b=35),
                    showlegend=False,
                )

                st.plotly_chart(fig_long, use_container_width=True)

            display_cols = [
                "road_id_display",
                "event_group",
                "event_title_display",
                "timeline_start_dt",
                "timeline_end_dt",
                "lifecycle_status",
                "duration_days",
                "remaining_days",
                "runs_one_year_ahead",
            ]
            display_cols = [c for c in display_cols if c in long_running.columns]

            st.dataframe(
                long_running[display_cols].head(15),
                use_container_width=True,
                hide_index=True,
                height=320,
            )

    elif view_choice == "Hour-of-day pattern":
        plot_df = detail.copy()
        plot_df["hour_of_day"] = plot_df["timeline_start_dt"].dt.hour

        hour_agg = (
            plot_df.groupby(["hour_of_day", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "event_records"})
            .sort_values("hour_of_day")
        )

        fig_hour = px.bar(
            hour_agg,
            x="hour_of_day",
            y="event_records",
            color="event_group",
            barmode="group",
            title=f"{label}: event start pattern by hour of day",
            labels={
                "hour_of_day": "Hour of day",
                "event_records": "Event records",
                "event_group": "Event group",
            },
        )

        fig_hour.update_xaxes(dtick=1)
        fig_hour.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_hour, use_container_width=True)

    else:
        plot_df = detail.copy()
        plot_df["weekday"] = plot_df["timeline_start_dt"].dt.day_name()

        weekday_order = [
            "Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday",
        ]

        weekday_agg = (
            plot_df.groupby(["weekday", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "event_records"})
        )

        fig_weekday = px.bar(
            weekday_agg,
            x="weekday",
            y="event_records",
            color="event_group",
            barmode="group",
            category_orders={"weekday": weekday_order},
            title=f"{label}: event start pattern by weekday",
            labels={
                "weekday": "Weekday",
                "event_records": "Event records",
                "event_group": "Event group",
            },
        )

        fig_weekday.update_traces(
            texttemplate="%{y}",
            textposition="outside",
            cliponaxis=False,
        )

        fig_weekday.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_weekday, use_container_width=True)


def render_window_pattern_deep_dive(window_df, time_status, label):
    final_render_schedule_patterns(window_df, label)



# ============================================================
# FINAL EVENT OBJECT LIFECYCLE OVERRIDE V3
# ============================================================

def final_v3_to_naive_datetime(series):
    s = pd.to_datetime(series, errors="coerce", utc=True)
    try:
        return s.dt.tz_convert(None)
    except Exception:
        try:
            return s.dt.tz_localize(None)
        except Exception:
            return pd.to_datetime(series, errors="coerce")


def final_event_object_lifecycle_source(label, window_df):
    today = pd.Timestamp.now().normalize()

    def blank_value(value):
        try:
            if pd.isna(value):
                return True
        except Exception:
            pass
        return str(value).strip() in ["", "nan", "None", "NaT", "<NA>"]

    def text_value(value):
        return "" if blank_value(value) else str(value)

    def choose_dt(df, candidates):
        for col in candidates:
            if col in df.columns:
                return final_v3_to_naive_datetime(df[col])
        return pd.Series(pd.NaT, index=df.index)

    def first_value(row, candidates, default="—"):
        for col in candidates:
            if col in row.index and not blank_value(row.get(col)):
                return row.get(col)
        return default

    is_roadwork = label.lower().startswith("roadwork")

    if is_roadwork:
        source = globals().get("scope_roadworks", pd.DataFrame()).copy()
        start_candidates = [
            "event_start_at", "description_begin_at", "api_start_at",
            "phase_start_at", "start_at", "start_timestamp", "start_date",
        ]
        end_candidates = [
            "event_end_at", "description_end_at", "overall_measure_end_date",
            "overall_project_end_date", "phase_end_at", "end_at", "end_timestamp", "end_date",
        ]

        def group_func(row):
            classifier = globals().get("classify_roadwork_dashboard_type")
            if classifier:
                try:
                    return classifier(row)
                except Exception:
                    pass

            row_text = " ".join([text_value(row.get(c)).lower() for c in row.index])
            if "warnkegel" in row_text or "cone" in row_text or "short" in row_text:
                return "Short-term roadworks"
            return "Long-term roadworks"

    else:
        source = globals().get("scope_closures", pd.DataFrame()).copy()
        start_candidates = [
            "event_start_at", "api_start_at", "description_begin_at",
            "window_start_at", "start_at", "start_timestamp", "start_date",
        ]
        end_candidates = [
            "event_end_at", "api_end_at", "description_end_at",
            "window_end_at", "end_at", "end_timestamp", "end_date",
        ]

        def group_func(row):
            classifier = globals().get("classify_closure_dashboard_group")
            if classifier:
                try:
                    return classifier(row)
                except Exception:
                    pass

            row_text = " ".join([text_value(row.get(c)).lower() for c in row.index])
            if "mainline" in row_text or "both_directions" in row_text or "directional" in row_text:
                return "Main Highway Corridor"
            if "connection" in row_text or "interchange" in row_text or "motorway" in row_text:
                return "Interchange Connections"
            if "ramp" in row_text or "entry" in row_text or "exit" in row_text or "access" in row_text:
                return "Local Town Ramps"
            return "Other / Unclassified"

    if source is None or source.empty:
        return pd.DataFrame()

    out = source.copy()
    out["timeline_start_dt"] = choose_dt(out, start_candidates)
    out["timeline_end_dt"] = choose_dt(out, end_candidates)
    out["event_group"] = out.apply(group_func, axis=1)
    out["road_id_display"] = out.apply(lambda r: first_value(r, ["road_id"], "—"), axis=1)
    out["event_title_display"] = out.apply(
        lambda r: first_value(r, ["title", "display_name", "subtitle", "identifier"], "Untitled event"),
        axis=1,
    )

    out = out[out["timeline_start_dt"].notna()].copy()

    if out.empty:
        return out

    def status_func(row):
        start = row.get("timeline_start_dt")
        end = row.get("timeline_end_dt")

        if pd.isna(start):
            return "Unknown timing"

        if pd.notna(end) and end < today:
            return "Ended before today"

        if start <= today and pd.notna(end) and end >= today:
            return "Started before today and still running"

        if start <= today and pd.isna(end):
            return "Started before today, end unknown"

        if start > today:
            return "Future planned"

        return "Unknown timing"

    out["lifecycle_status"] = out.apply(status_func, axis=1)
    out["duration_days"] = (
        out["timeline_end_dt"] - out["timeline_start_dt"]
    ).dt.total_seconds() / 86400
    out["duration_days"] = out["duration_days"].clip(lower=0)
    out["remaining_days"] = (
        out["timeline_end_dt"] - today
    ).dt.total_seconds() / 86400

    out["runs_one_year_ahead"] = (
        (out["lifecycle_status"] == "Started before today and still running")
        & (out["remaining_days"] >= 365)
    )

    out["timeline_label"] = (
        out["road_id_display"].astype(str)
        + " | "
        + out["event_group"].astype(str)
        + " | "
        + out["event_title_display"].astype(str).str.slice(0, 55)
    )

    return out


def final_render_schedule_patterns(window_df, label):
    detail = final_event_object_lifecycle_source(label, window_df)

    st.markdown(f"### {label} lifecycle intelligence")

    if detail is None or detail.empty:
        st.info(f"No {label.lower()} event timeline records available for this scope.")
        return

    ended_count = int((detail["lifecycle_status"] == "Ended before today").sum())
    active_count = int((detail["lifecycle_status"] == "Started before today and still running").sum())
    long_ahead_count = int(detail["runs_one_year_ahead"].sum())
    future_count = int((detail["lifecycle_status"] == "Future planned").sum())

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric("Ended before today", ended_count)

    with c2:
        st.metric("Started before today & still running", active_count)

    with c3:
        st.metric("Running 1+ year ahead", long_ahead_count)

    with c4:
        st.metric("Future planned", future_count)

    st.markdown(
        """
        <div class="clean-insight-card">
            <b>Timeline logic:</b>
            records are grouped by their start and end dates. “Still running” means the record started before today
            and its end date is today or later in the available data.
        </div>
        """,
        unsafe_allow_html=True,
    )

    view_choice = st.radio(
        "Timeline view",
        ["Lifecycle insight", "Long-running records", "Hour-of-day pattern", "Weekday pattern"],
        horizontal=True,
        key=f"{label.lower().replace(' ', '_')}_object_lifecycle_view_v3",
    )

    if view_choice == "Lifecycle insight":
        lifecycle_order = [
            "Ended before today",
            "Started before today and still running",
            "Started before today, end unknown",
            "Future planned",
            "Unknown timing",
        ]

        lifecycle_agg = (
            detail
            .groupby(["lifecycle_status", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "event_records"})
        )

        fig_lifecycle = px.bar(
            lifecycle_agg,
            x="lifecycle_status",
            y="event_records",
            color="event_group",
            barmode="group",
            category_orders={"lifecycle_status": lifecycle_order},
            title=f"{label}: event lifecycle status",
            labels={
                "lifecycle_status": "Lifecycle status",
                "event_records": "Event records",
                "event_group": "Event group",
            },
        )

        fig_lifecycle.update_traces(
            texttemplate="%{y}",
            textposition="outside",
            textfont=dict(size=15, color="#ffffff", family="Arial Black"),
            cliponaxis=False,
        )

        fig_lifecycle.update_layout(
            height=460,
            margin=dict(l=20, r=20, t=60, b=70),
            legend_title_text="Event group",
            xaxis_tickangle=-15,
        )

        st.plotly_chart(fig_lifecycle, use_container_width=True)

    elif view_choice == "Long-running records":
        long_running = detail[
            detail["lifecycle_status"].isin([
                "Started before today and still running",
                "Started before today, end unknown",
            ])
        ].copy()

        long_running = long_running.sort_values(
            ["runs_one_year_ahead", "duration_days", "timeline_start_dt"],
            ascending=[False, False, True],
        ).head(15)

        if long_running.empty:
            st.info("No past-started running records found for this selected scope.")
        else:
            chart_df = long_running[long_running["duration_days"].notna()].copy()

            if not chart_df.empty:
                chart_df["duration_days_display"] = chart_df["duration_days"].round(0)

                fig_long = px.bar(
                    chart_df.sort_values("duration_days_display", ascending=True),
                    x="duration_days_display",
                    y="timeline_label",
                    orientation="h",
                    color="event_group",
                    title=f"{label}: longest records that started before today and are still running",
                    labels={
                        "duration_days_display": "Total timeline length in days",
                        "timeline_label": "",
                        "event_group": "Event group",
                    },
                )

                fig_long.update_traces(
                    texttemplate="%{x:.0f} days",
                    textposition="outside",
                    textfont=dict(size=13, color="#ffffff"),
                    cliponaxis=False,
                )

                fig_long.update_layout(
                    height=560,
                    margin=dict(l=20, r=150, t=60, b=35),
                    showlegend=False,
                )

                st.plotly_chart(fig_long, use_container_width=True)

            display_cols = [
                "road_id_display",
                "event_group",
                "event_title_display",
                "timeline_start_dt",
                "timeline_end_dt",
                "lifecycle_status",
                "duration_days",
                "remaining_days",
                "runs_one_year_ahead",
            ]
            display_cols = [c for c in display_cols if c in long_running.columns]

            st.dataframe(
                long_running[display_cols].head(15),
                use_container_width=True,
                hide_index=True,
                height=320,
            )

    elif view_choice == "Hour-of-day pattern":
        plot_df = detail.copy()
        plot_df["hour_of_day"] = plot_df["timeline_start_dt"].dt.hour

        hour_agg = (
            plot_df.groupby(["hour_of_day", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "event_records"})
            .sort_values("hour_of_day")
        )

        fig_hour = px.bar(
            hour_agg,
            x="hour_of_day",
            y="event_records",
            color="event_group",
            barmode="group",
            title=f"{label}: event start pattern by hour of day",
            labels={
                "hour_of_day": "Hour of day",
                "event_records": "Event records",
                "event_group": "Event group",
            },
        )

        fig_hour.update_xaxes(dtick=1)
        fig_hour.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_hour, use_container_width=True)

    else:
        plot_df = detail.copy()
        plot_df["weekday"] = plot_df["timeline_start_dt"].dt.day_name()

        weekday_order = [
            "Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday",
        ]

        weekday_agg = (
            plot_df.groupby(["weekday", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "event_records"})
        )

        fig_weekday = px.bar(
            weekday_agg,
            x="weekday",
            y="event_records",
            color="event_group",
            barmode="group",
            category_orders={"weekday": weekday_order},
            title=f"{label}: event start pattern by weekday",
            labels={
                "weekday": "Weekday",
                "event_records": "Event records",
                "event_group": "Event group",
            },
        )

        fig_weekday.update_traces(
            texttemplate="%{y}",
            textposition="outside",
            cliponaxis=False,
        )

        fig_weekday.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_weekday, use_container_width=True)


def render_window_pattern_deep_dive(window_df, time_status, label):
    final_render_schedule_patterns(window_df, label)



# ============================================================
# FINAL EVENT OBJECT LIFECYCLE OVERRIDE V4
# Direction-pair grouping + years display for long-running records
# ============================================================

def final_v4_to_naive_datetime(series):
    s = pd.to_datetime(series, errors="coerce", utc=True)
    try:
        return s.dt.tz_convert(None)
    except Exception:
        try:
            return s.dt.tz_localize(None)
        except Exception:
            return pd.to_datetime(series, errors="coerce")


def final_v4_clean_section_text(value):
    try:
        if pd.isna(value):
            return ""
    except Exception:
        pass

    text_value = str(value).strip()

    if "|" in text_value:
        text_value = text_value.split("|")[-1].strip()

    return text_value


def final_v4_direction_pair(row):
    road_id = str(row.get("road_id_display", "")).strip()
    title = final_v4_clean_section_text(row.get("event_title_display", ""))

    if " - " not in title:
        return title, title, "One way"

    left, right = title.split(" - ", 1)
    left = left.strip()
    right = right.strip()

    if not left or not right:
        return title, title, "One way"

    direction_text = f"{left} → {right}"

    sorted_pair = sorted([left.lower(), right.lower()])
    pair_key = f"{road_id.lower()}__{sorted_pair[0]}__{sorted_pair[1]}"

    pair_label = f"{road_id} | {left} ↔ {right}" if road_id else f"{left} ↔ {right}"

    return pair_key, pair_label, direction_text


def final_event_object_lifecycle_source(label, window_df):
    today = pd.Timestamp.now().normalize()

    def blank_value(value):
        try:
            if pd.isna(value):
                return True
        except Exception:
            pass
        return str(value).strip() in ["", "nan", "None", "NaT", "<NA>"]

    def text_value(value):
        return "" if blank_value(value) else str(value)

    def choose_dt(df, candidates):
        for col in candidates:
            if col in df.columns:
                return final_v4_to_naive_datetime(df[col])
        return pd.Series(pd.NaT, index=df.index)

    def first_value(row, candidates, default="—"):
        for col in candidates:
            if col in row.index and not blank_value(row.get(col)):
                return row.get(col)
        return default

    is_roadwork = label.lower().startswith("roadwork")

    if is_roadwork:
        source = globals().get("scope_roadworks", pd.DataFrame()).copy()
        start_candidates = [
            "event_start_at", "description_begin_at", "api_start_at",
            "phase_start_at", "start_at", "start_timestamp", "start_date",
        ]
        end_candidates = [
            "event_end_at", "description_end_at", "overall_measure_end_date",
            "overall_project_end_date", "phase_end_at", "end_at", "end_timestamp", "end_date",
        ]

        def group_func(row):
            classifier = globals().get("classify_roadwork_dashboard_type")
            if classifier:
                try:
                    return classifier(row)
                except Exception:
                    pass

            row_text = " ".join([text_value(row.get(c)).lower() for c in row.index])
            if "warnkegel" in row_text or "cone" in row_text or "short" in row_text:
                return "Short-term roadworks"
            return "Long-term roadworks"

    else:
        source = globals().get("scope_closures", pd.DataFrame()).copy()
        start_candidates = [
            "event_start_at", "api_start_at", "description_begin_at",
            "window_start_at", "start_at", "start_timestamp", "start_date",
        ]
        end_candidates = [
            "event_end_at", "api_end_at", "description_end_at",
            "window_end_at", "end_at", "end_timestamp", "end_date",
        ]

        def group_func(row):
            classifier = globals().get("classify_closure_dashboard_group")
            if classifier:
                try:
                    return classifier(row)
                except Exception:
                    pass

            row_text = " ".join([text_value(row.get(c)).lower() for c in row.index])
            if "mainline" in row_text or "both_directions" in row_text or "directional" in row_text:
                return "Main Highway Corridor"
            if "connection" in row_text or "interchange" in row_text or "motorway" in row_text:
                return "Interchange Connections"
            if "ramp" in row_text or "entry" in row_text or "exit" in row_text or "access" in row_text:
                return "Local Town Ramps"
            return "Other / Unclassified"

    if source is None or source.empty:
        return pd.DataFrame()

    out = source.copy()
    out["timeline_start_dt"] = choose_dt(out, start_candidates)
    out["timeline_end_dt"] = choose_dt(out, end_candidates)
    out["event_group"] = out.apply(group_func, axis=1)
    out["road_id_display"] = out.apply(lambda r: first_value(r, ["road_id"], "—"), axis=1)
    out["event_title_display"] = out.apply(
        lambda r: first_value(r, ["title", "display_name", "subtitle", "identifier"], "Untitled event"),
        axis=1,
    )

    out = out[out["timeline_start_dt"].notna()].copy()

    if out.empty:
        return out

    def status_func(row):
        start = row.get("timeline_start_dt")
        end = row.get("timeline_end_dt")

        if pd.isna(start):
            return "Unknown timing"

        if pd.notna(end) and end < today:
            return "Ended before today"

        if start <= today and pd.notna(end) and end >= today:
            return "Started before today and still running"

        if start <= today and pd.isna(end):
            return "Started before today, end unknown"

        if start > today:
            return "Future planned"

        return "Unknown timing"

    out["lifecycle_status"] = out.apply(status_func, axis=1)
    out["duration_days"] = (
        out["timeline_end_dt"] - out["timeline_start_dt"]
    ).dt.total_seconds() / 86400
    out["duration_days"] = out["duration_days"].clip(lower=0)
    out["remaining_days"] = (
        out["timeline_end_dt"] - today
    ).dt.total_seconds() / 86400

    out["runs_one_year_ahead"] = (
        (out["lifecycle_status"] == "Started before today and still running")
        & (out["remaining_days"] >= 365)
    )

    pair_parts = out.apply(final_v4_direction_pair, axis=1, result_type="expand")
    pair_parts.columns = ["direction_pair_key", "direction_pair_label", "direction_text"]

    out["direction_pair_key"] = pair_parts["direction_pair_key"]
    out["direction_pair_label"] = pair_parts["direction_pair_label"]
    out["direction_text"] = pair_parts["direction_text"]

    out["timeline_label"] = (
        out["road_id_display"].astype(str)
        + " | "
        + out["event_group"].astype(str)
        + " | "
        + out["event_title_display"].astype(str).str.slice(0, 55)
    )

    return out


def final_v4_group_direction_pairs(long_running):
    if long_running is None or long_running.empty:
        return pd.DataFrame()

    df = long_running.copy()

    required_cols = [
        "direction_pair_key",
        "direction_pair_label",
        "road_id_display",
        "event_group",
        "timeline_start_dt",
        "timeline_end_dt",
        "duration_days",
        "remaining_days",
        "runs_one_year_ahead",
        "direction_text",
        "lifecycle_status",
    ]

    for col in required_cols:
        if col not in df.columns:
            df[col] = None

    grouped = (
        df.groupby(["direction_pair_key", "direction_pair_label", "road_id_display", "event_group"], dropna=False)
        .agg(
            first_start=("timeline_start_dt", "min"),
            latest_end=("timeline_end_dt", "max"),
            max_duration_days=("duration_days", "max"),
            max_remaining_days=("remaining_days", "max"),
            runs_one_year_ahead=("runs_one_year_ahead", "max"),
            direction_count=("direction_text", lambda x: len(set([str(v) for v in x if str(v).strip() and str(v) != "None"]))),
            directions=("direction_text", lambda x: " | ".join(sorted(set([str(v) for v in x if str(v).strip() and str(v) != "None"]))[:3])),
            record_count=("direction_text", "size"),
        )
        .reset_index()
    )

    grouped["direction_scope"] = grouped["direction_count"].apply(
        lambda x: "Both ways" if int(x) >= 2 else "One way"
    )

    grouped["duration_years"] = grouped["max_duration_days"] / 365.25
    grouped["remaining_years"] = grouped["max_remaining_days"] / 365.25

    grouped["display_label"] = (
        grouped["road_id_display"].astype(str)
        + " | "
        + grouped["event_group"].astype(str)
        + " | "
        + grouped["direction_pair_label"].astype(str)
        + " | "
        + grouped["direction_scope"].astype(str)
    )

    return grouped


def final_render_schedule_patterns(window_df, label):
    detail = final_event_object_lifecycle_source(label, window_df)

    st.markdown(f"### {label} lifecycle intelligence")

    if detail is None or detail.empty:
        st.info(f"No {label.lower()} event timeline records available for this scope.")
        return

    ended_count = int((detail["lifecycle_status"] == "Ended before today").sum())
    active_count = int((detail["lifecycle_status"] == "Started before today and still running").sum())
    long_ahead_count = int(detail["runs_one_year_ahead"].sum())
    future_count = int((detail["lifecycle_status"] == "Future planned").sum())

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric("Ended before today", ended_count)

    with c2:
        st.metric("Started before today & still running", active_count)

    with c3:
        st.metric("Running 1+ year ahead", long_ahead_count)

    with c4:
        st.metric("Future planned", future_count)

    st.markdown(
        """
        <div class="clean-insight-card">
            <b>Timeline logic:</b>
            records are grouped by their start and end dates. “Still running” means the record started before today
            and its end date is today or later in the available data.
        </div>
        """,
        unsafe_allow_html=True,
    )

    view_choice = st.radio(
        "Timeline view",
        ["Lifecycle insight", "Long-running records", "Hour-of-day pattern", "Weekday pattern"],
        horizontal=True,
        key=f"{label.lower().replace(' ', '_')}_object_lifecycle_view_v4",
    )

    if view_choice == "Lifecycle insight":
        lifecycle_order = [
            "Ended before today",
            "Started before today and still running",
            "Started before today, end unknown",
            "Future planned",
            "Unknown timing",
        ]

        lifecycle_agg = (
            detail
            .groupby(["lifecycle_status", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "event_records"})
        )

        fig_lifecycle = px.bar(
            lifecycle_agg,
            x="lifecycle_status",
            y="event_records",
            color="event_group",
            barmode="group",
            category_orders={"lifecycle_status": lifecycle_order},
            title=f"{label}: event lifecycle status",
            labels={
                "lifecycle_status": "Lifecycle status",
                "event_records": "Event records",
                "event_group": "Event group",
            },
        )

        fig_lifecycle.update_traces(
            texttemplate="%{y}",
            textposition="outside",
            textfont=dict(size=15, color="#ffffff", family="Arial Black"),
            cliponaxis=False,
        )

        fig_lifecycle.update_layout(
            height=460,
            margin=dict(l=20, r=20, t=60, b=70),
            legend_title_text="Event group",
            xaxis_tickangle=-15,
        )

        st.plotly_chart(fig_lifecycle, use_container_width=True)

    elif view_choice == "Long-running records":
        long_running = detail[
            detail["lifecycle_status"].isin([
                "Started before today and still running",
                "Started before today, end unknown",
            ])
        ].copy()

        if long_running.empty:
            st.info("No past-started running records found for this selected scope.")
        else:
            grouped = final_v4_group_direction_pairs(long_running)

            grouped = grouped.sort_values(
                ["runs_one_year_ahead", "max_duration_days", "first_start"],
                ascending=[False, False, True],
            ).head(15)

            if grouped.empty:
                st.info("No grouped long-running records found for this selected scope.")
            else:
                fig_long = px.bar(
                    grouped.sort_values("duration_years", ascending=True),
                    x="duration_years",
                    y="display_label",
                    orientation="h",
                    color="event_group",
                    title=f"{label}: longest past-started route sections still running",
                    labels={
                        "duration_years": "Total timeline length in years",
                        "display_label": "",
                        "event_group": "Event group",
                    },
                    hover_data={
                        "direction_scope": True,
                        "directions": True,
                        "record_count": True,
                        "first_start": True,
                        "latest_end": True,
                        "max_duration_days": ":.0f",
                        "duration_years": ":.1f",
                    },
                )

                fig_long.update_traces(
                    texttemplate="%{x:.1f} years",
                    textposition="outside",
                    textfont=dict(size=13, color="#ffffff"),
                    cliponaxis=False,
                )

                fig_long.update_layout(
                    height=580,
                    margin=dict(l=20, r=160, t=60, b=35),
                    showlegend=False,
                    xaxis_title="Total timeline length in years",
                )

                st.plotly_chart(fig_long, use_container_width=True)

                table_df = grouped.copy()
                table_df["first_start"] = pd.to_datetime(table_df["first_start"], errors="coerce").dt.strftime("%Y-%m-%d")
                table_df["latest_end"] = pd.to_datetime(table_df["latest_end"], errors="coerce").dt.strftime("%Y-%m-%d")
                table_df["duration_years"] = table_df["duration_years"].round(1)
                table_df["remaining_years"] = table_df["remaining_years"].round(1)

                display_cols = [
                    "road_id_display",
                    "event_group",
                    "direction_pair_label",
                    "direction_scope",
                    "directions",
                    "record_count",
                    "first_start",
                    "latest_end",
                    "duration_years",
                    "remaining_years",
                    "runs_one_year_ahead",
                ]

                st.dataframe(
                    table_df[display_cols],
                    use_container_width=True,
                    hide_index=True,
                    height=320,
                )

                st.caption(
                    "Direction scope: 'Both ways' means the same route section appears in both travel directions. "
                    "'One way' means only one direction appears in the available event records."
                )

    elif view_choice == "Hour-of-day pattern":
        plot_df = detail.copy()
        plot_df["hour_of_day"] = plot_df["timeline_start_dt"].dt.hour

        hour_agg = (
            plot_df.groupby(["hour_of_day", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "event_records"})
            .sort_values("hour_of_day")
        )

        fig_hour = px.bar(
            hour_agg,
            x="hour_of_day",
            y="event_records",
            color="event_group",
            barmode="group",
            title=f"{label}: event start pattern by hour of day",
            labels={
                "hour_of_day": "Hour of day",
                "event_records": "Event records",
                "event_group": "Event group",
            },
        )

        fig_hour.update_xaxes(dtick=1)
        fig_hour.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_hour, use_container_width=True)

    else:
        plot_df = detail.copy()
        plot_df["weekday"] = plot_df["timeline_start_dt"].dt.day_name()

        weekday_order = [
            "Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday",
        ]

        weekday_agg = (
            plot_df.groupby(["weekday", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "event_records"})
        )

        fig_weekday = px.bar(
            weekday_agg,
            x="weekday",
            y="event_records",
            color="event_group",
            barmode="group",
            category_orders={"weekday": weekday_order},
            title=f"{label}: event start pattern by weekday",
            labels={
                "weekday": "Weekday",
                "event_records": "Event records",
                "event_group": "Event group",
            },
        )

        fig_weekday.update_traces(
            texttemplate="%{y}",
            textposition="outside",
            cliponaxis=False,
        )

        fig_weekday.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_weekday, use_container_width=True)


def render_window_pattern_deep_dive(window_df, time_status, label):
    final_render_schedule_patterns(window_df, label)



# ============================================================
# FINAL EVENT OBJECT LIFECYCLE OVERRIDE V5
# Clean route-pair labels, reverse-direction dedupe, no One Way label
# ============================================================

def final_v5_to_naive_datetime(series):
    s = pd.to_datetime(series, errors="coerce", utc=True)
    try:
        return s.dt.tz_convert(None)
    except Exception:
        try:
            return s.dt.tz_localize(None)
        except Exception:
            return pd.to_datetime(series, errors="coerce")


def final_v5_is_blank(value):
    try:
        if pd.isna(value):
            return True
    except Exception:
        pass
    return str(value).strip() in ["", "nan", "None", "NaT", "<NA>", "[]"]


def final_v5_text(value):
    return "" if final_v5_is_blank(value) else str(value).strip()


def final_v5_clean_endpoint(value):
    import re
    import unicodedata

    text_value = final_v5_text(value)

    text_value = text_value.replace("→", "-").replace("←", "-").replace("↔", "-")
    text_value = text_value.replace("<->", "-").replace("->", "-")
    text_value = re.sub(r"\s+", " ", text_value).strip()

    # Remove repeated road prefixes from endpoints.
    text_value = re.sub(r"^\bA\s*\d+\b\s*\|?\s*", "", text_value, flags=re.IGNORECASE)
    text_value = re.sub(r"^\bAS\s+", "AS ", text_value, flags=re.IGNORECASE)

    # Remove IDs and technical suffixes if they leak into the route section.
    text_value = re.sub(r"\s*-\s*AID\s*\d+.*$", "", text_value, flags=re.IGNORECASE)
    text_value = re.sub(r"\s*AID\s*\d+.*$", "", text_value, flags=re.IGNORECASE)
    text_value = re.sub(r"\s*ID\s*\d+.*$", "", text_value, flags=re.IGNORECASE)

    text_value = text_value.strip(" |,-–—")
    text_value = unicodedata.normalize("NFKC", text_value)

    return text_value


def final_v5_endpoint_is_clean(endpoint):
    endpoint_text = final_v5_clean_endpoint(endpoint)
    endpoint_low = endpoint_text.lower()

    if len(endpoint_text) < 2:
        return False

    if len(endpoint_text) > 55:
        return False

    bad_terms = [
        "ersatzneubau",
        "grundhafte",
        "fahrbahnsanierung",
        "bauwerk",
        "sperrung",
        "einschränkung",
        "einschraenkung",
        "kompensation",
        "instandsetzung",
        "sonstiges",
        "neubau",
        "umbau",
        "aid",
        "bw ",
        " bis vor:",
    ]

    if any(term in endpoint_low for term in bad_terms):
        return False

    return True


def final_v5_norm_key(value):
    import re
    import unicodedata

    text_value = final_v5_clean_endpoint(value).casefold()
    text_value = unicodedata.normalize("NFKD", text_value)
    text_value = "".join(ch for ch in text_value if not unicodedata.combining(ch))
    text_value = re.sub(r"[^a-z0-9]+", "", text_value)

    return text_value


def final_v5_candidate_texts(row):
    cols = [
        "route_section_text",
        "route_section_clean",
        "route_section",
        "route_text",
        "section_text",
        "display_name",
        "title",
        "subtitle",
        "event_title_display",
        "identifier",
    ]

    values = []

    for col in cols:
        if col in row.index and not final_v5_is_blank(row.get(col)):
            values.append(str(row.get(col)))

    return values


def final_v5_extract_route_pair(row):
    import re

    road_id = final_v5_text(row.get("road_id_display", row.get("road_id", "")))

    for raw_text in final_v5_candidate_texts(row):
        text_value = final_v5_text(raw_text)

        if not text_value:
            continue

        # Prefer the last clean part after pipe because many labels are "A6 | section".
        if "|" in text_value:
            pipe_parts = [p.strip() for p in text_value.split("|") if p.strip()]
            if pipe_parts:
                text_value = pipe_parts[-1]

        text_value = (
            text_value
            .replace("→", " - ")
            .replace("←", " - ")
            .replace("↔", " - ")
            .replace("<->", " - ")
            .replace("->", " - ")
            .replace("–", " - ")
            .replace("—", " - ")
        )

        text_value = re.sub(r"\s+", " ", text_value).strip()

        # Split only on spaced hyphen, so names like Herborn-West stay intact.
        if " - " not in text_value:
            continue

        left, right = text_value.split(" - ", 1)

        # If there are more technical suffixes after the second endpoint, remove them.
        right = re.split(r"\s+-\s+(?:AID|ID|BW|bis|bis vor:)", right, flags=re.IGNORECASE)[0]

        left = final_v5_clean_endpoint(left)
        right = final_v5_clean_endpoint(right)

        if not final_v5_endpoint_is_clean(left) or not final_v5_endpoint_is_clean(right):
            continue

        left_key = final_v5_norm_key(left)
        right_key = final_v5_norm_key(right)

        if not left_key or not right_key or left_key == right_key:
            continue

        sorted_keys = sorted([left_key, right_key])
        pair_key = f"{road_id.casefold()}__{sorted_keys[0]}__{sorted_keys[1]}"

        # Display alphabetically stable pair, not duplicate reverse direction.
        if left_key <= right_key:
            pair_label = f"{left} ↔ {right}"
        else:
            pair_label = f"{right} ↔ {left}"

        direction_text = f"{left} → {right}"

        return pair_key, pair_label, direction_text, True

    fallback_title = final_v5_text(row.get("event_title_display", row.get("title", "")))
    fallback_key = f"{road_id.casefold()}__fallback__{final_v5_norm_key(fallback_title)}"

    return fallback_key, "", "", False


def final_event_object_lifecycle_source(label, window_df):
    today = pd.Timestamp.now().normalize()

    def choose_dt(df, candidates):
        for col in candidates:
            if col in df.columns:
                return final_v5_to_naive_datetime(df[col])
        return pd.Series(pd.NaT, index=df.index)

    def first_value(row, candidates, default="—"):
        for col in candidates:
            if col in row.index and not final_v5_is_blank(row.get(col)):
                return row.get(col)
        return default

    is_roadwork = label.lower().startswith("roadwork")

    if is_roadwork:
        source = globals().get("scope_roadworks", pd.DataFrame()).copy()
        start_candidates = [
            "event_start_at", "description_begin_at", "api_start_at",
            "phase_start_at", "start_at", "start_timestamp", "start_date",
        ]
        end_candidates = [
            "event_end_at", "description_end_at", "overall_measure_end_date",
            "overall_project_end_date", "phase_end_at", "end_at", "end_timestamp", "end_date",
        ]

        def group_func(row):
            classifier = globals().get("classify_roadwork_dashboard_type")
            if classifier:
                try:
                    return classifier(row)
                except Exception:
                    pass

            row_text = " ".join([final_v5_text(row.get(c)).lower() for c in row.index])
            if "warnkegel" in row_text or "cone" in row_text or "short" in row_text:
                return "Short-term roadworks"
            return "Long-term roadworks"

    else:
        source = globals().get("scope_closures", pd.DataFrame()).copy()
        start_candidates = [
            "event_start_at", "api_start_at", "description_begin_at",
            "window_start_at", "start_at", "start_timestamp", "start_date",
        ]
        end_candidates = [
            "event_end_at", "api_end_at", "description_end_at",
            "window_end_at", "end_at", "end_timestamp", "end_date",
        ]

        def group_func(row):
            classifier = globals().get("classify_closure_dashboard_group")
            if classifier:
                try:
                    return classifier(row)
                except Exception:
                    pass

            row_text = " ".join([final_v5_text(row.get(c)).lower() for c in row.index])
            if "mainline" in row_text or "both_directions" in row_text or "directional" in row_text:
                return "Main Highway Corridor"
            if "connection" in row_text or "interchange" in row_text or "motorway" in row_text:
                return "Interchange Connections"
            if "ramp" in row_text or "entry" in row_text or "exit" in row_text or "access" in row_text:
                return "Local Town Ramps"
            return "Other / Unclassified"

    if source is None or source.empty:
        return pd.DataFrame()

    out = source.copy()
    out["timeline_start_dt"] = choose_dt(out, start_candidates)
    out["timeline_end_dt"] = choose_dt(out, end_candidates)
    out["event_group"] = out.apply(group_func, axis=1)
    out["road_id_display"] = out.apply(lambda r: first_value(r, ["road_id"], "—"), axis=1)
    out["event_title_display"] = out.apply(
        lambda r: first_value(r, ["title", "display_name", "subtitle", "identifier"], "Untitled event"),
        axis=1,
    )

    out = out[out["timeline_start_dt"].notna()].copy()

    if out.empty:
        return out

    def status_func(row):
        start = row.get("timeline_start_dt")
        end = row.get("timeline_end_dt")

        if pd.isna(start):
            return "Unknown timing"

        if pd.notna(end) and end < today:
            return "Ended before today"

        if start <= today and pd.notna(end) and end >= today:
            return "Started before today and still running"

        if start > today:
            return "Future planned"

        # Do not create a separate "end unknown" category in visuals.
        return "Unknown timing"

    out["lifecycle_status"] = out.apply(status_func, axis=1)
    out["duration_days"] = (
        out["timeline_end_dt"] - out["timeline_start_dt"]
    ).dt.total_seconds() / 86400
    out["duration_days"] = out["duration_days"].clip(lower=0)
    out["remaining_days"] = (
        out["timeline_end_dt"] - today
    ).dt.total_seconds() / 86400

    out["runs_one_year_ahead"] = (
        (out["lifecycle_status"] == "Started before today and still running")
        & (out["remaining_days"] >= 365)
    )

    pair_parts = out.apply(final_v5_extract_route_pair, axis=1, result_type="expand")
    pair_parts.columns = ["direction_pair_key", "direction_pair_label", "direction_text", "has_clean_route_pair"]

    out["direction_pair_key"] = pair_parts["direction_pair_key"]
    out["direction_pair_label"] = pair_parts["direction_pair_label"]
    out["direction_text"] = pair_parts["direction_text"]
    out["has_clean_route_pair"] = pair_parts["has_clean_route_pair"].astype(bool)

    return out


def final_v5_group_direction_pairs(long_running):
    if long_running is None or long_running.empty:
        return pd.DataFrame()

    df = long_running.copy()
    df = df[df["has_clean_route_pair"] == True].copy()

    if df.empty:
        return pd.DataFrame()

    grouped = (
        df.groupby(["direction_pair_key", "direction_pair_label", "road_id_display", "event_group"], dropna=False)
        .agg(
            first_start=("timeline_start_dt", "min"),
            latest_end=("timeline_end_dt", "max"),
            max_duration_days=("duration_days", "max"),
            max_remaining_days=("remaining_days", "max"),
            runs_one_year_ahead=("runs_one_year_ahead", "max"),
            direction_count=("direction_text", lambda x: len(set([str(v) for v in x if str(v).strip() and str(v) != "None"]))),
            directions=("direction_text", lambda x: " | ".join(sorted(set([str(v) for v in x if str(v).strip() and str(v) != "None"]))[:3])),
            record_count=("direction_text", "size"),
        )
        .reset_index()
    )

    grouped["duration_years"] = grouped["max_duration_days"] / 365.25
    grouped["remaining_years"] = grouped["max_remaining_days"] / 365.25

    # Show Both ways only when both directions exist. Never show One way.
    grouped["both_ways_label"] = grouped["direction_count"].apply(
        lambda x: " | Both ways" if int(x) >= 2 else ""
    )

    grouped["display_label"] = (
        grouped["road_id_display"].astype(str)
        + " | "
        + grouped["event_group"].astype(str)
        + " | "
        + grouped["direction_pair_label"].astype(str)
        + grouped["both_ways_label"].astype(str)
    )

    return grouped


def final_render_schedule_patterns(window_df, label):
    detail = final_event_object_lifecycle_source(label, window_df)

    st.markdown(f"### {label} lifecycle intelligence")

    if detail is None or detail.empty:
        st.info(f"No {label.lower()} event timeline records available for this scope.")
        return

    valid_lifecycle = [
        "Ended before today",
        "Started before today and still running",
        "Future planned",
    ]

    ended_count = int((detail["lifecycle_status"] == "Ended before today").sum())
    active_count = int((detail["lifecycle_status"] == "Started before today and still running").sum())
    long_ahead_count = int(detail["runs_one_year_ahead"].sum())
    future_count = int((detail["lifecycle_status"] == "Future planned").sum())

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric("Ended before today", ended_count)

    with c2:
        st.metric("Started before today & still running", active_count)

    with c3:
        st.metric("Running 1+ year ahead", long_ahead_count)

    with c4:
        st.metric("Future planned", future_count)

    st.markdown(
        """
        <div class="clean-insight-card">
            <b>Timeline logic:</b>
            records are grouped by their start and end dates. “Still running” means the record started before today
            and its end date is today or later in the available data.
        </div>
        """,
        unsafe_allow_html=True,
    )

    view_choice = st.radio(
        "Timeline view",
        ["Lifecycle insight", "Long-running records", "Hour-of-day pattern", "Weekday pattern"],
        horizontal=True,
        key=f"{label.lower().replace(' ', '_')}_object_lifecycle_view_v5",
    )

    if view_choice == "Lifecycle insight":
        lifecycle_agg = (
            detail[detail["lifecycle_status"].isin(valid_lifecycle)]
            .groupby(["lifecycle_status", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "event_records"})
        )

        fig_lifecycle = px.bar(
            lifecycle_agg,
            x="lifecycle_status",
            y="event_records",
            color="event_group",
            barmode="group",
            category_orders={"lifecycle_status": valid_lifecycle},
            title=f"{label}: event lifecycle status",
            labels={
                "lifecycle_status": "Lifecycle status",
                "event_records": "Event records",
                "event_group": "Event group",
            },
        )

        fig_lifecycle.update_traces(
            texttemplate="%{y}",
            textposition="outside",
            textfont=dict(size=15, color="#ffffff", family="Arial Black"),
            cliponaxis=False,
        )

        fig_lifecycle.update_layout(
            height=460,
            margin=dict(l=20, r=20, t=60, b=70),
            legend_title_text="Event group",
            xaxis_tickangle=-15,
        )

        st.plotly_chart(fig_lifecycle, use_container_width=True)

    elif view_choice == "Long-running records":
        long_running = detail[
            detail["lifecycle_status"] == "Started before today and still running"
        ].copy()

        if long_running.empty:
            st.info("No past-started running records found for this selected scope.")
        else:
            grouped = final_v5_group_direction_pairs(long_running)

            if grouped.empty:
                st.info(
                    "No clean route-pair labels are available for the long-running records in this selected scope. "
                    "Messy raw descriptions were hidden from this visual."
                )
            else:
                grouped = grouped.sort_values(
                    ["runs_one_year_ahead", "max_duration_days", "first_start"],
                    ascending=[False, False, True],
                ).head(15)

                fig_long = px.bar(
                    grouped.sort_values("duration_years", ascending=True),
                    x="duration_years",
                    y="display_label",
                    orientation="h",
                    color="event_group",
                    title=f"{label}: longest past-started route sections still running",
                    labels={
                        "duration_years": "Total timeline length in years",
                        "display_label": "",
                        "event_group": "Event group",
                    },
                    hover_data={
                        "directions": True,
                        "record_count": True,
                        "first_start": True,
                        "latest_end": True,
                        "max_duration_days": ":.0f",
                        "duration_years": ":.1f",
                    },
                )

                fig_long.update_traces(
                    texttemplate="%{x:.1f} years",
                    textposition="outside",
                    textfont=dict(size=13, color="#ffffff"),
                    cliponaxis=False,
                )

                fig_long.update_layout(
                    height=580,
                    margin=dict(l=20, r=160, t=60, b=35),
                    showlegend=False,
                    xaxis_title="Total timeline length in years",
                )

                st.plotly_chart(fig_long, use_container_width=True)

                table_df = grouped.copy()
                table_df["first_start"] = pd.to_datetime(table_df["first_start"], errors="coerce").dt.strftime("%Y-%m-%d")
                table_df["latest_end"] = pd.to_datetime(table_df["latest_end"], errors="coerce").dt.strftime("%Y-%m-%d")
                table_df["duration_years"] = table_df["duration_years"].round(1)
                table_df["remaining_years"] = table_df["remaining_years"].round(1)

                display_cols = [
                    "road_id_display",
                    "event_group",
                    "direction_pair_label",
                    "directions",
                    "record_count",
                    "first_start",
                    "latest_end",
                    "duration_years",
                    "remaining_years",
                    "runs_one_year_ahead",
                ]

                st.dataframe(
                    table_df[display_cols],
                    use_container_width=True,
                    hide_index=True,
                    height=320,
                )

                st.caption(
                    "Reverse directions are collapsed into one route-pair row. "
                    "The chart hides records without a clean route pair so the visual stays readable."
                )

    elif view_choice == "Hour-of-day pattern":
        plot_df = detail.copy()
        plot_df["hour_of_day"] = plot_df["timeline_start_dt"].dt.hour

        hour_agg = (
            plot_df.groupby(["hour_of_day", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "event_records"})
            .sort_values("hour_of_day")
        )

        fig_hour = px.bar(
            hour_agg,
            x="hour_of_day",
            y="event_records",
            color="event_group",
            barmode="group",
            title=f"{label}: event start pattern by hour of day",
            labels={
                "hour_of_day": "Hour of day",
                "event_records": "Event records",
                "event_group": "Event group",
            },
        )

        fig_hour.update_xaxes(dtick=1)
        fig_hour.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_hour, use_container_width=True)

    else:
        plot_df = detail.copy()
        plot_df["weekday"] = plot_df["timeline_start_dt"].dt.day_name()

        weekday_order = [
            "Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday",
        ]

        weekday_agg = (
            plot_df.groupby(["weekday", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "event_records"})
        )

        fig_weekday = px.bar(
            weekday_agg,
            x="weekday",
            y="event_records",
            color="event_group",
            barmode="group",
            category_orders={"weekday": weekday_order},
            title=f"{label}: event start pattern by weekday",
            labels={
                "weekday": "Weekday",
                "event_records": "Event records",
                "event_group": "Event group",
            },
        )

        fig_weekday.update_traces(
            texttemplate="%{y}",
            textposition="outside",
            cliponaxis=False,
        )

        fig_weekday.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_weekday, use_container_width=True)


def render_window_pattern_deep_dive(window_df, time_status, label):
    final_render_schedule_patterns(window_df, label)



# ============================================================
# FINAL EVENT OBJECT LIFECYCLE OVERRIDE V6
# Priority-ready lifecycle logic and clean closure/roadwork route labels
# ============================================================

def final_v6_to_naive_datetime(series):
    s = pd.to_datetime(series, errors="coerce", utc=True)
    try:
        return s.dt.tz_convert(None)
    except Exception:
        try:
            return s.dt.tz_localize(None)
        except Exception:
            return pd.to_datetime(series, errors="coerce")


def final_v6_is_blank(value):
    try:
        if pd.isna(value):
            return True
    except Exception:
        pass
    return str(value).strip() in ["", "nan", "None", "NaT", "<NA>", "[]"]


def final_v6_text(value):
    return "" if final_v6_is_blank(value) else str(value).strip()


def final_v6_clean_endpoint(value):
    import re
    import unicodedata

    text_value = final_v6_text(value)

    text_value = text_value.replace("→", "-").replace("←", "-").replace("↔", "-")
    text_value = text_value.replace("<->", "-").replace("->", "-")
    text_value = re.sub(r"\s+", " ", text_value).strip()

    text_value = re.sub(r"^\bA\s*\d+\b\s*\|?\s*", "", text_value, flags=re.IGNORECASE)
    text_value = re.sub(r"^\bAS\s+", "AS ", text_value, flags=re.IGNORECASE)

    text_value = re.sub(r"\s*-\s*AID\s*\d+.*$", "", text_value, flags=re.IGNORECASE)
    text_value = re.sub(r"\s*AID\s*\d+.*$", "", text_value, flags=re.IGNORECASE)
    text_value = re.sub(r"\s*ID\s*\d+.*$", "", text_value, flags=re.IGNORECASE)

    text_value = text_value.strip(" |,-–—")
    text_value = unicodedata.normalize("NFKC", text_value)

    return text_value


def final_v6_endpoint_is_clean(endpoint):
    endpoint_text = final_v6_clean_endpoint(endpoint)
    endpoint_low = endpoint_text.lower()

    if len(endpoint_text) < 2:
        return False

    if len(endpoint_text) > 55:
        return False

    bad_terms = [
        "ersatzneubau",
        "grundhafte",
        "fahrbahnsanierung",
        "bauwerk",
        "sperrung",
        "einschränkung",
        "einschraenkung",
        "kompensation",
        "instandsetzung",
        "sonstiges",
        "neubau",
        "umbau",
        "aid",
        " bw ",
        " bis vor:",
    ]

    if any(term in endpoint_low for term in bad_terms):
        return False

    return True


def final_v6_norm_key(value):
    import re
    import unicodedata

    text_value = final_v6_clean_endpoint(value).casefold()
    text_value = unicodedata.normalize("NFKD", text_value)
    text_value = "".join(ch for ch in text_value if not unicodedata.combining(ch))
    text_value = re.sub(r"[^a-z0-9]+", "", text_value)

    return text_value


def final_v6_candidate_texts(row):
    cols = [
        "route_section_text",
        "route_section_clean",
        "route_section",
        "route_text",
        "section_text",
        "from_to",
        "display_name",
        "title",
        "subtitle",
        "event_title_display",
        "identifier",
    ]

    values = []

    for col in cols:
        if col in row.index and not final_v6_is_blank(row.get(col)):
            values.append(str(row.get(col)))

    return values


def final_v6_extract_route_pair(row):
    import re

    road_id = final_v6_text(row.get("road_id_display", row.get("road_id", "")))

    for raw_text in final_v6_candidate_texts(row):
        text_value = final_v6_text(raw_text)

        if not text_value:
            continue

        if "|" in text_value:
            pipe_parts = [p.strip() for p in text_value.split("|") if p.strip()]
            if pipe_parts:
                text_value = pipe_parts[-1]

        text_value = (
            text_value
            .replace("→", " - ")
            .replace("←", " - ")
            .replace("↔", " - ")
            .replace("<->", " - ")
            .replace("->", " - ")
            .replace("–", " - ")
            .replace("—", " - ")
        )

        text_value = re.sub(r"\s+", " ", text_value).strip()

        if " - " not in text_value:
            continue

        left, right = text_value.split(" - ", 1)

        right = re.split(
            r"\s+-\s+(?:AID|ID|BW|bis|bis vor:)",
            right,
            flags=re.IGNORECASE,
        )[0]

        left = final_v6_clean_endpoint(left)
        right = final_v6_clean_endpoint(right)

        if not final_v6_endpoint_is_clean(left) or not final_v6_endpoint_is_clean(right):
            continue

        left_key = final_v6_norm_key(left)
        right_key = final_v6_norm_key(right)

        if not left_key or not right_key or left_key == right_key:
            continue

        sorted_keys = sorted([left_key, right_key])
        pair_key = f"{road_id.casefold()}__{sorted_keys[0]}__{sorted_keys[1]}"

        if left_key <= right_key:
            pair_label = f"{left} ↔ {right}"
        else:
            pair_label = f"{right} ↔ {left}"

        direction_text = f"{left} → {right}"

        return pair_key, pair_label, direction_text, True

    fallback_title = final_v6_text(row.get("event_title_display", row.get("title", "")))
    fallback_key = f"{road_id.casefold()}__fallback__{final_v6_norm_key(fallback_title)}"

    return fallback_key, "", "", False


def final_event_object_lifecycle_source(label, window_df):
    today = pd.Timestamp.now().normalize()

    def choose_dt(df, candidates):
        for col in candidates:
            if col in df.columns:
                return final_v6_to_naive_datetime(df[col])
        return pd.Series(pd.NaT, index=df.index)

    def first_value(row, candidates, default="—"):
        for col in candidates:
            if col in row.index and not final_v6_is_blank(row.get(col)):
                return row.get(col)
        return default

    is_roadwork = label.lower().startswith("roadwork")

    if is_roadwork:
        source = globals().get("scope_roadworks", pd.DataFrame()).copy()
        start_candidates = [
            "event_start_at", "description_begin_at", "api_start_at",
            "phase_start_at", "start_at", "start_timestamp", "start_date",
        ]
        end_candidates = [
            "event_end_at", "description_end_at", "overall_measure_end_date",
            "overall_project_end_date", "phase_end_at", "end_at", "end_timestamp", "end_date",
        ]

        def group_func(row):
            classifier = globals().get("classify_roadwork_dashboard_type")
            if classifier:
                try:
                    return classifier(row)
                except Exception:
                    pass

            row_text = " ".join([final_v6_text(row.get(c)).lower() for c in row.index])
            if "warnkegel" in row_text or "cone" in row_text or "short" in row_text:
                return "Short-term roadworks"
            return "Long-term roadworks"

    else:
        source = globals().get("scope_closures", pd.DataFrame()).copy()
        start_candidates = [
            "event_start_at", "api_start_at", "description_begin_at",
            "window_start_at", "start_at", "start_timestamp", "start_date",
        ]
        end_candidates = [
            "event_end_at", "api_end_at", "description_end_at",
            "window_end_at", "end_at", "end_timestamp", "end_date",
        ]

        def group_func(row):
            classifier = globals().get("classify_closure_dashboard_group")
            if classifier:
                try:
                    return classifier(row)
                except Exception:
                    pass

            row_text = " ".join([final_v6_text(row.get(c)).lower() for c in row.index])
            if "mainline" in row_text or "both_directions" in row_text or "directional" in row_text:
                return "Main Highway Corridor"
            if "connection" in row_text or "interchange" in row_text or "motorway" in row_text:
                return "Interchange Connections"
            if "ramp" in row_text or "entry" in row_text or "exit" in row_text or "access" in row_text:
                return "Local Town Ramps"
            return "Other / Unclassified"

    if source is None or source.empty:
        return pd.DataFrame()

    out = source.copy()
    out["timeline_start_dt"] = choose_dt(out, start_candidates)
    out["timeline_end_dt"] = choose_dt(out, end_candidates)
    out["event_group"] = out.apply(group_func, axis=1)
    out["road_id_display"] = out.apply(lambda r: first_value(r, ["road_id"], "—"), axis=1)
    out["event_title_display"] = out.apply(
        lambda r: first_value(r, ["title", "display_name", "subtitle", "identifier"], "Untitled event"),
        axis=1,
    )

    out = out[out["timeline_start_dt"].notna()].copy()

    if out.empty:
        return out

    def status_func(row):
        start = row.get("timeline_start_dt")
        end = row.get("timeline_end_dt")

        if pd.isna(start):
            return "Unknown timing"

        if pd.notna(end) and end < today:
            return "Ended before today"

        if start <= today and pd.notna(end) and end >= today:
            return "Started before today and still running"

        if start > today:
            return "Future planned"

        if (not is_roadwork) and start <= today and pd.isna(end):
            return "Past-started / open-ended"

        return "Unknown timing"

    out["lifecycle_status"] = out.apply(status_func, axis=1)
    out["duration_days"] = (
        out["timeline_end_dt"] - out["timeline_start_dt"]
    ).dt.total_seconds() / 86400
    out["duration_days"] = out["duration_days"].clip(lower=0)
    out["remaining_days"] = (
        out["timeline_end_dt"] - today
    ).dt.total_seconds() / 86400

    out["runs_one_year_ahead"] = (
        (out["lifecycle_status"] == "Started before today and still running")
        & (out["remaining_days"] >= 365)
    )

    pair_parts = out.apply(final_v6_extract_route_pair, axis=1, result_type="expand")
    pair_parts.columns = [
        "direction_pair_key",
        "direction_pair_label",
        "direction_text",
        "has_clean_route_pair",
    ]

    out["direction_pair_key"] = pair_parts["direction_pair_key"]
    out["direction_pair_label"] = pair_parts["direction_pair_label"]
    out["direction_text"] = pair_parts["direction_text"]
    out["has_clean_route_pair"] = pair_parts["has_clean_route_pair"].astype(bool)

    return out


def final_v6_group_direction_pairs(long_running):
    if long_running is None or long_running.empty:
        return pd.DataFrame()

    df = long_running.copy()
    df = df[df["has_clean_route_pair"] == True].copy()

    if df.empty:
        return pd.DataFrame()

    grouped = (
        df.groupby(
            ["direction_pair_key", "direction_pair_label", "road_id_display", "event_group"],
            dropna=False,
        )
        .agg(
            first_start=("timeline_start_dt", "min"),
            latest_end=("timeline_end_dt", "max"),
            max_duration_days=("duration_days", "max"),
            max_remaining_days=("remaining_days", "max"),
            runs_one_year_ahead=("runs_one_year_ahead", "max"),
            directions=("direction_text", lambda x: " | ".join(sorted(set([str(v) for v in x if str(v).strip() and str(v) != "None"]))[:3])),
            record_count=("direction_text", "size"),
        )
        .reset_index()
    )

    grouped["duration_years"] = grouped["max_duration_days"] / 365.25
    grouped["remaining_years"] = grouped["max_remaining_days"] / 365.25

    grouped["display_label"] = (
        grouped["road_id_display"].astype(str)
        + " | "
        + grouped["event_group"].astype(str)
        + " | "
        + grouped["direction_pair_label"].astype(str)
    )

    return grouped


def final_render_schedule_patterns(window_df, label):
    detail = final_event_object_lifecycle_source(label, window_df)
    is_roadwork = label.lower().startswith("roadwork")

    st.markdown(f"### {label} lifecycle intelligence")

    if detail is None or detail.empty:
        st.info(f"No {label.lower()} event timeline records available for this scope.")
        return

    if is_roadwork:
        valid_lifecycle = [
            "Ended before today",
            "Started before today and still running",
            "Future planned",
        ]
    else:
        valid_lifecycle = [
            "Ended before today",
            "Started before today and still running",
            "Past-started / open-ended",
            "Future planned",
        ]

    ended_count = int((detail["lifecycle_status"] == "Ended before today").sum())
    active_count = int((detail["lifecycle_status"] == "Started before today and still running").sum())
    future_count = int((detail["lifecycle_status"] == "Future planned").sum())
    open_ended_count = int((detail["lifecycle_status"] == "Past-started / open-ended").sum())
    long_ahead_count = int(detail["runs_one_year_ahead"].sum())

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.metric("Ended before today", ended_count)

    with c2:
        st.metric("Started before today & still running", active_count)

    with c3:
        if is_roadwork:
            st.metric("Running 1+ year ahead", long_ahead_count)
        else:
            st.metric("Past-started / open-ended", open_ended_count)

    with c4:
        st.metric("Future planned", future_count)

    st.markdown(
        """
        <div class="clean-insight-card">
            <b>Timeline logic:</b>
            records are grouped by their start and end dates. “Still running” means the record started before today
            and its end date is today or later in the available data. For closures, “Past-started / open-ended”
            means the closure started before today but does not have a clean usable end date in the fields used here.
        </div>
        """,
        unsafe_allow_html=True,
    )

    view_choice = st.radio(
        "Timeline view",
        ["Lifecycle insight", "Long-running records", "Hour-of-day pattern", "Weekday pattern"],
        horizontal=True,
        key=f"{label.lower().replace(' ', '_')}_object_lifecycle_view_v6",
    )

    if view_choice == "Lifecycle insight":
        lifecycle_agg = (
            detail[detail["lifecycle_status"].isin(valid_lifecycle)]
            .groupby(["lifecycle_status", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "event_records"})
        )

        fig_lifecycle = px.bar(
            lifecycle_agg,
            x="lifecycle_status",
            y="event_records",
            color="event_group",
            barmode="group",
            category_orders={"lifecycle_status": valid_lifecycle},
            title=f"{label}: event lifecycle status",
            labels={
                "lifecycle_status": "Lifecycle status",
                "event_records": "Event records",
                "event_group": "Event group",
            },
        )

        fig_lifecycle.update_traces(
            texttemplate="%{y}",
            textposition="outside",
            textfont=dict(size=15, color="#ffffff", family="Arial Black"),
            cliponaxis=False,
        )

        fig_lifecycle.update_layout(
            height=460,
            margin=dict(l=20, r=20, t=60, b=70),
            legend_title_text="Event group",
            xaxis_tickangle=-15,
        )

        st.plotly_chart(fig_lifecycle, use_container_width=True)

    elif view_choice == "Long-running records":
        long_running = detail[
            detail["lifecycle_status"] == "Started before today and still running"
        ].copy()

        if long_running.empty:
            st.info("No past-started running records found for this selected scope.")
        else:
            grouped = final_v6_group_direction_pairs(long_running)

            if grouped.empty:
                st.info(
                    "No clean route-pair labels are available for the long-running records in this selected scope. "
                    "Messy raw descriptions were hidden from this visual."
                )
            else:
                grouped = grouped.sort_values(
                    ["runs_one_year_ahead", "max_duration_days", "first_start"],
                    ascending=[False, False, True],
                ).head(15)

                fig_long = px.bar(
                    grouped.sort_values("duration_years", ascending=True),
                    x="duration_years",
                    y="display_label",
                    orientation="h",
                    color="event_group",
                    title=f"{label}: longest past-started route sections still running",
                    labels={
                        "duration_years": "Total timeline length in years",
                        "display_label": "",
                        "event_group": "Event group",
                    },
                    hover_data={
                        "directions": True,
                        "record_count": True,
                        "first_start": True,
                        "latest_end": True,
                        "max_duration_days": ":.0f",
                        "duration_years": ":.1f",
                    },
                )

                fig_long.update_traces(
                    texttemplate="%{x:.1f} years",
                    textposition="outside",
                    textfont=dict(size=13, color="#ffffff"),
                    cliponaxis=False,
                )

                fig_long.update_layout(
                    height=580,
                    margin=dict(l=20, r=160, t=60, b=35),
                    showlegend=False,
                    xaxis_title="Total timeline length in years",
                )

                st.plotly_chart(fig_long, use_container_width=True)

                table_df = grouped.copy()
                table_df["first_start"] = pd.to_datetime(table_df["first_start"], errors="coerce").dt.strftime("%Y-%m-%d")
                table_df["latest_end"] = pd.to_datetime(table_df["latest_end"], errors="coerce").dt.strftime("%Y-%m-%d")
                table_df["duration_years"] = table_df["duration_years"].round(1)
                table_df["remaining_years"] = table_df["remaining_years"].round(1)

                display_cols = [
                    "road_id_display",
                    "event_group",
                    "direction_pair_label",
                    "directions",
                    "record_count",
                    "first_start",
                    "latest_end",
                    "duration_years",
                    "remaining_years",
                    "runs_one_year_ahead",
                ]

                st.dataframe(
                    table_df[display_cols],
                    use_container_width=True,
                    hide_index=True,
                    height=320,
                )

                st.caption(
                    "Reverse directions are collapsed into one route-pair row. "
                    "Records without a clean route pair are hidden from this visual."
                )

    elif view_choice == "Hour-of-day pattern":
        plot_df = detail.copy()
        plot_df["hour_of_day"] = plot_df["timeline_start_dt"].dt.hour

        hour_agg = (
            plot_df.groupby(["hour_of_day", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "event_records"})
            .sort_values("hour_of_day")
        )

        fig_hour = px.bar(
            hour_agg,
            x="hour_of_day",
            y="event_records",
            color="event_group",
            barmode="group",
            title=f"{label}: event start pattern by hour of day",
            labels={
                "hour_of_day": "Hour of day",
                "event_records": "Event records",
                "event_group": "Event group",
            },
        )

        fig_hour.update_xaxes(dtick=1)
        fig_hour.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_hour, use_container_width=True)

    else:
        plot_df = detail.copy()
        plot_df["weekday"] = plot_df["timeline_start_dt"].dt.day_name()

        weekday_order = [
            "Monday", "Tuesday", "Wednesday", "Thursday",
            "Friday", "Saturday", "Sunday",
        ]

        weekday_agg = (
            plot_df.groupby(["weekday", "event_group"], as_index=False)
            .size()
            .rename(columns={"size": "event_records"})
        )

        fig_weekday = px.bar(
            weekday_agg,
            x="weekday",
            y="event_records",
            color="event_group",
            barmode="group",
            category_orders={"weekday": weekday_order},
            title=f"{label}: event start pattern by weekday",
            labels={
                "weekday": "Weekday",
                "event_records": "Event records",
                "event_group": "Event group",
            },
        )

        fig_weekday.update_traces(
            texttemplate="%{y}",
            textposition="outside",
            cliponaxis=False,
        )

        fig_weekday.update_layout(
            height=430,
            margin=dict(l=20, r=20, t=60, b=20),
            legend_title_text="Event group",
        )

        st.plotly_chart(fig_weekday, use_container_width=True)


def render_window_pattern_deep_dive(window_df, time_status, label):
    final_render_schedule_patterns(window_df, label)


with tab1:
    st.markdown(
        """
        <div class="story-box">
            <h3>Network planning overview</h3>
            <p>
                This page gives the pre-planning picture before a road or route decision:
                what disruption pressure exists, what support infrastructure exists, and which Autobahn roads need attention first.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    page_roads = ["All roads"]

    if not corridor_df.empty and "road_id" in corridor_df.columns:
        page_roads += sorted(corridor_df["road_id"].dropna().astype(str).unique().tolist())
    elif not event_df.empty and "road_id" in event_df.columns:
        page_roads += sorted(event_df["road_id"].dropna().astype(str).unique().tolist())

    f1, f2, f3, f4 = st.columns([1.1, 1.1, 1.1, 1.1])

    with f1:
        network_road_scope = st.selectbox(
            "Road scope",
            page_roads,
            index=0,
            help="Use All roads for the national view, or select one Autobahn road such as A3, A7 or A100.",
        )

    with f2:
        event_view_choice = st.selectbox(
            "Event intelligence view",
            ["Roadworks", "Closures", "Warnings"],
            index=0,
            help="Roadworks and closures use schedule windows. Warnings use persistence logic because they do not provide clean end dates.",
        )

    with f3:
        infrastructure_view_choice = st.selectbox(
            "Infrastructure view",
            ["Charging stations", "Lorry parking"],
            index=0,
            help="Switch between charging support and lorry parking support.",
        )

    with f4:
        time_status_choice = st.selectbox(
            "Window time status",
            ["All", "Active now", "Starting within 24h", "Future scheduled"],
            index=0,
            help="Applies to critical/high window KPI and roadwork/closure timeline scheduler, not to all event KPI cards.",
        )

    scope_label = "Germany-wide Autobahn network" if network_road_scope == "All roads" else network_road_scope

    scope_events = filter_by_road(event_df, network_road_scope)
    scope_windows = filter_by_road(windows_df, network_road_scope)
    scope_roadworks = filter_by_road(prep_roadworks_df, network_road_scope)
    scope_roadwork_windows = filter_by_road(prep_roadwork_windows_df, network_road_scope)
    scope_closures = filter_by_road(prep_closures_df, network_road_scope)
    scope_closure_windows = filter_by_road(prep_closure_windows_df, network_road_scope)
    scope_parking = filter_by_road(prep_parking_df, network_road_scope)
    scope_charging = filter_by_road(prep_charging_df, network_road_scope)

    if network_road_scope == "All roads":
        scope_warning_persistence = warning_persistence_df.copy()
    else:
        scope_warning_persistence = (
            warning_persistence_df[warning_persistence_df["road_id"].astype(str) == str(network_road_scope)].copy()
            if not warning_persistence_df.empty and "road_id" in warning_persistence_df.columns
            else pd.DataFrame()
        )

    summary = get_scope_summary(overview, corridor_df, network_road_scope)

    active_roadworks_count = count_active_latest_events(scope_events, "roadwork", fallback_value=summary["roadworks"])
    active_closures_count = count_active_latest_events(scope_events, "closure", fallback_value=summary["closures"])
    active_warnings_count = count_active_latest_events(scope_events, "warning", fallback_value=summary["warnings"])

    filtered_windows = apply_time_status_to_windows(scope_windows, time_status_choice)

    if not filtered_windows.empty and "window_pressure_bucket" in filtered_windows.columns:
        critical_high_windows = int(
            filtered_windows["window_pressure_bucket"]
            .astype(str)
            .str.contains("critical|high", case=False, na=False)
            .sum()
        )
    else:
        critical_high_windows = summary["critical_high_windows"]

    risk_events_total = active_roadworks_count + active_closures_count + active_warnings_count

    if network_road_scope == "All roads":
        scope_context_sentence = (
            f'For the national view, <b>{summary["top_risk_road"]}</b> is flagged as the highest-pressure road, '
            f'and <b>{summary["top_gap_road"]}</b> is flagged for high risk with low visible support.'
        )
    else:
        scope_context_sentence = (
            f'This road is filtered directly, so the evidence below focuses only on <b>{network_road_scope}</b>: '
            f'current risk load, timing pressure, and visible support readiness.'
        )


    st.markdown(
        f"""
        <div style="
            background:#0f172a;
            color:white;
            border-radius:20px;
            padding:22px 26px;
            margin:16px 0 22px 0;
            border-left:6px solid #38bdf8;
            box-shadow:0 10px 28px rgba(0,0,0,0.25);
        ">
            <div style="font-size:12px;text-transform:uppercase;letter-spacing:0.08em;color:#94a3b8;font-weight:800;">
                Current planning scope
            </div>
            <div style="font-size:26px;font-weight:900;margin-top:8px;line-height:1.25;">
                {scope_label}
            </div>
            <div style="font-size:15px;color:#d1d5db;margin-top:10px;line-height:1.55;">
                This scope contains <b>{safe_num(risk_events_total)}</b> latest freight-risk objects,
                <b>{safe_num(summary["support_assets"])}</b> visible support assets,
                <b>{safe_num(summary["parking_spaces"])}</b> lorry parking spaces, and
                <b>{safe_num(summary["charging_points"])}</b> charging points.
                {scope_context_sentence}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )



    c1, c2, c3, c4 = st.columns(4)

    with c1:
        kpi_card("Freight risk events", safe_num(risk_events_total), "Latest roadworks + closures + warnings")
    with c2:
        kpi_card("Latest roadwork objects", safe_num(active_roadworks_count), "Roadwork objects visible in the latest event layer")
    with c3:
        kpi_card("Latest closure objects", safe_num(active_closures_count), "Closure objects visible in the latest event layer")
    with c4:
        kpi_card("Latest warning objects", safe_num(active_warnings_count), "Warning objects visible in the latest event layer")

    c5, c6, c7, c8 = st.columns(4)

    with c5:
        kpi_card("Support assets", safe_num(summary["support_assets"]), "Lorry parking + charging stations")
    with c6:
        kpi_card("Lorry parking spaces", safe_num(summary["parking_spaces"]), "Visible parking capacity")
    with c7:
        kpi_card("Charging points", safe_num(summary["charging_points"]), "Visible charging connectors/points")
    with c8:
        kpi_card("Critical / high windows", safe_num(critical_high_windows), f"Window status: {time_status_choice}")

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

    st.markdown(f"## Event intelligence: {event_view_choice}")

    if event_view_choice == "Roadworks":


            


            # ROADWORK_COMBINED_SUMMARY_V3



            st.markdown("### Roadwork class summary")




            st.caption(



                "One simple chart replaces the donut and separate average-duration chart. "



                "The bar shows roadwork volume; the label shows count, share and average duration in days."



            )




            rw_class_source = scope_roadworks.copy() if "scope_roadworks" in locals() else pd.DataFrame()




            if rw_class_source.empty:



                st.info("No roadwork objects available for the selected scope.")



            else:



                def rw_v3_blank(value):



                    try:



                        if pd.isna(value):



                            return True



                    except Exception:



                        pass



                    return str(value).strip() in ["", "nan", "None", "NaT", "<NA>"]




                def rw_v3_text(value):



                    return "" if rw_v3_blank(value) else str(value)




                def rw_v3_to_naive_datetime(series):



                    s = pd.to_datetime(series, errors="coerce", utc=True)



                    try:



                        return s.dt.tz_convert(None)



                    except Exception:



                        try:



                            return s.dt.tz_localize(None)



                        except Exception:



                            return pd.to_datetime(series, errors="coerce")




                def rw_v3_first_dt(df, candidates):



                    for col in candidates:



                        if col in df.columns:



                            return rw_v3_to_naive_datetime(df[col])



                    return pd.Series(pd.NaT, index=df.index)




                def rw_v3_classify(row):



                    for col in ["roadwork_dashboard_class", "roadwork_type", "event_group"]:



                        if col in row.index and not rw_v3_blank(row.get(col)):



                            value_low = rw_v3_text(row.get(col)).lower()



                            if "short" in value_low or "warnkegel" in value_low or "cone" in value_low:



                                return "Short-term roadworks"



                            if "long" in value_low or "123" in value_low:



                                return "Long-term roadworks"




                    classifier = globals().get("classify_roadwork_dashboard_type")



                    if classifier:



                        try:



                            return classifier(row)



                        except Exception:



                            pass




                    row_text = " ".join([rw_v3_text(row.get(c)).lower() for c in row.index])



                    if "warnkegel" in row_text or "cone" in row_text or "short" in row_text:



                        return "Short-term roadworks"



                    return "Long-term roadworks"




                rw_class_source["roadwork_class"] = rw_class_source.apply(rw_v3_classify, axis=1)




                rw_count_summary = (



                    rw_class_source["roadwork_class"]



                    .fillna("Unclassified roadworks")



                    .value_counts()



                    .rename_axis("roadwork_class")



                    .reset_index(name="object_count")



                )




                rw_total = int(rw_count_summary["object_count"].sum())



                rw_count_summary["share_pct"] = (



                    rw_count_summary["object_count"] / rw_total * 100



                ).round(1) if rw_total else 0




                # Long-term average: parent roadwork event span.



                parent_duration = rw_class_source.copy()



                parent_duration["start_dt"] = rw_v3_first_dt(



                    parent_duration,



                    [



                        "event_start_at",



                        "description_begin_at",



                        "api_start_at",



                        "phase_start_at",



                        "start_at",



                        "start_timestamp",



                        "start_date",



                    ],



                )



                parent_duration["end_dt"] = rw_v3_first_dt(



                    parent_duration,



                    [



                        "event_end_at",



                        "description_end_at",



                        "overall_measure_end_date",



                        "overall_project_end_date",



                        "phase_end_at",



                        "end_at",



                        "end_timestamp",



                        "end_date",



                    ],



                )



                parent_duration["duration_days"] = (



                    parent_duration["end_dt"] - parent_duration["start_dt"]



                ).dt.total_seconds() / 86400



                parent_duration["duration_days"] = parent_duration["duration_days"].clip(lower=0)




                long_avg_df = (



                    parent_duration[



                        (parent_duration["roadwork_class"] == "Long-term roadworks")



                        & parent_duration["duration_days"].notna()



                    ]



                    .groupby("roadwork_class", as_index=False)["duration_days"]



                    .mean()



                    .rename(columns={"duration_days": "avg_duration_days"})



                )




                # Short-term average: schedule-window duration where available.



                try:



                    short_detail = final_prepare_roadwork_schedule(scope_roadwork_windows)



                except Exception:



                    short_detail = pd.DataFrame()




                if short_detail is not None and not short_detail.empty:



                    short_detail = short_detail.copy()



                    short_detail["window_start_dt"] = rw_v3_to_naive_datetime(short_detail["window_start_dt"])



                    short_detail["window_end_dt"] = rw_v3_to_naive_datetime(short_detail["window_end_dt"])



                    short_detail["duration_days"] = (



                        short_detail["window_end_dt"] - short_detail["window_start_dt"]



                    ).dt.total_seconds() / 86400



                    short_detail["duration_days"] = short_detail["duration_days"].clip(lower=0)




                    if "event_group" in short_detail.columns:



                        short_detail = short_detail[



                            short_detail["event_group"].astype(str).str.contains("Short", case=False, na=False)



                        ].copy()




                    short_avg_df = pd.DataFrame({



                        "roadwork_class": ["Short-term roadworks"],



                        "avg_duration_days": [short_detail["duration_days"].dropna().mean() if not short_detail.empty else None],



                    })



                else:



                    short_avg_df = pd.DataFrame(columns=["roadwork_class", "avg_duration_days"])




                duration_summary = pd.concat([long_avg_df, short_avg_df], ignore_index=True)



                duration_summary = duration_summary.dropna(subset=["avg_duration_days"])




                rw_summary = rw_count_summary.merge(duration_summary, on="roadwork_class", how="left")



                rw_summary["avg_duration_days"] = pd.to_numeric(rw_summary["avg_duration_days"], errors="coerce").round(0)




                def rw_v3_label(row):



                    avg_value = row.get("avg_duration_days")



                    if pd.notna(avg_value):



                        avg_text = f"avg {int(avg_value)} days"



                    else:



                        avg_text = "avg not available"



                    return f"{int(row['object_count'])} objects | {row['share_pct']}% | {avg_text}"




                rw_summary["chart_label"] = rw_summary.apply(rw_v3_label, axis=1)



                rw_summary = rw_summary.sort_values("object_count", ascending=True)




                fig_rw_combined = px.bar(



                    rw_summary,



                    x="object_count",



                    y="roadwork_class",



                    orientation="h",



                    color="roadwork_class",



                    text="chart_label",



                    title="Roadwork classes: count, share and average duration",



                    labels={



                        "object_count": "Roadwork objects",



                        "roadwork_class": "",



                    },



                )




                fig_rw_combined.update_traces(



                    textposition="inside",



                    insidetextanchor="middle",



                    cliponaxis=False,



                    textfont=dict(size=15, color="#ffffff", family="Arial Black"),



                )




                fig_rw_combined.update_layout(



                    height=430,



                    showlegend=False,



                    margin=dict(l=20, r=40, t=60, b=35),



                    xaxis_title="Roadwork objects",



                    yaxis_title="",



                )




                st.plotly_chart(fig_rw_combined, use_container_width=True)




            render_window_pattern_deep_dive(
                scope_roadwork_windows,
                time_status_choice,
                "Roadwork",
            )
    elif event_view_choice == "Closures":
        cl1, cl2 = st.columns([1, 1])

        with cl1:
            section_header(
                "Closure network impact split",
                "Closure records grouped into business-readable freight infrastructure impact types.",
            )

            cl_profile = closure_impact_profile(scope_closures, scope_events)

            if not cl_profile.empty:
                fig_cl = px.pie(
                    cl_profile,
                    names="closure_group",
                    values="count",
                    hole=0.55,
                    title="Closure impact distribution",
                )
                fig_cl.update_traces(textinfo="label+percent+value")
                fig_cl.update_layout(height=430, margin=dict(l=20, r=20, t=60, b=20))

                # CLOSURE_DONUT_LABEL_ENHANCEMENT_V2
                try:
                    fig_cl.update_traces(
                        textinfo="label+value+percent",
                        textposition="inside",
                        insidetextorientation="radial",
                        textfont=dict(size=14, color="#ffffff", family="Arial Black"),
                        marker=dict(line=dict(color="#111827", width=2)),
                    )
                    fig_cl.update_layout(
                        uniformtext_minsize=12,
                        uniformtext_mode="show",
                        legend=dict(font=dict(size=14, color="#ffffff")),
                        height=430,
                        margin=dict(l=20, r=20, t=60, b=20),
                    )
                except Exception:
                    pass

                st.plotly_chart(fig_cl, use_container_width=True)
            else:
                st.info("No closure impact profile available for this scope.")

        with cl2:
            section_header(
                "Closure group meaning",
                "How detailed closure patterns are simplified for freight planning.",
            )

            st.markdown(
                '<div class="section-card">'
                '<b>Main Highway Corridor</b><br>'
                'Closures on the main Autobahn carriageway. This group includes mainline closures, directional carriageway closures, and both-direction full closures. These are highest concern because they affect through-freight traffic on the motorway itself.<br><br>'
                '<b>Interchange Connections</b><br>'
                'Closures around motorway links and junction connections. This group includes interchange connectors, motorway-to-motorway links, and connection roads between Autobahn corridors. These matter when freight needs to switch from one corridor to another.<br><br>'
                '<b>Local Town Ramps</b><br>'
                'Closures on entry ramps, exit ramps and access roads. This group includes on-ramps, off-ramps, access roads and local interchange access. These mainly affect getting onto or leaving the Autobahn.'
                '</div>',
                unsafe_allow_html=True,
            )


            render_window_pattern_deep_dive(
                scope_closure_windows,
                time_status_choice,
                "Closure",
            )
    else:
        st.markdown(
            """
            <div class="clean-insight-card">
                <b>Warning logic:</b>
                warnings do not provide a clean end date like roadworks and closures.
                The left chart shows warnings visible in the latest event layer.
                The right chart shows warnings that appeared in more than one collected snapshot.
                This is a repeated-appearance signal, not proof of a delayed event.
            </div>
            """,
            unsafe_allow_html=True,
        )

        w1, w2 = st.columns([1, 1])

        with w1:
            section_header(
                "Active warning category split",
                "Warnings visible in the latest event surface.",
            )

            warning_active = scope_events[latest_event_mask(scope_events, "warning")].copy()

            if not warning_active.empty:
                cat_col = first_existing_col(
                    warning_active,
                    ["warning_category", "primary_category", "display_type", "object_type"],
                )

                if cat_col:
                    warning_cat = warning_active[cat_col].fillna("Unknown").astype(str).value_counts().reset_index()
                    warning_cat.columns = ["warning_category", "warnings"]

                    fig_warning = px.bar(
                        warning_cat,
                        x="warnings",
                        y="warning_category",
                        orientation="h",
                        title="Active/latest warnings by category",
                        labels={
                            "warnings": "Warnings",
                            "warning_category": "Warning category",
                        },
                    )
                    fig_warning.update_layout(
                        height=430,
                        yaxis={"categoryorder": "total ascending"},
                        margin=dict(l=20, r=20, t=60, b=20),
                    )
                    st.plotly_chart(fig_warning, use_container_width=True)
                else:
                    st.info("Warning category column is not available.")
            else:
                st.info("No active/latest warnings found for this scope.")

        with w2:
            section_header(
                "Repeated warning appearances by road and warning type",
                "Warnings that appeared in more than one collected snapshot, split by warning category.",
            )

            render_warning_persistence_by_category(scope_warning_persistence)

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

    st.markdown(f"## Infrastructure intelligence: {infrastructure_view_choice}")

    if infrastructure_view_choice == "Charging stations":
        i1, i2 = st.columns([1.25, 0.75])

        with i1:
            section_header(
                "Charging speed mix",
                "Charging support grouped by maximum available charging power in kW.",
            )

            charge_profile = charging_speed_profile(scope_charging, scope_events)

            if not charge_profile.empty:
                fig_charge = px.bar(
                    charge_profile,
                    x="stations",
                    y="charging_speed",
                    orientation="h",
                    text=charge_profile["share_pct"].round(1).astype(str) + "%",
                    hover_data=["charging_points", "avg_max_power_kw", "share_pct"],
                    title="Charging stations by speed category",
                    labels={
                        "stations": "Charging station locations",
                        "charging_speed": "Charging speed category",
                    },
                )
                fig_charge.update_layout(
                    height=430,
                    yaxis={"categoryorder": "total ascending"},
                    margin=dict(l=20, r=20, t=60, b=20),
                )
                st.plotly_chart(fig_charge, use_container_width=True)

                render_charging_infrastructure_insight(
                    scope_charging,
                    network_road_scope,
                )
            else:
                st.info("No charging speed data available for this scope.")

        with i2:
            st.markdown(
                """
                <div class="section-card">
                    <div class="kpi-label">Charging speed definition</div>
                    <div style="font-size:1rem;color:#111827;margin-top:10px;line-height:1.55;">
                        <b>Fast charging:</b> 150 kW or above<br>
                        <b>Medium charging:</b> 50–149 kW<br>
                        <b>Regular charging:</b> below 50 kW<br>
                        <b>Unknown:</b> missing maximum power value<br><br>
                        Charging category is based on <b>maximum available charging power in kW</b>.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    else:
        i1, i2 = st.columns([1.25, 0.75])

        with i1:
            section_header(
                "Lorry parking amenity availability",
                "Number of lorry parking locations where each amenity is visible in the data.",
            )

            amenity_df = parking_amenity_profile(scope_parking, scope_events)

            if not amenity_df.empty:
                fig_amenity = px.bar(
                    amenity_df,
                    x="locations",
                    y="amenity",
                    orientation="h",
                    title="Parking support amenities",
                    labels={
                        "locations": "Parking locations",
                        "amenity": "Amenity",
                    },
                )
                fig_amenity.update_layout(
                    height=430,
                    yaxis={"categoryorder": "total ascending"},
                    margin=dict(l=20, r=20, t=60, b=20),
                )
                st.plotly_chart(fig_amenity, use_container_width=True)

                render_parking_infrastructure_insight(
                    scope_parking,
                    network_road_scope,
                )
            else:
                st.info("No lorry parking amenity data available for this scope.")

        with i2:
            st.markdown(
                """
                <div class="section-card">
                    <div class="kpi-label">Why amenities matter</div>
                    <div style="font-size:1rem;color:#111827;margin-top:10px;line-height:1.55;">
                        Lorry parking count alone does not show support quality.
                        Amenities such as toilets, showers, food, fuel, DocStop and charging help indicate whether
                        a corridor has useful stop options for freight operations.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)


    st.markdown('<div class="section-divider"></div>', unsafe_allow_html=True)

    if network_road_scope == "All roads":
        st.markdown("## Why these roads are flagged")

        review_board_source = corridor_view if "corridor_view" in globals() and not corridor_view.empty else corridor_df
        review_board = build_priority_board(review_board_source)

        p1, p2 = st.columns([1.35, 0.65])

        with p1:
            section_header(
                "Freight priority review board",
                "Roads are ranked by disruption pressure, timing pressure and support-gap evidence.",
            )

            if not review_board.empty:
                fig_review = px.bar(
                    review_board,
                    x="review_sort_value",
                    y="road_id",
                    orientation="h",
                    text="review_priority",
                    custom_data=["review_priority", "why_flagged", "support_gap_signal", "support_readiness"],
                    title="Roads flagged for freight review",
                    labels={
                        "review_sort_value": "Review priority",
                        "road_id": "Autobahn road",
                    },
                )

                fig_review.update_traces(
                    textposition="inside",
                    cliponaxis=False,
                    hovertemplate=(
                        "<b>%{y}</b><br>"
                        "%{customdata[0]}<br>"
                        "%{customdata[1]}<br>"
                        "%{customdata[2]}<br>"
                        "%{customdata[3]}"
                        "<extra></extra>"
                    ),
                )

                fig_review.update_layout(
                    height=480,
                    showlegend=False,
                    xaxis_showticklabels=False,
                    xaxis_title="Longer bar = earlier review priority",
                    yaxis={"categoryorder": "total ascending"},
                    margin=dict(l=20, r=20, t=60, b=20),
                )


                # PRIORITY_REVIEW_BAR_COLOUR_PATCH_V7

                try:

                    def _priority_colour_from_label(value):

                        value_text = str(value).lower()

                

                        if "very high" in value_text:

                            return "#ef4444"  # red

                

                        if "high risk" in value_text and "low" in value_text and "support" in value_text:

                            return "#f97316"  # orange

                

                        if "high" in value_text:

                            return "#f59e0b"  # amber

                

                        if "lower" in value_text or "low" in value_text:

                            return "#22c55e"  # green

                

                        return "#38bdf8"  # blue fallback

                

                    for _trace in fig_review.data:

                        _text_values = getattr(_trace, "text", None)

                

                        if _text_values is None:

                            _trace.marker.color = "#38bdf8"

                        elif isinstance(_text_values, str):

                            _trace.marker.color = _priority_colour_from_label(_text_values)

                        else:

                            try:

                                _trace.marker.color = [

                                    _priority_colour_from_label(v)

                                    for v in list(_text_values)

                                ]

                            except Exception:

                                _trace.marker.color = "#38bdf8"

                

                        _trace.marker.line = dict(color="#0f172a", width=1)

                

                    fig_review.update_layout(showlegend=False)

                except Exception:

                    pass


                st.plotly_chart(
                    fig_review,
                    use_container_width=True,
                    config={"displayModeBar": False},
                )

                visible_cols = [
                    "road_id",
                    "review_priority",
                    "why_flagged",
                    "support_gap_signal",
                    "support_readiness",
                ]

                st.dataframe(
                    review_board[visible_cols].rename(
                        columns={
                            "road_id": "Road",
                            "review_priority": "Review signal",
                            "why_flagged": "Why it is flagged",
                            "support_gap_signal": "Support gap signal",
                            "support_readiness": "Visible support",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

            else:
                st.info("Priority review board is not available.")

        with p2:
            st.markdown(explanation_panel(), unsafe_allow_html=True)

        top_risk = overview.get("top_risk_corridor", "the top pressure road")
        top_gap = overview.get("top_gap_corridor", "the top support-gap road")

        st.markdown("### Suggested planning actions")

        a1, a2 = st.columns(2)

        with a1:
            st.markdown(
                planner_action_panel(
                    "Network-level action",
                    [
                        (
                            f"Start with {top_risk}",
                            "It currently has the highest combined freight-pressure signal in the network view.",
                        ),
                        (
                            f"Check {top_gap}",
                            "It has the clearest high-risk / low-support signal, so it deserves support-readiness review.",
                        ),
                    ],
                ),
                unsafe_allow_html=True,
            )

        with a2:
            st.markdown(
                planner_action_panel(
                    "How to use this in planning",
                    [
                        (
                            "Use this page for road prioritisation",
                            "It tells you which Autobahn roads deserve review before detailed route planning.",
                        ),
                        (
                            "Use Route Command Centre for A-to-B decisions",
                            "A high-priority road does not automatically mean a route is bad; route choice depends on origin, destination, detour limit and support preference.",
                        ),
                    ],
                ),
                unsafe_allow_html=True,
            )

    else:
        st.markdown(f"## Why {network_road_scope} is flagged this way")

        road_snapshot = road_priority_snapshot(corridor_df, network_road_scope)

        if road_snapshot:
            e1, e2, e3, e4 = st.columns(4)

            with e1:
                st.markdown(
                    priority_card(
                        "Risk load",
                        priority_int(road_snapshot["risk_events"]),
                        f'{priority_int(road_snapshot["roadworks"])} roadworks · {priority_int(road_snapshot["closures"])} closures · {priority_int(road_snapshot["warnings"])} warnings',
                    ),
                    unsafe_allow_html=True,
                )

            with e2:
                st.markdown(
                    priority_card(
                        "Timing pressure",
                        priority_int(road_snapshot["critical_high_windows"]),
                        f'Critical/high windows; {priority_int(road_snapshot["night_windows"])} night windows',
                    ),
                    unsafe_allow_html=True,
                )

            with e3:
                st.markdown(
                    priority_card(
                        "Visible support",
                        road_snapshot["support_readiness"],
                        f'{priority_int(road_snapshot["support_assets"])} support assets · {priority_int(road_snapshot["parking_spaces"])} lorry spaces · {priority_int(road_snapshot["charging_points"])} charging points',
                    ),
                    unsafe_allow_html=True,
                )

            with e4:
                st.markdown(
                    priority_card(
                        "Support gap",
                        road_snapshot["support_gap_signal"],
                        "Compares disruption pressure against visible support infrastructure.",
                    ),
                    unsafe_allow_html=True,
                )

            p1, p2 = st.columns([1.05, 0.95])

            with p1:
                explanation_rows = pd.DataFrame(
                    [
                        {
                            "Factor": "Review priority",
                            "Meaning": road_snapshot["review_priority"],
                            "Based on": "Risk events, closures, warnings and disruption-window pressure",
                        },
                        {
                            "Factor": "Support gap",
                            "Meaning": road_snapshot["support_gap_signal"],
                            "Based on": "Risk pressure compared with parking and charging support",
                        },
                        {
                            "Factor": "Visible support",
                            "Meaning": road_snapshot["support_readiness"],
                            "Based on": "Support assets, lorry spaces and charging points",
                        },
                        {
                            "Factor": "Route decision",
                            "Meaning": "Needs route-level check",
                            "Based on": "Origin, destination, route buffer, detour limit and selected preference",
                        },
                    ]
                )

                st.dataframe(explanation_rows, use_container_width=True, hide_index=True)

            with p2:
                st.markdown(
                    planner_action_panel(
                        f"Planning action for {network_road_scope}",
                        [
                            (
                                "Check current risk objects",
                                f'{network_road_scope} has {priority_int(road_snapshot["risk_events"])} risk objects in the latest view.',
                            ),
                            (
                                "Review timing pressure",
                                f'{network_road_scope} has {priority_int(road_snapshot["critical_high_windows"])} critical/high windows and {priority_int(road_snapshot["night_windows"])} night windows.',
                            ),
                            (
                                "Check support readiness",
                                f'The road shows: {road_snapshot["support_readiness"]}. The support-gap signal is: {road_snapshot["support_gap_signal"]}.',
                            ),
                            (
                                "Use Route Command Centre before final route choice",
                                "The road-level signal gives context, but final route recommendation depends on the actual origin and destination.",
                            ),
                        ],
                    ),
                    unsafe_allow_html=True,
                )

        else:
            st.info("No corridor evidence found for this selected road.")

    st.markdown(
        """
        <div class="clean-insight-card">
            <b>How to read this page:</b>
            priority bands are rule-based review signals, not probability predictions.
            A road marked as high priority is not automatically closed or unsafe.
            It simply has enough disruption pressure, timing pressure, or high-risk / low-support evidence to deserve planner attention before route selection.
        </div>
        """,
        unsafe_allow_html=True,
    )


def pressure_band_label(value):
    try:
        value = float(value)
    except Exception:
        return "Unknown"

    if value >= 85:
        return "Very high"
    if value >= 65:
        return "High"
    if value >= 40:
        return "Moderate"
    if value > 0:
        return "Low"
    return "None"


def support_band_label(value):
    try:
        value = float(value)
    except Exception:
        return "Unknown"

    if value >= 80:
        return "Strong"
    if value >= 50:
        return "Useful"
    if value > 0:
        return "Basic"
    return "No visible support"


def gap_band_label(value):
    try:
        value = float(value)
    except Exception:
        return "Unknown"

    if value >= 50:
        return "High uncovered pressure"
    if value >= 20:
        return "Watch gap"
    if value > 0:
        return "Minor gap"
    return "No visible gap"


def suitability_band_label(value):
    try:
        value = float(value)
    except Exception:
        return "Unknown"

    if value >= 80:
        return "Strong option"
    if value >= 65:
        return "Good option"
    if value >= 45:
        return "Trade-off option"
    return "Weak option"


def index_note(value, explanation):
    try:
        return f"Index {float(value):.0f} — {explanation}"
    except Exception:
        return explanation


# ============================================================
# TAB 2: ROAD INTELLIGENCE
# ============================================================

if False:  # ROAD_INTELLIGENCE_PAGE_DISABLED
    section_header(
        "Road Intelligence",
        "Road-level view of Autobahn risk, disruption timing, and support infrastructure. Use this page to inspect a specific Autobahn road such as A3, A7 or A9."
    )

    road_options = ["All roads"]

    if not corridor_view.empty and "road_id" in corridor_view.columns:
        road_options += sorted(corridor_view["road_id"].dropna().astype(str).unique().tolist())
    elif not event_view.empty and "road_id" in event_view.columns:
        road_options += sorted(event_view["road_id"].dropna().astype(str).unique().tolist())

    selected_road_for_page = st.selectbox(
        "Select Autobahn road",
        road_options,
        index=0,
        help="Choose one road to inspect its events, support infrastructure and upcoming disruption windows."
    )

    if selected_road_for_page == "All roads":
        road_corridor = corridor_view.copy()
        road_events = event_view.copy()
        road_windows = windows_view.copy()
        road_map = map_view.copy()
        selected_label = "Germany-wide Autobahn network"
    else:
        road_corridor = corridor_view[corridor_view["road_id"].astype(str) == selected_road_for_page].copy() if "road_id" in corridor_view.columns else pd.DataFrame()
        road_events = event_view[event_view["road_id"].astype(str) == selected_road_for_page].copy() if "road_id" in event_view.columns else pd.DataFrame()
        road_windows = windows_view[windows_view["road_id"].astype(str) == selected_road_for_page].copy() if "road_id" in windows_view.columns else pd.DataFrame()
        road_map = map_view[map_view["road_id"].astype(str) == selected_road_for_page].copy() if "road_id" in map_view.columns else pd.DataFrame()
        selected_label = selected_road_for_page

    st.markdown(
        f"""
        <div style="
            background:#0f172a;
            color:white;
            border-radius:20px;
            padding:20px 24px;
            margin:14px 0 20px 0;
            border-left:6px solid #38bdf8;
            box-shadow:0 10px 26px rgba(0,0,0,0.24);
        ">
            <div style="font-size:12px;text-transform:uppercase;letter-spacing:0.08em;color:#94a3b8;font-weight:800;">
                Road intelligence focus
            </div>
            <div style="font-size:25px;font-weight:900;margin-top:7px;">
                {selected_label}
            </div>
            <div style="font-size:14px;color:#cbd5e1;margin-top:8px;">
                This view connects current road events, upcoming disruption windows and support infrastructure into one road-level operational picture.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ------------------------------------------------------------
    # Road-level KPI cards
    # ------------------------------------------------------------

    if "object_type" in road_events.columns:
        roadwork_count = road_events[road_events["object_type"].astype(str).str.contains("roadwork", case=False, na=False)].shape[0]
        closure_count = road_events[road_events["object_type"].astype(str).str.contains("closure", case=False, na=False)].shape[0]
        warning_count = road_events[road_events["object_type"].astype(str).str.contains("warning", case=False, na=False)].shape[0]
        lorry_count = road_events[road_events["object_type"].astype(str).str.contains("lorry|parking", case=False, na=False)].shape[0]
        charging_count = road_events[road_events["object_type"].astype(str).str.contains("charging", case=False, na=False)].shape[0]
    else:
        roadwork_count = closure_count = warning_count = lorry_count = charging_count = 0

    risk_objects = roadwork_count + closure_count + warning_count
    support_objects = lorry_count + charging_count

    upcoming_windows = len(road_windows)
    night_windows = road_windows[road_windows["is_night_window"] == True].shape[0] if "is_night_window" in road_windows.columns else 0
    cross_midnight_windows = road_windows[road_windows["crosses_midnight"] == True].shape[0] if "crosses_midnight" in road_windows.columns else 0
    high_pressure_windows = (
        road_windows["window_pressure_bucket"].astype(str).str.contains("critical|high", case=False, na=False).sum()
        if "window_pressure_bucket" in road_windows.columns
        else 0
    )

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        kpi_card("Risk events", safe_num(risk_objects), "Roadworks, closures and warnings")
    with c2:
        kpi_card("Support assets", safe_num(support_objects), "Parking and charging assets")
    with c3:
        kpi_card("Upcoming windows", safe_num(upcoming_windows), "Scheduled disruption windows")
    with c4:
        kpi_card("High-pressure windows", safe_num(high_pressure_windows), "Critical/high planning pressure")

    c5, c6, c7, c8 = st.columns(4)

    with c5:
        kpi_card("Roadworks", safe_num(roadwork_count), "Construction and work zones")
    with c6:
        kpi_card("Closures", safe_num(closure_count), "Access or mainline restrictions")
    with c7:
        kpi_card("Lorry parking", safe_num(lorry_count), "Parking support assets")
    with c8:
        kpi_card("Charging stations", safe_num(charging_count), "Charging support assets")

    # ------------------------------------------------------------
    # Selected road score profile
    # ------------------------------------------------------------

    if selected_road_for_page != "All roads" and not road_corridor.empty:
        score_row = road_corridor.iloc[0]

        s1, s2, s3, s4 = st.columns(4)

        with s1:
            latest_event_index = float(score_row.get("latest_event_risk_score", 0))
            kpi_card(
                "Current event pressure",
                pressure_band_label(latest_event_index),
                index_note(latest_event_index, "latest roadwork, warning and closure pressure"),
            )
        with s2:
            schedule_index = float(score_row.get("schedule_pressure_score", 0))
            kpi_card(
                "Schedule pressure",
                pressure_band_label(schedule_index),
                index_note(schedule_index, "upcoming windows, night and cross-midnight timing pressure"),
            )
        with s3:
            support_index = float(score_row.get("support_shield_score", 0))
            kpi_card(
                "Support coverage",
                support_band_label(support_index),
                index_note(support_index, "visible parking and charging support strength"),
            )
        with s4:
            gap_index = float(score_row.get("risk_support_gap_score", 0))
            kpi_card(
                "Uncovered pressure",
                gap_band_label(gap_index),
                index_note(gap_index, "calculated risk pressure not covered by visible support"),
            )

    # ------------------------------------------------------------
    # Road intelligence visuals
    # ------------------------------------------------------------

    st.markdown(
        """
        <div style="
            background:#0f172a;
            border-left:5px solid #38bdf8;
            border-radius:14px;
            padding:15px 18px;
            margin:18px 0;
            color:#e5e7eb;
        ">
            <b>How to read the indexes:</b>
            Pressure and support indexes are rule-based decision indicators, not percentages and not predictions.
            A value near 100 means the road is at the top end of the project scoring rules, not that risk or support is perfect.
            The readable labels such as Very high, Strong, or No visible gap should be used first.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("## What is driving the road pressure?")

    v1, v2 = st.columns(2)

    with v1:
        if not road_events.empty and "object_type" in road_events.columns:
            object_mix = (
                road_events["object_type"]
                .fillna("unknown")
                .value_counts()
                .reset_index()
            )
            object_mix.columns = ["object_type", "count"]

            fig_mix = px.bar(
                object_mix,
                x="count",
                y="object_type",
                orientation="h",
                title="Event and support object mix",
                color="object_type",
                color_discrete_sequence=COLORBLIND_PALETTE,
            )
            fig_mix.update_layout(
                height=430,
                yaxis={"categoryorder": "total ascending"},
                showlegend=False,
                margin=dict(l=20, r=20, t=60, b=20),
            )
            st.plotly_chart(fig_mix, use_container_width=True)
        else:
            st.info("No object mix data available for the selected road.")

    with v2:
        if not road_windows.empty and "planning_horizon_bucket" in road_windows.columns:
            horizon_order = [
                "active_or_in_window",
                "next_24h",
                "next_72h",
                "next_7_days",
                "next_14_days",
                "next_30_days",
                "future_beyond_30_days",
            ]

            horizon = (
                road_windows["planning_horizon_bucket"]
                .fillna("unknown")
                .value_counts()
                .reset_index()
            )
            horizon.columns = ["planning_horizon_bucket", "windows"]
            horizon["order"] = horizon["planning_horizon_bucket"].apply(
                lambda x: horizon_order.index(x) if x in horizon_order else 99
            )
            horizon = horizon.sort_values("order")

            fig_horizon = px.bar(
                horizon,
                x="planning_horizon_bucket",
                y="windows",
                title="When disruption windows become relevant",
                color="planning_horizon_bucket",
                color_discrete_sequence=COLORBLIND_PALETTE,
            )
            fig_horizon.update_layout(
                height=430,
                showlegend=False,
                xaxis_tickangle=-25,
                margin=dict(l=20, r=20, t=60, b=70),
            )
            st.plotly_chart(fig_horizon, use_container_width=True)
        else:
            st.info("No planning horizon data available for the selected road.")

    st.markdown("## Which roads need attention?")

    if selected_road_for_page == "All roads" and not corridor_view.empty and "road_id" in corridor_view.columns:
        metric_col = "corridor_freight_risk_score" if "corridor_freight_risk_score" in corridor_view.columns else None

        if metric_col:
            top_roads = (
                corridor_view[["road_id", metric_col, "support_shield_score", "risk_support_gap_score"]]
                .copy()
                .sort_values(metric_col, ascending=False)
                .head(15)
            )

            top_roads_long = top_roads.melt(
                id_vars="road_id",
                value_vars=[c for c in ["corridor_freight_risk_score", "support_shield_score", "risk_support_gap_score"] if c in top_roads.columns],
                var_name="metric",
                value_name="score",
            )

            fig_top = px.bar(
                top_roads_long,
                x="score",
                y="road_id",
                color="metric",
                orientation="h",
                title="Top roads by freight risk, support shield and risk-support gap",
                color_discrete_sequence=COLORBLIND_PALETTE,
            )
            fig_top.update_layout(
                height=560,
                yaxis={"categoryorder": "total ascending"},
                margin=dict(l=20, r=20, t=60, b=20),
            )
            st.plotly_chart(fig_top, use_container_width=True)
    else:
        if not road_windows.empty:
            table_cols = [
                "road_id",
                "disruption_type",
                "disruption_category",
                "window_start_at",
                "window_end_at",
                "planning_horizon_bucket",
                "is_night_window",
                "crosses_midnight",
                "is_recurring_window",
                "freight_window_pressure_score",
                "window_pressure_bucket",
                "dispatcher_planning_action",
                "title",
            ]
            table_cols = [c for c in table_cols if c in road_windows.columns]

            sort_col = "freight_window_pressure_score" if "freight_window_pressure_score" in road_windows.columns else table_cols[0]

            st.markdown("### Priority windows for selected road")
            st.dataframe(
                road_windows[table_cols].sort_values(sort_col, ascending=False).head(250),
                use_container_width=True,
                height=360,
            )

    st.markdown("## Road object drilldown")

    object_cols = [
        "road_id",
        "object_type",
        "display_name",
        "severity_bucket",
        "primary_category",
        "freight_relevance_score",
        "support_value_score",
        "decision_score_bucket",
        "map_layer_summary",
    ]
    object_cols = [c for c in object_cols if c in road_events.columns]

    if object_cols and not road_events.empty:
        road_object_display = (
            road_events[object_cols]
            .head(300)
            .rename(columns={
                "road_id": "Road",
                "object_type": "Object type",
                "display_name": "Object name",
                "severity_bucket": "Severity band",
                "primary_category": "Category",
                "freight_relevance_score": "Freight relevance index",
                "support_value_score": "Support value index",
                "decision_score_bucket": "Decision pressure band",
                "map_layer_summary": "Map summary",
            })
        )

        st.dataframe(
            road_object_display,
            use_container_width=True,
            height=380,
        )
    else:
        st.info("No object drilldown data available for the selected road.")

# ============================================================
# TAB 3: EVENT EXPLORER
# ============================================================

with tab3:
    section_header(
        "Event Surface Explorer",
        "Object-level view of roadworks, warnings, closures, lorry parking, and charging assets.",
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("Objects shown", safe_num(len(event_view)), "Filtered event/support rows")
    with c2:
        risk_count = event_view[event_view["object_group"] == "risk_event"].shape[0] if "object_group" in event_view.columns else 0
        kpi_card("Risk objects", safe_num(risk_count), "Roadworks, warnings, closures")
    with c3:
        support_count = event_view[event_view["object_group"] == "support_infrastructure"].shape[0] if "object_group" in event_view.columns else 0
        kpi_card("Support objects", safe_num(support_count), "Parking and charging")
    with c4:
        high_count = event_view[event_view["severity_bucket"].isin(["critical", "high"])].shape[0] if "severity_bucket" in event_view.columns else 0
        kpi_card("High / critical", safe_num(high_count), "Attention objects")

    if "object_type" in event_view.columns:
        type_counts = event_view["object_type"].fillna("Unknown").value_counts().reset_index()
        type_counts.columns = ["object_type", "count"]

        fig = px.bar(
            type_counts,
            x="count",
            y="object_type",
            orientation="h",
            title="Object mix in latest event surface",
        )
        fig.update_layout(
            yaxis={"categoryorder": "total ascending"},
            height=380,
            margin=dict(l=20, r=20, t=60, b=20),
        )
        st.plotly_chart(fig, use_container_width=True)

    event_cols = [
        "road_id",
        "object_type",
        "object_group",
        "display_name",
        "primary_category",
        "severity_bucket",
        "status_bucket",
        "freight_relevance_score",
        "enhanced_freight_relevance_score",
        "support_value_score",
        "affected_length_km",
        "delay_minutes",
        "lorry_parking_spaces",
        "charging_point_count",
        "max_power_kw",
        "dispatcher_action_bucket",
    ]
    event_cols = [c for c in event_cols if c in event_view.columns]

    st.dataframe(
        event_view[event_cols],
        use_container_width=True,
        height=500,
    )


# ============================================================
# TAB 4: DISRUPTION PLANNER
# ============================================================

with tab4:
    section_header(
        "Disruption Planner",
        "Upcoming roadwork and closure windows converted into freight planning pressure.",
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("Upcoming windows", safe_num(len(windows_view)), "Roadwork + closure windows")
    with c2:
        night_count = windows_view[windows_view["is_night_window"] == True].shape[0] if "is_night_window" in windows_view.columns else 0
        kpi_card("Night windows", safe_num(night_count), "Night-time disruption")
    with c3:
        midnight_count = windows_view[windows_view["crosses_midnight"] == True].shape[0] if "crosses_midnight" in windows_view.columns else 0
        kpi_card("Cross-midnight", safe_num(midnight_count), "Overnight windows")
    with c4:
        critical_count = windows_view[windows_view["window_pressure_bucket"] == "critical_window_pressure"].shape[0] if "window_pressure_bucket" in windows_view.columns else 0
        kpi_card("Critical pressure", safe_num(critical_count), "High-priority planning")

    if "planning_horizon_bucket" in windows_view.columns:
        horizon = windows_view["planning_horizon_bucket"].fillna("Unknown").value_counts().reset_index()
        horizon.columns = ["planning_horizon_bucket", "windows"]

        fig = px.bar(
            horizon,
            x="planning_horizon_bucket",
            y="windows",
            title="Planning horizon distribution",
        )
        fig.update_layout(height=420, margin=dict(l=20, r=20, t=60, b=20))
        st.plotly_chart(fig, use_container_width=True)

    window_cols = [
        "road_id",
        "disruption_type",
        "disruption_category",
        "window_start_at",
        "window_end_at",
        "planning_horizon_bucket",
        "is_night_window",
        "crosses_midnight",
        "is_recurring_window",
        "freight_window_pressure_score",
        "window_pressure_bucket",
        "dispatcher_planning_action",
        "title",
    ]
    window_cols = [c for c in window_cols if c in windows_view.columns]

    st.dataframe(
        windows_view[window_cols].sort_values("freight_window_pressure_score", ascending=False),
        use_container_width=True,
        height=500,
    )


# ============================================================
# TAB 5: FREIGHT ROUTE COMMAND CENTRE
# ============================================================

GERMAN_CITY_COORDS = {
    "Berlin": [13.4050, 52.5200],
    "Munich": [11.5820, 48.1351],
    "Hamburg": [9.9937, 53.5511],
    "Cologne": [6.9603, 50.9375],
    "Frankfurt": [8.6821, 50.1109],
    "Stuttgart": [9.1829, 48.7758],
    "Düsseldorf": [6.7735, 51.2277],
    "Dortmund": [7.4653, 51.5136],
    "Leipzig": [12.3731, 51.3397],
    "Dresden": [13.7373, 51.0504],
    "Hanover": [9.7320, 52.3759],
    "Bremen": [8.8017, 53.0793],
    "Nuremberg": [11.0767, 49.4521],
    "Essen": [7.0116, 51.4556],
    "Mannheim": [8.4660, 49.4875],
    "Karlsruhe": [8.4037, 49.0069],
}


def safe_text(value, fallback="—"):
    if value is None:
        return fallback
    try:
        if pd.isna(value):
            return fallback
    except Exception:
        pass
    return escape(str(value))


def parse_map_payload(value):
    if value is None:
        return None

    try:
        if pd.isna(value):
            return None
    except Exception:
        pass

    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None
        try:
            value = json.loads(value)
        except Exception:
            return None

    if isinstance(value, dict):
        value = value.get("coordinates")

    return normalise_geometry(value)


def normalise_pair(pair):
    if not isinstance(pair, (list, tuple)) or len(pair) < 2:
        return None

    try:
        lng = float(pair[0])
        lat = float(pair[1])
    except Exception:
        return None

    if 5 <= lng <= 16 and 47 <= lat <= 56:
        return [lng, lat]

    if 5 <= lat <= 16 and 47 <= lng <= 56:
        return [lat, lng]

    return None


def flatten_coordinate_pairs(value):
    pairs = []

    if isinstance(value, (list, tuple)):
        direct = normalise_pair(value)
        if direct is not None:
            return [direct]

        for item in value:
            pairs.extend(flatten_coordinate_pairs(item))

    return pairs


def normalise_geometry(value):
    if not isinstance(value, (list, tuple)):
        return None

    direct = normalise_pair(value)
    if direct is not None:
        return direct

    pairs = flatten_coordinate_pairs(value)

    if not pairs:
        return None

    cleaned = []
    previous = None

    for pair in pairs:
        if pair != previous:
            cleaned.append(pair)
        previous = pair

    if len(cleaned) == 1:
        return cleaned[0]

    return cleaned


def payload_is_point(payload):
    return normalise_pair(payload) is not None


def payload_is_path(payload):
    return (
        isinstance(payload, list)
        and len(payload) >= 2
        and all(normalise_pair(p) is not None for p in payload[: min(5, len(payload))])
    )


def lnglat_path_to_latlng(path):
    return [[lat, lng] for lng, lat in path]


@st.cache_data(ttl=3600)
def get_route_geometry(origin_name, destination_name):
    origin = GERMAN_CITY_COORDS[origin_name]
    destination = GERMAN_CITY_COORDS[destination_name]

    try:
        url = (
            "https://router.project-osrm.org/route/v1/driving/"
            f"{origin[0]},{origin[1]};{destination[0]},{destination[1]}"
            "?overview=full&geometries=geojson"
        )
        response = requests.get(url, timeout=15)

        if response.status_code == 200:
            data = response.json()
            coords = data["routes"][0]["geometry"]["coordinates"]
            distance_km = data["routes"][0]["distance"] / 1000
            duration_hours = data["routes"][0]["duration"] / 3600
            return coords, distance_km, duration_hours, "OSRM road route"

    except Exception:
        pass

    return [origin, destination], None, None, "Fallback straight corridor"


def point_to_segment_distance_km(point, seg_start, seg_end):
    lng, lat = point
    lng1, lat1 = seg_start
    lng2, lat2 = seg_end

    mean_lat = math.radians((lat1 + lat2 + lat) / 3)
    km_per_deg_lat = 111.32
    km_per_deg_lng = 111.32 * math.cos(mean_lat)

    px = lng * km_per_deg_lng
    py = lat * km_per_deg_lat
    x1 = lng1 * km_per_deg_lng
    y1 = lat1 * km_per_deg_lat
    x2 = lng2 * km_per_deg_lng
    y2 = lat2 * km_per_deg_lat

    dx = x2 - x1
    dy = y2 - y1

    if dx == 0 and dy == 0:
        return math.sqrt((px - x1) ** 2 + (py - y1) ** 2)

    t = ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)
    t = max(0, min(1, t))

    closest_x = x1 + t * dx
    closest_y = y1 + t * dy

    return math.sqrt((px - closest_x) ** 2 + (py - closest_y) ** 2)


def distance_to_route_km(point, route_coords):
    if not point or not route_coords or len(route_coords) < 2:
        return None

    best = None

    step = max(1, len(route_coords) // 250)
    sampled_route = route_coords[::step]

    if sampled_route[-1] != route_coords[-1]:
        sampled_route.append(route_coords[-1])

    for i in range(len(sampled_route) - 1):
        dist = point_to_segment_distance_km(point, sampled_route[i], sampled_route[i + 1])
        if best is None or dist < best:
            best = dist

    return best


def representative_point(payload):
    if payload_is_point(payload):
        return payload

    if payload_is_path(payload):
        return payload[len(payload) // 2]

    return None


def minutes_from_time(value):
    if value is None:
        return None
    return value.hour * 60 + value.minute


def intervals_from_minutes(start_minute, end_minute):
    if start_minute is None or end_minute is None:
        return []

    if start_minute == end_minute:
        return [(0, 1440)]

    if start_minute < end_minute:
        return [(start_minute, end_minute)]

    return [(start_minute, 1440), (0, end_minute)]


def intervals_overlap(intervals_a, intervals_b):
    if not intervals_a or not intervals_b:
        return True

    for a_start, a_end in intervals_a:
        for b_start, b_end in intervals_b:
            if max(a_start, b_start) < min(a_end, b_end):
                return True

    return False


def extract_window_time_minutes(row):
    start_time = None
    end_time = None

    for col in ["window_start_time", "start_time", "schedule_start_time"]:
        if col in row.index and pd.notna(row.get(col)):
            start_time = row.get(col)
            break

    for col in ["window_end_time", "end_time", "schedule_end_time"]:
        if col in row.index and pd.notna(row.get(col)):
            end_time = row.get(col)
            break

    if start_time is None and "window_start_at" in row.index and pd.notna(row.get("window_start_at")):
        start_time = pd.to_datetime(row.get("window_start_at"), errors="coerce")
        if pd.notna(start_time):
            start_time = start_time.time()

    if end_time is None and "window_end_at" in row.index and pd.notna(row.get("window_end_at")):
        end_time = pd.to_datetime(row.get("window_end_at"), errors="coerce")
        if pd.notna(end_time):
            end_time = end_time.time()

    try:
        start_min = start_time.hour * 60 + start_time.minute
    except Exception:
        start_min = None

    try:
        end_min = end_time.hour * 60 + end_time.minute
    except Exception:
        end_min = None

    return start_min, end_min


def dates_between(start_date, end_date):
    dates = []
    current = pd.Timestamp(start_date)

    while current.date() <= end_date:
        dates.append(current.date())
        current = current + pd.Timedelta(days=1)

    return dates


def selected_weekdays_from_range(start_date, end_date):
    return {d.strftime("%A").lower() for d in dates_between(start_date, end_date)}


def row_weekday_overlap(row, selected_weekdays):
    weekday_text_cols = ["active_weekday_list", "active_weekdays", "weekday_pattern_text"]

    weekday_map = {
        "monday": ["monday", "mon", "montag", "mo"],
        "tuesday": ["tuesday", "tue", "dienstag", "di"],
        "wednesday": ["wednesday", "wed", "mittwoch", "mi"],
        "thursday": ["thursday", "thu", "donnerstag", "do"],
        "friday": ["friday", "fri", "freitag", "fr"],
        "saturday": ["saturday", "sat", "samstag", "sa"],
        "sunday": ["sunday", "sun", "sonntag", "so"],
    }

    text = ""

    for col in weekday_text_cols:
        if col in row.index and pd.notna(row.get(col)):
            text += " " + str(row.get(col)).lower()

    if text.strip():
        active_days = set()
        for english_day, variants in weekday_map.items():
            if any(v in text for v in variants):
                active_days.add(english_day)

        if active_days:
            return bool(active_days.intersection(selected_weekdays))

    # If there is no weekday detail, keep the row because continuous windows may not have weekday flags.
    return True


def apply_planning_context_filter(df, planning_start_date, planning_end_date, operating_start, operating_end):
    out = df.copy()

    if out.empty:
        return out

    if "window_start_at" in out.columns:
        out["window_start_date_only"] = pd.to_datetime(out["window_start_at"], errors="coerce").dt.date
    else:
        out["window_start_date_only"] = None

    if "window_end_at" in out.columns:
        out["window_end_date_only"] = pd.to_datetime(out["window_end_at"], errors="coerce").dt.date
    else:
        out["window_end_date_only"] = None

    # Date overlap
    out["planning_date_overlap"] = (
        out["window_start_date_only"].isna()
        | out["window_end_date_only"].isna()
        | (
            (out["window_start_date_only"] <= planning_end_date)
            & (out["window_end_date_only"] >= planning_start_date)
        )
    )

    out = out[out["planning_date_overlap"] == True].copy()

    if out.empty:
        return out

    # Time overlap
    operating_intervals = intervals_from_minutes(
        minutes_from_time(operating_start),
        minutes_from_time(operating_end),
    )

    def time_context(row):
        start_min, end_min = extract_window_time_minutes(row)

        if start_min is None or end_min is None:
            return True

        window_intervals = intervals_from_minutes(start_min, end_min)
        return intervals_overlap(window_intervals, operating_intervals)

    out["operating_time_overlap"] = out.apply(time_context, axis=1)

    # Weekday / recurring context
    selected_weekdays = selected_weekdays_from_range(planning_start_date, planning_end_date)
    out["weekday_overlap"] = out.apply(lambda row: row_weekday_overlap(row, selected_weekdays), axis=1)

    out["planning_context_match"] = (
        (out["operating_time_overlap"] == True)
        & (out["weekday_overlap"] == True)
    )

    return out[out["planning_context_match"] == True].copy()


def build_popup(row):
    layer = safe_text(row.get("dashboard_layer_label"))
    road = safe_text(row.get("road_id"))
    name = safe_text(row.get("display_name"))
    obj_type = safe_text(row.get("object_type"))
    severity = safe_text(row.get("severity_bucket"))
    category = safe_text(row.get("primary_category"))
    priority = safe_text(row.get("dashboard_map_priority"))
    summary = safe_text(row.get("map_layer_summary"))
    route_distance = row.get("route_distance_km")

    if route_distance is not None:
        try:
            distance_line = f"<div><b>Distance from route:</b> {float(route_distance):.1f} km</div>"
        except Exception:
            distance_line = ""
    else:
        distance_line = ""

    return f"""
    <div style="font-family: Arial; width: 330px;">
        <div style="font-size: 15px; font-weight: 700; margin-bottom: 6px;">{layer}</div>
        <div><b>Road:</b> {road}</div>
        <div><b>Object:</b> {obj_type}</div>
        <div><b>Name:</b> {name}</div>
        <div><b>Severity:</b> {severity}</div>
        <div><b>Category:</b> {category}</div>
        <div><b>Map priority:</b> {priority}</div>
        {distance_line}
        <hr>
        <div style="font-size: 12px;">{summary}</div>
    </div>
    """


def add_path_layer(feature_group, df, color, weight, opacity):
    for _, row in df.iterrows():
        payload = row.get("parsed_payload")

        if not payload_is_path(payload):
            continue

        folium.PolyLine(
            locations=lnglat_path_to_latlng(payload),
            color=color,
            weight=weight,
            opacity=opacity,
            tooltip=f"{row.get('road_id', '')} | {row.get('dashboard_layer_label', '')} | {row.get('display_name', '')}",
            popup=folium.Popup(build_popup(row), max_width=390),
        ).add_to(feature_group)


def add_custom_marker(feature_group, row, icon_text, bg_color, text_color="white"):
    payload = row.get("parsed_payload")

    if not payload_is_point(payload):
        return

    lng, lat = payload

    html = f"""
    <div style="
        background:{bg_color};
        color:{text_color};
        width:25px;
        height:25px;
        border-radius:50%;
        border:2px solid white;
        display:flex;
        align-items:center;
        justify-content:center;
        font-size:13px;
        font-weight:800;
        box-shadow:0 1px 4px rgba(0,0,0,0.35);
    ">{icon_text}</div>
    """

    folium.Marker(
        location=[lat, lng],
        icon=folium.DivIcon(html=html),
        tooltip=f"{row.get('road_id', '')} | {row.get('dashboard_layer_label', '')} | {row.get('display_name', '')}",
        popup=folium.Popup(build_popup(row), max_width=390),
    ).add_to(feature_group)


def layer_switches(default=True):
    st.markdown("#### Operational layers")

    a, b, c, d, e = st.columns(5)

    with a:
        show_roadworks = st.checkbox("🚧 Roadworks", value=default)
    with b:
        show_closures = st.checkbox("⛔ Closures", value=default)
    with c:
        show_warnings = st.checkbox("⚠️ Warnings", value=default)
    with d:
        show_parking = st.checkbox("🅿️ Lorry parking", value=default)
    with e:
        show_charging = st.checkbox("🔌 Charging", value=default)

    selected = []

    if show_roadworks:
        selected.append("roadwork_path")
    if show_closures:
        selected.append("closure_path")
    if show_warnings:
        selected.extend(["warning_path", "warning_point"])
    if show_parking:
        selected.append("lorry_parking_point")
    if show_charging:
        selected.append("charging_station_point")

    return selected


def create_folium_command_map(map_df_for_render, selected_layers, route_mode=False, route_coords=None, origin_city=None, destination_city=None, overlay_html=None, route_candidates=None, recommended_route_label=None, selected_route_label=None):
    m = folium.Map(
        location=[51.1, 10.3],
        zoom_start=6,
        tiles="CartoDB positron",
        control_scale=True,
    )

    if route_mode and (route_candidates or route_coords):
        if route_candidates:
            for candidate in route_candidates:
                coords = candidate.get("coords", [])
                route_label = candidate.get("route_label", "Route")

                if not coords:
                    continue

                if route_label == selected_route_label:
                    color = "#2563eb"
                    weight = 7
                    opacity = 0.95
                    dash_array = None
                    prefix = "Selected"
                elif route_label == recommended_route_label:
                    color = "#16a34a"
                    weight = 6
                    opacity = 0.90
                    dash_array = "8,6"
                    prefix = "Recommended"
                else:
                    color = "#64748b"
                    weight = 4
                    opacity = 0.55
                    dash_array = "6,8"
                    prefix = "Alternative"

                tooltip = (
                    f"{prefix}: {route_label} | "
                    f"{candidate.get('distance_km', 0):,.0f} km | "
                    f"score {candidate.get('route_suitability_score', 0):.0f}"
                )

                folium.PolyLine(
                    locations=lnglat_path_to_latlng(coords),
                    color=color,
                    weight=weight,
                    opacity=opacity,
                    dash_array=dash_array,
                    tooltip=tooltip,
                ).add_to(m)

        elif route_coords:
            folium.PolyLine(
                locations=lnglat_path_to_latlng(route_coords),
                color="#2563eb",
                weight=6,
                opacity=0.85,
                tooltip=f"Planned freight route: {origin_city} → {destination_city}",
            ).add_to(m)

        origin_lng, origin_lat = GERMAN_CITY_COORDS[origin_city]
        dest_lng, dest_lat = GERMAN_CITY_COORDS[destination_city]

        folium.Marker(
            [origin_lat, origin_lng],
            tooltip=f"Origin: {origin_city}",
            icon=folium.Icon(color="blue", icon="play", prefix="fa"),
        ).add_to(m)

        folium.Marker(
            [dest_lat, dest_lng],
            tooltip=f"Destination: {destination_city}",
            icon=folium.Icon(color="green", icon="flag", prefix="fa"),
        ).add_to(m)

    path_df = map_df_for_render[map_df_for_render["parsed_payload"].apply(payload_is_path)].copy()
    point_df = map_df_for_render[map_df_for_render["parsed_payload"].apply(payload_is_point)].copy()

    closures_fg = folium.FeatureGroup(name="⛔ Closures", show=True)
    roadworks_fg = folium.FeatureGroup(name="🚧 Roadworks", show=True)
    warnings_fg = folium.FeatureGroup(name="⚠️ Warnings", show=True)
    parking_fg = folium.FeatureGroup(name="🅿️ Lorry parking", show=True)
    charging_fg = folium.FeatureGroup(name="🔌 Charging stations", show=True)

    if "dashboard_layer_type" in path_df.columns:
        closure_paths = path_df[path_df["dashboard_layer_type"] == "closure_path"]
        roadwork_paths = path_df[path_df["dashboard_layer_type"] == "roadwork_path"]
        warning_paths = path_df[path_df["dashboard_layer_type"] == "warning_path"]
    else:
        closure_paths = pd.DataFrame()
        roadwork_paths = pd.DataFrame()
        warning_paths = pd.DataFrame()

    add_path_layer(closures_fg, closure_paths, color="#111111", weight=5, opacity=0.90)
    add_path_layer(roadworks_fg, roadwork_paths, color="#f59e0b", weight=4, opacity=0.85)
    add_path_layer(warnings_fg, warning_paths, color="#facc15", weight=4, opacity=0.85)

    if "dashboard_layer_type" in point_df.columns:
        warning_points = point_df[point_df["dashboard_layer_type"] == "warning_point"]
        parking_points = point_df[point_df["dashboard_layer_type"] == "lorry_parking_point"]
        charging_points = point_df[point_df["dashboard_layer_type"] == "charging_station_point"]
    else:
        warning_points = pd.DataFrame()
        parking_points = pd.DataFrame()
        charging_points = pd.DataFrame()

    for _, row in warning_points.iterrows():
        warning_row = row.copy()

        def _warn_clean(value):
            try:
                if pd.isna(value):
                    return ""
            except Exception:
                pass

            value_text = str(value).strip()
            if value_text.lower() in ["", "nan", "none", "nat", "<na>"]:
                return ""
            return value_text

        warning_type_raw = ""
        for warning_col in [
            "warning_category",
            "primary_category",
            "secondary_category",
            "object_type",
            "display_name",
            "title",
        ]:
            if warning_col in warning_row.index:
                warning_type_raw = _warn_clean(warning_row.get(warning_col))
                if warning_type_raw:
                    break

        warning_type_key = (
            warning_type_raw
            .lower()
            .replace(" ", "_")
            .replace("-", "_")
        )

        if (
            "heavy" in warning_type_key
            or "goods" in warning_type_key
            or "truck" in warning_type_key
            or "lkw" in warning_type_key
            or "hgv" in warning_type_key
        ):
            warning_short = "HGV"
            warning_friendly = "Heavy-goods / truck restriction"
        elif "accident" in warning_type_key:
            warning_short = "ACC"
            warning_friendly = "Accident warning"
        elif "full_closure" in warning_type_key or "full closure" in warning_type_key:
            warning_short = "FCL"
            warning_friendly = "Full closure warning"
        elif "lane" in warning_type_key:
            warning_short = "LANE"
            warning_friendly = "Lane closure warning"
        elif "standstill" in warning_type_key or "jam" in warning_type_key:
            warning_short = "JAM"
            warning_friendly = "Congestion / standstill warning"
        elif "congestion" in warning_type_key or "slow" in warning_type_key:
            warning_short = "CON"
            warning_friendly = "Congestion warning"
        elif "damage" in warning_type_key:
            warning_short = "DAM"
            warning_friendly = "Road damage warning"
        elif "traffic" in warning_type_key:
            warning_short = "TRF"
            warning_friendly = "Traffic management warning"
        else:
            warning_short = "WRN"
            warning_friendly = warning_type_raw.replace("_", " ").title() if warning_type_raw else "Warning"

        road_id = _warn_clean(warning_row.get("road_id", ""))
        title = _warn_clean(warning_row.get("title", ""))
        display_name = _warn_clean(warning_row.get("display_name", ""))
        summary = _warn_clean(warning_row.get("map_layer_summary", ""))
        existing_tooltip = _warn_clean(warning_row.get("dashboard_tooltip_text", ""))

        warning_type_display = ""

        for _type_col in [
            "warning_category",
            "primary_category",
            "secondary_category",
            "event_category",
            "object_type",
            "display_type",
        ]:
            if _type_col in warning_row.index:
                warning_type_display = _warn_clean(warning_row.get(_type_col))
                if warning_type_display:
                    break

        warning_type_search = " | ".join([
            str(warning_type_display),
            str(warning_type_raw if "warning_type_raw" in locals() else ""),
            str(title if "title" in locals() else ""),
            str(summary if "summary" in locals() else ""),
            str(existing_tooltip if "existing_tooltip" in locals() else ""),
        ]).lower()

        known_warning_types = [
            "congestion_standstill",
            "congestion_slow",
            "congestion_heavy",
            "accident",
            "lane_closure",
            "full_closure",
            "road_damage",
            "emergency_phone_issue",
            "broken_down_vehicle",
            "heavy_goods_restriction",
            "traffic_management",
            "combined_traffic_info",
            "other_warning",
        ]

        for _known_type in known_warning_types:
            if _known_type in warning_type_search:
                warning_type_display = _known_type
                break

        if not warning_type_display:
            warning_type_display = warning_type_raw if "warning_type_raw" in locals() and warning_type_raw else warning_friendly

        detail_text = ""

        if "title" in locals() and title:
            detail_text = title
        elif "summary" in locals() and summary:
            detail_text = summary
        elif "existing_tooltip" in locals() and existing_tooltip:
            detail_text = existing_tooltip

        tooltip_parts = [
            f"<b>Warning type:</b> {warning_type_display}",
            f"<b>Road:</b> {road_id if road_id else 'Unknown'}",
        ]

        if detail_text:
            tooltip_parts.append(f"<b>Title/details:</b> {detail_text}")
        warning_row["dashboard_tooltip_text"] = "<br>".join(tooltip_parts)

        lat = warning_row.get("latitude", warning_row.get("lat", None))
        lon = warning_row.get("longitude", warning_row.get("lon", None))

        try:
            lat = float(lat)
            lon = float(lon)
        except Exception:
            lat = None
            lon = None

        if lat is None or lon is None:
            add_custom_marker(
                warnings_fg,
                warning_row,
                "⚠",
                "#facc15",
                text_color="#111111",
            )
        else:
            folium.Marker(
                location=[lat, lon],
                tooltip=folium.Tooltip(warning_row["dashboard_tooltip_text"], sticky=True),
                popup=folium.Popup(warning_row["dashboard_tooltip_text"], max_width=360),
                icon=folium.DivIcon(
                    html=f"""
                    <div style="
                        background:#facc15;
                        color:#111827;
                        border:2px solid #111827;
                        border-radius:16px;
                        padding:3px 7px;
                        font-size:11px;
                        font-weight:900;
                        white-space:nowrap;
                        box-shadow:0 2px 6px rgba(0,0,0,0.45);
                    ">⚠</div>
                    """
                ),
            ).add_to(warnings_fg)
    parking_cluster = MarkerCluster(name="🅿️ Parking cluster")
    charging_cluster = MarkerCluster(name="🔌 Charging cluster")

    # EXISTING_SUPPORT_MARKER_TOOLTIP_FIX_V2
    # Clean tooltip rows before existing parking/charging markers are added.
    # This does not add/remove markers or layers.

    def _clean_existing_support_marker_row(row, support_kind):
        row = row.copy()

        def _clean(value):
            try:
                if pd.isna(value):
                    return ""
            except Exception:
                pass

            txt = str(value).strip()
            if txt.lower() in ["", "nan", "none", "nat", "<na>", "[]"]:
                return ""
            return txt

        def _truthy(value):
            txt = _clean(value).lower()

            if txt in ["true", "yes", "y", "1", "available", "vorhanden", "ja"]:
                return True

            if txt in ["false", "no", "n", "0", "not available", "none", "nein"]:
                return False

            try:
                return float(txt) > 0
            except Exception:
                return False

        def _road():
            for col in ["road_id", "road", "autobahn", "road_id_display"]:
                if col in row.index:
                    road = _clean(row.get(col))
                    if road:
                        return road

            return "Unknown"

        def _kw_value():
            for col in [
                "max_power_kw",
                "avg_power_kw",
                "charging_power_kw",
                "power_kw",
                "rated_power_kw",
                "maximum_power_kw",
            ]:
                if col in row.index:
                    value = _clean(row.get(col))
                    if value:
                        try:
                            return float(value)
                        except Exception:
                            pass

            return None

        def _charging_type():
            kw = _kw_value()

            search_text = " | ".join([
                _clean(row.get(col))
                for col in [
                    "charging_type_group",
                    "charging_type",
                    "charging_station_type",
                    "connector_type",
                    "title",
                    "subtitle",
                    "map_layer_summary",
                    "dashboard_tooltip_text",
                    "raw_json",
                ]
                if col in row.index
            ]).lower()

            if kw is not None:
                if kw >= 150:
                    return "Fast charging · 150 kW+"
                if kw >= 50:
                    return "Medium charging · 50–149 kW"
                return "Regular charging · below 50 kW"

            if "fast" in search_text or "150" in search_text or "hpc" in search_text or "high power" in search_text:
                return "Fast charging · 150 kW+"

            if "medium" in search_text or "50" in search_text or "149" in search_text:
                return "Medium charging · 50–149 kW"

            if "regular" in search_text or "below 50" in search_text or "normal" in search_text:
                return "Regular charging · below 50 kW"

            return "Unknown charging type"

        def _amenity_available(keywords):
            # Check explicit boolean / count columns first.
            for col in row.index:
                col_low = str(col).lower()

                if any(k in col_low for k in keywords):
                    if _truthy(row.get(col)):
                        return True

            # Then search text/json fields.
            text_sources = []

            for col in [
                "amenities",
                "feature_icons",
                "lorryParkingFeatureIcons",
                "title",
                "subtitle",
                "description",
                "map_layer_summary",
                "dashboard_tooltip_text",
                "raw_json",
            ]:
                if col in row.index:
                    val = _clean(row.get(col))
                    if val:
                        text_sources.append(val.lower())

            combined = " | ".join(text_sources)

            return any(k in combined for k in keywords)

        def _parking_amenities():
            amenity_rules = [
                ("Toilet/WC", ["toilet", "wc", "restroom", "sanitary", "sanitär"]),
                ("Shop/kiosk", ["shop", "kiosk", "store"]),
                ("Restaurant/food", ["restaurant", "food", "snack", "imbiss", "meal", "essen"]),
                ("Fuel station", ["fuel", "petrol", "gas station", "tankstelle", "diesel"]),
                ("Shower", ["shower", "dusche"]),
                ("Toll terminal", ["toll", "maut", "terminal"]),
                ("Hotel/motel", ["hotel", "motel"]),
                ("DocStop", ["docstop", "doc stop"]),
                ("Charging support", ["charging", "charger", "ev", "electric", "lade", "e-charging"]),
            ]

            found = []

            for label, keywords in amenity_rules:
                if _amenity_available(keywords):
                    found.append(label)

            if not found:
                return "No amenity details available"

            return ", ".join(found)

        road = _road()

        if support_kind == "charging":
            tooltip_html = "<br>".join([
                f"<b>Autobahn:</b> {road}",
                f"<b>Charging type:</b> <span style='font-size:11px'>{_charging_type()}</span>",
            ])

        else:
            tooltip_html = "<br>".join([
                f"<b>Autobahn:</b> {road}",
                f"<b>Amenities:</b> <span style='font-size:11px'>{_parking_amenities()}</span>",
            ])

        # Set all likely tooltip fields because the existing marker helper may use any one of them.
        row["dashboard_tooltip_text"] = tooltip_html
        row["map_layer_summary"] = tooltip_html
        row["display_name"] = tooltip_html

        return row

    for _, row in parking_points.iterrows():
        row = _clean_existing_support_marker_row(row, "parking")
        add_custom_marker(parking_cluster, row, "P", "#0284c7")

    for _, row in charging_points.iterrows():
        row = _clean_existing_support_marker_row(row, "charging")
        add_custom_marker(charging_cluster, row, "⚡", "#16a34a")

    parking_cluster.add_to(parking_fg)
    charging_cluster.add_to(charging_fg)

    if "closure_path" in selected_layers:
        closures_fg.add_to(m)
    if "roadwork_path" in selected_layers:
        roadworks_fg.add_to(m)
    if "warning_path" in selected_layers or "warning_point" in selected_layers:
        warnings_fg.add_to(m)
    if "lorry_parking_point" in selected_layers:
        parking_fg.add_to(m)
    if "charging_station_point" in selected_layers:
        charging_fg.add_to(m)

    # Draw clear warning badges directly on the route map.
    # This uses route/map dataframes already available inside this map function.

    # FINAL_ROUTE_MAP_WARNING_CLOSURE_VISUAL_FIX_V3
    # Adds visible warning labels inside the existing Warnings layer.
    # Adds closure symbols inside the existing Closures layer.
    # Does not create any extra map filter/layer.

    try:
        import json
        import statistics

        def _map_clean(value):
            try:
                if pd.isna(value):
                    return ""
            except Exception:
                pass

            txt = str(value).strip()
            if txt.lower() in ["", "nan", "none", "nat", "<na>", "[]"]:
                return ""
            return txt

        def _coords_from_nested(obj):
            coords = []

            def visit(x):
                if len(coords) >= 80:
                    return

                if isinstance(x, dict):
                    lat_val = None
                    lon_val = None

                    for lk in ["lat", "latitude"]:
                        if lk in x:
                            lat_val = x.get(lk)
                            break

                    for lk in ["lon", "lng", "long", "longitude"]:
                        if lk in x:
                            lon_val = x.get(lk)
                            break

                    if lat_val is not None and lon_val is not None:
                        try:
                            lat = float(lat_val)
                            lon = float(lon_val)
                            if 45 <= lat <= 56 and 4 <= lon <= 16:
                                coords.append((lat, lon))
                        except Exception:
                            pass

                    for v in x.values():
                        visit(v)

                elif isinstance(x, (list, tuple)):
                    if len(x) >= 2 and not isinstance(x[0], (list, tuple, dict)):
                        try:
                            a = float(x[0])
                            b = float(x[1])

                            if 4 <= a <= 16 and 45 <= b <= 56:
                                coords.append((b, a))
                                return

                            if 45 <= a <= 56 and 4 <= b <= 16:
                                coords.append((a, b))
                                return
                        except Exception:
                            pass

                    for item in x:
                        visit(item)

            visit(obj)
            return coords

        def _lat_lon_from_row(row):
            for lat_col, lon_col in [
                ("latitude", "longitude"),
                ("lat", "lon"),
                ("lat", "lng"),
                ("coordinate_lat", "coordinate_long"),
                ("coordinate_lat", "coordinate_lon"),
            ]:
                if lat_col in row.index and lon_col in row.index:
                    try:
                        lat = float(row.get(lat_col))
                        lon = float(row.get(lon_col))

                        if 45 <= lat <= 56 and 4 <= lon <= 16:
                            return lat, lon
                    except Exception:
                        pass

            for payload_col in [
                "map_payload_lnglat",
                "geometry_coordinates",
                "geometry",
                "map_geometry",
                "raw_json",
                "parsed_payload",
            ]:
                if payload_col not in row.index:
                    continue

                payload = row.get(payload_col)

                if isinstance(payload, str):
                    try:
                        payload = json.loads(payload)
                    except Exception:
                        pass

                coords = _coords_from_nested(payload)

                if coords:
                    mid = coords[len(coords) // 2]
                    return mid[0], mid[1]

            return None, None

        known_warning_types = [
            "congestion_standstill",
            "congestion_slow",
            "congestion_heavy",
            "accident",
            "lane_closure",
            "full_closure",
            "road_damage",
            "emergency_phone_issue",
            "broken_down_vehicle",
            "heavy_goods_restriction",
            "traffic_management",
            "combined_traffic_info",
            "other_warning",
        ]

        warning_short_map = {
            "congestion_standstill": "JAM",
            "congestion_slow": "SLOW",
            "congestion_heavy": "JAM",
            "accident": "ACC",
            "lane_closure": "LANE",
            "full_closure": "FCL",
            "road_damage": "DAM",
            "emergency_phone_issue": "SOS",
            "broken_down_vehicle": "BDV",
            "heavy_goods_restriction": "HGV",
            "traffic_management": "TRF",
            "combined_traffic_info": "INFO",
            "other_warning": "WRN",
        }

        def _warning_type_from_row(row):
            search_parts = []

            for col in [
                "warning_category",
                "primary_category",
                "secondary_category",
                "event_category",
                "object_type",
                "display_type",
                "title",
                "subtitle",
                "map_layer_summary",
                "dashboard_tooltip_text",
            ]:
                if col in row.index:
                    val = _map_clean(row.get(col))
                    if val:
                        search_parts.append(val.lower())

            combined = " | ".join(search_parts)

            for wt in known_warning_types:
                if wt in combined:
                    return wt

            if "accident" in combined or "unfall" in combined:
                return "accident"
            if "lane" in combined or "fahrstreifen" in combined:
                return "lane_closure"
            if "full_closure" in combined or "vollsperrung" in combined:
                return "full_closure"
            if "standstill" in combined or "traffic_jam" in combined or "stau" in combined:
                return "congestion_standstill"
            if "congestion" in combined or "slow" in combined or "stockend" in combined:
                return "congestion_slow"
            if "heavy_goods" in combined or "hgv" in combined or "lkw" in combined or "truck" in combined:
                return "heavy_goods_restriction"
            if "damage" in combined or "schaden" in combined:
                return "road_damage"
            if "traffic_management" in combined or "verkehrsführung" in combined:
                return "traffic_management"

            return "other_warning"

        detailed_closure_types = [
            "main_to_ramp_or_connection_closure",
            "exit_ramp_closure",
            "entry_ramp_closure",
            "access_road_closure",
            "mainline_directional_closure",
            "project_level_entry_exit_closure",
            "entry_to_main_connection_closure",
            "exit_to_main_connection_closure",
        ]

        def _closure_type_from_row(row):
            search_parts = []

            for col in [
                "closure_type",
                "closure_scope",
                "closure_record_type",
                "event_group",
                "display_type",
                "title",
                "subtitle",
                "map_layer_summary",
                "dashboard_tooltip_text",
                "raw_json",
            ]:
                if col in row.index:
                    val = _map_clean(row.get(col))
                    if val:
                        search_parts.append(val.lower())

            combined = " | ".join(search_parts)

            for ct in detailed_closure_types:
                if ct in combined:
                    return ct

            if "exit" in combined and "main" in combined:
                return "exit_to_main_connection_closure"
            if "entry" in combined and "main" in combined:
                return "entry_to_main_connection_closure"
            if "exit" in combined or "abfahrt" in combined:
                return "exit_ramp_closure"
            if "entry" in combined or "auffahrt" in combined:
                return "entry_ramp_closure"
            if "access" in combined:
                return "access_road_closure"
            if "connection" in combined or "connector" in combined or "verbindung" in combined:
                return "main_to_ramp_or_connection_closure"
            if "mainline" in combined or "carriageway" in combined or "fahrbahn" in combined:
                return "mainline_directional_closure"

            return "unknown_closure_type"

        # --------------------------------------------------------
        # Warnings: visible labels inside existing warnings_fg only
        # --------------------------------------------------------
        if "warnings_fg" in locals() and "warning_points" in locals():
            if isinstance(warning_points, pd.DataFrame) and not warning_points.empty:
                warning_label_source = warning_points.copy().head(100)

                for _, warning_row in warning_label_source.iterrows():
                    lat, lon = _lat_lon_from_row(warning_row)

                    if lat is None or lon is None:
                        continue

                    warning_type = _warning_type_from_row(warning_row)
                    short_label = warning_short_map.get(warning_type, "WRN")

                    road_id = _map_clean(warning_row.get("road_id", ""))
                    title = _map_clean(warning_row.get("title", ""))
                    summary = _map_clean(warning_row.get("map_layer_summary", ""))
                    existing_tooltip = _map_clean(warning_row.get("dashboard_tooltip_text", ""))

                    detail_text = title or summary or existing_tooltip

                    tooltip_parts = [
                        f"<b>Warning type:</b> {warning_type}",
                        f"<b>Road:</b> {road_id if road_id else 'Unknown'}",
                    ]

                    if detail_text:
                        tooltip_parts.append(f"<b>Title/details:</b> {detail_text}")

                    tooltip_html = "<br>".join(tooltip_parts)

                    folium.Marker(
                        location=[lat, lon],
                        tooltip=folium.Tooltip(tooltip_html, sticky=True),
                        popup=folium.Popup(tooltip_html, max_width=380),
                        icon=folium.DivIcon(
                            html=f"""
                            <div style="
                                background:#facc15;
                                color:#111827;
                                border:2px solid #111827;
                                border-radius:16px;
                                padding:3px 7px;
                                font-size:11px;
                                font-weight:900;
                                white-space:nowrap;
                                box-shadow:0 2px 6px rgba(0,0,0,0.55);
                            ">⚠ {short_label}</div>
                            """
                        ),
                    ).add_to(warnings_fg)

        # --------------------------------------------------------
        # Closures: red symbols inside existing closures_fg only
        # --------------------------------------------------------
        if "closures_fg" in locals():
            closure_symbol_source = pd.DataFrame()

            if "closure_paths" in locals() and isinstance(closure_paths, pd.DataFrame) and not closure_paths.empty:
                closure_symbol_source = closure_paths.copy()
            elif "point_df" in locals() and isinstance(point_df, pd.DataFrame) and not point_df.empty and "dashboard_layer_type" in point_df.columns:
                closure_symbol_source = point_df[point_df["dashboard_layer_type"].astype(str).str.contains("closure", case=False, na=False)].copy()

            if isinstance(closure_symbol_source, pd.DataFrame) and not closure_symbol_source.empty:
                closure_symbol_source = closure_symbol_source.head(160)

                for _, closure_row in closure_symbol_source.iterrows():
                    lat, lon = _lat_lon_from_row(closure_row)

                    if lat is None or lon is None:
                        continue

                    closure_type = _closure_type_from_row(closure_row)

                    road_id = _map_clean(closure_row.get("road_id", ""))
                    title = _map_clean(closure_row.get("title", ""))
                    summary = _map_clean(closure_row.get("map_layer_summary", ""))
                    existing_tooltip = _map_clean(closure_row.get("dashboard_tooltip_text", ""))


                    tooltip_parts = [
                        f"<b>⛔ Closure type:</b> {closure_type}",
                        f"<b>Road:</b> {road_id if road_id else 'Unknown'}",
                    ]


                    tooltip_html = "<br>".join(tooltip_parts)

                    folium.Marker(
                        location=[lat, lon],
                        tooltip=folium.Tooltip(tooltip_html, sticky=True),
                        popup=folium.Popup(tooltip_html, max_width=380),
                        icon=folium.DivIcon(
                            html="""
                            <div style="
                                width:24px;
                                height:24px;
                                background:#ef4444;
                                border:2px solid #ffffff;
                                border-radius:50%;
                                display:flex;
                                align-items:center;
                                justify-content:center;
                                color:#ffffff;
                                font-size:14px;
                                font-weight:900;
                                box-shadow:0 2px 7px rgba(0,0,0,0.6);
                            ">⛔</div>
                            """
                        ),
                    ).add_to(closures_fg)

    except Exception:
        pass

    # WARNING_SYMBOLS_EXISTING_WARNINGS_LAYER_ONLY_V1
    # Adds ⚠️ warning symbols into the existing Warnings layer only.
    # No new layer/filter is created. Closures/roadworks/support layers are untouched.

    try:
        import json
        import statistics

        def _warn_symbol_clean(value):
            try:
                if pd.isna(value):
                    return ""
            except Exception:
                pass

            txt = str(value).strip()
            if txt.lower() in ["", "nan", "none", "nat", "<na>", "[]"]:
                return ""
            return txt

        known_warning_types = [
            "congestion_standstill",
            "congestion_slow",
            "congestion_heavy",
            "accident",
            "lane_closure",
            "full_closure",
            "road_damage",
            "emergency_phone_issue",
            "broken_down_vehicle",
            "heavy_goods_restriction",
            "traffic_management",
            "combined_traffic_info",
            "other_warning",
        ]

        def _warn_symbol_type(row):
            search_parts = []

            for col in [
                "warning_category",
                "primary_category",
                "secondary_category",
                "event_category",
                "object_type",
                "display_type",
                "title",
                "subtitle",
                "map_layer_summary",
                "dashboard_tooltip_text",
            ]:
                if col in row.index:
                    val = _warn_symbol_clean(row.get(col))
                    if val:
                        search_parts.append(val.lower())

            combined = " | ".join(search_parts)

            for wt in known_warning_types:
                if wt in combined:
                    return wt

            if "accident" in combined or "unfall" in combined:
                return "accident"
            if "lane" in combined or "fahrstreifen" in combined:
                return "lane_closure"
            if "full_closure" in combined or "vollsperrung" in combined:
                return "full_closure"
            if "standstill" in combined or "traffic_jam" in combined or "stau" in combined:
                return "congestion_standstill"
            if "congestion" in combined or "slow" in combined or "stockend" in combined:
                return "congestion_slow"
            if "heavy_goods" in combined or "hgv" in combined or "lkw" in combined or "truck" in combined:
                return "heavy_goods_restriction"
            if "damage" in combined or "schaden" in combined:
                return "road_damage"
            if "traffic_management" in combined or "verkehrsführung" in combined:
                return "traffic_management"

            return "other_warning"

        def _warn_symbol_coords_from_nested(obj):
            coords = []

            def visit(x):
                if len(coords) >= 80:
                    return

                if isinstance(x, dict):
                    lat_val = None
                    lon_val = None

                    for lk in ["lat", "latitude"]:
                        if lk in x:
                            lat_val = x.get(lk)
                            break

                    for lk in ["lon", "lng", "long", "longitude"]:
                        if lk in x:
                            lon_val = x.get(lk)
                            break

                    if lat_val is not None and lon_val is not None:
                        try:
                            lat = float(lat_val)
                            lon = float(lon_val)
                            if 45 <= lat <= 56 and 4 <= lon <= 16:
                                coords.append((lat, lon))
                        except Exception:
                            pass

                    for v in x.values():
                        visit(v)

                elif isinstance(x, (list, tuple)):
                    if len(x) >= 2 and not isinstance(x[0], (list, tuple, dict)):
                        try:
                            a = float(x[0])
                            b = float(x[1])

                            # [lng, lat]
                            if 4 <= a <= 16 and 45 <= b <= 56:
                                coords.append((b, a))
                                return

                            # [lat, lng]
                            if 45 <= a <= 56 and 4 <= b <= 16:
                                coords.append((a, b))
                                return
                        except Exception:
                            pass

                    for item in x:
                        visit(item)

            visit(obj)
            return coords

        def _warn_symbol_lat_lon(row):
            for lat_col, lon_col in [
                ("latitude", "longitude"),
                ("lat", "lon"),
                ("lat", "lng"),
                ("coordinate_lat", "coordinate_long"),
                ("coordinate_lat", "coordinate_lon"),
            ]:
                if lat_col in row.index and lon_col in row.index:
                    try:
                        lat = float(row.get(lat_col))
                        lon = float(row.get(lon_col))
                        if 45 <= lat <= 56 and 4 <= lon <= 16:
                            return lat, lon
                    except Exception:
                        pass

            for payload_col in [
                "map_payload_lnglat",
                "geometry_coordinates",
                "geometry",
                "map_geometry",
                "raw_json",
                "parsed_payload",
            ]:
                if payload_col not in row.index:
                    continue

                payload = row.get(payload_col)

                if isinstance(payload, str):
                    try:
                        payload = json.loads(payload)
                    except Exception:
                        pass

                coords = _warn_symbol_coords_from_nested(payload)

                if coords:
                    # Use middle coordinate so the symbol appears on the warning affected area/line
                    mid = coords[len(coords) // 2]
                    return mid[0], mid[1]

            return None, None

        warning_symbol_source = pd.DataFrame()

        # Strictly use warning-only dataframes already created by the map function.
        if "warning_points" in locals() and isinstance(warning_points, pd.DataFrame) and not warning_points.empty:
            warning_symbol_source = warning_points.copy()
        elif "warning_paths" in locals() and isinstance(warning_paths, pd.DataFrame) and not warning_paths.empty:
            warning_symbol_source = warning_paths.copy()

        if "warnings_fg" in locals() and isinstance(warning_symbol_source, pd.DataFrame) and not warning_symbol_source.empty:
            warning_symbol_source = warning_symbol_source.head(100).copy()

            seen_warning_symbols = set()

            for _, warning_row in warning_symbol_source.iterrows():
                lat, lon = _warn_symbol_lat_lon(warning_row)

                if lat is None or lon is None:
                    continue

                warning_type = _warn_symbol_type(warning_row)
                road_id = _warn_symbol_clean(warning_row.get("road_id", ""))

                dedupe_key = (
                    round(float(lat), 4),
                    round(float(lon), 4),
                    warning_type,
                    road_id,
                )

                if dedupe_key in seen_warning_symbols:
                    continue

                seen_warning_symbols.add(dedupe_key)

                tooltip_html = "<br>".join([
                    f"<b>Warning type:</b> {warning_type}",
                    f"<b>Road:</b> {road_id if road_id else 'Unknown'}",
                ])

                folium.Marker(
                    location=[lat, lon],
                    tooltip=folium.Tooltip(tooltip_html, sticky=True),
                    popup=folium.Popup(tooltip_html, max_width=300),
                    icon=folium.DivIcon(
                        html="""
                        <div style="
                            width:24px;
                            height:24px;
                            display:flex;
                            align-items:center;
                            justify-content:center;
                            font-size:20px;
                            line-height:20px;
                            font-weight:900;
                            filter: drop-shadow(0 2px 4px rgba(0,0,0,0.65));
                        ">⚠️</div>
                        """
                    ),
                ).add_to(warnings_fg)

    except Exception:
        pass

    folium.LayerControl(collapsed=False).add_to(m)

    if overlay_html:
        m.get_root().html.add_child(folium.Element(overlay_html))

    return m




@st.cache_data(ttl=3600)
def get_osrm_alternative_routes(origin_name, destination_name):
    origin = GERMAN_CITY_COORDS[origin_name]
    destination = GERMAN_CITY_COORDS[destination_name]

    routes = []

    try:
        url = (
            "https://router.project-osrm.org/route/v1/driving/"
            f"{origin[0]},{origin[1]};{destination[0]},{destination[1]}"
            "?overview=full&geometries=geojson&alternatives=true&steps=false"
        )

        response = requests.get(url, timeout=20)

        if response.status_code == 200:
            data = response.json()

            for i, route in enumerate(data.get("routes", [])[:3], start=1):
                coords = route.get("geometry", {}).get("coordinates", [])
                distance_km = route.get("distance", 0) / 1000
                duration_hours = route.get("duration", 0) / 3600

                if coords:
                    routes.append({
                        "route_label": "Fastest route" if i == 1 else f"OSRM alternative {i}",
                        "route_source": "OSRM alternative route",
                        "coords": coords,
                        "distance_km": distance_km,
                        "duration_hours": duration_hours,
                        "via": None,
                    })

    except Exception:
        pass

    return routes


@st.cache_data(ttl=3600)
def get_via_city_route(origin_name, via_name, destination_name):
    first_leg, first_dist, first_duration, first_source = get_route_geometry(origin_name, via_name)
    second_leg, second_dist, second_duration, second_source = get_route_geometry(via_name, destination_name)

    if not first_leg or not second_leg:
        return None

    coords = first_leg + second_leg[1:]

    distance_km = None
    if first_dist is not None and second_dist is not None:
        distance_km = first_dist + second_dist

    duration_hours = None
    if first_duration is not None and second_duration is not None:
        duration_hours = first_duration + second_duration

    return {
        "route_label": f"Via {via_name}",
        "route_source": "Waypoint alternative route",
        "coords": coords,
        "distance_km": distance_km,
        "duration_hours": duration_hours,
        "via": via_name,
    }


def get_alternative_route_candidates(origin_name, destination_name):
    routes = get_osrm_alternative_routes(origin_name, destination_name)

    if not routes:
        coords, distance_km, duration_hours, source = get_route_geometry(origin_name, destination_name)
        routes.append({
            "route_label": "Fastest route",
            "route_source": source,
            "coords": coords,
            "distance_km": distance_km,
            "duration_hours": duration_hours,
            "via": None,
        })

    via_candidates = [
        "Leipzig",
        "Nuremberg",
        "Frankfurt",
        "Dresden",
        "Stuttgart",
        "Hanover",
        "Cologne",
        "Mannheim",
    ]

    for via in via_candidates:
        if via in [origin_name, destination_name]:
            continue

        if len(routes) >= 5:
            break

        via_route = get_via_city_route(origin_name, via, destination_name)

        if via_route and via_route.get("coords"):
            existing_labels = {r["route_label"] for r in routes}
            if via_route["route_label"] not in existing_labels:
                routes.append(via_route)

    # Remove near-duplicate routes by rounded distance where possible
    cleaned = []
    seen_distance_keys = set()

    for route in routes:
        distance = route.get("distance_km")

        if distance is None:
            cleaned.append(route)
            continue

        key = round(distance / 10) * 10

        if key not in seen_distance_keys or route["route_label"] == "Fastest route":
            cleaned.append(route)
            seen_distance_keys.add(key)

    return cleaned[:5]


def bool_count(df, col):
    if df.empty or col not in df.columns:
        return 0
    return int((df[col] == True).sum())


def count_contains(df, col, pattern):
    if df.empty or col not in df.columns:
        return 0
    return int(df[col].astype(str).str.contains(pattern, case=False, na=False).sum())


def candidate_metrics_for_route(
    candidate,
    base_map_work,
    windows_df,
    route_buffer_km,
    planning_start_date,
    planning_end_date,
    operating_start,
    operating_end,
):
    coords = candidate.get("coords", [])

    candidate_map = base_map_work.copy()
    candidate_map["candidate_anchor_point"] = candidate_map["parsed_payload"].apply(representative_point)
    candidate_map["candidate_route_distance_km"] = candidate_map["candidate_anchor_point"].apply(
        lambda p: distance_to_route_km(p, coords)
    )

    candidate_map = candidate_map[
        candidate_map["candidate_route_distance_km"].notna()
        & (candidate_map["candidate_route_distance_km"] <= route_buffer_km)
    ].copy()

    candidate_roads = (
        sorted(candidate_map["road_id"].dropna().unique().tolist())
        if "road_id" in candidate_map.columns
        else []
    )

    if candidate_roads and not windows_df.empty and "road_id" in windows_df.columns:
        candidate_windows = windows_df[windows_df["road_id"].isin(candidate_roads)].copy()
        candidate_windows = apply_planning_context_filter(
            candidate_windows,
            planning_start_date,
            planning_end_date,
            operating_start,
            operating_end,
        )
    else:
        candidate_windows = pd.DataFrame()

    risk_objects = bool_count(candidate_map, "is_risk_layer")
    support_objects = bool_count(candidate_map, "is_support_layer")

    roadwork_count = count_contains(candidate_map, "dashboard_layer_type", "roadwork")
    closure_count = count_contains(candidate_map, "dashboard_layer_type", "closure")
    warning_count = count_contains(candidate_map, "dashboard_layer_type", "warning")
    parking_count = int((candidate_map["dashboard_layer_type"] == "lorry_parking_point").sum()) if "dashboard_layer_type" in candidate_map.columns else 0
    charging_count = int((candidate_map["dashboard_layer_type"] == "charging_station_point").sum()) if "dashboard_layer_type" in candidate_map.columns else 0

    high_pressure_windows = count_contains(candidate_windows, "window_pressure_bucket", "critical|high")
    night_windows = bool_count(candidate_windows, "is_night_window")
    cross_midnight_windows = bool_count(candidate_windows, "crosses_midnight")
    recurring_windows = bool_count(candidate_windows, "is_recurring_window")

    critical_closures = 0
    if not candidate_map.empty:
        closure_mask = candidate_map["dashboard_layer_type"].astype(str).str.contains("closure", case=False, na=False) if "dashboard_layer_type" in candidate_map.columns else False
        critical_mask = candidate_map["severity_bucket"].astype(str).str.contains("critical|high", case=False, na=False) if "severity_bucket" in candidate_map.columns else False
        critical_closures = int((closure_mask & critical_mask).sum())

    truck_constraint_count = 0

    for col in ["primary_category", "secondary_category", "display_name", "map_layer_summary"]:
        if col in candidate_map.columns:
            truck_constraint_count += int(
                candidate_map[col]
                .astype(str)
                .str.contains("width|speed|heavy|goods|truck|lorry|narrow|blocked", case=False, na=False)
                .sum()
            )

    pressure_sum = 0
    if not candidate_windows.empty and "freight_window_pressure_score" in candidate_windows.columns:
        pressure_sum = float(pd.to_numeric(candidate_windows["freight_window_pressure_score"], errors="coerce").fillna(0).sum())

    support_score = 0
    if not candidate_map.empty and "support_value_score" in candidate_map.columns:
        support_score = float(pd.to_numeric(candidate_map["support_value_score"], errors="coerce").fillna(0).sum())
    else:
        support_score = support_objects * 10

    return {
        "route_label": candidate.get("route_label"),
        "route_source": candidate.get("route_source"),
        "via": candidate.get("via"),
        "coords": coords,
        "distance_km": candidate.get("distance_km"),
        "duration_hours": candidate.get("duration_hours"),
        "route_roads": candidate_roads,
        "route_roads_count": len(candidate_roads),
        "risk_objects": risk_objects,
        "support_objects": support_objects,
        "roadwork_count": roadwork_count,
        "closure_count": closure_count,
        "warning_count": warning_count,
        "lorry_parking_count": parking_count,
        "charging_station_count": charging_count,
        "relevant_windows": len(candidate_windows),
        "high_pressure_windows": high_pressure_windows,
        "night_windows": night_windows,
        "cross_midnight_windows": cross_midnight_windows,
        "recurring_windows": recurring_windows,
        "critical_closures": critical_closures,
        "truck_constraint_count": truck_constraint_count,
        "pressure_sum": pressure_sum,
        "support_score_raw": support_score,
    }


def score_route_candidates(candidate_metrics, optimization_preference, max_extra_distance_pct):
    df = pd.DataFrame(candidate_metrics)

    if df.empty:
        return df, []

    df["distance_km"] = pd.to_numeric(df["distance_km"], errors="coerce")
    df["duration_hours"] = pd.to_numeric(df["duration_hours"], errors="coerce")

    min_distance = df["distance_km"].min(skipna=True)
    min_duration = df["duration_hours"].min(skipna=True)

    if pd.isna(min_distance) or min_distance == 0:
        df["extra_distance_pct"] = 0
    else:
        df["extra_distance_pct"] = ((df["distance_km"] - min_distance) / min_distance * 100).fillna(0)

    if pd.isna(min_duration) or min_duration == 0:
        df["extra_duration_pct"] = 0
    else:
        df["extra_duration_pct"] = ((df["duration_hours"] - min_duration) / min_duration * 100).fillna(0)

    risk_cols = [
        "risk_objects",
        "relevant_windows",
        "high_pressure_windows",
        "critical_closures",
        "truck_constraint_count",
        "pressure_sum",
    ]

    timing_cols = [
        "night_windows",
        "cross_midnight_windows",
        "recurring_windows",
        "high_pressure_windows",
    ]

    df["risk_burden"] = (
        df["risk_objects"] * 0.20
        + df["relevant_windows"] * 0.35
        + df["high_pressure_windows"] * 1.40
        + df["critical_closures"] * 5.00
        + df["truck_constraint_count"] * 1.20
        + df["pressure_sum"] * 0.02
    )

    df["timing_burden"] = (
        df["night_windows"] * 0.75
        + df["cross_midnight_windows"] * 0.85
        + df["recurring_windows"] * 0.45
        + df["high_pressure_windows"] * 0.90
    )

    df["support_strength"] = (
        df["support_objects"] * 1.00
        + df["lorry_parking_count"] * 1.20
        + df["charging_station_count"] * 0.80
        + df["support_score_raw"] * 0.03
    )

    def inverse_score(series):
        max_value = series.max()
        min_value = series.min()

        if pd.isna(max_value) or max_value == min_value:
            return pd.Series([100] * len(series), index=series.index)

        return 100 - ((series - min_value) / (max_value - min_value) * 100)

    def positive_score(series):
        max_value = series.max()
        min_value = series.min()

        if pd.isna(max_value) or max_value == min_value:
            return pd.Series([70] * len(series), index=series.index)

        return ((series - min_value) / (max_value - min_value) * 100)

    df["distance_score"] = 100 - (df["extra_distance_pct"] / max(max_extra_distance_pct, 1) * 100)
    df["distance_score"] = df["distance_score"].clip(lower=0, upper=100)

    df["duration_score"] = 100 - (df["extra_duration_pct"] / max(max_extra_distance_pct, 1) * 100)
    df["duration_score"] = df["duration_score"].clip(lower=0, upper=100)

    df["risk_score_component"] = inverse_score(df["risk_burden"])
    df["timing_score_component"] = inverse_score(df["timing_burden"])
    df["support_score_component"] = positive_score(df["support_strength"])

    weights = {
        "Balanced": {
            "distance": 0.25,
            "duration": 0.10,
            "risk": 0.35,
            "timing": 0.20,
            "support": 0.10,
        },
        "Lowest disruption risk": {
            "distance": 0.15,
            "duration": 0.05,
            "risk": 0.55,
            "timing": 0.20,
            "support": 0.05,
        },
        "Shortest distance": {
            "distance": 0.55,
            "duration": 0.20,
            "risk": 0.15,
            "timing": 0.05,
            "support": 0.05,
        },
        "Strongest support coverage": {
            "distance": 0.15,
            "duration": 0.05,
            "risk": 0.20,
            "timing": 0.10,
            "support": 0.50,
        },
        "Avoid night / cross-midnight windows": {
            "distance": 0.15,
            "duration": 0.05,
            "risk": 0.25,
            "timing": 0.50,
            "support": 0.05,
        },
    }

    w = weights.get(optimization_preference, weights["Balanced"])

    df["route_suitability_score"] = (
        df["distance_score"] * w["distance"]
        + df["duration_score"] * w["duration"]
        + df["risk_score_component"] * w["risk"]
        + df["timing_score_component"] * w["timing"]
        + df["support_score_component"] * w["support"]
    ).clip(lower=0, upper=100)

    df["is_detour_too_long"] = df["extra_distance_pct"] > max_extra_distance_pct

    feasible_df = df[df["is_detour_too_long"] == False].copy()

    if feasible_df.empty:
        best_idx = df["route_suitability_score"].idxmax()
    else:
        best_idx = feasible_df["route_suitability_score"].idxmax()

    df["recommendation_label"] = "Alternative"
    df.loc[df["route_label"] == "Fastest route", "recommendation_label"] = "Fastest route"
    df.loc[best_idx, "recommendation_label"] = "Recommended balanced route"

    if optimization_preference == "Lowest disruption risk":
        df.loc[best_idx, "recommendation_label"] = "Lowest-risk recommended route"
    elif optimization_preference == "Shortest distance":
        df.loc[best_idx, "recommendation_label"] = "Shortest-distance recommended route"
    elif optimization_preference == "Strongest support coverage":
        df.loc[best_idx, "recommendation_label"] = "Best-support recommended route"
    elif optimization_preference == "Avoid night / cross-midnight windows":
        df.loc[best_idx, "recommendation_label"] = "Best timing recommended route"

    details = df.to_dict("records")

    return df.sort_values("route_suitability_score", ascending=False), details




def readiness_status(label, count, good_when_zero=True):
    try:
        count = int(count)
    except Exception:
        count = 0

    if good_when_zero:
        if count == 0:
            return "Clear", "#065f46"
        if count <= 5:
            return "Watch", "#92400e"
        return "Review", "#991b1b"
    else:
        if count > 0:
            return "Available", "#065f46"
        return "Limited", "#92400e"


def simple_band_from_count(count, low=10, high=50):
    try:
        count = int(count)
    except Exception:
        return "Unknown"

    if count >= high:
        return "High"
    if count >= low:
        return "Moderate"
    if count > 0:
        return "Low"
    return "None"


def route_profile_width(vehicle_profile):
    profile_widths = {
        "Van 3.5t": 2.10,
        "Truck 7.5t": 2.35,
        "Truck 12t": 2.50,
        "Truck 40t": 2.55,
        "Custom": 2.55,
    }
    return profile_widths.get(vehicle_profile, 2.55)


def clean_index_label(value, band_fn=None):
    try:
        value = float(value)
    except Exception:
        return "Unknown"

    if band_fn:
        return f"{band_fn(value)} · Index {value:.0f}"
    return f"Index {value:.0f}"


with tab5:
    section_header(
        "Freight Route Command Centre",
        "Default view shows the full Germany freight-risk surface. Route planning mode filters disruptions and support assets by route, date range, weekday context and operating time."
    )

    map_work = map_view.copy()

    if "is_map_ready" in map_work.columns:
        map_work = map_work[map_work["is_map_ready"] == True]

    if "map_payload_lnglat" not in map_work.columns:
        st.error("map_payload_lnglat is missing from mart_map_layers_latest.")
        st.stop()

    map_work["parsed_payload"] = map_work["map_payload_lnglat"].apply(parse_map_payload)
    map_work = map_work[map_work["parsed_payload"].notna()].copy()

    route_mode = st.toggle("Enable route planning mode", value=False)

    # All operational layers are enabled by default.
    # Users can still toggle visibility inside the map using the built-in Leaflet layer control.
    selected_layers = [
        "roadwork_path",
        "closure_path",
        "warning_path",
        "warning_point",
        "lorry_parking_point",
        "charging_station_point",
    ]

    map_work = map_work[map_work["dashboard_layer_type"].isin(selected_layers)]

    # ============================================================
    # DEFAULT NATIONAL COMMAND CENTRE
    # ============================================================

    if not route_mode:
        st.markdown("### National operational surface")

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            kpi_card("Map objects", safe_num(len(map_work)), "Germany-wide map objects")
        with c2:
            risk_count = map_work[map_work["is_risk_layer"] == True].shape[0] if "is_risk_layer" in map_work.columns else 0
            kpi_card("Risk objects", safe_num(risk_count), "Roadworks, closures, warnings")
        with c3:
            support_count = map_work[map_work["is_support_layer"] == True].shape[0] if "is_support_layer" in map_work.columns else 0
            kpi_card("Support objects", safe_num(support_count), "Parking and charging")
        with c4:
            path_count = map_work[map_work["map_geometry_mode"] == "path"].shape[0] if "map_geometry_mode" in map_work.columns else 0
            kpi_card("Geometry paths", safe_num(path_count), "Affected event geometry")

        full_map = create_folium_command_map(map_work, selected_layers, route_mode=False)
        map_html = full_map.get_root().render()

        st.download_button(
            label="⬇️ Download national interactive map as HTML",
            data=map_html,
            file_name="autobahn_national_freight_risk_map.html",
            mime="text/html",
            use_container_width=True,
        )

        st_folium(
            full_map,
            width=None,
            height=680,
            returned_objects=[],
            use_container_width=True,
        )

        st.markdown("### National map object table")

        map_cols = [
            "road_id",
            "object_type",
            "display_name",
            "dashboard_layer_type",
            "map_geometry_mode",
            "severity_bucket",
            "primary_category",
            "dashboard_map_priority",
            "map_layer_summary",
        ]
        map_cols = [c for c in map_cols if c in map_work.columns]

        st.dataframe(
            map_work[map_cols].head(1000),
            use_container_width=True,
            height=380,
        )

    # ============================================================
    # ROUTE PLANNING COMMAND CENTRE
    # ============================================================

    else:
        st.markdown("### Route planning controls")

        city_names = list(GERMAN_CITY_COORDS.keys())
        today_date = pd.Timestamp.today().date()
        default_end_date = (pd.Timestamp.today() + pd.Timedelta(days=5)).date()

        rc1, rc2, rc3, rc4 = st.columns([1, 1, 1.4, 1])

        with rc1:
            origin_city = st.selectbox("Origin", city_names, index=city_names.index("Berlin"))
        with rc2:
            destination_city = st.selectbox("Destination", city_names, index=city_names.index("Munich"))
        with rc3:
            planning_range = st.date_input(
                "Planning date range",
                value=(today_date, default_end_date),
            )
        with rc4:
            route_buffer_km = 20

        tc1, tc2, tc3, tc4 = st.columns([1, 1, 1.25, 1])

        with tc1:
            operating_start = st.time_input("Operating window start", value=pd.Timestamp("06:00").time())
        with tc2:
            operating_end = st.time_input("Operating window end", value=pd.Timestamp("18:00").time())
        with tc3:
            optimization_preference = st.selectbox(
                "Route optimization preference",
                [
                    "Balanced",
                    "Lowest disruption risk",
                    "Shortest distance",
                    "Strongest support coverage",
                    "Avoid night / cross-midnight windows",
                ],
                index=0,
            )
        with tc4:
            max_extra_distance_pct = st.slider(
                "Alternative-route distance tolerance (%)",
                5,
                50,
                25,
                5,
                help="Used when comparing route candidates. Example: 25% means an alternative route can be up to 25% longer than the shortest route if it reduces risk or improves support.",
            )

        if origin_city == destination_city:
            st.warning("Origin and destination cannot be the same.")
            st.stop()

        if not isinstance(planning_range, tuple) or len(planning_range) != 2:
            st.warning("Select both planning start and planning end date.")
            st.stop()

        planning_start_date, planning_end_date = planning_range

        if planning_start_date > planning_end_date:
            st.warning("Planning start date must be before planning end date.")
            st.stop()

        # ------------------------------------------------------------
        # Alternative route generation + route scoring
        # ------------------------------------------------------------

        candidate_routes = get_alternative_route_candidates(origin_city, destination_city)

        candidate_metrics = [
            candidate_metrics_for_route(
                candidate,
                map_work,
                windows_view,
                route_buffer_km,
                planning_start_date,
                planning_end_date,
                operating_start,
                operating_end,
            )
            for candidate in candidate_routes
        ]

        route_score_df, route_candidate_details = score_route_candidates(
            candidate_metrics,
            optimization_preference,
            max_extra_distance_pct,
        )

        if route_score_df.empty:
            st.error("No route candidates could be generated.")
            st.stop()

        recommended_route_label = (
            route_score_df[
                route_score_df["recommendation_label"].astype(str).str.contains("recommended", case=False, na=False)
            ]["route_label"]
            .head(1)
            .iloc[0]
            if route_score_df["recommendation_label"].astype(str).str.contains("recommended", case=False, na=False).any()
            else route_score_df.iloc[0]["route_label"]
        )

        route_choice_options = route_score_df["route_label"].tolist()

        # ------------------------------------------------------------
        # Freight Planning Profile
        # ------------------------------------------------------------

        st.markdown("### Freight Planning Profile")

        st.markdown(
            """
            <div style="
                background:#0f172a;
                border-left:5px solid #38bdf8;
                border-radius:14px;
                padding:14px 18px;
                margin:8px 0 16px 0;
                color:#e5e7eb;
            ">
                This profile does not perform full truck navigation. It uses the available Autobahn data to flag
                route-relevant width restrictions, heavy-goods warnings, support availability and timing risks.
            </div>
            """,
            unsafe_allow_html=True,
        )

        fp1, fp2, fp3, fp4 = st.columns([1, 1, 1.2, 1.2])

        with fp1:
            vehicle_profile = st.selectbox(
                "Vehicle profile",
                ["Van 3.5t", "Truck 7.5t", "Truck 12t", "Truck 40t", "Custom"],
                index=3,
                help="Used to interpret width restrictions where width-limit data is available."
            )

        with fp2:
            default_width = route_profile_width(vehicle_profile)
            vehicle_width_m = st.number_input(
                "Vehicle width (m)",
                min_value=1.50,
                max_value=3.50,
                value=float(default_width),
                step=0.05,
                help="Used to flag roadworks where the available width is lower than the selected vehicle width."
            )

        with fp3:
            heavy_goods_sensitivity = True

        with fp4:
            support_priority = st.selectbox(
                "Support priority",
                ["Balanced support", "Prioritise lorry parking", "Prioritise charging"],
                index=0,
                help="Used to interpret whether nearby support assets match the selected planning need."
            )


        selected_route_label = st.selectbox(
            "Route option to inspect",
            route_choice_options,
            index=route_choice_options.index(recommended_route_label) if recommended_route_label in route_choice_options else 0,
        )

        selected_route_record = route_score_df[route_score_df["route_label"] == selected_route_label].iloc[0].to_dict()

        route_coords = selected_route_record["coords"]
        route_distance_km = selected_route_record.get("distance_km")
        route_duration_hours = selected_route_record.get("duration_hours")
        route_source = selected_route_record.get("route_source", "Route candidate")

        candidate_routes_for_map = route_score_df.to_dict("records")

        map_work["route_anchor_point"] = map_work["parsed_payload"].apply(representative_point)
        map_work["route_distance_km"] = map_work["route_anchor_point"].apply(
            lambda p: distance_to_route_km(p, route_coords)
        )

        route_map_work_all = map_work[
            map_work["route_distance_km"].notna()
            & (map_work["route_distance_km"] <= route_buffer_km)
        ].copy()

        route_roads = sorted(route_map_work_all["road_id"].dropna().unique().tolist()) if "road_id" in route_map_work_all.columns else []

        if len(route_roads) > 0 and not windows_view.empty and "road_id" in windows_view.columns:
            route_windows = windows_view[windows_view["road_id"].isin(route_roads)].copy()
            route_windows_context = apply_planning_context_filter(
                route_windows,
                planning_start_date,
                planning_end_date,
                operating_start,
                operating_end,
            )
        else:
            route_windows_context = pd.DataFrame()

        # Use planning context to narrow risk layers where possible.
        context_roads = (
            sorted(route_windows_context["road_id"].dropna().unique().tolist())
            if not route_windows_context.empty and "road_id" in route_windows_context.columns
            else []
        )

        if context_roads:
            risk_part = route_map_work_all[
                (route_map_work_all["is_risk_layer"] == True)
                & (route_map_work_all["road_id"].isin(context_roads))
            ].copy()
            support_part = route_map_work_all[
                route_map_work_all["is_support_layer"] == True
            ].copy()
            route_map_work = pd.concat([risk_part, support_part], ignore_index=True)
        else:
            route_map_work = route_map_work_all.copy()

        route_risk_count = route_map_work[route_map_work["is_risk_layer"] == True].shape[0] if "is_risk_layer" in route_map_work.columns else 0
        route_support_count = route_map_work[route_map_work["is_support_layer"] == True].shape[0] if "is_support_layer" in route_map_work.columns else 0

        night_window_count = route_windows_context[route_windows_context["is_night_window"] == True].shape[0] if not route_windows_context.empty and "is_night_window" in route_windows_context.columns else 0
        cross_midnight_count = route_windows_context[route_windows_context["crosses_midnight"] == True].shape[0] if not route_windows_context.empty and "crosses_midnight" in route_windows_context.columns else 0
        recurring_count = route_windows_context[route_windows_context["is_recurring_window"] == True].shape[0] if not route_windows_context.empty and "is_recurring_window" in route_windows_context.columns else 0

        high_pressure_count = 0
        if not route_windows_context.empty and "window_pressure_bucket" in route_windows_context.columns:
            high_pressure_count = route_windows_context[
                route_windows_context["window_pressure_bucket"]
                .astype(str)
                .str.contains("critical|high", case=False, na=False)
            ].shape[0]

        # ------------------------------------------------------------
        # Route Readiness Checklist
        # ------------------------------------------------------------

        width_conflict_count = 0
        if not route_map_work.empty and "width_limit_m" in route_map_work.columns:
            width_values = pd.to_numeric(route_map_work["width_limit_m"], errors="coerce")
            width_conflict_count = int((width_values.notna() & (width_values < float(vehicle_width_m))).sum())

        heavy_goods_flag_count = 0
        if heavy_goods_sensitivity and not route_map_work.empty:
            heavy_cols = [
                c for c in [
                    "is_heavy_goods_restriction",
                    "primary_category",
                    "secondary_category",
                    "display_name",
                    "map_layer_summary",
                    "dashboard_tooltip_text",
                ]
                if c in route_map_work.columns
            ]

            if heavy_cols:
                heavy_text = route_map_work[heavy_cols].astype(str).agg(" ".join, axis=1)
                heavy_goods_flag_count = int(
                    heavy_text.str.contains(
                        "heavy|goods|truck|lorry|schwerlast|lkw|hg|restriction",
                        case=False,
                        na=False,
                    ).sum()
                )

        lorry_support_count = 0
        charging_support_count = 0

        if not route_map_work.empty and "dashboard_layer_type" in route_map_work.columns:
            lorry_support_count = int((route_map_work["dashboard_layer_type"] == "lorry_parking_point").sum())
            charging_support_count = int((route_map_work["dashboard_layer_type"] == "charging_station_point").sum())

        if support_priority == "Prioritise lorry parking":
            support_match_count = lorry_support_count
            support_match_label = "Lorry parking support"
        elif support_priority == "Prioritise charging":
            support_match_count = charging_support_count
            support_match_label = "Charging support"
        else:
            support_match_count = lorry_support_count + charging_support_count
            support_match_label = "Balanced support"

        # HEAVY_GOODS_RISK_OVERRIDE_V4

        # Heavy-goods flags must come from risk/restriction objects only.

        # Lorry parking and charging are support assets, not heavy-goods risk flags.


        route_heavy_goods_risk_df = pd.DataFrame()


        if heavy_goods_sensitivity and not route_map_work.empty:

            heavy_candidate_df = route_map_work.copy()


            if "is_risk_layer" in heavy_candidate_df.columns:

                heavy_candidate_df = heavy_candidate_df[

                    heavy_candidate_df["is_risk_layer"] == True

                ].copy()


            if "dashboard_layer_type" in heavy_candidate_df.columns:

                heavy_candidate_df = heavy_candidate_df[

                    ~heavy_candidate_df["dashboard_layer_type"].isin(

                        ["lorry_parking_point", "charging_station_point"]

                    )

                ].copy()


            heavy_review_cols = [

                c for c in [

                    "is_heavy_goods_restriction",

                    "has_heavy_goods_restriction",

                    "primary_category",

                    "secondary_category",

                    "object_type",

                    "display_name",

                    "map_layer_summary",

                    "dashboard_tooltip_text",

                ]

                if c in heavy_candidate_df.columns

            ]


            if heavy_review_cols and not heavy_candidate_df.empty:

                heavy_review_text = heavy_candidate_df[heavy_review_cols].astype(str).agg(" ".join, axis=1)


                heavy_review_mask = heavy_review_text.str.contains(

                    "heavy_goods|heavy goods|heavy-goods|truck restriction|lorry restriction|hgv|lkw|schwerlast|goods restriction|truck ban|lorry ban|truck_restriction|lorry_restriction",

                    case=False,

                    na=False,

                )


                route_heavy_goods_risk_df = heavy_candidate_df[heavy_review_mask].copy()


                if not route_heavy_goods_risk_df.empty:

                    route_heavy_goods_risk_df["heavy_goods_flag_reason"] = (

                        "Matched heavy-goods / truck / lorry / HGV / LKW restriction text on a risk object. "

                        "Lorry parking and charging support assets are excluded."

                    )


        heavy_goods_flag_count = int(len(route_heavy_goods_risk_df))


        # ROUTE_READINESS_CARDS_SIMPLIFIED_V3


        route_risk_object_count = 0


        route_support_asset_count = 0


        high_pressure_window_count = 0


        night_cross_midnight_count = 0


        support_match_count = 0



        route_map_for_cards = route_map_work.copy() if "route_map_work" in locals() and route_map_work is not None else pd.DataFrame()


        route_windows_for_cards = route_windows_context.copy() if "route_windows_context" in locals() and route_windows_context is not None else pd.DataFrame()



        if not route_map_for_cards.empty and "dashboard_layer_type" in route_map_for_cards.columns:


            layer_text = route_map_for_cards["dashboard_layer_type"].astype(str)



            route_risk_object_count = int(


                layer_text.str.contains("roadwork|closure|warning|risk", case=False, na=False).sum()


            )



            route_support_asset_count = int(


                layer_text.isin(["lorry_parking_point", "charging_station_point"]).sum()


            )



            if "support_priority" not in locals():


                support_priority = "Balanced support"



            if support_priority == "Prioritise lorry parking":


                support_match_count = int((layer_text == "lorry_parking_point").sum())


            elif support_priority == "Prioritise charging":


                support_match_count = int((layer_text == "charging_station_point").sum())


            else:


                support_match_count = route_support_asset_count



        if not route_windows_for_cards.empty:


            if "window_pressure_bucket" in route_windows_for_cards.columns:


                high_pressure_window_count = int(


                    route_windows_for_cards["window_pressure_bucket"]


                    .astype(str)


                    .str.contains("critical|high", case=False, na=False)


                    .sum()


                )



            night_mask_for_cards = pd.Series(False, index=route_windows_for_cards.index)



            if "is_night_window" in route_windows_for_cards.columns:


                night_mask_for_cards = night_mask_for_cards | (route_windows_for_cards["is_night_window"] == True)



            if "crosses_midnight" in route_windows_for_cards.columns:


                night_mask_for_cards = night_mask_for_cards | (route_windows_for_cards["crosses_midnight"] == True)



            night_cross_midnight_count = int(night_mask_for_cards.sum())



        route_readiness_items = [



            (



                "Route risk objects",



                route_risk_object_count,



                "Roadworks, closures and warnings found near the inspected route",



                True,



            ),



            (



                "Support assets",



                route_support_asset_count,



                "Lorry parking and charging assets found near the inspected route",



                False,



            ),



            (



                "High-pressure windows",



                high_pressure_window_count,



                "Critical/high disruption windows in selected planning context",



                True,



            ),



            (



                "Night / cross-midnight",



                night_cross_midnight_count,



                "Night or overnight operational timing risk",



                True,



            ),



            (



                support_priority,



                support_match_count,



                "Nearby support assets matching selected support priority",



                False,



            ),



        ]

        st.markdown("### Route Readiness Checklist")

        rc_cols = st.columns(5)

        for idx, (label, count, note, good_when_zero) in enumerate(route_readiness_items):
            status, color = readiness_status(label, count, good_when_zero=good_when_zero)

            with rc_cols[idx]:
                st.markdown(
                    f"""
                    <div style="
                        background:#ffffff;
                        border-radius:16px;
                        padding:16px 18px;
                        min-height:148px;
                        border-top:6px solid {color};
                        box-shadow:0 8px 22px rgba(15,23,42,0.12);
                    ">
                        <div style="font-size:12px;color:#64748b;font-weight:800;letter-spacing:0.08em;text-transform:uppercase;">
                            {label}
                        </div>
                        <div style="font-size:28px;color:#0f172a;font-weight:900;margin-top:8px;">
                            {count}
                        </div>
                        <div style="font-size:15px;color:{color};font-weight:800;margin-top:4px;">
                            {status}
                        </div>
                        <div style="font-size:12px;color:#475569;margin-top:7px;line-height:1.35;">
                            {note}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        st.markdown(
            """
            <div style="
                background:#111827;
                border-left:5px solid #38bdf8;
                border-radius:14px;
                padding:13px 17px;
                margin:14px 0 20px 0;
                color:#e5e7eb;
                font-size:14px;
                line-height:1.45;
            ">
                <b>How to read this:</b> These are data-driven planning flags, not legal route permissions.
                Route risk and support cards are based on objects found near the inspected route. Width and heavy-goods checks are kept as background detail logic because those fields are sparse in the available data.
                Support is based on nearby lorry parking and charging assets within the selected route buffer.
            </div>
            """,
            unsafe_allow_html=True,
        )


        # ------------------------------------------------------------
        # ------------------------------------------------------------
        # Clickable route review details
        # ------------------------------------------------------------

        if "route_review_focus" not in st.session_state:
            st.session_state["route_review_focus"] = None

        def route_review_columns(df, candidates):
            if df is None or df.empty:
                return []
            return [c for c in candidates if c in df.columns]

        def route_review_display(df, candidates, max_rows=250):
            if df is None or df.empty:
                return pd.DataFrame()
            cols = route_review_columns(df, candidates)
            if not cols:
                return df.head(max_rows)
            return df[cols].head(max_rows).copy()

        base_map_cols = [
            "road_id",
            "object_type",
            "dashboard_layer_type",
            "display_name",
            "primary_category",
            "secondary_category",
            "severity_bucket",
            "status_bucket",
            "route_distance_km",
            "width_limit_m",
            "affected_length_km",
            "delay_minutes",
            "lorry_parking_spaces",
            "charging_point_count",
            "max_power_kw",
            "map_layer_summary",
            "dashboard_tooltip_text",
        ]

        base_window_cols = [
            "road_id",
            "event_type",
            "object_type",
            "window_start_at",
            "window_end_at",
            "window_pressure_bucket",
            "freight_window_pressure_score",
            "is_night_window",
            "crosses_midnight",
            "is_recurring_window",
            "frequency_type",
            "schedule_line",
            "title",
            "subtitle",
        ]

        if not route_map_work.empty and "width_limit_m" in route_map_work.columns:
            width_values_detail = pd.to_numeric(route_map_work["width_limit_m"], errors="coerce")
            width_detail_df = route_map_work[
                width_values_detail.notna() & (width_values_detail < float(vehicle_width_m))
            ].copy()
            if not width_detail_df.empty:
                width_detail_df["selected_vehicle_width_m"] = float(vehicle_width_m)
        else:
            width_detail_df = pd.DataFrame()

        if heavy_goods_sensitivity and not route_map_work.empty:
            review_heavy_cols = [
                c for c in [
                    "is_heavy_goods_restriction",
                    "has_heavy_goods_restriction",
                    "primary_category",
                    "secondary_category",
                    "display_name",
                    "map_layer_summary",
                    "dashboard_tooltip_text",
                ]
                if c in route_map_work.columns
            ]

            if review_heavy_cols:
                review_heavy_text = route_map_work[review_heavy_cols].astype(str).agg(" ".join, axis=1)
                heavy_detail_df = route_map_work[
                    review_heavy_text.str.contains(
                        "heavy|goods|truck|lorry|schwerlast|lkw|hg|restriction",
                        case=False,
                        na=False,
                    )
                ].copy()
            else:
                heavy_detail_df = pd.DataFrame()
        else:
            heavy_detail_df = pd.DataFrame()

        if not route_windows_context.empty and "window_pressure_bucket" in route_windows_context.columns:
            pressure_detail_df = route_windows_context[
                route_windows_context["window_pressure_bucket"]
                .astype(str)
                .str.contains("critical|high", case=False, na=False)
            ].copy()
        else:
            pressure_detail_df = pd.DataFrame()

        if not route_windows_context.empty:
            night_mask = pd.Series(False, index=route_windows_context.index)
            if "is_night_window" in route_windows_context.columns:
                night_mask = night_mask | (route_windows_context["is_night_window"] == True)
            if "crosses_midnight" in route_windows_context.columns:
                night_mask = night_mask | (route_windows_context["crosses_midnight"] == True)
            night_detail_df = route_windows_context[night_mask].copy()
        else:
            night_detail_df = pd.DataFrame()

        if not route_map_work.empty and "dashboard_layer_type" in route_map_work.columns:
            if support_priority == "Prioritise lorry parking":
                support_detail_df = route_map_work[
                    route_map_work["dashboard_layer_type"] == "lorry_parking_point"
                ].copy()
            elif support_priority == "Prioritise charging":
                support_detail_df = route_map_work[
                    route_map_work["dashboard_layer_type"] == "charging_station_point"
                ].copy()
            else:
                support_detail_df = route_map_work[
                    route_map_work["dashboard_layer_type"].isin(
                        ["lorry_parking_point", "charging_station_point"]
                    )
                ].copy()
        else:
            support_detail_df = pd.DataFrame()

        # HEAVY_GOODS_DETAIL_OVERRIDE_V4

        # The heavy-goods review table must open the corrected risk-only dataframe.


        if "route_heavy_goods_risk_df" in locals() and not route_heavy_goods_risk_df.empty:

            heavy_detail_df = route_heavy_goods_risk_df.copy()

        else:

            heavy_detail_df = pd.DataFrame()


        st.markdown("#### Open review details")

        # Width and heavy-goods remain background logic only.
        # They are not shown as buttons because those fields are sparse and usually return 0.
        if st.session_state.get("route_review_focus") in ["width", "heavy_goods"]:
            st.session_state["route_review_focus"] = None

        b1, b2, b3 = st.columns(3)

        with b1:
            if st.button(f"Pressure windows ({len(pressure_detail_df)})", use_container_width=True):
                st.session_state["route_review_focus"] = "pressure"

        with b2:
            if st.button(f"Night windows ({len(night_detail_df)})", use_container_width=True):
                st.session_state["route_review_focus"] = "night"

        with b3:
            if st.button(f"Support infra ({len(support_detail_df)})", use_container_width=True):
                st.session_state["route_review_focus"] = "support"

        review_focus = st.session_state.get("route_review_focus")

        if review_focus:
            st.markdown("### Review detail table")

            if review_focus == "width":
                st.markdown("#### Width issues")
                review_df = route_review_display(
                    width_detail_df,
                    ["road_id", "object_type", "display_name", "width_limit_m", "selected_vehicle_width_m", "route_distance_km", "map_layer_summary", "dashboard_tooltip_text"],
                )

            elif review_focus == "heavy_goods":
                st.markdown("#### Heavy-goods relevant risk objects")
                st.caption(
                    "This table excludes lorry parking and charging support assets. "
                    "It only shows route-relevant risk objects whose category or text indicates heavy-goods, truck, lorry, HGV, LKW or restriction relevance."
                )

                review_df = route_review_display(
                    heavy_detail_df,
                    base_map_cols,
                )

            elif review_focus == "pressure":
                st.markdown("#### High-pressure disruption windows")
                review_df = route_review_display(
                    pressure_detail_df,
                    base_window_cols,
                )

            elif review_focus == "night":
                st.markdown("#### Night / cross-midnight windows")
                review_df = route_review_display(
                    night_detail_df,
                    base_window_cols,
                )

            elif review_focus == "support":

                st.markdown("#### Nearby support infrastructure")

                st.caption(

                    "This section shows the real infrastructure behind the support score. "

                    "It separates lorry parking amenities from charging-station capability and removes null-only columns."

                )


                def support_blank_value(value):

                    try:

                        missing = pd.isna(value)

                        if isinstance(missing, bool) and missing:

                            return True

                    except Exception:

                        pass


                    value_text = str(value).strip()

                    return value_text in ["", "nan", "NaN", "None", "NaT", "<NA>", "[]"]


                def support_true_value(value):

                    if isinstance(value, bool):

                        return value

                    value_text = str(value).strip().lower()

                    return value_text in ["true", "1", "yes", "y"]


                def support_first_value(row, cols):

                    for col in cols:

                        if col in row.index:

                            value = row.get(col)

                            if not support_blank_value(value):

                                return value

                    return "—"


                def support_join_flags(row, mapping, fallback="Not listed"):

                    labels = []

                    for col, label in mapping:

                        if col in row.index and support_true_value(row.get(col)):

                            labels.append(label)

                    return ", ".join(labels) if labels else fallback


                def support_clean_table(df):

                    if df is None or df.empty:

                        return pd.DataFrame()


                    out = df.copy()


                    keep_cols = []

                    for col in out.columns:

                        has_any_value = False

                        for value in out[col].tolist():

                            if not support_blank_value(value):

                                has_any_value = True

                                break

                        if has_any_value:

                            keep_cols.append(col)


                    out = out[keep_cols].copy()


                    for col in out.columns:

                        out[col] = out[col].apply(lambda x: "—" if support_blank_value(x) else x)


                    return out


                def support_merge_with_prep(base_df, prep_df, preferred_keys):

                    if base_df is None or base_df.empty:

                        return pd.DataFrame()


                    if prep_df is None or prep_df.empty:

                        return base_df.copy()


                    possible_keys = [k for k in preferred_keys if k in base_df.columns and k in prep_df.columns]


                    if "identifier" in possible_keys and "road_id" in possible_keys:

                        keys = ["road_id", "identifier"]

                    elif "identifier" in possible_keys:

                        keys = ["identifier"]

                    elif "road_id" in possible_keys:

                        keys = ["road_id"]

                    else:

                        return base_df.copy()


                    prep_small = prep_df.drop_duplicates(subset=keys).copy()


                    return base_df.merge(

                        prep_small,

                        on=keys,

                        how="left",

                        suffixes=("", "_prep"),

                    )


                if not route_map_work.empty and "dashboard_layer_type" in route_map_work.columns:

                    support_all_df = route_map_work[

                        route_map_work["dashboard_layer_type"].isin(

                            ["lorry_parking_point", "charging_station_point"]

                        )

                    ].copy()

                else:

                    support_all_df = pd.DataFrame()


                if support_all_df.empty:

                    st.info("No support infrastructure found for the selected route buffer.")

                    review_df = pd.DataFrame()

                else:

                    parking_base_df = support_all_df[

                        support_all_df["dashboard_layer_type"] == "lorry_parking_point"

                    ].copy()


                    charging_base_df = support_all_df[

                        support_all_df["dashboard_layer_type"] == "charging_station_point"

                    ].copy()


                    parking_source_df = globals().get("prep_parking_df", pd.DataFrame())

                    charging_source_df = globals().get("prep_charging_df", pd.DataFrame())


                    parking_enriched_df = support_merge_with_prep(

                        parking_base_df,

                        parking_source_df,

                        ["road_id", "identifier"],

                    )


                    charging_enriched_df = support_merge_with_prep(

                        charging_base_df,

                        charging_source_df,

                        ["road_id", "identifier"],

                    )


                    parking_amenity_flags = [

                        ("has_toilet", "Toilet"),

                        ("has_shower", "Shower"),

                        ("has_wifi", "WiFi"),

                        ("has_fuel_station", "Fuel station"),

                        ("has_restaurant", "Restaurant"),

                        ("has_kiosk_or_shop", "Kiosk / shop"),

                        ("has_toll_terminal", "Toll terminal"),

                        ("has_docstop", "DocStop"),

                        ("has_charging_station", "Charging station"),

                        ("has_defibrillator", "Defibrillator"),

                        ("has_picnic_facility", "Picnic facility"),

                        ("has_trash_bin", "Trash bin"),

                        ("has_playground", "Playground"),

                        ("has_vending_machine", "Vending machine"),

                        ("has_hotel_or_motel", "Hotel / motel"),

                    ]


                    charging_connector_flags = [

                        ("has_dc_combo_ccs", "DC Combo CCS"),

                        ("has_chademo", "CHAdeMO"),

                        ("has_ac_type2_coupler", "AC Type 2 coupler"),

                        ("has_ac_type2_socket", "AC Type 2 socket"),

                        ("has_ac_schuko", "AC Schuko"),

                        ("has_dc_connector", "DC connector"),

                        ("has_ac_connector", "AC connector"),

                    ]


                    charging_feature_flags = [

                        ("is_deutschlandnetz_site", "Deutschlandnetz site"),

                        ("has_roof_coverage", "Roof coverage"),

                        ("has_lighting", "Lighting"),

                        ("has_ad_hoc_charging", "Ad-hoc charging"),

                        ("has_barrier_free_access", "Barrier-free access"),

                    ]


                    if not parking_enriched_df.empty:

                        parking_review_df = pd.DataFrame()

                        parking_review_df["road_id"] = parking_enriched_df.apply(

                            lambda r: support_first_value(r, ["road_id"]),

                            axis=1,

                        )

                        parking_review_df["distance_from_route_km"] = parking_enriched_df.apply(

                            lambda r: support_first_value(r, ["route_distance_km"]),

                            axis=1,

                        )

                        parking_review_df["parking_location"] = parking_enriched_df.apply(

                            lambda r: support_first_value(

                                r,

                                ["parking_display_name", "display_name", "parking_name", "parking_title_clean", "title", "identifier"],

                            ),

                            axis=1,

                        )

                        parking_review_df["lorry_spaces"] = parking_enriched_df.apply(

                            lambda r: support_first_value(r, ["lorry_parking_spaces", "lorry_parking_spaces_prep"]),

                            axis=1,

                        )

                        parking_review_df["car_spaces"] = parking_enriched_df.apply(

                            lambda r: support_first_value(r, ["car_parking_spaces", "car_parking_spaces_prep"]),

                            axis=1,

                        )

                        parking_review_df["capacity_bucket"] = parking_enriched_df.apply(

                            lambda r: support_first_value(r, ["lorry_capacity_bucket", "lorry_capacity_bucket_prep", "primary_category"]),

                            axis=1,

                        )

                        parking_review_df["available_amenities"] = parking_enriched_df.apply(

                            lambda r: support_join_flags(r, parking_amenity_flags, fallback="No amenity flags listed"),

                            axis=1,

                        )

                        parking_review_df["available_feature_descriptions"] = parking_enriched_df.apply(

                            lambda r: support_first_value(r, ["available_feature_descriptions", "available_feature_descriptions_prep"]),

                            axis=1,

                        )

                        parking_review_df["unavailable_feature_descriptions"] = parking_enriched_df.apply(

                            lambda r: support_first_value(r, ["unavailable_feature_descriptions", "unavailable_feature_descriptions_prep"]),

                            axis=1,

                        )

                        parking_review_df["support_summary"] = parking_enriched_df.apply(

                            lambda r: support_first_value(r, ["map_layer_summary", "dashboard_tooltip_text"]),

                            axis=1,

                        )

                        parking_review_df = support_clean_table(parking_review_df)

                    else:

                        parking_review_df = pd.DataFrame()


                    if not charging_enriched_df.empty:

                        charging_review_df = pd.DataFrame()

                        charging_review_df["road_id"] = charging_enriched_df.apply(

                            lambda r: support_first_value(r, ["road_id"]),

                            axis=1,

                        )

                        charging_review_df["distance_from_route_km"] = charging_enriched_df.apply(

                            lambda r: support_first_value(r, ["route_distance_km"]),

                            axis=1,

                        )

                        charging_review_df["charging_site"] = charging_enriched_df.apply(

                            lambda r: support_first_value(

                                r,

                                ["charging_display_name", "display_name", "charging_title_clean", "title", "identifier"],

                            ),

                            axis=1,

                        )

                        charging_review_df["charging_support_type"] = charging_enriched_df.apply(

                            lambda r: support_first_value(r, ["charging_type_group", "charging_type_group_prep", "primary_category"]),

                            axis=1,

                        )

                        charging_review_df["station_type"] = charging_enriched_df.apply(

                            lambda r: support_first_value(r, ["charging_station_type", "charging_station_type_prep", "display_type"]),

                            axis=1,

                        )

                        charging_review_df["operator"] = charging_enriched_df.apply(

                            lambda r: support_first_value(r, ["charging_operator", "charging_operator_prep"]),

                            axis=1,

                        )

                        charging_review_df["charging_points"] = charging_enriched_df.apply(

                            lambda r: support_first_value(r, ["charging_point_count", "charging_point_count_prep"]),

                            axis=1,

                        )

                        charging_review_df["max_power_kw"] = charging_enriched_df.apply(

                            lambda r: support_first_value(r, ["max_power_kw", "max_power_kw_prep"]),

                            axis=1,

                        )

                        charging_review_df["power_bucket"] = charging_enriched_df.apply(

                            lambda r: support_first_value(r, ["max_power_bucket", "max_power_bucket_prep", "primary_category"]),

                            axis=1,

                        )

                        charging_review_df["connector_support"] = charging_enriched_df.apply(

                            lambda r: support_join_flags(r, charging_connector_flags, fallback="Connector details not listed"),

                            axis=1,

                        )

                        charging_review_df["site_features"] = charging_enriched_df.apply(

                            lambda r: support_join_flags(r, charging_feature_flags, fallback="Site features not listed"),

                            axis=1,

                        )

                        charging_review_df["connector_descriptions"] = charging_enriched_df.apply(

                            lambda r: support_first_value(r, ["connector_descriptions", "connector_descriptions_prep"]),

                            axis=1,

                        )

                        charging_review_df["power_descriptions"] = charging_enriched_df.apply(

                            lambda r: support_first_value(r, ["power_descriptions", "power_descriptions_prep"]),

                            axis=1,

                        )

                        charging_review_df["support_summary"] = charging_enriched_df.apply(

                            lambda r: support_first_value(r, ["map_layer_summary", "dashboard_tooltip_text"]),

                            axis=1,

                        )

                        charging_review_df = support_clean_table(charging_review_df)

                    else:

                        charging_review_df = pd.DataFrame()


                    total_lorry_spaces = 0

                    if not parking_review_df.empty and "lorry_spaces" in parking_review_df.columns:

                        total_lorry_spaces = int(pd.to_numeric(parking_review_df["lorry_spaces"], errors="coerce").fillna(0).sum())


                    total_charging_points = 0

                    if not charging_review_df.empty and "charging_points" in charging_review_df.columns:

                        total_charging_points = int(pd.to_numeric(charging_review_df["charging_points"], errors="coerce").fillna(0).sum())


                    fast_charging_sites = 0

                    if not charging_review_df.empty and "charging_support_type" in charging_review_df.columns:

                        fast_charging_sites = int(

                            charging_review_df["charging_support_type"]

                            .astype(str)

                            .str.contains("fast|high_power|ultra", case=False, na=False)

                            .sum()

                        )


                    sm1, sm2, sm3, sm4 = st.columns(4)

                    with sm1:

                        st.metric("Lorry parking locations", len(parking_review_df))

                    with sm2:

                        st.metric("Lorry spaces shown", total_lorry_spaces)

                    with sm3:

                        st.metric("Charging stations", len(charging_review_df))

                    with sm4:

                        st.metric("Charging points shown", total_charging_points)


                    st.markdown("##### Charging support details")

                    if charging_review_df.empty:

                        st.info("No charging stations found inside the selected route buffer.")

                    else:

                        st.dataframe(

                            charging_review_df,

                            use_container_width=True,

                            height=320,

                            hide_index=True,

                        )


                    st.markdown("##### Lorry parking amenities")

                    if parking_review_df.empty:

                        st.info("No lorry parking locations found inside the selected route buffer.")

                    else:

                        st.dataframe(

                            parking_review_df,

                            use_container_width=True,

                            height=360,

                            hide_index=True,

                        )


                    review_df = pd.DataFrame()

            else:
                review_df = pd.DataFrame()

            if review_df.empty:
                st.info("No records found for this review area under the current route filters.")
            else:
                st.dataframe(
                    review_df,
                    use_container_width=True,
                    height=360,
                    hide_index=True,
                )
        else:
            st.info("Click one of the review buttons above to inspect the actual route items behind each checklist card.")

        # Executive route headline
        # ------------------------------------------------------------

        risk_driver = "route disruption objects"
        highest_pressure_road = "—"

        if not route_map_work.empty and "object_type" in route_map_work.columns and "is_risk_layer" in route_map_work.columns:
            risk_mix_for_headline = (
                route_map_work[route_map_work["is_risk_layer"] == True]["object_type"]
                .fillna("unknown")
                .value_counts()
            )
            if len(risk_mix_for_headline) > 0:
                risk_driver = str(risk_mix_for_headline.index[0]).replace("_", " ")

        if not route_windows_context.empty and "road_id" in route_windows_context.columns:
            if "freight_window_pressure_score" in route_windows_context.columns:
                road_pressure_for_headline = (
                    route_windows_context
                    .groupby("road_id", as_index=False)["freight_window_pressure_score"]
                    .sum()
                    .sort_values("freight_window_pressure_score", ascending=False)
                )
                if len(road_pressure_for_headline) > 0:
                    highest_pressure_road = road_pressure_for_headline.iloc[0]["road_id"]
            else:
                road_counts_for_headline = route_windows_context["road_id"].value_counts()
                if len(road_counts_for_headline) > 0:
                    highest_pressure_road = road_counts_for_headline.index[0]

        if high_pressure_count >= 100:
            pressure_label = "high"
            banner_color = "#7f1d1d"
            border_color = "#ef4444"
        elif high_pressure_count >= 30:
            pressure_label = "medium"
            banner_color = "#78350f"
            border_color = "#f59e0b"
        else:
            pressure_label = "controlled"
            banner_color = "#064e3b"
            border_color = "#10b981"

        headline_text = (
            f"{origin_city} → {destination_city} shows {pressure_label} planning pressure "
            f"between {planning_start_date} and {planning_end_date}, mainly driven by {risk_driver} "
            f"and disruption windows around {highest_pressure_road}."
        )

        action_text = (
            f"Planner focus: review {high_pressure_count:,} high-pressure windows, "
            f"{night_window_count:,} night windows and {cross_midnight_count:,} cross-midnight windows "
            f"before dispatching within the selected operating window."
        )

        st.markdown(
            f"""
            <div style="
                background:{banner_color};
                border:1px solid {border_color};
                color:white;
                border-radius:18px;
                padding:20px 22px;
                margin:18px 0 18px 0;
                box-shadow:0 8px 24px rgba(0,0,0,0.22);
            ">
                <div style="font-size:12px; text-transform:uppercase; letter-spacing:0.08em; color:#e5e7eb; font-weight:800;">
                    Route intelligence headline
                </div>
                <div style="font-size:24px; font-weight:900; margin-top:8px; line-height:1.25;">
                    {headline_text}
                </div>
                <div style="font-size:14px; margin-top:10px; color:#f3f4f6;">
                    {action_text}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        c1, c2, c3, c4 = st.columns(4)

        with c1:
            if route_distance_km:
                kpi_card("Distance", f"{route_distance_km:,.0f} km", "Estimated driving route")
            else:
                kpi_card("Distance", "—", "Fallback corridor")
        with c2:
            kpi_card("Route risk objects", safe_num(route_risk_count), f"Within {route_buffer_km} km")
        with c3:
            kpi_card("Support objects", safe_num(route_support_count), "Parking and charging")
        with c4:
            kpi_card("Route roads", safe_num(len(route_roads)), "Autobahn roads near route")

        c5, c6, c7, c8 = st.columns(4)

        with c5:
            kpi_card("Relevant windows", safe_num(len(route_windows_context)), f"{planning_start_date} → {planning_end_date}")
        with c6:
            kpi_card("Night windows", safe_num(night_window_count), "Night-time risk")
        with c7:
            kpi_card("Cross-midnight", safe_num(cross_midnight_count), "Overnight disruption")
        with c8:
            kpi_card("High pressure", safe_num(high_pressure_count), "High/critical planning windows")

        c9, c10, c11, c12 = st.columns(4)

        with c9:
            kpi_card("Recurring windows", safe_num(recurring_count), "Repeating disruption patterns")
        with c10:
            kpi_card("Route roads", safe_num(len(route_roads)), "Autobahn roads near route")
        with c11:
            kpi_card("Operating window", f"{operating_start.strftime('%H:%M')}–{operating_end.strftime('%H:%M')}", "Planner-selected")
        with c12:
            if context_roads:
                kpi_card("Context roads", safe_num(len(context_roads)), "Roads with matching windows")
            else:
                kpi_card("Context roads", "—", "No matching windows found")

        if context_roads:
            st.success(
                "Risk layers are narrowed to route roads with disruption windows matching the selected date range, weekday pattern and operating time. Support assets remain spatially filtered near the route."
            )
        else:
            st.info(
                "No exact date/time matching disruption windows found on the route roads. The map shows all spatially relevant route objects and support assets."
            )

        # ------------------------------------------------------------
        # Build in-map intelligence overlays
        # ------------------------------------------------------------

        route_road_display = ", ".join(route_roads[:10]) if route_roads else "No route roads detected"
        if len(route_roads) > 10:
            route_road_display += f" +{len(route_roads) - 10} more"

        layer_counts_for_route = (
            route_map_work["dashboard_layer_type"]
            .fillna("Unknown")
            .value_counts()
            .to_dict()
            if "dashboard_layer_type" in route_map_work.columns
            else {}
        )

        roadwork_count = layer_counts_for_route.get("roadwork_path", 0)
        closure_count = layer_counts_for_route.get("closure_path", 0)
        warning_count = layer_counts_for_route.get("warning_path", 0) + layer_counts_for_route.get("warning_point", 0)

        horizon_order = [
            "active_or_in_window",
            "next_24h",
            "next_72h",
            "next_7_days",
            "next_14_days",
            "next_30_days",
            "future_beyond_30_days",
        ]

        if not route_windows_context.empty and "planning_horizon_bucket" in route_windows_context.columns:
            horizon_counts_raw = (
                route_windows_context["planning_horizon_bucket"]
                .fillna("unknown")
                .value_counts()
                .to_dict()
            )
        else:
            horizon_counts_raw = {}

        total_horizon_windows = sum(horizon_counts_raw.values()) if horizon_counts_raw else 0

        horizon_rows_html = ""
        for bucket in horizon_order:
            count = int(horizon_counts_raw.get(bucket, 0))
            pct = (count / total_horizon_windows * 100) if total_horizon_windows else 0

            label = (
                bucket.replace("_", " ")
                .replace("next 24h", "next 24h")
                .replace("next 72h", "next 72h")
                .title()
            )

            horizon_rows_html += f"""
                <div style="display:flex; justify-content:space-between; gap:12px; margin:3px 0;">
                    <span>{label}</span>
                    <b>{count} <span style="color:#64748b;">({pct:.0f}%)</span></b>
                </div>
            """

        route_overlay_html = f"""
        <div style="
            position: fixed;
            top: 92px;
            left: 74px;
            z-index: 9999;
            background: rgba(15, 23, 42, 0.92);
            color: white;
            padding: 14px 16px;
            border-radius: 14px;
            width: 390px;
            box-shadow: 0 8px 24px rgba(0,0,0,0.35);
            font-family: Arial, sans-serif;
            border: 1px solid rgba(255,255,255,0.16);
        ">
            <div style="font-size: 11px; color:#94a3b8; text-transform:uppercase; letter-spacing:0.08em; font-weight:700;">
                Freight route plan
            </div>
            <div style="font-size: 21px; font-weight:800; margin-top:4px;">
                {origin_city} → {destination_city}
            </div>
            <div style="font-size: 12px; color:#cbd5e1; margin-top:4px;">
                {planning_start_date} to {planning_end_date} | {operating_start.strftime('%H:%M')}–{operating_end.strftime('%H:%M')} | ±{route_buffer_km} km route buffer
            </div>
            <div style="font-size: 12px; color:#e2e8f0; margin-top:8px;">
                <b>Route corridor roads:</b> {route_road_display}
            </div>
            <div style="
                display:grid;
                grid-template-columns: repeat(3, 1fr);
                gap: 8px;
                margin-top: 12px;
            ">
                <div style="background:#7f1d1d; border-radius:10px; padding:8px;">
                    <div style="font-size:10px; color:#fecaca;">Closures</div>
                    <div style="font-size:20px; font-weight:800;">{closure_count}</div>
                </div>
                <div style="background:#78350f; border-radius:10px; padding:8px;">
                    <div style="font-size:10px; color:#fde68a;">Roadworks</div>
                    <div style="font-size:20px; font-weight:800;">{roadwork_count}</div>
                </div>
                <div style="background:#713f12; border-radius:10px; padding:8px;">
                    <div style="font-size:10px; color:#fef08a;">Warnings</div>
                    <div style="font-size:20px; font-weight:800;">{warning_count}</div>
                </div>
            </div>
        </div>

        <div style="
            position: fixed;
            top: 305px;
            left: 74px;
            z-index: 9999;
            background: rgba(255, 255, 255, 0.94);
            color: #0f172a;
            padding: 13px 15px;
            border-radius: 14px;
            width: 300px;
            box-shadow: 0 8px 24px rgba(0,0,0,0.25);
            font-family: Arial, sans-serif;
            border: 1px solid rgba(15,23,42,0.12);
        ">
            <div style="font-size: 11px; color:#475569; text-transform:uppercase; letter-spacing:0.08em; font-weight:800; margin-bottom:8px;">
                Planning horizon on route
            </div>
            {horizon_rows_html}
        </div>
        """

        route_map = create_folium_command_map(
            route_map_work,
            selected_layers,
            route_mode=True,
            route_coords=route_coords,
            origin_city=origin_city,
            destination_city=destination_city,
            overlay_html=route_overlay_html,
            route_candidates=candidate_routes_for_map,
            recommended_route_label=recommended_route_label,
            selected_route_label=selected_route_label,
        )

        route_map_html = route_map.get_root().render()

        safe_origin = origin_city.lower().replace(" ", "_").replace("ü", "ue").replace("ö", "oe").replace("ä", "ae").replace("ß", "ss")
        safe_destination = destination_city.lower().replace(" ", "_").replace("ü", "ue").replace("ö", "oe").replace("ä", "ae").replace("ß", "ss")

        st.download_button(
            label="⬇️ Download this interactive route map as HTML",
            data=route_map_html,
            file_name=f"freight_route_{safe_origin}_to_{safe_destination}_{planning_start_date}_to_{planning_end_date}.html",
            mime="text/html",
            use_container_width=True,
        )

        st_folium(
            route_map,
            width=None,
            height=700,
            returned_objects=[],
            use_container_width=True,
        )

        # ------------------------------------------------------------
        # Alternative Route Advisor
        # ------------------------------------------------------------

        st.markdown("## Risk-Aware Alternative Route Advisor")

        if not route_score_df.empty:
            fastest_row = route_score_df[route_score_df["route_label"] == "Fastest route"]
            recommended_row = route_score_df[route_score_df["route_label"] == recommended_route_label]

            fastest = fastest_row.iloc[0].to_dict() if not fastest_row.empty else route_score_df.iloc[-1].to_dict()
            recommended = recommended_row.iloc[0].to_dict() if not recommended_row.empty else route_score_df.iloc[0].to_dict()

            fastest_hp = fastest.get("high_pressure_windows", 0)
            recommended_hp = recommended.get("high_pressure_windows", 0)

            if fastest_hp > 0:
                hp_change_pct = ((fastest_hp - recommended_hp) / fastest_hp) * 100
            else:
                hp_change_pct = 0

            fastest_risk = fastest.get("risk_objects", 0)
            recommended_risk = recommended.get("risk_objects", 0)

            if fastest_risk > 0:
                risk_change_pct = ((fastest_risk - recommended_risk) / fastest_risk) * 100
            else:
                risk_change_pct = 0

            extra_distance = recommended.get("extra_distance_pct", 0)
            recommended_score = recommended.get("route_suitability_score", 0)
            fastest_score = fastest.get("route_suitability_score", 0)

            if recommended.get("route_label") == fastest.get("route_label"):
                decision_sentence = (
                    "The fastest route remains the recommended option because the available alternatives do not reduce disruption pressure enough to justify the extra distance."
                )
                decision_color = "#1e3a8a"
            else:
                decision_sentence = (
                    f"{recommended.get('route_label')} is recommended because it provides a better risk-distance trade-off under the selected planning preference."
                )
                decision_color = "#064e3b"

            if extra_distance > max_extra_distance_pct:
                detour_sentence = (
                    f"However, this route exceeds the selected detour tolerance of {max_extra_distance_pct}% and should be reviewed carefully."
                )
            elif extra_distance > 0:
                detour_sentence = (
                    f"It adds {extra_distance:.1f}% distance compared with the fastest route."
                )
            else:
                detour_sentence = (
                    "It adds no extra distance compared with the fastest route."
                )

            if hp_change_pct > 0:
                pressure_sentence = f"It reduces high-pressure windows by {hp_change_pct:.1f}% compared with the fastest route."
            elif hp_change_pct < 0:
                pressure_sentence = f"It increases high-pressure windows by {abs(hp_change_pct):.1f}% compared with the fastest route."
            else:
                pressure_sentence = "It has the same number of high-pressure windows as the fastest route."

            if risk_change_pct > 0:
                risk_sentence = f"Total nearby risk objects are reduced by {risk_change_pct:.1f}%."
            elif risk_change_pct < 0:
                risk_sentence = f"Total nearby risk objects increase by {abs(risk_change_pct):.1f}%."
            else:
                risk_sentence = "Total nearby risk objects remain almost unchanged."

            st.markdown(
                f"""
                <div style="
                    background:{decision_color};
                    color:white;
                    border-radius:20px;
                    padding:22px 26px;
                    margin:18px 0 20px 0;
                    box-shadow:0 10px 28px rgba(0,0,0,0.25);
                ">
                    <div style="font-size:12px;text-transform:uppercase;letter-spacing:0.08em;color:#cbd5e1;font-weight:800;">
                        Recommended route decision
                    </div>
                    <div style="font-size:24px;font-weight:900;margin-top:8px;line-height:1.25;">
                        {decision_sentence}
                    </div>
                    <div style="font-size:14px;margin-top:12px;color:#e5e7eb;line-height:1.55;">
                        {detour_sentence} {pressure_sentence} {risk_sentence}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            card1, card2, card3 = st.columns(3)

            with card1:
                kpi_card(
                    "Fastest route suitability",
                    suitability_band_label(fastest_score),
                    f"Index {fastest_score:.0f} | {fastest.get('distance_km', 0):,.0f} km | {fastest.get('high_pressure_windows', 0):,} high-pressure windows",
                )

            with card2:
                kpi_card(
                    "Recommended suitability",
                    suitability_band_label(recommended_score),
                    f"Index {recommended_score:.0f} | {recommended.get('distance_km', 0):,.0f} km | {recommended.get('high_pressure_windows', 0):,} high-pressure windows",
                )

            with card3:
                kpi_card(
                    "Extra distance vs shortest",
                    f"{extra_distance:.1f}%",
                    f"Maximum accepted extra distance: {max_extra_distance_pct}%",
                )

            route_score_df = route_score_df.copy()

            route_score_df["why_this_route"] = route_score_df.apply(
                lambda r: (
                    "Recommended: best balance of distance, disruption pressure and support coverage."
                    if "recommended" in str(r.get("recommendation_label", "")).lower()
                    else (
                        "Rejected: detour is too long for the selected tolerance."
                        if bool(r.get("is_detour_too_long", False))
                        else (
                            "Fastest route baseline used for comparison."
                            if r.get("route_label") == "Fastest route"
                            else "Alternative candidate evaluated, but not stronger than the recommended route."
                        )
                    )
                ),
                axis=1,
            )

            comparison_cols = [
                "recommendation_label",
                "route_label",
                "distance_km",
                "extra_distance_pct",
                "duration_hours",
                "risk_objects",
                "support_objects",
                "roadwork_count",
                "closure_count",
                "warning_count",
                "relevant_windows",
                "high_pressure_windows",
                "night_windows",
                "cross_midnight_windows",
                "critical_closures",
                "truck_constraint_count",
                "route_suitability_score",
                "why_this_route",
            ]

            comparison_cols = [c for c in comparison_cols if c in route_score_df.columns]

            st.markdown("### Route Candidate Comparison")

            st.dataframe(
                route_score_df[comparison_cols].sort_values("route_suitability_score", ascending=False),
                use_container_width=True,
                height=310,
            )

            trade_df = route_score_df.copy()

            if "extra_distance_pct" in trade_df.columns and "risk_burden" in trade_df.columns:
                fig_tradeoff = px.scatter(
                    trade_df,
                    x="extra_distance_pct",
                    y="risk_burden",
                    size="support_objects",
                    color="recommendation_label",
                    hover_name="route_label",
                    hover_data=[
                        "distance_km",
                        "risk_objects",
                        "high_pressure_windows",
                        "night_windows",
                        "cross_midnight_windows",
                        "support_objects",
                        "route_suitability_score",
                    ],
                    title="Route trade-off: extra distance versus disruption burden",
                )
                fig_tradeoff.update_layout(
                    height=430,
                    margin=dict(l=20, r=20, t=60, b=20),
                    xaxis_title="Extra distance compared with shortest route (%)",
                    yaxis_title="Disruption burden score",
                )
                st.plotly_chart(fig_tradeoff, use_container_width=True)

        else:
            st.info("No candidate route scores available.")

        # ------------------------------------------------------------
        # Why this route is risky
        # ------------------------------------------------------------

        st.markdown("## Why this route is risky")

        a1, a2 = st.columns([1, 1])

        with a1:
            st.markdown("### Risk composition by type")

            if not route_map_work.empty and "is_risk_layer" in route_map_work.columns:
                risk_mix = route_map_work[route_map_work["is_risk_layer"] == True].copy()

                if not risk_mix.empty and "object_type" in risk_mix.columns:
                    if "severity_bucket" not in risk_mix.columns:
                        risk_mix["severity_bucket"] = "unknown"

                    risk_comp = (
                        risk_mix
                        .groupby(["object_type", "severity_bucket"], as_index=False)
                        .size()
                        .rename(columns={"size": "objects"})
                    )

                    fig_risk = px.bar(
                        risk_comp,
                        x="objects",
                        y="object_type",
                        color="severity_bucket",
                        orientation="h",
                        title="Risk objects by type and severity",
                    )
                    fig_risk.update_layout(
                        height=420,
                        yaxis={"categoryorder": "total ascending"},
                        margin=dict(l=20, r=20, t=60, b=20),
                    )
                    st.plotly_chart(fig_risk, use_container_width=True)
                else:
                    st.info("No risk objects found for this route.")
            else:
                st.info("Risk layer fields are unavailable.")

        with a2:
            st.markdown("### Planning horizon distribution")

            if not route_windows_context.empty and "planning_horizon_bucket" in route_windows_context.columns:
                horizon_chart = (
                    route_windows_context["planning_horizon_bucket"]
                    .fillna("unknown")
                    .value_counts()
                    .reset_index()
                )
                horizon_chart.columns = ["planning_horizon_bucket", "windows"]

                horizon_order = [
                    "active_or_in_window",
                    "next_24h",
                    "next_72h",
                    "next_7_days",
                    "next_14_days",
                    "next_30_days",
                    "future_beyond_30_days",
                ]

                horizon_chart["order"] = horizon_chart["planning_horizon_bucket"].apply(
                    lambda x: horizon_order.index(x) if x in horizon_order else 99
                )
                horizon_chart = horizon_chart.sort_values("order")

                fig_horizon = px.bar(
                    horizon_chart,
                    x="planning_horizon_bucket",
                    y="windows",
                    title="When route disruption windows become relevant",
                )
                fig_horizon.update_layout(
                    height=420,
                    margin=dict(l=20, r=20, t=60, b=80),
                    xaxis_tickangle=-25,
                )
                st.plotly_chart(fig_horizon, use_container_width=True)
            else:
                st.info("No planning horizon data found for this route.")

        st.markdown("### Pressure by Autobahn on the route")

        if not route_windows_context.empty and "road_id" in route_windows_context.columns:
            if "freight_window_pressure_score" in route_windows_context.columns:
                pressure_by_road = (
                    route_windows_context
                    .groupby("road_id", as_index=False)
                    .agg(
                        total_pressure=("freight_window_pressure_score", "sum"),
                        windows=("freight_window_pressure_score", "count"),
                    )
                    .sort_values("total_pressure", ascending=False)
                    .head(15)
                )

                fig_road_pressure = px.bar(
                    pressure_by_road,
                    x="total_pressure",
                    y="road_id",
                    orientation="h",
                    hover_data=["windows"],
                    title="Autobahn sections driving route pressure",
                )
                fig_road_pressure.update_layout(
                    height=430,
                    yaxis={"categoryorder": "total ascending"},
                    margin=dict(l=20, r=20, t=60, b=20),
                )
                st.plotly_chart(fig_road_pressure, use_container_width=True)
            else:
                road_counts = (
                    route_windows_context["road_id"]
                    .value_counts()
                    .head(15)
                    .reset_index()
                )
                road_counts.columns = ["road_id", "windows"]

                fig_road_pressure = px.bar(
                    road_counts,
                    x="windows",
                    y="road_id",
                    orientation="h",
                    title="Autobahn sections with most matching windows",
                )
                fig_road_pressure.update_layout(
                    height=430,
                    yaxis={"categoryorder": "total ascending"},
                    margin=dict(l=20, r=20, t=60, b=20),
                )
                st.plotly_chart(fig_road_pressure, use_container_width=True)
        else:
            st.info("No route-specific window data available for pressure by road.")

        # ------------------------------------------------------------
        # When this route is risky
        # ------------------------------------------------------------

        st.markdown("## When this route is risky")

        planning_start_ts = pd.Timestamp.combine(planning_start_date, pd.Timestamp("00:00").time())
        planning_end_ts = pd.Timestamp.combine(planning_end_date, pd.Timestamp("23:59").time())

        if not route_windows_context.empty and {"window_start_at", "window_end_at", "road_id"}.issubset(route_windows_context.columns):
            timeline_df = route_windows_context.copy()
            timeline_df["window_start_at"] = pd.to_datetime(timeline_df["window_start_at"], errors="coerce")
            timeline_df["window_end_at"] = pd.to_datetime(timeline_df["window_end_at"], errors="coerce")
            timeline_df = timeline_df.dropna(subset=["window_start_at", "window_end_at"])

            timeline_df["visual_start_at"] = timeline_df["window_start_at"].apply(lambda x: max(x, planning_start_ts))
            timeline_df["visual_end_at"] = timeline_df["window_end_at"].apply(lambda x: min(x, planning_end_ts))

            timeline_df = timeline_df[timeline_df["visual_end_at"] > timeline_df["visual_start_at"]].copy()

            if "freight_window_pressure_score" in timeline_df.columns:
                timeline_df = timeline_df.sort_values("freight_window_pressure_score", ascending=False).head(80)
            else:
                timeline_df = timeline_df.head(80)

            if not timeline_df.empty:
                color_col = "window_pressure_bucket" if "window_pressure_bucket" in timeline_df.columns else "disruption_type"

                fig_timeline = px.timeline(
                    timeline_df,
                    x_start="visual_start_at",
                    x_end="visual_end_at",
                    y="road_id",
                    color=color_col,
                    hover_data=[
                        c for c in [
                            "disruption_type",
                            "disruption_category",
                            "planning_horizon_bucket",
                            "is_night_window",
                            "crosses_midnight",
                            "is_recurring_window",
                            "dispatcher_planning_action",
                            "title",
                        ]
                        if c in timeline_df.columns
                    ],
                    title=f"Disruption windows clipped to selected planning period: {planning_start_date} to {planning_end_date}",
                )
                fig_timeline.update_yaxes(autorange="reversed")
                fig_timeline.update_xaxes(range=[planning_start_ts, planning_end_ts])
                fig_timeline.update_layout(
                    height=520,
                    margin=dict(l=20, r=20, t=60, b=20),
                )
                st.plotly_chart(fig_timeline, use_container_width=True)
            else:
                st.info("No disruption windows overlap the selected planning range after clipping.")
        else:
            st.info("Timeline requires window_start_at, window_end_at and road_id.")

        st.markdown("### Hour-level route risk heatmap")

        def build_hourly_route_heatmap(windows_df, start_date, end_date):
            if windows_df.empty or "window_start_at" not in windows_df.columns or "window_end_at" not in windows_df.columns:
                return pd.DataFrame()

            rows = []
            date_range = pd.date_range(start_date, end_date, freq="D")

            working = windows_df.copy()
            working["window_start_at"] = pd.to_datetime(working["window_start_at"], errors="coerce")
            working["window_end_at"] = pd.to_datetime(working["window_end_at"], errors="coerce")
            working = working.dropna(subset=["window_start_at", "window_end_at"])

            for d in date_range:
                for h in range(24):
                    slot_start = pd.Timestamp.combine(d.date(), pd.Timestamp(f"{h:02d}:00").time())
                    slot_end = slot_start + pd.Timedelta(hours=1)

                    active = working[
                        (working["window_start_at"] < slot_end)
                        & (working["window_end_at"] > slot_start)
                    ].copy()

                    if active.empty:
                        pressure = 0
                        windows = 0
                    else:
                        windows = len(active)
                        if "freight_window_pressure_score" in active.columns:
                            pressure = pd.to_numeric(active["freight_window_pressure_score"], errors="coerce").fillna(0).sum()
                        else:
                            pressure = windows

                    rows.append({
                        "date": d.strftime("%d %b"),
                        "hour": f"{h:02d}:00",
                        "active_windows": windows,
                        "window_pressure_load": pressure,
                    })

            return pd.DataFrame(rows)

        heatmap_df = build_hourly_route_heatmap(route_windows_context, planning_start_date, planning_end_date)

        if not heatmap_df.empty:
            fig_heatmap = px.density_heatmap(
                heatmap_df,
                x="hour",
                y="date",
                z="window_pressure_load",
                histfunc="sum",
                title="Hourly route pressure load across selected planning dates",
                color_continuous_scale="Cividis",
                labels={
                    "hour": "Hour of day",
                    "date": "Planning date",
                    "window_pressure_load": "Window pressure load",
                },
            )
            fig_heatmap.update_layout(
                height=430,
                coloraxis_colorbar_title_text="Window pressure load",
                margin=dict(l=20, r=20, t=60, b=40),
            )
            st.plotly_chart(fig_heatmap, use_container_width=True)
        else:
            st.info("No hourly route heatmap could be created for the selected planning range.")

        st.markdown("### Weekday and operating-time context")

        w1, w2, w3, w4 = st.columns(4)

        operating_overlap_count = (
            route_windows_context[route_windows_context["operating_time_overlap"] == True].shape[0]
            if not route_windows_context.empty and "operating_time_overlap" in route_windows_context.columns
            else 0
        )

        weekday_overlap_count = (
            route_windows_context[route_windows_context["weekday_overlap"] == True].shape[0]
            if not route_windows_context.empty and "weekday_overlap" in route_windows_context.columns
            else 0
        )

        with w1:
            kpi_card("Operating-time matches", safe_num(operating_overlap_count), "Windows overlapping selected operating time")
        with w2:
            kpi_card("Weekday matches", safe_num(weekday_overlap_count), "Windows active on selected weekdays")
        with w3:
            kpi_card("Night windows", safe_num(night_window_count), "Night-time risk")
        with w4:
            kpi_card("Cross-midnight", safe_num(cross_midnight_count), "Overnight disruption")

        # ------------------------------------------------------------
        # Support along the route
        # ------------------------------------------------------------

        st.markdown("## Support along the route")

        if not route_map_work.empty and "road_id" in route_map_work.columns:
            support_risk_df = route_map_work.copy()

            support_risk_df["risk_objects"] = support_risk_df["is_risk_layer"].apply(lambda x: 1 if x is True else 0) if "is_risk_layer" in support_risk_df.columns else 0
            support_risk_df["lorry_parking"] = support_risk_df["dashboard_layer_type"].apply(lambda x: 1 if x == "lorry_parking_point" else 0) if "dashboard_layer_type" in support_risk_df.columns else 0
            support_risk_df["charging_stations"] = support_risk_df["dashboard_layer_type"].apply(lambda x: 1 if x == "charging_station_point" else 0) if "dashboard_layer_type" in support_risk_df.columns else 0

            support_by_road = (
                support_risk_df
                .groupby("road_id", as_index=False)
                .agg(
                    risk_objects=("risk_objects", "sum"),
                    lorry_parking=("lorry_parking", "sum"),
                    charging_stations=("charging_stations", "sum"),
                )
            )

            support_by_road["total_objects"] = (
                support_by_road["risk_objects"]
                + support_by_road["lorry_parking"]
                + support_by_road["charging_stations"]
            )

            support_by_road = support_by_road.sort_values("total_objects", ascending=False).head(15)

            support_long = support_by_road.melt(
                id_vars="road_id",
                value_vars=["risk_objects", "lorry_parking", "charging_stations"],
                var_name="measure",
                value_name="count",
            )

            fig_support = px.bar(
                support_long,
                x="count",
                y="road_id",
                color="measure",
                orientation="h",
                title="Risk and support coverage by Autobahn section",
            )
            fig_support.update_layout(
                height=430,
                yaxis={"categoryorder": "total ascending"},
                margin=dict(l=20, r=20, t=60, b=20),
            )
            st.plotly_chart(fig_support, use_container_width=True)
        else:
            st.info("No route support/risk objects available by road.")

        # ------------------------------------------------------------
        # Planner Action Board
        # ------------------------------------------------------------

        st.markdown("## Planner Action Board")

        if high_pressure_count >= 100:
            planning_stance = "Proceed with caution"
            planning_detail = "High number of pressure windows detected. Add buffer time and review timing before dispatch."
        elif night_window_count >= 30 or cross_midnight_count >= 30:
            planning_stance = "Avoid weak overnight planning"
            planning_detail = "Night and cross-midnight windows are material. Prefer daytime operation where possible."
        elif route_risk_count >= 100:
            planning_stance = "Monitor route before dispatch"
            planning_detail = "Route has many risk objects, but pressure is not extreme in the selected context."
        else:
            planning_stance = "Route acceptable"
            planning_detail = "No major route pressure concentration detected in the selected planning context."

        if route_support_count >= route_risk_count * 0.5:
            support_note = "Support coverage appears available near the route."
        elif route_support_count > 0:
            support_note = "Support exists, but coverage should be checked near high-pressure sections."
        else:
            support_note = "Support assets are limited near the selected route corridor."

        ac1, ac2, ac3 = st.columns(3)

        with ac1:
            st.markdown(
                f"""
                <div class="section-card">
                    <div class="kpi-label">Recommended planning stance</div>
                    <div style="font-size:1.45rem;font-weight:850;color:#111827;margin-top:8px;">{planning_stance}</div>
                    <div class="kpi-note">{planning_detail}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with ac2:
            st.markdown(
                f"""
                <div class="section-card">
                    <div class="kpi-label">Highest pressure road</div>
                    <div style="font-size:1.45rem;font-weight:850;color:#111827;margin-top:8px;">{highest_pressure_road}</div>
                    <div class="kpi-note">Main road segment driving the selected planning pressure.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with ac3:
            st.markdown(
                f"""
                <div class="section-card">
                    <div class="kpi-label">Support note</div>
                    <div style="font-size:1.1rem;font-weight:750;color:#111827;margin-top:8px;">{support_note}</div>
                    <div class="kpi-note">Use parking and charging visibility to plan contingency stops.</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("## Priority Route Disruption Windows")

        if not route_windows_context.empty:
            f1, f2, f3 = st.columns(3)

            with f1:
                only_high_pressure = st.checkbox("Show only high / critical pressure", value=True)
            with f2:
                only_night_or_midnight = st.checkbox("Show only night or cross-midnight", value=False)
            with f3:
                top_n_windows = st.slider("Number of windows to show", 50, 500, 150, 50)

            priority_windows = route_windows_context.copy()

            if only_high_pressure and "window_pressure_bucket" in priority_windows.columns:
                priority_windows = priority_windows[
                    priority_windows["window_pressure_bucket"]
                    .astype(str)
                    .str.contains("critical|high", case=False, na=False)
                ]

            if only_night_or_midnight:
                night_mask = priority_windows["is_night_window"] == True if "is_night_window" in priority_windows.columns else False
                midnight_mask = priority_windows["crosses_midnight"] == True if "crosses_midnight" in priority_windows.columns else False
                priority_windows = priority_windows[night_mask | midnight_mask]

            window_cols = [
                "road_id",
                "disruption_type",
                "disruption_category",
                "window_start_at",
                "window_end_at",
                "planning_horizon_bucket",
                "is_night_window",
                "crosses_midnight",
                "is_recurring_window",
                "active_weekday_list",
                "operating_time_overlap",
                "weekday_overlap",
                "freight_window_pressure_score",
                "window_pressure_bucket",
                "dispatcher_planning_action",
                "title",
            ]

            window_cols = [c for c in window_cols if c in priority_windows.columns]

            if not priority_windows.empty and window_cols:
                sort_col = "freight_window_pressure_score" if "freight_window_pressure_score" in priority_windows.columns else window_cols[0]

                priority_display = (
                    priority_windows[window_cols]
                    .sort_values(sort_col, ascending=False)
                    .head(top_n_windows)
                    .rename(columns={
                        "road_id": "Road",
                        "disruption_type": "Disruption type",
                        "disruption_category": "Disruption category",
                        "window_start_at": "Window start",
                        "window_end_at": "Window end",
                        "planning_horizon_bucket": "Planning horizon",
                        "is_night_window": "Night window",
                        "crosses_midnight": "Crosses midnight",
                        "is_recurring_window": "Recurring window",
                        "active_weekday_list": "Active weekdays",
                        "operating_time_overlap": "Matches selected operating time",
                        "weekday_overlap": "Matches selected weekdays",
                        "freight_window_pressure_score": "Window pressure index",
                        "window_pressure_bucket": "Pressure band",
                        "dispatcher_planning_action": "Planning action",
                        "title": "Event title",
                    })
                )

                st.dataframe(
                    priority_display,
                    use_container_width=True,
                    height=380,
                )
            else:
                st.warning("No priority windows match the selected filters.")
        else:
            st.warning("No disruption windows match the selected date range, weekday context and operating time.")

        st.markdown("## Route Object Drilldown")

        if not route_map_work.empty:
            d1, d2, d3 = st.columns(3)

            with d1:
                drill_object_type = st.selectbox(
                    "Object group",
                    options=["All", "Risk only", "Support only"],
                    index=0,
                )
            with d2:
                if "object_type" in route_map_work.columns:
                    drill_types = ["All"] + sorted(route_map_work["object_type"].dropna().unique().tolist())
                else:
                    drill_types = ["All"]
                drill_type = st.selectbox("Object type", options=drill_types, index=0)
            with d3:
                top_n_objects = st.slider("Number of objects to show", 50, 1000, 250, 50)

            drill_df = route_map_work.copy()

            if drill_object_type == "Risk only" and "is_risk_layer" in drill_df.columns:
                drill_df = drill_df[drill_df["is_risk_layer"] == True]
            elif drill_object_type == "Support only" and "is_support_layer" in drill_df.columns:
                drill_df = drill_df[drill_df["is_support_layer"] == True]

            if drill_type != "All" and "object_type" in drill_df.columns:
                drill_df = drill_df[drill_df["object_type"] == drill_type]

            map_cols = [
                "road_id",
                "object_type",
                "display_name",
                "dashboard_layer_type",
                "map_geometry_mode",
                "severity_bucket",
                "primary_category",
                "route_distance_km",
                "dashboard_map_priority",
                "map_layer_summary",
            ]

            map_cols = [c for c in map_cols if c in drill_df.columns]

            if not drill_df.empty and map_cols:
                sort_col = "route_distance_km" if "route_distance_km" in drill_df.columns else map_cols[0]

                st.dataframe(
                    drill_df[map_cols].sort_values(sort_col).head(top_n_objects),
                    use_container_width=True,
                    height=420,
                )
            else:
                st.warning("No route objects match the selected drilldown filters.")
        else:
            st.info("No route map objects found.")

# ============================================================
# TAB 6: METHODOLOGY
# ============================================================

with tab6:
    st.markdown("## Methodology and Project Logic")
    st.caption("How the Autobahn Freight Risk Intelligence system collects, prepares, scores and visualizes freight-relevant Autobahn disruption data.")

    st.markdown(
        """
        <div class="method-card">
            <h3>Project purpose</h3>
            <p>
                This project uses German Autobahn API data to analyse roadworks, closures, warnings, lorry parking and charging stations.
                The aim is to turn raw road-event and infrastructure data into road-level and route-level freight planning insights.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)

    m1, m2 = st.columns(2)

    with m1:
        st.markdown(
            """
            <div class="method-card">
                <h3>Data pipeline</h3>
                <p>
                    Data is collected from the Autobahn API using Airflow snapshots, stored in PostgreSQL raw tables,
                    transformed with dbt into staging, prep and mart models, and then visualized in Streamlit.
                </p>
                <p>
                    The final app uses dbt marts for executive KPIs, road intelligence, route planning, disruption windows and map layers.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with m2:
        st.markdown(
            """
            <div class="method-card">
                <h3>Core data sources</h3>
                <p>
                    The main risk event sources are roadworks, closures and warnings.
                    The support infrastructure sources are lorry parking locations and electric charging stations.
                </p>
                <p>
                    Road event geometries are preserved so disruptions can be shown as affected paths on the map, not only as points.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    m3, m4 = st.columns(2)

    with m3:
        st.markdown(
            """
            <div class="method-card">
                <h3>Scoring logic</h3>
                <p>
                    Risk scores are rule-based, not machine-learning predictions. Roadworks, closures and warnings are scored using freight-relevant factors such as closures,
                    blockage, width restrictions, speed restrictions, delay, severity and heavy-goods relevance.
                </p>
                <p>
                    Support assets are scored using truck parking capacity, charging power, number of charging points and useful facilities.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with m4:
        st.markdown(
            """
            <div class="method-card">
                <h3>Planning-window logic</h3>
                <p>
                    Parent event dates can represent long-term infrastructure projects, so planning analysis uses disruption windows.
                    These windows are classified by planning horizon, night work, cross-midnight activity, recurring pattern and pressure score.
                </p>
                <p>
                    This allows the app to answer when a route or road becomes operationally sensitive.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    m5, m6 = st.columns(2)

    with m5:
        st.markdown(
            """
            <div class="method-card">
                <h3>Route Command Centre</h3>
                <p>
                    The route page lets the user select an origin, destination, planning date range, operating time and route corridor width.
                    It then filters nearby events, support infrastructure and relevant disruption windows for that route.
                </p>
                <p>
                    Candidate routes are compared using distance, disruption pressure, timing risk, support coverage and acceptable detour tolerance.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with m6:
        st.markdown(
            """
            <div class="method-card">
                <h3>Limitations</h3>
                <p>
                    The app is a risk-intelligence and planning-support prototype, not a commercial truck navigation engine.
                    Alternative routes are candidate route geometries evaluated using Autobahn risk and support data.
                </p>
                <p>
                    The system supports logistics decision-making by highlighting risk, timing and support conditions, but final route decisions still require planner judgement.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown("## Final mart layer")

    mart_table = pd.DataFrame(
        [
            ["mart_dashboard_overview_latest", "Executive-level KPI summary"],
            ["mart_corridor_intelligence_latest", "Road-level risk, support and gap scoring"],
            ["mart_event_surface_latest", "Latest event and support object surface"],
            ["mart_disruption_windows_upcoming", "Upcoming planning windows and timing pressure"],
            ["mart_map_layers_latest", "Map-ready geometries and layer attributes"],
        ],
        columns=["Mart", "Purpose"],
    )

    st.dataframe(mart_table, use_container_width=True, hide_index=True)

