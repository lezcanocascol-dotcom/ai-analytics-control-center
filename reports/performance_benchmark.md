# Performance Benchmark

Local deterministic child processes; no AI; seconds unless noted. Replays are separate.

| Mode | Metric | N | Mean | Median | Min | Max | Sample SD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| daily | wall_seconds | 5 | 31.43274 | 32.56220 | 29.47281 | 32.84993 | 1.77915 |
| daily | engine_seconds | 5 | 30.77198 | 31.94490 | 28.78980 | 32.22740 | 1.75563 |
| daily | peak_rss_mib | 5 | 271.05320 | 268.83200 | 267.54700 | 280.32800 | 5.27101 |
| daily | input_validation | 5 | 1.20060 | 1.24154 | 1.05164 | 1.33553 | 0.11601 |
| daily | data_quality | 5 | 3.98214 | 4.06589 | 3.76047 | 4.14992 | 0.19035 |
| daily | quality_gate | 5 | 0.00002 | 0.00002 | 0.00001 | 0.00002 | 0.00000 |
| daily | kpi_calculation | 5 | 9.87214 | 10.16197 | 9.13545 | 10.43359 | 0.64943 |
| daily | hybrid_detection | 5 | 15.16577 | 15.59319 | 14.27599 | 15.86817 | 0.80119 |
| daily | evidence_package | 5 | 0.28736 | 0.27189 | 0.26197 | 0.35717 | 0.03945 |
| daily | report_generation | 5 | 0.08218 | 0.08111 | 0.07417 | 0.09257 | 0.00664 |
| daily | audit_logging | 5 | 0.12073 | 0.12094 | 0.11255 | 0.13000 | 0.00694 |
| weekly | wall_seconds | 5 | 30.20185 | 29.93419 | 29.24985 | 31.23943 | 0.81918 |
| weekly | engine_seconds | 5 | 29.56644 | 29.22730 | 28.60890 | 30.62700 | 0.81421 |
| weekly | peak_rss_mib | 5 | 266.10320 | 264.55900 | 263.68400 | 269.35900 | 2.71876 |
| weekly | input_validation | 5 | 1.19306 | 1.19368 | 1.06373 | 1.30820 | 0.08741 |
| weekly | data_quality | 5 | 3.78728 | 3.78490 | 3.63349 | 3.90358 | 0.11015 |
| weekly | quality_gate | 5 | 0.00002 | 0.00002 | 0.00001 | 0.00005 | 0.00002 |
| weekly | kpi_calculation | 5 | 9.55234 | 9.51786 | 9.09084 | 9.99431 | 0.34369 |
| weekly | hybrid_detection | 5 | 14.38649 | 14.10580 | 13.91887 | 15.47817 | 0.63789 |
| weekly | evidence_package | 5 | 0.25603 | 0.24776 | 0.23404 | 0.28083 | 0.01962 |
| weekly | report_generation | 5 | 0.22200 | 0.21895 | 0.20086 | 0.26116 | 0.02363 |
| weekly | audit_logging | 5 | 0.11217 | 0.11057 | 0.10825 | 0.11876 | 0.00431 |

See the trial sheet and `logs/benchmark_run.json` for environment, replay and raw timings. AI latency is recorded separately.
