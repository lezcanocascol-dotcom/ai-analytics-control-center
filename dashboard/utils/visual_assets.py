"""Generate labeled conceptual visuals, not screenshots."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'src'))
from phase08_visuals import diagram


def main():
    diagram('architecture','dashboard_architecture','Dashboard architecture','Architecture diagram · not a screenshot',[
       ('Streamlit shell','Portfolio navigation and scoped filters'),('Read adapters','Quality Gate, KPI facts and evidence'),('SQLite','Read-only archive and a separate review copy'),('Existing workflow','Typed local invocation and idempotent outputs'),('Nod handoff','Download evidence; interpret separately'),('Exports','CSV, Excel, JSON and local HTML')])
    diagram('github','dashboard_overview','AI Analytics Control Center','Conceptual portfolio overview · not a screenshot',[
       ('Executive Overview','Historical KPIs, availability and queue'),('Data Quality Monitor','Rules, blockers and documented coverage'),('Business Performance','Precomputed trends by compatible scope'),('Anomaly Center','Signals, evidence and human review'),('AI Business Insights','Validated drafts and interpretation history'),('System Performance','Benchmarks, retries and memory results')])

if __name__=='__main__':main()
