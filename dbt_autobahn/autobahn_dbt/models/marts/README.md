# Mart Layer

## 1. Purpose of the Mart Layer

The mart layer is the final business-ready data layer of the Autobahn Freight Risk Intelligence project.

The raw layer stores the original API responses.
The staging layer standardises fields.
The preparation layer interprets roadworks, closures, warnings, parking, charging, and schedule windows.

The mart layer brings all of that prepared data together into final analytical tables that can be used directly by the Streamlit application.

The mart layer answers questions such as:

- Which latest events and support assets should be shown in the app?
- Which objects are risk events and which objects are support assets?
- Which events are most relevant for freight planning?
- Which disruption windows are coming soon?
- Which roads have the highest risk pressure?
- Which roads have strong or weak support infrastructure?
- Which corridors need dispatcher review?
- Which records are ready for map display?
- Which values should power the network overview page?

The mart layer is therefore the main decision-support layer of the project.

---

## 2. Mart Layer Position in the Pipeline

The mart layer sits after staging and preparation models.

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

The mart layer is the final dbt layer before the application.

The Streamlit app should not need to understand raw JSON, endpoint-specific structures, or complex parsing rules.

Those responsibilities are handled earlier in the pipeline.

The mart layer gives the app clean tables with:

- Final object types
- Final scores
- Final buckets
- Final geometry fields
- Final planning windows
- Final corridor metrics
- Final KPI values

---

## 3. Why the Mart Layer Exists

The preparation layer creates useful building blocks, but the Streamlit app needs final business views.

For example, the app needs one table that combines:

- Roadworks
- Closures
- Warnings
- Lorry parking
- Charging stations

The app also needs one table that combines:

- Roadwork schedule windows
- Closure schedule windows

The app also needs one road-level table that combines:

- Risk events
- Schedule pressure
- Support infrastructure
- Dispatcher action tiers

The mart layer creates these final views.

This keeps the application simple and avoids repeating heavy SQL logic inside Streamlit.

---

## 4. Main Mart Models

The main mart models are:

| Mart | Main purpose |
|---|---|
| `mart_event_surface_latest` | Creates the latest unified surface of risk events and support assets |
| `mart_disruption_windows_upcoming` | Creates final planning-window intelligence for roadworks and closures |
| `mart_corridor_intelligence_latest` | Aggregates risk, timing pressure, and support by Autobahn road |
| `mart_dashboard_overview_latest` | Creates high-level KPI values for the Network Overview page |
| `mart_map_layers_latest` | Prepares map-ready point and path objects for Streamlit |

Together, these marts power the final Streamlit Freight Risk Command Centre.

---

## 5. Mart Layer Design Principles

The mart layer follows five main design principles.

### 5.1 App-ready outputs

Each mart is designed to be used directly by the Streamlit app.

The app should not need to calculate major scoring logic live.

For example, the app should read:

```text
freight_relevance_score
support_value_score
freight_window_pressure_score
corridor_freight_risk_score
dispatcher_corridor_action
```

directly from the marts.

---

### 5.2 Transparent business logic

All scores and buckets are rule-based.

They are designed to be explainable.

A user should be able to trace a dashboard value back to:

```text
Source API record
    ↓
Staging extraction
    ↓
Preparation classification
    ↓
Mart score or bucket
    ↓
Streamlit display
```

The marts do not create hidden black-box predictions.

---

### 5.3 Separate risk and support

Risk events and support assets are kept conceptually separate.

Risk events include:

- Roadworks
- Closures
- Warnings

Support assets include:

- Lorry parking
- Charging stations

Risk events receive risk-oriented fields such as:

- `freight_relevance_score`
- `decision_score_bucket`
- `dispatcher_action_bucket`

Support assets receive support-oriented fields such as:

- `support_value_score`
- `decision_score_bucket`
- `dispatcher_action_bucket`

At corridor level, risk and support are compared through metrics such as:

- `corridor_freight_risk_score`
- `support_shield_score`
- `risk_support_gap_score`

---

### 5.4 Separate latest events from schedule windows

The project separates latest object visibility from planning-window logic.

`mart_event_surface_latest` answers:

```text
What are the latest visible risk and support objects?
```

`mart_disruption_windows_upcoming` answers:

```text
Which disruption windows matter for planning?
```

This is important because a roadwork parent event and its operational schedule windows are different analytical concepts.

---

### 5.5 Keep maps separate from business marts

`mart_map_layers_latest` prepares map-friendly fields.

This prevents the main business marts from becoming too focused on map rendering.

The map mart prepares:

- Point coordinates
- Path coordinates
- Geometry mode
- Tooltip text
- Layer type
- Display priority

This makes the Streamlit map easier to build and debug.

---

# 6. Mart Dependency Overview

A simplified dependency view is:

```text
prep_roadworks
prep_closures
prep_warnings
prep_parking_lorry
prep_charging_stations
    ↓
mart_event_surface_latest
    ↓
mart_map_layers_latest
```

```text
prep_roadwork_schedule_windows
prep_closure_schedule_windows
    ↓
mart_disruption_windows_upcoming
```

```text
mart_event_surface_latest
mart_disruption_windows_upcoming
    ↓
mart_corridor_intelligence_latest
    ↓
mart_dashboard_overview_latest
```

The exact SQL implementation may vary slightly, but conceptually these are the main relationships.

---

# 7. `mart_event_surface_latest`

## 7.1 Purpose

`mart_event_surface_latest` creates a unified latest object surface for the application.

It combines five prepared object types into one common table:

```text
roadwork
closure
warning
lorry_parking
charging_station
```

This mart allows the app to show risk events and support assets together while still keeping them properly classified.

The purpose of this mart is to answer:

```text
What are the latest relevant objects visible to the application?
```

---

## 7.2 Grain

