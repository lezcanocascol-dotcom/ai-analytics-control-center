# Dashboard User Guide

Choose scenario, analysis date and run in the sidebar. A change of scope never fills an unavailable metric. Executive Overview uses the selected period rollup; its chart is explicitly daily. Quality Monitor filters sources, rule dimensions and severity and explains the gate. Performance switches between daily/weekly KPI records, channel/campaign hierarchy, and native detail. Native charts require a single observable row per date. Available controls reflect the grain.

Anomaly Detection Center offers raw registers, a read-only episode investigation, a separate detector comparison, and a local review sandbox. The sandbox requires explicit creation and confirmation, reviewer and notes for every update. Confirming an incident records a human decision while the lifecycle stays UNDER_REVIEW until resolved or dismissed. The original registry is unchanged. Export the current filtered view using CSV or Excel buttons. In AI Insights, inspect evidence and download the compact Nod handoff; automatic validation is not human approval. Workflow Control requires confirmation even for a dry run, exposes report downloads, and does not send anything. For full reopening and review scenarios use the provided sandbox rather than the historical database.

## Phase 09B

Use `dashboard/app_09b.py` for the branded interface. The original `dashboard/app.py` remains available. Compact selectors retain the scope across pages. KPI arrows are direction-aware; spend is neutral. Expand technical sections for records and downloads. Dry-run stages are planned, never marked complete.
