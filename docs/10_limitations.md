# Limitations

## 1. Purpose of This Document

This document explains the main limitations of the Autobahn Freight Risk Intelligence project.

The project is a rule-based analytical prototype that transforms public Autobahn API data into freight-oriented planning intelligence.

It demonstrates how roadworks, closures, warnings, lorry parking, charging stations, schedule windows, corridor scores, and route-level indicators can be combined into a decision-support application.

However, the project has important limitations.

This document explains what the project does not prove, what the application should not be used for, and what would be needed before using this type of system in a real operational environment.

The goal is to keep the project honest, transparent, and professionally explainable.

---

## 2. High-Level Limitation Summary

The project should be understood as:

    A freight-risk intelligence prototype

It should not be understood as:

    A production traffic control system
    A legal truck routing tool
    A live navigation product
    A guaranteed delay prediction system
    A real-time parking or charging availability system
    An official Autobahn authority rating system

The project is strongest when presented as a transparent data product that shows how public road-event and support-infrastructure data can be transformed into planning signals.

---

## 3. Scope Limitation

The project focuses on German Autobahn disruption and support data.

The main data categories are:

- Roadworks
- Closures
- Warnings
- Lorry parking locations
- Electric charging stations
- Roadwork schedule windows
- Closure schedule windows

The project does not cover every factor that affects freight transport.

Important factors outside the project scope include:

- Weather
- Fuel prices
- Toll costs
- Driver working-time rules
- Vehicle height and weight restrictions
- Hazardous goods restrictions
- Bridge load limits
- Customer delivery windows
- Warehouse loading delays
- Border delays
- Real-time traffic speeds
- Police instructions
- Temporary local detours
- Company-specific transport rules

Because of this, the app should not be treated as a complete logistics planning system.

It is a focused analytical layer for Autobahn disruption and support intelligence.

---

## 4. Data Source Limitation

The project depends on the Autobahn API.

This means the quality of the application depends on the quality, completeness, freshness, and structure of the source API data.

If the API does not provide a field, the project cannot fully reconstruct it.

If the API provides incomplete timing, missing geometry, unclear descriptions, or delayed updates, those issues can affect downstream models and the Streamlit app.

The project can clean, classify, and explain data, but it cannot guarantee that the source data is complete or perfectly accurate.

---

## 5. Public API Limitation

The Autobahn API is a public data source.

Public APIs are useful for experimentation, analysis, and transparency, but they may not provide all fields required for professional freight dispatch.

The API may not include:

- Real-time speed by vehicle type
- Truck-specific legal restrictions
- Bridge height or weight limits
- Guaranteed detour routes
- Confirmed parking occupancy
- Confirmed charging availability
- Commercial routing costs
- Driver-specific restrictions
- Transport-management system data
- Customer order data

Therefore, the project should be described as a public-data intelligence prototype rather than a complete transport-planning platform.

---

## 6. Snapshot Collection Limitation

The project uses snapshot-based collection.

This means the system collects API data at scheduled intervals and stores what was visible at those times.

Snapshot collection is useful because it creates a history of what the API returned.

However, it has limitations.

Events may appear, change, or disappear between snapshots.

If a short-lived warning appears and disappears between two collection runs, the pipeline may not capture it.

If an event changes after the latest snapshot, the app will not know until the next collection and dbt refresh.

Therefore, the app should always be interpreted with data freshness in mind.

---

## 7. Freshness Limitation

The Streamlit application reads from transformed dbt marts.

The app is only as fresh as the latest successful chain of:

    API collection
        ↓
    Raw database storage
        ↓
    dbt transformation
        ↓
    Streamlit data refresh

If Airflow collects new data but dbt is not rerun, the app may still show older mart results.

If dbt runs but the app cache is not refreshed, the user may not immediately see updated values.

If the Docker container is running but the database has not been refreshed, the app can look operational while still showing stale information.

