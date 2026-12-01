# Post-freeze Quality Evaluation

Rules and engine files were hashed before opening the evaluation data.
A match requires the expected rule, source, date and segment. Duplicate groups can yield multiple issue rows.

| Scenario | Expected rule | Result | Issue rows |
| --- | --- | --- | ---: |
| AN01 | DQ04 | Detected | 2 |
| AN02 | DQ03 | Detected | 1 |
| AN03 | DQ17 | Detected | 1 |
| AN04 | DQ10 | Detected | 1 |
| AN12 | DQ18 | Detected | 1 |

Detected 5 of 5 in-scope scenarios.
Clean baseline issues: 0. Unmatched raw issues for review: 0.
Out of scope (performance or attribution magnitude, not proven defects): AN05, AN06, AN07, AN08, AN09, AN10, AN11.

This small synthetic evaluation does not estimate operational precision or recall. The ground truth was not passed to the production engine.
