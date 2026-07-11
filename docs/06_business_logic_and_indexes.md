# Business Logic and Operational Indexes

> Convert raw Autobahn objects into transparent, freight-oriented planning signals.

---

## Purpose

This document explains the business logic used to transform cleaned Autobahn data into freight planning intelligence.

The project does not treat every road object as equally important. A full closure, a narrow roadwork, a short congestion warning, a lorry parking site, and a charging station have different operational meanings. They therefore require different classifications, timing logic, scores, and presentation rules.

The business logic is implemented mainly in the dbt preparation and mart layers:

```text
Preparation layer
    interprets individual source records

Mart layer
    combines objects, calculates operational indexes,
    aggregates roads, and prepares application-ready outputs

Streamlit layer
    filters, compares, visualises, and explains the outputs
```

The resulting indexes are rule-based decision-support indicators. They are not machine-learning predictions, probabilities, legal routing decisions, or guaranteed measurements of delay.

---

## Business Logic Overview

The project uses three main intelligence layers.

| Intelligence layer | Main question | Main inputs |
|---|---|---|
| Event pressure | How disruptive is this road object for freight movement? | Roadworks, closures, warnings, restrictions, severity |
| Time-window pressure | When does the disruption matter for planning? | Start and end dates, horizon, night timing, recurrence, cross-midnight timing |
| Support shield | How much visible operational support exists on the road? | Lorry parking, truck spaces, charging points, charging power, facilities |

These layers are combined at different grains.

| Grain | Example output |
|---|---|
| One source object | Freight relevance of one closure or roadwork |
| One schedule window | Planning pressure of one night closure window |
| One Autobahn road | Combined corridor risk and support position for A3 or A7 |
| Whole network | Executive totals, top-risk corridors, and planning windows |
| One map object | Display priority, geometry mode, colour, and tooltip |

---

## Design Principles

### Transparent rules

Every score is created from visible conditions and thresholds. A user can trace the result back to the fields that produced it.

### Freight relevance

The rules prioritise conditions that are especially important for freight operations, including:

- Full and mainline closures
- Heavy-goods restrictions
- Width restrictions
- Low-speed work zones
- Long affected road sections
- Urgent disruption windows
- Night and cross-midnight operations
- Lorry parking capacity
- Charging capacity and power

### Separation of risk and support

Risk events and support assets are not interpreted in the same way.

```text
Risk events increase planning pressure.
Support assets increase visible operational support.
```

A parking location is not a negative event. A closure is not a support asset. The project keeps these concepts separate before comparing them at road and route level.

### First-match precedence

Many classifications use SQL `CASE` statements. The first matching condition wins.

This is important because one object may satisfy several conditions. For example, a warning may involve both congestion and delay, while a roadwork may be long, narrow, and speed restricted. The ordering of the rules defines which base classification is applied.

### Score caps

Most operational indexes are capped at 100 using `least(100, ...)`.

The value 100 means the object or corridor reached the maximum of the project-defined rule set. It does not mean 100 percent risk, certainty, or probability.

---

# 1. Preparation-Layer Business Logic

The preparation models convert source fields and description text into consistent business features before scoring begins.

Detailed model-level documentation is stored under:

```text
docs/prep_models/
```

The following sections summarise the most important business interpretations.

---

## 1.1 Roadwork Classification

### Source model

```text
prep_roadworks
```

### Grain

One roadwork observation per snapshot, road, and source identifier.

### Roadwork type

The API display type is converted into a simpler roadwork classification.

| Source display type | `roadwork_type` |
|---|---|
| `ROADWORKS` | `standard_roadwork` |
| `SHORT_TERM_ROADWORKS` | `short_term_roadwork` |
| Other | `unknown` |

### Route-section classification

The model interprets road section text into categories such as:

| Pattern | `route_section_type` |
|---|---|
| Kilometre-marker section | `km_marker_section` |
| Directional section | `directional_section` |
| Entry ramp | `entry_ramp_section` |
| Exit ramp | `exit_ramp_section` |
| Entry-to-main connection | `entry_to_main_connection_section` |
| Exit-to-main connection | `exit_to_main_connection_section` |
| Unresolved pattern | `unknown_or_unparsed_section` |

Direction fields are taken from the route-section text where possible and fall back to the subtitle where required.

### Restriction cleaning

Roadwork descriptions are parsed for:

```text
length_km
max_speed_kmh
max_width_m
```

Width values are cleaned before use.

```text
Values above 20 metres are treated as suspicious.
Values at or below 0 metres are treated as suspicious.
Suspicious values are removed from max_width_m_clean.
```

This prevents obviously invalid widths from influencing freight scoring.

### Roadwork timing family

The model separates project lifecycle timing from operational schedule timing.

| Condition | `event_time_pattern` |
|---|---|
| Description contains a parsed begin and end timestamp | `construction_phase` |
| A complete schedule date and time range exists | `recurring_schedule_window` |
| A schedule exception exists but is not fully interpreted | `schedule_exception_unparsed` |
| No recognised pattern | `unknown` |

### Schedule flags

| Field | Meaning |
|---|---|
| `has_schedule_window` | At least one schedule line was identified |
| `has_multiple_schedule_windows` | More than one schedule line was identified |
| `has_schedule_exception` | The description contains excluded dates or exceptions |

### Why this matters

A long-running roadwork project and a short night work window are not the same planning object. The parent model describes the roadwork itself, while the schedule child model describes when the work affects operations.

---

## 1.2 Warning Classification

### Source model

```text
prep_warnings
```

### Grain

One warning observation per snapshot, road, and source identifier.

### Warning categories

Warning text and source fields are converted into freight-readable categories.

The rules follow this priority order:

| Priority | Condition | `warning_category` |
|---:|---|---|
| 1 | Full closure warning | `full_closure` |
| 2 | Accident-related warning | `accident` |
| 3 | Heavy-goods restriction | `heavy_goods_restriction` |
| 4 | Road damage | `road_damage` |
| 5 | Tunnel issue | `tunnel_issue` |
| 6 | Emergency-phone issue | `emergency_phone_issue` |
| 7 | Broken-down vehicle | `broken_down_vehicle` |
| 8 | Lane closure | `lane_closure` |
| 9 | Queuing or standstill | `congestion_standstill` |
| 10 | Slow traffic | `congestion_slow` |
| 11 | Heavy traffic | `congestion_heavy` |
| 12 | Traffic management | `traffic_management` |
| 13 | Combined traffic information | `combined_traffic_info` |
| 14 | Other warning record | `other_warning` |
| 15 | Closure record returned through warning endpoint | `other_closure_from_warning_endpoint` |
| 16 | Unresolved | `unknown` |

### Warning severity

Warning severity is derived from closure status, blocked status, accidents, truck restrictions, delay, average speed, and lane impact.

| Condition | `severity_level` | `warning_severity_score` |
|---|---|---:|
| Full closure or blocked | `critical` | 5 |
| Accident with lane closure or at least two closed lanes | `high` | 4 |
| Heavy-goods restriction | `high` | 4 |
| Delay at least 30 minutes | `high` | 4 |
| Average speed at or below 10 km/h | `high` | 4 |
| Accident without the higher conditions | `medium` | 3 |
| Lane closure | `medium` | 3 |
| Delay at least 10 minutes | `medium` | 3 |
| Average speed at or below 25 km/h | `medium` | 3 |
| Congestion warning | `low` | 2 |
| Other warning | `low` | 1 |

### Warning timing limitation

Warnings often contain a start timestamp but do not provide a reliable end timestamp. They are therefore treated differently from planned roadwork and closure windows.

The latest warning surface represents warnings observed in the selected latest snapshot. It should not be interpreted as a guaranteed live traffic feed.

---

## 1.3 Closure Classification

### Source model

```text
prep_closures
```

### Grain

One closure observation per snapshot, road, and source identifier.

### Closure type

The model uses route text, display type, title, subtitle, and description patterns to identify detailed closure types such as:

```text
mainline_directional_closure
entry_ramp_closure
exit_ramp_closure
access_road_closure
entry_to_main_connection_closure
exit_to_main_connection_closure
main_to_ramp_or_connection_closure
project_level_entry_exit_closure
```

### Closure scope

Detailed closure types are consolidated into operational groups.

| Condition | `closure_scope` |
|---|---|
| Full closure in both directions | `both_directions_full_closure` |
| Full closure on a mainline record | `mainline_full_closure` |
| Mainline directional closure | `mainline_closure` |
| Entry, exit, or main-road connection | `connection_closure` |
| Entry ramp, exit ramp, or access road | `entry_exit_or_access_closure` |
| Project-level entry/exit record | `project_level_entry_exit_closure` |
| Unresolved | `unknown_closure_scope` |

### Closure severity

| Closure condition | `closure_severity_level` | `closure_severity_score` |
|---|---|---:|
| Both directions fully closed | `critical` | 5 |
| Mainline full closure | `critical` | 5 |
| Mainline directional closure | `high` | 4 |
| Connection closure | `medium` | 3 |
| Entry, exit, access, or project-level entry/exit closure | `medium` | 3 |
| Other or unresolved closure | `low` | 1 |

### Closure temporal status

| Condition | `closure_temporal_status` |
|---|---|
| Source `future` flag is true | `future` |
| Otherwise | `current_or_active` |

This is an API-oriented status. Schedule-window dates provide the more detailed planning interpretation where available.

### Additional closure flags

The model also identifies conditions such as:

```text
is_both_directions_full_closure
is_accident_related
is_roadwork_related
is_guardrail_repair
is_carriageway_repair
is_bridge_or_rebuild_related
```

These fields support filtering and explanation without changing the original source record.

---

## 1.4 Schedule-Window Interpretation

### Source models

```text
prep_roadwork_schedule_windows
prep_closure_schedule_windows
```

### Grain

One parsed schedule window belonging to one parent roadwork or closure observation.

### Parent and child relationship

```text
Parent event
    describes what the disruption is

Schedule window
    describes when the disruption applies
```

A single parent event may create multiple child windows.

### Recognised schedule patterns

The schedule models identify patterns such as:

```text
daily_between_dates
specific_weekdays_between_dates
single_date_from_to
explicit_start_until_end
explicit_start_until_end_with_uhr
construction_phase_begin_end
```

Not every pattern applies to both event types.

### Frequency type

| Schedule pattern | `frequency_type` |
|---|---|
| Daily between dates | `daily` |
| Specific weekdays between dates | `specific_weekdays` |
| Single or explicit date range | `single_or_explicit_date` |
| Closure construction phase | `construction_phase` |
| Unresolved | `unknown` |

### Datetime interpretation

| Pattern type | `window_datetime_interpretation` |
|---|---|
| Repeating daily or weekday schedule | `recurring_window_boundary` |
| Explicit continuous start and end | `continuous_window` |
| Unresolved | `unknown` |

### Important timing flags

| Field | Meaning |
|---|---|
| `is_recurring_window` | The schedule repeats across dates or weekdays |
| `is_continuous_window` | The schedule represents one continuous start-to-end period |
| `is_night_window` | The schedule falls within the project-defined night period |
| `crosses_midnight` | The schedule continues into the following calendar day |
| `weekday_pattern_text` | Original or cleaned weekday description |
| `applies_monday` to `applies_sunday` | Boolean weekday applicability flags |

### Why lifecycle dates and windows are separated

An API object may contain a project start date from several years ago and an end date far in the future. This does not mean the project collected data during that whole period.

It means the latest API observation contains the lifecycle dates of a long-running project.