For this reason, any production version should show a clear data-as-of timestamp.

---

## 8. Historical Start Date Limitation

Some Autobahn API records can contain old start dates.

For example, a roadwork may show a start date from years earlier.

This does not mean that the project collected historical data from that date.

It means that the latest API snapshot still contains an event whose lifecycle began in the past.

This is especially relevant for long-running roadworks or infrastructure projects.

The project handles this by separating parent events from operational schedule windows, but users should still interpret old start dates carefully.

---

## 9. Far-Future End Date Limitation

Some records can contain far-future end dates.

This may indicate:

- A long-term roadwork project
- A planned infrastructure phase
- An administrative date
- A project lifecycle end date
- An incomplete or uncertain end date

A far-future end date should not automatically be interpreted as a daily active disruption until that date.

The project uses schedule-window logic and planning-horizon buckets to improve interpretation, but far-future dates still require caution.

---

## 10. Warning Data Limitation

Warnings behave differently from roadworks and closures.

Warnings may represent more dynamic or short-term conditions, such as:

- Congestion
- Accidents
- Lane restrictions
- Broken-down vehicles
- Road damage
- Heavy-goods restrictions
- Traffic-management situations

However, warnings may not always contain clean end times.

This makes them less suitable for long-term schedule-window analysis.

In the project, warnings are mainly useful for latest-snapshot awareness and risk-event visibility.

They should not be interpreted as fully persistent disruptions unless the source data supports that interpretation.

---

## 11. Missing End-Time Limitation

Some events may have missing, unclear, or unreliable end times.

This affects:

- Duration calculation
- Planning-window classification
- Current versus future status
- Heatmap pressure calculation
- Route overlap logic
- Dispatcher action labels

The project handles missing timing data carefully, but missing time values reduce certainty.

A missing end time does not always mean the event is still active.

It only means that the end time was not clearly available in the processed data.

---

## 12. Schedule Window Limitation

Schedule windows are extracted and modelled to make disruption timing more useful.

However, schedule windows are still based on source data quality and parsing logic.

Limitations can occur when:

- Schedule text is unclear
- Recurring patterns are difficult to parse
- Time ranges are incomplete
- A window crosses midnight
- A project has multiple schedule phases
- A parent event contains general lifecycle dates but no precise operational window
- The API structure changes

The project’s schedule-window logic makes the data more useful, but it cannot guarantee perfect interpretation of every schedule pattern.

---

## 13. Night and Cross-Midnight Logic Limitation

The project flags night windows and cross-midnight windows because these are important for freight operations.

However, time-based logic can still be challenging.

For example:

    22:00 to 05:00

This window starts on one calendar day and ends on the next.

If the source data does not clearly structure the dates and times, the model must infer the correct interpretation.

The project includes logic to handle this, but users should still understand that complex timing patterns can create uncertainty.

---

## 14. Route Analysis Limitation

The Route Command Centre evaluates candidate route options using disruption and support data.

However, the project does not create official freight routes by itself.

The route analysis depends on route geometry from candidate routes or predefined routing logic.

The Autobahn API provides road events and support infrastructure. It does not provide complete commercial truck-routing output.

Therefore, the route page should be interpreted as:

    Candidate route evaluation under project-defined rules

not as:

    Official truck route generation

or:

    Legally approved navigation

---

## 15. Route Recommendation Limitation

The route recommendation is rule-based.

It may consider:

- Distance
- Risk objects
- Closure pressure
- Roadwork pressure
- Warnings
- Timing windows
- Night windows
- Cross-midnight windows
- Lorry parking support
- Charging support
- Extra-distance tolerance

However, it does not consider every real-world routing factor.

It does not validate:

- Legal truck restrictions
- Bridge height limits
- Bridge weight limits
- Hazardous goods rules
- Local delivery access
- Road toll strategy
- Company routing policy
- Customer delivery time penalties
- Driver shift rules
- Actual live traffic speeds

