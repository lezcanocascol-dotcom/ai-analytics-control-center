# Controlled Anomaly Catalog

The generator writes clean snapshots first. The injector reads them and writes separate raw exports. Exactly one scenario is scheduled on each of twelve distinct configurable offsets. Distinct dates prevent direct scenario overlap; a single change can still affect multiple derived KPIs. For example, an isolated spend spike may also raise CPA.

| ID | Scenario | Mechanism | Severity |
| --- | --- | --- | --- |
| AN01 | Duplicate | Repeat one GA4 grain key and its payload | Low |
| AN02 | Null | Blank spend in one Google Ads row | Low |
| AN03 | Missing expected combination | Remove one Meta ad set row from the daily grid | Low |
| AN04 | Invalid UTM | Replace the medium on one GA4 campaign slice with an unmapped medium | Medium |
| AN05 | Conversion drop | Reduce Google Ads conversions to one quarter, rounded down, and update conversion value | High |
| AN06 | CPA rise | Increase Meta spend by 55% with conversions unchanged | Medium |
| AN07 | Sessions without conversion growth | Triple GA4 sessions with key events unchanged | High |
| AN08 | Revenue drop | Reduce CRM revenue by 75% for one country on one date | High |
| AN09 | GA4–CRM divergence | Multiply GA4 key events by six across devices for one campaign/country, leaving aligned CRM signups unchanged | High |
| AN10 | Spend spike | Triple Google Ads spend with conversions unchanged | High |
| AN11 | CTR drop | Increase Meta impressions by 65% with clicks unchanged | Medium |
| AN12 | Partial load | Remove the second half of configured countries from one day of Google Ads | High |

Severity is an authored impact rubric, not a learned classification: low denotes an isolated data-quality defect; medium denotes attribution corruption or a material slice-level efficiency shift; high denotes a severe KPI distortion or broad load loss. The effects apply to targeted segments, not necessarily the entire business. Exact dates, JSON segment filters, before/after metrics, and expected detection evidence are stored in `tests/fixtures/anomaly_ground_truth.csv` for evaluation only. Never feed that fixture to the future detector or AI agent.
