# Staging

## 1. Purpose of the Staging Layer

The staging layer is the first structured transformation layer in the Autobahn Freight Risk Intelligence dbt project.

The raw layer stores API responses as they were collected.
The staging layer turns those raw records into cleaner, standardised tables.

The goal of the staging layer is not to create final business logic.

The goal is to make the raw Autobahn API data easier to work with by:

- Extracting important fields from raw JSON
- Standardising column names
- Preserving source identifiers
- Preserving road IDs
- Preserving snapshot timestamps
- Converting important timestamps into usable formats
- Keeping geometry and coordinate fields available
- Preparing endpoint-specific records for the preparation layer

The staging layer is the foundation for all later prep and mart models.

---

## 2. Staging Layer Position in the Pipeline

The staging layer sits between the raw PostgreSQL tables and the preparation models.

```text
Autobahn API
    ↓
Airflow snapshot collection
    ↓
Raw PostgreSQL tables
    ↓
Staging models
    ↓
Preparation models
    ↓
Mart models
    ↓
Streamlit application
```

The raw layer preserves source data.

The staging layer cleans and standardises source structure.

The preparation layer interprets the data.

The mart layer creates final business-ready outputs.

---

## 3. Why the Staging Layer Exists

The Autobahn API returns records with different structures depending on the endpoint.

For example:

- Roadworks contain roadwork-specific restriction and schedule information.
- Closures contain closure-specific timing, direction, and closure details.
- Warnings contain traffic-warning descriptions and severity signals.
- Lorry parking contains support-infrastructure capacity and facility information.
- Charging stations contain charging power, connector, and charging-point information.

If all downstream models directly parsed the raw JSON, the project would become hard to maintain.

The staging layer avoids that problem by creating clean endpoint-specific models.

This makes the later preparation models easier to read, test, and debug.

---

## 4. Staging Layer Design Principle

The staging layer follows four main principles.

### 4.1 Keep staging close to the source

The staging layer should not contain heavy business scoring.

It should stay close to the source data while making it cleaner and easier to use.

Good staging logic includes:

- Renaming columns
- Extracting fields
- Casting data types
- Preserving IDs
- Preserving timestamps
- Preserving geometry
- Removing unnecessary nesting

Heavy business interpretation belongs in the preparation and mart layers.

---

### 4.2 One model per endpoint

Each staging model focuses on one endpoint or one clear source object.

Examples:

- `stg_roadworks`
- `stg_closures`
- `stg_warnings`
- `stg_parking_lorry`
- `stg_charging_stations`

This keeps each model understandable.

---

### 4.3 Preserve traceability

The staging layer must keep enough fields to trace records back to the raw source.

Important traceability fields include:

- Source object ID
- Endpoint
- Road ID
- Snapshot timestamp
- Collection timestamp
- Raw title or description
- Raw geometry or coordinate fields
- Raw payload reference where needed

This traceability is important because the final dashboard scores should be explainable.

---

### 4.4 Do not over-transform too early

The staging layer should avoid complex scoring, classification, or dashboard-ready calculations.

For example:

- Staging can extract a roadwork width value.
- Preparation can decide whether the roadwork is width-restricted.
- Mart can assign a freight relevance score.

This separation makes the pipeline easier to maintain.

---

## 5. Staging Models Overview

The staging layer contains the following main models.

| Model | Main purpose |
|---|---|
| `stg_autobahn_items` | Standardises the common raw API item structure |
| `stg_roadworks` | Extracts and standardises roadwork source fields |
| `stg_closures` | Extracts and standardises closure source fields |
| `stg_warnings` | Extracts and standardises warning source fields |
| `stg_parking_lorry` | Extracts and standardises lorry parking source fields |
| `stg_charging_stations` | Extracts and standardises electric charging station fields |

These models feed the preparation layer.

---

## 6. Staging Layer Dependency Overview

A simplified dependency view is:

```text
autobahn_raw.raw_autobahn_items
    ↓
stg_autobahn_items
    ↓
stg_roadworks
stg_closures
stg_warnings
stg_parking_lorry
stg_charging_stations
```

Then the preparation layer uses the endpoint-specific staging models:

