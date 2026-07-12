<p align="center">
  <img src="assets/architecture/cover.png" alt="Autobahn Freight Risk Intelligence" width="100%">
</p>

<p align="center">
  <b>A freight-focused decision-support platform that turns German Autobahn disruption and support-infrastructure data into corridor and route-level planning intelligence.</b>
</p>

<p align="center">
  <a href="https://autobahnfreight.streamlit.app/">
    <img src="https://img.shields.io/badge/Open%20Streamlit%20App-Launch%20Dashboard-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Open Streamlit App">
  </a>
</p>

<p align="center">
  <b>Airflow</b> · <b>PostgreSQL</b> · <b>dbt</b> · <b>Streamlit</b> · <b>Docker</b> · <b>Freight Risk Intelligence</b>
</p>

---



<p align="center">
  <a href="https://autobahnfreight.streamlit.app/">
    <b>Open the Autobahn Freight Risk Intelligence App</b>
  </a>
</p>

The application works like a small **Freight Risk Command Centre**.

It helps users explore:

- Which Autobahn corridors need attention
- Where roadworks, closures, and warnings exist
- Which disruption windows matter soon
- Which roads have stronger or weaker support infrastructure
- How selected freight routes compare under disruption and support conditions

---

## Why I Built This Project

Freight planning is not only about choosing the shortest route.

For logistics teams, road disruptions can affect:

- Delivery timing
- Route reliability
- Rest-stop planning
- Charging availability
- Dispatcher decisions
- Operational risk

Public Autobahn data already contains useful information about roadworks, closures, warnings, lorry parking, and charging stations.

But raw data alone is not enough.

A planner does not only need to know that an event exists.
They need to know what kind of event it is, when it matters, how relevant it is for freight movement, and whether support infrastructure exists nearby.

That is the problem this project tries to solve.

---

## Problem Statement

The core problem was:

> Autobahn disruption and support-infrastructure data exists, but it is not directly organised for freight planning decisions.

A normal traffic dashboard may show roadworks or closures.

But freight planning needs deeper context:

- Is the disruption a roadwork, warning, or closure?
- Does it affect the mainline, an entry, an exit, or a road connection?
- Is it active now, upcoming soon, recurring, or only a long-term project?
- Does it happen at night or cross midnight?
- Is there lorry parking support on the same corridor?
- Is there charging infrastructure available on the same corridor?
- Which roads need dispatcher review first?
- Which route option has the better risk-support trade-off?

This project converts raw Autobahn data into a clearer planning view for those questions.

---

## Pipeline Overview

<p align="center">
  <img src="assets/architecture/pipeline_architecture.png" width="100%">
</p>

The project follows an end-to-end data pipeline:

```text
Autobahn API
    ↓
Airflow snapshot collection
    ↓
PostgreSQL raw storage
    ↓
dbt staging models
    ↓
dbt preparation models
    ↓
dbt mart models
    ↓
Streamlit Freight Risk Command Centre
```

Each layer has a clear responsibility.

| Layer | Responsibility |
|---|---|
| **Airflow** | Collects scheduled snapshots from Autobahn API endpoints |
| **PostgreSQL** | Stores raw API data and transformed tables |
| **dbt Staging** | Standardises raw API records |
| **dbt Preparation** | Interprets roadworks, closures, warnings, parking, charging, and schedule windows |
| **dbt Marts** | Creates final app-ready tables, scores, buckets, and map layers |
| **Streamlit** | Presents the final dashboard and route intelligence interface |

---

## What the Application Does

The Streamlit app is organised around four main views.

| View | Purpose |
|---|---|
| **Network Overview** | Shows the overall Autobahn freight-risk situation |
| **Road Intelligence** | Lets users inspect one selected Autobahn road |
| **Route Command Centre** | Compares selected route options using risk, timing, distance, and support logic |
| **Methodology** | Explains scoring rules, assumptions, and limitations |

The application is not a commercial navigation system.

It is a rule-based decision-support prototype that helps users identify where closer review may be needed.

---

## Data Used

The project uses public Autobahn data related to:

- Roadworks
- Closures
- Warnings
- Lorry parking locations
- Electric charging stations
- Roadwork schedule windows
- Closure schedule windows

The project separates the data into two main planning groups.

| Group | Objects |
|---|---|
| **Risk events** | Roadworks, closures, warnings |
| **Support assets** | Lorry parking, charging stations |

---

## Key Intelligence Concepts

This project does not only count events.