Operational planning therefore uses the child schedule windows to answer questions such as:

```text
Is it active now?
Does it start in the next 24 hours?
Does it happen tonight?
Does it recur on weekdays?
Does it cross midnight?
```

---

## 1.5 Lorry-Parking Business Logic

### Source model

```text
prep_parking_lorry
```

### Grain

One lorry-parking asset from the selected latest daily support snapshot.

### Latest-daily selection

Support infrastructure is relatively stable and was collected daily. The preparation model keeps the latest snapshot for each date before creating the final support rows.

This reduces the effect of manual or delayed runs that created more than one nearby support snapshot.

### Capacity extraction

The model extracts:

```text
car_parking_spaces
lorry_parking_spaces
total_parking_spaces
```

### Lorry-capacity bucket

| Lorry spaces | `lorry_capacity_bucket` |
|---:|---|
| At least 100 | `very_high_lorry_capacity` |
| 50 to 99 | `high_lorry_capacity` |
| 20 to 49 | `medium_lorry_capacity` |
| 1 to 19 | `low_lorry_capacity` |
| Missing or zero | `unknown_lorry_capacity` |

### Facility flags

The model extracts available features including:

```text
has_toilet
has_shower
has_wifi
has_fuel_station
has_restaurant
has_kiosk_or_shop
has_toll_terminal
has_docstop
has_charging_station
has_defibrillator
has_picnic_facility
has_trash_bin
has_vending_machine
has_hotel_or_motel
```

These fields later contribute to support-value scoring and application tooltips.

---

## 1.6 Charging-Station Business Logic

### Source model

```text
prep_charging_stations
```

### Grain

One charging asset from the selected latest daily support snapshot.

### Charging type

| Condition | `charging_type_group` |
|---|---|
| Type text contains fast-charging wording or strong charging display type | `fast_charging` |
| Type text contains normal-charging wording | `normal_charging` |
| Otherwise | `unknown_charging_type` |

### Charging-point count

The model uses the explicit point count where available. If that is missing, it falls back to the number of individually listed charging points.

### Power bucket

| Maximum power | `max_power_bucket` |
|---:|---|
| At least 300 kW | `ultra_fast_300kw_plus` |
| 150 to 299 kW | `high_power_150kw_plus` |
| 50 to 149 kW | `fast_50kw_plus` |
| 22 to 49 kW | `medium_22kw_plus` |
| Above 0 and below 22 kW | `low_power_under_22kw` |
| Missing or zero | `unknown_power` |

### Charging features

The model identifies features such as:

```text
has_dc_combo_ccs
has_chademo
has_ac_type2_coupler
has_ac_type2_socket
has_ac_schuko
has_dc_connector
has_ac_connector
is_deutschlandnetz_site
has_roof_coverage
has_lighting
has_ad_hoc_charging
has_barrier_free_access
```

---

# 2. Latest-State Business Logic

The main analytical marts represent the latest available state rather than every historical observation.

For each source group, the latest snapshot is selected before the object types are combined.

```text
latest roadwork snapshot
latest warning snapshot
latest closure snapshot
latest parking snapshot
latest charging snapshot
```

This creates a consistent event surface for the application.

The historical raw and preparation data remain available for validation and future persistence analysis.

### Important interpretation

```text
Latest state does not mean guaranteed real-time state.
```

It means the most recent successfully collected and transformed snapshot available to the mart.

---

# 3. Unified Event Surface

### Mart

```text
mart_event_surface_latest
```

### Grain

One latest risk event or support asset.

### Object groups

| `object_group` | Included objects |
|---|---|
| `risk_event` | Roadworks, warnings, closures |
| `support_infrastructure` | Lorry parking, charging stations |

### Object types

```text
roadwork
warning
closure
lorry_parking
charging_station
```

The unified surface standardises common fields such as:

```text
road_id
identifier
object_type
object_group
primary_category
secondary_category
status_bucket
severity_bucket
freight_relevance_score
support_value_score
latitude
longitude
geometry
map fields
tooltip fields
```

This allows the application to compare and map different object types without removing their individual meaning.

---

# 4. Object-Level Freight Relevance

## 4.1 `freight_relevance_score`

### Purpose

`freight_relevance_score` measures how operationally important one roadwork, warning, or closure is for freight movement.

```text
Range: 0 to 100
Applied to: risk events
Not a percentage
```

The score is assigned using object-type-specific rules.

---

## Roadwork freight relevance

The first matching condition is used.

| Condition | Score |
|---|---:|
| Roadwork is blocked | 70 |
| Width limit is below 3.75 m | 65 |
| Speed limit is at or below 60 km/h | 50 |
| Affected length is at least 5 km | 45 |
| Roadwork is marked as future | 25 |
| Default roadwork | 30 |

### Interpretation

Blockage and width restrictions receive the highest roadwork values because they can directly limit truck movement. Speed restrictions and long affected sections receive medium values because they can reduce reliability even where the road remains open.

### Simplified SQL

```sql
case
    when is_blocked = true then 70
    when width_limit_m < 3.75 then 65
    when speed_limit_kmh <= 60 then 50
    when affected_length_km >= 5 then 45
    when is_future = true then 25
    else 30
end
```

---

## Warning freight relevance

The first matching condition is used.

| Condition | Score |
|---|---:|
| Heavy-goods restriction | 95 |
| Full-closure warning | 90 |
| Critical warning | 90 |
| High-severity warning | 75 |
| Medium-severity warning | 55 |
| Accident category | 70 |
| Congestion category | 60 |
| Delay at least 30 minutes | 65 |
| Delay at least 10 minutes | 50 |
| Road damage, traffic management, or lane closure | 45 |
| Default warning | 30 |

### Interpretation

Truck-specific restrictions receive the maximum warning priority. Full closures and critical warnings follow. Delay, accidents, congestion, road damage, and lane restrictions provide additional operational relevance.

