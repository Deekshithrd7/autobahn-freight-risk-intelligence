# Streamlit Application

## 1. Purpouse

This document explains the Streamlit application built for the Autobahn Freight Risk Intelligence project.

The Streamlit app is the final user-facing layer of the project. It takes the transformed dbt mart tables and turns them into an interactive decision-support interface for freight-related Autobahn planning.

The goal of the application is not to replace a commercial navigation system. The goal is to help users explore:

- Where freight-relevant disruptions exist
- Which Autobahn corridors carry higher operational pressure
- When planned disruption windows matter
- Whether visible support infrastructure is available
- How selected route options compare under rule-based scoring
- Which events, windows, and support assets need closer review

The application is designed as a Freight Risk Command Centre.

It converts technical data outputs into a clearer planning view for logistics managers, transport planners, dispatchers, analysts, and project reviewers.

---

## 2. Application Role in the Project

The full project pipeline is:

    Autobahn API
        ↓
    Airflow snapshot collection
        ↓
    PostgreSQL raw storage
        ↓
    dbt staging and preparation models
        ↓
    dbt mart models
        ↓
    Streamlit application

The Streamlit application sits at the end of this pipeline.

Its role is to present the final business-ready data in an interactive way.

The application does not directly call the Autobahn API. It reads from the PostgreSQL database after the Airflow and dbt pipeline has already collected, cleaned, transformed, and modelled the data.

This separation is important because the app remains focused on analysis and decision support, while ingestion and transformation are handled by Airflow and dbt.

---

## 3. Main Application File

The final Streamlit application file is:

    streamlit_app/app.py

The deployed Docker container runs:

    streamlit run app.py

A saved backup of the final application version was also created during the project cleanup process.

The active application file is still:

    app.py

This is the file that should be modified when improving the Streamlit application.

---

## 4. Application Deployment Method

The Streamlit app is deployed using Docker on the project server.

The container name is:

    autobahn-streamlit

The application runs on port:

    8501

When the container is running, the app can be opened through:

    http://localhost:8501

or through the server and tunnel configuration used during development.

The Docker container is configured to connect to the local PostgreSQL database and read the final mart tables.

---

## 5. Environment Variables Used by the App

The Docker run command provides database connection details through environment variables.

The main environment variables are:

| Variable | Purpose |
|---|---|
| `POSTGRES_HOST` | Host where PostgreSQL is running |
| `POSTGRES_PORT` | PostgreSQL port |
| `POSTGRES_DB` | Database name |
| `POSTGRES_USER` | Database user |
| `POSTGRES_PASSWORD` | Database password |

In the local Docker deployment, these values point to the PostgreSQL instance used by the Airflow and dbt pipeline.

The application therefore reads the same database that stores the collected Autobahn data and dbt mart outputs.

---

## 6. Main Data Sources Used by the Application

The Streamlit app reads from the final dbt marts.

The most important marts are:

| Mart | Purpose in the application |
|---|---|
| `mart_dashboard_overview_latest` | Powers high-level KPI cards and executive summary values |
| `mart_corridor_intelligence_latest` | Powers road-level risk, support, ranking, and corridor comparison views |
| `mart_event_surface_latest` | Powers event-level maps, tables, tooltips, and object drilldowns |
| `mart_disruption_windows_upcoming` | Powers planning-window views, heatmaps, timing filters, and schedule pressure logic |
| `mart_map_layers_latest` | Powers map-ready geometry and display logic |

The application does not display raw API records directly as the main user experience.

Instead, it uses prepared marts that already contain business logic, scoring, categories, and readable labels.

---

## 7. Why Mart Tables Are Used Instead of Raw Tables

The raw API data is stored as JSON and is not easy for a planner to use directly.

Raw records may contain:

- Nested JSON fields
- German description text
- Mixed object types
- Different endpoint structures
- Inconsistent timing information
- Point and line geometries
- Start dates and project end dates that need interpretation
- Parking and charging details embedded inside descriptions

The dbt marts solve this by converting the raw records into structured analytical tables.

The Streamlit app then reads these marts to provide a clean interface.

This keeps the application faster, simpler, and easier to explain.

---

## 8. Application Design Philosophy

The Streamlit app was designed around three principles.

### 8.1 Decision support instead of raw data browsing

The app does not simply show tables of road events.

It translates the data into planning questions such as:

- Which roads need attention?
- Which disruptions are important?
- Which time windows matter soon?
- Which route option has higher pressure?
- Where is support infrastructure visible?

### 8.2 Transparent rule-based scoring

