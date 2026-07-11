Problem Statement
=================

Project overview
----------------

Autobahn Freight Risk Intelligence is an end to end data product that transforms German Autobahn disruption and support infrastructure data into a clearer freight planning view.

The project collects data from the public Autobahn API, stores timestamped snapshots, transforms the raw records into analytical models, and presents the results through an interactive Streamlit application.

The main purpose is not simply to count roadworks, closures or warnings. The project aims to help users understand where disruption pressure is concentrated, when it becomes relevant for planning, and whether the affected road or route has enough visible support infrastructure nearby.

Business context
----------------

Freight movement depends heavily on reliable road corridors. A roadwork, closure or warning may appear as a simple traffic event, but for freight operations it can affect several practical decisions.

It can influence departure timing, route choice, delivery reliability, driver rest planning, charging stops and the amount of contingency time required before dispatch.

The difficulty is that the source data is detailed but not immediately decision ready. Roadworks, closures, warnings, lorry parking and charging stations are available through different API endpoints and contain different structures, timing formats and levels of detail.

A planner therefore needs more than a list of road objects. The information must be cleaned, classified, connected to time windows and presented at road and route level.

Problem statement
-----------------

Logistics planners, dispatch teams, fleet operators and transport analysts need a consistent way to identify which Autobahn roads and route options deserve attention before freight movement begins.

The raw API data does not directly answer the most important operational questions:

1.  Where are the most relevant disruptions located?
    
2.  What type of disruption is present?
    
3.  Is the disruption active, planned or recurring?
    
4.  Does it affect the main carriageway, an entry or exit ramp, an access road or a road connection?
    
5.  Does the event involve freight relevant conditions such as blocked traffic, narrow width, low speed or heavy goods restrictions?
    
6.  When does the disruption matter within the planning period?
    
7.  Is enough lorry parking or charging support visible along the affected road or route?
    
8.  Is another route option more suitable under the selected planning conditions?
    

The project addresses this gap by converting raw road objects into structured freight planning intelligence.

Why the raw data is not enough
------------------------------

The Autobahn API contains useful operational information, but several challenges make direct analysis difficult.

Event descriptions contain important information inside nested arrays and free text.

Roadworks and closures may contain long project lifecycles as well as shorter operational schedules.

Recurring weekday schedules, night windows and windows crossing midnight require separate interpretation.

Different event types use different severity and timing fields.

Warnings may have a start time without a reliable end time.

Support infrastructure records require capacity and feature extraction before they can be compared.

Map analysis requires the original geometry to be preserved rather than relying only on latitude and longitude.

Repeated API snapshots must be handled carefully so that persistence is not confused with duplication.

These challenges require a structured data pipeline before the information can be used in a dashboard or route planning prototype.

Project objective
-----------------

The objective of the project is to build a reproducible freight risk intelligence system that:

1.  Collects Autobahn risk events and support infrastructure through scheduled API snapshots.
    
2.  Preserves the original source records for traceability.
    
3.  Standardises common fields through a staging layer.
    
4.  Extracts event types, timing patterns, restrictions, route context, capacity and geometry through preparation models.
    
5.  Creates business facing marts for network, road, time window, map and route analysis.
    
6.  Translates the transformed data into readable planning indicators.
    
7.  Delivers the results through an interactive Streamlit command centre.
    

Core analytical questions
-------------------------

The final product is designed to answer five main questions.

### Where is the pressure?

Which Autobahn roads contain the highest concentration of roadworks, closures and warnings?

### What is causing the pressure?

Is the main issue a roadwork, a closure, a warning, a width restriction, a speed restriction or a heavy goods restriction?

### When does it matter?

Is the event active now, planned for later, recurring on selected weekdays, happening at night or crossing midnight?

### Is the road adequately supported?

Does the road or route have visible lorry parking and charging infrastructure that may support freight operations?

### Which route deserves review?

When route alternatives are available, which option provides the most suitable balance between distance, disruption pressure, timing pressure and visible support?

Project scope
-------------

The project focuses on the German Autobahn network and uses the following analytical data groups:

### Risk events

Roadworks

Closures

Warnings

### Support infrastructure

Lorry parking locations

Electric charging stations

### Planning dimensions

Autobahn road

Event type

Severity

Event status

Planning horizon

Schedule window

Weekday applicability

Night timing

Cross midnight timing

Route proximity

Visible support coverage

Scope boundaries
----------------

The project is a decision support prototype.

It is not a commercial navigation system.

It is not a legally certified truck routing engine.

It does not guarantee current parking or charging availability.

It does not predict future disruptions using machine learning.

Its indicators are rule based comparative measures rather than probabilities or percentages.

The application should therefore be used to support planning review, not as the only source for final operational decisions.

Expected value
--------------

The project creates value by bringing disruption, timing and support information into one consistent planning view.

It allows a user to move from a broad national overview to an individual Autobahn road and then to a selected route.

This supports earlier identification of high pressure roads, clearer understanding of disruption timing, better visibility of support conditions and more informed comparison of route options.

The central idea of the project is:

> Freight planning should not only ask where a disruption exists. It should also ask when it matters and whether the affected route has enough visible support.