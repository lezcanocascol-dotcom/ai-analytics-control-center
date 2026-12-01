# End-to-End Verification

| Case | Evidence | Classification |
| --- | --- | --- |
| A Clean | Phase 08 successful baseline daily/weekly benchmarks and Phase 07 B detailed report | Synthetic data / real execution |
| B Blocked | Phase 07 A gate recorded GA4 and Google Ads blocked | Synthetic data / real execution, rechecked |
| C Incomplete | A quality rules DQ17 and DQ18 and retained coverage gaps | Injected synthetic input / real execution |
| D Duplicates | A quality rule DQ03 | Injected synthetic input / real execution |
| E Unavailable | B lacks a valid session conversion rate | Real evidence check |
| F Business performance | Phase 07 C and independent Phase 08 incident replay | Injected synthetic input / real execution |
| G Invalid AI | Six real response checks and the separate Phase 07 fixtures | Actual replies and labeled fixture, not pooled |
| H Exhaustion | Two retries in Phase 07 D then fallback | Controlled invalid responses |
| I No AI | Deterministic report retained through fallback | Controlled end-to-end execution |
| J Idempotence | Phase 08 independent replay for each mode | Real execution |
| K Module error | Injected detector RuntimeError and failed audit | Controlled fault test |
| L Recovery | Explicit revision succeeded; failed audit unchanged | Real rerun with detector restored |

See `logs/pytest_phase08.txt`, `logs/independent_workflow_check.json` and preserved Phase 07 artifacts. No timer dispatch was tested.
