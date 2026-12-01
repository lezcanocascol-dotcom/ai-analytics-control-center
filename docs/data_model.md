# Synthetic Data Model

All rows are fictional. The default simulation covers 90 consecutive calendar dates and uses EUR throughout. Source counts are not additive business metrics; the combined count only measures file volume.

| Table | Grain and key | Links |
| --- | --- | --- |
| GA4 | Date × landing page × source × medium × campaign × device × country | Calendar date, campaign name, and source/medium channel mapping |
| Google Ads | Date × campaign ID × country × device | Calendar, Paid Search or Display campaigns |
| Meta Ads | Date × campaign ID × ad set × country × device | Calendar, Paid Social campaigns; two synthetic ad sets per campaign |
| CRM | One lifecycle transaction per transaction ID | Calendar for acquisition and transaction dates; campaign ID maps to acquisition channel |
| Campaign dimension | One row per campaign ID; campaign name also unique | Canonical channel and UTM pair |
| Calendar dimension | One row per date | ISO date, weekday name and weekend flag |
| Channel mapping | One row per source and medium pair | Canonical channel |
| Data dictionary | One row per table and field | Types, key roles, foreign keys, grain and business rules |

GA4 sessions vary by day, landing page, country and device. One modeled key event at most is counted per session; a subset yields initial CRM signups. GA4 users are slice-level counts, not deduplicated people across rows. The CRM has no device identifier. Paid-media conversions are simulated separately as click-attributed platform counts with modeled conversion value, not invoice revenue, GA4 key events, or necessarily signups. Cross-source comparisons must align date and attribution grain; exact equality is neither expected nor a quality rule.

CRM customers have synthetic identifiers, a fixed plan/segment, one signup, recurring 30-day renewal opportunities, and at most one terminal cancellation. Cancellations have zero revenue and no subsequent renewal. The first date starts without a pre-existing customer base; the final date right-censors later renewals. There are no refunds, taxes, personal identifiers or claims about real attribution windows. Campaign effects, device conversion differences, weekly seasonality, growth and spend variation are explicit model assumptions rather than estimates.

Clean facts are stored separately under `data/clean/`. Raw facts deliberately contain exceptions. `data/reference/data_dictionary.csv` documents column-level rules; `logs/data_generation_log.json` records verified hashes and counts.
