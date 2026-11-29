# Requirements: Core Engine

1. WHEN a CSV and an app config are provided THEN the system SHALL map columns by role and load the data.
2. WHEN rules are listed in config THEN the system SHALL run only those rules and record which rows hit which rule.
3. WHEN ml.features are given THEN the system SHALL run IsolationForest and flag anomalous rows.
4. The system SHALL produce for every row a ghost_score (0-100) and plain-English reasons.
5. WHEN truth_column exists THEN the system SHALL report precision/recall for rules-only, ML-only and hybrid.
6. The system SHALL run with zero code changes for both Ghost Stock and Ghost Claims.
7. The UI SHALL show flagged rows as "Suspicious — please verify" with reasons, using the app theme.