The grain of `mart_event_surface_latest` is:

```text
One row per latest app-ready object.
```

Each row represents one risk event or one support asset in the latest processed surface.

---

## 7.3 Main inputs

This mart uses prepared tables such as:

```text
prep_roadworks
prep_closures
prep_warnings
prep_parking_lorry
prep_charging_stations
```

---

## 7.4 Object groups

The mart separates objects into two main groups.

| Object group | Object types |
|---|---|
| `risk_event` | `roadwork`, `closure`, `warning` |
| `support_asset` | `lorry_parking`, `charging_station` |

This separation is important because risk events and support assets are scored differently.

A closure creates planning pressure.

A lorry parking location provides support context.

---

## 7.5 Main fields

Important fields include:

| Field | Meaning |
|---|---|
| `object_id` | Unique object identifier |
| `object_type` | Type such as roadwork, closure, warning, lorry parking, or charging station |
| `object_group` | Risk event or support asset |
| `road_id` | Autobahn road, such as A1, A3, A7 |
| `display_name` | Readable object name or title |
| `description` | Object description where available |
| `severity_bucket` | Severity or importance category |
| `freight_relevance_score` | Risk score for roadworks, closures, and warnings |
| `support_value_score` | Support score for parking and charging assets |
| `decision_score_bucket` | Readable score bucket |
| `dispatcher_action_bucket` | App-friendly review/action category |
| `operational_priority_score` | Sorting priority used by the app |
| `latitude` | Point latitude where available |
| `longitude` | Point longitude where available |
| `geometry_coordinates` | Path geometry where available |
| `snapshot_ts` | Source snapshot timestamp |
| `tooltip_text` | Readable tooltip for dashboard or map |

The exact column names can differ slightly depending on implementation, but these are the main concepts this mart provides.

---

## 7.6 Freight relevance score

Risk events receive:

```text
freight_relevance_score
```

This score is used for:

- Roadworks
- Closures
- Warnings

It answers:

```text
How relevant is this object for freight-planning attention?
```

The score is rule-based and capped at 100.

It is not a probability.

---

## 7.7 Roadwork scoring logic

Roadworks are scored using freight-relevant restrictions.

Typical scoring logic:

| Roadwork condition | Score |
|---|---:|
| Blocked roadwork | 70 |
| Width below 3.75 metres | 65 |
| Speed limit at or below 60 km/h | 50 |
| Affected length of at least 5 km | 45 |
| Future roadwork without stronger restriction | 25 |
| Other roadwork | 30 |

The first matching condition is used.

This means a blocked roadwork receives the blocked score even if it also has another lower-priority condition.

---

## 7.8 Warning scoring logic

Warnings are scored using warning category, severity, and freight relevance.

Typical scoring logic:

| Warning condition | Score |
|---|---:|
| Heavy-goods restriction | 95 |
| Full-closure warning | 90 |
| Critical severity | 90 |
| High severity | 75 |
| Medium severity | 55 |
| Accident category | 70 |
| Congestion category | 60 |
| Delay of at least 30 minutes | 65 |
| Delay of at least 10 minutes | 50 |
| Road damage, traffic management, or lane closure | 45 |
| Other warning | 30 |

Heavy-goods restrictions are scored highly because they directly affect freight movement.

---

## 7.9 Closure scoring logic

Closures receive some of the highest risk scores because they can directly prevent road or access movement.

Typical scoring logic:

| Closure condition | Score |
|---|---:|
| Both-directions full closure | 100 |
| Mainline full closure | 95 |
| Critical closure severity | 90 |
| Mainline closure | 80 |
| Connection closure | 70 |
| Entry, exit, or access closure | 65 |
| High closure severity | 70 |
| Medium closure severity | 45 |
| Other closure | 35 |

Closure scope is important because a mainline closure has a different operational effect from an access ramp closure.

---

## 7.10 Support value score

Support assets receive:

```text
support_value_score
```

This score is used for:

- Lorry parking
- Charging stations

It answers:

```text
How strong is this visible support asset for freight planning?
```

The score is rule-based and capped at 100.

It does not guarantee live availability.

---

## 7.11 Lorry parking support scoring

Lorry parking support is based on parking capacity and facilities.

Typical base scores:

| Lorry parking capacity | Base score |
|---|---:|
| At least 50 spaces | 90 |
| At least 30 spaces | 75 |
| At least 15 spaces | 55 |
| More than 0 spaces | 35 |
| Zero or unknown spaces | 10 |

Additional facility points:

| Facility | Points |
|---|---:|
| Toilet | 5 |
| Shower | 8 |
| Fuel station | 8 |
| Restaurant | 6 |
| DocStop | 8 |

The final score is capped at 100.

---

## 7.12 Charging station support scoring

Charging support is based on charging power, number of charging points, and access features.

Typical base scores:

| Maximum charging power | Base score |
|---|---:|
| At least 300 kW | 85 |
| At least 150 kW | 70 |
| At least 50 kW | 50 |
| At least 22 kW | 30 |
| Below 22 kW or unknown | 10 |

Additional points:

| Feature | Points |
|---|---:|
| Each charging point | 3 |
| Charging-point contribution cap | 30 |
| DC connector | 8 |
| Ad-hoc charging | 5 |
| Barrier-free access | 3 |

The final score is capped at 100.

---

## 7.13 Decision score bucket

The mart converts numeric scores into readable buckets.

For risk events:

| Score | Bucket |
|---:|---|
| 90 or above | `critical_decision_pressure` |
| 70 to 89 | `high_decision_pressure` |
| 45 to 69 | `medium_decision_pressure` |
| Below 45 | `low_decision_pressure` |

For support assets:

| Score | Bucket |
|---:|---|
| 90 or above | `strong_support_shield` |
| 60 to 89 | `useful_support_shield` |
| Below 60 | `basic_support_shield` |