Therefore, the recommended route should be explained as a decision-support output, not a final operational instruction.

---

## 16. Legal Routing Limitation

The application is not a legal truck-routing tool.

It does not confirm whether a truck is legally allowed to use a road.

It does not validate:

- Vehicle weight limits
- Vehicle height restrictions
- Axle load restrictions
- Hazardous-goods permissions
- Low-emission zone rules
- Local truck bans
- Permit requirements
- Official detour obligations

For real freight operations, legal route validation must be done using official routing tools, transport-management systems, or regulatory sources.

---

## 17. Navigation Limitation

The app does not replace navigation platforms such as:

- Google Maps
- HERE
- TomTom
- Waze
- Commercial truck navigation systems
- Fleet routing software
- Transport-management systems

The project is not designed for turn-by-turn navigation.

It is designed to support analysis of Autobahn disruption and support context.

It can help users understand route risk, but it does not guide a driver in real time.

---

## 18. Real-Time Traffic Limitation

The project does not calculate live traffic speeds.

It does not estimate:

- Current travel time
- Live congestion speed
- Exact queue length
- Real-time delay in minutes
- Actual vehicle arrival time
- Live incident clearance time

Warnings may include delay-related information when available, but the project does not create a full real-time traffic model.

Therefore, the app should not be described as a live traffic prediction system.

---

## 19. Delay Prediction Limitation

The project does not predict exact delays.

A high score means that an object, window, corridor, or route has high planning relevance under the project’s rules.

It does not mean:

    This route will be delayed by exactly 20 minutes.

or:

    There is an 80 percent chance of late delivery.

The project does not use historical delivery outcomes, live speed data, or statistical delay modelling.

The scores are decision-support indexes, not delay predictions.

---

## 20. Machine Learning Limitation

The project does not use machine learning to predict traffic outcomes.

The indexes are rule-based.

This means the logic is transparent and explainable, but it is not trained on historical performance data.

The project does not learn from:

- Historical delivery delays
- Actual driver behaviour
- Past rerouting outcomes
- Live vehicle GPS traces
- Carrier performance data
- Customer delivery punctuality

A future version could add machine learning, but the current project intentionally focuses on transparent rule-based scoring.

---

## 21. Score Interpretation Limitation

Scores in the project must be interpreted carefully.

Important scores include:

- Freight relevance score
- Support value score
- Window pressure score
- Corridor freight risk score
- Support shield score
- Risk-support gap score
- Route suitability index

These scores are not percentages.

A score of `90` does not mean 90 percent probability of disruption.

A score of `100` means the object or corridor reached the maximum score allowed by the project’s rules.

The correct interpretation is:

    Higher score = higher planning relevance within this project framework

The incorrect interpretation is:

    Higher score = exact probability or official severity

---

## 22. Window Pressure Load Limitation

Window pressure load can exceed 100.

This is expected because it is an accumulated value.

The heatmap adds the pressure scores of multiple disruption windows active in the same time group.

Example:

    80 active windows
    average window pressure score 75

    80 × 75 = 6,000 window pressure load

This does not mean 6,000 percent risk.

It means many windows are contributing pressure during the selected time period.

Users must distinguish between:

- Individual 0-to-100 index scores
- Accumulated pressure-load values

---

## 23. Support Infrastructure Limitation

The project includes support infrastructure such as lorry parking and charging stations.

However, support data has important limitations.

The project can show that support infrastructure exists, but it cannot guarantee that support is available at the exact time of travel.

For lorry parking, the project does not know:

- Whether spaces are currently free
- Whether the location is temporarily closed
- Whether the parking area is full at night
- Whether access is restricted
- Whether the facility is suitable for every truck type

For charging stations, the project does not know:

- Whether charging points are currently free
- Whether chargers are working
- Whether a queue exists
- Whether a connector is compatible with a specific vehicle
- Whether payment works
- Whether charging speed is reduced

