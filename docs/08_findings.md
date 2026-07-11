# Findings

## 1. Purpose of This Document

This document summarises the main findings from the Autobahn Freight Risk Intelligence project.

The goal of this document is not to repeat the full technical implementation. The goal is to explain what the transformed data and Streamlit application revealed after processing Autobahn road-event and support-infrastructure data.

The findings are based on the final dbt mart layer and the Streamlit application views.

The main data sources behind these findings are:

- Roadworks
- Closures
- Warnings
- Lorry parking locations
- Electric charging stations
- Roadwork schedule windows
- Closure schedule windows
- Corridor-level risk and support indexes
- Route-level disruption and support analysis

The findings should be understood as analytical insights from the project dataset and scoring framework.

They are not official traffic conclusions, legal routing decisions, or guaranteed operational outcomes.

---

## 2. How to Read These Findings

The project uses rule-based indexes to convert raw Autobahn API records into freight-oriented planning signals.

Important interpretation rules:

- A high score means high relevance within this project’s scoring logic.
- A score of `100` does not mean 100 percent risk.
- Window pressure load can go above 100 because it is an accumulated load across multiple disruption windows.
- Support infrastructure does not guarantee live availability.
- Route recommendations are based on selected project rules, not official navigation authority.
- Findings may change when the API is refreshed and the dbt models are rerun.

The findings are therefore best understood as decision-support insights.

They show where a planner may need to look closer, not where a planner must automatically reroute.

---

## 3. Latest Processed Network Snapshot Summary

The final application combined risk events and support assets into a unified freight-risk view of the Autobahn network.

At the time of the final project run, the processed mart layer showed approximately:

| Metric | Value |
|---|---:|
| Corridors represented | 109 |
| Latest objects | 5,903 |
| Risk events | 3,509 |
| Support assets | 2,394 |
| Roadworks | 3,060 |
| Closures | 436 |
| Warnings | 13 |
| Lorry parking locations | 1,886 |
| Charging station locations | 508 |
| Lorry parking spaces | 45,887 |
| Charging points | 1,419 |
| Upcoming disruption windows | 3,417 |
| Night windows | 1,494 |
| Cross-midnight windows | 1,318 |
| Tier 1 corridors | 12 |

These values describe the latest processed dataset used by the application during the project phase.

They should be refreshed if the pipeline collects new snapshots and the dbt marts are rebuilt.

---

## 4. Finding 1: Roadworks Were the Dominant Risk Event Type

The project showed that roadworks formed the largest share of risk events in the latest processed data.

Roadworks were much more common than closures and warnings.

This matters because roadworks are not always simple construction markers. In the prepared models, roadworks can represent:

- Long-term infrastructure projects
- Scheduled work windows
- Recurring work zones
- Night work
- Narrow road sections
- Speed-restricted sections
- Blocked or partially blocked road sections

For freight planning, roadworks matter because they can reduce route reliability even when the road is not fully closed.

A roadwork can create operational pressure through:

- Lower speed limits
- Narrow lane width
- Longer affected road sections
- Repeated night work
- Recurring weekday windows
- Planned future disruption exposure

The key insight is that roadworks should not only be counted.

They should be classified by freight relevance, timing, restrictions, and affected road length.

---

## 5. Finding 2: Closures Had Lower Volume but Higher Operational Importance

Closures appeared less frequently than roadworks, but they carried stronger operational meaning.

A closure can affect freight movement more directly because it may block or restrict access to parts of the Autobahn network.

The project separated closure scope into operational categories such as:

- Mainline closures
- Mainline full closures
- Both-directions full closures
- Entry and exit access closures
- Connection closures
- Access road closures

This classification was important because not all closures have the same freight impact.

A mainline closure affects the core movement along the Autobahn.

An entry or exit ramp closure affects how trucks enter or leave the Autobahn.

A connection closure affects how trucks switch between roads.

This means that closure analysis should not only ask:

    How many closures exist?

It should also ask:

    What part of the road network is closed?

That difference is important for route planning and dispatcher review.

---

## 6. Finding 3: Warnings Were Sparse but Still Operationally Important

