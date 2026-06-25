````markdown
````
# Raw and Staging Data Layers

> Preserve the source first. Standardise it second. Apply business logic later.

---

## Purpose

This document explains how Autobahn API records move from PostgreSQL raw storage into the dbt staging layer.

The raw and staging layers form the traceable foundation of the Autobahn Freight Risk Intelligence platform.

The raw layer preserves the complete source records collected during each Airflow snapshot. The staging layer then extracts common fields, standardises the structure, and separates records by API endpoint.

Freight-specific classification, schedule interpretation, scoring, aggregation, and corridor prioritisation are applied later in the preparation and mart layers.

---

## Layer Overview

```mermaid
flowchart LR
    A[Autobahn API] --> B[Airflow Snapshot Collection]
    B --> C[raw_autobahn_items]
    B --> D[api_collection_log]

    C --> E[stg_autobahn_items]

    E --> F[stg_roadworks]
    E --> G[stg_warnings]
    E --> H[stg_closures]
    E --> I[stg_parking_lorry]
    E --> J[stg_charging_stations]

    F --> K[Preparation Models]
    G --> K
    H --> K
    I --> K
    J --> K
```

| Layer | Main responsibility |
|---|---|
| Raw storage | Preserve complete API observations and collection metadata |
| Shared staging | Extract common source fields and standardise naming |
| Endpoint staging | Separate records by API endpoint |
| Preparation | Apply business classifications and analytical logic |
| Marts | Produce application-ready datasets |
| Streamlit | Present freight risk intelligence |

---

# 1. Raw Storage Layer

## PostgreSQL Schema

The raw API observations are stored in the PostgreSQL schema:

```text
autobahn_raw
```

The two primary raw tables are:

```text
raw_autobahn_items
api_collection_log
```

These tables are registered in dbt through the source configuration under:

```text
dbt_autobahn/autobahn_dbt/models/staging/sources.yml
```

---

## Table: `raw_autobahn_items`

### Purpose

`raw_autobahn_items` stores the API objects collected by Airflow.

The table follows an append-only snapshot design. Each collection run inserts a new observation instead of replacing previously collected records.

This allows the project to preserve:

- Source traceability
- Snapshot history
- Repeated event observations
- Event persistence
- Changes between snapshots
- Historical source JSON

### Grain

One row represents:

> One API object observed for one Autobahn road, one endpoint, and one collection snapshot.

### Main columns

| Column | Description |
|---|---|
| `id` | Internal database row identifier |
| `snapshot_id` | Identifier shared by records collected during the same DAG run |
| `snapshot_time` | Timestamp when Airflow collected the observation |
| `road_id` | Autobahn road identifier, such as A1, A3, or A7 |
| `endpoint` | API endpoint from which the object was collected |
| `identifier` | Source identifier for the event or infrastructure object |
| `display_type` | API-provided object classification |
| `raw_json` | Complete original API record stored as JSONB |
| `inserted_at` | Timestamp when the row was inserted into PostgreSQL |

---

## Duplicate Protection

Duplicate insertion within one collection snapshot is prevented using:

```text
snapshot_id
+ road_id
+ endpoint
+ identifier
```

This prevents the same source object from being inserted twice during the same collection run.

The same `identifier` is allowed to appear in later snapshots.

This is intentional because the project distinguishes between:

```text
A duplicate record inside one snapshot
```

and:

```text
The same event being observed again in a later snapshot
```

Repeated observation across snapshots supports persistence and lifecycle analysis.

---

## Why the Complete JSON Is Preserved

The complete API object is stored in the `raw_json` column.

This allows the project to:

1. Reprocess previously collected observations.
2. Extract additional fields later.
3. Improve transformation logic without recollecting the API.
4. Compare transformed values against the original source.
5. Preserve nested descriptions.
6. Preserve source impact information.
7. Preserve coordinates and geometry.
8. Investigate source-data changes.

The raw table therefore acts as the primary source-of-record layer for the project.

---

## Table: `api_collection_log`

### Purpose

`api_collection_log` records the outcome of each road and endpoint request made by Airflow.

### Grain

One row represents:

> One API request for one road, one endpoint, and one collection snapshot.

### Main columns

