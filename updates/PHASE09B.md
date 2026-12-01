# Phase 09B local update

Stop Streamlit. Back up your Phase 09 project. Extract this update into a temporary directory, then copy its `ai-data-analyst-agent-nod/` contents into the existing project root (not as a nested folder). Keep `.venv` and your local review sandbox. The only overwritten files are the four documentation files listed in `updates/phase09b-manifest.json`; merge them manually if you edited them. No reinstall is necessary with the Phase 09 environment.

From the project root in WSL:

```sh
.venv/bin/python -m streamlit run dashboard/app_09b.py --server.address 127.0.0.1 --server.port 8501
```

Open `http://127.0.0.1:8501` in Windows. To roll back the interface run the same command with `dashboard/app.py`. Both entry points use the original services. Use the screenshot checklist for 1920 × 1080 and 1366 × 768. Automated navigation and local HTTP were verified; the private browser rejected loopback. No visual pass or authentic captures were performed.
