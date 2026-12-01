# Dashboard Data Contracts

Run `src/phase08_dashboard_data.py` using the project virtual environment. The JSON arrays under `data/processed/phase08/dashboard/` are local data contracts, not an application. Join only within scenario and run ID. `incident` means experimental evaluation, not simulated production. Unavailable numbers are null, distinct from real zeros. Dates represent synthetic analysis periods; execution timestamps are separate. Dimensions not present at the relevant grain are null and must not be inferred.

| Table | Grain | Fields and filters |
| --- | --- | --- |
| executive_overview | One row per run | Analysis date, scenario, run ID, mode, statuses, critical count |
| data_quality_monitor | Run and source | Gate, input and processed counts, nested rule issues |
| marketing_business_performance | Run, KPI, scope | Values, unit, reason, previous value; source if known. This scorecard has no native campaign, device or country slice. |
| anomaly_detection_center | Scenario and persistent episode | Segment JSON, decoded supported dimensions, first/latest dates, severity, human status, related run IDs and evidence |
| ai_business_insights | Run and attempt | Outcome, fixture flag, validation counts and evidence errors; no automatic approval |
| system_performance | Run and step | Status and local elapsed seconds; benchmark trial evidence remains in `logs/benchmark_run.json` |

`availability_catalog.json` describes supported filters and actual KPI/scope availability. A campaign, country, device or channel filter must be enabled only where the underlying contract exposes that dimension. The episode table can filter by associated run IDs, not a single run key. The front end has not been built.
