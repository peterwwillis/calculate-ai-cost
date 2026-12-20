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
| `assumptions.json` | request profile (60k input, 1k output, 85% cache hit), working month, benchmark model, Z.ai credit multipliers, coding tier floors, benchmark categories and tier floors (with their benchmarks), flash thresholds, budget cap, tie window, budget tiers | a modelling assumption changes |
| `providers.json` | provider `id`, `label`, `source` URL, `retrieved` date, optional `name_prefixes` | a new provider appears, or its pricing page moves |
| `models.json` | model `id`, display `name`, `family`, `aliases`, `openrouter_ids`, `prices_per_million`, `benchmark` scores with an `evidence` grade and the per-benchmark `scores` behind each picker category | a model is added, repriced or rescored |
| `plans.json` | every subscription `plan` (cost, provider, source, notes, `lineup`) with its published `rows`, plus hand-maintained `api_offers` | a plan is added, repriced or changes its lineup |

## Rules

- **Subscription plans only.** `plans` holds recurring subscription products
  with a monthly cost. A prepaid/PAYG-only API provider is not a plan; do not
  add a $0 placeholder for it. See
  [docs/adrs/0001-subscription-plans-only.md](../docs/adrs/0001-subscription-plans-only.md).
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

## Refreshing provider data

Each provider can have a deterministic pull script at
`providers/<provider-id>/pull.py`. Run them with:

```bash
python3 scripts/refresh_providers.py --all
python3 scripts/refresh_providers.py --provider awan --update-dates
```

See [providers/README.md](../providers/README.md) and
`.agents/skills/refresh-provider-prices/SKILL.md`. Pull scripts observe and
compare; `data/` stays the source of truth.

## Checking an edit

```bash
make        # regenerate CSV, reports, wizard payload and doc tables
make test   # data invariants, and "the docs match the data"
```

## The completeness audit

Every `make` step runs `scripts/audit.py`, which checks that for each provider,
plan and model the required facts exist: the model is registered, its price is
known (registry or plan-row rates), its benchmark scores are known (measured or
an explicitly marked lineage estimate), and the rate limit the plan applies to
it is known (per-model row, plan-level quota, or a shared convertible pool).
It also flags published request counts measured on a provider's own token
profile, which cannot be compared across providers, and providers whose data is
older than `provider_stale_after_days`.

Every gap is printed as a `CRITICAL` line during generation, written to
`reports/data_gaps.csv`, and shown as a banner on the picker page. A gap is
either filled (its warning disappears) or stays visible with its reason - a
silent build is never acceptable.

`scripts/test_catalog.py` fails when a plan points at an unknown provider or
model, two plans share an id or name, or two models claim the same OpenRouter
id.

To add a provider end to end, follow
`.agents/skills/add-pricing-provider/SKILL.md`.
