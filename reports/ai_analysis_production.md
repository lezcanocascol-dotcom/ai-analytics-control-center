# Business Brief | production

Snapshot: 2026-03-31. Analysis: `A-1d5c1c6f695e1ac7`.

**Draft. Human review required.**

CRM revenue edged up and new subscriptions increased. Meta spend rose while attributed conversions fell. Combined paid results and web traffic are unavailable. Review the flagged Meta spend segments before drawing conclusions about efficiency.

## Executive priority list
- `I-INDEX`: detector_v3
- `K-revenue`: revenue
- `K-spend-meta`: spend
- `Q2`: ga4_daily
- `Q3`: google_ads_daily

## Verified findings
- **F1:** CRM revenue and new subscriptions increased from the prior day. [`K-revenue`, `K-new_subscriptions`]
  - `K-revenue.current_value`: 31035 EUR
  - `K-revenue.absolute_change`: 90 EUR
  - `K-new_subscriptions.current_value`: 824 count
- **F2:** In the authorized Meta scope, spend rose while platform conversions fell. [`K-spend-meta`, `K-conversions-meta`]
  - `K-spend-meta.current_value`: 4725.85 EUR
  - `K-conversions-meta.current_value`: 558 count
  - `K-conversions-meta.previous_value`: 566 count
- **F3:** The selected campaign slices exceeded their own prior spend expectations. These are review candidates, not confirmed incidents. [`I1`, `I2`, `I3`, `I-INDEX`]
  - `I1.current_value`: 197.05
  - `I1.expected_value`: 79.74
  - `I2.current_value`: 120.29
  - `I3.current_value`: 118.31
  - `I-INDEX.current_value`: 22

## Hypotheses, not confirmed causes
- Hypothesis: Changes in delivery mix could account for some of the Meta spend movement. Missing: Campaign delivery records and stable attribution comparisons are missing. (K-spend-meta, K-conversions-meta)

## Investigations

### I1 | Paid Media
Mobile spend exceeded the prior expectation for a campaign in the Netherlands.
- Hypothesis: A delivery change may have increased eligible impressions.
- Missing: Delivery history and change records.
- Investigate: Compare same-slice spend and impression delivery with the campaign export.
- Next: Reconcile spend and document any verified discrepancy. (Paid Media). Human review required.

### I2 | Paid Media
A separate Dutch mobile campaign slice also had spend above expectation.
- Hypothesis: A change in placement mix may have shifted costs.
- Missing: Placement and attribution detail.
- Investigate: Review placement spend and platform conversion coverage for the flagged slice.
- Next: Identify which placements account for the difference, if any. (Paid Media). Human review required.

### I3 | Data Quality
The German desktop slice adds a separate review point, not proof of a shared cause.
- Hypothesis: Export scope or delivery mix may differ from the recent reference.
- Missing: Source receipt and desktop delivery breakdown.
- Investigate: Verify the export scope, then compare desktop delivery and spend.
- Next: Record verified coverage and pass the result to the campaign owner. (Data Quality and Paid Media). Human review required.

## Recommended actions
- Reconcile the flagged spend against export coverage and review campaign delivery before interpreting efficiency. (Paid Media and Analytics; F2, F3, L-V3)

