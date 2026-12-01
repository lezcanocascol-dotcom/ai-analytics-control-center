# Business Brief | baseline

Snapshot: 2026-03-31. Analysis: `A-52e2580514ad58b2`.

**Draft. Human review required.**

Customer counts increased while subscription revenue was nearly flat; renewals fell and cancellations rose. Paid-media efficiency improved on platform measures, but attributed results are not CRM revenue. Investigate retention and reconcile the revenue movement. Synthetic baseline evidence supports explanation, not causal inference or external validity.

## Executive priority list
- `K-renewals`: renewals
- `K-cancellations`: cancellations
- `K-revenue`: revenue

## Verified findings
- **F1:** CRM revenue edged up while new subscriptions rose. [`K-revenue`, `K-new_subscriptions`]
  - `K-revenue.current_value`: 31035.0 EUR
  - `K-revenue.absolute_change`: 90.0 EUR
  - `K-new_subscriptions.current_value`: 824.0 count
  - `K-new_subscriptions.absolute_change`: 48.0 count
- **F2:** Renewals declined as cancellations and churn increased. [`K-renewals`, `K-cancellations`, `K-churn_rate`]
  - `K-renewals.absolute_change`: -46.0 count
  - `K-cancellations.absolute_change`: 24.0 count
  - `K-churn_rate.percentage_change`: 0.2180534104 ratio
- **F3:** Paid acquisition cost rose despite improved platform efficiency. [`K-cac`, `K-cpa`, `K-platform_roas`]
  - `K-cac.percentage_change`: 0.0327884959 ratio
  - `K-cpa.percentage_change`: -0.052326887 ratio
  - `K-platform_roas.percentage_change`: 0.0552161776 ratio

## Hypotheses, not confirmed causes
- Hypothesis: Renewal and cancellation movements may explain why new subscriptions did not translate into stronger revenue. Missing: Cohort-level subscription values and cancellation reasons. (K-revenue, K-new_subscriptions, K-renewals, K-cancellations)

## Investigations

## Recommended actions
- Review renewal and cancellation cohorts, reasons, and subscription values; have an analyst verify the comparison before drawing conclusions. (Finance and customer success; F1, F2, L-SYN, L-BASE)

## Unavailable metrics, quality flags and limitations
- `K-session_conversion_rate`: UNAVAILABLE. No session-level conversion flag or independently identified converted sessions in the export. No session-level conversion flag or independently identified converted sessions in the export.
- `L-SYN`: LIMITATION. Synthetic data. This run supports explanation and supervised demonstration, not causal inference or external validity.
- `L-MET`: LIMITATION. Advertising conversion value is not CRM revenue. Key events are not evidence of converted sessions. Zero, null and unavailable are different states.
- `L-BASE`: LIMITATION. Clean baseline means quality checks passed, not that every movement is normal or that incidents were tested in this snapshot.

## Open questions
- Do cohort values or cancellation reasons explain the divergence between new subscriptions and revenue?

## Evidence index
- `L-SYN`: `docs/ai_limitations.md` (L-SYN)
- `L-MET`: `docs/ai_limitations.md` (L-MET)
- `L-BASE`: `docs/ai_limitations.md` (L-BASE)
- `K-revenue`: `data/processed/kpis/baseline/fact_kpi_daily.csv` (['2026-03-31', 'revenue', 'ALL']); `data/processed/kpis/baseline/fact_kpi_comparisons.csv` (['2026-03-31', 'revenue', 'ALL', 'DOD/WOW'])
- `K-new_subscriptions`: `data/processed/kpis/baseline/fact_kpi_daily.csv` (['2026-03-31', 'new_subscriptions', 'ALL']); `data/processed/kpis/baseline/fact_kpi_comparisons.csv` (['2026-03-31', 'new_subscriptions', 'ALL', 'DOD/WOW'])
- `K-renewals`: `data/processed/kpis/baseline/fact_kpi_daily.csv` (['2026-03-31', 'renewals', 'ALL']); `data/processed/kpis/baseline/fact_kpi_comparisons.csv` (['2026-03-31', 'renewals', 'ALL', 'DOD/WOW'])
- `K-cancellations`: `data/processed/kpis/baseline/fact_kpi_daily.csv` (['2026-03-31', 'cancellations', 'ALL']); `data/processed/kpis/baseline/fact_kpi_comparisons.csv` (['2026-03-31', 'cancellations', 'ALL', 'DOD/WOW'])
- `K-churn_rate`: `data/processed/kpis/baseline/fact_kpi_daily.csv` (['2026-03-31', 'churn_rate', 'ALL']); `data/processed/kpis/baseline/fact_kpi_comparisons.csv` (['2026-03-31', 'churn_rate', 'ALL', 'DOD/WOW'])
- `K-cac`: `data/processed/kpis/baseline/fact_kpi_daily.csv` (['2026-03-31', 'cac', 'ALL']); `data/processed/kpis/baseline/fact_kpi_comparisons.csv` (['2026-03-31', 'cac', 'ALL', 'DOD/WOW'])
- `K-cpa`: `data/processed/kpis/baseline/fact_kpi_daily.csv` (['2026-03-31', 'cpa', 'ALL']); `data/processed/kpis/baseline/fact_kpi_comparisons.csv` (['2026-03-31', 'cpa', 'ALL', 'DOD/WOW'])
- `K-platform_roas`: `data/processed/kpis/baseline/fact_kpi_daily.csv` (['2026-03-31', 'platform_roas', 'ALL']); `data/processed/kpis/baseline/fact_kpi_comparisons.csv` (['2026-03-31', 'platform_roas', 'ALL', 'DOD/WOW'])
- `K-session_conversion_rate`: `data/processed/kpis/baseline/fact_kpi_daily.csv` (['2026-03-31', 'session_conversion_rate', 'ALL']); `data/processed/kpis/baseline/fact_kpi_comparisons.csv` (['2026-03-31', 'session_conversion_rate', 'ALL', 'DOD/WOW'])
