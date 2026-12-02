# AI Analytics Control Center

![Repository cover](assets/github/repository_cover.png)

**End-to-end analytics automation | Data Quality · Business Intelligence · Applied AI**

Python · Streamlit · SQLite · Nod

**Datos con criterio. | Hecho por Luis Derlis Lezcano**

[Architecture](#system-architecture) · [Results](#measured-results) · [Dashboard](#dashboard-showcase) · [Installation](#local-installation) · [Limitations](#limitations)

## Business challenge

Reliable business decisions require more than calculating metrics. Inconsistent source data, fragmented reporting and excessive alerts make it difficult to identify what deserves attention. This project brings data validation, KPI computation, incident investigation and reporting into one supervised analytical workflow for a simulated subscription business.

GA4, Google Ads, Meta Ads and CRM are represented by reproducible **synthetic historical datasets**, not live integrations. Python computes and validates the evidence; Nod provides optional, separately supervised AI interpretation.

## Measured results

| Metric | Recorded result |
| --- | ---: |
| Largest synthetic scale test | 533,837 records |
| Scale-test runtime | 60.78 s |
| Defined business KPIs | 28 |
| Data quality rules | 22 |
| Median daily / weekly runtime | 32.56 s / 29.93 s |
| Dashboard pages | 7 |
| Automated tests reported passing in Phase 09C | 110 |
| Manual interface checks performed by the author | 6 |

Benchmarks refer to the original local environment. The assembled release and current GitHub clone have not been independently runtime-tested. See the [benchmark report](reports/performance_benchmark.md) and [methodology](docs/benchmark_methodology.md).

## System architecture

![Workflow orchestration](assets/architecture/workflow_orchestration.png)

1. **Data integration:** deterministic synthetic generation, controlled defects and reference mappings.
2. **Data quality:** schema, row, coverage, reconciliation and freshness checks; quarantine and eligibility gates.
3. **KPI engine:** business definitions, scope-aware aggregation and explicit missing/blocked values.
4. **Hybrid anomaly detection:** statistical and business paths, hierarchical evidence and incident prioritization.
5. **AI interpretation:** structured evidence handoff, number and citation checks, human review.
6. **Reporting and audit:** HTML, Excel, JSON and Markdown outputs, local registry and idempotent runs.
7. **Analytics application:** Streamlit interface for investigation and supervised workflow execution.

## Data quality & business intelligence

The quality gate prevents unreliable source data from silently feeding downstream metrics. Simulated production preserves blocked GA4 and Google Ads states instead of substituting clean baseline values.

![Data quality results](assets/infographics/data_quality_results.png)

[Quality rules](docs/data_quality_rules.md) · [KPI catalog](docs/kpi_catalog.md) · [Availability policy](docs/kpi_availability_policy.md)

## Hybrid anomaly detection & applied AI

Three detector versions were compared using controlled synthetic evaluation. V3 combines statistical and business rules with incident grouping and a review queue. Its frozen holdout recorded 77.78% recall, 100% evaluability and 0.51% incident precision proxy under the matching protocol. Low precision remains a material limitation.

![Detector comparison](assets/infographics/detector_v1_v2_v3_comparison.png)

AI interpretation is a separate supervised step: Python generates and validates evidence; Nod drafts explanations, hypotheses and recommended actions. Drafts are not autonomous decisions.

[Detector architecture](docs/hybrid_detection_architecture.md) · [Holdout report](reports/final_holdout_evaluation.md) · [AI architecture](docs/ai_agent_architecture.md) · [Human review policy](docs/human_review_policy.md)

## Dashboard showcase

An interactive analytics control center designed to transform validated data into actionable business intelligence.

### Executive Overview

![Executive Overview](screenshots/final_dashboard/01_executive_overview.png)

### Data Quality & Business Performance

| Data Quality Monitor | Business Performance |
| --- | --- |
| ![Data Quality](screenshots/final_dashboard/02_data_quality_monitor.png) | ![Business Performance](screenshots/final_dashboard/03_business_performance.png) |

### Anomaly Detection & AI Insights

| Anomaly Detection Center | AI Business Insights |
| --- | --- |
| ![Anomaly Detection](screenshots/final_dashboard/04_anomaly_detection_center.png) | ![AI Insights](screenshots/final_dashboard/05_ai_business_insights.png) |

### System Performance & Incident Investigation

| System Performance | Incident Investigation |
| --- | --- |
| ![System Performance](screenshots/final_dashboard/06_system_performance.png) | ![Incident Investigation](screenshots/final_dashboard/07_incident_investigation.png) |

### Workflow Control

![Workflow Control](screenshots/final_dashboard/08_workflow_control.png)

[Explore all dashboard screenshots](screenshots/final_dashboard)


### Real workflow evidence

| Dry run | Deterministic execution |
| --- | --- |
| ![Dry run](screenshots/09c_dashboard_refinement/09_workflow_dry_run.webp) | ![Deterministic run](screenshots/09c_dashboard_refinement/10_workflow_deterministic_run.webp) |
| **Idempotency** | **Invalid date rejection (dry run)** |
| ![Reused run](screenshots/09c_dashboard_refinement/11_workflow_idempotency.webp) | ![Date validation](screenshots/09c_dashboard_refinement/12_workflow_invalid_date.webp) |

[Execution audit](screenshots/09c_dashboard_refinement/11b_workflow_execution_audit.webp) · [Report download controls](screenshots/09c_dashboard_refinement/13_report_download_validation.webp) · [Dashboard guide](docs/dashboard_user_guide.md)

## Performance & scalability

![Synthetic scalability benchmark](assets/infographics/scalability_benchmark.png)

The project records execution durations, audit events and repeat-run identifiers. Human time savings have not been measured.

## Local installation

**Current GitHub release status:** generated datasets and some runtime artifacts are excluded by existing ignore rules. A fresh clone alone is not yet a verified runnable dashboard snapshot. Restore reviewed synthetic artifacts from the local project archive before launching. Do not mix baseline, simulated production and evaluation datasets.

Python 3.11 on Linux or WSL 2 is recommended for deterministic workflows.

```bash
git clone https://github.com/lezcanocascol-dotcom/ai-analytics-control-center.git
cd ai-analytics-control-center
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-dashboard.txt
.venv/bin/python -m pip check
# Restore reviewed synthetic data and required runtime artifacts first.
.venv/bin/python -m streamlit run dashboard/app_09c.py --server.address 127.0.0.1 --server.port 8501
```

Open http://127.0.0.1:8501. For generation and historical reproduction, consult [development history](docs/development_history.md), [installation guide](docs/dashboard_installation.md) and [data contracts](docs/dashboard_data_contracts.md).

## Repository guide

| Directory | Purpose |
| --- | --- |
| `src/` | Analytical engines and workflow automation |
| `dashboard/` | Streamlit application |
| `agent/` | AI evidence and interpretation assets |
| `config/` | Rules and analytical configuration |
| `tests/` | Automated validation |
| `docs/` | Technical documentation |
| `assets/` | Architecture and visual evidence |
| `reports/` | Recorded analytical reports |
| `screenshots/` | Manual workflow evidence |

## Limitations

- Synthetic data only; no live platform integrations, public deployment or active recurring schedules.
- Experimental detector with low precision; unmatched alerts are not confirmed false positives.
- AI drafts require human review. No autonomous action or production-readiness claim.
- Manual downloads were reported working; file contents, duplicate-artifact absence and deterministic invalid-date rejection remain to be verified.
- A clean-clone execution and complete privacy audit remain pending.

[Readiness assessment](docs/production_readiness_assessment.md) · [Package notes](docs/final_package_notes.md) · [Development history](docs/development_history.md)

---

**Datos con criterio.**

Hecho por Luis Derlis Lezcano
