# Synthetic Data Generation Summary

The Phase 02 validation passed for 90 consecutive days (2026-01-01 to 2026-03-31, inclusive), using seed 42.

| Source | Clean rows | Raw rows |
| --- | ---: | ---: |
| `ga4_daily.csv` | 90,720 | 90,721 |
| `google_ads_daily.csv` | 8,640 | 8,592 |
| `meta_ads_daily.csv` | 8,640 | 8,639 |
| `crm_subscriptions.csv` | 103,146 | 103,146 |
| **Total** | **211,146** | **211,098** |

Totals count source rows, not customers or distinct events. Reference and evaluation files are excluded. The raw series has 12 controlled scenarios: 3 low, 3 medium, and 6 high.

## Passed checks

- schema and grain
- unique clean keys
- reference integrity
- date coverage
- clean metric and subscription consistency
- fixture evidence and directions
- no changes outside intended slices
- clean preservation
- byte-identical replay

See `logs/data_generation_log.json` for counts and hashes and `logs/pytest_phase02.txt` for the test run. Clean snapshots are in `data/clean/`; altered inputs are in `data/raw/`. The synthetic fixture does not establish real-world detection accuracy.

## Figures

- [Daily sessions](figures/daily_sessions.png)
- [Daily spend and conversions](figures/daily_spend_and_conversions.png)
- [Rows by source](figures/record_counts.png)
