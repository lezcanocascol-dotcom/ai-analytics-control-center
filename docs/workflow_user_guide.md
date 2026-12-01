# Workflow User Guide

Unzip into a local project directory, create a Python virtual environment with `python3 -m venv .venv`, and install the pinned `requirements.txt` inside it. The archive includes the synthetic fixtures and previous phase evidence. From the project root (Linux/WSL examples):

```sh
.venv/bin/python src/workflow_orchestrator.py dry-run --scenario production --analysis-date 2026-03-31
.venv/bin/python src/workflow_orchestrator.py run --scenario production --analysis-date 2026-03-31
.venv/bin/python src/workflow_orchestrator.py run --scenario baseline --analysis-date 2026-03-31
.venv/bin/python src/workflow_orchestrator.py run --scenario incident --analysis-date 2027-12-14
.venv/bin/python src/workflow_orchestrator.py run --scenario baseline --analysis-date 2026-03-29 --mode weekly
.venv/bin/python -m pytest -q
```

Use the returned local run folder. Open `deliverables/report.html` in a browser. Use `diagnostic RUN_FOLDER quality_gate` to inspect just the gate artifact. For an optional human-supervised analysis, have Nod read `model_handoff.md`, save the returned JSON unchanged, and run `submit-ai RUN_FOLDER RESPONSE`. Review release metadata. To reproduce the controlled failure, run the production daily workflow for `2026-03-15` and submit `tests/fixtures/workflow/incomplete.txt`, `wrong_schema.txt`, and `incomplete.txt` in that order with `--fixture`. Reuse a run only to inspect existing evidence; use `--reprocess` to demonstrate another attempt sequence. Daily and weekly Nod schedule templates are not active.