These labels are easier to understand than raw numbers alone.

---

## 7.14 Dispatcher action bucket

The mart converts score levels into operational labels.

For risk events:

| Score | Action bucket |
|---:|---|
| 90 or above | `immediate_attention` |
| 70 to 89 | `high_attention` |
| 45 to 69 | `monitor_closely` |
| Below 45 | `standard_monitoring` |

For support assets:

| Score | Support action |
|---:|---|
| 90 or above | `strong_support_asset` |
| 60 to 89 | `useful_support_asset` |
| Below 60 | `basic_support_asset` |

These action labels help sort and explain dashboard objects.

They are not automated dispatch instructions.

---

## 7.15 Operational priority score

The mart creates an operational sorting score.

Typical logic:

```text
Risk event = 1000 + freight_relevance_score
Support asset = 100 + support_value_score
```

This ensures that risk events appear before support assets when the app sorts objects by priority.

Example:

```text
Mainline full closure:
1000 + 95 = 1095

Strong parking asset:
100 + 95 = 195
```

This field is intentionally not a normal 0-to-100 score.

It is a sorting field.

---

## 7.16 Why this mart is important

`mart_event_surface_latest` is one of the most important marts because it creates the main app-ready object layer.

It allows the application to show:

- Latest roadworks
- Latest closures
- Latest warnings
- Latest lorry parking assets
- Latest charging assets
- Object-level scores
- Object-level buckets
- Object-level map data
- Object-level tooltips

Without this mart, the Streamlit app would need to combine several different prepared tables manually.

---

## 7.17 Downstream usage

`mart_event_surface_latest` is used by:

| Downstream component | Usage |
|---|---|
| `mart_map_layers_latest` | Prepares object map display |
| `mart_corridor_intelligence_latest` | Aggregates latest risk and support by road |
| `mart_dashboard_overview_latest` | Counts latest objects and KPIs |
| Streamlit Network Overview | Shows latest object counts and summaries |
| Streamlit Road Intelligence | Shows road-level object details |
| Streamlit Route Command Centre | Matches route risk and support objects |

---

# 8. `mart_disruption_windows_upcoming`

## 8.1 Purpose

`mart_disruption_windows_upcoming` creates final disruption-window intelligence.

It combines operational timing windows from:

- Roadworks
- Closures

The purpose is to answer:

```text
Which disruption windows matter for freight planning?
```

This mart focuses on time.

It helps the app understand whether disruptions are active, upcoming, at night, recurring, or crossing midnight.

---

## 8.2 Grain

The grain is:

```text
One row per disruption schedule window.
```

A single parent roadwork or closure may create one or more rows in this mart.

---

## 8.3 Main inputs

This mart uses:

```text
prep_roadwork_schedule_windows
prep_closure_schedule_windows
```

It may also use selected parent event fields from:

```text
prep_roadworks
prep_closures
```

depending on implementation.

---

## 8.4 Main fields

Important fields include:

| Field | Meaning |
|---|---|
| `window_id` | Unique window identifier |
| `object_id` | Parent roadwork or closure object |
| `object_type` | Roadwork or closure |
| `road_id` | Autobahn road |
| `window_start_ts` | Window start timestamp |
| `window_end_ts` | Window end timestamp |
| `planning_horizon_bucket` | Timing horizon such as next 24h or next 7 days |
| `window_temporal_status` | Past, future, current, or unknown status |
| `is_relevant_next_24h` | Boolean for next 24-hour relevance |
| `is_relevant_next_72h` | Boolean for next 72-hour relevance |
| `is_relevant_next_7_days` | Boolean for next 7-day relevance |
| `is_relevant_next_14_days` | Boolean for next 14-day relevance |
| `is_relevant_next_30_days` | Boolean for next 30-day relevance |
| `is_night_window` | Whether the window occurs at night |
| `crosses_midnight` | Whether the window crosses midnight |
| `is_recurring_window` | Whether the window repeats |
| `is_continuous_window` | Whether the window is continuous |
| `window_duration_class` | Short, multi-day, long, or long-term phase |
| `freight_window_pressure_score` | Rule-based timing pressure score |
| `window_pressure_bucket` | Readable pressure category |
| `dispatcher_planning_action` | Planning action label |

---

## 8.5 Planning horizon bucket

The mart groups windows by planning urgency.

Typical buckets:

| Condition | Bucket |
|---|---|
| Missing start date | `unknown_start_date` |
| End date before reference date | `already_ended` |
| Window includes reference date | `active_or_in_window` |
| Window begins today | `starts_today` |
| Begins within 1 day | `next_24h` |
| Begins within 3 days | `next_72h` |
| Begins within 7 days | `next_7_days` |
| Begins within 14 days | `next_14_days` |
| Begins within 30 days | `next_30_days` |
| Begins after 30 days | `future_beyond_30_days` |

This allows the app to show what matters soon versus what is only future planning context.

---

## 8.6 Window temporal status

The mart also creates a broader temporal status.

Typical values:

| Status | Meaning |
|---|---|
| `past_window` | Window ended before the reference date |
| `future_window` | Window starts after the reference date |
| `current_or_active_window` | Window is active or relevant on the reference date |
| `unknown_window_status` | Timing cannot be resolved |

This field helps users understand whether a window is past, current, future, or unresolved.

---

## 8.7 Night, recurring, and cross-midnight flags

The mart preserves important timing flags.

### Night window

```text
is_night_window
```

This indicates that the disruption occurs during night hours.

Night disruption is relevant because freight transport often uses overnight travel windows.

### Cross-midnight window

```text
crosses_midnight
```

This indicates that the window starts on one day and ends on the next.

Example:

```text
22:00 to 05:00
```

### Recurring window

