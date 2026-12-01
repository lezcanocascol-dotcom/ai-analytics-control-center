# KPI Catalog

Machine-readable definitions are in `config/kpi_definitions.json`.

| KPI | Operands and formula | Unit | Aggregation | Limitations |
| --- | --- | --- | --- | --- |
| `impressions` | `impressions` | count | sum | Platform-attributed; conversion value is not CRM revenue. |
| `clicks` | `clicks` | count | sum | Platform-attributed; conversion value is not CRM revenue. |
| `spend` | `spend` | EUR | sum | Platform-attributed; conversion value is not CRM revenue. |
| `conversions` | `conversions` | count | sum | Platform-attributed; conversion value is not CRM revenue. |
| `conversion_value` | `conversion_value` | EUR | sum | Platform-attributed; conversion value is not CRM revenue. |
| `ctr` | `clicks / impressions` | ratio | ratio_of_sums | Recomputed from platform operands; attributed value does not equal CRM revenue. |
| `cpc` | `spend / clicks` | EUR | ratio_of_sums | Recomputed from platform operands; attributed value does not equal CRM revenue. |
| `cpm` | `spend / impressions * 1000` | EUR per 1000 | ratio_of_sums | Recomputed from platform operands; attributed value does not equal CRM revenue. |
| `cpa` | `spend / conversions` | EUR | ratio_of_sums | Recomputed from platform operands; attributed value does not equal CRM revenue. |
| `ad_conversion_rate` | `conversions / clicks` | ratio | ratio_of_sums | Recomputed from platform operands; attributed value does not equal CRM revenue. |
| `platform_roas` | `conversion_value / spend` | ratio | ratio_of_sums | Recomputed from platform operands; attributed value does not equal CRM revenue. |
| `users` | `users` | count | exact_slice_only | Only the original GA4 slice count is valid; unique users across slices or dates cannot be deduplicated. |
| `sessions` | `sessions` | count | sum |  |
| `engaged_sessions` | `engaged_sessions` | count | sum |  |
| `key_events` | `key_events` | count | sum |  |
| `engagement_rate` | `engaged_sessions / sessions` | ratio | ratio_of_sums |  |
| `events_per_session` | `key_events / sessions` | ratio | ratio_of_sums | Events per session is not the fraction of sessions with conversion. |
| `session_conversion_rate` | `sessions_with_conversion / sessions` | ratio | ratio_of_sums | No session-level conversion flag or independently identified converted sessions in the export. |
| `revenue` | `revenue` | EUR | sum | One synthetic subscription per signup; attributed to acquisition campaign, not device. |
| `new_customers` | `new_customers` | count | sum | One synthetic subscription per signup; attributed to acquisition campaign, not device. |
| `new_subscriptions` | `new_subscriptions` | count | sum | One synthetic subscription per signup; attributed to acquisition campaign, not device. |
| `renewals` | `renewals` | count | sum | One synthetic subscription per signup; attributed to acquisition campaign, not device. |
| `cancellations` | `cancellations` | count | sum | One synthetic subscription per signup; attributed to acquisition campaign, not device. |
| `active_subscribers` | `closing_active` | count | end_of_period | End-of-period stock from the zero-opening synthetic lifecycle. |
| `mrr` | `closing_mrr` | EUR | end_of_period | Modeled run rate: sum of contracted monthly plan prices of closing active subscribers; not cash revenue. |
| `arpu` | `revenue / active_during_period` | EUR | window | CRM revenue divided by customers active at any time in the interval (opening active plus signups). |
| `churn_rate` | `opening_cohort_cancellations / opening_active` | ratio | window | Cancellations from the opening cohort divided by opening active customers. Excludes same-window signups. |
| `cac` | `paid_spend / paid_new_customers` | EUR | paid_aligned_ratio | Paid acquisition spend divided by CRM signups attributed to the same paid campaign/date/country. Not incremental or fully loaded CAC. |