The app uses rule-based indexes such as:

- Freight relevance score
- Window pressure score
- Support value score
- Corridor risk score
- Risk-support gap score

These scores are explained as planning indicators.

They are not presented as predictions, probabilities, or official severity ratings.

### 8.3 Presentation-friendly structure

The app is designed to be understandable during a live project demo.

The pages are organised to tell a clear story:

1. Network-wide situation
2. Road-specific intelligence
3. Route-level decision support
4. Methodology and limitations

This structure helps the audience understand both the business value and the technical implementation.

---

## 9. Application Page Structure

The final application is organised into four main pages:

1. Network Overview
2. Road Intelligence
3. Route Command Centre
4. Methodology

Each page has a different purpose.

| Page | Main question answered |
|---|---|
| Network Overview | What is the current Autobahn freight-risk situation across Germany? |
| Road Intelligence | What is happening on a selected Autobahn road? |
| Route Command Centre | How does a selected freight route perform under disruption and support conditions? |
| Methodology | How was the system built and how should the scores be interpreted? |

---

## 10. Network Overview Page

### 10.1 Purpose

The Network Overview page is the executive landing page of the application.

It gives a high-level view of the current freight-risk situation across the Autobahn network.

This page is designed for users who want to quickly understand the overall state of the network before going into road or route details.

### 10.2 Main questions answered

The Network Overview page answers:

- How many risk events exist in the latest processed data?
- How many roadworks, closures, and warnings are visible?
- How many support assets are available?
- How many lorry parking and charging locations are captured?
- How many upcoming disruption windows exist?
- Which roads appear most risky?
- Which corridors have higher risk compared with support?
- Which roads need immediate dispatcher review?

### 10.3 Main KPI Cards

The Network Overview includes KPI cards such as:

| KPI | Meaning |
|---|---|
| Total corridors | Number of Autobahn roads represented in the latest mart |
| Latest objects | Total latest risk and support objects |
| Risk events | Combined roadworks, warnings, and closures |
| Support assets | Combined lorry parking and charging locations |
| Roadworks | Latest roadwork events |
| Closures | Latest closure events |
| Warnings | Latest warning events |
| Lorry parking locations | Visible lorry parking support points |
| Charging locations | Visible electric charging support points |
| Upcoming windows | Planned roadwork and closure windows |
| Night windows | Windows happening during night periods |
| Cross-midnight windows | Windows crossing from one day into the next |
| Tier 1 corridors | Corridors requiring immediate dispatcher review under the project rules |

These cards allow the user to understand the current scale of the dataset and the main operational pressure areas.

### 10.4 Corridor Ranking

The Network Overview also ranks roads by operational relevance.

Examples of ranking views include:

- Top corridors by freight risk
- Top corridors by support gap
- Top roads by roadworks
- Top roads by closures
- Top roads by upcoming windows
- Top roads by night disruption windows

The purpose is not only to show which roads have many events.

The purpose is to identify where the combination of risk, timing, and support context creates planning pressure.

### 10.5 Risk and Support Mix

The page includes visual summaries of risk and support composition.

Risk mix can include:

- Roadworks
- Closures
- Warnings

Support mix can include:

- Lorry parking
- Charging stations

This gives a fast overview of whether the network is dominated by construction activity, closure pressure, warning activity, or infrastructure support.

### 10.6 How to Read This Page

The Network Overview should be interpreted as a high-level summary.

It is useful for identifying which roads deserve deeper review, but it does not replace detailed route or object analysis.

A high value on this page means that a corridor is important within the project’s scoring framework.

It does not mean that all traffic on that road is blocked or unsafe.

---

## 11. Road Intelligence Page

### 11.1 Purpose

The Road Intelligence page allows the user to focus on one selected Autobahn road.

Instead of looking at the entire German Autobahn network, the user can select a road such as A1, A3, A7, or A9.

The page then shows the risk events, support assets, schedule windows, and planning indicators related to that road.

### 11.2 Main questions answered

The Road Intelligence page answers:

- What is happening on this specific Autobahn road?
- How many roadworks, closures, and warnings are visible?
- What type of disruptions are present?
- Are there upcoming disruption windows?
- Are there night or cross-midnight windows?
- What is the corridor risk level?
- How strong is visible support infrastructure on this road?
- Is there a support gap?
- What dispatcher action category does this road receive?

### 11.3 Road Filter

The main interaction on this page is the road filter.

The user selects one Autobahn road, and the page updates dynamically.

This filter makes the page useful for a planner or analyst who is responsible for a specific corridor.