### Precedence note

Severity conditions occur before several category and delay conditions in the implemented SQL. Therefore, the final score reflects the first matching rule rather than the maximum of every matching warning condition.

---

## Closure freight relevance

The first matching condition is used.

| Condition | Score |
|---|---:|
| Both-direction full closure | 100 |
| Mainline full closure | 95 |
| Critical closure | 90 |
| Mainline closure | 80 |
| Connection closure | 70 |
| Entry, exit, or access closure | 65 |
| High-severity closure | 70 |
| Medium-severity closure | 45 |
| Default closure | 35 |

### Interpretation

Closures receive the strongest scores because they can remove route access rather than only reduce speed. Mainline and both-direction closures are treated as more serious than ramp or access closures.

---

## 4.2 Roadwork Exposure Correction

### Fields

```text
freight_exposure_score
enhanced_freight_relevance_score
enhanced_decision_score_bucket
```

The exposure correction prevents long or constrained roadworks from being understated.

| Roadwork condition | Minimum exposure score |
|---|---:|
| Affected length at least 50 km | 60 |
| Affected length at least 25 km | 55 |
| Affected length at least 10 km | 50 |
| Width below 3.75 m | 65 |
| Speed limit at or below 60 km/h | 50 |

The enhanced score keeps the greater of the original risk score and the exposure score.

```sql
greatest(
    freight_relevance_score,
    freight_exposure_score
)
```

### Why both fields exist

`freight_relevance_score` preserves the original object-level rule result.

`enhanced_freight_relevance_score` applies a secondary safety correction for roadwork exposure.

The enhanced fields are retained in the mart for map prioritisation and corridor aggregation, even when the presentation chooses to show only the simpler primary index names.

---

# 5. Support-Asset Value

## 5.1 `support_value_score`

### Purpose

`support_value_score` measures the visible operational usefulness of one lorry-parking or charging asset.

```text
Range: 0 to 100
Applied to: support infrastructure
Not a guarantee of real-time availability
```

---

## Lorry-parking support value

The score begins with a capacity value and adds facility bonuses.

### Capacity base

| Lorry spaces | Base score |
|---:|---:|
| At least 50 | 90 |
| 30 to 49 | 75 |
| 15 to 29 | 55 |
| 1 to 14 | 35 |
| Missing or zero | 10 |

### Facility bonuses

| Facility | Bonus |
|---|---:|
| Toilet | +5 |
| Shower | +8 |
| Fuel station | +8 |
| Restaurant | +6 |
| DocStop | +8 |

The final score is capped at 100.

```sql
least(100, capacity_base + facility_bonuses)
```

### Interpretation

Truck capacity is the main driver. Facilities increase the score because they can improve driver rest, waiting, recovery, and service options during disruption.

---

## Charging-station support value

The score begins with maximum charging power and adds point and feature bonuses.

### Power base

| Maximum power | Base score |
|---:|---:|
| At least 300 kW | 85 |
| 150 to 299 kW | 70 |
| 50 to 149 kW | 50 |
| 22 to 49 kW | 30 |
| Below 22 kW or unknown | 10 |

### Charging bonuses

| Feature | Bonus |
|---|---:|
| Each charging point | +3, capped at +30 |
| DC connector | +8 |
| Ad-hoc charging | +5 |
| Barrier-free access | +3 |

The final score is capped at 100.

### Interpretation

Higher power and more charging points increase visible readiness. Connector and access features provide additional value. The score does not confirm that a charger is available, compatible with every freight vehicle, or operational at the moment of travel.

---

# 6. Object-Level Buckets and Priority

## 6.1 `decision_score_bucket`

This field converts numeric object scores into readable categories.

### Risk events

| Freight relevance | Bucket |
|---:|---|
| At least 90 | `critical_decision_pressure` |
| 70 to 89 | `high_decision_pressure` |
| 45 to 69 | `medium_decision_pressure` |
| Below 45 | `low_decision_pressure` |

### Support infrastructure

| Support value | Bucket |
|---:|---|
| At least 90 | `strong_support_shield` |
| 60 to 89 | `useful_support_shield` |
| Below 60 | `basic_support_shield` |

### Purpose

The bucket allows the application to present a readable category instead of expecting the user to interpret every numeric value.

---

## 6.2 `dispatcher_action_bucket`

This field translates the primary object score into a practical attention category.

### Risk events

| Freight relevance | Action bucket |
|---:|---|
| At least 90 | `immediate_attention` |
| 70 to 89 | `high_attention` |
| 45 to 69 | `monitor_closely` |
| Below 45 | `standard_monitoring` |

### Support assets

| Support value | Action bucket |
|---:|---|
| At least 90 | `strong_support_asset` |
| 60 to 89 | `useful_support_asset` |
| Below 60 | `basic_support_asset` |

### Interpretation

This is decision-support language, not an instruction to drive, reroute, or dispatch automatically.

---

## 6.3 `operational_priority_score`

This field controls sorting across risk and support objects.

| Object group | Formula |
|---|---|
| Risk event | `1000 + freight_relevance_score` |
| Support infrastructure | `100 + support_value_score` |
| Other | `0` |

### Why the bases differ

Risk objects receive a base of 1000 so they appear before support assets when the application sorts mixed objects by operational priority.

The score should not be interpreted as a risk scale. It is a sorting mechanism.

For example:

```text
Closure freight relevance = 90
Operational priority = 1090

Parking support value = 95
Operational priority = 195
```

The parking asset may be strong, but the closure is displayed first because it requires attention.

---

# 7. Planning-Horizon Logic

### Mart

```text
mart_disruption_windows_upcoming
```

### Grain

One interpreted roadwork or closure schedule window.

### As-of date

The mart calculates its operational reference date from the latest snapshot timestamp in Europe/Berlin time.

