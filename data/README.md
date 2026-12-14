# data/ - the single source of truth

Every provider, model, plan and assumption this repo uses lives here. Nothing
in `scripts/` or `wizard/` hardcodes one. `scripts/catalog.py` is the only
reader; everything else in the repo is generated:

```
data/  ->  scripts/calculate.py  ->  subscription_vs_api_comparison.csv
                                          |-> reports/*.csv      (make_reports.py)
                                          |-> wizard/data.js     (make_wizard.py)
                                          |-> markdown tables    (make_docs.py)
```

## Files

| File | Holds | Edit when |
| :--- | :--- | :--- |
| `assumptions.json` | request profile (60k input, 1k output, 85% cache hit), working month, benchmark model, Z.ai credit multipliers, coding tier floors, flash thresholds, budget cap, tie window, budget tiers | a modelling assumption changes |
| `providers.json` | provider `id`, `label`, `source` URL, `retrieved` date, optional `name_prefixes` | a new provider appears, or its pricing page moves |
| `models.json` | model `id`, display `name`, `family`, `aliases`, `openrouter_ids`, `prices_per_million`, `benchmark` scores with an `evidence` grade | a model is added, repriced or rescored |
| `plans.json` | every subscription `plan` (cost, provider, source, notes, `lineup`) with its published `rows`, plus hand-maintained `api_offers` | a plan is added, repriced or changes its lineup |

## Rules

- **Reference by id.** A row names a `model_id`; a plan names a `provider` id.
  Nothing is matched by display name, so renaming a model is safe.
- **Store published numbers.** If a provider publishes credits and a
  credit-to-dollar rate, keep both (`credits_cny` + `cny_per_usd`,
  `credits_weekly` + `credit_value_usd`, `credits_monthly` +
  `credits_per_usd`) and let `scripts/calculate.py` do the arithmetic once.
  Never paste a derived dollar figure into the data.
- **Say what you do not know.** A plan whose lineup is not published has
  `lineup: []` and `lineup_complete: false`; a model with no coding benchmark
  has `evidence: "D"` and null scores. Both stay visible in the reports instead
  of being guessed.
- **A fact appears once.** If the same price would land in two files, one of
  them is a bug.

## Checking an edit

```bash
make        # regenerate CSV, reports, wizard payload and doc tables
make test   # data invariants, and "the docs match the data"
```

`scripts/test_catalog.py` fails when a plan points at an unknown provider or
model, two plans share an id or name, or two models claim the same OpenRouter
id.

To add a provider end to end, follow
`.agents/skills/add-pricing-provider/SKILL.md`.
