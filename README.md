# AI Pricing Comparison Calculator

## Overview

`calculate.py` is a Python script that compares AI subscription plans against raw API costs to determine the "true value" of each solution for heavy users. By calculating a realistic maximum use of a subscription and comparing it against the realistic cost of running an autonomous coding agent via API, it outputs the best possible "effective cost per request."

The script outputs a CSV file [subscription_vs_api_comparison.csv](./subscription_vs_api_comparison.csv) sorted from cheapest to most expensive cost per request.

**Note:** there are many assumptions made in this calculation; modify the defaults and recalculate to get a better idea for your use case.

## Subscription Plans

The script tracks these subscription plans. Many providers document multiple limit windows (per-5h, weekly, and/or monthly); the script records each independently and calculates cost-per-request per limit type.

| Plan | Monthly Cost | Limit Type | Limit | Notes |
| :--- | :--- | :--- | :--- | :--- |
| GitHub Copilot Free | $0 | monthly | 50 | Limited chat and agent usage |
| GitHub Copilot Pro | $10 | monthly | 299 | $15 AI Credits/mo at ~$0.05025/req with GPT-5.4 |
| GitHub Copilot Pro+ | $39 | monthly | 1393 | $70 AI Credits/mo |
| GitHub Copilot Max | $100 | monthly | 3980 | $200 AI Credits/mo |
| ChatGPT Plus (GPT-5.5) | $20 | per_5h | 15 | Default flagship model (since Apr 2026) |
| ChatGPT Pro $100 (GPT-5.5, 5x) | $100 | per_5h | 75 | |
| ChatGPT Pro $200 (GPT-5.5, 20x) | $200 | per_5h | 300 | |
| ChatGPT Plus (GPT-5.4) | $20 | per_5h | 20 | Previous flagship |
| ChatGPT Pro $100 (GPT-5.4, 5x) | $100 | per_5h | 100 | |
| ChatGPT Pro $200 (GPT-5.4, 20x) | $200 | per_5h | 400 | |
| ChatGPT Plus (GPT-5.4-mini) | $20 | per_5h | 60 | Lightweight model |
| ChatGPT Pro $100 (GPT-5.4-mini, 5x) | $100 | per_5h | 300 | |
| ChatGPT Pro $200 (GPT-5.4-mini, 20x) | $200 | per_5h | 1200 | |
| Claude Free | $0 | per_5h | 8 | |
| Claude Pro | $17 | per_5h | 40 | 5x free tier (annual billing) |
| Claude Pro (Monthly) | $20 | per_5h | 40 | |
| Claude Max 5x | $100 | per_5h | 200 | 5x Pro |
| Claude Max 20x | $200 | per_5h | 800 | 20x Pro |
| OpenCode Go | $10 | per_5h | 880 | GLM-5.2 model |
| MiniMax Plus | $20 | per_5h | 4500 | M3 model, 3-4 agents |
| MiniMax Max | $50 | per_5h | 15000 | M3 model, 4-5 agents |
| MiniMax Ultra | $120 | per_5h | 21000 | M3 model, 6-7 agents |
| BlackBox Pro | $10 | per_5h | 20000 | $20 in credits, agent requests unlimited/free |
| OpenRouter Free | $0 | daily | 50 | :free models only |
| OpenRouter Free ($10+ credits) | $0 | daily | 1000 | :free models only, after $10+ total credits |
| Kimi Moderato | $19 | per_5h | 300 | K2.7 Code, 1x credits |
| Kimi Allegretto | $39 | per_5h | 500 | K2.7 Code, 5x credits |
| Kimi Allegro | $99 | per_5h | 800 | K2.7 Code, 15x credits |
| Kimi Vivace | $199 | per_5h | 1200 | K2.7 Code, 30x credits |
| Alibaba Cloud Studio Pro | $50 | per_5h | 6000 | |
| Z.ai Lite | $18 | per_5h | 80 | GLM-5.2 model |
| Z.ai Pro | $72 | per_5h | 400 | GLM-5.2 model |
| Z.ai Max | $160 | per_5h | 1600 | GLM-5.2 model |
| Synthetic Pack | $30 | per_5h | 500 | $1/day, all standard models included |
| Regolo Core | $43 | daily | 328 | €39/mo, 20M tokens/day |
| Regolo Boost | $98 | daily | 819 | €89/mo, 50M tokens/day, priority throughput |
| StepFun Flash Mini | $7 | per_5h | 1500 | Step 3.7 Flash, 100 prompts/5h |
| StepFun Plus | $10 | per_5h | 6000 | 400 prompts/5h |
| StepFun Pro | $29 | per_5h | 22500 | 1500 prompts/5h |
| StepFun Max | $99 | per_5h | 75000 | 5000 prompts/5h |
| Baidu Cloud Lite | $5.50 | monthly | 18000 | ERNIE 5.0, ¥40/mo |
| Baidu Cloud Pro | $27.50 | monthly | 90000 | ERNIE 5.0, ¥200/mo |
| BytePlus Lite | $10 | per_5h | 1200 | 18K req/mo, 9K req/wk |
| BytePlus Pro | $50 | per_5h | 6000 | 5x Lite, 90K req/mo, 45K req/wk |
| **Awan LLM** | | | | |
| Lite | $5/mo | 5h | 200 | Entry-level tier |
| Core | $10/mo | 5h | 5000 | Mid-tier tier |
| Plus | $20/mo | 5h | 10000 | Upper mid-tier |
| Pro | $40/mo | 5h | 80000 | Top-tier tier |
| Max | $80/mo | 5h | 999999 | Maximum tier |
| Enterprise | Custom | 5h | Unlimited | Custom pricing |
| Standard Compute | | | | |
| Economy | $39 | monthly | 30000 | No per-token billing |
| Standard | $89 | monthly | 70000 | No per-token billing |
| Max | $249 | monthly | 200000 | No per-token billing |
| Featherless | | | | |
| Premium | $25 | 5h | 400 | 4 concurrent units |
| Token-Based Business | $25+ | 5h | 800 | 8 concurrent units |
| GPU-Based Business | Custom | 5h | 800 | 8 concurrent units |
| Per-Request | $25+ | 5h | 10000 | 100 concurrent units |
| DevPass | | | | |
| Lite | $29 | 5h | 3000 | 3x usage |
| Pro | $79 | 5h | 8000 | 3x usage |
| Max | $179 | 5h | 18000 | 3x usage |
| Ollama Cloud | | | | |
| Pro | $20 | 5h | 2000 | 50x usage than Free |
| Neuralwatt | | | | |
| Basic | $20 | monthly | 12000 | 2.35kWh energy |
| Standard | $50 | monthly | 32000 | 6.25kWh energy |
| Pro | $100 | monthly | 68000 | 13.33kWh energy |
| Flex | $0 | monthly | 0 | Energy-based flexible tier |
| Synthetic | | | | |
| 1-Pack | $1/day | 5h | 500 | Per-pack subscription |
| 5-Pack | $30/mo | 5h | 2500 | 5 packs bundled |
| 10-Pack | $80/mo | 5h | 5000 | 10 packs bundled |
| routing.run Free | $0 | per_5h | 100 | |
| routing.run Lite | $10 | per_5h | 150 | |
| routing.run Premium | $20 | per_5h | 300 | |
| routing.run Max | $50 | per_5h | 600 | |
| Cerebras Code Pro | $50 | daily | 393 | 24M tokens/day, Gemma-4-31B/Codex-Spark |
| Cerebras Code Max | $200 | daily | 1967 | 120M tokens/day |