```text
is_recurring_window
```

This indicates that the disruption repeats across multiple dates or weekdays.

Recurring windows can create repeated operational pressure.

---

## 8.8 Window duration class

Windows are grouped by duration.

Typical classes:

| Duration | Class |
|---|---|
| Unknown | `unknown_duration_class` |
| 0 to 1 day | `short_operational_window` |
| 2 to 7 days | `multi_day_operational_window` |
| 8 to 30 days | `extended_operational_window` |
| 31 to 180 days | `long_planned_window` |
| More than 180 days | `long_term_project_phase` |

This helps distinguish short operational disruption from long project phases.

---

## 8.9 Freight window pressure score

The main score in this mart is:

```text
freight_window_pressure_score
```

It combines:

```text
Disruption type
+ Planning urgency
+ Timing complexity
```

The score is capped at 100.

---

## 8.10 Base disruption scores

Typical closure-window base scores:

| Closure condition | Base score |
|---|---:|
| Both-directions full closure | 95 |
| Mainline full closure | 85 |
| Critical closure | 85 |
| Mainline closure | 75 |
| Connection closure | 65 |
| Entry, exit, or access closure | 60 |
| Other closure | 45 |

Typical roadwork-window base scores:

| Roadwork condition | Base score |
|---|---:|
| Width below 3.75 metres | 60 |
| Speed at or below 60 km/h | 50 |
| Affected length at least 5 km | 45 |
| Other roadwork window | 35 |

---

## 8.11 Planning urgency additions

Typical additions:

| Planning horizon | Added points |
|---|---:|
| Active, starts today, or next 24 hours | 20 |
| Next 72 hours | 16 |
| Next 7 days | 12 |
| Next 14 days | 8 |
| Next 30 days | 4 |
| Beyond 30 days or unresolved | 0 |

The closer the disruption is to the planning date, the more pressure it receives.

---

## 8.12 Timing complexity additions

Typical additions:

| Timing condition | Added points |
|---|---:|
| Night window | 10 |
| Crosses midnight | 8 |
| Recurring window | 6 |

A window can receive all three additions if all conditions apply.

---

## 8.13 Complete window pressure logic

The score can be understood as:

```text
Window pressure
=
base disruption score
+ planning urgency points
+ night window points
+ cross-midnight points
+ recurring window points

Maximum = 100
```

Example:

```text
Mainline closure base = 75
Next 72 hours = +16
Night window = +10
Crosses midnight = +8
Recurring = +6

Raw total = 115
Final score = 100
```

---

## 8.14 Window pressure bucket

The score is converted into a readable category.

| Score | Bucket |
|---:|---|
| 90 or above | `critical_window_pressure` |
| 70 to 89 | `high_window_pressure` |
| 50 to 69 | `medium_window_pressure` |
| Below 50 | `low_window_pressure` |

---

## 8.15 Dispatcher planning action

The mart converts window pressure into action-oriented labels.

Typical logic:

| Condition | Action |
|---|---|
| Long-term window and score at least 90 | `Long-term corridor constraint review` |
| Long-term window and score at least 70 | `Long-term constraint monitoring` |
| Other window with score at least 90 | `Immediate route planning review` |
| Score at least 70 | `Plan detour or buffer time` |
| Score at least 50 | `Monitor schedule impact` |
| Score below 50 | `Low priority planning item` |

These labels are planning-support categories.

They are not automatic dispatch instructions.

---

## 8.16 Why this mart is important

This mart is important because freight planning is time-sensitive.

A disruption is not equally important at all times.

This mart allows the app to distinguish between:

- A disruption active now
- A disruption tonight
- A disruption in the next 24 hours
- A disruption next week
- A long-term project phase
- A recurring night window

Without this mart, the application would only show where disruptions exist, not when they matter.

---

## 8.17 Downstream usage

`mart_disruption_windows_upcoming` is used by:

| Downstream component | Usage |
|---|---|
| `mart_corridor_intelligence_latest` | Aggregates schedule pressure by road |
| `mart_dashboard_overview_latest` | Counts upcoming, night, and cross-midnight windows |
| Streamlit Road Intelligence | Shows road-level planning windows |
| Streamlit Route Command Centre | Powers timing filters, heatmap, and route-window pressure |
| Streamlit Methodology | Explains planning-window logic |

---

# 9. `mart_corridor_intelligence_latest`

## 9.1 Purpose

`mart_corridor_intelligence_latest` creates one row per Autobahn road.

It combines:

- Latest risk events
- Latest support assets
- Upcoming disruption windows
- Road-level risk scoring
- Road-level support scoring
- Risk-support gap logic
- Dispatcher corridor tiers

This mart answers:

```text
Which Autobahn corridors need attention first?
```

---

## 9.2 Grain

The grain is:

```text
One row per road_id.
```

Examples:

```text
A1
A3
A7
A9
```

---

## 9.3 Main inputs

This mart usually uses:

```text
mart_event_surface_latest
mart_disruption_windows_upcoming
```

It may also use prepared support and event details depending on implementation.

---

## 9.4 Main field groups

The mart contains several groups of fields.

### Event volume fields

Examples:

- `total_risk_events`
- `roadwork_events`
- `closure_events`
- `warning_events`
- `critical_closure_events`
- `mainline_full_closures`
- `immediate_attention_events`
- `high_attention_events`

### Schedule pressure fields

Examples:

- `total_upcoming_windows`
- `operational_next_14_day_windows`
- `night_windows`
- `cross_midnight_windows`
- `critical_pressure_windows`
- `max_window_pressure_score`

### Support fields

Examples:

- `total_support_assets`
- `lorry_parking_locations`
- `total_lorry_parking_spaces`
- `charging_station_locations`
- `total_charging_points`
- `ultra_fast_charging_locations`
- `strong_lorry_parking_assets`

