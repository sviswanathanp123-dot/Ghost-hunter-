# core/ (skeleton)
Planned modules (build in this order):
1. loader.py   — read CSV + config, map column roles
2. rules.py    — rule functions (see CONTRACT.md)
3. ml.py       — IsolationForest anomaly flag
4. scoring.py  — combine rules + ML → ghost_score + reasons
5. benchmark.py— compare rules-only / ML-only / hybrid using truth_column
6. api + ui    — upload CSV, show haunted dashboard