```text
stg_roadworks
    ↓
prep_roadworks

stg_closures
    ↓
prep_closures

stg_warnings
    ↓
prep_warnings

stg_parking_lorry
    ↓
prep_parking_lorry

stg_charging_stations
    ↓
prep_charging_stations
```

The staging layer is therefore the bridge between raw API storage and endpoint-specific interpretation.

---

# 7. `stg_autobahn_items`

## 7.1 Purpose

`stg_autobahn_items` is the common staging model for raw Autobahn API records.

It standardises the shared structure from the raw table before endpoint-specific models extract detailed fields.

This model is useful because all collected API records share some common metadata.

Examples include:

- Endpoint name
- Road ID
- Object ID
- Snapshot timestamp
- Collection timestamp
- Raw JSON payload

The purpose of this model is to create a stable base layer for all endpoint-specific staging models.

---

## 7.2 Grain

The grain of `stg_autobahn_items` is:

```text
One row per raw Autobahn API item collected in a snapshot.
```

Because the project uses snapshot collection, the same source object may appear in multiple snapshots.

This is expected.

The staging layer preserves those records so that the project can build latest views or historical analysis later.

---

## 7.3 Main input

The model is based on the raw table:

```text
autobahn_raw.raw_autobahn_items
```

This raw table is populated by Airflow API collection DAGs.

---

## 7.4 Main fields standardised

Typical fields include:

| Field | Meaning |
|---|---|
| `raw_item_id` | Internal raw record identifier where available |
| `endpoint` | Source endpoint such as roadworks, warning, closure, parking, or charging |
| `road_id` | Autobahn road ID such as A1, A3, A7 |
| `object_id` | Source object identifier or derived object key |
| `snapshot_ts` | Timestamp representing the API snapshot |
| `collected_at` | Timestamp when Airflow collected the record |
| `raw_payload` | Raw JSON object or payload |
| `source_url` | API source URL if stored |
| `ingested_at` | Ingestion timestamp if available |

The exact field names can vary depending on the project SQL, but these are the main concepts.

---

## 7.5 What this model should do

`stg_autobahn_items` should:

- Keep one row per collected raw item
- Preserve endpoint identity
- Preserve road ID
- Preserve object ID
- Preserve snapshot timestamp
- Preserve raw payload
- Standardise common metadata
- Prepare records for endpoint-specific extraction

---

## 7.6 What this model should not do

`stg_autobahn_items` should not:

- Score events
- Classify closure severity
- Calculate route risk
- Calculate support score
- Build dashboard KPIs
- Interpret schedule windows deeply
- Remove useful source records without a clear reason

This model is a clean base, not a business logic model.

---

## 7.7 Downstream usage

`stg_autobahn_items` is used by:

| Downstream model | Usage |
|---|---|
| `stg_roadworks` | Filters and extracts roadwork fields |
| `stg_closures` | Filters and extracts closure fields |
| `stg_warnings` | Filters and extracts warning fields |
| `stg_parking_lorry` | Filters and extracts lorry parking fields |
| `stg_charging_stations` | Filters and extracts charging station fields |

---

# 8. `stg_roadworks`

## 8.1 Purpose

`stg_roadworks` extracts and standardises roadwork records from the staged Autobahn items.

Roadworks are one of the most important risk-event types in the project.

This staging model prepares the raw roadwork source fields so that `prep_roadworks` can later interpret them for freight planning.

---

## 8.2 Grain

The grain of `stg_roadworks` is:

```text
One row per staged roadwork record per snapshot/object version.
```

The same roadwork can appear across multiple snapshots.

This is expected because the pipeline collects repeated API snapshots.

---

## 8.3 Main input

The model is based on:

```text
stg_autobahn_items
```

filtered to roadwork endpoint records.

---

## 8.4 Main fields extracted

Typical fields include:

| Field | Meaning |
|---|---|
| `roadwork_id` / `object_id` | Source or derived roadwork identifier |
| `road_id` | Autobahn road ID |
| `title` | Roadwork title where available |
| `description` | Roadwork description |
| `subtitle` | Additional source text where available |
| `start_ts` | Source start timestamp or date |
| `end_ts` | Source end timestamp or date |
| `start_date` | Source start date where extracted separately |
| `end_date` | Source end date where extracted separately |
| `coordinate_latitude` | Point latitude where available |
| `coordinate_longitude` | Point longitude where available |
| `geometry_coordinates` | Route or line geometry where available |
| `raw_payload` | Source JSON payload |
| `snapshot_ts` | Snapshot timestamp |
| `collected_at` | Collection timestamp |

Additional roadwork-specific fields may include raw width, speed, length, restriction, lane, or schedule information depending on source availability.

---

## 8.5 What this model prepares for later

`stg_roadworks` prepares fields that later support:

- Blockage detection
- Width restriction detection
- Speed restriction detection
- Length calculation
- Roadwork type classification
- Future roadwork detection
- Roadwork schedule-window extraction
- Roadwork map geometry
- Roadwork scoring

The actual interpretation of these fields happens in `prep_roadworks`.

---

## 8.6 What this model should not do

`stg_roadworks` should not deeply score roadworks.

For example:

- It can extract a width value.
- It should not decide final freight risk score.
- It can preserve roadwork description.
- It should not create final dispatcher action labels.

That logic belongs in prep and mart layers.

---

## 8.7 Downstream usage

`stg_roadworks` is used by:

| Downstream model | Usage |
|---|---|
| `prep_roadworks` | Creates prepared roadwork objects |
| `prep_roadwork_schedule_windows` | Uses roadwork timing through prepared parent events |
| Mart models | Indirectly through prep layer |

---

# 9. `stg_closures`

## 9.1 Purpose

`stg_closures` extracts and standardises closure records from the Autobahn API data.

Closures are critical for freight planning because they may restrict:

- Mainline movement
- Entry ramps
- Exit ramps
- Access roads
- Road connections
- Movement in one or both directions

The staging model prepares source closure fields so that `prep_closures` can classify closure scope and severity later.

---

## 9.2 Grain

The grain of `stg_closures` is:

```text
One row per staged closure record per snapshot/object version.
```

The same closure can appear across multiple snapshots.

This is expected in a snapshot-based pipeline.

---

## 9.3 Main input

The model is based on:

```text
stg_autobahn_items
```

filtered to closure endpoint records.

---

## 9.4 Main fields extracted

Typical fields include:

| Field | Meaning |
|---|---|
| `closure_id` / `object_id` | Source or derived closure identifier |
| `road_id` | Autobahn road ID |
| `title` | Closure title |
| `description` | Closure description |
| `subtitle` | Additional closure text where available |
| `start_ts` | Closure start timestamp |
| `end_ts` | Closure end timestamp |
| `direction` | Direction affected where available |
| `coordinate_latitude` | Point latitude where available |
| `coordinate_longitude` | Point longitude where available |
| `geometry_coordinates` | Route or line geometry where available |
| `raw_payload` | Source JSON payload |
| `snapshot_ts` | Snapshot timestamp |
| `collected_at` | Collection timestamp |

Additional raw closure fields may include closure type, route segment, lane, direction text, access description, or closure schedule fields depending on the API payload.

---

## 9.5 What this model prepares for later

`stg_closures` prepares source fields that later support:

- Mainline closure detection
- Full closure detection
- Both-direction closure detection
- Entry and exit closure classification
- Access-road closure classification
- Connection closure classification
- Closure severity classification
- Closure schedule-window extraction
- Closure map geometry
- Closure scoring

The actual classification happens in `prep_closures`.

---

## 9.6 What this model should not do

`stg_closures` should not create final closure business scores.

It should not assign final corridor tiers or dispatcher actions.

It should only standardise closure source fields and make them ready for interpretation.

---

## 9.7 Downstream usage

`stg_closures` is used by:

| Downstream model | Usage |
|---|---|
| `prep_closures` | Creates prepared closure objects |
| `prep_closure_schedule_windows` | Uses closure timing through prepared parent events |
| Mart models | Indirectly through prep layer |

---

# 10. `stg_warnings`

## 10.1 Purpose

`stg_warnings` extracts and standardises warning records from the Autobahn API data.

Warnings are dynamic traffic-related records.