### Score fields

Examples:

- `latest_event_risk_score`
- `schedule_pressure_score`
- `support_shield_score`
- `lorry_parking_shield_score`
- `charging_readiness_score`
- `corridor_freight_risk_score`
- `risk_support_gap_score`
- `support_surplus_score`

### Interpretation fields

Examples:

- `corridor_risk_support_profile`
- `dominant_risk_driver`
- `support_profile`
- `dispatcher_corridor_action`

---

## 9.5 Latest event risk score

`latest_event_risk_score` measures current event pressure on a road.

Typical component logic:

| Component | Allocation | Cap |
|---|---:|---:|
| Total risk events | `count × 1.2` | 20 |
| Closure events | `count × 2.0` | 18 |
| Critical closure events | `count × 8.0` | 20 |
| Mainline full closures | `count × 7.0` | 18 |
| Immediate-attention events | `count × 8.0` | 18 |
| High-attention events | `count × 3.0` | 15 |
| Maximum event-risk score | `score × 0.20` | 20 |

The final score is capped at 100.

This score considers both event volume and event seriousness.

---

## 9.6 Schedule pressure score

`schedule_pressure_score` measures upcoming timing pressure on a road.

Typical component logic:

| Component | Allocation | Cap |
|---|---:|---:|
| Total upcoming windows | `count × 0.35` | 20 |
| Operational windows relevant within 14 days | `count × 0.50` | 22 |
| Night windows | `count × 0.45` | 18 |
| Cross-midnight windows | `count × 0.75` | 15 |
| Critical-pressure windows | `count × 3.5` | 18 |
| Maximum operational window score | `score × 0.20` | 20 |

The final score is capped at 100.

This score gives importance to urgent, critical, night, and cross-midnight windows.

---

## 9.7 Support shield score

`support_shield_score` measures combined visible support infrastructure on a corridor.

Typical component logic:

| Component | Allocation | Cap |
|---|---:|---:|
| Lorry parking spaces | `spaces ÷ 8` | 35 |
| Lorry parking locations | `count × 1` | 18 |
| Strong lorry parking assets | `count × 4` | 20 |
| Charging points | `count × 0.80` | 15 |
| Ultra-fast charging locations | `count × 3` | 12 |
| Maximum individual support score | `score × 0.20` | 20 |

The final score is capped at 100.

The score measures broad same-corridor support strength.

It does not guarantee live parking or charger availability.

---

## 9.8 Lorry parking shield score

`lorry_parking_shield_score` focuses only on lorry parking.

Typical component logic:

| Component | Allocation | Cap |
|---|---:|---:|
| Total lorry parking spaces | `spaces ÷ 7` | 45 |
| Strong parking assets | `count × 5` | 25 |
| Parking locations | `count × 0.8` | 15 |
| Maximum spaces at one location | `spaces × 0.12` | 15 |

The final score is capped at 100.

This score helps separate parking support from charging support.

---

## 9.9 Charging readiness score

`charging_readiness_score` focuses only on charging infrastructure.

Typical component logic:

| Component | Allocation | Cap |
|---|---:|---:|
| Total charging points | `count × 1.2` | 35 |
| Charging station locations | `count × 2` | 20 |
| Ultra-fast charging locations | `count × 6` | 25 |
| Maximum charging power | `kW ÷ 10` | 20 |

The final score is capped at 100.

This score measures visible charging readiness by corridor.

It does not guarantee charger availability, compatibility, or working status.

---

## 9.10 Corridor freight risk score

The main combined corridor risk score is:

```text
corridor_freight_risk_score
```

Typical formula:

```text
Corridor freight risk
=
(latest_event_risk_score × 0.55)
+
(schedule_pressure_score × 0.45)
```

This gives slightly more weight to the latest event surface while still keeping schedule pressure very important.

Example:

```text
Latest event risk = 80
Schedule pressure = 60

80 × 0.55 = 44
60 × 0.45 = 27

Corridor freight risk = 71
```

---

## 9.11 Risk-support gap score

The risk-support gap compares corridor pressure with visible support.

Typical formula:

```text
risk_support_gap_score
=
maximum(
    corridor_freight_risk_score - support_shield_score,
    0
)
```

Example:

```text
Corridor risk = 80
Support shield = 35

Risk-support gap = 45
```

If support is higher than risk, the gap is zero.

This does not mean support removes disruption.

It only compares risk pressure against visible same-corridor support context.

---

## 9.12 Support surplus score

Support surplus identifies corridors where visible support is strong relative to risk.

Typical formula:

```text
support_surplus_score
=
support_shield_score
-
(corridor_freight_risk_score × 0.65)
```

Negative values are changed to zero, and the final score is capped.

This helps identify corridors with strong support compared with current pressure.

---

## 9.13 Corridor risk-support profile

The mart creates a readable corridor profile.

Typical logic:

| Condition | Profile |
|---|---|
| Risk at least 80 and support below 50 | `critical_risk_low_support` |
| Risk at least 80 | `critical_risk_supported` |
| Risk at least 65 and support below 45 | `high_risk_low_support` |
| Risk at least 65 | `high_risk_supported` |
| Risk at least 45 and support below 35 | `medium_risk_low_support` |
| Risk at least 45 | `medium_risk_supported` |
| Risk below 45 and support at least 70 | `low_risk_strong_support` |
| Remaining corridors | `low_risk_basic_support` |

This profile explains the relationship between risk and support more clearly than two numbers alone.

---

## 9.14 Dominant risk driver

The mart identifies why a road received attention.

Typical values:

| Driver | Meaning |
|---|---|
| `closure_criticality` | Critical or full closure evidence exists |
| `roadwork_pressure` | Roadworks or restricted roadworks are the main driver |
| `active_event_pressure` | Immediate or high-attention latest events are driving risk |
| `night_schedule_pressure` | Night or cross-midnight windows are important |
| `same_corridor_support_gap` | Risk exists with weak same-corridor support |
| `roadwork_density` | Roadwork volume is the main pressure |
| `mixed_or_low_pressure` | No single strong driver dominates |

This field helps users understand why a corridor is ranked highly.

---

## 9.15 Support profile

The support profile explains the type of support available on the corridor.

Typical values:

| Support profile | Meaning |
|---|---|
| `no_support_assets_detected` | No support assets visible |
| `support_locations_without_capacity_signal` | Locations exist but capacity is limited or unclear |
| `strong_parking_and_charging_support` | Strong support across both parking and charging |
| `strong_lorry_parking_support` | Strong parking support |
| `strong_charging_support` | Strong charging support |
| `moderate_support` | Some useful support |
| `limited_support` | Support exists but is limited |

---

## 9.16 Dispatcher corridor action

The mart assigns a final corridor action tier.

Typical tiers:

| Tier | Meaning |
|---|---|
| `Tier 1 - immediate dispatcher review` | Highest review priority |
| `Tier 2 - route buffer or detour planning` | Strong planning attention needed |
| `Tier 3 - monitor corridor` | Monitor but not top priority |
| `Tier 4 - normal monitoring` | Standard awareness |

### Tier 1 logic

A corridor may enter Tier 1 when:

- Corridor risk is at least 80
- A critical closure exists
- A mainline full closure exists
- A both-directions full closure exists
- Risk is at least 65 and risk-support gap is at least 45

### Tier 2 logic

A corridor may enter Tier 2 when:

- Corridor risk is at least 65
- Risk is at least 45 and gap is at least 35
- Immediate-attention events exist
- Multiple high-attention events exist
- Multiple critical closure windows exist
- Multiple critical roadwork windows exist

### Tier 3 logic

A corridor may enter Tier 3 when:

- Corridor risk is at least 45
- Many night windows exist
- Many upcoming windows exist

All remaining roads are Tier 4.

These tiers are planning categories, not automatic dispatch commands.

---

## 9.17 Why this mart is important

`mart_corridor_intelligence_latest` is the main road-level intelligence table.

It converts thousands of objects into one row per Autobahn road.

This makes the application easier to use because users can start by asking:

```text
Which roads should I review first?
```

instead of manually checking every object.

---

## 9.18 Downstream usage

This mart is used by:

| Downstream component | Usage |
|---|---|
| `mart_dashboard_overview_latest` | Creates high-level network KPIs |
| Streamlit Network Overview | Shows top risk roads and support gaps |
| Streamlit Road Intelligence | Powers selected road summaries |
| Streamlit Route Command Centre | Provides road-level context for routes |
| Documentation | Explains final corridor logic |

---

# 10. `mart_dashboard_overview_latest`

## 10.1 Purpose

`mart_dashboard_overview_latest` creates high-level KPI values for the Streamlit Network Overview page.

It answers:

```text
What is the current overall network situation?
```

This mart is designed for summary cards, headline metrics, and executive overview values.

---

## 10.2 Grain

The grain is usually:

```text
One row containing latest network-level summary metrics.
```

Depending on implementation, it may also include grouped summary rows.

The main idea is that this mart produces overview-ready values.

---

## 10.3 Main inputs

This mart typically uses:

```text
mart_event_surface_latest
mart_disruption_windows_upcoming
mart_corridor_intelligence_latest
```

---

## 10.4 Main KPI fields

Typical fields include:

| KPI | Meaning |
|---|---|
| `total_corridors` | Number of Autobahn roads represented |
| `latest_objects` | Total latest risk and support objects |
| `risk_events` | Roadworks, closures, and warnings |
| `support_assets` | Lorry parking and charging stations |
| `roadworks` | Roadwork count |
| `closures` | Closure count |
| `warnings` | Warning count |
| `lorry_parking_locations` | Lorry parking support locations |
| `charging_station_locations` | Charging support locations |
| `total_lorry_parking_spaces` | Total visible lorry spaces |
| `total_charging_points` | Total visible charging points |
| `upcoming_windows` | Total upcoming disruption windows |
| `night_windows` | Total night disruption windows |
| `cross_midnight_windows` | Total cross-midnight windows |
| `tier_1_corridors` | Corridors requiring immediate review |

The exact field names may vary, but these are the main overview concepts.

---

## 10.5 Network-level summary logic

The mart summarises the final data into dashboard-ready totals.

Examples:

```text
Risk events
=
roadworks
+ closures
+ warnings
```

```text
Support assets
=
lorry parking locations
+ charging station locations
```

```text
Tier 1 corridors
=
count of roads where dispatcher_corridor_action = Tier 1
```

This keeps the app from recalculating summary metrics repeatedly.

---

## 10.6 Top road indicators

The overview mart or associated app logic can identify key roads such as:

- Top risk corridor
- Top support-gap corridor
- Busiest risk corridor
- Top roadwork corridor
- Top closure corridor
- Top upcoming-window corridor

These values help tell a clear project story.

Instead of only saying how many total objects exist, the overview can say which roads stand out.

---

## 10.7 Why this mart is important

This mart powers the first impression of the Streamlit app.

A user opening the Network Overview page should immediately understand:

- How much data is represented
- How many risk events exist
- How many support assets exist
- How many disruption windows are upcoming
- Which roads need attention first
- Whether night and cross-midnight windows are important

Without this mart, the overview page would need to run several aggregations live.

---

## 10.8 Downstream usage

This mart is used by:

| Downstream component | Usage |
|---|---|
| Streamlit Network Overview | KPI cards and executive summary |
| README or project summary | High-level project numbers |
| Findings documentation | Latest processed network summary |
| Presentation | Main project results and metrics |

