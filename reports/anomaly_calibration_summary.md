# Anomaly Calibration Summary

Chosen candidate: `seasonal_conservative`. Any candidate met both preselection bounds: False.

## Detector v1 diagnostic

7734 of 7800 clean alerts were at native grain. There were 1744 consecutive repeats on the same stream and 3067 multi-evidence rows. V1 already deduplicates methods within a row, not adjacent dates. Alert evidence windows did not include the current date.
V1 accepts an OR of statistical, business and paired checks. Frequent common evidence includes ROAS_SHIFT, same_weekday, and percentage_change. That confirms redundant alert opportunities, not a bug in the join grain. Candidate floors and a selective one-method-per-KPI policy reduce the number of simultaneous triggers.

## Calibration ranking

| Candidate | Incidents | Evaluable cases | Detected | Incident F1 | Daily review mean |
| --- | ---: | ---: | ---: | ---: | ---: |
| seasonal_conservative | 58 | 17/21 | 4 | 10.67% | 0.64 |
| ewma_balanced | 124 | 18/21 | 5 | 7.04% | 1.38 |
| seasonal_balanced | 213 | 18/21 | 7 | 6.06% | 2.36 |
| median_balanced | 167 | 18/21 | 5 | 5.41% | 1.86 |
| seasonal_sensitive | 377 | 18/21 | 10 | 5.06% | 4.06 |

No threshold changes followed holdout evaluation. See [holdout results](holdout_evaluation_report.md).