| Column | Description |
|---|---|
| `snapshot_id` | Collection-run identifier |
| `snapshot_time` | Time of the collection run |
| `road_id` | Autobahn road requested |
| `endpoint` | API endpoint requested |
| `status` | Request result, such as success or failure |
| `records_found` | Number of records returned by the API |
| `records_inserted` | Number of records inserted into raw storage |
| `error_message` | Captured failure message where applicable |
| `inserted_at` | Timestamp when the log record was inserted |

---

## Why a Separate Collection Log Is Required

A successful API request returning no records is not the same as a failed API request.

The collection log allows the project to distinguish between:

| Situation | Meaning |
|---|---|
| Successful request with zero records | Valid empty response |
| Successful request with records | Data was returned |
| Records found but fewer inserted | Identifier or conflict handling affected insertion |
| Failed request | API, network, database, or processing issue |
| Partial snapshot | Some road-endpoint requests succeeded while others failed |

The log supports:

- Collection monitoring
- Failure investigation
- Snapshot completeness checks
- API availability analysis
- Record-count validation

---

# 2. dbt Source Definition

The PostgreSQL raw tables are registered in dbt as sources.

A simplified source definition follows this structure:

```yaml
version: 2

sources:
  - name: autobahn_raw
    schema: autobahn_raw

    tables:
      - name: raw_autobahn_items
      - name: api_collection_log
```

The shared staging model reads from the raw table using:

```sql
{{ source('autobahn_raw', 'raw_autobahn_items') }}
```

Using dbt source references provides:

- Clear data lineage
- Consistent source naming
- Source-level documentation
- A foundation for source tests
- Separation between raw tables and transformed models

---

# 3. Shared Staging Model

## Model: `stg_autobahn_items`

### Purpose

`stg_autobahn_items` is the shared staging model for all collected Autobahn API objects.

It extracts commonly used fields from `raw_json` and creates a consistent structure for the endpoint-specific staging models.

The complete source JSON remains available.

### Grain

The grain remains unchanged from the raw table:

> One API object observed for one road, one endpoint, and one collection snapshot.

The model does not aggregate records or remove historical observations.

---

## Fields Carried from Raw Storage

The shared staging model retains fields such as:

```text
id
snapshot_id
snapshot_time
road_id
endpoint
identifier
display_type
raw_json
inserted_at
```

It also derives a collection date:

```sql
snapshot_time::date AS snapshot_date
```

The date field supports daily snapshot analysis while preserving the complete collection timestamp.

---

## Descriptive Field Extraction

Common descriptive fields are extracted from the JSON object.

```sql
raw_json ->> 'title' AS title
```

```sql
raw_json ->> 'subtitle' AS subtitle
```

```sql
raw_json -> 'description' AS description
```

`title` and `subtitle` are extracted as text.

`description` remains JSON because the API frequently stores it as an ordered array containing information such as:

- Road section
- Travel direction
- Timing details
- Restrictions
- Construction details
- Closure details
- Project descriptions

Keeping the description in JSON form prevents useful structure from being removed too early.

---

## Coordinate Extraction

The Autobahn API may expose coordinates using different nested structures.

The staging model therefore uses fallback logic.

### Latitude

```sql
COALESCE(
    raw_json -> 'coordinate' ->> 'lat',
    raw_json -> 'coordinate' -> 'coordinates' ->> 1
) AS latitude
```

### Longitude

```sql
COALESCE(
    raw_json -> 'coordinate' ->> 'long',
    raw_json -> 'coordinate' -> 'coordinates' ->> 0
) AS longitude
```

This supports records using either:

```text
coordinate.lat
coordinate.long
```

or:

```text
coordinate.coordinates
```

The fallback logic creates a more consistent location structure across endpoints.

---

## Operational Field Extraction

The shared staging model extracts source-level operational values such as:

```sql
raw_json ->> 'point' AS point
```

```sql
raw_json ->> 'isBlocked' AS is_blocked
```

```sql
raw_json ->> 'future' AS future
```

```sql
raw_json ->> 'startTimestamp' AS start_timestamp_raw
```

These fields remain close to their original source form.

Detailed type conversion and business interpretation are handled later in the preparation models.

---

## Nested Source Fields

### Impact

```sql
raw_json -> 'impact' AS impact
```

The impact object may contain source-provided information about the operational effect of an event.

### Geometry

```sql
raw_json -> 'geometry' AS geometry
```

The geometry object contains the full shape or line associated with the road event.

It is preserved because a single latitude and longitude point cannot represent the complete affected road section.