```sql
timezone('Europe/Berlin', max(snapshot_time))::date
```

This avoids using an unrelated system date when historical or delayed snapshots are transformed.

---

## 7.1 `planning_horizon_bucket`

| Condition | Bucket |
|---|---|
| Start date missing | `unknown_start_date` |
| End date before the as-of date | `already_ended` |
| Window includes the as-of date | `active_or_in_window` |
| Starts on the as-of date | `starts_today` |
| Starts within one day | `next_24h` |
| Starts within three days | `next_72h` |
| Starts within seven days | `next_7_days` |
| Starts within fourteen days | `next_14_days` |
| Starts within thirty days | `next_30_days` |
| Starts later | `future_beyond_30_days` |

### Precedence note

The active-window test appears before `starts_today`. A normal same-day window that already includes the as-of date will therefore usually be classified as `active_or_in_window`.

---

## 7.2 Relevance flags

The mart creates overlapping Boolean flags for common planning periods.

```text
is_relevant_next_24h
is_relevant_next_72h
is_relevant_next_7_days
is_relevant_next_14_days
is_relevant_next_30_days
```

A window is relevant where:

```text
window start is within the selected horizon
and
window end has not already passed
```

These flags are intentionally cumulative. A window relevant within 24 hours may also be relevant within 72 hours, 7 days, 14 days, and 30 days.

---

## 7.3 Window temporal status

| Condition | `window_temporal_status` |
|---|---|
| End date is before the as-of date | `past_window` |
| Start date is after the as-of date | `future_window` |
| Start exists and end has not passed | `current_or_active_window` |
| Otherwise | `unknown_window_status` |

---

# 8. Window Pressure Index

## 8.1 `freight_window_pressure_score`

### Purpose

This score measures the planning pressure created by one roadwork or closure schedule window.

```text
Range: 0 to 100
Grain: one schedule window
Components: base severity + horizon urgency + timing complexity
```

### Formula structure

```text
freight_window_pressure_score
    = base disruption severity
    + planning-horizon urgency
    + timing-complexity additions

final value capped at 100
```

---

## Base disruption severity

### Closures

| Condition | Base score |
|---|---:|
| Both-direction full closure | 95 |
| Mainline full closure | 85 |
| Critical closure | 85 |
| Mainline closure | 75 |
| Connection closure | 65 |
| Entry, exit, or access closure | 60 |
| Other closure | 45 |

### Roadworks

| Condition | Base score |
|---|---:|
| Width below 3.75 m | 60 |
| Speed limit at or below 60 km/h | 50 |
| Affected length at least 5 km | 45 |
| Other roadwork | 35 |
| Other disruption type | 30 |

---

## Planning-horizon urgency

| Horizon | Added score |
|---|---:|
| Active, starts today, or next 24 hours | +20 |
| Next 72 hours | +16 |
| Next 7 days | +12 |
| Next 14 days | +8 |
| Next 30 days | +4 |
| Later, ended, or unknown | +0 |

---

## Timing-complexity additions

| Condition | Added score |
|---|---:|
| Night window | +10 |
| Crosses midnight | +8 |
| Recurring window | +6 |

These additions can accumulate.

### Example

```text
Connection closure                         65
Starts within the next 72 hours           16
Night window                               10
Crosses midnight                            8
Recurring window                            6
                                           --
Raw total                                 105
Capped freight_window_pressure_score      100
```

### Interpretation

The score gives stronger priority to serious disruptions that occur soon and create difficult operating conditions. A future daytime roadwork receives less planning pressure than a near-term closure that recurs overnight and crosses midnight.

---

## 8.2 `window_pressure_bucket`

| Window pressure | Bucket |
|---:|---|
| At least 90 | `critical_window_pressure` |
| 70 to 89 | `high_window_pressure` |
| 50 to 69 | `medium_window_pressure` |
| Below 50 | `low_window_pressure` |

---

## 8.3 Window duration classes

| Date span | `window_duration_class` |
|---:|---|
| Missing | `unknown_duration_class` |
| Up to 1 day | `short_operational_window` |
| 2 to 7 days | `multi_day_operational_window` |
| 8 to 30 days | `extended_operational_window` |
| 31 to 180 days | `long_planned_window` |
| More than 180 days | `long_term_project_phase` |

### Operational and long-term flags

```text
is_long_term_project_window = date span greater than 180 days

is_operational_window = date span missing or at most 180 days
```

The separation prevents a multi-year project lifecycle from being treated the same way as a short dispatch-relevant window.

---

## 8.4 `dispatcher_planning_action`

The action label is selected in this priority order.

| Condition | Action |
|---|---|
| Long-term project and score at least 90 | `Long-term corridor constraint review` |
| Long-term project and score at least 70 | `Long-term constraint monitoring` |
| Score at least 90 | `Immediate route planning review` |
| Score at least 70 | `Plan detour or buffer time` |
| Score at least 50 | `Monitor schedule impact` |
| Otherwise | `Low priority planning item` |

### Interpretation

This field provides planning language. It does not issue navigation instructions or guarantee that a detour is legally suitable for a specific truck.

---

# 9. Window Pressure Load in the Application

The heatmap label `Window pressure load` is not one individual 0-to-100 score.

It is an aggregated value created by adding the pressure scores of multiple relevant windows for a route, road, weekday, or hour.

```text
Individual window pressure score
    maximum 100 per window

Window pressure load
    sum of many individual window scores
```

Therefore, a heatmap value may reach several thousand where many windows overlap.

### Example

```text
74 relevant windows
Average pressure score = 100
Window pressure load = 7,400
```

A value of 7,400 does not mean 7,400 percent risk. It means the selected time cell contains a large accumulated amount of window pressure under the project rules.

The load is useful for comparing time cells within the selected route or planning context. It should not be compared to the 0-to-100 scale of one individual window.