The road filter is intentionally placed near the top of the page so that the user understands that all charts and cards below depend on the selected road.

### 11.4 Road-Level KPI Cards

The page includes KPI cards for the selected road, such as:

| KPI | Meaning |
|---|---|
| Total risk events | Number of roadworks, warnings, and closures on the selected road |
| Roadworks | Roadwork events on the selected road |
| Closures | Closure events on the selected road |
| Warnings | Warning events on the selected road |
| Support assets | Parking and charging assets on the selected road |
| Upcoming windows | Planned roadwork or closure windows |
| Night windows | Windows occurring at night |
| Cross-midnight windows | Windows running from one day into the next |
| Freight risk index | Combined road-level risk signal |
| Support shield index | Visible support strength |
| Risk-support gap | Risk not matched by visible support |

The score labels are designed to help users understand the condition of the selected road quickly.

### 11.5 Road-Level Risk View

The page shows the distribution of risk events for the selected road.

This helps users understand whether the road is mainly affected by:

- Roadworks
- Closures
- Warnings
- Critical closures
- Width-restricted roadworks
- Speed-restricted roadworks
- Heavy-goods restrictions
- High-pressure schedule windows

This is important because different disruption types require different planning responses.

A road with many roadworks may need buffer-time planning.

A road with mainline closures may require route review.

A road with warnings may need closer monitoring near the dispatch time.

### 11.6 Road-Level Support View

The support section shows visible infrastructure on the selected road.

Support can include:

- Lorry parking locations
- Number of lorry parking spaces
- Charging station locations
- Charging point count
- Maximum charging power
- Strong support assets

This helps the user understand whether the road has useful support context for freight movement.

Support does not remove the disruption, but it helps planners understand rest-stop and charging possibilities along the road.

### 11.7 Upcoming Window View

The Road Intelligence page also uses schedule-window data.

It can show:

- Active windows
- Next 24-hour windows
- Next 72-hour windows
- Next 7-day windows
- Next 14-day windows
- Next 30-day windows
- Future beyond 30 days
- Night windows
- Recurring windows
- Cross-midnight windows

This is one of the most important parts of the app because freight planning is time-sensitive.

A disruption that is active tonight is more important for immediate planning than a project window starting months later.

### 11.8 Event and Window Tables

The Road Intelligence page may include detailed tables for selected events and windows.

These tables allow the user to inspect:

- Object type
- Road ID
- Category
- Severity bucket
- Score
- Planning action
- Start time
- End time
- Planning horizon
- Tooltip text

The tables are not the main story of the app, but they are useful for transparency.

They allow a reviewer to trace the visual indicators back to the underlying records.

### 11.9 How to Read This Page

The Road Intelligence page should be interpreted as a corridor-level review.

The road-level indexes are rule-based indicators.

A high risk score means the selected road has stronger disruption pressure under the project rules.

A high support score means the road has stronger visible parking or charging support.

The risk-support gap compares these two signals, but it does not mean that support infrastructure physically removes a road disruption.

---

## 12. Route Command Centre Page

### 12.1 Purpose

The Route Command Centre is the most interactive and operational page of the application.

It allows the user to compare selected freight route options using Autobahn disruption and support intelligence.

The page is designed around the question:

Can this route be planned safely, and is there a better route option under the selected scoring rules?

The route page does not claim to generate official truck routes.

Instead, it evaluates candidate route geometries against the Autobahn risk and support data available in the project.

### 12.2 Main questions answered

The Route Command Centre answers:

- Which route option is recommended under the selected settings?
- What Autobahns does the route use?
- How many relevant risk objects are close to the route?
- How many support assets are close to the route?
- Are there major red flags on the route?
- Are there critical or high-pressure windows?
- Does the route have visible lorry parking and charging support?
- Does an alternative route reduce risk enough to justify extra distance?
- Which route has the better trade-off between distance, risk, timing, and support?

### 12.3 Route Controls

The route page includes user controls such as:

| Control | Purpose |
|---|---|
| Origin | Starting city or point for route evaluation |
| Destination | Destination city or point |
| Planning date range | Dates used to filter relevant schedule windows |
| Operating time | Time range used to evaluate overlap with disruption windows |
| Weekday selection | Weekdays used to identify recurring-window relevance |
| Route buffer | Distance around selected route used to match nearby events |
| Route preference | User priority, such as balanced, shortest, lowest disruption, or strongest support |
| Maximum acceptable extra distance | Limit for how much longer an alternative route may be |

