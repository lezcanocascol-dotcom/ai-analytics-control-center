# Frozen Holdout Evaluation

Both detectors consumed the same authorized Phase 04 inputs generated from the independent synthetic split.

| Detector | Unit | Volume | TP | FP proxy | FN | Evaluable | Precision proxy | Recall | F1 | Coverage |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| detector_v1 | alert | 3327 | 12 | 3315 | 3 | 15/21 | 0.36% | 80.00% | 0.72% | 71.43% |
| detector_v1 | incident | 2630 | 12 | 2618 | 3 | 15/21 | 0.46% | 80.00% | 0.91% | 71.43% |
| detector_v1 | actionable | 2630 | 12 | 2618 | 3 | 15/21 | 0.46% | 80.00% | 0.91% | 71.43% |
| detector_v1 | alert_shared_native | 3061 | 12 | 3049 | 3 | 15/18 | 0.39% | 80.00% | 0.78% | 83.33% |
| seasonal_conservative | alert | 70 | 8 | 62 | 11 | 19/21 | 11.43% | 42.11% | 17.98% | 90.48% |
| seasonal_conservative | incident | 59 | 8 | 51 | 11 | 19/21 | 13.56% | 42.11% | 20.51% | 90.48% |
| seasonal_conservative | actionable | 59 | 8 | 51 | 11 | 19/21 | 13.56% | 42.11% | 20.51% | 90.48% |
| seasonal_conservative | alert_shared_native | 69 | 7 | 62 | 9 | 16/18 | 10.14% | 43.75% | 16.47% | 88.89% |

Alert reduction: 97.90%. Reviews: 59 total, mean 0.66 per day, peak 3. Critical episodes preserved: 7/7.
A review target is not a minimum quota. Unmatched outputs are protocol proxies, not verified false alarms. All results relate to the synthetic model.

## Frozen holdout alert-level target checks

- Alert reduction: 97.90% (> 95.00% target, met).
- Recall: 42.11% (>= 90.00% target, not met).
- Precision proxy: 11.43% (>= 80.00% target, not met).
- F1: 17.98% (>= 85.00% target, not met).
- Coverage: 90.48% (>= 90.00% target, met).

See the comparison workbook for scenario, shared-scope, episode, and queue comparisons.
