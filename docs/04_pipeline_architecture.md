cat > docs/04_pipeline_architecture.md <<'EOF'

# Pipeline Architecture

<p align="center">
  <img
    src="../assets/architecture/pipeline_architecture.png"
    alt="Autobahn Freight Risk Intelligence Pipeline Architecture"
    width="100%"
  />
</p>

<p align="center">
  <strong>From German Autobahn API snapshots to decision-ready freight risk intelligence.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Data-Autobahn%20API-188038?style=for-the-badge" alt="Autobahn API">
  <img src="https://img.shields.io/badge/Orchestration-Airflow-017CEE?style=for-the-badge&logo=apacheairflow&logoColor=white" alt="Apache Airflow">
  <img src="https://img.shields.io/badge/Storage-PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/Modelling-dbt-FF694B?style=for-the-badge&logo=dbt&logoColor=white" alt="dbt">
  <img src="https://img.shields.io/badge/Application-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit">
</p>

---

## Architecture Flow

```text
Autobahn API
      ↓
Airflow Snapshot Collection
      ↓
PostgreSQL Raw Storage
      ↓
dbt Staging and Preparation
      ↓
dbt Analytical Marts
      ↓
Streamlit Freight Risk Command Centre
```

The system follows an ELT architecture in which each technology has one clear responsibility.

| Layer          | Technology         | Responsibility                                                    |
| -------------- | ------------------ | ----------------------------------------------------------------- |
| Data source    | Autobahn API       | Provides roadworks, warnings, closures and support infrastructure |
| Collection     | Airflow and Python | Collects scheduled timestamped API snapshots                      |
| Raw storage    | PostgreSQL         | Preserves append-only source records and collection logs          |
| Transformation | dbt                | Cleans, classifies, enriches and aggregates the data              |
| Presentation   | Streamlit          | Presents network, corridor, schedule, map and route intelligence  |
| Deployment     | Docker and GitHub  | Supports reproducible development and server deployment           |

---

## Data Collection

Two Airflow DAGs separate frequently changing risk data from slower-changing infrastructure data.

| DAG                                        | Data collected                                       | Frequency       |
| ------------------------------------------ | ---------------------------------------------------- | --------------- |
| `autobahn_risk_events_snapshot`            | Roadworks, warnings and closures                     | Every two hours |
| `autobahn_support_infrastructure_snapshot` | Lorry parking, charging stations and webcam metadata | Daily           |

Every collection run creates a shared `snapshot_id` and `snapshot_time`.

The original API object is preserved as JSON so that fields can be reprocessed or validated later without recollecting the source data.

---

## Raw Storage

The PostgreSQL raw layer uses the schema:

```text
autobahn_raw
```

The main raw tables are:

| Table                | Purpose                                                     |
| -------------------- | ----------------------------------------------------------- |
| `raw_autobahn_items` | Stores every collected API object and its snapshot metadata |
| `api_collection_log` | Records the result of every road and endpoint request       |

Duplicate insertion inside the same snapshot is prevented using:

```text
snapshot_id + road_id + endpoint + identifier
```

The same identifier may appear in later snapshots because repeated observations are required for persistence analysis.

---

## dbt Transformation Layers

```mermaid
flowchart LR
    A[Raw API Snapshots] --> B[Staging Models]
    B --> C[Preparation Models]
    C --> D[Analytical Marts]
    D --> E[Streamlit Application]
```

### Staging

The staging models perform:

* Basic cleaning
* Data typing
* Field standardisation
* JSON extraction
* Timestamp handling
* Endpoint separation
* Geometry preservation

### Preparation

The preparation models create business-ready event and infrastructure records through:

* Event classification
* Closure-scope classification
* Warning categorisation
* Severity assignment
* Schedule-window extraction
* Weekday parsing
* Night-window detection
* Cross-midnight detection
* Width, speed and length extraction
* Infrastructure capacity extraction
* Latest-snapshot and deduplication logic

### Analytical Marts

The final product uses five application-ready marts.

| Mart                                | Purpose                                              |
| ----------------------------------- | ---------------------------------------------------- |
| `mart_event_surface_latest`         | Latest risk events and support objects               |
| `mart_disruption_windows_upcoming`  | Active and upcoming operational windows              |
| `mart_corridor_intelligence_latest` | Corridor-level freight risk and support intelligence |
| `mart_dashboard_overview_latest`    | Executive network KPIs                               |
| `mart_map_layers_latest`            | Geometry-ready map layers and tooltip content        |

---

## Streamlit Application

The Streamlit application acts as the final Freight Risk Command Centre.

It provides:

* Network disruption overview
* Corridor prioritisation
* Current event pressure
* Upcoming schedule pressure
* Risk-versus-support comparison
* Geometry-based maps
* Lorry parking and charging visibility
* Route comparison
* Route red flags
* Planning-window overlap
* Downloadable route maps

The application is designed to answer:

> Where is disruption pressure concentrated, when does it become operationally relevant, and how well is the affected road or route supported?

---

## Key Architecture Principles

| Principle               | Implementation                                                |
| ----------------------- | ------------------------------------------------------------- |
| Raw snapshots first     | Original API observations are preserved before transformation |
| Append-only history     | New observations do not overwrite older snapshots             |
| Clear separation        | Airflow loads, dbt transforms and Streamlit presents          |
| Geometry preservation   | Full event geometry is retained for map visuals               |
| Transparent logic       | Classification and scoring remain visible and explainable     |
| Application-ready marts | Streamlit reads prepared analytical datasets                  |
| Reproducibility         | Code, dependencies and documentation are version controlled   |

---

## Repository Locations

| Component             | Location                                                         |
| --------------------- | ---------------------------------------------------------------- |
| Airflow DAGs          | [`../dags/`](../dags/)                                           |
| dbt project           | [`../dbt_autobahn/autobahn_dbt/`](../dbt_autobahn/autobahn_dbt/) |
| Streamlit application | [`../streamlit_app/`](../streamlit_app/)                         |
| Validation queries    | [`../validation/`](../validation/)                               |
| Documentation         | [`../docs/`](../docs/)                                           |
| Architecture assets   | [`../assets/architecture/`](../assets/architecture/)             |

---

<p align="center">
  <strong>Raw snapshots first → dbt for modelling → geometry preserved for maps → Streamlit for freight risk intelligence</strong>
</p>
EOF