These controls allow the user to test different planning scenarios.

### 12.4 Route Buffer

The route buffer defines how far from the route path the app should look for relevant events and support assets.

The preferred label is:

    Route buffer around selected route (km)

This is not road width.

It is a spatial matching distance used to decide which objects are near enough to the selected route to be included in the route analysis.

Example:

    If the route buffer is 5 km, the app includes relevant events and support assets within 5 km of the route geometry.

A larger buffer includes more objects.

A smaller buffer makes the analysis stricter.

### 12.5 Maximum Acceptable Extra Distance

The preferred label is:

    Maximum acceptable extra distance (%)

This setting controls how much longer an alternative route is allowed to be compared with the shortest or base route.

Example:

    If the base route is 500 km and the limit is 10%, an alternative route may be up to 550 km.

This prevents the app from recommending a route that avoids disruptions but becomes unrealistically long.

### 12.6 Route Recommendation Logic

The route recommendation is rule-based.

It can consider:

- Distance
- Number of route risk objects
- Closure pressure
- Roadwork pressure
- Warning pressure
- High or critical schedule windows
- Night or cross-midnight windows
- Support assets along the route
- Lorry parking support
- Charging support
- User-selected route preference
- Maximum acceptable extra distance

The output should be interpreted as:

    Recommended route under the selected scoring rules

It should not be described as:

    The officially best route

or:

    The legally approved truck route

### 12.7 Route Recommendation Headline

The Route Command Centre includes a headline summary explaining the selected route decision.

A good recommendation explanation should include:

- Which route is currently selected
- Why it was selected
- Whether it balances distance, risk, and support
- Whether the alternative route is meaningfully better or not

Example interpretation:

    The fastest route remains recommended because the alternative route adds distance without enough risk reduction.

Another possible interpretation:

    The alternate route is recommended because it reduces critical disruption windows while staying within the accepted extra-distance limit.

The purpose is to explain the route decision in human language.

### 12.8 Route KPI Cards

The route page includes KPI cards such as:

| KPI | Meaning |
|---|---|
| Route distance | Approximate distance of the selected route |
| Extra distance | Difference from the shortest or base route |
| Route risk objects | Risk events near the selected route |
| Support assets | Parking and charging support assets near the route |
| Closure red flags | Closure-related objects near the route |
| Width restrictions | Roadworks with narrow width signals |
| Speed restrictions | Roadworks with low speed signals |
| Heavy-goods restrictions | Warning records with heavy-goods relevance |
| Critical windows | High-priority disruption windows affecting the selected planning period |
| Night windows | Night disruption windows near the route |
| Cross-midnight windows | Windows crossing into the next day |
| Route suitability index | Rule-based route comparison score |

These cards provide a quick summary before the user inspects the map and tables.

### 12.9 Route Red Flag Summary

The Route Red Flag Summary highlights operational issues that matter most for freight planning.

Important red flags include:

- Full closure on or near the route
- Mainline closure on or near the route
- Entry or exit access closure
- Connection closure
- Heavy-goods restriction warning
- Width-restricted roadwork
- Speed-restricted roadwork
- Critical or high-pressure disruption window
- Night window
- Cross-midnight window
- Weak support along the selected route

This section is important because it converts raw counts into meaningful planning risks.

A planner does not only need to know that there are many objects.

The planner needs to know which objects can affect route movement, schedule reliability, rest planning, or vehicle suitability.

### 12.10 Route Map

The route map is one of the main visual features of the app.

It can display:

- Selected route geometry
- Alternative route geometry
- Roadwork paths
- Closure paths
- Warning points or paths
- Lorry parking points
- Charging station points
- Route labels
- Risk markers
- Support markers

Where line geometry is available, the app uses path-based display instead of only point markers.

This is important because a roadwork or closure may affect a section of road rather than one exact point.

### 12.11 Autobahn Road Labels

The route page can show the Autobahns used by the selected route.

Example:

    Autobahns used: A10 → A9 → A99

This helps users quickly understand which corridors are involved in the route.

It also makes route comparison easier because the user can see whether an alternative route uses different Autobahn corridors.

### 12.12 Alternative Route Comparison

The route page compares the recommended route with an alternative route.

The comparison should focus on meaningful trade-offs.

| Comparison area | Meaning |
|---|---|
| Distance difference | How much longer or shorter the alternative is |
| Risk objects | Whether the alternative has fewer or more disruptions |
| Critical windows | Whether the alternative avoids important planned windows |
| Support assets | Whether the alternative has stronger or weaker support |
| Closure pressure | Whether the alternative avoids closure-heavy corridors |
| Roadwork pressure | Whether the alternative reduces construction exposure |
| Charging support | Whether the alternative improves EV support availability |
| Lorry parking support | Whether the alternative improves truck parking context |