Therefore, support scores should be interpreted as visible infrastructure strength, not real-time availability.

---

## 24. Lorry Parking Limitation

Lorry parking is highly important for freight operations, but the project only evaluates visible parking information available in the processed API data.

The project does not include:

- Real-time occupancy
- Reservation availability
- Security quality beyond available facility signals
- Exact truck-type suitability
- Driver feedback
- Operational restrictions
- Parking reliability by time of day

A high lorry parking support score means the location or corridor has stronger visible support characteristics.

It does not mean that a driver will definitely find an available parking space.

---

## 25. Charging Infrastructure Limitation

Charging data is useful for understanding electric freight support context.

However, the project does not fully validate electric truck charging feasibility.

The project does not confirm:

- Vehicle compatibility
- Charging plug compatibility for each vehicle
- Real-time charger status
- Charger queue length
- Charging price
- Charging speed under actual load
- Grid availability
- Payment access
- Reservation options

A high charging readiness score means the corridor has stronger visible charging infrastructure under the project’s scoring rules.

It does not guarantee that a specific truck can successfully charge there at a specific time.

---

## 26. Same-Corridor Support Limitation

Corridor-level support is aggregated by Autobahn road ID.

This means that a road may have high support overall, but the support asset may still be far away from a specific disruption.

Example:

    A7 may have strong support overall.
    But a specific closure on A7 may still be far from the nearest parking or charging location.

Therefore, corridor-level support should be interpreted as broad road context.

For more precise planning, route-level or segment-level proximity analysis is needed.

---

## 27. Spatial Accuracy Limitation

The project uses geometry and coordinates from the source data.

Spatial limitations can occur when:

- Geometry is missing
- Geometry is simplified
- Coordinates are incomplete
- Point locations represent approximate positions
- Line geometry does not perfectly match the road section
- Coordinate order needs transformation
- A route buffer includes nearby but operationally unrelated objects

The map is useful for visual and analytical context, but it should not be treated as centimetre-level geographic precision.

---

## 28. Route Buffer Limitation

The route buffer is used to include nearby objects around a selected route.

For example, a 5 km buffer includes objects within 5 km of the route geometry.

This is a spatial matching method, not a road-width measurement.

A larger buffer may include more relevant objects, but it may also include objects that are nearby geographically but not actually affecting the selected route.

A smaller buffer may be stricter, but it may exclude relevant objects if the geometry is imperfect.

The route buffer therefore creates an analytical approximation, not a perfect operational boundary.

---

## 29. Geometry Mode Limitation

Some objects are displayed as paths, while others are displayed as points.

Path objects are useful for roadworks and closures because they may affect road sections.

Point objects are useful for support assets and warnings without usable route geometry.

However, mixed geometry types can create interpretation challenges.

A point marker does not always mean the event only affects one exact point.

A line geometry does not always show the full operational impact area.

Users should interpret the map together with event tables and tooltips.

---

## 30. Event Classification Limitation

The project classifies roadworks, warnings, and closures into business-friendly categories.

Classification improves usability, but it depends on source fields, descriptions, and parsing rules.

Some records may be difficult to classify perfectly.

For example:

- A closure description may be ambiguous
- A warning may contain multiple conditions
- A roadwork may include several restriction types
- A category may be hidden in source text
- German descriptions may require interpretation

The project uses transparent rules, but classification is not guaranteed to be perfect for every record.

---

## 31. Closure Classification Limitation

Closure classification is important because different closure types have different freight implications.

The project classifies closures into groups such as:

- Mainline closure
- Mainline full closure
- Both-directions full closure
- Entry or exit closure
- Access road closure
- Connection closure

However, closure descriptions can be complex.

A single closure may affect multiple access points or directions.

Some closures may not include enough structured detail to classify perfectly.

Therefore, closure categories should be treated as analytical classifications based on available data, not as official legal closure definitions.

