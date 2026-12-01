# Business Brief | incident

Snapshot: 2027-12-14. Analysis: `A-5b23a6a38fe6a99c`.

**Draft. Human review required.**

Paid spend increased while platform return on ad spend was lower than the prior day. The selected Google Ads spend observations exceeded their prior expectations. Examine source and campaign detail separately to avoid counting the same movement twice. These are experimental investigation leads, not confirmed causes.

## Executive priority list
- `I-INDEX`: detector_v3
- `I2`: spend
- `I1`: spend
- `I3`: spend

## Verified findings
- **F1:** Combined paid spend rose and platform return on ad spend fell from the prior day. [`K-spend`, `K-platform_roas`]
  - `K-spend.current_value`: 3875.24 EUR
  - `K-spend.previous_value`: 3408.57 EUR
  - `K-platform_roas.current_value`: 2.6816403629 ratio
  - `K-platform_roas.previous_value`: 2.7812249712 ratio
- **F2:** The source total and selected lower-level observations were above their respective spend expectations. The flagged scopes may overlap. [`I1`, `I2`, `I3`, `I-INDEX`]
  - `I1.current_value`: 415.71
  - `I1.expected_value`: 267.635
  - `I2.current_value`: 2095.29
  - `I2.expected_value`: 1459.3
  - `I3.current_value`: 82.13
  - `I3.expected_value`: 33.125
  - `I-INDEX.current_value`: 34

## Hypotheses, not confirmed causes
- Hypothesis: A shift in delivery across campaigns could contribute to higher spend without proportional attributed value growth. Missing: Campaign delivery, change history, and attribution maturity are not supplied. (K-spend, K-platform_roas, I2)

## Investigations

### I1 | Paid Media
This campaign is a potential contributor to higher source spend, not a separate amount to add to the source total.
- Hypothesis: Delivery expanded within the campaign.
- Missing: Campaign impressions, click costs and change history.
- Investigate: Compare campaign delivery and unit costs with the prior reference.
- Next: Quantify the campaign contribution after reconciling the source total. (Paid Media). Human review required.

### I2 | Paid Media
The source-level movement sets the scope for the spend investigation.
- Hypothesis: More than one campaign may contribute to the source movement.
- Missing: A complete non-overlapping spend breakdown and delivery logs.
- Investigate: Reconcile the source export against campaign-level daily spend.
- Next: Identify verified contributors and leave unexplained residuals open. (Paid Media Analytics). Human review required.

### I3 | Paid Media
The French mobile slice may help narrow the review but does not establish a broader campaign problem.
- Hypothesis: Mobile placement mix may have changed within this slice.
- Missing: Placement, auction and device delivery detail.
- Investigate: Check slice-level delivery, clicks and spend against comparable history.
- Next: Record whether the movement is present after validating slice coverage. (Paid Media). Human review required.

## Recommended actions
- Reconcile the source total to its non-overlapping campaign slices before assessing performance and attribution. (Paid Media Analytics; F1, F2, L-MET, L-V3)

## Unavailable metrics, quality flags and limitations
- `K-session_conversion_rate`: UNAVAILABLE. No session-level conversion flag or independently identified converted sessions in the export. No session-level conversion flag or independently identified converted sessions in the export.
- `L-SYN`: LIMITATION. Synthetic data. This run supports explanation and supervised demonstration, not causal inference or external validity.
- `L-MET`: LIMITATION. Advertising conversion value is not CRM revenue. Key events are not evidence of converted sessions. Zero, null and unavailable are different states.
- `L-V3`: LIMITATION. Detector v3 is experimental with low held-out protocol precision. Detected and prioritized cases are not human-confirmed.

## Open questions
- Which non-overlapping slices account for the difference after checking the export?

## Evidence index
- `K-spend`: `data/processed/hybrid/holdout/inputs/kpis/fact_kpi_daily.csv` (['2027-12-14', 'spend', 'ALL']); `data/processed/hybrid/holdout/inputs/kpis/fact_kpi_comparisons.csv` (['2027-12-14', 'spend', 'ALL', 'DOD/WOW'])
- `K-platform_roas`: `data/processed/hybrid/holdout/inputs/kpis/fact_kpi_daily.csv` (['2027-12-14', 'platform_roas', 'ALL']); `data/processed/hybrid/holdout/inputs/kpis/fact_kpi_comparisons.csv` (['2027-12-14', 'platform_roas', 'ALL', 'DOD/WOW'])
- `I1`: `data/processed/hybrid/holdout/detector_v3/candidates.csv` (7814873e0f127cfcc380); `data/processed/hybrid/holdout/detector_v3/actionable.csv` (25db2a99c3146afd45ec); `data/processed/hybrid/holdout/detector_v3/availability.csv` (['2027-12-13', 'google_ads_daily', 'spend', '{"campaign": "C0101"}'])
- `I2`: `data/processed/hybrid/holdout/detector_v3/candidates.csv` (5d3506fe0d4861ccd4fb); `data/processed/hybrid/holdout/detector_v3/actionable.csv` (5a6c5e2270c652421f8d); `data/processed/hybrid/holdout/detector_v3/availability.csv` (['2027-12-13', 'google_ads_daily', 'spend', '{}'])
- `I3`: `data/processed/hybrid/holdout/detector_v3/candidates.csv` (094457d75b2080471259); `data/processed/hybrid/holdout/detector_v3/actionable.csv` (643c1e4c8e774c2adf3f); `data/processed/hybrid/holdout/detector_v3/availability.csv` (['2027-12-13', 'google_ads_daily', 'spend', '{"campaign": "C0102", "country": "FR", "device": "mobile"}'])
- `I-INDEX`: `data/processed/ai_interpretation/incident/executive_priority_list.json` (2027-12-14); `data/processed/hybrid/holdout/detector_v3/actionable.csv` (2027-12-14)
- `K-session_conversion_rate`: `data/processed/hybrid/holdout/inputs/kpis/fact_kpi_daily.csv` (['2027-12-14', 'session_conversion_rate', 'ALL']); `data/processed/hybrid/holdout/inputs/kpis/fact_kpi_comparisons.csv` (['2027-12-14', 'session_conversion_rate', 'ALL', 'DOD/WOW'])
- `L-SYN`: `docs/ai_limitations.md` (L-SYN)
- `L-MET`: `docs/ai_limitations.md` (L-MET)
- `L-V3`: `docs/ai_limitations.md` (L-V3)
