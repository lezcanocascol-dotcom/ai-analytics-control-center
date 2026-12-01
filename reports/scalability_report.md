# Scalability Results

| Target | Actual input | Processed | Wall s | Rows/s | Peak RSS MiB | Report s |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10000 | 11316 | 11316 | 3.98 | 2845 | 102.31 | 0.056 |
| 50000 | 49736 | 49736 | 8.94 | 5564 | 135.58 | 0.057 |
| 100000 | 117643 | 117643 | 20.32 | 5790 | 204.95 | 0.068 |
| 211000 | 195327 | 195327 | 29.91 | 6531 | 266.41 | 0.080 |
| 500000 | 533837 | 533837 | 60.78 | 8783 | 505.18 | 0.130 |

All final trials succeeded. Seeds and portfolio widths differ. The measurements exclude the data generator, not the reporting stages.
