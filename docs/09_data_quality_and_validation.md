# Data Quality and Validation

## 1. Purpose of This Document

This document explains the data quality and validation approach used in the Autobahn Freight Risk Intelligence project.

The project collects data from the Autobahn API, stores the raw responses in PostgreSQL, transforms the data with dbt, and presents the final outputs in a Streamlit application.

Because the final application uses rule-based scores and planning categories, data quality is important at every stage of the pipeline.

This document explains:

- What was validated
- Why each validation step was needed
- Which data quality issues were expected
- How the project handled missing or inconsistent values
- How the raw, staging, preparation, mart, and application layers were checked
- What limitations remain after validation

The goal of validation is not to prove that the dataset is perfect.

The goal is to make the data reliable enough for a transparent analytical prototype and to clearly explain where uncertainty still exists.

---

## 2. Why Data Quality Matters in This Project

The final app uses Autobahn data to support freight-planning analysis.

If the input data is incomplete, duplicated, outdated, or wrongly interpreted, the final dashboard can become misleading.

Data quality matters because the app answers questions such as:

- Which roads have higher disruption pressure?
- Which events are relevant for freight movement?
- Which disruption windows are upcoming?
- Which roads need dispatcher review?
- Which route option has better risk and support balance?
- Where is lorry parking or charging support visible?

These questions depend on the quality of:

- API response collection
- Event timestamps
- Road IDs
- Event categories
- Closure classification
- Roadwork restrictions
- Warning severity
- Support infrastructure fields
- Geometry coordinates
- dbt scoring logic
- Snapshot freshness

The project therefore uses layered validation instead of checking only the final dashboard.

---

## 3. Validation Philosophy

The project follows a simple validation philosophy:

    Validate early.
    Transform carefully.
    Explain limitations clearly.

This means that the project does not wait until the Streamlit application to find problems.

Instead, checks are applied across the pipeline:

1. API collection validation
2. Raw storage validation
3. Staging-layer validation
4. Preparation-layer validation
5. Mart-layer validation
6. Application-level validation
7. Documentation-level validation

Each layer has a different responsibility.

The raw layer preserves the original API response.

The staging layer standardises basic fields.

The preparation layer interprets event-specific logic.

The mart layer calculates business-ready metrics.

The application layer presents the final results.

Validation is therefore not one single step. It is part of the full data product.

---

## 4. Main Data Quality Dimensions

The project focuses on the following data quality dimensions.

| Dimension | Meaning in this project |
|---|---|
| Completeness | Required fields are available where expected |
| Freshness | The data has been collected and processed recently enough |
| Validity | Values follow expected formats and ranges |
| Consistency | Similar fields are represented consistently across endpoints |
| Uniqueness | Duplicate records are controlled or intentionally preserved |
| Accuracy of interpretation | Raw fields are classified correctly into business categories |
| Timeliness | Event and schedule windows are interpreted correctly |
| Spatial usability | Geometry and coordinates can be used for maps and route filtering |
| Traceability | Final metrics can be traced back to source records |
| Explainability | Scores and categories are understandable and documented |

These dimensions are important because the project combines operational data, timing data, geospatial data, and rule-based business logic.

---

## 5. Data Layers Covered by Validation

The validation approach covers the following layers.

| Layer | Main validation focus |
|---|---|
| Airflow collection | API response success, endpoint coverage, snapshot timestamps |
| Raw PostgreSQL layer | Raw JSON preservation, endpoint name, road ID, snapshot time |
| Staging layer | Standardised columns, type casting, basic field extraction |
| Preparation layer | Event classification, timing fields, schedule windows, geometry |
| Mart layer | Scores, buckets, aggregations, latest snapshot logic |
| Streamlit app | Filters, maps, metrics, empty states, user interpretation |
| Documentation | Correct explanation of scoring, limits, and assumptions |

---

## 6. Source Data Overview

The project uses public Autobahn API endpoints.

The main dynamic risk endpoints are:

- Roadworks
- Warnings
- Closures

The main support infrastructure endpoints are:

- Lorry parking
- Electric charging stations

Each endpoint has a different structure and different field availability.

This means the project cannot apply one identical validation rule to all endpoints.

For example:

- Roadworks may contain width, speed, length, and schedule fields.
- Closures may contain closure type, direction, start, and end fields.
- Warnings may contain traffic-related descriptions but often have less reliable end-time information.
- Lorry parking records contain capacity and facility-related fields.
- Charging station records contain power, charging point, and connector details.

The validation approach therefore combines common checks with endpoint-specific checks.

---

# 7. API Collection Validation

## 7.1 Endpoint availability

The first validation requirement is that the API endpoint returns a usable response.

For every scheduled collection, the pipeline should check whether:

- The endpoint was requested
- The API returned a response
- The response was valid JSON
- The response contained an expected object list
- The response did not fail silently
- The collection timestamp was stored

This matters because missing API calls can create gaps in the dataset.

---

## 7.2 Collection log validation

The project uses API collection logs to check whether snapshots were collected.

Useful validation questions include:

- Which endpoint was collected?
- When was it collected?
- Was the request successful?
- How many records were received?
- Did the response contain an error?
- Did the endpoint return zero records unexpectedly?

A typical validation query can check collection counts by endpoint:

    select
        endpoint,
        count(*) as collection_count,
        min(collected_at) as first_collection,
        max(collected_at) as latest_collection
    from autobahn_raw.api_collection_log
    group by endpoint
    order by endpoint;

