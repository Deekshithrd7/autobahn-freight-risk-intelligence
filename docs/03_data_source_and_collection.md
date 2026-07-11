Data Source and Collection
==========================

Purpose of this document
------------------------

This document explains where the project data comes from, which API endpoints were collected, why snapshots were required, how the Airflow collection jobs work, and how raw API responses are stored and monitored.

The collection layer is the first stage of the Autobahn Freight Risk Intelligence pipeline.

Its responsibility is limited to extraction and loading.

It does not clean, classify, or score the data. Those tasks are handled later by dbt.

Data source
-----------

The project uses the public Autobahn API for the German Autobahn network.

The base API address used by the collection jobs is:

    `   https://verkehr.autobahn.de/o/autobahn   `

The API provides a list of available Autobahn roads and service endpoints containing road events and support infrastructure.

The project uses the API as an operational source of the latest available road objects.

It should not be interpreted as a complete historical traffic archive or as second by second vehicle traffic data.

Why snapshot collection was required
------------------------------------

The API returns the road objects available API endpoints were collected, why snapshots were when a request is made.

If the pipeline simply replaced yesterday's data with today's response, it would only preserve the latest state. It would not be possible to determine:

1.  When an event first appeared in the collected data
    
2.  How many snapshots contained the same event
    
3.  Whether a warning remained visible across several collection runs
    
4.  Whether an event disappeared from later snapshots
    
5.  Whether an event end date changed between observations
    
6.  How the operational event surface changed during the collection period
    

To preserve this history, every collection run creates a timestamped snapshot.

Each record is stored with both a snapshot identifier and a snapshot timestamp.

This allows the project to distinguish between:

`   The identity of the road event  The time when the pipeline observed the event   `

Available roads
---------------

At the beginning of each collection run, the pipeline requests the API root endpoint:

`   https://verkehr.autobahn.de/o/autobahn/   `

The response contains the list of Autobahn road identifiers available through the API.

The collector:

1.  Removes empty road values
    
2.  Trims unnecessary spaces
    
3.  Removes duplicate road identifiers
    
4.  Sorts the roads before processing
    

The pipeline then calls the required service endpoints for every available Autobahn road.

This design avoids maintaining a manually written road list and allows the collection process to follow the roads exposed by the API.

Collection architecture
-----------------------

Two separate Airflow DAGs are used:

`   autobahn_risk_events_snapshot  autobahn_support_infrastructure_snapshot   `

The separation was intentional.

Risk events can change frequently and therefore require more frequent collection.

Support infrastructure changes less often and does not need the same collection frequency.

This reduces unnecessary API requests and storage while keeping the operational risk layer more current.

Risk event collection DAG
-------------------------

### DAG name

`   autobahn_risk_events_snapshot   `

### Purpose

The risk event DAG collects dynamic road disruption objects for every available Autobahn road.

### Endpoints collected

`   roadworks  warning  closure   `

### Collection frequency

The DAG is scheduled every two hours.

`   0 */2 * * *   `

This means it runs at the beginning of every second hour.

### Why every two hours

Roadworks, warnings, and closures can change during the day.

A two hour collection interval provides repeated operational observations without creating an unnecessarily heavy collection workload for the project server.

### Airflow controls

The DAG uses:

`   catchup = false  max_active_runs = 1   `

catchup = false prevents Airflow from automatically creating historical runs for periods before the DAG became active.

max\_active\_runs = 1 prevents overlapping executions of the same DAG.

This is important because one collection run already loops through all available roads and all three risk endpoints.

Support infrastructure collection DAG
-------------------------------------

### DAG name

`   autobahn_support_infrastructure_snapshot   `

### Purpose

The support DAG collects infrastructure objects that may support road and freight operations.

### Endpoints collected by the DAG

`   parking_lorry  electric_charging_station  webcam   `

### Analytical endpoints used in the final product

The final dbt models and Streamlit application use:

`  parking_lorry  electric_charging_station   `

Webcam metadata was collected during the project, but it was not included in the final analytical marts or Streamlit application.

