# Anomaly Summary | Baseline

Run `225e7d303c5a008e1cbf`. Detector time: 48.286 s.
Alerts: 7800; consolidated incidents: 6214.

## Scope

Monitoring profiles with evaluable KPI observations: ad_conversion_rate, cancellations, conversions, cpa, ctr, engagement_rate, events_per_session, key_events, new_subscriptions, platform_roas, renewals, revenue, sessions, spend.
Catalog KPIs without an evaluable profile/observation: active_subscribers, arpu, cac, churn_rate, clicks, conversion_value, cpc, cpm, engaged_sessions, impressions, mrr, new_customers, session_conversion_rate, users.
Separately evaluated cross-source relationships: ga4_events_per_signup, platform_conversions_per_signup, revenue_per_paid_eur.

## Alert counts by severity

- LOW: 0
- MEDIUM: 2968
- HIGH: 4472
- CRITICAL: 360

Candidate alerts describe deviations, not independently confirmed business problems. Natural variance and synthetic ramp-up can trigger alerts even in the clean baseline. See the evidence CSV for methods and prior samples.

## Clean-run alert review

- `spend`: 3082 alerts. Review reference spread and seasonal variation before classifying a cause.
- `platform_roas`: 2477 alerts. Review reference spread and seasonal variation before classifying a cause.
- `cpa`: 1028 alerts. Review reference spread and seasonal variation before classifying a cause.
- `conversions`: 455 alerts. Review reference spread and seasonal variation before classifying a cause.
- `ctr`: 359 alerts. Review reference spread and seasonal variation before classifying a cause.
- `revenue_per_paid_eur`: 282 alerts. Review reference spread and seasonal variation before classifying a cause.
- `sessions`: 37 alerts. Review reference spread and seasonal variation before classifying a cause.
- `renewals`: 29 alerts. Review reference spread and seasonal variation before classifying a cause.
- `cancellations`: 26 alerts. Review reference spread and seasonal variation before classifying a cause.
- `events_per_session`: 25 alerts. Review reference spread and seasonal variation before classifying a cause.

## Figure omissions

None.
