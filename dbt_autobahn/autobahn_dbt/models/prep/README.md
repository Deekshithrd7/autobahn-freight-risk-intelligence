# Preparation Layer

## 1. Purpose of the Preparation Layer

The preparation layer is the layer where the Autobahn API data becomes useful for analysis.

The staging layer mainly standardises raw fields.
The preparation layer goes one step further.

It interprets the data.

This layer converts endpoint-specific Autobahn records into clean analytical tables that can later be used by marts, dashboards, maps, scores, and route logic.

The preparation layer answers questions such as:

- What type of roadwork is this?
- Is the roadwork blocked, narrow, long, or speed restricted?
- What kind of closure is this?
- Does the closure affect the mainline, an entry, an exit, or a road connection?
- What kind of warning is this?
- Is the warning related to congestion, accident, road damage, or heavy-goods restriction?
- How many lorry parking spaces are available?
- Which parking facilities are visible?
- How strong is the charging infrastructure?
- Does a disruption have an operational schedule window?
- Is a schedule window active, upcoming, recurring, at night, or crossing midnight?

The preparation layer is therefore the bridge between:

```text
Cleaned source records
    ↓
Business-ready analytical marts
```

It is not the final dashboard layer.
It is the layer that prepares reliable, reusable, and explainable building blocks for the mart layer.

---

## 2. Why the Preparation Layer Exists

The Autobahn API contains useful data, but the records are not directly ready for freight-planning analysis.

The raw and staging layers may still contain:

- Nested fields
- German event descriptions
- Mixed timing formats
- Long-running project dates
- Different structures per endpoint
- Geometry arrays
- Object-level records without business categories
- Schedule information that needs interpretation
- Parking and charging fields that need standardisation

The preparation layer solves this by creating focused models for each business object type.

Instead of pushing all logic into the final dashboard, the project prepares the data in dbt first.

This makes the final marts and Streamlit application:

- Cleaner
- Faster
- Easier to explain
- Easier to debug
- Easier to validate
- Easier to reuse

---

## 3. Preparation Layer Position in the Pipeline

The preparation layer sits after staging and before marts.

```text
Autobahn API
    ↓
Airflow snapshot collection
    ↓
PostgreSQL raw tables
    ↓
Staging models
    ↓
Preparation models
    ↓
Mart models
    ↓
Streamlit application
```

The preparation layer is where endpoint-specific interpretation happens.

The mart layer then combines these prepared tables into business-ready outputs such as event surfaces, corridor intelligence, disruption windows, dashboard overview, and map layers.

---

## 4. Preparation Layer Design Principle

The preparation models follow four main principles.

### 4.1 Keep one model focused on one object type

Each preparation model focuses on one main business object.

For example:

- `prep_roadworks` prepares roadwork records.
- `prep_closures` prepares closure records.
- `prep_warnings` prepares warning records.
- `prep_parking_lorry` prepares lorry parking records.
- `prep_charging_stations` prepares charging station records.

This makes every model easier to understand.

---

### 4.2 Separate parent events from operational windows

Roadworks and closures can contain long project dates and detailed operational schedules.

A parent event tells us:

```text
What is the disruption?
```

A schedule window tells us:

```text
When does the disruption matter for planning?
```

For this reason, the project keeps separate models for:

- Roadwork parent events
- Roadwork schedule windows
- Closure parent events
- Closure schedule windows

This separation is important because a roadwork may last for years, but only create operational pressure during selected dates, nights, or recurring windows.

---

### 4.3 Prepare reusable business flags

The preparation layer creates useful Boolean and category fields.

Examples:

- `is_blocked`
- `is_future`
- `is_night_window`
- `crosses_midnight`
- `is_recurring_window`
- `has_schedule_window`
- `closure_group`
- `warning_category`
- `roadwork_type`

These fields make later mart logic easier.

Instead of repeating complex parsing logic in every mart, the marts can use prepared fields.

---

### 4.4 Preserve traceability

The preparation layer should not hide the source.

Prepared records should still keep important trace fields such as:

- Source object ID
- Road ID
- Endpoint
- Snapshot timestamp
- Start and end timestamps
- Source text or description where useful
- Geometry or coordinate fields

This makes it possible to trace final scores and dashboard values back to their source records.

---

## 5. Preparation Models Overview

The preparation layer contains the following main models.

| Model | Main purpose |
|---|---|
| `prep_roadworks` | Prepares roadwork parent events and extracts freight-relevant restrictions |
| `prep_roadwork_schedule_windows` | Creates operational timing windows for roadworks |
| `prep_closures` | Prepares closure parent events and classifies closure scope |
| `prep_closure_schedule_windows` | Creates operational timing windows for closures |
| `prep_warnings` | Prepares warning events and classifies warning categories |
| `prep_parking_lorry` | Prepares lorry parking support assets and capacity/facility fields |
| `prep_charging_stations` | Prepares electric charging support assets and power/connector fields |