This decision was made because the final product focused on structured risk events, support capacity, charging infrastructure, schedules, and route analysis.

### Collection frequency

The support DAG is scheduled once per day at 20:00.

`   0 20 * * *   `

The schedule uses the Europe/Berlin timezone defined in the DAG.

### Why support data is collected daily

Lorry parking locations, charging stations, and webcam metadata do not normally change as frequently as dynamic traffic events.

Collecting them every two hours would create repeated records without providing equivalent analytical value.

A daily collection is more appropriate for this infrastructure layer.

### Airflow controls

The support DAG also uses:

`   catchup = false  max_active_runs = 1   `

This prevents historical catchup runs and overlapping support collection jobs.

Snapshot identification
-----------------------

At the beginning of each DAG run, the collector creates:

`   snapshot_time  snapshot_id   `

snapshot\_time records the collection time in the Europe/Berlin timezone.

snapshot\_id is created from that timestamp using a compact format containing the date, time, and timezone offset.

A typical snapshot identifier follows this structure:

`   YYYYMMDDTHHMMSS+OFFSET   `

The same snapshot identifier is assigned to all records collected during one DAG run.

This makes it possible to reconstruct the complete API observation from a specific collection run.

API request pattern
-------------------

For every road and endpoint, the pipeline builds a request in this form:

`   https://verkehr.autobahn.de/o/autobahn/{road_id}/services/{endpoint}   `

Examples include:

`   https://verkehr.autobahn.de/o/autobahn/A3/services/roadworks  https://verkehr.autobahn.de/o/autobahn/A7/services/warning  https://verkehr.autobahn.de/o/autobahn/A1/services/closure  https://verkehr.autobahn.de/o/autobahn/A9/services/parking_lorry   `

Each API request uses a 30 second timeout.

If the API returns HTTP status code 204, the response is treated as a valid empty result rather than as a failure.

For other responses, the collector checks the HTTP status and then reads the relevant record list from the JSON response.

Record validation during collection
-----------------------------------

Each API record is expected to contain an identifier.

Records without an identifier are skipped.

This is necessary because the identifier is used to distinguish one event or infrastructure object from another across roads, endpoints, and snapshots.

The collector also extracts display\_type as a convenient common field while preserving the entire original API object as JSON.

Raw storage design
------------------

The collection layer writes to the PostgreSQL schema:

`   autobahn_raw   `

Two raw tables are used:

`   raw_autobahn_items  api_collection_log   `

The DAGs create the schema and tables if they do not already exist.

This makes the collection jobs more portable and reduces the risk of failure caused by missing raw objects.

Table: raw\_autobahn\_items
---------------------------

This table stores the raw API records.

### Grain

One row represents one API object observed for one road, endpoint, and snapshot.

### Main fields

`   id  snapshot_id  snapshot_time  road_id  endpoint  identifier  display_type  raw_json  inserted_at   `

### Why the full JSON is preserved

The original API object is stored in the raw\_json JSONB column.

This provides several benefits:

1.  The original source record remains available for traceability
    
2.  New fields can be extracted later without recollecting the API data
    
3.  Transformation logic can be improved while keeping the original observation
    
4.  Parsed values can be compared with the source record during validation
    
5.  Nested geometry, impact, and description fields remain available
    

The raw layer is therefore intentionally minimally transformed.

Duplicate prevention inside one snapshot
----------------------------------------

A unique index is created using:

`   snapshot_id  road_id  endpoint  identifier   `

The insert statement uses:

`   ON CONFLICT DO NOTHING   `

This prevents the same API object from being inserted twice within the same snapshot, road, and endpoint combination.

However, the same identifier is allowed to appear in later snapshots.

This is intentional.

An identifier appearing in several snapshots is evidence of repeated observation or event persistence, not necessarily duplication.

Table: api\_collection\_log
---------------------------

This table records the result of each road and endpoint API call.

### Grain

One row represents one road and endpoint request during a collection snapshot.

### Main fields