---

# 10. Corridor-Level Intelligence

### Mart

```text
mart_corridor_intelligence_latest
```

### Grain

One row per Autobahn `road_id`.

The mart aggregates latest risk events, support assets, and disruption windows for every road. It then creates separate event, schedule, and support indexes before combining them.

---

## 10.1 `latest_event_risk_score`

### Purpose

Measures the latest object-level disruption pressure on one Autobahn road.

### Components

| Component | Calculation | Component cap |
|---|---:|---:|
| Total risk events | `count × 1.2` | 20 |
| Closure events | `count × 2.0` | 18 |
| Critical closure events | `count × 8.0` | 20 |
| Mainline full closures | `count × 7.0` | 18 |
| Immediate-attention events | `count × 8.0` | 18 |
| High-attention events | `count × 3.0` | 15 |
| Maximum event risk score | `max score × 0.20` | 20 |

The final total is capped at 100.

### Simplified formula

```text
latest_event_risk_score = min(
    100,
    risk-event density
    + closure pressure
    + critical closure pressure
    + mainline closure pressure
    + attention-event pressure
    + maximum event severity contribution
)
```

---

## 10.2 `schedule_pressure_score`

### Purpose

Measures the concentration and complexity of upcoming disruption windows on one Autobahn road.

### Components

| Component | Calculation | Component cap |
|---|---:|---:|
| Total upcoming windows | `count × 0.35` | 20 |
| Operational windows relevant within 14 days | `count × 0.50` | 22 |
| Night windows | `count × 0.45` | 18 |
| Cross-midnight windows | `count × 0.75` | 15 |
| Critical-pressure windows | `count × 3.5` | 18 |
| Maximum operational window pressure | `max score × 0.20` | 20 |

The final total is capped at 100.

### Interpretation

A road receives high schedule pressure where it has many upcoming windows, strong near-term exposure, night operations, cross-midnight complexity, or critical windows.

---

## 10.3 `support_shield_score`

### Purpose

Measures the visible lorry-parking and charging support available on one Autobahn road.

### Components

| Component | Calculation | Component cap |
|---|---:|---:|
| Total lorry-parking spaces | `spaces ÷ 8` | 35 |
| Lorry-parking locations | `count × 1.0` | 18 |
| Strong lorry-parking assets | `count × 4.0` | 20 |
| Total charging points | `points × 0.80` | 15 |
| Ultra-fast charging locations | `count × 3.0` | 12 |
| Maximum support-asset score | `max score × 0.20` | 20 |

The final total is capped at 100.

### Interpretation

The shield measures visible capacity and asset quality. It does not confirm current parking occupancy, charger uptime, or vehicle compatibility.

---

## 10.4 `lorry_parking_shield_score`

This isolates the parking side of corridor support.

| Component | Calculation | Cap |
|---|---:|---:|
| Total lorry spaces | `spaces ÷ 7` | 45 |
| Strong parking assets | `count × 5` | 25 |
| Parking locations | `count × 0.8` | 15 |
| Largest location capacity | `max spaces × 0.12` | 15 |

The final total is capped at 100.

---

## 10.5 `charging_readiness_score`

This isolates the charging side of corridor support.

| Component | Calculation | Cap |
|---|---:|---:|
| Total charging points | `points × 1.2` | 35 |
| Charging locations | `count × 2.0` | 20 |
| Ultra-fast charging locations | `count × 6.0` | 25 |
| Maximum charging power | `max kW ÷ 10` | 20 |

The final total is capped at 100.

---

## 10.6 `corridor_freight_risk_score`

The corridor risk score combines event pressure and schedule pressure.

```text
corridor_freight_risk_score
    = latest_event_risk_score × 0.55
    + schedule_pressure_score × 0.45
```

The result is capped at 100.

### Why the weights differ

Current event pressure receives 55 percent because it represents the latest disruption surface.

Schedule pressure receives 45 percent because upcoming and recurring timing conditions remain essential for planning but should not completely override current road conditions.

The weights are project-defined business rules and can be recalibrated after validation with operational users.

---

## 10.7 `risk_support_gap_score`

This measures how much corridor risk remains uncovered by visible support.

```text
risk_support_gap_score
    = max(
        0,
        corridor_freight_risk_score - support_shield_score
      )
```

### Interpretation

| Result | Meaning |
|---:|---|
| 0 | Visible support is equal to or greater than the calculated risk score |
| Positive value | Calculated risk exceeds visible support strength |
| Larger positive value | Greater uncovered pressure under the project rules |

A value of 0 does not mean the road is risk free. It means there is no positive gap between these two project indexes.

---

## 10.8 `support_surplus_score`

The support surplus is calculated as:

```text
support_surplus_score
    = clamp between 0 and 100 of:
      support_shield_score
      - corridor_freight_risk_score × 0.65
```

This identifies roads where visible support substantially exceeds a reduced share of calculated corridor risk.

---

# 11. Corridor Profiles

## 11.1 `corridor_risk_support_profile`

| Risk and support condition | Profile |
|---|---|
| Risk at least 80 and support below 50 | `critical_risk_low_support` |
| Risk at least 80 | `critical_risk_supported` |
| Risk at least 65 and support below 45 | `high_risk_low_support` |
| Risk at least 65 | `high_risk_supported` |
| Risk at least 45 and support below 35 | `medium_risk_low_support` |
| Risk at least 45 | `medium_risk_supported` |
| Risk below 45 and support at least 70 | `low_risk_strong_support` |
| Otherwise | `low_risk_basic_support` |

This profile separates high pressure from low support rather than treating them as one concept.

---

## 11.2 `dominant_risk_driver`

The dominant driver uses a priority hierarchy.

