# AI Pricing Comparison Calculator

## Overview

`calculate.py` is a Python script that compares AI subscription plans against raw API costs to determine the "effective cost per request" for each solution. It outputs a CSV file (`subscription_vs_api_comparison.csv`) sorted from cheapest to most expensive.

## Subscription Plans

The script tracks these subscription plans:

| Plan | Monthly Cost | Limit Type | Limit | Notes |
| :--- | :--- | :--- | :--- | :--- |
| GitHub Copilot Free | $0 | monthly | 50 | |
| GitHub Copilot Pro | $10 | monthly | 300 | |
| GitHub Copilot Pro+ | $39 | monthly | 1500 | |
| ChatGPT Plus | $20 | per_5h | 33-168 | Range: 33-168 (GPT-5.4), 110-560 (GPT-5.4-mini); uses lower bound |
| Claude Pro | $17 | per_5h | 40 | 5x free tier |
| Claude Max 5x | $100 | per_5h | 200 | 5x Pro |
| OpenCode Go | $10 | per_5h | 880 | GLM-5.1 model estimate |
| MiniMax Starter | $10 | per_5h | 1500 | M2.7 model |
| MiniMax Plus | $20 | per_5h | 4500 | M2.7 model |
| MiniMax Max | $50 | per_5h | 15000 | M2.7 model |
| BlackBox Pro (M2.5 unlimited) | $10 | per_5h | 20000 | MiniMax-M2.5 unlimited |
| Chutes Base | $3 | daily | 300 | |
| Chutes Plus | $10 | daily | 2000 | Includes frontier models |
| Chutes Pro | $20 | daily | 5000 | |
| OpenRouter Free | $0 | daily | 50 | :free models only |
| OpenRouter Free ($10+ credits) | $0 | daily | 1000 | :free models only, after $10+ total credits |

## Calculations

### Assumptions

* **Working days per month**: 22
* **Working hours per day**: 8
* **Working hours per month**: 176 (22 × 8)
* **5-hour blocks per month**: 35.2 (176 / 5)
* **Average input tokens per request**: 3,000
* **Average output tokens per request**: 1,000

### Subscription Formulas

For `per_5h` limits (rolling 5-hour window):

```
usable_requests = limit × 35.2
```

For `monthly` limits (fixed monthly quota):

```
usable_requests = limit
```

For `daily` limits (fixed daily quota):

```
usable_requests = limit × 22 (working days/month)
```

**Cost per request:**

```
cost_per_request = monthly_cost / usable_requests
```

### API Formulas

API pricing is fetched from OpenRouter and cached locally (`openrouter_cache.json`). Prices are per 1M tokens.

```
cost_per_request = (prompt_price × 3000) + (completion_price × 1000)
```

## Limitations & Approximations

### per_5h Rolling Window

The script converts `per_5h` limits to monthly equivalents by multiplying by 35.2 (working hours/5). This is an **approximation** because:

1. The 5-hour window is rolling, not fixed to calendar hours
2. You can burst all requests in fewer than 5 hours, but then wait for the window to reset
3. Real usage depends on request distribution

### Daily Limits

The script converts daily limits to monthly by multiplying by 22 (working days). This is an **approximation** because:

1. The daily limit is a calendar day, not working days
2. You could use all requests on weekends too (if you work weekends)
3. Limits are per calendar day (00:00-23:59), not rolling 24-hour windows

### Range Values

Some plans have variable limits (e.g., ChatGPT Plus: 33-168 requests per 5h depending on model). The script uses **conservative values** (lower bounds):

| Plan | Script Uses | Notes |
| :--- | :--- | :--- |
| ChatGPT Plus | 33/5h | GPT-5.4 lower bound; GPT-5.4-mini allows 110-560 |
| OpenCode Go | 880/5h | GLM-5.1 model estimate; ranges 880-20,000 |

### Token Estimates

API costs use fixed averages (3000 input / 1000 output). Actual usage varies by task complexity.

## Output

The script outputs `subscription_vs_api_comparison.csv` with columns:

1. Solution
2. Type (Subscription/API)
3. Monthly Cost ($)
4. Usable Requests/Month
5. Cost per Request ($)

Results are sorted ascending by Cost per Request.