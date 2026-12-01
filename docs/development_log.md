# Development Log

## Phase 01

Created the starter layout, scope, configuration, and dependency list. The runtime checker probes local file access, Python execution, stdout capture, and dependency imports. See `logs/environment_check.json` for the actual check results. No synthetic data or analytics engines are included. Phase 02 requires owner approval.

### Isolated environment follow-up

- Nod initially could not start its WSL 2 runtime because Windows reported that WSL was not installed. After the owner installed WSL 2 and restarted Windows, Nod could run Python in the project workspace.
- The first check found that SciPy and pytest were not importable. The original JSON report is preserved unchanged as `logs/environment_check.initial.json`.
- With owner approval, created an isolated `.venv` and installed the six project dependencies and their prerequisites there without changing global packages. Pinned the installed project dependency versions in `requirements.txt`.
- `pip check` reported no broken requirements (`logs/pip_check.txt`). The environment checker returned `0`, reported `ready`, and wrote `logs/environment_check.json` using the virtual environment interpreter.
- The pytest smoke test imported all six dependencies from the same interpreter and exercised local file operations and Python execution. One test passed (`logs/pytest.txt`).
- The delivery archive excludes the virtual environment and temporary files. Phase 02 remains pending owner approval.

## Phase 02

Generated a deterministic 90-day synthetic baseline and a separate raw edition with twelve date-isolated anomaly scenarios. Added reference tables, an evaluation-only fixture, structural and scenario validation, and byte-level reproduction checks.

During implementation, validation exposed an integer-to-decimal assignment issue in the revenue scenario and loss of precision in serialized ratio evidence. Fixed the monetary dtype and fixture precision, then reran generation and validation. Fixed invalid Matplotlib style keys before rendering the figures. No validation criteria were relaxed. The resulting CSV hashes and counts are in `logs/data_generation_log.json`; pytest output is in `logs/pytest_phase02.txt`. Phase 01 evidence remains unchanged. Phase 03 requires owner approval.

## Phase 03

Inspected only raw exports and reference contracts to design the data-quality rules. Added deterministic schema, row, coverage, reconciliation and freshness checks; auditable formatting normalization; a separate quality gate and score; quarantine and record reconciliation; and CSV, JSON, Excel and figure outputs. Preserved Phase 01/02 inputs and evidence.

Froze rule configuration and engine files before opening the clean baseline and anomaly labels for the separate evaluation. See `reports/data_quality_evaluation.md` and `logs/pytest_phase03.txt` for observed results. No KPI or statistical anomaly engine was introduced. Further development requires owner approval.

## Phase 04

Added the configurable KPI catalog, gated production and isolated clean baseline runs, dimension facts, period comparisons, reconciliation, Excel reports, figures and tests. Production retains blocks on GA4 and Google Ads and preserves the documented gap in Meta Ads. Ratios use recomputed window operands; distinct user counts are limited to the native GA4 grain. The clean baseline is not a substitute for production. A second computation reproduced the scenario CSVs byte for byte. See `logs/kpi_engine_run.json` and `logs/pytest_phase04.txt`. Phase 05 requires owner approval.

## Phase 05

Implemented prior-only statistical monitoring, business and paired-metric checks, aligned cross-source relationships, independent quality-aware scenarios and audit outputs. The original freeze is retained. The evaluation adapter needed two compatibility fixes: JSON normalization of NumPy values, then explicit conversion of source-specific campaign aliases into KPI campaign IDs. Neither the detector, rule thresholds nor evaluated direction/date criteria changed. Verified the detector/config hashes and all nineteen scenario output/fixture CSVs across full reruns. Alert burden on the clean dataset and evaluation coverage limits are documented; no tuning was performed on the final labels. Phase 06 requires owner approval.

## Phase 05B

Preserved detector_v1 and ran a separate seeded calibration experiment. Diagnosed segment-level multiplicity, consecutive episodes and overlapping method applicability. Added KPI-specific filters, alternative prior-only references, audit journals, incident grouping and a critical-preserving queue. Compared five predeclared candidates before freezing detector_v2 and opening the new holdout. The frozen holdout met the alert-reduction and coverage targets, but missed recall, precision and F1 objectives. See calibration and holdout reports. No holdout tuning or Phase 06 work was performed.

## Phase 05C

Audited detector_v2 misses by stage. Added independently gated statistical and business paths, hierarchical review links, persistent evidence, and separate signal, candidate and actionable outputs. Tested three policies on new seeded development and calibration splits, then froze the selected policy before generating the new holdout. Compared all three detector versions on identical inputs without adjusting after holdout. Detector v3 raised all-case detection and coverage over v1/v2 and reduced reviews compared with v1, but did not meet precision, recall and F1 objectives. Preserved historical artifacts and completed no Phase 06 work.

## Phase 06

Added scenario-isolated evidence packages, a compact Nod handoff, typed JSON response constraints, deterministic citation and number checks, and human-review-only briefings. Captured original attempts and failures alongside the final draft outputs for partial production, clean reference, controlled incidents and the optional digital mode. Preserved Phase 01–05C data and detectors. No recurring run, email action, deployment, or Phase 07 implementation.

## Phase 07

Integrated cutoff-safe data quality and KPI runs, frozen v3, evidence packaging, staged Nod interpretation, validation and four reports per run. Demonstrated partial production, clean reference, controlled performance incidents, simulated bounded retries and deterministic fallback, replay deduplication and a weekly report. Added local incident review and audit records. No recurring schedule, email delivery, autonomous decision or Phase 08 work.

## Phase 08

Measured fresh daily and weekly workflows, separately measured replay, tested independently seeded throughput, and evaluated actual Nod responses without changing the validator. Added a shared local incident registry, six read contracts, evidence-backed visuals, and a matched human time measurement template. Verified execution from an independent Nod task, not from a scheduled timer. Preserved previous evidence and left Phase 09 unstarted.

## Phase 09

Added a local English Streamlit dashboard with six analytics pages plus workflow controls, source/grain-aware filters, model evidence inspection, persisted sandbox reviews and filtered exports. Verified loopback startup, navigation with Streamlit AppTest and deterministic job execution/reuse through the workflow adapter. No detector, quality gate, or historical registry mutation. No browser screenshots were obtained, no public server was exposed, and Phase 10 was not started.

## Phase 09B

Added a parallel presentation layer with native sidebar navigation, semantic KPI cards, compact filters, analytical charts and audit-derived workflow stage statuses. No changes to the first dashboard, analytical engines or historical evidence.