| First matching condition | Driver |
|---|---|
| Critical or full-closure signals exist | `closure_criticality` |
| Critical roadwork windows, high roadworks, or width restrictions exist | `roadwork_pressure` |
| Immediate or high-attention events exist | `active_event_pressure` |
| Night or cross-midnight windows exist | `night_schedule_pressure` |
| Risk exists but no same-road support assets exist | `same_corridor_support_gap` |
| Roadwork count is at least closure count and is above zero | `roadwork_density` |
| Otherwise | `mixed_or_low_pressure` |

---

## 11.3 `support_profile`

| Condition | Profile |
|---|---|
| No support assets | `no_support_assets_detected` |
| Support locations exist but no capacity signal | `support_locations_without_capacity_signal` |
| At least 300 lorry spaces and 40 charging points | `strong_parking_and_charging_support` |
| At least 200 lorry spaces | `strong_lorry_parking_support` |
| At least 30 charging points | `strong_charging_support` |
| At least 80 lorry spaces or 12 charging points | `moderate_support` |
| Otherwise | `limited_support` |

---

# 12. Dispatcher Corridor Actions

## `dispatcher_corridor_action`

The corridor action is a rule-based planning category.

### Tier 1

```text
Tier 1 - immediate dispatcher review
```

Assigned where any of the following applies:

- Corridor risk is at least 80
- A critical closure event exists
- A mainline full closure exists
- A both-direction full closure exists
- Corridor risk is at least 65 and the risk-support gap is at least 45

### Tier 2

```text
Tier 2 - route buffer or detour planning
```

Assigned where Tier 1 did not apply and any of the following applies:

- Corridor risk is at least 65
- Corridor risk is at least 45 and the gap is at least 35
- An immediate-attention event exists
- At least five high-attention events exist
- At least five critical closure windows exist
- At least ten critical roadwork windows exist

### Tier 3

```text
Tier 3 - monitor corridor
```

Assigned where Tiers 1 and 2 did not apply and any of the following applies:

- Corridor risk is at least 45
- At least ten night windows exist
- At least twenty-five upcoming windows exist

### Tier 4

```text
Tier 4 - normal monitoring
```

Assigned when none of the higher-priority rules apply.

### Interpretation

The tiers define review priority within this application. They do not represent legal road classifications, official government risk levels, or automatic dispatch instructions.

---

# 13. Ranking Logic

## Corridor risk rank

Roads are ranked using:

1. Corridor freight risk score, descending
2. Risk-support gap score, descending
3. Total risk-event count, descending

The SQL uses `dense_rank`, so roads with equal values can share a rank.

## Risk-support gap rank

Roads are ranked using:

1. Risk-support gap score, descending
2. Corridor freight risk score, descending

This distinguishes the riskiest road from the road with the largest support shortfall.

---

# 14. Map Business Logic

### Mart

```text
mart_map_layers_latest
```

The map mart converts event-surface objects into display-ready layers.

### Geometry modes

| Object | Preferred geometry |
|---|---|
| Closure | Path geometry |
| Roadwork | Path geometry |
| Warning with valid LineString | Path geometry |
| Warning without route geometry | Point geometry |
| Lorry parking | Point geometry |
| Charging station | Point geometry |

### Main layer types

```text
closure_path
roadwork_path
warning_path
warning_point
lorry_parking_point
charging_station_point
```

### Default visibility

Objects are visible by default where they meet rules such as:

- Closures are shown
- Warnings with enhanced freight relevance of at least 55 are shown
- Roadworks with enhanced freight relevance of at least 60 are shown
- Roadworks of at least 25 km are shown

Support assets remain available as optional layers.

### Map priority

Map priority is separate from the analytical indexes. It controls drawing order and visual emphasis.

For example, critical closures receive a higher map priority than support points so that the main risks remain visible.

### Geometry validation

Map objects are retained only where a map payload exists and the location passes the project’s Germany coordinate validation.

---

# 15. Executive Overview Logic

### Mart

```text
mart_dashboard_overview_latest
```

### Grain

One row for the latest network overview.

The overview mart aggregates the corridor, event, and schedule-window marts into application KPIs such as:

```text
total corridors
total risk events
total support assets
total roadworks
total closures
total warnings
total lorry parking locations
total charging locations
total lorry parking spaces
total charging points
critical and high windows
night windows
cross-midnight windows
Tier 1 to Tier 4 corridor counts
top-risk corridor
top-gap corridor
top roadwork corridor
top closure corridor
```

The overview mart does not create a new risk formula. It summarises the existing object, window, and corridor logic.

---

# 16. How the Indexes Are Used

| Index or field | Main use |
|---|---|
| `freight_relevance_score` | Base importance of one risk event |
| `enhanced_freight_relevance_score` | Corrected importance for long or constrained roadworks |
| `support_value_score` | Usefulness of one support asset |
| `decision_score_bucket` | Readable object-level score category |
| `dispatcher_action_bucket` | Object-level attention category |
| `operational_priority_score` | Sorting mixed risk and support objects |
| `planning_horizon_bucket` | Time-to-relevance classification |
| `freight_window_pressure_score` | Pressure from one schedule window |
| `window_pressure_bucket` | Readable window-pressure category |
| `dispatcher_planning_action` | Window-level planning language |
| `latest_event_risk_score` | Latest event pressure for one road |
| `schedule_pressure_score` | Timing pressure for one road |
| `support_shield_score` | Combined visible support for one road |
| `lorry_parking_shield_score` | Parking-specific road support |
| `charging_readiness_score` | Charging-specific road support |
| `corridor_freight_risk_score` | Combined road-level event and timing risk |
| `risk_support_gap_score` | Road risk remaining above visible support |
| `support_surplus_score` | Visible support above a reduced risk requirement |
| `dispatcher_corridor_action` | Road-level review priority |
| `corridor_risk_rank` | Relative corridor ranking by risk |
| `risk_support_gap_rank` | Relative corridor ranking by support shortfall |

