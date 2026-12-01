# KPI Executive Summary | Baseline

Run `a5161b7af00709bb3b9e`; quality run `08d185a49cf78bfd5d6b`.
Calculated 27 of 28 catalog KPIs at one or more valid scopes; 25 had a full-period value at one or more scopes.
The baseline is for testing only; it is not a production substitute.

| Source | Quality Gate | Rows used | Reason codes |
| --- | --- | ---: | --- |
| ga4_daily | PASSED | 90,720 |  |
| google_ads_daily | PASSED | 8,640 |  |
| meta_ads_daily | PASSED | 8,640 |  |
| crm_subscriptions | PASSED | 103,146 |  |

## Marketing Performance

| KPI | Scope | Full-period result | Status |
| --- | --- | ---: | --- |
| impressions | ALL | 15,268,980.0000 count | AVAILABLE |
| impressions | google_ads_daily | 7,715,596.0000 count | AVAILABLE |
| impressions | meta_ads_daily | 7,553,384.0000 count | AVAILABLE |
| clicks | ALL | 632,176.0000 count | AVAILABLE |
| clicks | google_ads_daily | 319,621.0000 count | AVAILABLE |
| clicks | meta_ads_daily | 312,555.0000 count | AVAILABLE |
| spend | ALL | 607,361.8900 EUR | AVAILABLE |
| spend | google_ads_daily | 306,535.4000 EUR | AVAILABLE |
| spend | meta_ads_daily | 300,826.4900 EUR | AVAILABLE |
| conversions | ALL | 77,261.0000 count | AVAILABLE |
| conversions | google_ads_daily | 39,630.0000 count | AVAILABLE |
| conversions | meta_ads_daily | 37,631.0000 count | AVAILABLE |
| conversion_value | ALL | 1,854,264.0000 EUR | AVAILABLE |
| conversion_value | google_ads_daily | 951,120.0000 EUR | AVAILABLE |
| conversion_value | meta_ads_daily | 903,144.0000 EUR | AVAILABLE |
| ctr | ALL | 0.0414 ratio | AVAILABLE |
| ctr | google_ads_daily | 0.0414 ratio | AVAILABLE |
| ctr | meta_ads_daily | 0.0414 ratio | AVAILABLE |
| cpc | ALL | 0.9607 EUR | AVAILABLE |
| cpc | google_ads_daily | 0.9591 EUR | AVAILABLE |
| cpc | meta_ads_daily | 0.9625 EUR | AVAILABLE |
| cpm | ALL | 39.7775 EUR per 1000 | AVAILABLE |
| cpm | google_ads_daily | 39.7293 EUR per 1000 | AVAILABLE |
| cpm | meta_ads_daily | 39.8267 EUR per 1000 | AVAILABLE |
| cpa | ALL | 7.8612 EUR | AVAILABLE |
| cpa | google_ads_daily | 7.7349 EUR | AVAILABLE |
| cpa | meta_ads_daily | 7.9941 EUR | AVAILABLE |
| ad_conversion_rate | ALL | 0.1222 ratio | AVAILABLE |
| ad_conversion_rate | google_ads_daily | 0.1240 ratio | AVAILABLE |
| ad_conversion_rate | meta_ads_daily | 0.1204 ratio | AVAILABLE |
| platform_roas | ALL | 3.0530 ratio | AVAILABLE |
| platform_roas | google_ads_daily | 3.1028 ratio | AVAILABLE |
| platform_roas | meta_ads_daily | 3.0022 ratio | AVAILABLE |

## Digital Analytics Performance

| KPI | Scope | Full-period result | Status |
| --- | --- | ---: | --- |
| users | ALL | n/a | NOT_APPLICABLE |
| sessions | ALL | 3,773,694.0000 count | AVAILABLE |
| engaged_sessions | ALL | 2,302,696.0000 count | AVAILABLE |
| key_events | ALL | 236,735.0000 count | AVAILABLE |
| engagement_rate | ALL | 0.6102 ratio | AVAILABLE |
| events_per_session | ALL | 0.0627 ratio | AVAILABLE |
| session_conversion_rate | ALL | n/a | UNAVAILABLE |

## Business Performance

| KPI | Scope | Full-period result | Status |
| --- | --- | ---: | --- |
| revenue | ALL | 1,843,422.0000 EUR | AVAILABLE |
| new_customers | ALL | 54,274.0000 count | AVAILABLE |
| new_subscriptions | ALL | 54,274.0000 count | AVAILABLE |
| renewals | ALL | 43,588.0000 count | AVAILABLE |
| cancellations | ALL | 5,284.0000 count | AVAILABLE |
| active_subscribers | ALL | 48,990.0000 count | AVAILABLE |
| mrr | ALL | 923,445.0000 EUR | AVAILABLE |
| arpu | ALL | 33.9651 EUR | AVAILABLE |
| churn_rate | ALL | n/a | ZERO_DENOMINATOR |
| cac | ALL | 27.6791 EUR | AVAILABLE |
| cac | google_ads_daily | 20.7315 EUR | AVAILABLE |
| cac | meta_ads_daily | 42.0325 EUR | AVAILABLE |

## Time Intelligence

The workbook shows the last observed date (2026-03-31). Full comparison history is in `fact_kpi_comparisons.csv`. Incomplete or unavailable references are blank.

## KPI Availability

See `kpi_availability.csv` for instrument-grain or daily coverage and the reason for each unavailable full-period metric. Source scope is never silently substituted for ALL.

## Source Reconciliation

All 26 operand and cardinality reconciliation checks passed; see the workbook and `logs/kpi_reconciliation.csv`.

## Figures

Paid-media charts use `ALL`. Unavailable dates are gaps, not zeros.
