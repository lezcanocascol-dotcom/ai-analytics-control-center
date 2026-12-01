# Anomaly Scoring Policy

Business impact is the weighted sum of four terms capped at one: absolute relative effect divided by 1.1 (weight 0.40), volume divided by five times the configured volume floor (0.20), directional alert persistence divided by three (0.15), and metric importance divided by 1.5 (0.25). Thresholds 0.36, 0.60 and 0.82 delimit MEDIUM, HIGH and CRITICAL; lower scores are LOW. Persistence counts the current occurrence plus same-direction occurrences in the previous three series days.

Evidence strength is independent: statistical, business-policy, and paired-metric evidence each contribute at most one family. One family is LIMITED, two CORROBORATED, three STRONG. These labels are not calibrated probabilities, independent p-values, or expert verification of financial impact. Statistical score retains an available method statistic in context; per-method scores and exact prior windows are in the evidence table.

Stable alert IDs use scenario/date/source/KPI/segment/direction. The incident groups alerts for the same scenario/date/source/segment and retains every alert ID. Related directions and metrics may remain separate alerts for review. Recommendation text identifies what to investigate without asserting a cause.