---

## 32. Roadwork Classification Limitation

Roadworks can have different meanings depending on duration, location, timing, and restriction type.

The project identifies signals such as:

- Blocked roadwork
- Width restriction
- Speed restriction
- Long affected length
- Future roadwork
- Schedule-window availability
- Long-term or recurring activity

However, roadwork complexity may not be fully represented.

A roadwork record may describe a broad project, while the actual daily impact may vary by lane, direction, time, and phase.

The project improves interpretation but cannot fully replace official construction planning information.

---

## 33. Warning Classification Limitation

Warnings may contain rapidly changing information.

They can be difficult to classify because:

- Text descriptions may vary
- End times may be missing
- Some warnings may be short-lived
- Severity may not be fully structured
- Multiple conditions may appear in one record

The project classifies warnings for analytical use, but warnings should still be reviewed with caution.

They are best understood as latest-snapshot awareness indicators.

---

## 34. Aggregation Limitation

The project aggregates data at corridor level.

This is useful because it makes thousands of records easier to interpret.

However, aggregation can hide local detail.

For example:

    A corridor may have high total risk.
    But the risk may be concentrated in one section.

or:

    A corridor may have strong support.
    But support may be far from the highest-risk section.

Aggregation is useful for prioritisation, but detailed object-level or route-level review is still needed.

---

## 35. Corridor Risk Limitation

The corridor freight risk score combines latest event risk and schedule pressure.

This gives a useful road-level index.

However, corridor risk does not mean the entire Autobahn road is equally risky.

A long road such as A7 can contain many different sections with different conditions.

The corridor score is a summary indicator.

It should be used to decide which roads deserve further review, not to describe every kilometre of the road equally.

---

## 36. Risk-Support Gap Limitation

The risk-support gap compares corridor risk with visible support shield.

This is useful for identifying roads where risk is high relative to support.

However, the gap has limitations.

It does not mean that support infrastructure directly cancels risk.

For example:

    A parking location does not remove a closure.

The gap only shows whether visible support context is weak or strong compared with disruption pressure.

It is a planning context metric, not a mitigation guarantee.

---

## 37. Dispatcher Tier Limitation

Dispatcher tiers help prioritise roads.

For example:

    Tier 1 - immediate dispatcher review

This does not mean the road is impossible to use.

It means the road reached the project’s threshold for stronger review.

Dispatcher tiers are decision-support categories.

They are not automated instructions to reroute, cancel, or delay freight movement.

Human review is still required.

---

## 38. Dashboard Interpretation Limitation

Dashboards can create false confidence if users do not understand the underlying logic.

A clean visual interface can make prototype outputs look more certain than they are.

The project reduces this risk by documenting:

- Data source
- Scoring rules
- Field definitions
- Limitations
- Correct interpretation
- Non-goals

However, users must still avoid overinterpreting the dashboard.

The app should support questions, not replace operational judgement.

---

## 39. Streamlit Prototype Limitation

Streamlit is useful for building interactive data apps quickly.

However, a Streamlit prototype is not automatically production-ready.

Production systems usually require:

- Authentication
- User roles
- Strong error handling
- Monitoring
- Logging
- Load testing
- Secrets management
- CI/CD deployment
- Data freshness alerts
- Automated test coverage
- Backup and recovery procedures

The current app demonstrates the concept, but additional engineering would be needed for production use.

---

## 40. Docker Deployment Limitation

The app runs in a Docker container.

This makes deployment easier, but it still depends on:

- Correct container configuration
- Correct environment variables
- Running PostgreSQL service
- Available database tables
- Correct network settings
- Updated Docker image
- Successful dbt runs

If any of these are missing, the container may run but the app may not display current or correct data.

A running container does not automatically prove that the whole data product is fresh and healthy.

---

## 41. Database Dependency Limitation

The Streamlit app depends on PostgreSQL.

