# Dashboard Installation

Use Python 3.11 and a new local virtual environment on each machine; a virtual environment is not portable across operating systems. From the extracted project root in Linux/WSL:

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-dashboard.txt
.venv/bin/python -m pip check
.venv/bin/python -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8501
```

In Windows PowerShell, for browsing the archived dashboard, with Python 3.11 installed:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dashboard.txt
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8501
```

Keep the terminal open. Open `http://127.0.0.1:8501` in your Windows browser. For WSL this uses Windows-to-WSL localhost forwarding if available; if Windows cannot reach it, confirm the Streamlit health endpoint inside WSL and use native Windows for read-only inspection. The deterministic existing workflow uses POSIX-style staging symlinks, so WSL is the verified/recommended path for workflows rather than native Windows. Never bind to a public interface. Stop with Ctrl+C.

`requirements.txt` remains the Phase 01–08 lock. `requirements-dashboard.txt` preserves its pins and adds Streamlit 1.67.0 and all resolved dependencies, including Altair; Plotly was unnecessary. The preview includes precomputed synthetic inputs and sufficient frozen artifacts for the dashboard. To run the entire historical test suite and reproduce prior experiment evidence use the full archive. For preview checks run `python -m pytest -q tests/test_dashboard_phase09.py` inside the new environment. The full archive supports the historical guides and full pytest suite.
