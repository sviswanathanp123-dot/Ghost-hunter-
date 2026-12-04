# 👻 Ghost Hunter

> Official Kiroween 2026 submission repo: https://github.com/sviswanathanp123-dot/Ghost-hunter-

A reusable engine that finds suspicious "ghost" records in any CSV, shown through two apps: **Ghost Stock** (healthcare) and **Ghost Claims** (agriculture). Built for Kiroween 2026, Skeleton Crew category.

## The problem
Records can look valid on paper and still be wrong: medicine issued after its expiry date, or the same farmer claiming insurance twice. Checking thousands of rows by hand is slow. Ghost Hunter points an officer to the few rows worth verifying. It never accuses anyone. The officer makes the final call.

## How it works
Every record gets a ghost score (0 to 100), a risk level (High, Medium, Low) and a plain English reason. A score of 60 or more is flagged "Suspicious, please verify".

- **Rules:** quantity out is more than quantity in, issued after expiry, duplicate ID, future date, amount over limit.
- **Machine learning:** an Isolation Forest flags unusual values that no rule catches.

## Architecture
```
core/            reusable skeleton (loader, rules, ml, scoring, benchmark, analyze)
apps/
  ghost-stock/   config.json, sample data (10 and 300 rows), Streamlit app
  ghost-claims/  config.json, sample data (10 and 300 rows), Streamlit app
tests/           38 pytest tests
.kiro/           spec and steering files used to build the core with Kiro
```
`core/` has no healthcare or agriculture code. A new domain needs a new `config.json`, not new engine code.

## Results (synthetic data)
**10-row samples** (planted ghosts)

| App | Records | Ghosts | Rules only | ML only | Rules + ML |
|---|---|---|---|---|---|
| Ghost Stock | 10 | 4 | 3 of 4 | 2 of 4 | 4 of 4 |
| Ghost Claims | 10 | 3 | 3 of 3 | 2 of 3 | 3 of 3 |

**300-row datasets** (27 planted ghosts each, hybrid)

| App | Precision | Recall | F1 |
|---|---|---|---|
| Ghost Stock | 0.62 | 0.96 | 0.75 |
| Ghost Claims | 0.44 | 0.81 | 0.57 |

We favour high recall: the tool flags rows for an officer to verify, so a missed ghost is worse than a false alarm. All data is synthetic with planted ghosts. These numbers show how the pipeline works, not real-world accuracy.

## Run it
```bash
pip install -r requirements.txt
python -m pytest
python -c "from core.analyze import analyze; print(analyze('apps/ghost-stock')['ghosts_found'])"
```

## Built with Kiro
Steering files and a spec (requirements, design, tasks) were written first. Kiro then implemented the core engine and its tests. See `.kiro/`.

## Team
- Sri Nidhi J: core engine (rules, ML, scoring), built with Kiro
- Swathilakshmi V: Streamlit apps and deployment

## Links
- Ghost Stock: https://ghost-stock-audit.streamlit.app/
- Ghost Claims: https://ghost-claims-audit.streamlit.app/
- Demo video: [YouTube link]

## License
MIT