If PostgreSQL is down, unreachable, or missing the expected tables, the app cannot load properly.

Potential issues include:

- Database container stopped
- Wrong host or port
- Wrong username or password
- Missing dbt marts
- Schema name mismatch
- Stale mart tables
- Incomplete dbt run
- Connection timeout

The application should therefore include clear error messages when database access fails.

---

## 42. dbt Dependency Limitation

The final app depends on dbt marts.

If dbt models fail or are not refreshed, the app may show outdated or incomplete results.

Important dependencies include:

- Staging models
- Preparation models
- Schedule-window models
- Event surface mart
- Corridor intelligence mart
- Dashboard overview mart
- Map layer mart
- Disruption window mart

A production version should automate dbt runs and check model freshness.

---

## 43. Manual Validation Limitation

Many validation checks in the project were done manually during development.

Manual validation is useful for a prototype, but it is not enough for production.

Production validation should include:

- Automated dbt tests
- Source freshness checks
- Score range tests
- Accepted-value tests
- Geometry validation tests
- Row count anomaly alerts
- Pipeline failure notifications
- Application health checks

The current validation supports project credibility, but it should not be described as enterprise-grade quality assurance.

---

## 44. No Expert Calibration Limitation

The scoring thresholds were designed for this project.

They were based on logical freight-planning assumptions.

However, they were not formally calibrated with logistics professionals.

For example, the project assigns higher scores to:

- Full closures
- Mainline closures
- Heavy-goods restrictions
- Narrow roadworks
- Critical windows
- Night and cross-midnight disruption

These assumptions are reasonable, but a production version should validate them with:

- Dispatchers
- Fleet managers
- Freight planners
- Road operations experts
- Transport safety experts
- Logistics companies

Until that validation happens, the scores should be described as project-defined rules.

---

## 45. No Operational Outcome Validation

The project does not compare its scores against actual freight outcomes.

It does not validate whether high-risk scores caused:

- Late deliveries
- Higher fuel consumption
- Route changes
- Driver delays
- Missed delivery windows
- Higher operational costs
- Customer complaints

Without operational outcome data, the project cannot claim measured business impact.

It can claim that it creates structured planning intelligence from public Autobahn data.

---

## 46. No Cost Calculation Limitation

The project does not calculate financial cost.

It does not estimate:

- Extra fuel cost
- Driver overtime cost
- Late delivery penalties
- Customer compensation
- Lost revenue
- Vehicle utilisation impact
- Detour toll cost
- Charging cost
- Parking cost

A future version could connect route risk to financial impact, but the current project does not include cost modelling.

---

## 47. No SLA Prediction Limitation

The project does not predict whether a shipment will meet or miss its service-level agreement.

It does not know:

- Shipment pickup time
- Delivery deadline
- Driver schedule
- Vehicle location
- Customer priority
- Warehouse loading status
- Actual route speed
- Remaining driver hours

Therefore, it should not be used to predict SLA failure.

It can only support earlier review of road and route risk factors.

---

## 48. No Vehicle-Specific Profile Limitation

The project does not include full vehicle-profile logic.

It does not adjust outputs based on:

- Truck height
- Truck width
- Truck weight
- Trailer length
- Axle count
- Electric vehicle range
- Battery state of charge
- Refrigerated cargo
- Hazardous goods
- Oversized transport
- Company restrictions

This limits the precision of route suitability analysis.

A production freight routing tool would need vehicle-specific parameters.

---

## 49. No Driver-Specific Limitation

The project does not include driver-specific planning.

It does not know:

- Remaining driving hours
- Required rest breaks
- Driver preferred stops
- Driver experience
- Shift start time
- Shift end time
- Driver language needs
- Company policy
- Real-time driver location

Therefore, support infrastructure analysis should be interpreted as general route support context, not individual driver planning.

---

## 50. No Weather Integration Limitation