### Complete source object

```sql
raw_json
```

The original JSON remains available for traceability and future extraction.

---

## Shared Staging Output

The common staging structure contains fields such as:

| Column | Role |
|---|---|
| `id` | Raw database identifier |
| `snapshot_id` | Snapshot identifier |
| `snapshot_time` | Snapshot timestamp |
| `snapshot_date` | Snapshot calendar date |
| `road_id` | Autobahn road |
| `endpoint` | Source API endpoint |
| `identifier` | Source object identifier |
| `display_type` | API object classification |
| `title` | Object title |
| `subtitle` | Object subtitle |
| `description` | Source description JSON |
| `latitude` | Extracted latitude |
| `longitude` | Extracted longitude |
| `point` | Source point description |
| `is_blocked` | Source blocked-status value |
| `future` | Source future-status value |
| `start_timestamp_raw` | Original start timestamp |
| `impact` | Source impact JSON |
| `geometry` | Source geometry JSON |
| `raw_json` | Complete original source object |
| `inserted_at` | Database insertion timestamp |

---

# 4. Endpoint-Specific Staging Models

The shared staging model contains records from every collected endpoint.

Small endpoint-specific models divide those records into analytical groups.

```mermaid
flowchart TD
    A[stg_autobahn_items]

    A --> B[stg_roadworks]
    A --> C[stg_warnings]
    A --> D[stg_closures]
    A --> E[stg_parking_lorry]
    A --> F[stg_charging_stations]
```

These models intentionally contain minimal logic.

Their main responsibility is endpoint filtering.

---

## Model: `stg_roadworks`

### Filter

```sql
WHERE endpoint = 'roadworks'
```

### Purpose

Provides roadwork observations to:

```text
prep_roadworks
```

### Grain

One roadwork observation per snapshot, road, and identifier.

Detailed roadwork classification is not applied in staging.

---

## Model: `stg_warnings`

### Filter

```sql
WHERE endpoint = 'warning'
```

### Purpose

Provides warning observations to:

```text
prep_warnings
```

The warning endpoint may contain several warning types.

Warning category, severity, delay information, and freight relevance are assigned later.

### Grain

One warning observation per snapshot, road, and identifier.

---

## Model: `stg_closures`

### Filter

```sql
WHERE endpoint = 'closure'
```

### Purpose

Provides closure observations to:

```text
prep_closures
```

The staging model does not determine whether a closure affects:

- The main carriageway
- An entry or exit
- An access road
- A road connection
- Both directions
- A complete road section

These classifications are applied in the preparation layer.

### Grain

One closure observation per snapshot, road, and identifier.

---

## Model: `stg_parking_lorry`

### Filter

```sql
WHERE endpoint = 'parking_lorry'
```

### Purpose

Provides lorry-parking observations to:

```text
prep_parking_lorry
```

Parking capacity, facilities, support features, and latest-snapshot logic are applied later.

### Grain

One lorry-parking observation per snapshot, road, and identifier.

---

## Model: `stg_charging_stations`

### Filter

```sql
WHERE endpoint = 'electric_charging_station'
```

### Purpose

Provides charging-station observations to:

```text
prep_charging_stations
```

Charging-point counts, power categories, operator information, and support-value logic are extracted later.

### Grain

One charging-station observation per snapshot, road, and identifier.

---

## Webcam Records

Webcam metadata was collected by the support infrastructure DAG.

The raw source and staging configuration may therefore recognise:

```text
webcam
```

However, the final project does not include:

- A dedicated webcam preparation model
- A webcam analytical mart
- Webcam analysis in Streamlit
- Webcam-based freight-risk scoring

Webcam records remain outside the final analytical product scope.

---

# 5. Staging Tests

The staging configuration applies tests to important common fields.

## Identity and Snapshot Fields

| Column | Expected tests |
|---|---|
| `id` | `not_null`, `unique` |
| `snapshot_id` | `not_null` |
| `snapshot_time` | `not_null` |
| `snapshot_date` | `not_null` |

## Source Dimensions

| Column | Expected tests |
|---|---|
| `road_id` | `not_null` |
| `endpoint` | `not_null`, accepted values |
| `identifier` | `not_null` |
| `display_type` | `not_null` where expected |

## Content and Source Fields

