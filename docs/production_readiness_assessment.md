# Production Readiness Assessment

| Component | Status | Inputs and limitations |
| --- | --- | --- |
| Environment | Verified locally | Pinned requirements and `.venv`; no new dependencies. |
| Synthetic data | Reproducible fixture | Seeded generator and reference dimensions; no live connectors. |
| Quality engine | Verified in local scenarios | Source files and rule contract; whole-source blocks can reduce coverage. |
| KPI engine | Deterministic | Quality-authorized operands; unavailable ratios and incomplete periods remain null. |
| Detectors V1 and V2 | Frozen experimental | Their own configs, evidence and holdouts are retained; not a current deployment recommendation. |
| Detector V3 | Experimental | Phase 05C incident precision proxy 0.51%, evaluable recall 77.78%. Unmatched outputs are not adjudicated errors. |
| AI interpretation | Supervised only | Evidence and schema required; valid schema does not establish evidence integrity or correctness. |
| Reporting | Verified locally | Historical HTML, JSON, XLSX and Markdown; no email or autonomous release. |
| Orchestration | Verified in independent Nod task | Actual scheduled dispatch remains untested. Templates stay inactive. Use Nod awake and online for desktop operation. |
| Registry | Implemented and tested | Local SQLite, human-owned status, explicit ingest. No remote shared database or authentication. |

The full test run found pandas warnings for filling numeric missing values with empty strings on sparse report paths. Future pandas versions may reject this: verify before upgrading the pinned environment. Dashboard dimensions are partial at scorecard grain; registry identity may split if first detection changes. Human semantic assessment and matched time savings are pending. Suitable for demonstration and supervised experiments, not autonomous production.