Weather can strongly affect freight operations.

The current project does not include weather data.

It does not consider:

- Snow
- Ice
- Heavy rain
- Fog
- Wind
- Storm warnings
- Temperature
- Road surface conditions

This means the app may underestimate risk during severe weather events.

A future version could integrate weather APIs and combine weather pressure with disruption pressure.

---

## 51. No Incident Severity Confirmation

The project uses available API fields and project-defined classification.

It does not independently confirm incident severity.

For example, a warning classified as high relevance is based on source data and project rules.

The project does not verify the incident using:

- Police reports
- Road authority confirmation
- Live cameras
- Driver reports
- Traffic speed sensors
- Insurance or accident data

Therefore, severity should be interpreted as analytical relevance, not independently verified incident seriousness.

---

## 52. No Live Camera Interpretation

The data collection may include or reference webcam-related endpoints in the wider project environment, but the final application does not use computer vision or live camera interpretation as a core decision input.

The project does not analyse images to detect:

- Congestion
- Lane closures
- Weather
- Queues
- Accidents
- Parking availability
- Road surface condition

Any future camera-based analysis would require separate image-processing logic, privacy review, and validation.

---

## 53. No Full Historical Trend Limitation

The project uses snapshot collection, but the final application focuses mainly on latest and upcoming planning intelligence.

It does not provide a fully developed long-term historical trend analysis.

A more advanced historical module could analyse:

- Event persistence
- Roadwork duration trends
- Repeated closure patterns
- Warning frequency by road
- Peak disruption days
- Seasonal pressure
- Historical support gaps
- Long-term corridor reliability

The current project provides a foundation for this, but not a complete historical analytics product.

---

## 54. Small Warning Count Limitation

In the final processed snapshot, warnings were much fewer than roadworks and closures.

This means warning-based findings should be interpreted carefully.

A low warning count may reflect:

- Actual low warning activity at the snapshot time
- API endpoint behaviour
- Collection timing
- Filtering logic
- Short warning persistence
- Missing end-time structure

The project should not overgeneralise from a small warning sample.

---

## 55. Data Volume Limitation

The project collected enough data to demonstrate the concept, but a longer collection period would make the findings stronger.

A longer historical dataset would support:

- More reliable trend analysis
- Better validation of recurring patterns
- More stable warning interpretation
- Road-level seasonality
- Historical route pressure comparison
- Score calibration

The current dataset is suitable for a portfolio prototype, but larger-scale use would require longer-term collection.

---

## 56. Application UI Limitation

The Streamlit app was designed for clarity and project demonstration.

However, the user interface could still be improved.

Possible UI limitations include:

- Some pages may contain dense information
- Some labels may need further simplification
- Some charts may require more explanatory text
- Some filters may need stronger grouping
- Mobile layout may not be ideal
- Export features may be limited
- User onboarding may be minimal

A production version should include more user testing.

---

## 57. Explanation Dependency Limitation

The project relies heavily on correct explanation.

Because the scores are project-defined, users need clear text explaining what the numbers mean.

If the app is shown without methodology or documentation, users may misunderstand:

- Freight relevance score
- Support shield score
- Window pressure load
- Route buffer
- Dispatcher tiers
- Risk-support gap
- Route recommendation

Therefore, the app should always be presented together with the documentation and methodology page.

---

## 58. Portfolio Context Limitation

The project was built as a bootcamp or portfolio capstone project.

This means the purpose was to demonstrate:

- API data collection
- Data engineering workflow
- PostgreSQL storage
- dbt transformations
- Business logic design
- Streamlit application development
- Geospatial thinking
- Freight-oriented analytics
- Documentation

It was not built as a fully funded production product with enterprise testing, user acceptance testing, and commercial deployment.

This context should be clear when presenting the project.

---

## 59. What the Project Can Claim

The project can reasonably claim that it:

- Collects Autobahn API data through a structured pipeline
- Stores raw API snapshots in PostgreSQL
- Transforms raw data using dbt models
- Creates staging, preparation, and mart layers
- Classifies roadworks, closures, warnings, parking, and charging data
- Builds rule-based freight relevance and support indexes
- Separates parent events from operational windows
- Identifies night, recurring, and cross-midnight disruption windows
- Aggregates risk and support at corridor level
- Creates a Streamlit Freight Risk Command Centre
- Demonstrates route-level risk and support evaluation
- Provides transparent documentation for the scoring logic

These claims are aligned with the project scope.

---

## 60. What the Project Should Not Claim

The project should not claim that it:

- Predicts exact delivery delays
- Provides official traffic advice
- Provides legal truck routes
- Guarantees route safety
- Guarantees parking availability
- Guarantees charging availability
- Replaces professional dispatchers
- Replaces commercial navigation software
- Is production-ready without further engineering
- Has been calibrated by logistics experts
- Has proven cost savings
- Has proven delivery-time improvements
- Uses machine learning to predict traffic outcomes
- Provides real-time control-room accuracy

Avoiding these claims keeps the project credible.

---

## 61. Production Readiness Gap

To become production-ready, the project would need improvements in several areas.

### 61.1 Data operations

- Automated freshness checks
- Pipeline failure alerts
- API outage handling
- Retry logic
- Historical audit tables
- Data quality dashboards

### 61.2 Application operations

- Authentication
- User roles
- Monitoring
- Logging
- Error tracking
- Load testing
- Backup strategy
- Deployment pipeline

### 61.3 Analytical validation

- Expert review of scoring rules
- Comparison with real operational outcomes
- Route recommendation validation
- Delay impact validation
- Support proximity validation
- Sensitivity testing of thresholds

### 61.4 Product development

- User testing with dispatchers
- Better scenario saving
- PDF or CSV exports
- Integration with routing APIs
- Integration with transport-management systems
- Vehicle profile configuration
- Real-time support availability

These improvements would move the project from prototype to operational product.

---

## 62. Recommended Future Improvements

Future improvements should focus on five areas.

### 62.1 Better data freshness

The app should clearly show:

- Latest API collection time
- Latest dbt run time
- Latest mart build time
- Data age warning
- Stale data alerts

### 62.2 Better route intelligence

The route module could improve by adding:

- More reliable route generation
- Route segment scoring
- Nearest support asset per disruption
- Vehicle profile settings
- Departure-time simulation
- Comparison with actual routing APIs

### 62.3 Better validation

Validation could improve with:

- dbt tests
- Accepted-value checks
- Score-range tests
- Source freshness tests
- Geometry tests
- Row count anomaly checks
- Automated validation reports

### 62.4 Better business calibration

The scoring framework could be improved with feedback from:

- Freight planners
- Fleet managers
- Dispatchers
- Transport analysts
- Road operations experts
- Logistics companies

### 62.5 Better operational integration

A production version could connect to:

- Transport-management systems
- Fleet GPS data
- Delivery schedule data
- Weather data
- Live traffic speed data
- Parking availability systems
- Charging availability systems

---

## 63. Summary

The Autobahn Freight Risk Intelligence project is a transparent analytical prototype.

It successfully demonstrates how public Autobahn API data can be transformed into freight-oriented planning intelligence.

The project provides value by combining:

- Road disruption data
- Schedule-window logic
- Support infrastructure data
- Corridor-level scoring
- Route-level comparison
- Streamlit-based interaction
- Clear documentation

However, the system has important limitations.

It does not provide legal routing, live navigation, guaranteed delay prediction, real-time parking availability, or production dispatch automation.

The correct interpretation is:

    This project helps users identify freight-relevant road risk and support context for further review.

The incorrect interpretation is:

    This project automatically decides the best legal route for a truck.

By clearly documenting these limitations, the project remains honest, credible, and professionally explainable.