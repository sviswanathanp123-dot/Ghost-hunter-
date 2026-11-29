# Design: Core Engine
Pipeline: loader → rules → ml → scoring → (benchmark | api/ui)

- loader: reads config.json, validates keys against CONTRACT.md, renames CSV columns to role names.
- rules: dict of name → function(df, cfg) → boolean Series + reason text. Registry pattern.
- ml: IsolationForest on ml.features, returns anomaly flag + normalised score.
- scoring: ghost_score = weighted rule hits + ML component, capped at 100; reasons from rule texts.
- benchmark: compares three detectors against truth_column.
- ui: upload CSV (or pick sample), table with glow on high scores, counter "Ghosts found: N".
Stretch: auto-config (suggest column roles from CSV headers), officer feedback, audit PDF.
