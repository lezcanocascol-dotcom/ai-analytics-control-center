# Statistical Methods

All historical windows are calendar windows of 7, 14 or 28 days and exclude the current and future observations. Non-finite or unavailable past points are omitted, not imputed. The config assigns tailored methods and relative/absolute effect floors per KPI. Count drops can use prior median volume so a true collapse is not rejected merely for its current count; ratio tests require a sufficiently large observed denominator.

| Method | Calculation | Default minimum history |
| --- | --- | --- |
| Z-score | `(x − mean) / sample SD`; symmetric band | 10 of 14 days |
| Modified Z-score | `(x − median) / (MAD × 1.4826…)` using SciPy normal scaling | 10 of 14 days |
| Rolling SD | Median center with a sample SD band | 10 of 14 days |
| IQR | `Q1 − k × IQR` through `Q3 + k × IQR` | 18 of 28 days |
| Historical percentiles | Empirical quantiles, padded by a fraction of their span | 20 of 28 days |
| Rolling mean | Relative band around recent mean | 6 of 7 days |
| Rolling median | Relative band around recent median | 6 of 7 days |
| Percentage change | Relative movement from the last eligible prior observation in the window | 6 of 7 days |
| Same weekday | Relative band around the median of prior matching weekdays | 3 observations in 28 days |

A zero spread skips the associated dispersion test. Relative comparisons against zero are also skipped. Business and paired rules use prior 14-day median references with at least nine observations and configured absolute, relative, or volume floors. Profiles intentionally favor materially large effects given heterogeneous campaigns; these initial thresholds are engineering assumptions, not empirically calibrated error controls. No annual seasonality is inferred. `config/anomaly_detection_config.json` contains exact settings.