---

# 11. `mart_map_layers_latest`

## 11.1 Purpose

`mart_map_layers_latest` prepares objects for map display in the Streamlit application.

The project uses both point and path geometry.

This mart makes the map layer easier to build by creating app-ready fields.

It answers:

```text
How should each object appear on the map?
```

---

## 11.2 Grain

The grain is:

```text
One row per latest map-ready object.
```

Each row represents either a point object or a path object.

---

## 11.3 Main inputs

This mart typically uses:

```text
mart_event_surface_latest
```

It may also use geometry fields from prepared models if needed.

---

## 11.4 Geometry modes

The mart separates objects by geometry mode.

| Geometry mode | Used for |
|---|---|
| `path` | Roadworks, closures, and warnings with usable line geometry |
| `point` | Support assets and warnings without usable line geometry |

This is important because a roadwork may affect a road section, while a parking asset is a location.

---

## 11.5 Path objects

Path objects are usually:

- Roadworks
- Closures
- Warnings with usable route geometry

Path objects need line coordinates so the app can draw the affected road section.

Important path fields can include:

| Field | Meaning |
|---|---|
| `geometry_coordinates` | Original or cleaned geometry coordinates |
| `streamlit_path_lnglat` | Path formatted for Streamlit map rendering |
| `map_payload_lnglat` | Map-ready coordinate payload |
| `road_id` | Autobahn road |
| `object_type` | Roadwork, closure, or warning |
| `display_priority` | Map sorting or visual priority |
| `tooltip_text` | Readable map tooltip |

---

## 11.6 Point objects

Point objects are usually:

- Lorry parking
- Charging stations
- Warnings without usable line geometry

Point objects need latitude and longitude.

Important point fields can include:

| Field | Meaning |
|---|---|
| `latitude` | Object latitude |
| `longitude` | Object longitude |
| `streamlit_point_lnglat` | Point formatted for Streamlit map rendering |
| `map_payload_lnglat` | Map-ready point payload |
| `road_id` | Autobahn road |
| `object_type` | Parking, charging, or warning |
| `display_priority` | Map sorting or visual priority |
| `tooltip_text` | Readable map tooltip |

---

## 11.7 Map layers

The mart supports several logical map layers.

| Layer | Object types |
|---|---|
| Risk layer | Roadworks, closures, warnings |
| Support layer | Lorry parking, charging stations |
| Roadwork layer | Roadwork path objects |
| Closure layer | Closure path objects |
| Warning layer | Warning point or path objects |
| Parking layer | Lorry parking points |
| Charging layer | Charging station points |

This makes it easier for the app to toggle or filter map layers.

---

## 11.8 Display priority

The mart can assign display priority so that important objects appear clearly.

Higher priority is usually given to:

- Critical closures
- Mainline full closures
- Both-direction full closures
- Heavy-goods restrictions
- High-severity warnings
- Narrow roadworks
- Blocked roadworks
- Important route red flags

Support assets are still shown, but high-risk objects usually receive stronger visual attention.

---

## 11.9 Tooltip preparation

Map objects should include readable tooltips.

Useful tooltip content includes:

- Object type
- Road ID
- Display name
- Severity
- Score or bucket
- Timing information
- Support details
- Dispatcher action

Preparing tooltip text in the mart makes the app code cleaner.

It also ensures consistent explanation across map views.

---

## 11.10 Coordinate validation

The mart should only send usable coordinates to the app.

Valid coordinate ranges:

| Field | Valid range |
|---|---|
| Latitude | -90 to 90 |
| Longitude | -180 to 180 |

Objects without usable geometry should be handled carefully.

They may still appear in tables or summaries even if they cannot appear on the map.

---

## 11.11 Why this mart is important

`mart_map_layers_latest` keeps map logic separate from business scoring logic.

This makes the Streamlit app easier to maintain.

The app can focus on rendering:

- Paths
- Points
- Layers
- Tooltips
- Filters

instead of parsing raw geometry.

---

## 11.12 Downstream usage

This mart is used by:

| Downstream component | Usage |
|---|---|
| Streamlit Network Overview | Network map or object layer display |
| Streamlit Road Intelligence | Road-specific event and support map |
| Streamlit Route Command Centre | Route risk and support map |
| Validation checks | Geometry and coordinate testing |

---

# 12. How the Marts Work Together

The mart layer is strongest when understood as a connected system.

## 12.1 Object intelligence

`mart_event_surface_latest` provides the latest risk and support objects.

It answers:

```text
What exists now in the latest processed object layer?
```

## 12.2 Time intelligence

`mart_disruption_windows_upcoming` provides planning-window pressure.

It answers:

```text
When do planned disruptions matter?
```

## 12.3 Corridor intelligence

`mart_corridor_intelligence_latest` combines latest object pressure, time pressure, and support.

It answers:

```text
Which roads need attention?
```

## 12.4 Overview intelligence

`mart_dashboard_overview_latest` summarises the network.

It answers:

```text
What is the overall situation?
```

## 12.5 Map intelligence

`mart_map_layers_latest` prepares visual map objects.

It answers:

```text
How should the objects be displayed spatially?
```

Together, these marts create the final Streamlit data product.

---

# 13. Relationship Between Marts and Streamlit Pages

The Streamlit application uses the marts as follows.

| Streamlit page | Main marts used |
|---|---|
| Network Overview | `mart_dashboard_overview_latest`, `mart_corridor_intelligence_latest`, `mart_event_surface_latest` |
| Road Intelligence | `mart_corridor_intelligence_latest`, `mart_event_surface_latest`, `mart_disruption_windows_upcoming`, `mart_map_layers_latest` |
| Route Command Centre | `mart_event_surface_latest`, `mart_disruption_windows_upcoming`, `mart_map_layers_latest`, route logic |
| Methodology | Documentation of all marts and scoring logic |