## Unavailable metrics, quality flags and limitations
- `K-spend`: UNAVAILABLE. Platform-attributed; conversion value is not CRM revenue. google_ads_daily: FAILED (DQ03; DQ18)
- `K-conversions`: UNAVAILABLE. Platform-attributed; conversion value is not CRM revenue. google_ads_daily: FAILED (DQ03; DQ18)
- `K-ctr`: UNAVAILABLE. Recomputed from platform operands; attributed value does not equal CRM revenue. google_ads_daily: FAILED (DQ03; DQ18)
- `K-cpc`: UNAVAILABLE. Recomputed from platform operands; attributed value does not equal CRM revenue. google_ads_daily: FAILED (DQ03; DQ18)
- `K-cpa`: UNAVAILABLE. Recomputed from platform operands; attributed value does not equal CRM revenue. google_ads_daily: FAILED (DQ03; DQ18)
- `K-platform_roas`: UNAVAILABLE. Recomputed from platform operands; attributed value does not equal CRM revenue. google_ads_daily: FAILED (DQ03; DQ18)
- `K-sessions`: UNAVAILABLE. ga4_daily: FAILED (DQ04; DQ10)
- `K-key_events`: UNAVAILABLE. ga4_daily: FAILED (DQ04; DQ10)
- `K-engagement_rate`: UNAVAILABLE. ga4_daily: FAILED (DQ04; DQ10)
- `K-session_conversion_rate`: UNAVAILABLE. No session-level conversion flag or independently identified converted sessions in the export. ga4_daily: FAILED (DQ04; DQ10); No session-level conversion flag or independently identified converted sessions in the export.
- `K-cac`: UNAVAILABLE. Paid acquisition spend divided by CRM signups attributed to the same paid campaign/date/country. Not incremental or fully loaded CAC. google_ads_daily: FAILED (DQ03; DQ18)
- `Q2`: QUALITY_WARNING. FAILED: DQ04; DQ10
- `Q3`: QUALITY_WARNING. FAILED: DQ03; DQ18
- `Q4`: QUALITY_WARNING. PASSED_WITH_WARNINGS: DQ17
- `DQ-DQ04-ga4_daily`: QUALITY_WARNING. DQ04: Investigate all members of each duplicate key.; locations in cited records.
- `DQ-DQ10-ga4_daily`: QUALITY_WARNING. DQ10: Verify attribution mapping; do not guess an unknown UTM.; locations in cited records.
- `DQ-DQ03-google_ads_daily`: QUALITY_WARNING. DQ03: Retrieve original field values; do not impute.; locations in cited records.
- `DQ-DQ18-google_ads_daily`: QUALITY_WARNING. DQ18: Block the source until daily coverage is restored.; locations in cited records.
- `DQ-DQ17-meta_ads_daily`: QUALITY_WARNING. DQ17: Reload the affected date and combinations.; locations in cited records.
- `L-SYN`: LIMITATION. Synthetic data. This run supports explanation and supervised demonstration, not causal inference or external validity.
- `L-MET`: LIMITATION. Advertising conversion value is not CRM revenue. Key events are not evidence of converted sessions. Zero, null and unavailable are different states.
- `L-V3`: LIMITATION. Detector v3 is experimental with low held-out protocol precision. Detected and prioritized cases are not human-confirmed.

## Open questions
- Were delivery changes or export inconsistencies present in the flagged slices?