## Calculations

### Capacity Assumptions

* **Working days per month**: 22
* **Working hours per day**: 8
* **Working hours per month**: 176 (22 × 8)
* **5-hour blocks per month**: 35.2 (176 / 5)
* **Working weeks per month**: 4.4 (22 / 5)

### Power User Token Assumptions (For API Pricing)

To ensure API costs reflect the reality of using an AI coding agent (like Cursor, Aider, or Cline), the script uses a "Heavy Workload Baseline":
* **Average input tokens per request**: 60,000 (assumes passing a codebase, logs, and chat history)
* **Average output tokens per request**: 1,000 (typical code refactor generation)
* **Cache Hit Rate**: 85% (continuous chat sessions reuse the vast majority of context)

### Subscription Formulas

For `per_5h` limits (rolling 5-hour window):
```
usable_requests = limit × 35.2
```

For `weekly` limits (rolling 7-day window):
```
usable_requests = limit × 4.4
```

For `daily` limits (fixed daily quota):
```
usable_requests = limit × 22 (working days/month)
```

For `monthly` limits (fixed monthly quota):
```
usable_requests = limit
```

**Per-limit-type Cost per Request:**
```
cost_per_request_limit_type = monthly_cost / usable_requests
```

**Generic Cost per Request (fallback):**
The script calculates a separate cost-per-request for each documented limit type (5-hour, weekly, monthly, daily). The primary "Cost per Request ($)" column uses the first available value in this order:
1. **5-hour cost per request** (most granular — if a per-5h limit exists)
2. **Weekly cost per request** (if no per-5h limit)
3. **Monthly cost per request** (if neither per-5h nor weekly limit)
4. **Daily cost per request** (final fallback)