These models are later consumed by the mart layer.

---

## 6. Model Dependency Overview

A simplified dependency view is:

```text
stg_roadworks
    ↓
prep_roadworks
    ↓
prep_roadwork_schedule_windows

stg_closures
    ↓
prep_closures
    ↓
prep_closure_schedule_windows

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

Then the marts use the preparation models:

```text
prep_roadworks
prep_warnings
prep_closures
prep_parking_lorry
prep_charging_stations
    ↓
mart_event_surface_latest
mart_map_layers_latest

prep_roadwork_schedule_windows
prep_closure_schedule_windows
    ↓
mart_disruption_windows_upcoming
mart_corridor_intelligence_latest

all prepared objects
    ↓
mart_dashboard_overview_latest
```

---

# 7. `prep_roadworks`

## 7.1 Purpose

`prep_roadworks` prepares roadwork parent events.

This model takes staged roadwork records and turns them into clean analytical roadwork objects.

Roadworks are important because they are usually the largest risk-event group in the project.

A roadwork may not always close the road completely, but it can still affect freight movement through:

- Lane restrictions
- Reduced width
- Reduced speed
- Long affected road sections
- Blocked sections
- Future planned work
- Recurring or scheduled activity

The goal of this model is to make roadwork data easier to score, filter, map, and explain.

---

## 7.2 Grain

The grain of `prep_roadworks` is:

```text
One row per prepared roadwork object per relevant snapshot/object version.
```

In the final latest mart, this is later reduced to the latest usable roadwork surface.

---

## 7.3 Main inputs

The model is based on:

```text
stg_roadworks
```

The staging model provides cleaned source fields extracted from raw Autobahn roadwork records.

---

## 7.4 Main fields prepared

Typical prepared fields include:

| Field | Meaning |
|---|---|
| `roadwork_id` / `object_id` | Unique roadwork identifier from the source or derived logic |
| `road_id` | Autobahn road, such as A1, A3, A7 |
| `title` / `description` | Roadwork title or description |
| `start_ts` | Roadwork start timestamp or date |
| `end_ts` | Roadwork end timestamp or date |
| `is_blocked` | Indicates whether the roadwork contains a blockage signal |
| `is_future` | Indicates whether the roadwork is planned for the future |
| `length_km` | Affected length in kilometres where available |
| `max_speed_kmh` | Speed restriction where available |
| `max_width_m_clean` | Cleaned width restriction in metres where available |
| `has_schedule_window` | Indicates whether operational schedule information exists |
| `roadwork_type` | Prepared roadwork classification |
| `event_time_pattern` | Time pattern or schedule pattern where available |
| `geometry_coordinates` | Geometry used for map/path display |
| `snapshot_ts` | Snapshot timestamp from source collection |

The exact field names may vary slightly depending on the final SQL implementation, but these are the main concepts prepared by the model.

---

## 7.5 Business logic

The model prepares roadworks for freight interpretation.

Important logic includes:

### Blockage detection

A roadwork with a blockage signal is more important for freight planning than a normal construction notice.

```text
Blocked roadwork = stronger operational pressure
```

### Width restriction detection

Narrow road sections are relevant for trucks and heavy goods vehicles.

A width below a defined threshold, such as 3.75 metres, becomes an important freight signal.

```text
Narrow roadwork = possible freight suitability concern
```

### Speed restriction detection

Low speed limits increase schedule pressure.

A speed restriction such as 60 km/h or lower is treated as a meaningful planning signal.

```text
Low-speed roadwork = travel time and reliability concern
```

### Length interpretation

Longer affected sections can create more exposure.

A roadwork affecting several kilometres is more relevant than a very short isolated work zone.

```text
Long roadwork = longer disruption exposure
```

### Future status

Future roadworks are not always immediate problems, but they are useful for advance planning.

```text
Future roadwork = planning awareness
```

---

## 7.6 Why this model is important

`prep_roadworks` is important because roadworks can be misleading if they are only counted.

A road with many minor roadworks may not be as serious as a road with fewer but more restrictive work zones.

This model makes roadworks more meaningful by preparing restriction and classification fields before scoring happens in the mart layer.

---

## 7.7 Downstream usage

`prep_roadworks` is used by:

| Downstream model | Usage |
|---|---|
| `prep_roadwork_schedule_windows` | Creates roadwork operational timing windows |
| `mart_event_surface_latest` | Adds roadworks to latest risk-event surface |
| `mart_map_layers_latest` | Prepares roadwork paths and map display |
| `mart_corridor_intelligence_latest` | Aggregates roadwork pressure by road |
| `mart_dashboard_overview_latest` | Counts roadworks for high-level KPIs |

---

# 8. `prep_roadwork_schedule_windows`

## 8.1 Purpose

`prep_roadwork_schedule_windows` prepares operational timing windows for roadworks.

A roadwork parent event may describe a long project lifecycle, but dispatch planning needs to know when the disruption actually matters.

This model converts roadwork schedule information into planning windows.

It helps answer:

- Is the roadwork active now?
- Is it coming in the next 24 hours?
- Is it coming in the next 7 or 14 days?
- Does it happen at night?
- Does it cross midnight?
- Is it recurring?
- Is it a long-term project phase or short operational window?

---

## 8.2 Grain

The grain of `prep_roadwork_schedule_windows` is:

```text
One row per roadwork schedule window.
```

A single roadwork parent event can produce multiple schedule windows.

---

## 8.3 Main inputs

The model is based on:

```text
prep_roadworks
```

It uses prepared roadwork parent-event data and extracts or expands schedule-related logic.

---

## 8.4 Main fields prepared

Typical fields include:

| Field | Meaning |
|---|---|
| `roadwork_id` / `object_id` | Parent roadwork identifier |
| `road_id` | Autobahn road |
| `window_start_ts` | Start timestamp of the operational window |
| `window_end_ts` | End timestamp of the operational window |
| `window_start_date` | Start date of the window |
| `window_end_date` | End date of the window |
| `window_start_time` | Start time where available |
| `window_end_time` | End time where available |
| `is_night_window` | Indicates whether the window occurs at night |
| `crosses_midnight` | Indicates whether the window crosses from one day into the next |
| `is_recurring_window` | Indicates whether the window repeats |
| `is_continuous_window` | Indicates whether the disruption is continuous |
| `window_duration_days` | Duration of the window |
| `window_duration_class` | Short, multi-day, long planned, or long-term phase |
| `event_time_pattern` | Schedule pattern description |
| `snapshot_ts` | Snapshot timestamp |

---

## 8.5 Business logic

The model separates timing complexity from the parent roadwork object.

### Planning window creation

The model identifies the usable operational time period of a roadwork.

This is important because a project may have a wide start and end date, but the actual work may only occur during certain times.

### Night-window flag

Night windows are important because freight often moves during off-peak or overnight hours.

```text
Night window = relevant for overnight freight planning
```

### Cross-midnight flag

A window such as `22:00 to 05:00` crosses into the next day.

This needs special handling because simple date filtering can misread it.

```text
Cross-midnight window = timing complexity
```

### Recurring-window flag

Some windows repeat across weekdays or date ranges.

Recurring windows may create repeated pressure even when each individual window is short.

```text
Recurring window = repeated operational exposure
```

### Duration class

The model separates short operational windows from long-term project phases.

This prevents a long parent project from being misunderstood as a single immediate daily disruption.

---

## 8.6 Why this model is important

`prep_roadwork_schedule_windows` is one of the most important models for freight planning.

It changes the question from:

```text
Where is the roadwork?
```

to:

```text
When does this roadwork affect planning?
```

Without this model, the app would treat long roadworks too generally and would not be able to explain upcoming, night, recurring, or cross-midnight disruption pressure.

---

## 8.7 Downstream usage

`prep_roadwork_schedule_windows` is used by:

| Downstream model | Usage |
|---|---|
| `mart_disruption_windows_upcoming` | Creates final roadwork and closure window intelligence |
| `mart_corridor_intelligence_latest` | Aggregates schedule pressure by road |
| `mart_dashboard_overview_latest` | Counts upcoming, night, and cross-midnight windows |
| Streamlit Route Command Centre | Supports time-based route risk analysis |

---

# 9. `prep_closures`

## 9.1 Purpose

`prep_closures` prepares closure parent events.

Closures are extremely important for freight planning because they can directly affect whether a route, entry, exit, or connection can be used.

The model classifies closure records into operational groups.

This helps the project distinguish between:

- A full mainline closure
- A closure in both directions
- An entry or exit closure
- An access road closure
- A connection closure
- A less critical closure

This distinction is important because all closures should not be treated equally.

---

## 9.2 Grain

The grain of `prep_closures` is:

```text
One row per prepared closure object per relevant snapshot/object version.
```

The final latest mart later selects the latest usable closure surface for dashboard use.

---

## 9.3 Main inputs

The model is based on:

```text
stg_closures
```

The staging model provides standardised closure fields extracted from raw API records.

---

## 9.4 Main fields prepared

Typical fields include:

| Field | Meaning |
|---|---|
| `closure_id` / `object_id` | Unique closure identifier |
| `road_id` | Autobahn road |
| `title` / `description` | Closure title or text |
| `start_ts` | Closure start timestamp |
| `end_ts` | Closure end timestamp |
| `direction` | Direction affected where available |
| `closure_group` | Operational closure group |
| `closure_scope` | Scope such as mainline, ramp, access, or connection |
| `is_mainline_closure` | Indicates closure on main Autobahn movement |
| `is_mainline_full_closure` | Indicates full closure of mainline movement |
| `is_both_directions_full_closure` | Indicates both directions are fully closed |
| `is_entry_exit_or_access_closure` | Indicates ramp/access-related closure |
| `is_connection_closure` | Indicates road connection closure |
| `severity_bucket` | Prepared severity classification |
| `geometry_coordinates` | Geometry used for map/path display |
| `snapshot_ts` | Snapshot timestamp |

---

## 9.5 Business logic

The main business logic is closure classification.

### Mainline closures

A mainline closure affects the core Autobahn movement.

```text
Mainline closure = stronger route movement concern
```

### Full closures

A full closure has stronger operational impact than a partial or access-related closure.

```text
Full closure = high route review priority
```

### Both-direction closures

A closure affecting both directions is treated as one of the strongest closure conditions.

```text
Both-direction full closure = critical planning signal
```

### Entry and exit closures

Entry and exit closures may not block the entire Autobahn, but they can affect access to customers, depots, or transfer points.

```text
Entry/exit closure = access planning concern
```

### Connection closures

Connection closures affect movement between roads or motorway branches.

```text
Connection closure = route transition concern
```

---

## 9.6 Why this model is important

`prep_closures` is important because closure type matters more than closure count.

A road with a few mainline closures may be more important than a road with many minor access closures.

The model creates clear closure groups so that the mart layer can score, rank, and explain closure pressure properly.

---

## 9.7 Downstream usage

`prep_closures` is used by:

| Downstream model | Usage |
|---|---|
| `prep_closure_schedule_windows` | Creates closure operational timing windows |
| `mart_event_surface_latest` | Adds closures to latest risk-event surface |
| `mart_map_layers_latest` | Displays closure paths and points |
| `mart_corridor_intelligence_latest` | Aggregates closure pressure by road |
| `mart_dashboard_overview_latest` | Counts closure KPIs |

---

# 10. `prep_closure_schedule_windows`

## 10.1 Purpose

`prep_closure_schedule_windows` prepares operational timing windows for closures.

Closures can be planned, temporary, recurring, night-based, or long-running.

The closure parent record tells us what is closed.

The schedule window tells us when the closure matters.

This model makes closure timing usable for planning.

---

## 10.2 Grain

The grain of `prep_closure_schedule_windows` is:

```text
One row per closure schedule window.
```

A single closure can produce one or more operational windows.

---

## 10.3 Main inputs

The model is based on:

```text
prep_closures
```

It uses prepared closure parent data and creates schedule-window records.

---

## 10.4 Main fields prepared

Typical fields include:

| Field | Meaning |
|---|---|
| `closure_id` / `object_id` | Parent closure identifier |
| `road_id` | Autobahn road |
| `closure_group` | Prepared closure group from parent closure |
| `window_start_ts` | Start timestamp of closure window |
| `window_end_ts` | End timestamp of closure window |
| `window_start_date` | Window start date |
| `window_end_date` | Window end date |
| `window_start_time` | Window start time |
| `window_end_time` | Window end time |
| `is_night_window` | Whether the closure occurs at night |
| `crosses_midnight` | Whether the closure crosses into the next day |
| `is_recurring_window` | Whether the closure repeats |
| `is_continuous_window` | Whether the closure is continuous |
| `window_duration_days` | Duration of the window |
| `window_duration_class` | Duration category |
| `snapshot_ts` | Snapshot timestamp |

---

## 10.5 Business logic

The model prepares closure timing for disruption-window analysis.

### Urgency and timing

Closure windows are later grouped into planning horizons such as:

- Active or in window
- Starts today
- Next 24 hours
- Next 72 hours
- Next 7 days
- Next 14 days
- Next 30 days
- Future beyond 30 days

The preparation model creates the timing structure needed for those later calculations.

### Night and cross-midnight interpretation

Night closure windows are important because freight often moves overnight.

Cross-midnight closures require careful date logic because they start on one date and end on another.

### Long-term versus operational closure windows

Some closures may represent longer planned phases.

This model helps separate shorter operational windows from long-term project windows.

---

## 10.6 Why this model is important

`prep_closure_schedule_windows` is important because a closure becomes much more useful when the user knows when it applies.

A closure tomorrow night matters differently from a closure planned months in the future.

This model makes closures time-aware and ready for disruption-window scoring.

---

## 10.7 Downstream usage

`prep_closure_schedule_windows` is used by:

| Downstream model | Usage |
|---|---|
| `mart_disruption_windows_upcoming` | Creates final closure window pressure records |
| `mart_corridor_intelligence_latest` | Aggregates closure schedule pressure by road |
| `mart_dashboard_overview_latest` | Counts upcoming closure windows |
| Streamlit Route Command Centre | Evaluates closure windows against route and planning time |

---

# 11. `prep_warnings`

## 11.1 Purpose

`prep_warnings` prepares warning records.

Warnings are different from roadworks and closures because they are often more dynamic and may represent current or short-term traffic conditions.

Warnings can include:

- Congestion
- Accidents
- Full-closure warnings
- Lane restrictions
- Road damage
- Broken-down vehicles
- Tunnel issues
- Traffic-management situations
- Heavy-goods restrictions

The model classifies warning text and source attributes into consistent categories for analysis.

---

## 11.2 Grain

The grain of `prep_warnings` is:

```text
One row per prepared warning object per relevant snapshot/object version.
```

Warnings are later included in the latest event surface.

---

## 11.3 Main inputs

The model is based on:

```text
stg_warnings
```

The staging model provides standardised warning fields extracted from raw API records.

---

## 11.4 Main fields prepared

Typical fields include:

| Field | Meaning |
|---|---|
| `warning_id` / `object_id` | Unique warning identifier |
| `road_id` | Autobahn road |
| `title` / `description` | Warning text or title |
| `start_ts` | Warning start timestamp |
| `end_ts` | Warning end timestamp where available |
| `warning_category` | Prepared warning category |
| `severity_bucket` | Warning severity classification |
| `delay_minutes` | Delay value where available |
| `is_accident` | Accident flag |
| `is_congestion` | Congestion flag |
| `is_full_closure_warning` | Full-closure warning flag |
| `is_heavy_goods_restriction` | Heavy-goods restriction flag |
| `is_road_damage` | Road damage flag |
| `is_lane_closure` | Lane closure flag |
| `geometry_coordinates` | Geometry or location fields |
| `snapshot_ts` | Snapshot timestamp |

---

## 11.5 Warning categories

The model can classify warnings into categories such as:

| Category | Meaning |
|---|---|
| `full_closure` | Warning indicates a full closure |
| `accident` | Warning is related to an accident |
| `heavy_goods_restriction` | Warning is relevant to heavy-goods vehicles |
| `road_damage` | Warning indicates road damage |
| `tunnel_issue` | Warning is related to tunnel conditions |
| `emergency_phone_issue` | Warning relates to emergency phone infrastructure |
| `broken_down_vehicle` | Warning indicates a broken-down vehicle |
| `lane_closure` | Warning indicates lane closure |
| `congestion_standstill` | Severe congestion or standstill |
| `congestion_slow` | Slow-moving congestion |
| `congestion_heavy` | Heavy congestion |
| `traffic_management` | Traffic-management related warning |
| `combined_traffic_info` | Multiple traffic information signals |
| `other_warning` | Warning does not match a stronger category |

---

## 11.6 Business logic

Warnings are prepared mainly for latest-snapshot awareness.

Unlike roadworks and closures, warnings often do not have reliable long operational schedules.

The model therefore focuses on classification and severity rather than creating separate schedule-window models.

Important warning signals include:

### Heavy-goods restrictions

Warnings that directly mention heavy-goods restrictions are highly relevant for freight.

```text
Heavy-goods warning = strong freight relevance
```

### Accidents

Accidents can create immediate operational disruption and uncertainty.

```text
Accident warning = current risk signal
```

### Congestion

Congestion affects travel time and reliability.

```text
Congestion warning = schedule reliability concern
```

### Road damage and lane closures

These warnings may not fully close the road, but they can affect speed, safety, and route reliability.

```text
Road damage or lane closure = operational caution
```

---

## 11.7 Why this model is important

`prep_warnings` is important because warnings need different treatment from planned events.

A warning is often more current and less predictable.

This model makes warnings usable in the latest event surface without overclaiming long-term schedule certainty.

---

## 11.8 Downstream usage

`prep_warnings` is used by:

| Downstream model | Usage |
|---|---|
| `mart_event_surface_latest` | Adds warnings to latest risk-event surface |
| `mart_map_layers_latest` | Displays warning points or paths |
| `mart_corridor_intelligence_latest` | Aggregates warning pressure by road |
| `mart_dashboard_overview_latest` | Counts warnings for overview KPIs |

---

# 12. `prep_parking_lorry`

## 12.1 Purpose

`prep_parking_lorry` prepares lorry parking support infrastructure.

Freight planning is not only about disruptions.

Planners also need to know whether support infrastructure is available along roads and routes.

Lorry parking is important for:

- Driver rest planning
- Overnight stopping
- Legal rest breaks
- Operational flexibility
- Route suitability
- Driver comfort and safety

This model prepares lorry parking records for support scoring and map display.

---

## 12.2 Grain

The grain of `prep_parking_lorry` is:

```text
One row per prepared lorry parking location.
```

Depending on snapshot logic, the same parking location may appear across multiple raw snapshots, but final marts use latest or deduplicated support surfaces.

---

## 12.3 Main inputs

The model is based on:

```text
stg_parking_lorry
```

The staging model provides standardised parking records extracted from the Autobahn API.

---

## 12.4 Main fields prepared

Typical fields include:

| Field | Meaning |
|---|---|
| `parking_id` / `object_id` | Unique parking location identifier |
| `road_id` | Autobahn road |
| `name` | Parking location name |
| `latitude` | Latitude |
| `longitude` | Longitude |
| `lorry_spaces` | Number of lorry parking spaces |
| `has_toilet` | Toilet facility flag |
| `has_shower` | Shower facility flag |
| `has_fuel_station` | Fuel station flag |
| `has_restaurant` | Restaurant flag |
| `has_docstop` | DocStop facility flag |
| `facility_summary` | Readable summary of facilities |
| `support_asset_type` | Support type classification |
| `snapshot_ts` | Snapshot timestamp |

---

## 12.5 Business logic

The model prepares parking records by extracting capacity and facility signals.

### Capacity

The most important parking field is the number of lorry spaces.

More lorry spaces usually means stronger support value.

```text
More lorry spaces = stronger parking support signal
```

### Facilities

Facilities make a parking location more useful for freight operations.

Important facilities include:

- Toilet
- Shower
- Fuel station
- Restaurant
- DocStop

These features later contribute to support scoring in the mart layer.

### Coordinates

Parking locations are usually shown as point assets on the map.

Clean latitude and longitude are therefore important for route and map analysis.

---

## 12.6 Why this model is important

`prep_parking_lorry` is important because risk alone is not enough.

A route with disruption but strong support may still be more manageable than a route with weaker support.

This model makes lorry parking usable as a freight support layer.

---

## 12.7 Downstream usage

`prep_parking_lorry` is used by:

| Downstream model | Usage |
|---|---|
| `mart_event_surface_latest` | Adds lorry parking as support assets |
| `mart_map_layers_latest` | Displays parking locations on maps |
| `mart_corridor_intelligence_latest` | Aggregates parking support by road |
| `mart_dashboard_overview_latest` | Counts parking locations and spaces |
| Streamlit Route Command Centre | Shows parking support near selected routes |

---

# 13. `prep_charging_stations`

## 13.1 Purpose

`prep_charging_stations` prepares electric charging support infrastructure.

Charging stations are important because freight transport is gradually moving toward more electric and low-emission vehicle use cases.

The project includes charging stations as support infrastructure to understand corridor and route readiness.

This model prepares charging data for support scoring and map display.

---

## 13.2 Grain

The grain of `prep_charging_stations` is:

```text
One row per prepared charging station location.
```

Depending on snapshot logic, the same station may appear across repeated support snapshots, but final marts use latest or deduplicated support surfaces.

---

## 13.3 Main inputs

The model is based on:

```text
stg_charging_stations
```

The staging model provides standardised charging station records from the Autobahn API.

---

## 13.4 Main fields prepared

Typical fields include:

| Field | Meaning |
|---|---|
| `charging_station_id` / `object_id` | Unique charging station identifier |
| `road_id` | Autobahn road |
| `name` | Charging station name |
| `latitude` | Latitude |
| `longitude` | Longitude |
| `charging_point_count` | Number of charging points |
| `max_power_kw` | Maximum charging power in kW |
| `has_dc_connector` | Indicates DC charging support |
| `has_ad_hoc_charging` | Indicates ad-hoc charging availability |
| `is_barrier_free` | Barrier-free access flag |
| `connector_summary` | Readable connector information |
| `support_asset_type` | Support type classification |
| `snapshot_ts` | Snapshot timestamp |

---

## 13.5 Business logic

The model prepares charging stations using technical support signals.

### Charging power

Maximum power is one of the most important charging fields.

Higher power means stronger charging support.

```text
Higher kW = stronger charging readiness signal
```

### Number of charging points

More charging points improve support strength.

```text
More charging points = higher support capacity
```

### DC connector

DC charging is especially important for faster charging use cases.

```text
DC connector = stronger charging support
```

### Ad-hoc charging

Ad-hoc charging improves usability because it suggests charging may be possible without a long pre-registration process.

```text
Ad-hoc charging = easier access signal
```

### Barrier-free access

Barrier-free access is treated as a positive support feature.

---

## 13.6 Why this model is important

`prep_charging_stations` helps the project move beyond traditional disruption analysis.

It supports corridor and route evaluation by showing where electric charging support exists.

This is useful for future-facing freight planning and for understanding infrastructure readiness.

---

## 13.7 Downstream usage

`prep_charging_stations` is used by:

| Downstream model | Usage |
|---|---|
| `mart_event_surface_latest` | Adds charging stations as support assets |
| `mart_map_layers_latest` | Displays charging station points |
| `mart_corridor_intelligence_latest` | Aggregates charging readiness by road |
| `mart_dashboard_overview_latest` | Counts charging locations and charging points |
| Streamlit Route Command Centre | Shows charging support near selected routes |

---

# 14. Parent Event Models vs Schedule Window Models

The preparation layer intentionally separates parent event models from schedule window models.

## 14.1 Parent event models

Parent event models include:

- `prep_roadworks`
- `prep_closures`
- `prep_warnings`

These models describe the event itself.

They answer:

```text
What is this object?
Where is it?
What type is it?
How serious does it look?
What road does it affect?
```

## 14.2 Schedule window models

Schedule window models include:

- `prep_roadwork_schedule_windows`
- `prep_closure_schedule_windows`

These models describe the timing of planned disruptions.

They answer:

```text
When does the disruption matter?
Is it active soon?
Is it at night?
Does it cross midnight?
Is it recurring?
Is it long-term or short operational work?
```

## 14.3 Why warnings do not have a separate schedule-window model

Warnings often behave differently from planned roadworks and closures.

They may have:

- Start times but missing end times
- Dynamic traffic conditions
- Short-lived events
- Less reliable schedule structure

Because of this, warnings are handled mainly as latest-snapshot risk objects instead of full schedule-window objects.

---

# 15. Risk Objects vs Support Assets

The preparation layer prepares two different types of objects.

## 15.1 Risk objects

Risk objects are events that may create freight-planning pressure.

They include:

- Roadworks
- Closures
- Warnings

Risk objects later receive risk-oriented metrics such as:

- Freight relevance score
- Decision pressure bucket
- Dispatcher action bucket
- Operational priority score

## 15.2 Support assets

Support assets are infrastructure objects that may help freight planning.

They include:

- Lorry parking
- Charging stations

Support assets later receive support-oriented metrics such as:

- Support value score
- Support shield bucket
- Strong support asset category
- Corridor support contribution

## 15.3 Why this separation matters

A closure and a parking location should not be scored in the same way.

A closure creates pressure.
A parking location provides support.

The preparation layer keeps this separation clear so that the mart layer can compare risk and support correctly.

---

# 16. Geometry Preparation

Geometry is important because the Streamlit application uses maps and route analysis.

The preparation layer preserves or prepares geometry fields for later map usage.

## 16.1 Path geometry

Path geometry is useful for objects that affect road sections.

Examples:

- Roadworks
- Closures
- Some warnings

Path geometry allows the app to show a disruption as a road segment instead of only a point marker.

## 16.2 Point geometry

Point geometry is useful for objects that represent a location.

Examples:

- Lorry parking
- Charging stations
- Some warnings

Point geometry allows the app to show support assets and event markers on the map.

## 16.3 Why geometry is prepared before marts

Preparing geometry before the mart layer avoids repeating complex parsing logic later.

It also helps the map mart focus on display logic instead of raw coordinate extraction.

---

# 17. Timing Preparation

Timing is one of the most important parts of the project.

The preparation layer handles fields such as:

- Start timestamp
- End timestamp
- Start date
- End date
- Start time
- End time
- Window duration
- Night flag
- Cross-midnight flag
- Recurring flag
- Continuous-window flag

This timing preparation is required because freight planning is not only about where a disruption exists.

It is also about when the disruption affects operations.

---

# 18. Data Quality Checks for Prep Models

The preparation layer should be checked before building marts.

Useful checks include:

## 18.1 Row counts

```sql
select count(*) from prep_roadworks;
select count(*) from prep_roadwork_schedule_windows;
select count(*) from prep_closures;
select count(*) from prep_closure_schedule_windows;
select count(*) from prep_warnings;
select count(*) from prep_parking_lorry;
select count(*) from prep_charging_stations;
```

## 18.2 Road ID completeness

```sql
select
    count(*) as total_rows,
    count(*) filter (where road_id is null or road_id = '') as missing_road_id