## Evidence index
- `K-revenue`: `data/processed/kpis/production/fact_kpi_daily.csv` (['2026-03-31', 'revenue', 'ALL']); `data/processed/kpis/production/fact_kpi_comparisons.csv` (['2026-03-31', 'revenue', 'ALL', 'DOD/WOW'])
- `K-new_subscriptions`: `data/processed/kpis/production/fact_kpi_daily.csv` (['2026-03-31', 'new_subscriptions', 'ALL']); `data/processed/kpis/production/fact_kpi_comparisons.csv` (['2026-03-31', 'new_subscriptions', 'ALL', 'DOD/WOW'])
- `K-spend-meta`: `data/processed/kpis/production/fact_kpi_daily.csv` (['2026-03-31', 'spend', 'meta_ads_daily']); `data/processed/kpis/production/fact_kpi_comparisons.csv` (['2026-03-31', 'spend', 'meta_ads_daily', 'DOD/WOW'])
- `K-conversions-meta`: `data/processed/kpis/production/fact_kpi_daily.csv` (['2026-03-31', 'conversions', 'meta_ads_daily']); `data/processed/kpis/production/fact_kpi_comparisons.csv` (['2026-03-31', 'conversions', 'meta_ads_daily', 'DOD/WOW'])
- `I1`: `data/processed/hybrid/production_shadow/detector_v3/candidates.csv` (7645f0047364ea4e4ad5); `data/processed/hybrid/production_shadow/detector_v3/actionable.csv` (6fd590a1003628850b3f); `data/processed/hybrid/production_shadow/detector_v3/availability.csv` (['2026-03-30', 'meta_ads_daily', 'spend', '{"campaign": "C0201", "country": "NL", "device": "mobile"}'])
- `I2`: `data/processed/hybrid/production_shadow/detector_v3/candidates.csv` (b1bebc351787dd4afebf); `data/processed/hybrid/production_shadow/detector_v3/actionable.csv` (b7235dace26eb5c832eb); `data/processed/hybrid/production_shadow/detector_v3/availability.csv` (['2026-03-30', 'meta_ads_daily', 'spend', '{"campaign": "C0202", "country": "NL", "device": "mobile"}'])
- `I3`: `data/processed/hybrid/production_shadow/detector_v3/candidates.csv` (40b4176cef00e1e6301d); `data/processed/hybrid/production_shadow/detector_v3/actionable.csv` (e73bd2aa5ac0d94db927); `data/processed/hybrid/production_shadow/detector_v3/availability.csv` (['2026-03-30', 'meta_ads_daily', 'spend', '{"campaign": "C0201", "country": "DE", "device": "desktop"}'])
- `I-INDEX`: `data/processed/ai_interpretation/production/executive_priority_list.json` (2026-03-31); `data/processed/hybrid/production_shadow/detector_v3/actionable.csv` (2026-03-31)
- `K-spend`: `data/processed/kpis/production/fact_kpi_daily.csv` (['2026-03-31', 'spend', 'ALL']); `data/processed/kpis/production/fact_kpi_comparisons.csv` (['2026-03-31', 'spend', 'ALL', 'DOD/WOW'])
- `K-conversions`: `data/processed/kpis/production/fact_kpi_daily.csv` (['2026-03-31', 'conversions', 'ALL']); `data/processed/kpis/production/fact_kpi_comparisons.csv` (['2026-03-31', 'conversions', 'ALL', 'DOD/WOW'])
- `K-ctr`: `data/processed/kpis/production/fact_kpi_daily.csv` (['2026-03-31', 'ctr', 'ALL']); `data/processed/kpis/production/fact_kpi_comparisons.csv` (['2026-03-31', 'ctr', 'ALL', 'DOD/WOW'])
- `K-cpc`: `data/processed/kpis/production/fact_kpi_daily.csv` (['2026-03-31', 'cpc', 'ALL']); `data/processed/kpis/production/fact_kpi_comparisons.csv` (['2026-03-31', 'cpc', 'ALL', 'DOD/WOW'])
- `K-cpa`: `data/processed/kpis/production/fact_kpi_daily.csv` (['2026-03-31', 'cpa', 'ALL']); `data/processed/kpis/production/fact_kpi_comparisons.csv` (['2026-03-31', 'cpa', 'ALL', 'DOD/WOW'])
- `K-platform_roas`: `data/processed/kpis/production/fact_kpi_daily.csv` (['2026-03-31', 'platform_roas', 'ALL']); `data/processed/kpis/production/fact_kpi_comparisons.csv` (['2026-03-31', 'platform_roas', 'ALL', 'DOD/WOW'])
- `K-sessions`: `data/processed/kpis/production/fact_kpi_daily.csv` (['2026-03-31', 'sessions', 'ALL']); `data/processed/kpis/production/fact_kpi_comparisons.csv` (['2026-03-31', 'sessions', 'ALL', 'DOD/WOW'])
- `K-key_events`: `data/processed/kpis/production/fact_kpi_daily.csv` (['2026-03-31', 'key_events', 'ALL']); `data/processed/kpis/production/fact_kpi_comparisons.csv` (['2026-03-31', 'key_events', 'ALL', 'DOD/WOW'])
- `K-engagement_rate`: `data/processed/kpis/production/fact_kpi_daily.csv` (['2026-03-31', 'engagement_rate', 'ALL']); `data/processed/kpis/production/fact_kpi_comparisons.csv` (['2026-03-31', 'engagement_rate', 'ALL', 'DOD/WOW'])
- `K-session_conversion_rate`: `data/processed/kpis/production/fact_kpi_daily.csv` (['2026-03-31', 'session_conversion_rate', 'ALL']); `data/processed/kpis/production/fact_kpi_comparisons.csv` (['2026-03-31', 'session_conversion_rate', 'ALL', 'DOD/WOW'])
- `K-cac`: `data/processed/kpis/production/fact_kpi_daily.csv` (['2026-03-31', 'cac', 'ALL']); `data/processed/kpis/production/fact_kpi_comparisons.csv` (['2026-03-31', 'cac', 'ALL', 'DOD/WOW'])
- `Q2`: `logs/kpi_engine_run.json` (production/ga4_daily)
- `Q3`: `logs/kpi_engine_run.json` (production/google_ads_daily)
- `Q4`: `logs/kpi_engine_run.json` (production/meta_ads_daily)
- `DQ-DQ04-ga4_daily`: `logs/data_quality_issues.csv` (c359d72c90f04a6c346c-000001); `logs/data_quality_issues.csv` (c359d72c90f04a6c346c-000002)
- `DQ-DQ10-ga4_daily`: `logs/data_quality_issues.csv` (c359d72c90f04a6c346c-000003)
- `DQ-DQ03-google_ads_daily`: `logs/data_quality_issues.csv` (c359d72c90f04a6c346c-000004)
- `DQ-DQ18-google_ads_daily`: `logs/data_quality_issues.csv` (c359d72c90f04a6c346c-000005)
- `DQ-DQ17-meta_ads_daily`: `logs/data_quality_issues.csv` (c359d72c90f04a6c346c-000006)
- `L-SYN`: `docs/ai_limitations.md` (L-SYN)
- `L-MET`: `docs/ai_limitations.md` (L-MET)
- `L-V3`: `docs/ai_limitations.md` (L-V3)