This ensures apples-to-apples comparison across providers with different limit structures. For example, a provider with a 5-hour limit that is very generous but a weekly limit that is tight will show both values, and the generic CPR will use the 5-hour figure (the most granular).

### API Formulas

API pricing is fetched from OpenRouter and cached locally (`openrouter_cache.json`). Prices are per 1M tokens. The script automatically accounts for Prompt Caching discounts. If a model does not explicitly expose a cached token price on OpenRouter, the script assumes a conservative 50% discount for the cached portion of the prompt.

```
uncached_tokens = 60000 × 0.15
cached_tokens = 60000 × 0.85

cost_per_request = (uncached_tokens × prompt_price) +
                   (cached_tokens × cached_prompt_price) +
                   (1000 × completion_price)
```

## Limitations & Approximations

### per_5h Rolling Window

The script converts `per_5h` limits to monthly equivalents by multiplying by 35.2 (working hours/5). This is an **approximation** because:

1. The 5-hour window is rolling, not fixed to calendar hours
2. You can burst all requests in fewer than 5 hours, but then wait for the window to reset
3. Real usage depends on request distribution

### Weekly Limits

The script converts weekly limits to monthly equivalents by multiplying by 4.4 (working weeks/month). This is an **approximation** because:

1. A rolling 7-day window may not align with a fixed work week
2. Some providers define "week" differently (calendar week vs. rolling window)

### Daily Limits

The script converts daily limits to monthly by multiplying by 22 (working days). This is an **approximation** because:

1. The daily limit is a calendar day, not working days
2. You could use all requests on weekends too (if you work weekends)
3. Limits are per calendar day (00:00-23:59), not rolling 24-hour windows

### Range Values

Some plans have variable limits (e.g., ChatGPT Plus: 33-168 requests per 5h depending on model). The script uses **conservative values** (lower bounds):

| Plan | Script Uses | Notes |
| :--- | :--- | :--- |
| ChatGPT Plus (GPT-5.5) | 15/5h | GPT-5.5 lower bound (range 15-80); GPT-5.4 allows 20-100, mini allows 60-350 |
| OpenCode Go | 880/5h | GLM-5.2 model estimate; ranges 880-20,000 |

### The "Minimum Capacity" Variable

By dividing the monthly price by the minimum allowable requests, the script calculates the **Minimum Possible Value** of a subscription. This is the worst-case scenario in terms of limit of requests per dollar spent. It assumes a power user who perfectly maximizes their quota during working hours.

## Output

The script outputs `subscription_vs_api_comparison.csv` with columns:

1. Solution
2. Type (Subscription/API)
3. Monthly Cost ($)
4. 5-hour Limit
5. Weekly Limit
6. Monthly Limit
7. Daily Limit
8. 5-hour Monthly Capacity (Requests)
9. Weekly Monthly Capacity (Requests)
10. Monthly Capacity (Requests)
11. Daily Monthly Capacity (Requests)
12. 5-hour Cost per Request ($)
13. Weekly Cost per Request ($)
14. Monthly Cost per Request ($)
15. Daily Cost per Request ($)
16. Cost per Request ($) — generic fallback (5h → weekly → monthly → daily)

Results are sorted ascending by the generic Cost per Request, with ties broken by the highest available monthly capacity (descending).

Providers that do not document a given limit type leave the corresponding columns blank. For example, a daily-only provider will only have the Daily Limit, Daily Monthly Capacity, and Daily Cost per Request columns filled; its generic Cost per Request will use the daily rate.

# License

This repository and its contents are licensed under [the MIT license](./LICENSE).

---

# Notes on efficient LLM use
 - [Optimizing API Usage](./Optimizing_API_Usage.md)
 - [How AI Agents Optimize Cost](./How_AI_Agents_Optimize_Cost.md)
 - [Prompt best practice](https://platform.kimi.ai/docs/guide/prompt-best-practice)
