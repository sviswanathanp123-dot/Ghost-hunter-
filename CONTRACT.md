# Config contract (core ⇄ apps)

Every app has `apps/<name>/config.json`. Keys are FIXED. Only values change.
Core reads columns by the *role* (id, date, ...) and maps it to your CSV column name.

```json
{
  "app_name": "Ghost Stock",
  "theme": { "accent": "#39ff88", "tagline": "Hunting ghost stock" },
  "columns": {
    "id": "batch",
    "date": "issue_date",
    "qty_in": "received",
    "qty_out": "issued",
    "expiry": "expiry_date",
    "amount": null,
    "limit": null,
    "actor": "issued_by"
  },
  "limit_multiplier": null,
  "rules": ["out_greater_than_in", "date_after_expiry", "duplicate_id", "future_date"],
  "ml": { "features": ["qty_out"], "contamination": 0.15 },
  "truth_column": "is_ghost_truth"
}
```

## Column roles
| role | meaning | used by rule |
|---|---|---|
| id | record / batch / farmer id | duplicate_id |
| date | transaction date | future_date, date_after_expiry |
| qty_in / qty_out | received vs issued | out_greater_than_in |
| expiry | expiry date | date_after_expiry |
| amount / limit | claimed amount / allowed base | amount_over_limit |
| actor | who handled the record | actor profile (stretch) |

Set unused roles to `null`.

## Rules available in core (names are fixed)
`out_greater_than_in`, `date_after_expiry`, `duplicate_id` (flags repeats after first),
`future_date`, `amount_over_limit` (amount > limit * limit_multiplier)

## Core output (per row)
`ghost_score` (0-100), `reasons` (list of plain-English strings), `rule_hits`, `ml_flag`

## Adding a new rule
Add a function in `core/rules.py`, register its name, document it here. Never put
sector-specific code in core.