The marts make the app easier to develop because each page can read final tables instead of rebuilding logic from raw records.

---

# 14. Data Quality Checks for Mart Models

The mart layer should be validated before the application is trusted.

## 14.1 Check object counts

```sql
select
    object_type,
    count(*) as records
from mart_event_surface_latest
group by object_type
order by records desc;
```

Expected object types:

```text
roadwork
closure
warning
lorry_parking
charging_station
```

---

## 14.2 Check score ranges

```sql
select
    count(*) filter (
        where freight_relevance_score < 0
           or freight_relevance_score > 100
    ) as invalid_freight_scores,
    count(*) filter (
        where support_value_score < 0
           or support_value_score > 100
    ) as invalid_support_scores
from mart_event_surface_latest;
```

Expected result:

```text
invalid_freight_scores = 0
invalid_support_scores = 0
```

---

## 14.3 Check disruption window scores

```sql
select
    min(freight_window_pressure_score) as min_score,
    max(freight_window_pressure_score) as max_score,
    count(*) filter (
        where freight_window_pressure_score < 0
           or freight_window_pressure_score > 100
    ) as invalid_scores
from mart_disruption_windows_upcoming;
```

Expected result:

```text
invalid_scores = 0
```

---

## 14.4 Check corridor grain

```sql
select
    count(*) as rows,
    count(distinct road_id) as distinct_roads
from mart_corridor_intelligence_latest;
```

Expected result:

```text
rows = distinct_roads
```

---

## 14.5 Check corridor score ranges

```sql
select
    count(*) filter (
        where latest_event_risk_score < 0
           or latest_event_risk_score > 100
    ) as invalid_latest_event_risk,

    count(*) filter (
        where schedule_pressure_score < 0
           or schedule_pressure_score > 100
    ) as invalid_schedule_pressure,

    count(*) filter (
        where support_shield_score < 0
           or support_shield_score > 100
    ) as invalid_support_shield,

    count(*) filter (
        where corridor_freight_risk_score < 0
           or corridor_freight_risk_score > 100
    ) as invalid_corridor_risk
from mart_corridor_intelligence_latest;
```

Expected result:

```text
All invalid counts = 0
```

---

## 14.6 Check planning horizon buckets

```sql
select
    planning_horizon_bucket,
    count(*) as records
from mart_disruption_windows_upcoming
group by planning_horizon_bucket
order by records desc;
```

Expected values may include:

```text
active_or_in_window
starts_today
next_24h
next_72h
next_7_days
next_14_days
next_30_days
future_beyond_30_days
already_ended
unknown_start_date
```

---

## 14.7 Check map geometry modes

```sql
select
    geometry_mode,
    object_type,
    count(*) as records
from mart_map_layers_latest
group by geometry_mode, object_type
order by geometry_mode, object_type;
```

Expected geometry modes:

```text
point
path
```

---

## 14.8 Check possible duplicate latest objects

```sql
select
    object_type,
    object_id,
    count(*) as records
from mart_event_surface_latest
group by object_type, object_id
having count(*) > 1
order by records desc;
```

If this returns rows, they should be reviewed.

Some exceptions may be valid if one source object appears across multiple roads or geometry segments, but repeated latest objects should be understood.

---

# 15. Common Mart Layer Issues

## 15.1 Score values misunderstood as percentages

Many scores are 0-to-100 indexes.

They are not probabilities.

Correct interpretation:

```text
Higher score = higher planning relevance under project rules
```

Incorrect interpretation:

```text
Score 90 = 90% chance of delay
```

---

## 15.2 Window pressure load exceeds 100

Window pressure load in the Streamlit heatmap can exceed 100 because it is an accumulated value.

It adds multiple window scores together.

Example:

```text
80 windows × average score 75 = 6,000 pressure load
```

This is not a percentage.

---

## 15.3 Corridor support misunderstood as nearby support

`support_shield_score` is calculated at road level.

A support asset on the same Autobahn may still be far from a specific disruption.

For precise planning, route-level or segment-level analysis is needed.

---

## 15.4 Latest surface confused with full history

`mart_event_surface_latest` is intended for the latest processed app surface.

It should not be treated as the complete historical record.

Historical analysis should use raw snapshots or dedicated historical marts.

---

## 15.5 Map objects without geometry

Some objects may not have usable geometry.

They can still be useful in tables and counts, even if they cannot be displayed on the map.

---

# 16. How to Explain the Mart Layer in an Interview

A simple explanation:

```text
The mart layer is the final business-ready layer. I used it to combine prepared roadworks, closures, warnings, parking, charging, and schedule windows into app-ready tables. For example, one mart creates the latest event surface, one creates disruption-window pressure, one aggregates everything by Autobahn road, one powers the overview KPIs, and one prepares map layers. This kept my Streamlit app clean because the heavy scoring and business logic were already handled in dbt.
```

A shorter version:

```text
The marts convert prepared data into final decision-support tables for the app. They calculate scores, buckets, corridor risk, support gaps, dispatcher tiers, overview KPIs, and map-ready geometry.
```

---

# 17. Mart Layer Summary

The mart layer is the final analytical layer of the project.

The main marts are:

- `mart_event_surface_latest`
- `mart_disruption_windows_upcoming`
- `mart_corridor_intelligence_latest`
- `mart_dashboard_overview_latest`
- `mart_map_layers_latest`

Together, they support:

- Object-level risk and support scoring
- Window-level planning pressure
- Corridor-level risk and support comparison
- Network-level KPI summaries
- Map-ready object display
- Streamlit dashboard pages
- Route-level decision-support logic

The key idea is:

```text
The mart layer turns prepared Autobahn data into app-ready freight intelligence.
```
