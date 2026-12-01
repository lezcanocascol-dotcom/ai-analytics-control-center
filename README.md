# AI Analytics Control Center

**Datos con criterio. | Hecho por Luis Derlis Lezcano**

End-to-end analytics automation for a simulated subscription business. GA4, Google Ads, Meta Ads and CRM are represented by synthetic historical datasets, not live integrations. Python computes and validates business metrics; Nod interprets evidence in a separate supervised step; Streamlit provides an interactive local dashboard.

## Quick start (Phase 09C)

Use Python 3.11 on Linux or WSL 2, from the project root:

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-dashboard.txt
.venv/bin/python -m pip check
.venv/bin/python -m streamlit run dashboard/app_09c.py --server.address 127.0.0.1 --server.port 8501
```

Open http://127.0.0.1:8501 in your browser. The previous entry points `dashboard/app.py` and `dashboard/app_09b.py` remain available, although the 09C update shares components with 09B.

## Recorded results and limitations

- 28 defined KPIs; 22 data quality rules; seven dashboard pages.
- 533,837 synthetic records in the largest recorded scale test (60.78 s); daily and weekly median workflow times of 32.56 s and 29.93 s in the original benchmark environment.
- Phase 09C recorded 110 passing automated tests before the local CSS fix; the assembled archive has not been runtime-tested.
- Manual browser evidence: confirmation guard, dry run, deterministic execution, reuse, invalid-date rejection in dry run, and download controls (downloads reported working by the author; contents not independently audited).
- Detector V3 is experimental; on the synthetic holdout, incident precision was 0.51% under the matching protocol, recall 77.78%, coverage 100%. Unmatched outputs are not confirmed false positives. AI outputs require human review. No autonomous production readiness or measured human time savings is claimed.
- The synthetic snapshot and archived reports are included to support local reproduction. Do not mix baseline, simulated production and evaluation data.

![Workflow architecture](assets/architecture/workflow_orchestration.png)

![Dry run](screenshots/09c_dashboard_refinement/09_workflow_dry_run.webp)

See [assembly and publication notes](docs/final_package_notes.md) for the scope of this bundle and outstanding checks.

## Development history


A portfolio project for reproducible analytics in a simulated subscription business. Python computes and validates results. AI interprets verified outputs and separates evidence, hypotheses, and recommendations.

## Phase 01: Environment validation

From the project root on Linux or WSL, run:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python src/environment_check.py
.venv/bin/python -m pytest -q
``` The script uses the standard library, checks whether each planned dependency imports, and tests file operations and Python execution inside the project. It prints and saves the observed results to `logs/environment_check.json`. Exit code `0` means all checks passed; `1` means at least one check needs attention if the report could be written.

`requirements.txt` pins the direct and transitive project dependencies verified on Linux with Python 3.11.2. The JSON report records the observed versions of the six direct dependencies. The virtual environment is not distributed.

See [project scope](docs/project_scope.md) and [development log](docs/development_log.md). No data, API credentials, or live integrations are needed for this phase.

## Phase 02: Synthetic data

From the project root using the existing virtual environment, run:

```sh
.venv/bin/python src/generate_data.py
.venv/bin/python src/inject_anomalies.py
.venv/bin/python src/validate_synthetic_data.py
.venv/bin/python src/data_generation_summary.py
.venv/bin/python -m pytest -q
```

Edit `config/data_generation_config.json` to set the start date. The default uses 90 days and seed 42. For changes to the period or anomaly schedule, keep the twelve offsets distinct and within the period. Byte-level reproduction is verified with the pinned versions and matching configuration. Regeneration intentionally rewrites Phase 02 exports; keep a copy before changing configuration. `data/clean/` is the baseline; `data/raw/` contains controlled defects. See the [data model](docs/data_model.md), [anomaly catalog](docs/anomaly_catalog.md), and [generation report](reports/data_generation_summary.md). The ground-truth fixture is for evaluation only. No detector, AI interpretation or publication is part of this phase.

## Phase 03: Data quality

```sh
.venv/bin/python src/data_quality_engine.py
.venv/bin/python -m pytest -q
```

The operational engine reads raw exports and reference data, then writes validated candidates, quarantine, audit logs, scores and a workbook. Check `kpi_eligible` before using any candidate. See the [architecture](docs/data_quality_architecture.md), [rules](docs/data_quality_rules.md), [run summary](reports/data_quality_summary.md), and [post-freeze evaluation](reports/data_quality_evaluation.md).