| Column | Expected tests |
|---|---|
| `title` | Validated where expected |
| `description` | Validated where expected |
| `latitude` | Validated where location is required |
| `longitude` | Validated where location is required |
| `raw_json` | `not_null` |

Recognised endpoint values include:

```text
roadworks
warning
closure
parking_lorry
electric_charging_station
webcam
```

These tests help detect unexpected source changes before records reach the preparation and mart layers.

---

# 6. Why Business Logic Is Not Applied in Staging

The staging layer intentionally avoids complex freight-specific interpretation.

It does not decide:

- Whether a roadwork is long-term or schedule-based
- Whether a closure affects the mainline, ramp, or access road
- Whether a warning represents congestion, an accident, or road damage
- Whether an event is severe
- Whether a disruption occurs at night
- Whether a window crosses midnight
- Whether a schedule applies on a particular weekday
- Whether a road has sufficient visible support infrastructure
- Whether an event has high freight relevance
- Whether a corridor should receive priority
- Whether one route is more suitable than another

Those responsibilities belong in the preparation, mart, and application layers.

This separation keeps the pipeline easier to understand, test, and maintain.

---

# 7. Data Lineage

```mermaid
flowchart TD
    A[autobahn_raw.raw_autobahn_items] --> B[stg_autobahn_items]

    B --> C[stg_roadworks]
    B --> D[stg_warnings]
    B --> E[stg_closures]
    B --> F[stg_parking_lorry]
    B --> G[stg_charging_stations]

    C --> H[prep_roadworks]
    D --> I[prep_warnings]
    E --> J[prep_closures]
    F --> K[prep_parking_lorry]
    G --> L[prep_charging_stations]
```

The raw and staging layers answer:

> What did the API return, when was it observed, which road and endpoint did it belong to, and which common fields can be extracted consistently?

The preparation layer answers:

> What does the object mean operationally for freight planning?

---

# 8. Data-Quality Considerations

## Source-Field Variation

API records may use different nested structures depending on the endpoint and object type.

Fallback extraction is used where required.

## JSON Descriptions

Descriptions remain in JSON form because they may contain ordered lines describing:

- Route direction
- Affected road section
- Schedule information
- Restriction details
- Construction activity
- Closure information

Flattening these arrays in staging could remove important context.

## Repeated Event Identifiers

The same event identifier may appear in many snapshots.

This is not automatically treated as duplication.

It may indicate that the event remained visible over time.

## Repeated Support Infrastructure

Lorry parking and charging assets may remain unchanged across several daily snapshots.

Latest-daily or latest-state selection is handled downstream rather than in the common staging model.

## Manual and Delayed Support Runs

Some support collection dates contained more than one nearby execution because of manual or delayed Airflow runs.

Downstream support models must therefore select the latest daily snapshot or deduplicate using fields such as:

```text
snapshot_date
endpoint
road_id
identifier
```

## Missing Source Values

Some API objects may omit fields or use different internal structures.

Preserving `raw_json` allows incomplete or inconsistent extractions to be investigated later.

## Geometry Preservation

Latitude and longitude support point-level mapping.

They do not replace complete event geometry.

The original geometry remains available for:

- Road-line mapping
- Affected-section mapping
- Event-path visuals
- Route-proximity analysis
- Exact map-layer generation

---

# 9. Downstream Use

| Staging model | Main downstream model |
|---|---|
| `stg_roadworks` | `prep_roadworks` |
| `stg_warnings` | `prep_warnings` |
| `stg_closures` | `prep_closures` |
| `stg_parking_lorry` | `prep_parking_lorry` |
| `stg_charging_stations` | `prep_charging_stations` |

The preparation models then feed the five final marts:

```text
mart_event_surface_latest
mart_disruption_windows_upcoming
mart_corridor_intelligence_latest
mart_dashboard_overview_latest
mart_map_layers_latest
```

---

# Summary

The raw layer preserves complete timestamped Autobahn API observations.

The shared staging model extracts a consistent common structure while retaining:

- Original source JSON
- Descriptions
- Impact information
- Snapshot metadata
- Coordinates
- Full geometry

The endpoint-specific staging models separate risk events and support infrastructure without introducing complex business logic.

The modelling boundary is:

```text
Raw layer     = preserve the source
Staging layer = standardise the source
Prep layer    = interpret the source
Mart layer    = organise the intelligence
Streamlit     = present the intelligence
```
````
...