They may include:

- Congestion
- Accidents
- Lane restrictions
- Road damage
- Full-closure warnings
- Broken-down vehicles
- Traffic-management messages
- Heavy-goods restrictions where available

This staging model prepares raw warning fields for classification in `prep_warnings`.

---

## 10.2 Grain

The grain of `stg_warnings` is:

```text
One row per staged warning record per snapshot/object version.
```

Warnings can appear and disappear more quickly than roadworks or closures.

Snapshot timing is therefore especially important for this model.

---

## 10.3 Main input

The model is based on:

```text
stg_autobahn_items
```

filtered to warning endpoint records.

---

## 10.4 Main fields extracted

Typical fields include:

| Field | Meaning |
|---|---|
| `warning_id` / `object_id` | Source or derived warning identifier |
| `road_id` | Autobahn road ID |
| `title` | Warning title |
| `description` | Warning description |
| `subtitle` | Additional warning text where available |
| `start_ts` | Warning start timestamp |
| `end_ts` | Warning end timestamp where available |
| `severity` | Source severity where available |
| `delay_minutes` | Delay value where available |
| `coordinate_latitude` | Point latitude where available |
| `coordinate_longitude` | Point longitude where available |
| `geometry_coordinates` | Geometry where available |
| `raw_payload` | Source JSON payload |
| `snapshot_ts` | Snapshot timestamp |
| `collected_at` | Collection timestamp |

---

## 10.5 What this model prepares for later

`stg_warnings` prepares fields that later support:

- Accident classification
- Congestion classification
- Heavy-goods restriction detection
- Road damage classification
- Lane closure classification
- Full-closure warning detection
- Delay-based scoring
- Warning severity buckets
- Warning map display
- Latest warning awareness

The actual warning classification happens in `prep_warnings`.

---

## 10.6 Warning-specific staging caution

Warnings often have less stable timing than roadworks and closures.

Some warning records may not have clear end timestamps.

This means the staging layer should preserve timing fields without over-interpreting them.

The preparation and mart layers decide how warnings should be used in latest event surfaces.

---

## 10.7 What this model should not do

`stg_warnings` should not assume that a warning is active forever when end time is missing.

It should not create final planning-window logic unless the source structure clearly supports it.

It should focus on clean extraction and preservation.

---

## 10.8 Downstream usage

`stg_warnings` is used by:

| Downstream model | Usage |
|---|---|
| `prep_warnings` | Creates prepared warning categories and flags |
| `mart_event_surface_latest` | Adds warnings through prep layer |
| `mart_map_layers_latest` | Displays warnings through final app-ready map layer |

---

# 11. `stg_parking_lorry`

## 11.1 Purpose

`stg_parking_lorry` extracts and standardises lorry parking records from the Autobahn support infrastructure data.

Lorry parking is treated as support infrastructure.

It is important for freight planning because it supports:

- Rest planning
- Overnight parking
- Driver breaks
- Operational flexibility
- Route suitability

This staging model prepares raw parking fields so that `prep_parking_lorry` can create support-ready records.

---

## 11.2 Grain

The grain of `stg_parking_lorry` is:

```text
One row per staged lorry parking location per snapshot/object version.
```

Support infrastructure can appear across repeated snapshots.

The final latest support surface is handled later.

---

## 11.3 Main input

The model is based on:

```text
stg_autobahn_items
```

filtered to lorry parking endpoint records.

---

## 11.4 Main fields extracted

Typical fields include:

| Field | Meaning |
|---|---|
| `parking_id` / `object_id` | Source or derived parking identifier |
| `road_id` | Autobahn road ID |
| `name` | Parking location name |
| `description` | Parking description where available |
| `latitude` | Latitude |
| `longitude` | Longitude |
| `lorry_spaces_raw` | Raw number of lorry spaces |
| `facility_text` | Raw facility description where available |
| `raw_payload` | Source JSON payload |
| `snapshot_ts` | Snapshot timestamp |
| `collected_at` | Collection timestamp |

Additional fields may include raw flags or text for toilets, showers, fuel stations, restaurants, or DocStop.

---

## 11.5 What this model prepares for later

`stg_parking_lorry` prepares fields that later support:

- Lorry space extraction
- Facility parsing
- Toilet flag
- Shower flag
- Fuel station flag
- Restaurant flag
- DocStop flag
- Parking support scoring
- Parking map display
- Corridor support aggregation
- Route support analysis

The support interpretation happens in `prep_parking_lorry`.

---

## 11.6 What this model should not do

`stg_parking_lorry` should not guarantee parking availability.

It should not interpret the number of spaces as live occupancy.

It only stages visible infrastructure data.

Live availability is outside the scope of this project.

---

## 11.7 Downstream usage

`stg_parking_lorry` is used by:

| Downstream model | Usage |
|---|---|
| `prep_parking_lorry` | Creates prepared lorry parking support assets |
| `mart_event_surface_latest` | Adds parking through support asset surface |
| `mart_corridor_intelligence_latest` | Aggregates parking support through marts |
| `mart_map_layers_latest` | Displays parking points through map mart |

---

# 12. `stg_charging_stations`

## 12.1 Purpose

`stg_charging_stations` extracts and standardises electric charging station records from the Autobahn support infrastructure data.

Charging stations are treated as support infrastructure.

They are useful for understanding corridor and route readiness for electric or low-emission freight use cases.

This staging model prepares raw charging station fields so that `prep_charging_stations` can create support-ready records.

---

## 12.2 Grain

The grain of `stg_charging_stations` is:

```text
One row per staged charging station location per snapshot/object version.
```

Charging stations may appear across repeated support snapshots.

Latest support logic is handled later in the mart layer.

---

## 12.3 Main input

The model is based on:

```text
stg_autobahn_items
```

filtered to electric charging station endpoint records.

---

## 12.4 Main fields extracted

Typical fields include:

| Field | Meaning |
|---|---|
| `charging_station_id` / `object_id` | Source or derived charging station identifier |
| `road_id` | Autobahn road ID |
| `name` | Charging station name |
| `description` | Charging station description where available |
| `latitude` | Latitude |
| `longitude` | Longitude |
| `charging_point_count_raw` | Raw charging point count |
| `max_power_kw_raw` | Raw maximum charging power |
| `connector_text` | Raw connector information |
| `operator_name` | Charging operator where available |
| `raw_payload` | Source JSON payload |
| `snapshot_ts` | Snapshot timestamp |
| `collected_at` | Collection timestamp |

Additional fields may include raw values for DC connector, ad-hoc charging, barrier-free access, payment, or access conditions.

---

## 12.5 What this model prepares for later

`stg_charging_stations` prepares fields that later support:

- Charging point count extraction
- Maximum power cleaning
- DC connector detection
- Ad-hoc charging flag
- Barrier-free access flag
- Connector summary
- Charging support scoring
- Charging readiness aggregation
- Charging station map display
- Route charging support analysis

The support interpretation happens in `prep_charging_stations`.

---

## 12.6 What this model should not do

`stg_charging_stations` should not guarantee charger availability.

It should not confirm that a charger is working at the moment of travel.

It should not validate compatibility for a specific electric truck.

It only stages visible charging infrastructure fields.

---

## 12.7 Downstream usage

`stg_charging_stations` is used by:

| Downstream model | Usage |
|---|---|
| `prep_charging_stations` | Creates prepared charging support assets |
| `mart_event_surface_latest` | Adds charging through support asset surface |
| `mart_corridor_intelligence_latest` | Aggregates charging readiness through marts |
| `mart_map_layers_latest` | Displays charging points through map mart |

---

# 13. Sources and Schema Files

The staging folder may also include YAML configuration files such as:

```text
sources.yml
staging.yml
```

These files are important because they document and test the staging layer.

---

## 13.1 `sources.yml`

`sources.yml` defines raw source tables used by dbt.

It usually tells dbt:

- Source database or schema
- Source table name
- Source freshness rules if configured
- Source descriptions
- Source columns

Example concept:

```yaml
sources:
  - name: autobahn_raw
    tables:
      - name: raw_autobahn_items
      - name: api_collection_log
```

This allows dbt models to reference raw tables using the `source()` function.

Example:

```sql
select *
from {{ source('autobahn_raw', 'raw_autobahn_items') }}
```

This is better than hardcoding raw table names in every SQL model.

---

## 13.2 `staging.yml`

`staging.yml` documents staging models and can define tests.

It can include:

- Model descriptions
- Column descriptions
- Not-null tests
- Accepted-value tests
- Unique tests where appropriate
- Relationship tests where appropriate

Example concepts:

```yaml
models:
  - name: stg_roadworks
    description: Standardised roadwork records extracted from raw Autobahn API data.
    columns:
      - name: road_id
        description: Autobahn road identifier.
      - name: object_id
        description: Source or derived object identifier.
```

This makes the staging layer easier to understand and validate.

---

# 14. What Belongs in Staging vs Prep vs Mart

It is important to keep the responsibility of each layer clear.

| Layer | Responsibility |
|---|---|
| Raw | Store source records with minimal change |
| Staging | Extract, rename, cast, and standardise source fields |
| Prep | Interpret endpoint-specific business meaning |
| Mart | Combine prepared objects and calculate final app-ready metrics |

---

## 14.1 Example: Roadwork width

| Layer | Example responsibility |
|---|---|
| Raw | Store original width field or description |
| Staging | Extract width field from JSON |
| Prep | Clean width into metres and flag narrow roadwork |
| Mart | Use width flag to calculate freight relevance score |

---

## 14.2 Example: Closure type

| Layer | Example responsibility |
|---|---|
| Raw | Store original closure JSON |
| Staging | Extract closure title, description, direction, and timing |
| Prep | Classify closure as mainline, access, connection, or full closure |
| Mart | Score closure and assign dispatcher action |

---

## 14.3 Example: Parking spaces

| Layer | Example responsibility |
|---|---|
| Raw | Store original parking payload |
| Staging | Extract raw lorry spaces and facility text |
| Prep | Clean lorry spaces and facility flags |
| Mart | Calculate support value score |

---

# 15. Data Quality Checks for Staging Models

The staging layer should be checked before running prep and mart models.

## 15.1 Check row counts by staging model

```sql
select count(*) from stg_autobahn_items;
select count(*) from stg_roadworks;
select count(*) from stg_closures;
select count(*) from stg_warnings;
select count(*) from stg_parking_lorry;
select count(*) from stg_charging_stations;
```

---

## 15.2 Check endpoint distribution

```sql
select
    endpoint,
    count(*) as records
from stg_autobahn_items
group by endpoint
order by records desc;
```

This confirms that all expected endpoints are represented.

Expected endpoint groups include:

```text
roadworks
warning
closure
parking_lorry
electric_charging_station
```

The exact endpoint names may differ depending on the collection code.

---

## 15.3 Check missing road IDs

```sql
select
    endpoint,
    count(*) as total_records,
    count(*) filter (where road_id is null or road_id = '') as missing_road_id
from stg_autobahn_items
group by endpoint
order by endpoint;
```

Road ID is important because most marts aggregate by Autobahn road.

Some missing road IDs may be expected, but high missing counts should be reviewed.

---

## 15.4 Check missing object IDs

```sql
select
    endpoint,
    count(*) as total_records,
    count(*) filter (where object_id is null or object_id = '') as missing_object_id
from stg_autobahn_items
group by endpoint
order by endpoint;
```

Object IDs are important for latest-surface and deduplication logic.

---

## 15.5 Check snapshot timestamps

```sql
select
    endpoint,
    count(*) as total_records,
    count(*) filter (where snapshot_ts is null) as missing_snapshot_ts,
    min(snapshot_ts) as first_snapshot,
    max(snapshot_ts) as latest_snapshot
from stg_autobahn_items
group by endpoint
order by endpoint;
```

Snapshot timestamps are important because the project uses snapshot-based collection.

---

## 15.6 Compare raw and staging counts

A useful check is to compare raw record counts with staging record counts.

The counts do not always need to match exactly if invalid records are filtered, but differences should be explainable.

Example:

```sql
select
    endpoint,
    count(*) as raw_records
from autobahn_raw.raw_autobahn_items
group by endpoint
order by endpoint;
```

Compare this with:

```sql
select
    endpoint,
    count(*) as staged_records
from stg_autobahn_items
group by endpoint
order by endpoint;
```

Large unexplained differences should be reviewed.

---

## 15.7 Check coordinates

```sql
select
    endpoint,
    count(*) as total_records,
    count(*) filter (
        where latitude < -90 or latitude > 90
    ) as invalid_latitude,
    count(*) filter (
        where longitude < -180 or longitude > 180
    ) as invalid_longitude
from stg_autobahn_items
group by endpoint
order by endpoint;
```

This query may need field-name adjustment depending on the actual staging model.

Coordinates are important for map and route analysis.

---

# 16. Common Staging Layer Issues

## 16.1 Missing source fields

Some API records may not contain all expected fields.

For example:

- Some warnings may not have end times.
- Some events may have missing geometry.
- Some support records may have incomplete facility information.
- Some records may not provide clean capacity values.

The staging layer should preserve available data and allow prep models to handle missing values carefully.

---

## 16.2 Different endpoint structures

Each Autobahn endpoint has a different structure.

A field that exists for roadworks may not exist for warnings.

The staging layer should not force every endpoint into one identical structure too early.

Endpoint-specific staging models solve this problem.

---

## 16.3 Snapshot duplicates

The same source object may appear in multiple snapshots.

This is expected.

The staging layer should preserve snapshot history.

The mart layer later creates latest views for the app.

---

## 16.4 Text parsing limitations

Some useful information may be embedded in title or description text.

The staging layer can preserve text fields.

Detailed text interpretation should happen in the preparation layer.

---

## 16.5 Geometry format differences

Some records may contain line geometry, while others contain point coordinates.

The staging layer should preserve geometry as cleanly as possible.

The map mart later decides how to display point and path objects.

---

# 17. How the Staging Layer Supports the Prep Layer

The preparation layer depends on staging because staging provides clean source fields.

Examples:

| Staged field | Prep usage |
|---|---|
| `road_id` | Group and classify records by Autobahn road |
| `object_id` | Track source objects and deduplicate later |
| `title` / `description` | Classify warnings, closures, and roadwork types |
| `start_ts` / `end_ts` | Build timing and schedule-window logic |
| `geometry_coordinates` | Prepare map-ready paths |
| `latitude` / `longitude` | Prepare map-ready points |
| `raw width/speed/length fields` | Clean roadwork restrictions |
| `raw parking spaces` | Clean parking support capacity |
| `raw charging power` | Clean charging support capacity |

Without staging, the prep layer would need to parse raw JSON repeatedly.

---

# 18. How the Staging Layer Supports Reproducibility

The staging layer improves reproducibility because it creates a stable contract between raw API data and business logic.

If the source API changes, the staging model is usually the first place where the change becomes visible.

This makes debugging easier.

For example:

```text
If a prep model fails because a field is missing,
check the relevant staging model first.
```

The staging layer therefore helps isolate source extraction issues from business logic issues.

---

# 19. How to Explain the Staging Layer in an Interview

A simple explanation:

```text
The staging layer is where I converted raw Autobahn API records into clean endpoint-specific tables. I extracted common fields like road ID, object ID, timestamps, descriptions, and geometry from the raw JSON. I kept this layer close to the source and avoided heavy business logic. The goal was to create a stable base for the prep layer, where the actual event classification and freight-planning interpretation happens.
```

A shorter version:

```text
Raw stored the API response. Staging cleaned and standardised the source fields. Prep interpreted the records. Marts created the final dashboard metrics.
```

---

# 20. Staging Layer Summary

The staging layer is the first structured dbt layer of the project.

The main staging models are:

- `stg_autobahn_items`
- `stg_roadworks`
- `stg_closures`
- `stg_warnings`
- `stg_parking_lorry`
- `stg_charging_stations`

Together, they prepare:

- Endpoint identity
- Road IDs
- Object IDs
- Snapshot timestamps
- Source titles and descriptions
- Raw timing fields
- Raw geometry fields
- Raw support infrastructure fields
- Traceability back to the raw API records

The key idea is:

```text
The staging layer makes raw Autobahn API data structured, consistent, and ready for interpretation.
```