Warnings were much fewer than roadworks and closures in the final processed snapshot.

However, warnings are still important because they can represent short-term or dynamic traffic conditions.

Warning records can include:

- Congestion
- Accidents
- Lane restrictions
- Road damage
- Broken-down vehicles
- Traffic-management issues
- Heavy-goods restrictions where available

The project also found that warnings behave differently from roadworks and closures.

Roadworks and closures often contain planning windows or clear project timing.

Warnings often have a start timestamp but may not have a clean end timestamp.

This makes warnings useful for latest-snapshot awareness, but more difficult for long-term planning-window analysis.

The key insight is that warnings should be handled differently from planned disruptions.

They are valuable for current awareness, but their persistence and timing need careful interpretation.

---

## 7. Finding 4: Timing Logic Was Essential for Freight Planning

A major project finding was that disruption location alone is not enough.

For freight planning, the more useful question is:

    When does this disruption matter?

The project therefore separated parent events from planning windows.

A parent event describes the wider disruption, such as a roadwork or closure.

A planning window describes the operational time period when that disruption may affect movement.

This distinction was important because the Autobahn API can contain long-running project records.

For example, a roadwork may have an old start date or a far-future end date.

That does not mean the project collected data from that old date.

It means the current API snapshot contains a long-running object.

The planning-window logic helped identify:

- Active windows
- Upcoming windows
- Next 24-hour windows
- Next 72-hour windows
- Next 7-day windows
- Next 14-day windows
- Next 30-day windows
- Future windows beyond 30 days
- Night windows
- Recurring windows
- Cross-midnight windows

The key insight is that freight planning needs time-aware disruption intelligence, not only event counts.

---

## 8. Finding 5: Night and Cross-Midnight Windows Were Highly Relevant

The final mart layer showed a large number of night and cross-midnight windows.

This was important because freight operations often use night or off-peak periods to improve travel reliability.

A disruption that occurs at night can therefore be especially relevant for freight planning.

Night windows matter because they may overlap with:

- Overnight driving schedules
- Early-morning deliveries
- Long-haul movement
- Rest-stop planning
- Driver shift planning
- Charging or parking decisions

Cross-midnight windows were also important because they create complexity in date-based planning.

For example:

    22:00 to 05:00

This disruption starts on one day and ends on the next day.

A simple date filter can easily misinterpret this type of window.

The project therefore flagged night and cross-midnight windows separately.

The key insight is that timing complexity is a real planning factor, not just a technical detail.

---

## 9. Finding 6: Support Infrastructure Is an Important Counter-Signal

The project did not only analyse disruption risk.

It also analysed visible freight-support infrastructure.

Support infrastructure included:

- Lorry parking locations
- Lorry parking spaces
- Charging station locations
- Charging points
- Charging power
- Facilities such as toilet, shower, fuel, restaurant, and DocStop where available

This support layer was important because freight planning is not only about avoiding disruptions.

Planners also need to understand whether the route or corridor has enough support nearby.

Support infrastructure can affect:

- Rest-stop planning
- Driver comfort
- Parking flexibility
- Charging feasibility
- Route suitability
- Operational resilience

The project introduced the support shield concept to compare risk pressure with visible support strength.

The key insight is that a corridor with high risk and weak support is more concerning than a corridor with similar risk but stronger visible support context.

---

## 10. Finding 7: Risk and Support Must Be Interpreted Together

A road with many disruptions is not automatically the worst planning option.

A road with many disruptions but strong support may still be manageable.

A road with fewer disruptions but very weak support may become more difficult for freight operations.

The project therefore used the concept of a risk-support gap.

The risk-support gap compares:

    Corridor freight risk
    against
    visible support shield

This helps identify corridors where pressure is high relative to support.

The key insight is that freight planning needs both sides:

- Risk pressure
- Support availability

Looking at only one side gives an incomplete view.

---

## 11. Finding 8: Corridor-Level Aggregation Makes the Data Easier to Use

The raw data contains thousands of individual records.

For a planner or reviewer, this is too much to inspect manually.

The corridor mart solves this by aggregating information by Autobahn road.

The corridor-level view helps answer questions such as:

- Which road has the highest risk pressure?
- Which road has the largest support gap?
- Which road has the most roadworks?
- Which road has the most closures?
- Which road has the most upcoming windows?
- Which road has the most night windows?
- Which roads need immediate dispatcher review?

The project showed that corridor-level aggregation is useful because it converts many individual objects into a manageable road-level intelligence layer.

The key insight is that road-level summaries are necessary before users can make sense of thousands of event and support records.

---

## 12. Finding 9: Some Corridors Required Immediate Dispatcher Review

The project assigned corridor-level dispatcher action categories.

The highest category was:

    Tier 1 - immediate dispatcher review

A corridor could enter Tier 1 when it had strong evidence of freight planning pressure, such as:

- High corridor freight risk
- Critical closure events
- Mainline full closures
- Both-directions full closures
- High risk combined with a large support gap

In the latest processed mart, 12 corridors were classified as Tier 1 corridors.

This does not mean those corridors were fully blocked.

It means they reached the project’s threshold for immediate review.

The key insight is that tiering helps planners prioritise attention.

Instead of checking every road equally, the user can start with the corridors that show the strongest risk signals.

---

## 13. Finding 10: Route Evaluation Is More Useful Than Route Display Alone

The Route Command Centre showed that simply drawing a route on a map is not enough.

For freight planning, the route needs to be evaluated against:

- Nearby roadworks
- Nearby closures
- Nearby warnings
- Upcoming disruption windows
- Night and cross-midnight windows
- Lorry parking support
- Charging support
- Route distance
- Alternative route trade-offs

The project positioned route analysis as:

    Candidate route evaluation

not as:

    Official route generation

This distinction is important.

The Autobahn API provides disruption and support data.

It does not generate complete freight routes by itself.

The application evaluates candidate route geometries using the project’s risk and support intelligence.

The key insight is that the value of the app is not only showing a route.

The value is explaining how risky or supported that route appears under the selected planning context.

---

## 14. Finding 11: Route Red Flags Are More Actionable Than Large Event Counts

A route may contain many objects near the selected buffer.

However, a large count alone is not very useful.

A planner needs to know what type of risk exists.

The project therefore highlighted route red flags such as:

- Full closure
- Mainline closure
- Heavy-goods restriction
- Width-restricted roadwork
- Speed-restricted roadwork
- Critical window
- High-pressure window
- Night window
- Cross-midnight window
- Weak support context

This makes the route page more operational.

Instead of saying only:

    327 risk objects near the route

the app can explain:

    There are closure-related objects, width-restricted works, and high-pressure night windows near the selected route.

The key insight is that freight-facing dashboards should translate counts into action-oriented red flags.

---

## 15. Finding 12: Window Pressure Load Needs Clear Explanation

The Streamlit heatmap introduced the concept of window pressure load.

This value can appear in the hundreds or thousands.

That can be confusing if users expect every score to be between 0 and 100.

The reason is simple:

    Window pressure load is an accumulated value.

It is calculated by adding the pressure scores of all relevant windows active in the same time group.

For example:

    80 active windows
    average pressure score 75

    80 × 75 = 6,000 pressure load

This means a value like 7,400 is not a percentage and not a single window score.

It means many disruption windows are contributing pressure during the same time period.

The key insight is that accumulated heatmap values need a different explanation from individual 0-to-100 indexes.

---

## 16. Finding 13: The Project Needed Strong Explanations, Not Only Strong Visuals

During the project, one recurring issue was that some scores and labels could be misunderstood.

Examples include:

- Score values reaching 100
- Window pressure load going into thousands
- Route buffer being confused with road width
- Support shield being misunderstood as guaranteed availability
- Recommendation being misunderstood as an official best route

The solution was to add clearer language.

Important wording improvements included:

| Confusing wording | Clearer wording |
|---|---|
| Route corridor width | Route buffer around selected route |
| Max acceptable detour | Maximum acceptable extra distance |
| Pressure score | Window pressure load |
| Route score | Route suitability index |
| Best route | Recommended route under selected scoring rules |
| Support availability | Visible support infrastructure |

The key insight is that dashboard wording is part of the product.

A technically correct app can still confuse users if the labels are not clear.