It creates planning-oriented indicators.

| Concept | Meaning |
|---|---|
| **Freight relevance** | How important an individual risk event is for freight planning |
| **Window pressure** | How much timing pressure a planned disruption creates |
| **Support value** | How useful a parking or charging asset is as visible support |
| **Corridor risk** | Combined disruption pressure on an Autobahn road |
| **Support shield** | Visible support strength on the same corridor |
| **Risk-support gap** | Risk pressure not matched by visible support |
| **Dispatcher action** | A readable priority label for review |
| **Route suitability** | Rule-based comparison of selected route options |

These indexes are transparent and rule-based.

They are not machine-learning predictions, official traffic ratings, or exact delay probabilities.

---

## Main Project Output

The final application helps users review:

- Network-level disruption and support overview
- Road-level freight-risk intelligence
- Upcoming disruption windows
- Night and cross-midnight planning pressure
- Corridor risk and support balance
- Route-level red flags
- Route recommendation under selected scoring rules
- Map-based event and support layers

---

## Repository Guide

This repository contains the project code, dbt models, Streamlit application, deployment notes, and detailed documentation.

For a quick review, start with:

1. The Streamlit app
2. This README
3. The `docs/` folder
4. The dbt model folders

---

## Documentation

Detailed documentation is available in the [`docs/`](docs/) folder.

| File | Description |
|---|---|
| [`docs/01_problem_statement.md`](docs/01_problem_statement.md) | Explains the project problem and motivation |
| [`docs/02_users_scope_and_expectations.md`](docs/02_users_scope_and_expectations.md) | Defines users, scope, and non-goals |
| [`docs/03_data_source_and_collection.md`](docs/03_data_source_and_collection.md) | Explains Autobahn API data and Airflow collection |
| [`docs/04_pipeline_architecture.md`](docs/04_pipeline_architecture.md) | Explains the full pipeline architecture |
| [`docs/05_raw_and_staging_layer.md`](docs/05_raw_and_staging_layer.md) | Explains raw and staging data layers |
| [`docs/06_business_logic_and_indexes.md`](docs/06_business_logic_and_indexes.md) | Explains scoring and operational indexes |
| [`docs/07_streamlit_application.md`](docs/07_streamlit_application.md) | Explains the Streamlit application |
| [`docs/08_findings.md`](docs/08_findings.md) | Summarises project findings |
| [`docs/09_data_quality_and_validation.md`](docs/09_data_quality_and_validation.md) | Documents validation and data quality checks |
| [`docs/10_limitations.md`](docs/10_limitations.md) | Explains limitations and correct interpretation |
| [`docs/11_reproducibility.md`](docs/11_reproducibility.md) | Explains how to reproduce the project |
| [`docs/deployment/README.md`](docs/deployment/README.md) | Explains how to run and operate the deployed app |

---

## dbt Model Documentation

The dbt model folders also include README files explaining each transformation layer.

| Folder | Description |
|---|---|
| [`models/staging/`](dbt_autobahn/autobahn_dbt/models/staging/README.md) | Source standardisation and endpoint-specific staging |
| [`models/prep/`](dbt_autobahn/autobahn_dbt/models/prep/README.md) | Business preparation for events, support assets, and schedule windows |
| [`models/marts/`](dbt_autobahn/autobahn_dbt/models/marts/README.md) | Final app-ready marts for scores, maps, overview, and corridor intelligence |

---

## Technology Stack

| Area | Tools |
|---|---|
| Data collection | Python, Apache Airflow |
| Storage | PostgreSQL |
| Transformation | dbt, SQL |
| Application | Streamlit, Python |
| Deployment | Docker |
| Version control | Git, GitHub |
| Documentation | Markdown |

---

## Important Limitations

This project is a transparent analytical prototype.

It should not be interpreted as:

- A legal truck-routing tool
- A live navigation system
- A guaranteed delay prediction system
- A real-time parking availability system
- A real-time charging availability system
- An official Autobahn authority rating system

The correct interpretation is:

> This project helps users identify freight-relevant Autobahn risk and support context for further review.

---

## Project Summary

Autobahn Freight Risk Intelligence demonstrates how public road-event and infrastructure data can be transformed into a decision-support product for freight planning.

The main idea is:

> Convert raw Autobahn disruption and support data into clear, route-aware and corridor-aware freight planning intelligence.

The Streamlit app is the main product.

The documentation and dbt model folders explain how the product was built, how the logic works, and how the results should be interpreted.