This type of check confirms that collection jobs are running and that each endpoint is represented.

---

## 7.3 Dynamic endpoint validation

Dynamic endpoints such as roadworks, warnings, and closures can change frequently.

For these endpoints, validation should check:

- Number of records collected per snapshot
- Sudden drops to zero
- Sudden unexpected spikes
- Missing road IDs
- Missing object identifiers
- Snapshot time consistency

A sudden drop to zero does not always mean a pipeline error, but it should be reviewed.

For example, warnings may naturally be low at certain times, but roadworks should usually not disappear completely across the network.

---

## 7.4 Support endpoint validation

Support endpoints such as lorry parking and charging stations are less dynamic than road events.

For support infrastructure, validation should check:

- Whether support locations are collected
- Whether road IDs are available
- Whether location coordinates are present
- Whether capacity fields are available
- Whether charging power or charging point fields are available
- Whether facility flags are parsed correctly

Support infrastructure should not change as frequently as warnings.

Large unexpected changes in support asset counts should be investigated.

---

# 8. Raw Layer Validation

## 8.1 Raw layer purpose

The raw layer stores the API response as close to the source as possible.

The main purpose of the raw layer is preservation.

The raw layer should allow the project to go back and inspect the original API payload if a downstream transformation behaves unexpectedly.

Important raw fields include:

- Endpoint
- Road ID
- Object identifier
- Snapshot timestamp
- Raw JSON payload
- Collection timestamp

---

## 8.2 Raw record count validation

A basic validation check is to count raw records by endpoint.

    select
        endpoint,
        count(*) as raw_record_count
    from autobahn_raw.raw_autobahn_items
    group by endpoint
    order by endpoint;

This confirms whether the raw table contains records for all expected endpoints.

---

## 8.3 Raw snapshot validation

Because the project uses snapshots, it is important to validate snapshot timestamps.

Useful checks include:

- Earliest snapshot time
- Latest snapshot time
- Number of distinct snapshots
- Records per snapshot
- Endpoints available per snapshot

Example query:

    select
        endpoint,
        snapshot_ts,
        count(*) as records_in_snapshot
    from autobahn_raw.raw_autobahn_items
    group by endpoint, snapshot_ts
    order by snapshot_ts desc, endpoint;

This helps identify missing snapshots or unusual collection behaviour.

---

## 8.4 Raw JSON preservation check

The raw payload should not be empty.

A simple check:

    select
        endpoint,
        count(*) as total_records,
        count(*) filter (where raw_payload is null) as missing_payloads
    from autobahn_raw.raw_autobahn_items
    group by endpoint
    order by endpoint;

If raw payloads are missing, downstream models may not be able to extract required fields.

---

## 8.5 Road ID availability

The road ID is one of the most important fields in the project.

Most analysis depends on grouping by Autobahn road, such as A1, A3, A7, or A9.

A validation check should confirm how many records have missing road IDs.

    select
        endpoint,
        count(*) as total_records,
        count(*) filter (where road_id is null or road_id = '') as missing_road_id
    from autobahn_raw.raw_autobahn_items
    group by endpoint
    order by endpoint;

Missing road IDs reduce the ability to aggregate events by corridor.

---

# 9. Staging Layer Validation

## 9.1 Staging layer purpose

The staging layer converts raw API records into cleaner, standardised tables.

The staging layer should not apply heavy business logic.

Its main purpose is to:

- Extract common fields
- Standardise names
- Cast timestamps
- Keep object identifiers
- Preserve road ID
- Prepare geometry fields
- Create endpoint-specific staging models

The staging layer is the first place where the raw API response becomes structured.

---

## 9.2 Common staging checks

Across all staging models, the following checks are important:

- Primary object identifier is present
- Road ID is present where expected
- Endpoint type is correct
- Snapshot timestamp is present
- Source timestamp fields are cast correctly
- Geometry fields are preserved
- Raw text fields are not accidentally removed

Example checks:

    select
        count(*) as total_rows,
        count(*) filter (where object_id is null) as missing_object_id,
        count(*) filter (where road_id is null) as missing_road_id,
        count(*) filter (where snapshot_ts is null) as missing_snapshot_ts
    from autobahn_prep.stg_roadworks;

The exact schema may vary depending on the model name and field names used in the project.

---

## 9.3 Staging row count comparison

Staging row counts should be compared with raw row counts.

The counts do not always need to match exactly if the staging model filters invalid records, but large differences should be explainable.

Useful comparison:

| Check | Expected result |
|---|---|
| Raw roadworks vs staged roadworks | Similar count unless invalid records are filtered |
| Raw closures vs staged closures | Similar count unless invalid records are filtered |
| Raw warnings vs staged warnings | Similar count unless invalid records are filtered |
| Raw parking vs staged parking | Similar count unless invalid records are filtered |
| Raw charging vs staged charging | Similar count unless invalid records are filtered |

If a staging table contains far fewer records than raw without explanation, the extraction logic should be reviewed.

---

## 9.4 Timestamp casting validation

Timestamps are critical because the project uses timing logic.

The staging layer should validate whether date and time fields were cast correctly.

Examples of timestamp fields include:

- Event start timestamp
- Event end timestamp
- Snapshot timestamp
- Collected timestamp
- Schedule window start
- Schedule window end

Possible issues include:

- Invalid timestamp format
- Missing timezone information
- Date-only values
- End time before start time
- Very old start dates
- Far-future end dates