## Phase 04: KPI calculation

```sh
.venv/bin/python src/kpi_engine.py
.venv/bin/python -m pytest -q
```

The command writes separate production and clean baseline datasets under `data/processed/kpis/`. The baseline is for testing only. See the [KPI catalog](docs/kpi_catalog.md), [architecture](docs/kpi_calculation_architecture.md), [aggregation rules](docs/aggregation_rules.md), and [availability policy](docs/kpi_availability_policy.md). Reports: [production](reports/kpi_summary_production.md) and [baseline](reports/kpi_summary_baseline.md).

## Phase 05: Anomaly detection

```sh
.venv/bin/python src/anomaly_detection_engine.py
.venv/bin/python -m pytest -q
```

Production, clean baseline, and controlled evaluation are separate under `data/processed/anomalies/`. See the [architecture](docs/anomaly_detection_architecture.md), [statistical methods](docs/statistical_methods.md), [scoring policy](docs/anomaly_scoring_policy.md), [evaluation protocol](docs/anomaly_evaluation_methodology.md), and [limitations](docs/anomaly_detection_limitations.md) before interpreting alerts.

## Phase 05B: Detector calibration

The unchanged Phase 05 detector is `detector_v1`. The frozen experimental `detector_v2` and its holdout results are documented in the [calibration protocol](docs/anomaly_calibration_methodology.md), [prioritization policy](docs/alert_prioritization_policy.md), and [detector comparison](docs/detector_comparison.md).

To regenerate the frozen holdout, from the project root run `.venv/bin/python src/anomaly_calibration.py holdout`. It verifies freeze hashes first. The `calibrate` command is only for a fresh experiment without a freeze or holdout; do not remove the delivered freeze to tune against these results. See [holdout report](reports/holdout_evaluation_report.md).

## Phase 05C: Hybrid anomaly detection

`detector_v3` adds separate statistical and business paths, hierarchical evidence, incident lifecycle tracking and a critical-preserving review queue. See the [architecture](docs/hybrid_detection_architecture.md), [hierarchy](docs/hierarchical_monitoring.md), [lifecycle](docs/incident_lifecycle.md), and [frozen holdout](reports/final_holdout_evaluation.md). The earlier detector versions and evidence remain unchanged.

Reproduce the frozen experiment with `.venv/bin/python src/hybrid_detector_evaluation.py holdout`. The results are suitable for portfolio demonstration and supervised experimentation, not operational deployment.

## Phase 06: AI business interpretation

Python prepares and verifies compact scenario evidence, and Nod interprets it through the existing ChatGPT connection. See the [architecture and rerun steps](docs/ai_agent_architecture.md), [evaluation](reports/ai_evaluation_report.md), and [human review rubric](docs/human_review_policy.md). No direct paid API is required, and no decision or message is executed automatically. The delivered interpretations are drafts pending human review.

## Phase 07: Supervised reporting workflow

Generate reproducible historical daily and weekly reports, optionally add a validated Nod interpretation, and retain every attempt for review. See the [user guide](docs/workflow_user_guide.md), [architecture](docs/workflow_architecture.md), and [schedule templates](docs/scheduling_guide.md). No recurring tasks are activated.

## Phase 08: Benchmarking and visual documentation

![Supervised workflow architecture](assets/architecture/workflow_orchestration.png)

![Local scalability results](assets/infographics/scalability_benchmark.png)

See the [benchmark methodology](docs/benchmark_methodology.md), [local results](reports/performance_benchmark.md), [dashboard contracts](docs/dashboard_data_contracts.md), [visual inventory](docs/visual_assets_inventory.md), and [readiness assessment](docs/production_readiness_assessment.md). The SQLite registry requires explicit ingestion. The Streamlit application and recurring scheduling are not enabled.

## Phase 09: AI Analytics Control Center

![Dashboard architecture diagram](assets/architecture/dashboard_architecture.png)

Install from `requirements-dashboard.txt` and run `.venv/bin/python -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8501`. Open `http://127.0.0.1:8501`. Consult the [installation guide](docs/dashboard_installation.md), [user guide](docs/dashboard_user_guide.md), and [limitations](docs/dashboard_limitations.md). This is a supervised local portfolio demo, not an autonomous analytics deployment.

## Phase 09B

Launch the optimized presentation with `.venv/bin/python -m streamlit run dashboard/app_09b.py --server.address 127.0.0.1 --server.port 8501`. The original entry point still works; dependencies and analytical engines are unchanged.