---

# 17. Worked Examples

## Example A: Narrow active roadwork

Assume a roadwork has:

```text
blocked = false
width limit = 3.50 m
speed limit = 80 km/h
length = 3 km
future = false
```

The roadwork freight relevance uses the width rule:

```text
freight_relevance_score = 65
```

The event is placed in:

```text
medium_decision_pressure
monitor_closely
```

The exact action bucket is based on the implemented threshold of 45 to 69.

---

## Example B: Heavy-goods warning

Assume a warning is marked as a heavy-goods restriction.

```text
freight_relevance_score = 95
decision_score_bucket = critical_decision_pressure
dispatcher_action_bucket = immediate_attention
operational_priority_score = 1095
```

This causes the warning to appear near the top of mixed object lists.

---

## Example C: Strong lorry-parking asset

Assume a parking location has:

```text
55 lorry spaces
Toilet
Shower
Fuel station
Restaurant
```

The base is 90, and the facility bonuses exceed the remaining available range.

```text
support_value_score = 100
```

The asset is classified as:

```text
strong_support_shield
strong_support_asset
```

---

## Example D: Near-term overnight closure window

Assume a connection closure:

```text
base closure score = 65
next 72 hours = +16
night window = +10
crosses midnight = +8
recurring = +6
```

```text
raw score = 105
freight_window_pressure_score = 100
window_pressure_bucket = critical_window_pressure
```

Where the window is not a long-term project, the action becomes:

```text
Immediate route planning review
```

---

## Example E: Risk-support gap

Assume a corridor has:

```text
latest_event_risk_score = 80
schedule_pressure_score = 60
support_shield_score = 35
```

Corridor risk:

```text
80 × 0.55 + 60 × 0.45
= 44 + 27
= 71
```

Gap:

```text
max(0, 71 - 35) = 36
```

The corridor has a positive uncovered-pressure gap of 36 under the project rules.

---

# 18. Interpretation Rules

When explaining the indexes, use the following language.

### Correct

```text
The corridor has a high rule-based freight risk score.

The window creates high planning pressure under the selected rules.

The road has limited visible support compared with its disruption pressure.

The route is recommended under the selected scoring preference.
```

### Avoid

```text
The corridor has an 80 percent chance of failure.

The score predicts a 60-minute delay.

The support score guarantees parking availability.

The route is legally suitable for every truck.

The route is objectively the best route.
```

---

# 19. Limitations and Bias

## Rule-based thresholds

The values and thresholds are project-defined. They reflect practical freight-planning reasoning but have not been calibrated against a commercial fleet’s historical delivery outcomes.

## No predictive modelling

The indexes describe current and upcoming source conditions. They do not predict future congestion, travel time, accident probability, or delivery failure.

## Source completeness

The output depends on the fields returned by the Autobahn API. Missing, inconsistent, or delayed source records can affect classifications and scores.

## Warning timing

Warnings often lack a clean end timestamp. Their latest-snapshot representation should be interpreted carefully.

## Support availability

Parking and charging records show visible infrastructure, not current occupancy or operating status.

## Same-road support assumption

Corridor support compares assets associated with the same `road_id`. It does not prove that every support asset is immediately reachable from every disruption on that road.

## Additive corridor pressure

Road-level scores use capped additive components. Roads with many objects may reach high values even when some objects are geographically separated.

## Weight subjectivity

The 55 percent event and 45 percent schedule weighting is a transparent project choice. Different logistics organisations may use different weights.

## Route suitability

Route-level comparisons in Streamlit depend on candidate route geometry, route-buffer settings, selected planning dates, and application preferences. They are decision-support outputs, not commercial truck-navigation instructions.

---

# 20. Recalibration Strategy

In a production environment, the scoring rules should be reviewed with operational users and validated against outcomes such as:

```text
actual travel time
late-delivery frequency
detour frequency
missed delivery windows
parking availability
charging downtime
driver feedback
dispatch overrides
```

Possible future improvements include:

1. Store the thresholds in configuration tables instead of hard-coded SQL.
2. Version each scoring framework.
3. Add effective dates to score versions.
4. Compare score bands with observed operational outcomes.
5. Allow user-specific weighting by fleet or vehicle type.
6. Separate general freight, oversized freight, and electric-freight profiles.
7. Add occupancy or availability data where legally and technically available.
8. Track how often planners override recommended actions.

---

# 21. Data Lineage

```mermaid
flowchart TD
    A[prep_roadworks] --> F[mart_event_surface_latest]
    B[prep_warnings] --> F
    C[prep_closures] --> F
    D[prep_parking_lorry] --> F
    E[prep_charging_stations] --> F

    G[prep_roadwork_schedule_windows] --> H[mart_disruption_windows_upcoming]
    I[prep_closure_schedule_windows] --> H

    F --> J[mart_corridor_intelligence_latest]
    H --> J

    F --> K[mart_map_layers_latest]
    J --> L[mart_dashboard_overview_latest]
    F --> L
    H --> L

    K --> M[Streamlit Application]
    L --> M
    J --> M
    F --> M
    H --> M
```

---

# Summary

The project’s business logic converts heterogeneous Autobahn objects into three connected forms of intelligence:

```text
Event pressure
    measures the freight relevance of roadworks, warnings, and closures

Time-window pressure
    measures when disruption matters and how operationally complex it is

Support shield
    measures visible lorry-parking and charging support
```

At object level, the project calculates freight relevance, support value, readable score buckets, attention categories, and sorting priority.

At window level, it combines disruption severity, planning urgency, and timing complexity.

At corridor level, it combines latest-event pressure and schedule pressure, compares them with visible support, and assigns corridor actions and rankings.

The indexes are transparent, reproducible, and explainable. They are designed to support human planning decisions, not replace operational judgement, legal routing tools, or commercial navigation systems.
