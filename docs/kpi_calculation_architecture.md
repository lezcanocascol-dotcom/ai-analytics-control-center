# KPI Calculation Architecture

Run `.venv/bin/python src/kpi_engine.py` from the project root for both scenarios, or add `--scenario production` or `--scenario baseline`. Use `--output-root PATH` to isolate a rerun. `logs/kpi_engine_run.json` refers to the combined run; standalone commands write suffixed manifests. The workbooks show the last date for time comparisons; the comparison CSVs contain the entire timeline.

Production replays Phase 03 checks in memory, compares the quality manifest, then verifies each eligible stored validated export against the independently replayed candidate. No blocked export feeds calculations. Baseline runs the same quality engine on the clean dataset and uses separately authorized in-memory results. It never writes to Phase 03 outputs or supplies missing production metrics. No ground-truth labels are consumed by the KPI engine. Each output carries the scenario, a reproducible KPI run ID, and the quality run ID.

Reference enrichment uses many-to-one joins with unmatched-key checks. A separate paid acquisition join is one-to-one after both sides have been aggregated. Reconciliation checks input totals, cardinality, spend, signups, and final subscription stock and MRR. The engine aborts on a mismatch. Each scenario independently writes CSV facts, a Markdown summary, a workbook, and figures.