---

## 17. Finding 14: Data Freshness Is Important for Trust

The project depends on snapshot collection.

This means the application should always show or explain when the data was collected and processed.

Important freshness concepts include:

- Snapshot time
- Operational date
- Latest mart build time
- Latest available API collection
- Whether the app has been refreshed after dbt ran

Data freshness matters because road events can change.

A dashboard that does not show time context can create false confidence.

The key insight is that any operational dashboard should show the user when the data was last refreshed.

---

## 18. Finding 15: The App Is Useful as a Prototype, but Not a Production System Yet

The final Streamlit application demonstrates the project concept well.

It combines:

- API collection
- PostgreSQL storage
- dbt transformations
- Business logic
- Geospatial display
- Corridor scoring
- Route comparison
- Support infrastructure analysis

However, it is still a project prototype.

To become production-ready, it would need:

- Stronger monitoring
- Automated refresh checks
- More reliable route generation
- Authentication
- Secrets management
- Better failure handling
- Validation with logistics professionals
- Real operational feedback
- Integration with routing or transport-management systems
- More robust support-availability data

The key insight is that the prototype proves the analytical concept, but production use would require further engineering and validation.

---

## 19. Main Business Findings

The main business findings can be summarised as follows:

1. Roadworks dominate the visible risk-event surface.
2. Closures are lower in volume but higher in operational importance.
3. Warnings are sparse but important for current snapshot awareness.
4. Freight planning needs timing logic, not only event location.
5. Night and cross-midnight disruption windows are important for freight operations.
6. Support infrastructure provides important planning context.
7. Risk and support should be interpreted together.
8. Corridor-level aggregation makes the dataset easier to use.
9. Dispatcher tiers help prioritise which roads need review.
10. Route evaluation is more useful than simple route display.
11. Route red flags are more actionable than large event counts.
12. Window pressure load needs clear explanation because it is accumulated.
13. Dashboard wording is critical for user understanding.
14. Data freshness is essential for operational trust.
15. The project is a strong analytical prototype but not a production navigation system.

---

## 20. Main Technical Findings

The main technical findings can be summarised as follows:

1. Raw API JSON is not directly suitable for dashboard use.
2. A staging layer is necessary to standardise common fields.
3. Preparation models are needed to parse timing, categories, restrictions, and geometry.
4. Parent events and schedule windows must be modelled separately.
5. Mart tables make the Streamlit app much simpler and faster.
6. Rule-based indexes make the logic transparent and explainable.
7. Map-ready geometry should be prepared before the app layer.
8. Corridor-level marts help avoid heavy calculations inside Streamlit.
9. Route-level filtering requires careful spatial and timing logic.
10. Documentation is necessary because many scores can be misunderstood without explanation.

---

## 21. Main User-Facing Findings

From a user perspective, the application helps answer:

- Which Autobahn roads need attention first?
- What type of disruption is creating pressure?
- Is the problem mainly roadwork, closure, warning, or timing?
- Is the disruption active now or upcoming soon?
- Does it occur at night or cross midnight?
- Is visible lorry parking available on the corridor?
- Is visible charging support available on the corridor?
- Does a route contain serious red flags?
- Is an alternative route meaningfully better?
- What should a planner review before dispatch?

These questions are more useful than simply showing raw event records.

The key user-facing finding is that the value of the project is in translating road-event data into planning context.

---

## 22. What These Findings Mean for Freight Planning

For freight-related planning, the project shows that Autobahn disruption data can support earlier and more structured decision-making.

A planner can use the app to:

- Review high-risk corridors
- Identify closure-heavy roads
- Check upcoming disruption windows
- Understand night and cross-midnight pressure
- Compare risk and support context
- Review route red flags
- Inspect support infrastructure
- Prepare buffer or alternate-route decisions
- Explain route concerns to operational teams

The project does not automate dispatch decisions.

It supports human review by organising the data into clearer signals.

---

## 23. What These Findings Mean for Data Engineering

From a data-engineering perspective, the project shows the importance of building a layered pipeline.

The project required:

- API extraction
- Snapshot-based collection
- Raw JSON storage
- Staging models
- Preparation models
- Business logic marts
- App-ready map layers
- Documentation
- Deployment

The findings show that the most valuable part of the pipeline was not only collecting data.

The real value came from turning raw, semi-structured API records into consistent analytical objects.

This is why dbt preparation and mart layers were essential.

---

## 24. What These Findings Mean for Analytics Engineering

From an analytics-engineering perspective, the project shows that metrics need to be designed around user decisions.

The app did not only display raw fields.

It created business-friendly concepts such as:

- Freight relevance
- Window pressure
- Support shield
- Risk-support gap
- Dispatcher action
- Route suitability
- Route red flags

These concepts made the data easier to understand for non-technical users.

The key analytics-engineering finding is that a good mart layer should translate raw data into business meaning.

---

## 25. What These Findings Mean for Dashboard Design

From a dashboard-design perspective, the project showed that clarity matters as much as functionality.

Important dashboard lessons were:

- Use fewer pages
- Keep the page purpose clear
- Avoid showing too many raw tables first
- Explain scores near the visuals
- Use readable labels instead of technical-only names
- Add route red flags instead of only counts
- Explain window pressure load clearly
- Show data freshness
- Keep methodology available for trust
- Avoid overclaiming what the app can do

The final app structure became clearer when it focused on four main pages:

1. Network Overview
2. Road Intelligence
3. Route Command Centre
4. Methodology

This structure helped turn the project into a story rather than only a collection of charts.

---

## 26. Important Non-Findings

It is also important to state what the project did not prove.

The project did not prove:

- Exact delay savings
- Exact cost savings
- Actual delivery-time improvement
- Guaranteed route optimisation
- Legal truck-route validity
- Real-time parking availability
- Real-time charging availability
- Official severity rating
- Production-level dispatch automation

These would require additional data and validation.

The project instead proved that public Autobahn disruption and support data can be transformed into a useful freight-oriented planning prototype.

---

## 27. Limitations Behind the Findings

The findings are affected by several limitations.

### 27.1 Snapshot timing

The results depend on when the API snapshots were collected.

Events may appear or disappear between snapshots.

### 27.2 API completeness

Some API records may not contain all fields needed for perfect interpretation.

For example, some records may miss clean end times, restriction values, or complete geometry.

### 27.3 Warning interpretation

Warnings often behave differently from planned events because they may not have clean end times.

This affects persistence and planning-window analysis.

### 27.4 Support availability

Lorry parking and charging stations are treated as visible infrastructure.

The project does not know whether a parking space or charging point is free at a specific moment.

### 27.5 Same-corridor support

Corridor-level support is aggregated by road ID.

A support asset on the same Autobahn may still be far away from a specific disruption.

### 27.6 Route evaluation

Route analysis depends on candidate route geometry.

The Autobahn API does not independently create complete truck routes.

### 27.7 Rule-based scoring

The scoring logic is transparent but project-defined.

Thresholds should be validated with real logistics stakeholders before production use.

---

## 28. Recommended Next Analytical Improvements

Future project improvements could include:

- Longer historical snapshot collection
- Trend analysis by road and event type
- Event persistence tracking
- End-date extension detection
- Delay-change tracking
- More precise support proximity analysis
- Nearest support asset to each route red flag
- Route-segment-level risk scoring
- Truck-profile-specific route evaluation
- Integration with external routing APIs
- Comparison with real delivery performance data
- Expert validation of score thresholds

These improvements would make the findings stronger and more operationally realistic.

---

## 29. Summary

The project showed that raw Autobahn API data can be transformed into a freight-oriented risk intelligence layer.

The most important finding is that freight planning needs more than road-event visibility.

It needs a combined view of:

- Where disruptions exist
- What type of disruption they are
- How serious they are for freight movement
- When they matter
- Whether they occur at night or recur
- Whether support infrastructure is visible nearby
- Which corridors need review first
- How route options compare under risk and support conditions

The final Streamlit app demonstrates this concept through an interactive Freight Risk Command Centre.

The project remains a rule-based analytical prototype, but it provides a clear foundation for how public Autobahn disruption data can support logistics planning, transport analysis, and route-risk review.