Very old start dates or far-future end dates are not automatically errors.

They may represent long-running roadwork or closure projects.

They should be interpreted carefully in later preparation models.

---

# 10. Preparation Layer Validation

## 10.1 Preparation layer purpose

The preparation layer applies endpoint-specific interpretation.

This layer is where raw fields become useful planning signals.

Preparation models handle:

- Roadwork classification
- Closure classification
- Warning classification
- Support asset preparation
- Schedule-window extraction
- Timing flags
- Geometry formatting
- Capacity and facility fields
- Charging power fields

Because this layer creates many business fields, it requires stronger validation than the staging layer.

---

## 10.2 Roadwork preparation validation

Roadwork validation should check fields such as:

- Road ID
- Roadwork ID
- Start and end dates
- Roadwork type
- Blocked flag
- Future flag
- Maximum speed
- Maximum width
- Length in kilometres
- Schedule window availability
- Geometry coordinates

Important checks include:

- Width values should be realistic
- Speed values should be realistic
- Length should not be negative
- Blocked flags should be Boolean
- Future flags should be Boolean
- Start and end dates should be interpretable
- Geometry should be available when the source provides it

Example validation logic:

    select
        count(*) as total_roadworks,
        count(*) filter (where max_width_m_clean < 0) as negative_widths,
        count(*) filter (where max_speed_kmh < 0) as negative_speeds,
        count(*) filter (where length_km < 0) as negative_lengths,
        count(*) filter (where road_id is null) as missing_road_id
    from autobahn_prep.prep_roadworks;

---

## 10.3 Roadwork classification validation

The roadwork classification should be checked for unexpected values.

Expected roadwork classifications can include:

- Long-term roadworks
- Short-term or recurring roadworks
- Standard roadworks
- Future roadworks
- Blocked roadworks
- Width-restricted roadworks
- Speed-restricted roadworks

A useful check is:

    select
        roadwork_type,
        count(*) as records
    from autobahn_prep.prep_roadworks
    group by roadwork_type
    order by records desc;

If many records fall into an unknown or generic category, the parsing logic should be reviewed.

---

## 10.4 Closure preparation validation

Closure validation should check fields such as:

- Closure ID
- Road ID
- Closure category
- Closure scope
- Direction
- Start timestamp
- End timestamp
- Severity bucket
- Geometry coordinates

Closure categories should distinguish between:

- Mainline closure
- Mainline full closure
- Both-directions full closure
- Entry or exit closure
- Access road closure
- Connection closure
- Other closure

A useful check:

    select
        closure_group,
        count(*) as records
    from autobahn_prep.prep_closures
    group by closure_group
    order by records desc;

If all closures fall into one category, the classification is not useful enough for freight analysis.

---

## 10.5 Warning preparation validation

Warning records need special handling because they often have less complete timing information.

Warning validation should check:

- Warning ID
- Road ID
- Warning category
- Severity bucket
- Start timestamp
- Delay value if available
- Heavy-goods restriction flag
- Accident category
- Congestion category
- Geometry or point coordinates

Expected warning categories include:

- Accident
- Congestion
- Full closure warning
- Heavy-goods restriction
- Road damage
- Lane closure
- Traffic management
- Broken-down vehicle
- Other warning

A useful check:

    select
        warning_category,
        count(*) as records
    from autobahn_prep.prep_warnings
    group by warning_category
    order by records desc;

Warnings should not be forced into schedule-window logic unless timing data is reliable.

---

## 10.6 Lorry parking preparation validation

Lorry parking validation should check:

- Parking location ID
- Road ID
- Latitude and longitude
- Number of lorry spaces
- Facility fields
- Toilet availability
- Shower availability
- Fuel station availability
- Restaurant availability
- DocStop availability

Important checks include:

- Lorry spaces should not be negative
- Coordinates should be valid
- Facility flags should be Boolean or consistently encoded
- Parking records should have usable point geometry

Example:

    select
        count(*) as total_parking,
        count(*) filter (where lorry_spaces < 0) as negative_spaces,
        count(*) filter (where latitude is null or longitude is null) as missing_coordinates,
        count(*) filter (where road_id is null) as missing_road_id
    from autobahn_prep.prep_parking_lorry;

---

## 10.7 Charging station preparation validation

Charging station validation should check:

- Charging station ID
- Road ID
- Latitude and longitude
- Charging point count
- Maximum charging power
- Connector type
- DC connector availability
- Ad-hoc charging availability
- Barrier-free access

Important checks include:

- Charging point count should not be negative
- Maximum charging power should not be negative
- Coordinates should be valid
- Charging power should be within a realistic range
- Charging stations should have point geometry

Example:

    select
        count(*) as total_charging,
        count(*) filter (where charging_point_count < 0) as negative_charging_points,
        count(*) filter (where max_power_kw < 0) as negative_power_values,
        count(*) filter (where latitude is null or longitude is null) as missing_coordinates,
        count(*) filter (where road_id is null) as missing_road_id
    from autobahn_prep.prep_charging_stations;

---

# 11. Schedule Window Validation

## 11.1 Why schedule windows need separate validation

Schedule windows are one of the most important parts of the project.

They convert parent events into planning periods.

This matters because a roadwork or closure may be long-running, but the operational disruption may only happen during specific windows.

Schedule-window validation checks whether timing fields are usable for planning.

---

## 11.2 Window start and end validation

For roadwork and closure schedule windows, checks should include:

- Window start date is present
- Window end date is present where available
- End date is not before start date unless the logic supports cross-midnight interpretation
- Window duration is calculated correctly
- Very long windows are classified separately
- Already-ended windows are identified
- Upcoming windows are identified

Example:

    select
        count(*) as total_windows,
        count(*) filter (where window_start_ts is null) as missing_start,
        count(*) filter (where window_end_ts is null) as missing_end,
        count(*) filter (where window_end_ts < window_start_ts) as end_before_start
    from autobahn_prep.prep_roadwork_schedule_windows;

Cross-midnight logic should be handled carefully because a time such as 22:00 to 05:00 is valid even though the end time appears earlier than the start time when only time-of-day is considered.

---

## 11.3 Planning horizon validation

The planning horizon bucket should be checked for expected values.

Expected buckets include:

- unknown_start_date
- already_ended
- active_or_in_window
- starts_today
- next_24h
- next_72h
- next_7_days
- next_14_days
- next_30_days
- future_beyond_30_days

Validation query:

    select
        planning_horizon_bucket,
        count(*) as records
    from autobahn_marts.mart_disruption_windows_upcoming
    group by planning_horizon_bucket
    order by records desc;

If a bucket is empty, that is not always an error.

It may depend on the current operational date.

However, unexpected bucket names should be corrected.

---

## 11.4 Night-window validation

Night-window logic should be validated because freight movement often uses overnight periods.

Checks should confirm:

- Night windows are identified
- Cross-midnight windows are identified
- Recurring windows are identified
- Continuous windows are identified separately where relevant

Example:

    select
        is_night_window,
        crosses_midnight,
        count(*) as records
    from autobahn_marts.mart_disruption_windows_upcoming
    group by is_night_window, crosses_midnight
    order by records desc;

---

## 11.5 Long-term project window validation

Very long windows should not be treated the same as short operational windows.

The model classifies windows by duration.

Expected duration classes include:

- unknown_duration_class
- short_operational_window
- multi_day_operational_window
- extended_operational_window
- long_planned_window
- long_term_project_phase

Validation query:

    select
        window_duration_class,
        count(*) as records
    from autobahn_marts.mart_disruption_windows_upcoming
    group by window_duration_class
    order by records desc;

This helps separate immediate operational windows from long-running project phases.

---

# 12. Mart Layer Validation

## 12.1 Mart layer purpose

The mart layer creates final business-ready tables for the Streamlit app.

The mart layer should be validated because it is the direct source of the application.

The main marts are:

- mart_event_surface_latest
- mart_disruption_windows_upcoming
- mart_corridor_intelligence_latest
- mart_dashboard_overview_latest
- mart_map_layers_latest

---

## 12.2 Event surface validation

The event surface mart combines risk and support objects into one common structure.

Validation should check:

- Object type values are expected
- Risk events have freight relevance scores
- Support assets have support value scores
- Decision buckets are populated
- Dispatcher action buckets are populated
- Operational priority scores are present
- Coordinates or geometry are available where possible
- Latest snapshot logic is applied

Expected object types:

- roadwork
- warning
- closure
- lorry_parking
- charging_station

Example:

    select
        object_type,
        count(*) as records
    from autobahn_marts.mart_event_surface_latest
    group by object_type
    order by records desc;

---

## 12.3 Score range validation

Object-level scores should stay within expected ranges.

Risk events should have freight relevance scores between 0 and 100.

Support assets should have support value scores between 0 and 100.

Example:

    select
        count(*) filter (
            where freight_relevance_score < 0
               or freight_relevance_score > 100
        ) as invalid_risk_scores,
        count(*) filter (
            where support_value_score < 0
               or support_value_score > 100
        ) as invalid_support_scores
    from autobahn_marts.mart_event_surface_latest;

If the query returns values above zero, the scoring logic should be reviewed.

---

## 12.4 Decision bucket validation

Decision buckets should match the score ranges.

Example:

    select
        decision_score_bucket,
        count(*) as records,
        min(coalesce(freight_relevance_score, support_value_score)) as min_score,
        max(coalesce(freight_relevance_score, support_value_score)) as max_score
    from autobahn_marts.mart_event_surface_latest
    group by decision_score_bucket
    order by decision_score_bucket;

This check helps confirm that buckets such as critical, high, medium, and low are aligned with the numeric score rules.

---

## 12.5 Corridor mart validation

The corridor mart aggregates risk and support by road ID.

Validation should check:

- One row per road ID
- Corridor scores are between 0 and 100
- Support scores are between 0 and 100
- Risk-support gap is not negative
- Dispatcher corridor action is populated
- Dominant risk driver is populated
- Support profile is populated

Example:

    select
        count(*) as rows,
        count(distinct road_id) as distinct_roads
    from autobahn_marts.mart_corridor_intelligence_latest;

The number of rows should match the number of distinct roads.

---

## 12.6 Corridor score range validation

The following corridor scores should be checked:

- latest_event_risk_score
- schedule_pressure_score
- support_shield_score
- lorry_parking_shield_score
- charging_readiness_score
- corridor_freight_risk_score
- risk_support_gap_score
- support_surplus_score

