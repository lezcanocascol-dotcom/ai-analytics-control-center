# Aggregation Rules

| Output | Grain |
| --- | --- |
| `fact_marketing_daily.csv` | Date, channel, platform source, campaign ID, country, device; Meta ad sets rolled up |
| `fact_digital_analytics_daily.csv` | Original GA4 slice: date, landing page, UTM source and medium, campaign, device, country; channel and source also included |
| `fact_business_daily.csv` | Date, acquisition channel, CRM source, campaign ID, country, subscription plan |
| `fact_paid_cac_daily.csv` | Date, paid channel, platform source, campaign ID, country |
| `fact_kpi_daily/weekly/monthly.csv` | KPI ID, period start/end and scope (all required sources or one paid platform) |
| `fact_kpi_period_summary.csv` | KPI ID and scope over the full modeled horizon |
| `fact_kpi_comparisons.csv` | Evaluation date, comparison mode, KPI ID and scope |
| `kpi_availability.csv` | KPI ID and scope, coverage counts and full-period status |

Advertising conversion value belongs to the platform; CRM payments are business revenue. CRM does not identify a device. Campaign/country attribution comes from acquisition data, not a reconstruction of ad exposure. GA4 users are not summed as a distinct KPI beyond their original slice. Count and monetary flows are additive, ratios are recomputed from window operands, and closing subscriber count and MRR are snapshots rather than sums of daily stocks.

MRR uses recurring plan prices from the modeled 30-day subscription contract and closing active customers. Revenue sums observed CRM amounts. ARPU uses customers active at any time during the window, while churn uses cancellations among the active opening cohort. The ledger starts with zero customers and the first full-horizon churn denominator is zero. CAC is paid spend divided by CRM signups at matching date, paid campaign, and country. A known paid slice with no authorized signup has zero signups; a missing ad row never implies zero spend. This is attributed acquisition cost, not incrementality or fully loaded CAC.

DoD compares the previous date; WoW compares the same weekday seven days earlier. MoM compares equal elapsed calendar days month to date and returns incomplete if a comparable prior interval does not exist. Previous 7/28 days compare adjacent equal-length trailing windows. Rolling 7/14/28 days use data through the evaluation date, inclusive. For ratios the rolling result is recomputed from the interval operands; for flows and stocks the rolling-average column is the mean of daily values. All weekly facts use Monday through Sunday, and monthly facts use entire calendar months. An incomplete boundary period has no official value. Relative change is blank if the previous value is zero.
