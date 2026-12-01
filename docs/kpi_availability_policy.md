# KPI Availability Policy

`PASSED` and `PASSED_WITH_WARNINGS` can supply records only if `kpi_eligible` is true. `FAILED`, unknown, and missing quality states fail closed. For any documented source coverage hole, the affected day is excluded from official scoped totals and any enclosing period is flagged incomplete. Native fact files retain observed operands with explicit coverage labels. An all-platform KPI cannot substitute one platform; an independently scoped KPI can still be valid on complete dates. Reports distinguish the number of KPI definitions with any valid value from the number with a full-period value.

- `AVAILABLE`: value computed; an observed zero remains numeric zero.
- `UNAVAILABLE`: source not authorized or the required concept is not observable.
- `NOT_APPLICABLE`: the metric is incompatible with the requested grain, such as deduplicated GA4 users across slices.
- `NULL_INPUT`: an expected observed operand is absent.
- `ZERO_DENOMINATOR`: an observed denominator is zero, so the ratio is undefined.
- `INCOMPLETE_PERIOD`: missing comparable history or a known source coverage gap.
- `SLICE_ONLY`: availability catalog status for GA4 users, not an aggregated fact status.

The GA4 extract does not identify converted sessions. `key_events / sessions` is events per session, not a session conversion rate, even though the simulation models at most one event per individual generated session. No unavailable values are encoded as zeros. Currency is EUR and rates are stored as decimal ratios.
