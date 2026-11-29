# 👻 Ghost Hunter

Reusable skeleton that flags "ghost" (suspicious) records in a CSV using rules + ML,
shown on a spooky dashboard. Two apps share the same core:

- `apps/ghost-stock`  — Healthcare (medicine stock records)   → owner: Person 1
- `apps/ghost-claims` — Agriculture (crop claim records)      → owner: Person 2

Kiroween 2026 · Category: Skeleton Crew

## Golden rules
1. `core/` knows nothing about healthcare or agriculture. Only config.
2. An app = `config.json` + `sample_data.csv` + theme. No core code inside apps.
3. Output says "Suspicious — please verify", never "Guilty".
4. All demo data is synthetic. Say so in the Devpost write-up.

## Folder structure
```
ghost-hunter/
├── CONTRACT.md            ← config format (both people follow this)
├── core/                  ← SKELETON (shared)
├── apps/
│   ├── ghost-stock/       config.json, sample_data.csv
│   └── ghost-claims/      config.json, sample_data.csv
└── .kiro/                 ← Kiro steering + specs
```

## Git workflow
- `main` = core + contract (freeze core once it works end-to-end)
- Person 1 branch: `app-stock`   · Person 2 branch: `app-claims`
- Only touch your own `apps/<your-app>/` folder. Need a core change? Tell the other person first.
