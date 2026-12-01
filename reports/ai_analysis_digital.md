# Business Brief | baseline

Snapshot: 2026-03-31. Analysis: `A-28c75d3dc2216133`.

**Draft. Human review required.**

Sessions increased while the engagement rate and key event count declined from the prior day. The channel and landing page breakdowns provide starting points for review, not evidence that tracking changed.

## Executive priority list
- `K-sessions`: sessions
- `K-engagement_rate`: engagement_rate
- `K-key_events`: key_events

## Verified findings
- **F1:** Sessions increased from the prior day, but key events fell and the engagement rate was lower. [`K-sessions`, `K-key_events`, `K-engagement_rate`]
  - `K-sessions.current_value`: 52985 count
  - `K-sessions.previous_value`: 51558 count
  - `K-key_events.current_value`: 3488 count
  - `K-key_events.previous_value`: 3542 count
  - `K-engagement_rate.current_value`: 0.608304237 ratio
- **F2:** Email and organic search both contributed substantial session volume. The home and pricing pages were close in observed sessions. [`W-channel-1`, `W-channel-2`, `W-landing_page-1`, `W-landing_page-2`]
  - `W-channel-1.current_value`: 8030 count
  - `W-channel-2.current_value`: 7967 count
  - `W-landing_page-1.current_value`: 17721 count
  - `W-landing_page-2.current_value`: 17713 count

## Hypotheses, not confirmed causes
- Hypothesis: A change in the mix of traffic could partly account for the difference between session and engagement movements. Missing: Comparable historical channel mix and event definitions are not included. (K-sessions, K-engagement_rate, W-channel-1)

## Investigations

## Recommended actions
- Compare same-grain sessions and event counts by channel and landing page before investigating a possible tracking change. (Digital Analytics; F1, F2, L-MET)

## Unavailable metrics, quality flags and limitations
- `K-session_conversion_rate`: UNAVAILABLE. No session-level conversion flag or independently identified converted sessions in the export. No session-level conversion flag or independently identified converted sessions in the export.
- `L-SYN`: LIMITATION. Synthetic data. This run supports explanation and supervised demonstration, not causal inference or external validity.
- `L-MET`: LIMITATION. Advertising conversion value is not CRM revenue. Key events are not evidence of converted sessions. Zero, null and unavailable are different states.
- `L-BASE`: LIMITATION. Clean baseline means quality checks passed, not that every movement is normal or that incidents were tested in this snapshot.

## Open questions
- Does the engagement change persist when comparing channels and landing pages over equivalent periods?

## Evidence index
- `K-sessions`: `data/processed/kpis/baseline/fact_kpi_daily.csv` (['2026-03-31', 'sessions', 'ALL']); `data/processed/kpis/baseline/fact_kpi_comparisons.csv` (['2026-03-31', 'sessions', 'ALL', 'DOD/WOW'])
- `K-key_events`: `data/processed/kpis/baseline/fact_kpi_daily.csv` (['2026-03-31', 'key_events', 'ALL']); `data/processed/kpis/baseline/fact_kpi_comparisons.csv` (['2026-03-31', 'key_events', 'ALL', 'DOD/WOW'])
- `K-engagement_rate`: `data/processed/kpis/baseline/fact_kpi_daily.csv` (['2026-03-31', 'engagement_rate', 'ALL']); `data/processed/kpis/baseline/fact_kpi_comparisons.csv` (['2026-03-31', 'engagement_rate', 'ALL', 'DOD/WOW'])
- `W-channel-1`: `data/processed/kpis/baseline/fact_digital_analytics_daily.csv` (['2026-03-31', 'channel', 'Email'])
- `W-channel-2`: `data/processed/kpis/baseline/fact_digital_analytics_daily.csv` (['2026-03-31', 'channel', 'Organic Search'])
- `W-landing_page-1`: `data/processed/kpis/baseline/fact_digital_analytics_daily.csv` (['2026-03-31', 'landing_page', '/'])
- `W-landing_page-2`: `data/processed/kpis/baseline/fact_digital_analytics_daily.csv` (['2026-03-31', 'landing_page', '/pricing'])
- `K-session_conversion_rate`: `data/processed/kpis/baseline/fact_kpi_daily.csv` (['2026-03-31', 'session_conversion_rate', 'ALL']); `data/processed/kpis/baseline/fact_kpi_comparisons.csv` (['2026-03-31', 'session_conversion_rate', 'ALL', 'DOD/WOW'])
- `L-SYN`: `docs/ai_limitations.md` (L-SYN)
- `L-MET`: `docs/ai_limitations.md` (L-MET)
- `L-BASE`: `docs/ai_limitations.md` (L-BASE)