from prep_roadworks;
```

Run similar checks for the other prep models.

## 18.3 Negative values

```sql
select
    count(*) filter (where length_km < 0) as negative_lengths,
    count(*) filter (where max_speed_kmh < 0) as negative_speeds,
    count(*) filter (where max_width_m_clean < 0) as negative_widths
from prep_roadworks;
```

## 18.4 Invalid support values

```sql
select
    count(*) filter (where lorry_spaces < 0) as negative_lorry_spaces
from prep_parking_lorry;
```

```sql
select
    count(*) filter (where charging_point_count < 0) as negative_charging_points,
    count(*) filter (where max_power_kw < 0) as negative_power
from prep_charging_stations;
```

## 18.5 Schedule-window quality

```sql
select
    count(*) as total_windows,
    count(*) filter (where window_start_ts is null) as missing_start,
    count(*) filter (where window_end_ts is null) as missing_end
from prep_roadwork_schedule_windows;
```

Run a similar check for closure windows.

---

# 19. Common Issues in the Prep Layer

## 19.1 Missing timing information

Some records may not have clean start or end times.

This is common in traffic and infrastructure data.

The preparation layer should preserve the record where useful but mark timing limitations clearly.

## 19.2 Long-running project dates

Some roadworks may have very old start dates or far-future end dates.

This does not mean the project collected data across all those years.

It means the current API snapshot contains a long-running record.

Schedule-window logic is used to make this easier to interpret.

## 19.3 Missing geometry

Some records may not contain usable geometry.

These records can still be useful in tables or counts, but they may not appear on the map.

## 19.4 Ambiguous descriptions

Some roadwork, warning, or closure descriptions may be difficult to classify perfectly.

The project uses transparent classification rules, but some objects may still fall into general categories.

## 19.5 Repeated records across snapshots

The same source object may appear in multiple snapshots.

This is expected in a snapshot-based pipeline.

The final latest marts handle latest-surface logic.

---

# 20. How the Prep Layer Supports the Streamlit App

The Streamlit app depends heavily on prepared fields.

Without the preparation layer, the app would need to parse raw fields live.

That would make the app:

- Slower
- Harder to debug
- Harder to explain
- Harder to validate
- Harder to maintain

The preparation layer allows the app to show clear concepts such as:

- Roadwork restrictions
- Closure groups
- Warning categories
- Lorry parking support
- Charging readiness
- Night windows
- Cross-midnight windows
- Recurring windows
- Route red flags
- Map paths and points

---

# 21. How the Prep Layer Supports Scoring

The business logic and indexes are calculated mainly in the mart layer.

However, the mart scores depend on prepared fields.

Examples:

| Prepared field | Later use |
|---|---|
| `is_blocked` | Roadwork freight relevance scoring |
| `max_width_m_clean` | Width restriction scoring |
| `max_speed_kmh` | Speed restriction scoring |
| `length_km` | Roadwork exposure scoring |
| `closure_group` | Closure freight relevance scoring |
| `warning_category` | Warning freight relevance scoring |
| `is_heavy_goods_restriction` | High warning score |
| `lorry_spaces` | Parking support score |
| `max_power_kw` | Charging support score |
| `is_night_window` | Window pressure score |
| `crosses_midnight` | Window pressure score |
| `is_recurring_window` | Window pressure score |

The preparation layer therefore supplies the evidence used by the scoring layer.

---

# 22. How to Explain the Prep Layer in an Interview

A simple explanation:

```text
The prep layer is where I converted cleaned API records into business-ready analytical objects. For example, I did not just keep roadworks as raw records. I extracted whether they were blocked, narrow, speed restricted, long, future, or scheduled. I did the same for closures, warnings, parking, charging, and schedule windows. This made the final mart layer much cleaner because the scoring logic could use prepared fields instead of parsing raw JSON directly.
```

A shorter version:

```text
The staging layer cleaned the source structure, and the prep layer interpreted it. It created the fields needed for freight-risk scoring, timing analysis, support evaluation, and map display.
```

---

# 23. Summary

The preparation layer is the interpretation layer of the project.

It converts staged Autobahn API data into clean, useful, and reusable analytical objects.

The main preparation models are:

- `prep_roadworks`
- `prep_roadwork_schedule_windows`
- `prep_closures`
- `prep_closure_schedule_windows`
- `prep_warnings`
- `prep_parking_lorry`
- `prep_charging_stations`

Together, these models prepare:

- Risk events
- Support assets
- Timing windows
- Classification fields
- Restriction indicators
- Capacity indicators
- Facility indicators
- Geometry fields
- Business-ready flags

The mart layer then uses these prepared objects to calculate scores, buckets, route red flags, corridor intelligence, dashboard KPIs, and map-ready views.

The key idea is:

```text
The preparation layer turns cleaned API records into freight-planning building blocks.
```
