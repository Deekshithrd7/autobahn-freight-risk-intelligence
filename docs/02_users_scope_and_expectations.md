Users, Scope and Expectations
=============================

 Autobahn Freight Risk Intelligence application is designed for, which decisions it supports, what is included in the project scope, and what users should not expect from the prototype.

Defining these boundaries is important because the project combines traffic events, schedules, freight support infrastructure and route analysis. Without clear expectations, the application could be mistaken for a commercial navigation platform or a predictive traffic system.

Intended users
--------------

The application is primarily designed for professionals who plan, monitor or analyse road freight movement.

### Logistics planners

Logistics planners can use the application to understand which Autobahn corridors contain higher disruption pressure and which time periods may require additional planning attention.

The tool can support decisions such as:

1.  Reviewing high pressure corridors before a shipment is scheduled
    
2.  Comparing disruption conditions across different Autobahn roads
    
3.  Identifying whether night work or recurring schedules may affect planned movement
    
4.  Checking whether visible support infrastructure exists along important corridors
    

### Dispatch teams

Dispatch teams can use the Route Command Centre to compare candidate route options under selected planning conditions.

The application can help dispatchers:

1.  Review roadworks, closures and warnings near a selected route
    
2.  Identify disruption windows that overlap with the planned operating period
    
3.  Check route red flags before dispatch
    
4.  Compare a recommended route with an alternate route
    
5.  Understand which route offers the most suitable balance between distance, disruption pressure, timing pressure and visible support
    

### Fleet operators

Fleet operators can use the application to understand whether a route contains conditions that may affect vehicle movement or operational reliability.

Relevant signals include:

1.  Mainline and access closures
    
2.  Width restricted roadworks
    
3.  Speed restricted roadworks
    
4.  Heavy goods related warnings where available
    
5.  Night and cross midnight disruption windows
    
6.  Lorry parking and charging support
    

### Transport and infrastructure analysts

Transport analysts can use the network and corridor views to identify broader patterns across the German Autobahn network.

The application supports analysis of:

1.  Risk event distribution by road
    
2.  Roadworks, closures and warning patterns
    
3.  Schedule pressure across planning horizons
    
4.  Risk compared with visible support infrastructure
    
5.  Corridor level prioritisation
    
6.  Persistent or repeatedly observed events
    

Decisions supported by the application
--------------------------------------

The project is designed to support planning review rather than automate final operational decisions.

It can help answer questions such as:

1.  Which Autobahn roads currently contain the strongest disruption signals?
    
2.  Which roads have the highest combination of current event pressure and upcoming schedule pressure?
    
3.  Which roads have high disruption pressure but weaker visible support infrastructure?
    
4.  Which disruption windows are active, upcoming, recurring, at night or crossing midnight?
    
5.  Which roadworks include width, speed or length related constraints?
    
6.  Which closure types affect the main carriageway, ramps, access roads or road connections?
    
7.  Which route option appears more suitable under the selected rule based planning preference?
    
8.  Which objects or time windows should a planner review first?
    

Application scope
-----------------

The project covers five main Autobahn API data groups.

### Roadworks

Roadworks represent construction and maintenance related activity.

The project extracts and uses information such as:

1.  Road identifier
    
2.  Current or future status
    
3.  Blocked status
    
4.  Roadwork type
    
5.  Affected length
    
6.  Speed restrictions
    
7.  Width restrictions
    
8.  Schedule windows
    
9.  Route context
    
10.  Map geometry
    

### Closures

Closures represent blocked or restricted movement on part of the road network.

The project distinguishes between closure contexts such as:

1.  Mainline closures
    
2.  Full mainline closures
    
3.  Entry and exit closures
    
4.  Access road closures
    
5.  Road connection closures
    
6.  Both direction full closures
    

Closure timing, severity and geometry are also preserved where available.

### Warnings

Warnings represent traffic or event warning records collected from the Autobahn API snapshots.

These can include categories such as:

1.  Congestion
    
2.  Accidents
    
3.  Lane closures
    
4.  Full closures
    
5.  Road damage
    
6.  Broken down vehicles
    
7.  Traffic management
    
8.  Heavy goods restrictions
    

Warnings are treated carefully because many records contain a start time but do not contain a reliable end time.

### Lorry parking

Lorry parking locations represent visible freight support infrastructure.

The project uses information such as:

1.  Parking locations
    
2.  Lorry parking capacity
    
3.  Toilets
    
4.  Showers
    
5.  Fuel stations
    
6.  Restaurants or food support
    
7.  Shops or kiosks
    
8.  Charging support
    
9.  Other available facilities
    

### Electric charging stations

Charging stations represent visible electric vehicle support infrastructure.

The project uses information such as:

1.  Charging station locations
    
2.  Number of charging points
    
