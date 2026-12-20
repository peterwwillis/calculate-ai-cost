---
name: add-pricing-provider
description: >-
  Add or update an AI provider's plans, models and prices in the project's
  pricing calculator. Fetches pricing pages, extracts plan details (cost,
  limit, limit type), writes them into data/ and regenerates the CSV, reports
  and wizard payload.
license: MIT
compatibility: Python 3.11+, this calculate-ai-cost repository
metadata:
  repo: https://github.com/<your-org>/calculate-ai-cost
  agent-skills: https://agentskills.io/specification
  category: pricing-calculation
---

## What I do

Add a provider, a plan or a model to this repository by editing **data only**:

1. Fetching the provider's pricing page(s) with web research tools
2. Extracting each plan's monthly cost, limit type and limit value
3. Ensuring the provider exists in `data/providers.json`
4. Ensuring every model is in `data/models.json`
5. Adding the plan to `data/plans.json`
6. Running `make` and `make test`
7. Changing prose only where the data cannot say it

No Python file needs a change to add or reprice a plan. `scripts/catalog.py`
is the only reader of `data/`; the CSV, `reports/` and `wizard/data.js` are all
generated from it.

For routine refreshes of existing providers, use the
`refresh-provider-prices` skill and the `providers/<id>/pull.py` scripts
first. Use this skill for a new provider, plan or model.

## When to use me

Use this when the user asks to:
- "Add pricing for <Provider Name>"
- "Update the calculator with subscriptions from <Provider>"
- "Refresh <Provider>'s prices" or "add model <Model>"

The user should specify the provider name and the pricing URL(s).

## Step 1: understand the data

**Scope check first.** `plans` tracks subscription products only (see
`docs/adrs/0001-subscription-plans-only.md`). A provider that sells only
prepaid pay-as-you-go API credits is out of scope: do not add a $0 plan for
it. If a tracked provider moves to PAYG-only pricing, remove its plan row
instead of keeping a placeholder.

| File | Holds |
| :--- | :--- |
| `data/assumptions.json` | shared numbers: request profile, working month, benchmark model, tier floors, flash threshold, budget cap, tie window |
| `data/providers.json` | provider id, label, source URL, retrieval date |
| `data/models.json` | model id, display name, family, aliases, OpenRouter ids, output price, coding benchmark |
| `data/plans.json` | every plan (cost, provider, source, notes, lineup) with its published quota rows, plus hand-maintained API offers |

Read `data/plans.json` to copy the shape of an existing plan of the same kind
(a published request quota, a credit allowance, an energy quota, a variable
usage plan).

## Step 2: fetch the pricing pages

