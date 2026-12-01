# Phase 09C: Premium dark dashboard

This update requires Phase 09B and its existing Streamlit environment. Stop Streamlit and back up the project. Extract the update and merge the contents of `ai-data-analyst-agent-nod/` into your existing project root. Keep the existing `.venv`, data, and local SQLite review sandbox. The manifest lists the new and replaced files. No installations are required.

From the project directory in WSL:

```sh
.venv/bin/python -m streamlit run dashboard/app_09c.py --server.address 127.0.0.1 --server.port 8501
```

Open `http://127.0.0.1:8501` in your Windows browser. To return to the original 09B theme, run `dashboard/app_09b.py` instead.

The premium theme uses compact analytical cards, wrap rules for headings and KPI names, bordered charts and the requested brand and credit. It reuses the seven existing routes, data services and controls. The local server returned HTTP 200 on all seven routes. Streamlit AppTest checked route transitions, scope, selected filters, download controls and workflow confirmation. An isolated real workflow run exercised the quality gate, report generation and idempotent reuse. Browser-only download behavior, line wrapping and resolution-specific layout still require a human pass at 1366 × 768 and 1920 × 1080: the private browser rejected localhost. The visual reference image was not accessible; the update follows the written specification.
