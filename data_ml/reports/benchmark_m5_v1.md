# FlashShield — M5 Benchmark Report

- **Dataset:** `synthetic_mandates_v1` (SHA-256: `6ef3dca44e32058b2bc010e36f7d123e4fe94006d42c18f69d94509ab2c279eb`)
- **Evaluation split:** `test` (56 records: 37 suspicious, 19 benign)
- **Train split:** 154 records | **Test split:** 56 records | **Signature overlap:** 1

## Rules Engine vs. Candidate Isolation Forest (Same Held-Out Split)

| Metric | Rules + Graph (`data_ml_rules_graph_v1`) | Candidate (`IsolationForest`) |
| --- | ---: | ---: |
| TP / FP / TN / FN | 37 / 11 / 8 / 0 | 37 / 19 / 0 / 0 |
| Precision | 0.7708 | 0.6607 |
| Recall | 1.0 | 1.0 |
| F1 | 0.8706 | 0.7957 |
| Specificity | 0.4211 | 0.0 |
| False-Positive Rate | 0.5789 | 1.0 |
| Accuracy | 0.8036 | 0.6607 |
| Balanced Accuracy | 0.7105 | 0.5 |
| ROC-AUC | 0.9972 | 0.4509 |
| Average Precision (PR-AUC) | 0.9986 | 0.6915 |
| Median / P95 Latency (ms) | 0.3979 / 0.9382 | 40.9596 / 47.2474 |

## Per-Scenario Results (Rules + Graph)

| Category | N | Labels (B/S) | Pred (N/R/H) | TP/FP/TN/FN | Precision | Recall |
| --- | ---: | --- | --- | --- | ---: | ---: |
| `normal_recurring` | 8 | 8/0 | 8/0/0 | 0/0/8/0 | - | - |
| `unexpected_amount_jump` | 8 | 0/8 | 0/3/5 | 8/0/0/0 | 1.0 | 1.0 |
| `cadence_frequency_shift` | 8 | 0/8 | 0/8/0 | 8/0/0/0 | 1.0 | 1.0 |
| `linked_incident_ring` | 8 | 0/8 | 0/0/8 | 8/0/0/0 | 1.0 | 1.0 |
| `benign_restraint` | 8 | 8/0 | 0/8/0 | 0/8/0/0 | 0.0 | - |
| `incomplete_baseline` | 8 | 3/5 | 0/8/0 | 5/3/0/0 | 0.625 | 1.0 |
| `retry_burst_anomaly` | 8 | 0/8 | 0/0/8 | 8/0/0/0 | 1.0 | 1.0 |

## Limitations

- Rules engine thresholds were kept unchanged from M3/M4 during primary evaluation.
- Binary mapping treats both 'review' and 'high_priority_review' as predicted positive.
- In benign_restraint and incomplete_baseline, benign samples intentionally flagged as 'review' with restraint_applied=True count as binary false positives under normal-vs-review mapping.
- Expected-tier diagnostic matrix is separate from fraud ground truth.
- M1 synthetic merchants correlate with category buckets; neither M3/M4 rules nor candidate features consume merchant_id/name/VPA strings.
- Isolation Forest was fit unsupervised on the train split only, with F1 threshold selected solely on train scores.
- Synthetic benchmark metrics and local CPU latencies do not represent real-world UPI fraud rates or production SLA.