Example:

    select
        count(*) filter (where latest_event_risk_score < 0 or latest_event_risk_score > 100) as invalid_event_risk,
        count(*) filter (where schedule_pressure_score < 0 or schedule_pressure_score > 100) as invalid_schedule_pressure,
        count(*) filter (where support_shield_score < 0 or support_shield_score > 100) as invalid_support_shield,
        count(*) filter (where corridor_freight_risk_score < 0 or corridor_freight_risk_score > 100) as invalid_corridor_risk
    from autobahn_marts.mart_corridor_intelligence_latest;

All invalid counts should be zero.

---

## 12.7 Dashboard overview validation

The dashboard overview mart powers high-level KPI cards.

Validation should check whether KPI values match the underlying marts.

Examples:

- Total risk events should match risk object count from the event surface.
- Total support assets should match support object count from the event surface.
- Roadworks should match object type roadwork.
- Closures should match object type closure.
- Warnings should match object type warning.
- Upcoming windows should match the disruption window mart.
- Tier 1 corridors should match the corridor mart.

This check prevents the overview page from displaying numbers that do not agree with detailed pages.

---

## 12.8 Map layer validation

The map layer should be validated for geometry usability.

Checks should include:

- Path objects have path geometry where expected
- Point objects have point coordinates
- Latitude and longitude are in valid ranges
- Map payload fields are not empty
- Geometry mode is correct
- Object type is preserved
- Display priority is populated

Valid coordinate ranges:

| Field | Valid range |
|---|---|
| Latitude | -90 to 90 |
| Longitude | -180 to 180 |

Example:

    select
        count(*) filter (
            where latitude < -90 or latitude > 90
        ) as invalid_latitude,
        count(*) filter (
            where longitude < -180 or longitude > 180
        ) as invalid_longitude
    from autobahn_marts.mart_map_layers_latest;

---

# 13. Duplicate and Latest Snapshot Validation

## 13.1 Why duplicate handling matters

The project uses snapshot collection.

This means the same event can appear in multiple snapshots.

This is expected and not automatically a problem.

However, the latest application view should avoid showing the same object many times simply because it was collected repeatedly.

Therefore, latest-snapshot logic and object-level deduplication are important.

---

## 13.2 Expected duplicate behaviour

There are two different meanings of duplicate records.

| Situation | Interpretation |
|---|---|
| Same object appears across multiple snapshots | Expected snapshot history |
| Same object appears multiple times in the latest event surface | Usually should be reviewed |
| Same support asset appears across repeated support snapshots | Expected if history is preserved |
| Same object appears with different timestamps | May indicate event updates over time |

The project should preserve historical collection but show clean latest objects in the app.

---

## 13.3 Latest object validation

The latest event surface should represent the latest relevant view.

Validation can check whether each object appears once per object type and object ID.

Example:

    select
        object_type,
        object_id,
        count(*) as records
    from autobahn_marts.mart_event_surface_latest
    group by object_type, object_id
    having count(*) > 1
    order by records desc;

If this query returns many records, the latest surface logic should be reviewed.

There may be exceptions if the same source object legitimately appears on multiple roads or geometry segments, but those cases should be understood.

---

# 14. Geometry Validation

## 14.1 Why geometry validation matters

The Streamlit application uses maps and route-level filtering.

This requires usable geometry.

If geometry is missing or invalid, events may not appear on the map or may not be included in route analysis.

Geometry validation is therefore important for both visual accuracy and route evaluation.

---

## 14.2 Point geometry validation

Support assets and some warning records use point geometry.

Validation should check:

- Latitude is present
- Longitude is present
- Latitude is within valid range
- Longitude is within valid range
- Coordinates are not accidentally reversed

Example:

    select
        object_type,
        count(*) as records,
        count(*) filter (where latitude is null or longitude is null) as missing_coordinates
    from autobahn_marts.mart_event_surface_latest
    where object_type in ('lorry_parking', 'charging_station', 'warning')
    group by object_type
    order by object_type;

---

## 14.3 Path geometry validation

Roadworks, closures, and some warnings can use line geometry.

Validation should check:

- Geometry coordinates exist
- Path contains more than one coordinate point
- The path is formatted correctly for the Streamlit map
- Coordinate ordering is consistent
- Geometry is attached to the correct road ID

Path geometry is important because roadworks and closures often affect road sections, not only one location.

---

## 14.4 Missing geometry handling

Missing geometry does not always mean the record is invalid.

Some API records may contain useful text, timing, or road ID information even when geometry is missing.

The app should handle missing geometry by:

- Excluding the object from map layers if necessary
- Keeping the object in tables and summaries where useful
- Showing a clear message if geometry is unavailable
- Avoiding false map placement

This prevents the app from losing non-spatial information simply because coordinates are missing.

---

# 15. Scoring Validation

## 15.1 Why scoring validation matters

The project uses rule-based indexes.

Because the scores influence rankings, map priority, route red flags, and dispatcher categories, the scoring rules must be checked carefully.

Scoring validation checks whether:

- Scores stay within expected ranges
- Categories match scores
- High-risk conditions receive high scores
- Support scores are capped correctly
- Operational priority sorts objects correctly
- Corridor scores are calculated consistently

---

## 15.2 Freight relevance score validation

Risk events should receive freight relevance scores according to their object type and condition.

Examples:

- Both-directions full closure should receive a very high score
- Mainline full closure should receive a very high score
- Heavy-goods restriction warning should receive a very high score
- Narrow roadwork should receive a higher score than standard roadwork
- Long or speed-restricted roadwork should receive medium relevance

Validation should compare conditions against assigned scores.

