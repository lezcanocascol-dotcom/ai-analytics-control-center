# Final Hybrid Holdout Evaluation

All versions consumed the same authorized new KPI inputs. Unmatched outputs are a protocol proxy, not verified false alarms.

| Detector | Unit | Volume | TP | FP proxy | FN | Precision | Recall | F1 | Coverage | All-case hit fraction |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| detector_v3_sensitive | alert | 5541 | 21 | 5520 | 6 | 0.38% | 77.78% | 0.75% | 100.00% | 77.78% |
| detector_v3_sensitive | incident | 4098 | 21 | 4077 | 6 | 0.51% | 77.78% | 1.02% | 100.00% | 77.78% |
| detector_v3_sensitive | actionable | 1144 | 20 | 1124 | 7 | 1.75% | 74.07% | 3.42% | 100.00% | 74.07% |
| detector_v1 | alert | 4852 | 14 | 4838 | 5 | 0.29% | 73.68% | 0.57% | 70.37% | 51.85% |
| detector_v1 | incident | 3776 | 14 | 3762 | 5 | 0.37% | 73.68% | 0.74% | 70.37% | 51.85% |
| detector_v1 | actionable | 3776 | 14 | 3762 | 5 | 0.37% | 73.68% | 0.74% | 70.37% | 51.85% |
| detector_v2 | alert | 152 | 8 | 144 | 14 | 5.26% | 36.36% | 9.20% | 81.48% | 29.63% |
| detector_v2 | incident | 133 | 8 | 125 | 14 | 6.02% | 36.36% | 10.32% | 81.48% | 29.63% |
| detector_v2 | actionable | 133 | 8 | 125 | 14 | 6.02% | 36.36% | 10.32% | 81.48% | 29.63% |

See the workbook and CSVs for critical-label, common-cohort, workload, delay, and per-event assessments.

## Detector v3 experimental targets at incident level

- precision: 0.51% versus 80.00% target (not met).
- recall: 77.78% versus 90.00% target (not met).
- f1: 1.02% versus 85.00% target (not met).
- coverage: 100.00% versus 90.00% target (met).

This is a synthetic experiment. Workload is retrospective and severity is heuristic. The evidence supports portfolio demonstration and supervised research, not unattended operational deployment.