3.  Maximum charging power
    
4.  Charging power categories
    
5.  Connector and charging support information where available
    

Geographic scope
----------------

The geographic scope is the German Autobahn network available through the public Autobahn API.

The application analyses events and infrastructure at three levels:

### Network level

A national view across all available Autobahn roads.

### Corridor level

A road level view for individual Autobahns such as A1, A3, A7 or A9.

### Route level

A selected route is kiosks

1.  Charging support
    
2.  Other available facilities
    

### Electric charging stations

Charging stations represent visible electric vehicle support infrastructure.

The project uses information such as:

1.  Charging station locations
    
2.  Number of charging points
    
3.  Maximum charging power
    
4.  Charging power categories
    
5.  Connector and charging support information where available
    

Geographic scope
----------------

The geographic scope is the German Autobahn network available through the public Autobahn API compared with nearby risk events, disruption windows and support infrastructure.

Time scope
----------

The project distinguishes between three different time concepts.

### Collection time

This is the timestamp when the pipeline collected an API snapshot.

The project started collecting snapshots from 27 May 2026.

### Event lifecycle time

This is the start or end information supplied inside an API event.

A roadwork or closure may contain a start date from several years ago or an end date far into the future. These dates describe the event or project lifecycle. They do not mean that the project collected data during those years.

### Operational planning time

This is the time period used by the application for planning analysis.

Examples include:

1.  Active now
    
2.  Starting within the next 24 hours
    
3.  Next 72 hours
    
4.  Next 7 days
    
5.  Next 14 days
    
6.  Next 30 days
    
7.  Future beyond 30 days
    
8.  Night windows
    
9.  Cross midnight windows
    
10.  Recurring weekday windows
    

What the application provides
-----------------------------

The application provides:

1.  A latest operational view based on collected API snapshots
    
2.  Network wide KPIs
    
3.  Autobahn corridor prioritisation
    
4.  Event type and severity analysis
    
5.  Schedule and disruption window analysis
    
6.  Risk and support comparison
    
7.  Map based event and infrastructure exploration
    
8.  Candidate route comparison
    
9.  Route red flags
    
10.  Rule based planning indicators
    
11.  Downloadable route map output
    

What the application does not provide
-------------------------------------

### It is not a commercial navigation system

The application is not intended to replace Google Maps, HERE, TomTom or a professional logistics routing platform.

### It is not a legally certified truck routing engine

The route output must not be interpreted as a legal confirmation that a truck is permitted to use every road segment.

The project does not consistently contain all legal truck restrictions, including complete vehicle height, vehicle weight, axle load or hazardous material restrictions.

### It is not a real time second by second traffic system

The application works with scheduled API snapshots.

It reflects the latest state observed by the pipeline rather than continuous second by second traffic movement.

### It does not guarantee parking availability

A lorry parking location in the data confirms visible infrastructure, but it does not guarantee that a parking space will be available at the time of arrival.

### It does not guarantee charging availability

A charging station in the data confirms visible charging infrastructure, but it does not guarantee live charger availability, compatibility or operating condition.

### It is not a machine learning prediction model

The project does not predict future congestion, delays or accidents.

The indicators are created using transparent rule based logic.

### The indexes are not percentages

An index value of 80 does not mean there is an 80 percent probability of delay or disruption.

The values are comparative planning indicators used to rank roads, events, windows and routes consistently.

### A route recommendation is not a final driving instruction

The recommended route represents the strongest trade off under the selected project rules.

It should be interpreted as a route for further planning review rather than an automatic final decision.

Expected user behaviour
-----------------------

The application should be used as a structured review tool.

A responsible workflow is:

1.  Use the Network Overview to identify roads requiring attention
    
2.  Review the event and schedule signals behind the road ranking
    
3.  Open the Route Command Centre for a specific journey
    
4.  Select the required planning period and operating conditions
    
5.  Compare the recommended route and alternate route
    
6.  Review route red flags and support infrastructure
    
7.  Confirm final operational decisions using appropriate official and commercial sources
    

Value proposition
-----------------

The value of the application comes from combining information that would otherwise remain separated.

The project connects:

1.  Where the disruption is located
    
2.  What type of disruption it is
    
3.  How serious it appears within the project logic
    
4.  When it becomes relevant
    
5.  Whether it affects a selected route
    
6.  Whether visible freight support exists nearby
    

This creates a more useful planning view than displaying raw API records independently.

Summary
-------

Autobahn Freight Risk Intelligence is designed for freight planning support.

It helps planners and analysts identify high pressure roads, understand disruption timing, compare visible support conditions and review route options.

The application does not replace professional navigation, official legal restrictions or final dispatcher judgment. It provides a transparent and reproducible intelligence layer that helps users decide what should be reviewed first.