Example:

    select
        object_type,
        severity_bucket,
        decision_score_bucket,
        min(freight_relevance_score) as min_score,
        max(freight_relevance_score) as max_score,
        count(*) as records
    from autobahn_marts.mart_event_surface_latest
    where object_group = 'risk_event'
    group by object_type, severity_bucket, decision_score_bucket
    order by object_type, max_score desc;

---

## 15.3 Support value score validation

Support assets should receive support value scores based on visible capacity and features.

Examples:

- Large lorry parking locations should score higher than small ones
- Parking with facilities should receive additional value
- High-power charging stations should score higher than low-power stations
- More charging points should increase support value, up to the cap

Validation should check support score ranges by support type:

    select
        object_type,
        min(support_value_score) as min_score,
        max(support_value_score) as max_score,
        avg(support_value_score) as avg_score,
        count(*) as records
    from autobahn_marts.mart_event_surface_latest
    where object_group = 'support_asset'
    group by object_type
    order by object_type;

---

## 15.4 Operational priority validation

Operational priority score is used for sorting.

Risk events intentionally receive a much higher base than support assets.

Expected logic:

    Risk event = 1000 + freight relevance score
    Support asset = 100 + support value score

Validation should confirm that risk events sort above support assets.

Example:

    select
        object_group,
        min(operational_priority_score) as min_priority,
        max(operational_priority_score) as max_priority
    from autobahn_marts.mart_event_surface_latest
    group by object_group;

Risk-event priority should be higher than support-asset priority.

---

## 15.5 Window pressure score validation

Window pressure scores should stay between 0 and 100.

They should increase when windows are:

- Closure-related
- Critical
- Urgent
- Night windows
- Cross-midnight windows
- Recurring windows

Validation query:

    select
        min(freight_window_pressure_score) as min_score,
        max(freight_window_pressure_score) as max_score,
        count(*) filter (
            where freight_window_pressure_score < 0
               or freight_window_pressure_score > 100
        ) as invalid_scores
    from autobahn_marts.mart_disruption_windows_upcoming;

The invalid score count should be zero.

---

## 15.6 Dispatcher action validation

Dispatcher action categories should match score thresholds.

Examples:

- Critical or very high scores should produce stronger action labels
- Low scores should not produce immediate action labels
- Long-term windows should receive long-term planning labels where appropriate

Validation query:

    select
        dispatcher_planning_action,
        min(freight_window_pressure_score) as min_score,
        max(freight_window_pressure_score) as max_score,
        count(*) as records
    from autobahn_marts.mart_disruption_windows_upcoming
    group by dispatcher_planning_action
    order by max_score desc;

This confirms that planning actions are aligned with score ranges.

---

# 16. Streamlit Application Validation

## 16.1 Why app validation matters

Even when the database is correct, the application can still show incorrect or confusing information.

Streamlit validation checks whether:

- Data loads successfully
- Filters work correctly
- KPI cards match mart values
- Maps show expected objects
- Tables match selected filters
- Route analysis updates dynamically
- Empty states are clear
- Score explanations are visible

---

## 16.2 Basic app loading validation

The first application validation step is to confirm that the app starts.

Useful commands:

    docker ps -a | grep autobahn-streamlit || true

    docker logs --tail 80 autobahn-streamlit

The app should run without connection errors.

If the app cannot connect to PostgreSQL, the database environment variables or network configuration should be checked.

---

## 16.3 KPI validation

KPI cards should be compared with database query results.

For example:

- Roadwork KPI should match count of roadwork objects
- Closure KPI should match count of closure objects
- Warning KPI should match count of warning objects
- Support KPI should match count of lorry parking and charging assets
- Upcoming windows KPI should match the disruption window mart

This prevents the application from showing numbers that look correct but do not match the source marts.

---

## 16.4 Filter validation

Filters should be tested manually.

Important checks include:

- Selecting a road updates all road-level charts
- Selecting a route updates route-level cards and map
- Changing date range updates window results
- Changing operating time updates overlap logic
- Changing route buffer changes included nearby objects
- Object-type filters hide and show correct layers
- Support filters only affect support assets
- Empty selections show readable messages

A filter that updates only one chart but not the rest of the page can create user confusion.

---

## 16.5 Map validation

Map validation should check:

- Risk layers appear correctly
- Support layers appear correctly
- Roadwork paths appear as road sections where geometry exists
- Closure paths appear correctly
- Parking and charging stations appear as points
- Tooltips display readable information
- Objects match the selected road or route filter
- No obvious coordinate reversal occurs

A simple map validation approach is to select a known road and confirm that the displayed objects match the tables below the map.

---

## 16.6 Route page validation

The Route Command Centre requires special validation because it combines distance, route geometry, object matching, support matching, and schedule windows.

Checks should include:

- Origin and destination are accepted
- Candidate routes are created or loaded
- Route road labels are visible
- Route distance is calculated
- Route buffer includes nearby objects
- Risk objects near the route appear in tables
- Support assets near the route appear in tables
- Recommended route changes when assumptions change
- Alternative route is not unrealistically long
- Route red flags match the underlying objects
- Window heatmap changes with date and time filters

The route recommendation should be described as rule-based.

It should not be presented as official navigation advice.

---

# 17. dbt Validation and Testing

## 17.1 Why dbt tests are useful

dbt tests help make data quality checks repeatable.

Manual SQL checks are useful during development, but dbt tests make validation part of the pipeline.

Recommended dbt tests include:

- Not-null tests
- Accepted-value tests
- Unique tests
- Relationship tests
- Custom score-range tests
- Custom timestamp tests
- Custom geometry tests
- Source freshness checks

---

## 17.2 Recommended not-null tests

Important fields that should usually be tested for not-null include:

- object_id
- road_id
- object_type
- object_group
- snapshot_ts
- planning_horizon_bucket
- decision_score_bucket
- dispatcher_action_bucket
- road_id in corridor mart
- corridor_freight_risk_score
- support_shield_score

Some exceptions may exist for records where the source data does not provide the field.

Those exceptions should be documented.

---

## 17.3 Recommended accepted-value tests

Accepted-value tests are useful for categorical fields.

Fields suitable for accepted-value tests include:

- object_type
- object_group
- severity_bucket
- decision_score_bucket
- dispatcher_action_bucket
- planning_horizon_bucket
- window_pressure_bucket
- window_temporal_status
- dispatcher_planning_action
- dispatcher_corridor_action
- dominant_risk_driver
- support_profile

Accepted-value tests prevent unexpected labels from silently entering the application.

---

## 17.4 Recommended score-range tests

Custom tests should confirm that normal index scores stay between 0 and 100.

Fields suitable for score-range tests include:

- freight_relevance_score
- support_value_score
- freight_window_pressure_score
- latest_event_risk_score
- schedule_pressure_score
- support_shield_score
- lorry_parking_shield_score
- charging_readiness_score
- corridor_freight_risk_score
- risk_support_gap_score
- support_surplus_score

Operational priority score should not use the same 0-to-100 test because it intentionally exceeds 100 for sorting.

---

## 17.5 Recommended freshness tests

Freshness checks should be used for source tables and marts.

Important freshness checks include:

- Latest API collection timestamp
- Latest raw snapshot timestamp
- Latest dbt mart build timestamp
- Time since last successful collection
- Time since last successful dbt run

Freshness checks are important because an operational dashboard can look correct while still showing stale data.

---

# 18. Known Data Quality Challenges

## 18.1 Historical start dates

Some records may contain old start dates.

This does not mean the project collected data from those historical dates.

It means the latest API snapshot still contained a long-running event whose project lifecycle began earlier.

The project handles this by separating parent events from operational windows.

---

## 18.2 Far-future end dates

Some roadwork or closure records may contain far-future end dates.

These may represent long-term projects or administrative planning records.

They should not automatically be interpreted as immediate daily disruption.

The schedule-window logic and planning-horizon buckets help separate immediate relevance from long-term project context.

---

## 18.3 Missing warning end times

Warnings often have limited end-time information.

This makes them difficult to use for long-term planning windows.

The project treats warnings mainly as latest-snapshot risk objects rather than full schedule-window objects.

---

## 18.4 Missing support availability

Lorry parking and charging data shows visible infrastructure.

It does not show real-time occupancy or charger availability.

Therefore, support scores should be interpreted as support strength, not live availability.

---

## 18.5 Same road does not mean same location

Corridor-level support is grouped by Autobahn road ID.

A parking location on the same road may still be far away from a specific closure or roadwork.

Route-level spatial filtering gives better proximity context than corridor-level aggregation.

---

## 18.6 Geometry inconsistencies

Some records may contain complete line geometry, while others may only contain points or missing geometry.

The map layer must therefore support both path and point objects.

The absence of geometry should be handled clearly instead of causing application errors.

---

# 19. Validation Checklist

The following checklist summarises the main validation steps.

## 19.1 Collection checks

- API endpoints return responses
- Collection logs are written
- Snapshot timestamps are present
- Records are received for expected endpoints
- Failed API calls are visible
- Sudden drops or spikes are reviewed

## 19.2 Raw layer checks

- Raw JSON payload is preserved
- Endpoint names are present
- Road IDs are present where expected
- Snapshot timestamps are present
- Record counts are reasonable
- Raw records exist for all expected endpoints

## 19.3 Staging checks

- Common fields are extracted
- Timestamps are cast correctly
- Object IDs are present
- Road IDs are preserved
- Geometry fields are preserved
- Staging counts are explainable compared with raw counts

## 19.4 Preparation checks

- Roadworks are classified correctly
- Closures are grouped correctly
- Warnings are categorised correctly
- Parking capacity is parsed correctly
- Charging power is parsed correctly
- Schedule windows are created correctly
- Night and cross-midnight flags are correct

## 19.5 Mart checks

- Scores stay within expected ranges
- Buckets match score thresholds
- Latest event surface avoids unintended duplicates
- Corridor mart has one row per road ID
- Dashboard overview matches detailed marts
- Map layers contain usable geometry
- Route analysis uses filtered objects correctly

## 19.6 Application checks

- Streamlit app starts
- Database connection works
- KPI cards match mart counts
- Filters update the page correctly
- Maps display correct layers
- Route recommendation updates with controls
- Empty states are understandable
- Methodology and limitations are explained

---

# 20. Example Validation Queries

This section lists practical SQL checks that can be used during development.

The exact schema names may need to be adjusted depending on the local dbt configuration.

## 20.1 Count latest event objects

    select
        object_type,
        count(*) as records
    from autobahn_marts.mart_event_surface_latest
    group by object_type
    order by records desc;

## 20.2 Check missing road IDs

    select
        object_type,
        count(*) as total_records,
        count(*) filter (where road_id is null or road_id = '') as missing_road_id
    from autobahn_marts.mart_event_surface_latest
    group by object_type
    order by object_type;