Use `web_search` and `fetch_content` (see the repo's web-fetch guidance):

```bash
web_search query="<Provider> pricing plans"
```

Look for `/pricing`, `/plans`, `/docs/pricing` and any rate-limit page. Prefer
two sources from the same provider when they disagree.

## Step 3: extract the facts

| Attribute | How to extract | Example |
| :--- | :--- | :--- |
| **Plan name** | The product name, without the model | "Kimi Moderato" |
| **Monthly cost** | USD per month; if CNY, use `cost_cny` plus `cny_per_usd` | 19.00 |
| **Limit type** | One of `limit_per_5h`, `limit_weekly`, `limit_monthly`, `limit_daily` | `limit_per_5h` |
| **Limit value** | The published number in that window | 300 |
| **Basis** | `published_request`, `published_model_estimate`, `benchmark_request`, `benchmark_credits`, `benchmark_tokens`, `credit_allowance`, `variable_usage`, `variable_compute`, `energy`, `concurrency`, `unlimited_usage` | `benchmark_request` |
| **Notes** | Models included, caveats, what the quota counts | "300-1,200 requests/5h" |
| **Source** | The page the figures came from; omit to inherit the provider's | https://.../pricing |

Ask the user when a number is ambiguous. Never invent a request count.

## Step 4: add the provider

If the provider is new, append to `data/providers.json`:

```json
{"id": "example", "label": "Example AI", "source": "https://example.com/pricing", "retrieved": "2026-12-14"}
```

`label` must be the brand as written on the page. Add `name_prefixes` when
product names do not start with the label (e.g. `ChatGPT` for OpenAI).

## Step 5: add the models

Every model a plan offers needs an entry in `data/models.json`, because plan
lineups and rows reference it **by id**:

```json
{
  "id": "example-1-5",
  "name": "Example 1.5",
  "family": "example",
  "family_label": "Example",
  "aliases": ["example-1.5"],
  "openrouter_ids": [],
  "prices_per_million": {"output": 4.0},
  "benchmark": {
    "coding_index": null, "swe_verified": null, "terminal_bench": null,
    "cost_per_solved_usd": null, "evidence": "D",
    "basis": "No coding benchmark found", "notes": "Example flagship"
  }
}
```

Use `evidence: "D"` and null scores when no coding benchmark exists - the
reports keep the gap visible instead of hiding the model. Scores and their
sources belong in `docs/research/coding-model-benchmarks.md` first.

## Step 6: add the plan

Append to `plans` in `data/plans.json`:

```json
{
  "id": "example-pro",
  "name": "Example Pro",
  "provider": "example",
  "cost": 20.00,
  "source": "https://example.com/pricing",
  "notes": "3-4 agent usage descriptor; no fixed request quota",
  "quota_basis": "benchmark_request",
  "estimate": true,
  "lineup": ["example-1-5"],
  "lineup_basis": "Scraped from the provider's models page (retrieved 2026-12-14)",
  "lineup_complete": true,
  "rows": [
    {"solution": "Example Pro", "limit_per_5h": 300, "credits_monthly": 60}
  ]
}
```

Field rules:

- `cost`, `source`, `notes`, `quota_basis`, `estimate` sit on the plan when all
  rows agree. A row may override any of them.
- `rows` is one entry per published quota. A plan that publishes a separate
  allowance per model gets one row per model, each with `model_id`.
- A row for a model pool (small/medium/large) has no `model_id`; put the pool
  name in `variant`.
- `lineup` lists the model ids the plan offers. `lineup_complete: false` means
  the provider does not publish the full catalog - the wizard then shows the
  plan as a partial lineup rather than guessing.
- Store published numbers, not derived ones. When a plan publishes credits and
  a credit-to-dollar rate, use `credits_per_usd`, `credits_cny` +
  `cny_per_usd`, or `credits_weekly` + `credit_value_usd`; `scripts/calculate.py`
  applies the conversion once.
- `credits_from: "zai_peak_multipliers"` means the credit-per-request figure
  comes from `data/assumptions.json`, not from the plan.

## Step 7: regenerate and check

```bash
make            # CSV, reports, wizard payload and the markdown tables
cd scripts && python -m unittest -v
```

`make test` fails when a plan references an unknown provider or model id, when
two plans share an id or name, or when two models claim the same OpenRouter id.
Fix the data rather than the test.

Then look at the result:

```bash
grep -i "<new plan>" subscription_vs_api_comparison.csv
```

Confirm the new rows appear with the quota basis you intended, that
`Estimate` is `yes` for anything derived, and that no row claims a published
cost per request when the plan has no published request quota.

## Step 8: check the prose

The data tables in `README.md` and `docs/ai_pricing_comparison.md` are
generated, so a new plan appears in the right table on its own (the table is
chosen from the plan's `quota_basis`). `make` rewrites them; `make test` fails
when a file is stale.

Only touch the prose around those regions:

1. `README.md` - a sentence that states a fact the data cannot (why a plan is
   excluded, what was removed last month).
2. `docs/ai_pricing_comparison.md` - the "Caveats That Are Not Data" list, for
   multipliers and mode surcharges no calculation uses.
3. Update the `Reviewed:` date in both files.

## Step 9: clean up

If you refreshed the OpenRouter catalogue, keep `openrouter_cache.json` only
when it is part of this change (`make calculate` refreshes it automatically
after 7 days). Do not commit an unrelated cache refresh.

## Common pitfalls

- **Credits, not requests.** Mark the plan `benchmark_credits` or
  `benchmark_tokens` and set `estimate: true`. Never put a credit count in a
  `limit_*` field.
- **Several windows.** Publish all of them (`limit_per_5h`, `limit_weekly`,
  `limit_monthly`); the calculator uses whichever binds first.
- **Per-model quotas.** One row per model with `model_id`; the wizard and
  reports then show each model's own capacity.
- **Model not in `data/models.json`.** `make test` fails. Add the model entry
  with evidence `D` if it has no benchmark yet.
- **Duplicate plan id.** Ids are slugs; `GitHub Copilot Pro+` becomes
  `github-copilot-pro-plus`. Keep them unique.
- **A name that looks like a price.** Plan names are data now, so
  `ChatGPT Pro $100` and `ChatGPT Pro $200` are simply two plans.

## References

- Agent Skills spec: https://agentskills.io/specification
- Project README: `../../../README.md`
- Data root: `../../../data/`
- Benchmark evidence and refresh method: `../../../docs/research/coding-model-benchmarks.md`
