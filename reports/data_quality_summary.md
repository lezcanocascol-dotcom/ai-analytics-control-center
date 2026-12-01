# Data Quality Run

Run `c359d72c90f04a6c346c`. Engine time: 3.6399 s (excludes output rendering).

| Source | Input | Affected records | Validated | Quarantine | Corrections | Score | Gate | KPI eligible |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| ga4_daily | 90,721 | 3 | 90,718 | 3 | 0 | 99.9996 | FAILED | False |
| google_ads_daily | 8,592 | 1 | 0 | 8,592 | 0 | 99.9684 | FAILED | False |
| meta_ads_daily | 8,639 | 0 | 8,639 | 0 | 0 | 99.9994 | PASSED_WITH_WARNINGS | True |
| crm_subscriptions | 103,146 | 0 | 103,146 | 0 | 0 | 100.0000 | PASSED | True |

Issues: 6 (5 critical, 1 warning, 0 info).

Affected records are the distinct input positions referenced by warning or critical record-level findings. Missing expected slots and source-wide holds are reported separately; quarantine may therefore exceed affected records. A FAILED source is not KPI eligible, even if some of its rows passed row-level checks.

Cross-source checks compare aligned date/campaign/country coverage, not equality of events, attributed conversions, and CRM signups. See the reconciliation worksheet for checks not run. The issue CSV is the full-fidelity audit trail.