`   snapshot_id  snapshot_time  road_id  endpoint  status  records_found  records_inserted  error_message  inserted_at   `

### Why a separate collection log is required

The collection log makes it possible to distinguish between:

`   An endpoint returning no records  An API request failing  Records being found but not inserted  A complete successful request   `

This is important because an empty API response does not automatically mean the collection process failed.

The log supports operational checks, debugging, and data completeness validation.

Success handling
----------------

When a road and endpoint request succeeds, the collector records:

`   status = success  records_found  records_inserted  error_message = null   `

records\_found represents the number of records returned by the API.

records\_inserted represents the number of rows inserted into the raw table after identifier checks and conflict handling.

Failure handling
----------------

Each road and endpoint call is wrapped in its own error handling block.

If one API request fails:

1.  The error is printed in the task logs
    
2.  The current database transaction is rolled back
    
3.  A failed record is written to api\_collection\_log
    
4.  The error message is preserved
    
5.  The collector continues with the remaining road and endpoint combinations
    

This prevents one failed request from automatically stopping collection for every other Autobahn road.

PostgreSQL connection handling
------------------------------

The collector opens one PostgreSQL connection for the collection task.

The connection is closed in a finally block.

This ensures that the database connection is released even if an unexpected error occurs during collection.

Collection dates and event dates
--------------------------------

The project distinguishes between collection time and event lifecycle time.

### Collection time

This is when the Airflow pipeline observed and stored the API record.

The usable project snapshot series begins from 27 May 2026.

### Event lifecycle time

This is a start or end date contained inside the API record.

A roadwork returned in a 2026 snapshot may contain a project start date from several years earlier or an end date far into the future.

These event dates do not mean that the project collected data during those years.

They describe the lifecycle of the road event or infrastructure project as provided by the API.

### Operational planning time

Later dbt models extract planning relevant windows from event descriptions.

These windows answer questions such as:

`   Is the event active now?  Does it begin within 24 hours?  Does it occur at night?  Does it cross midnight?  Does it repeat on selected weekdays?   `

This separation prevents long project lifecycle dates from being confused with short operational disruption periods.

Why extraction and transformation are separated
-----------------------------------------------

Airflow is used only for collecting and loading API records.

The DAGs do not contain the main business classification or scoring logic.

This separation follows a clear ELT design:

`   Airflow extracts and loads  PostgreSQL preserves raw snapshots  dbt transforms and models  Streamlit presents the final data product   `

Keeping transformation logic in dbt provides:

1.  Version controlled SQL models
    
2.  Clear dependencies between models
    
3.  Reusable transformation logic
    
4.  Easier testing
    
5.  Better documentation
    
6.  Separation between ingestion and analytics
    

Known collection considerations
-------------------------------

### API dependency

The pipeline depends on the availability and completeness of the public Autobahn API.

### Missing identifiers

Records without an identifier are skipped because they cannot be reliably tracked.

### Partial collection runs

One road or endpoint request may fail while other requests succeed.

The collection log must therefore be checked when validating snapshot completeness.

### Repeated infrastructure snapshots

Support infrastructure can appear unchanged across daily snapshots.

The downstream support preparation models therefore use latest daily snapshot logic rather than treating every repeated support row as a new infrastructure asset.

### Manual and delayed support runs

During the project, some support DAG dates contained more than one nearby execution because of manual and delayed runs.

The downstream models handle this by selecting the latest support snapshot for each date.

### Webcam exclusion

Webcam metadata was collected by the support DAG but excluded from the final analytical product.

It remains outside the final risk, support, and route decision logic.

Summary
-------

The collection layer creates a reproducible observational history of the German Autobahn API.

The risk DAG collects roadworks, warnings, and closures every two hours.

The support DAG collects lorry parking, charging stations, and webcam metadata once daily.

Each run creates a timestamped snapshot, preserves the full API record in PostgreSQL, and logs the result of every road and endpoint request.

This design creates a traceable raw foundation for the dbt transformation models and the final Streamlit application.