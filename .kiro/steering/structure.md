# Structure rules
- `core/` must contain NO healthcare or agriculture terms. Only generic roles from CONTRACT.md.
- Apps live in `apps/<name>/` and contain only config.json, sample_data.csv and theme assets.
- Config keys follow CONTRACT.md exactly. New rule = new function in core/rules.py + doc in CONTRACT.md.
- Keep core lean: no unused features, small functions, clear names.