The route comparison should not show many random candidate routes.

A simple recommended route and one meaningful alternate route are easier to explain and more useful for a project demo.

### 12.13 Route Change Summary

A useful route comparison should explain what changes when switching routes.

Example:

    Compared with the recommended route, the alternate route:
    - Adds 7.2% distance
    - Reduces width-restricted roadworks by 3
    - Reduces high-pressure windows by 5
    - Loses 2 strong charging stops
    - Switches from A9 to A7 for the middle corridor

This type of explanation is stronger than only showing a score.

It helps the user understand why a route was recommended or rejected.

### 12.14 Hour-Level Route Risk Heatmap

The route page includes an hour-level route risk heatmap.

The heatmap shows how disruption-window pressure changes across selected planning dates and hours of the day.

The x-axis represents:

    Hour of day

The y-axis represents:

    Planning date

The colour represents:

    Window pressure load

### 12.15 Window Pressure Load Explanation

The heatmap does not show one individual 0-to-100 score.

It shows accumulated pressure.

The application groups relevant disruption windows by date and hour, then adds their individual window pressure scores.

    Window pressure load =
    sum of freight_window_pressure_score for all relevant windows active in that hour

This is why the value can appear in the hundreds or thousands.

Example:

    80 active windows × average score of 75 = 6,000 pressure load

A heatmap value of 7,400 does not mean 7,400 percent risk.

It means many disruption windows are active or relevant during that hour.

The heatmap is useful for comparing which hours or dates carry more route pressure.

### 12.16 Weekday and Operating-Time Context

The route page also includes timing context cards such as:

| Card | Meaning |
|---|---|
| Operating-time matches | Windows overlapping the selected operating time |
| Weekday matches | Windows active on selected weekdays |
| Night windows | Windows happening at night |
| Cross-midnight | Windows continuing into the next day |

These cards help the user understand whether the selected route is affected during the planned dispatch period.

This matters because a disruption window may exist in the database but may not overlap with the planned operating date or time.

### 12.17 Support Along the Route

The route page includes support context along the selected route.

Support can include:

- Lorry parking locations
- Lorry parking spaces
- Toilets
- Showers
- Fuel stations
- Restaurants
- DocStop
- Charging stations
- Charging points
- Maximum charging power
- DC connectors
- Fast or ultra-fast charging

This helps users understand whether a route has visible freight-support infrastructure nearby.

The app does not guarantee real-time parking or charger availability.

It only shows support infrastructure captured and processed from the Autobahn API data.

### 12.18 Route Object Drilldown

The route page may include drilldown tables for:

- Route risk objects
- Route support assets
- Priority disruption windows
- Closure details
- Roadwork details
- Warning details

These tables help the user verify the map and summary metrics.

They also make the app more transparent because the user can inspect the underlying objects used in the route calculation.

### 12.19 How to Read This Page

The Route Command Centre should be interpreted as a rule-based planning assistant.

It helps compare route options using disruption, timing, distance, and support context.

The route recommendation is not an official navigation instruction.

It is a project-defined decision-support result based on the available data and selected settings.

---

## 13. Methodology Page

### 13.1 Purpose

The Methodology page explains how the application was built and how the outputs should be interpreted.

This page is important for trust.

It helps reviewers understand that the app is not just a dashboard but the final layer of a full data pipeline.

### 13.2 Main topics covered

The Methodology page should explain:

- Data source
- Airflow collection
- PostgreSQL raw storage
- dbt staging and transformation
- Final marts
- Business logic
- Scoring framework
- Streamlit interface
- Route comparison logic
- Limitations
- Correct interpretation of indexes

### 13.3 Data Pipeline Explanation

The methodology page should show the pipeline:

    Autobahn API
        ↓
    Airflow DAGs
        ↓
    PostgreSQL raw tables
        ↓
    dbt staging models
        ↓
    dbt preparation models
        ↓
    dbt marts
        ↓
    Streamlit app

This makes the project understandable as an end-to-end data product.

### 13.4 Metric Dictionary

The Methodology page should include a metric dictionary.

Important fields include:

| Metric | Meaning |
|---|---|
| `freight_relevance_score` | Object-level importance of a risk event |
| `support_value_score` | Object-level usefulness of a support asset |
| `decision_score_bucket` | Readable label for object score |
| `dispatcher_action_bucket` | Action category for reviewing an object |
| `freight_window_pressure_score` | Timing pressure of a disruption window |
| `window_pressure_bucket` | Readable window-pressure label |
| `planning_horizon_bucket` | Planning time range such as next 24 hours or next 7 days |
| `latest_event_risk_score` | Current event pressure on a road |
| `schedule_pressure_score` | Upcoming timing pressure on a road |
| `support_shield_score` | Visible support strength on a road |
| `corridor_freight_risk_score` | Combined corridor risk index |
| `risk_support_gap_score` | Corridor pressure not matched by visible support |
| `dispatcher_corridor_action` | Corridor-level planning tier |

### 13.5 Score Interpretation

The Methodology page should clearly state:

    The scores are rule-based indexes.
    They are not percentages.
    They are not predictions.
    They are not official authority ratings.
    They are not legal route decisions.

This explanation prevents confusion when values reach 100 or when accumulated values such as window pressure load exceed 100.

### 13.6 Limitations

The Methodology page should include limitations such as:

- The system depends on Autobahn API availability
- API records may have missing fields
- Warning records may not have clean end times
- Support infrastructure does not guarantee live availability
- Same-corridor support is not always physically close to a specific disruption
- Route recommendations are based on project-defined rules
- The app is not a legal or commercial truck navigation system
- Scores should be validated with real logistics experts before production use

---

## 14. Application Styling

### 14.1 Visual Theme

The app uses a command-centre style visual theme.

The visual design supports the project identity:

    Freight Risk Command Centre

The theme uses a clean, professional layout suitable for presentation and dashboard use.

The main visual style includes:

- Dark dashboard background
- Clear section headings
- KPI cards
- Map-centred analysis
- Tables for transparency
- Clear labels
- Visual separation between risk and support
- Presentation-friendly spacing

### 14.2 Why the Dark Theme Was Used

The dark theme was chosen because the app represents an operational monitoring and planning interface.

It helps the dashboard feel like a command centre rather than a normal static report.

The goal was to make the app look suitable for:

- Logistics control rooms
- Dispatch planning
- Operational monitoring
- Project demonstration
- Executive overview

### 14.3 Card-Based Layout

The application uses KPI cards to summarise important values.

Cards are useful because they help users quickly scan the current situation.

Typical cards include:

- Total risk events
- Roadworks
- Closures
- Warnings
- Support assets
- Upcoming windows
- Night windows
- Tier 1 corridors
- Route risk objects
- Support assets near route
- Critical windows

Cards should always include short labels so that users can understand what the number means.

---

## 15. Application Interaction Design

### 15.1 Filters

The app uses filters to make the analysis interactive.

Important filters include:

- Road selector
- Route selector
- Planning date range
- Operating time range
- Weekday selector
- Route buffer
- Route preference
- Object type filter
- Severity filter
- Support layer filter

Filters allow the user to move from a network-wide view to a specific planning question.

### 15.2 Dynamic Updates

When a user changes a filter, the relevant charts, maps, cards, and tables update.

This is important because freight planning decisions depend on context.

For example:

- A road may look risky at network level but less risky for a specific route
- A disruption may matter next week but not today
- A route may be acceptable during daytime but problematic at night
- An alternative route may reduce risk but remove useful support assets

The app is designed to let users test these scenarios interactively.

### 15.3 Tooltips

Tooltips are used to explain individual map objects and table rows.

A good tooltip should include:

- Object type
- Road ID
- Display name
- Category
- Severity
- Timing information
- Score or bucket
- Support details where relevant

Tooltips help users understand why an object appears on the map.

---

## 16. Map Layer Logic

### 16.1 Risk Layers

Risk layers include:

- Roadworks
- Closures
- Warnings

Roadworks and closures often use path geometry when available.

Warnings may appear as points or paths depending on the geometry captured from the API.

### 16.2 Support Layers

Support layers include:

- Lorry parking
- Charging stations

These are usually shown as point locations.

They provide context for parking, rest, and charging support along roads or routes.

### 16.3 Geometry Modes

The map can show:

| Geometry mode | Used for |
|---|---|
| Path | Roadworks, closures, and warnings with route geometry |
| Point | Warnings without route geometry, lorry parking, and charging stations |

Path geometry is more useful when a disruption affects a road section.

Point geometry is useful when an object represents a single asset or location.

### 16.4 Map Priority

The map uses priority logic so that more important objects can be shown more clearly.

Higher priority is given to:

- Critical closures
- Mainline full closures
- Heavy-goods restrictions
- High-severity warnings
- Long or restricted roadworks
- Important route red flags

Support assets are still shown, but risk objects usually receive stronger visual priority.

This helps the map support planning attention rather than becoming only a location display.

---

## 17. Data Freshness in the App

The app should show data freshness information where possible.

Important freshness fields include:

- Latest snapshot time
- Latest mart load time
- Operational date
- Data-as-of timestamp

This helps users understand when the data was last collected and processed.

Freshness information is important because road events can change.

A dashboard without a timestamp can be misleading.

---

## 18. Error and Empty-State Handling

The application should handle empty results clearly.

| Situation | Expected user message |
|---|---|
| No events for selected road | No risk events found for this road in the latest processed snapshot |
| No windows in selected range | No disruption windows match the selected planning period |
| No support assets near route | No visible support assets found within the selected route buffer |
| No meaningful alternative route | No meaningful alternate route found under the current detour limit |
| Database unavailable | Unable to load data from PostgreSQL connection |
| Missing geometry | This object has no usable map geometry |

Clear empty-state messages are important because they prevent users from thinking the app is broken.

---

## 19. Performance Considerations

The application reads from mart tables instead of raw JSON tables to improve performance.

Performance is improved by:

- Pre-calculating scores in dbt
- Pre-aggregating corridor metrics
- Preparing map-ready geometry fields
- Separating event and window marts
- Using latest snapshot logic
- Using route filters before displaying detailed rows
- Avoiding raw JSON parsing inside Streamlit

This design keeps the application usable even when the raw collection tables contain many records.

---

## 20. Why Streamlit Was Used

Streamlit was selected because it is well suited for building interactive data applications quickly with Python.

It allows the project to combine:

- Data tables
- KPI cards
- Maps
- Charts
- Filters
- Route controls
- Business explanations
- Methodology notes

Streamlit also made it easier to build a portfolio-ready application that demonstrates both technical and analytical skills.

---

## 21. What the Streamlit App Demonstrates

The app demonstrates several professional capabilities.

### 21.1 Data product thinking

The app is not only a dashboard.

It is structured as a decision-support product with a clear user, problem, and workflow.

### 21.2 Business logic implementation

The app shows how technical fields can be translated into operational indicators such as:

- Event pressure
- Time-window pressure
- Support shield
- Risk-support gap
- Route suitability
- Dispatcher action

### 21.3 Geospatial analysis

The app uses road and asset locations to support map-based decision making.

It uses route geometry, point locations, path objects, and spatial filtering concepts.

### 21.4 Interactive analytics

The app allows users to change filters and planning assumptions.

This makes it more useful than a static report.

### 21.5 End-to-end pipeline integration

The app proves that the upstream pipeline works.

It connects the final user interface to:

- API collection
- PostgreSQL storage
- dbt transformations
- Mart modelling
- Docker deployment

---

## 22. Application Limitations

The app has several important limitations.

### 22.1 Not a navigation system

The application does not replace Google Maps, HERE, TomTom, a TMS, or commercial truck navigation software.

It evaluates route options using project-defined Autobahn risk and support data.

### 22.2 Not a legal routing tool

The app does not validate legal truck restrictions, bridge limits, vehicle permits, hazardous-goods rules, or official detour obligations.

### 22.3 Not a real-time control system

The app depends on the latest collected and transformed data.

It should not be treated as a live control-room system unless the full pipeline is scheduled, monitored, and refreshed reliably.

### 22.4 Support availability is not guaranteed

Parking and charging support are based on visible infrastructure records.

The app does not know whether parking spaces or charging points are free at the exact moment of travel.

### 22.5 Scores are project-defined

The scores are transparent and documented, but they are not official Autobahn authority ratings.

They should be calibrated with logistics experts before being used in production.

### 22.6 Route candidates depend on routing geometry

The Autobahn API provides road event and support data.

It does not create complete freight routes by itself.

Candidate route geometry must come from a routing source or predefined route logic.

The project then evaluates those route options using Autobahn intelligence.

---

## 23. Recommended Future Improvements

The Streamlit application can be improved in several ways.

### 23.1 Production improvements

Recommended production improvements include:

- Automated dbt refresh before app load
- App health-check endpoint
- Better database connection pooling
- Secrets management
- Error logging
- User authentication
- Role-based access
- Deployment monitoring
- Scheduled container restart policy
- CI/CD deployment pipeline

### 23.2 Data improvements

Recommended data improvements include:

- More frequent snapshots
- Historical trend storage for app views
- Event persistence tracking
- Delay-change tracking
- Window extension tracking
- API freshness monitoring
- Data quality alerting
- More detailed geospatial matching

### 23.3 Route-analysis improvements

Recommended route improvements include:

- More reliable candidate route generation
- Better route segmentation by Autobahn road
- Stronger support-gap detection along route sections
- Distance between risk events and nearest support asset
- Vehicle-profile settings
- Departure-time simulation
- Arrival-time impact logic
- Integration with external routing APIs

### 23.4 User-experience improvements

Recommended UX improvements include:

- Export route summary as PDF
- Export selected windows as CSV
- Save selected route scenarios
- Add presentation mode
- Add clearer mobile layout
- Add onboarding tooltips
- Add a searchable metric dictionary
- Add user feedback notes

---

## 24. How to Run the App Locally

From the Streamlit app folder:

    cd streamlit_app
    streamlit run app.py

The app requires access to the PostgreSQL database containing the dbt mart tables.

The required database connection settings must be available either through environment variables or inside the app configuration used during development.

---

## 25. How to Run the App with Docker

The project uses a Docker container for deployment.

A typical deployment command is:

    docker run -d \
      --name autobahn-streamlit \
      --restart unless-stopped \
      --network host \
      -e POSTGRES_HOST=localhost \
      -e POSTGRES_PORT=5432 \
      -e POSTGRES_DB= pipeline \
      -e POSTGRES_USER=airflow \
      -e POSTGRES_PASSWORD=******* \
      autobahn-streamlit-app \
      streamlit run app.py \
      --server.port=8501 \
      --server.address=0.0.0.0 \
      --server.headless=true \
      --browser.gatherUsageStats=false

The exact command may vary depending on the local repository structure and Docker image name.

---

## 26. Common Operational Commands

### 26.1 Check whether the container is running

    docker ps -a | grep autobahn-streamlit || true

### 26.2 View app logs

    docker logs --tail 80 autobahn-streamlit

### 26.3 Restart the app

    docker restart autobahn-streamlit

### 26.4 Stop the app

    docker stop autobahn-streamlit

### 26.5 Start an existing stopped app container

    docker start autobahn-streamlit

### 26.6 Rebuild the Docker image

    docker build -t autobahn-streamlit-app .

---

## 27. Refreshing App Data

The Streamlit application reads from the database.

If new data is collected by Airflow, the dbt models must also be refreshed before the app reflects the latest transformed data.

The normal refresh flow is:

    Run Airflow snapshot collection
        ↓
    Run dbt models
        ↓
    Refresh Streamlit browser

If needed, restart the container after dbt refresh:

    docker restart autobahn-streamlit

The app itself is not responsible for collecting fresh API data.

---

## 28. Relationship Between App and Documentation

This documentation explains what the application does and how it should be interpreted.

Related documentation files include:

| Document | Relationship |
|---|---|
| `01_problem_statement.md` | Explains the business problem |
| `02_users_scope_and_expectations.md` | Explains users, scope, and non-goals |
| `03_data_source_and_collection.md` | Explains Autobahn API and Airflow collection |
| `04_pipeline_architecture.md` | Explains the end-to-end architecture |
| `05_raw_and_staging_layer.md` | Explains raw and staging data models |
| `06_business_logic_and_indexes.md` | Explains the scoring and index logic |
| `07_streamlit_application.md` | Explains the application layer |
| `08_findings.md` | Summarises project findings |
| `09_data_quality_and_validation.md` | Documents validation and data quality checks |
| `10_limitations.md` | Explains limitations and risks |
| `11_reproducibility.md` | Explains how to reproduce the project |
| `12_interview_walkthrough.md` | Helps explain the project in interviews |

---

## 29. Summary

The Streamlit application is the final presentation and decision-support layer of the Autobahn Freight Risk Intelligence project.

It converts transformed dbt marts into an interactive Freight Risk Command Centre.

The app helps users explore:

- Network-level freight pressure
- Road-level disruption and support context
- Route-level risk and support trade-offs
- Timing pressure from planned disruption windows
- Rule-based scoring and dispatcher action categories

The application is intentionally transparent.

It shows not only the final scores, but also the objects, windows, maps, and explanations behind those scores.

This makes it suitable for portfolio demonstration, project evaluation, and discussion with logistics or data professionals.

The app should be understood as a rule-based analytical prototype.

It demonstrates how public Autobahn disruption and infrastructure data can be transformed into freight-oriented planning intelligence.