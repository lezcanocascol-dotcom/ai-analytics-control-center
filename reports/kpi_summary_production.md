# KPI Executive Summary | Production

Run `78236aaf2459215269dd`; quality run `c359d72c90f04a6c346c`.
Calculated 21 of 28 catalog KPIs at one or more valid scopes; 8 had a full-period value at one or more scopes.
The baseline is for testing only; it is not a production substitute.

| Source | Quality Gate | Rows used | Reason codes |
| --- | --- | ---: | --- |
| ga4_daily | FAILED | 0 | DQ04; DQ10 |
| google_ads_daily | FAILED | 0 | DQ03; DQ18 |
| meta_ads_daily | PASSED_WITH_WARNINGS | 8,639 | DQ17 |
| crm_subscriptions | PASSED | 103,146 |  |

## Marketing Performance

| KPI | Scope | Full-period result | Status |
| --- | --- | ---: | --- |
| impressions | ALL | n/a | UNAVAILABLE |
| impressions | google_ads_daily | n/a | UNAVAILABLE |
| impressions | meta_ads_daily | n/a | INCOMPLETE_PERIOD |
| clicks | ALL | n/a | UNAVAILABLE |
| clicks | google_ads_daily | n/a | UNAVAILABLE |
| clicks | meta_ads_daily | n/a | INCOMPLETE_PERIOD |
| spend | ALL | n/a | UNAVAILABLE |
| spend | google_ads_daily | n/a | UNAVAILABLE |
| spend | meta_ads_daily | n/a | INCOMPLETE_PERIOD |
| conversions | ALL | n/a | UNAVAILABLE |
| conversions | google_ads_daily | n/a | UNAVAILABLE |
| conversions | meta_ads_daily | n/a | INCOMPLETE_PERIOD |
| conversion_value | ALL | n/a | UNAVAILABLE |
| conversion_value | google_ads_daily | n/a | UNAVAILABLE |
| conversion_value | meta_ads_daily | n/a | INCOMPLETE_PERIOD |
| ctr | ALL | n/a | UNAVAILABLE |
| ctr | google_ads_daily | n/a | UNAVAILABLE |
| ctr | meta_ads_daily | n/a | INCOMPLETE_PERIOD |
| cpc | ALL | n/a | UNAVAILABLE |
| cpc | google_ads_daily | n/a | UNAVAILABLE |
| cpc | meta_ads_daily | n/a | INCOMPLETE_PERIOD |
| cpm | ALL | n/a | UNAVAILABLE |
| cpm | google_ads_daily | n/a | UNAVAILABLE |
| cpm | meta_ads_daily | n/a | INCOMPLETE_PERIOD |
| cpa | ALL | n/a | UNAVAILABLE |
| cpa | google_ads_daily | n/a | UNAVAILABLE |
| cpa | meta_ads_daily | n/a | INCOMPLETE_PERIOD |
| ad_conversion_rate | ALL | n/a | UNAVAILABLE |
| ad_conversion_rate | google_ads_daily | n/a | UNAVAILABLE |
| ad_conversion_rate | meta_ads_daily | n/a | INCOMPLETE_PERIOD |
| platform_roas | ALL | n/a | UNAVAILABLE |
| platform_roas | google_ads_daily | n/a | UNAVAILABLE |
| platform_roas | meta_ads_daily | n/a | INCOMPLETE_PERIOD |

## Digital Analytics Performance

| KPI | Scope | Full-period result | Status |
| --- | --- | ---: | --- |
| users | ALL | n/a | UNAVAILABLE |
| sessions | ALL | n/a | UNAVAILABLE |
| engaged_sessions | ALL | n/a | UNAVAILABLE |
| key_events | ALL | n/a | UNAVAILABLE |
| engagement_rate | ALL | n/a | UNAVAILABLE |
| events_per_session | ALL | n/a | UNAVAILABLE |
| session_conversion_rate | ALL | n/a | UNAVAILABLE |

## Business Performance

| KPI | Scope | Full-period result | Status |
| --- | --- | ---: | --- |
| revenue | ALL | 1,838,103.0000 EUR | AVAILABLE |
| new_customers | ALL | 54,274.0000 count | AVAILABLE |
| new_subscriptions | ALL | 54,274.0000 count | AVAILABLE |
| renewals | ALL | 43,588.0000 count | AVAILABLE |
| cancellations | ALL | 5,284.0000 count | AVAILABLE |
| active_subscribers | ALL | 48,990.0000 count | AVAILABLE |
| mrr | ALL | 923,445.0000 EUR | AVAILABLE |
| arpu | ALL | 33.8671 EUR | AVAILABLE |
| churn_rate | ALL | n/a | ZERO_DENOMINATOR |
| cac | ALL | n/a | UNAVAILABLE |
| cac | google_ads_daily | n/a | UNAVAILABLE |
| cac | meta_ads_daily | n/a | INCOMPLETE_PERIOD |

## Time Intelligence

The workbook shows the last observed date (2026-03-31). Full comparison history is in `fact_kpi_comparisons.csv`. Incomplete or unavailable references are blank.

## KPI Availability

See `kpi_availability.csv` for instrument-grain or daily coverage and the reason for each unavailable full-period metric. Source scope is never silently substituted for ALL.

## Source Reconciliation

All 15 operand and cardinality reconciliation checks passed; see the workbook and `logs/kpi_reconciliation.csv`.

## Figures

Paid-media charts use `meta_ads_daily`. Unavailable dates are gaps, not zeros.
- Omitted `daily_sessions`: ga4_daily: FAILED (DQ04; DQ10).