## 20.3 Check score ranges

    select
        count(*) filter (
            where freight_relevance_score < 0
               or freight_relevance_score > 100
        ) as invalid_freight_scores,
        count(*) filter (
            where support_value_score < 0
               or support_value_score > 100
        ) as invalid_support_scores
    from autobahn_marts.mart_event_surface_latest;

## 20.4 Check planning horizon buckets

    select
        planning_horizon_bucket,
        count(*) as records
    from autobahn_marts.mart_disruption_windows_upcoming
    group by planning_horizon_bucket
    order by records desc;

## 20.5 Check window pressure buckets

    select
        window_pressure_bucket,
        min(freight_window_pressure_score) as min_score,
        max(freight_window_pressure_score) as max_score,
        count(*) as records
    from autobahn_marts.mart_disruption_windows_upcoming
    group by window_pressure_bucket
    order by max_score desc;

## 20.6 Check corridor actions

    select
        dispatcher_corridor_action,
        count(*) as corridors,
        min(corridor_freight_risk_score) as min_risk,
        max(corridor_freight_risk_score) as max_risk,
        min(risk_support_gap_score) as min_gap,
        max(risk_support_gap_score) as max_gap
    from autobahn_marts.mart_corridor_intelligence_latest
    group by dispatcher_corridor_action
    order by max_risk desc;

## 20.7 Check map geometry modes

    select
        geometry_mode,
        object_type,
        count(*) as records
    from autobahn_marts.mart_map_layers_latest
    group by geometry_mode, object_type
    order by geometry_mode, object_type;

## 20.8 Check possible duplicate latest objects

    select
        object_type,
        object_id,
        count(*) as records
    from autobahn_marts.mart_event_surface_latest
    group by object_type, object_id
    having count(*) > 1
    order by records desc;

---

# 21. Validation Results Interpretation

Validation results should be interpreted carefully.

Not every unusual value is automatically an error.

For example:

- Old start dates may reflect long-running roadworks.
- Future end dates may reflect project lifecycle information.
- Missing warning end times may be normal for warning records.
- A low number of warnings may reflect the latest snapshot.
- Missing geometry may be a source limitation.
- Repeated objects across raw snapshots are expected.
- Support assets without live occupancy are still valid infrastructure records.

The goal is to separate real pipeline problems from expected API behaviour.

---

# 22. Documentation Validation

Data quality also depends on clear documentation.

The project documentation should clearly explain:

- What the app does
- What the app does not do
- How scores are calculated
- How scores should be interpreted
- What the limitations are
- Which fields power the final views
- Which assumptions are used
- How to reproduce the pipeline
- How to validate the data

This prevents users from misinterpreting the application.

For example, the documentation should clearly state:

    Scores are rule-based planning indexes.
    They are not probabilities or official severity ratings.

This is a documentation-level validation rule because it protects the project from overclaiming.

---

# 23. Current Validation Status

The project was validated as a portfolio-grade analytical prototype.

The following areas were checked during development:

- API collection was able to collect expected endpoint data.
- Raw records were stored in PostgreSQL.
- Staging models extracted key fields from raw records.
- Preparation models classified roadworks, closures, warnings, parking, and charging data.
- Schedule-window models produced planning horizon, night, and cross-midnight fields.
- Mart models produced event, window, corridor, dashboard, and map-ready outputs.
- Streamlit was able to load final mart data.
- Main filters and pages were tested manually.
- Scoring logic was documented for interpretation.
- Known limitations were identified.

The project should not be described as fully production-validated.

It should be described as a transparent and validated analytical prototype.

---

# 24. Remaining Validation Gaps

The following validation gaps remain:

- No long-term historical comparison against official traffic outcomes
- No validation against actual freight delivery delay data
- No real-time parking availability validation
- No real-time charger availability validation
- No expert-certified scoring calibration
- No automated alerting for stale data
- No production monitoring dashboard
- No route recommendation validation against professional routing software
- No legal truck-routing validation
- Limited testing of API outages or partial failures

These gaps are expected for a bootcamp or portfolio prototype.

They should be addressed before production use.

---

# 25. Recommended Future Validation Improvements

Future improvements should include:

- Add dbt tests for all key marts
- Add source freshness checks
- Add automated row count anomaly checks
- Add geometry validation tests
- Add accepted-value tests for all buckets and categories
- Add score-range tests
- Add API collection failure alerts
- Add dashboard data freshness warnings
- Add route-output validation with known test routes
- Add expert review of scoring thresholds
- Compare disruption scores with historical delay or closure impact data
- Validate support infrastructure against external datasets where possible
- Add CI/CD checks before deployment

These improvements would make the system more reliable and easier to maintain.

---

# 26. Summary

The Autobahn Freight Risk Intelligence project uses a layered validation approach.

Data quality is checked across:

- API collection
- Raw storage
- Staging models
- Preparation models
- Schedule windows
- Business marts
- Map layers
- Streamlit application
- Documentation

The most important validation idea is that the project should be transparent.

Every final score, bucket, and dashboard value should be traceable back to:

- A source API record
- A cleaned field
- A documented rule
- A dbt mart calculation
- A clear application label

The validation process confirms that the project is suitable as a decision-support prototype.

It does not make the app an official traffic system, legal routing tool, or production dispatch platform.

The project is strongest when it is presented as a transparent analytical system that converts public Autobahn disruption and support data into structured freight-planning intelligence.