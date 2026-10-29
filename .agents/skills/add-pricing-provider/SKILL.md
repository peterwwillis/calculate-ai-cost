---
name: add-pricing-provider
description: >-
  Add a new AI provider's subscription plans to the project's pricing calculator.
  Fetches pricing pages, extracts plan details (cost, limit, limit type),
  and updates scripts/calculate.py, README.md, and docs/ai_pricing_comparison.md.
license: MIT
compatibility: Python 3.11+, this calculate-ai-cost repository
metadata:
  repo: https://github.com/<your-org>/calculate-ai-cost
  agent-skills: https://agentskills.io/specification
  category: pricing-calculation
---

## What I do

Add a new AI provider's subscription pricing to this repository by:

1. Fetching the provider's pricing page(s) using web research tools
2. Extracting each plan's monthly cost, limit type, and limit value
3. Adding entries to `scripts/calculate.py` (subscription data)
4. Updating `README.md` (comparison table)
5. Updating `docs/ai_pricing_comparison.md` (detailed documentation)
6. Running `python3 scripts/calculate.py` to verify the script works

## When to use me

Use this when the user asks to:
- "Add pricing for <Provider Name>"
- "Update the calculator with subscriptions from <Provider>"
- Track a new AI provider's subscription plans

The user should specify:
- The provider name (e.g., "WaferAI", "ModelScale")
- Pricing URL(s) to fetch (usually from the provider's website)

## Prerequisites

- Read the Agent Skills reference: `docs/agent-skills-reference.md`
- Review this repo's README.md to understand the existing format
- Understand the structure of `scripts/calculate.py`'s `get_subscriptions()` function

## Workflow

### Step 1: Understand the current state

Read these files to understand the existing format:
- `README.md` — overview of subscription plans and comparison methodology
- `scripts/calculate.py` — review the `get_subscriptions()` function and existing plan entries:
  ```python
  {
      "name": "<Plan Name>",
      "cost": <monthly_cost>,
      "limit_monthly": <limit_value>,  # or other limit fields
      "quota_basis": "<quota_basis>",
      "source": "<source_url>",
      "notes": "<notes>"
  }
  ```
- `docs/ai_pricing_comparison.md` — detailed pricing documentation structure

### Step 2: Fetch pricing pages

Use `web_search` or `fetch_content` to retrieve the provider's pricing information:

```bash
# Example: search for pricing page
web_search query="WAIFAI pricing subscriptions"
```

Look for:
- Main pricing page: `/pricing`, `/plans`
- Documentation pages: `/docs/pricing`, `/api`
- API rate limits: `/api-docs`, `/rate-limits`

Use multiple source checks from the same provider for accuracy.

### Step 3: Extract subscription details

For each plan, identify from the pricing pages:

| Attribute | How to extract | Example |
|-----------|---------------|---------|
| **Plan name** | Text next to "Plan", "Tier", or pricing table headers | "Starter", "Pro" |
| **Monthly cost** | USD per month, convert weekly/daily if needed | 10.00, 0 (free) |
| **Limit type** | One of: `per_5h`, `daily`, `weekly`, `monthly` | `per_5h` |
| **Limit value** | Number of requests in the limit window | 100, 1000 |
| **Basis** | One of: `published_request`, `credit_allowance`, `benchmark_request`, `benchmark_tokens`, `variable_usage`, `unlimited_usage` | `published_request` |
| **Notes** | Models included, special features, caveats | "Includes GPT-5.6 Sol", "Credit usage varies" |
| **Source** | Original pricing page URL | https://example.com/pricing |

If information is unclear, **ask the user** to clarify or provide additional context.

### Step 4: Update scripts/calculate.py

Edit `get_subscriptions()` function in `scripts/calculate.py`. Add each plan as a dict entry:

**For plans with published request quotas:**
```python
{
    "name": "<Plan Name>",
    "cost": <monthly_cost>,
    "limit_per_5h": <limit_value>,        # if limit_per_5h
    "limit_weekly": <limit_value>,        # if limit_weekly
    "limit_monthly": <limit_value>,       # if limit_monthly
    "limit_daily": <limit_value>,         # if limit_daily
    "quota_basis": "published_request",
    "source": "<source_url>",
    "notes": "<notes>"
},
```

**For credit-based plans:**
```python
{
    "name": "<Plan Name>",
    "cost": <monthly_cost>,
    "benchmark_value_usd": <cost>,        # dollar value of credits
    "quota_basis": "credit_allowance",
    "estimate": True,
    "source": "<source_url>",
    "notes": "<notes>"
},
```

**For variable usage plans (no limit):**
```python
{
    "name": "<Plan Name>",
    "cost": <monthly_cost>,
    "quota_basis": "variable_usage",
    "source": "<source_url>",
    "notes": "<notes>"
},
```

Insert the entries in the appropriate section within `get_subscriptions()` (grouped by provider, alphabetical order).

### Step 5: Update README.md

Add rows to the Subscription Plans table in `README.md`. Follow the existing format and keep tables aligned.

Each row should include:
- Plan name
- Monthly cost
- Limit type and value (e.g., "100/month")
- Notes/models

### Step 6: Update docs/ai_pricing_comparison.md

Add a new section under "Subscription Plans" following one of the existing patterns:

1. **Copy an existing section** (e.g., "GitHub Copilot")
2. **Update the provider name** at the top
3. **Replace the plan table** with the extracted data
4. **Update the Source URL**
5. **Update the review date**

Include:
- Table with Plan | Monthly Price | Limit | Notes
- Explanation of limit types (per 5h, weekly, monthly, credits, etc.)
- Source URL with a citation
- Review date at the top of the document

### Step 7: Update the review date

Edit the header `Reviewed: **2025-MM-DD**` at the top of `docs/ai_pricing_comparison.md`.

### Step 8: Verify

Run the calculation script to ensure everything works:
```bash
python3 scripts/calculate.py
```

Check that:
- The CSV output `subscription_vs_api_comparison.csv` was updated
- No syntax errors appeared in the output
- The new subscriptions appear in the CSV

### Step 9: Clean up

Remove any cached pricing files that are stale (e.g., `openrouter_cache.json`) by:
```bash
rm openrouter_cache.json
```

This ensures the script fetches fresh data on the next run.

## Common Pitfalls

### Missing limit information

Some providers publish only "credits" or "tokens" rather than exact request counts.

**Solution**: Mark as `benchmark_request` or `benchmark_tokens` and use a per-million-token benchmark cost. Add `estimate: True` to the plan entry.

### Multiple limit windows

Some providers (like Alibaba Cloud) publish limits for 5h, weekly, and monthly.

**Solution**: Include all three limit fields. The script automatically uses the smallest (tightest) limit as the effective capacity.

### Variable cost versus fixed cost

Plans like ChatGPT Pro changes from fixed request limits to variable usage.

**Solution**: Use `quota_basis: "variable_usage"` instead of `published_request`. Mark as `estimate: True` and add "5x Pro capacity" in notes.

### Model-specific limits

Some providers (like OpenRouter, Baidu) list different limits per model.

**Solution**: Create separate rows for each model with the specific limit. The script will handle per-model estimates correctly.

## Examples

### Example 1: Adding a new provider

User says: "Add pricing for ModelScale.ai subscriptions"

1. Search: `web_search "ModelScale pricing subscriptions"`
2. Pricing page found: https://modelscale.cloud/pricing
3. Extract plans:
   - Starter: $10/month, 10,000 tokens
   - Pro: $50/month, 100,000 tokens
4. Update `scripts/calculate.py` with 2 new entries
5. Update README.md comparison table
6. Update `docs/ai_pricing_comparison.md` with a new section
7. Verify with `python3 scripts/calculate.py`

### Example 2: Handling credit-based plans

Provider uses "free credits" with no fixed request count.

1. Extract monthly cost: $19.99
2. Identify credit value: 2,000 credits/mo
3. Add plan with:
   - `"quota_basis": "benchmark_request"`
   - `"benchmark_credits_per_request": <calculated_value>`
   - `"estimate": True`
4. In docs: explain credit-based nature
5. Note it's converted to benchmark request estimate

## References

- Agent Skills spec: https://agentskills.io/specification
- Project README: `../README.md`
- Agent Skills reference in this repo: `docs/agent-skills-reference.md`
