# Data Quality Rules

`config/data_quality_rules.json` is the authoritative control configuration. The data dictionary supplies required fields, types and natural keys. The generation configuration supplies contractual countries, devices and landing pages. `*` means all four sources.

| Rule | Control | Dimension | Source | Severity | Threshold |
| --- | --- | --- | --- | --- | --- |
| DQ01 | Input and required columns | Schema Validation | * | CRITICAL | `null` |
| DQ02 | Numeric field types | Schema Validation | * | CRITICAL | `null` |
| DQ03 | Required values | Completeness | * | CRITICAL | `null` |
| DQ04 | Unique business key | Uniqueness | * | CRITICAL | `null` |
| DQ05 | ISO calendar dates | Validity | * | CRITICAL | `"YYYY-MM-DD"` |
| DQ06 | Nonnegative metrics | Validity | * | CRITICAL | `0` |
| DQ07 | Allowed currency | Validity | google_ads_daily, meta_ads_daily, crm_subscriptions | CRITICAL | `["EUR"]` |
| DQ08 | Reference date and campaign keys | Referential Integrity | * | CRITICAL | `null` |
| DQ09 | Recognized country, device and landing page | Standardization | * | CRITICAL | `null` |
| DQ10 | Canonical UTM and channel alignment | Standardization | ga4_daily | CRITICAL | `null` |
| DQ11 | Session counts bounded | Consistency | ga4_daily | CRITICAL | `null` |
| DQ12 | Ad funnel hierarchy | Consistency | google_ads_daily, meta_ads_daily | CRITICAL | `null` |
| DQ13 | Campaign names and platform scope | Referential Integrity | google_ads_daily, meta_ads_daily | CRITICAL | `null` |
| DQ14 | Meta ad set key | Referential Integrity | meta_ads_daily | CRITICAL | `["A1", "A2"]` |
| DQ15 | CRM transaction and lifecycle integrity | Consistency | crm_subscriptions | CRITICAL | `{"billing_days": 30}` |
| DQ16 | Expected calendar days | Temporal Coverage | * | CRITICAL | `null` |
| DQ17 | Expected daily export combinations | Completeness | ga4_daily, google_ads_daily, meta_ads_daily | WARNING | `null` |
| DQ18 | Incomplete daily load | Completeness | ga4_daily, google_ads_daily, meta_ads_daily | CRITICAL | `0.8` |
| DQ19 | Export recency | Freshness | * | WARNING | `0` |
| DQ20 | CRM signup has aligned GA4 slice | Cross-source Reconciliation | crm_subscriptions | WARNING | `null` |
| DQ21 | Canonical formatting corrections | Standardization | ga4_daily | INFO | `null` |
| DQ22 | Nonempty export | Completeness | * | CRITICAL | `1` |

## Policy decisions

- Day coverage is measured against `dim_date`. For GA4, the expected physical grid excludes UTM fields so invalid attribution is not double counted as a missing physical slice.
- A daily grid below 80% completeness is a critical hold; observed coverage at or above 80% but below 100% is a warning. This is a conservative policy for this simulation, not a trained threshold. Full missing dates are critical regardless of grid severity.
- Freshness allows zero days between the reference cutoff and latest seen date in this closed snapshot. Use an explicit as-of date and threshold for a live deployment.
- Row-level critical issues quarantine all flagged rows, including all records carrying a duplicated key. The CRM unique transaction ID is its natural key; customer IDs intentionally recur across lifecycle events.
- Nonnegative finite measures are required. The funnel contracts apply to the modeled datasets. GA4 key events are not capped by sessions: multiple events per session can be valid in an operational definition.
- For GA4, only case and whitespace normalization of a fully reference-confirmed campaign tuple is allowed. Unknown, contradictory or missing values are not automatically repaired.
- CRM checks dates, allowed lifecycle states, billing cadence, stable attributes, reference attribution, and zero revenue on cancellations. The engine does not treat an otherwise plausible lower transaction amount as proof of corruption.
- CRM/GA4 reconciliation is structural only. Trends, magnitude ratio anomalies and performance shifts are deferred.
