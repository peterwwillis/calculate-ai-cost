### LLM Pricing & Limits Summary Data

**Objective:**
Create a single Python script that outputs one CSV (`unified_pricing_comparison.csv`). The CSV must contain both Subscriptions and APIs on their own rows, sharing identical columns, to compare the "Effective Cost per Request" across all solutions.

**Assumptions & Constants:**
* `tokens_per_request`: 3000 Input / 1000 Output (for coding tasks)
* `working_hours_per_month`: 176 (assuming 8 hours/day, 22 days/month)
* `rolling_5h_blocks_per_month`: 35.2 (calculated as 176 / 5)

**Subscription Data (Plan, Cost/Mo, Limit, Limit_Type):**
* GitHub Copilot Free: $0.00, 50, `monthly`
* GitHub Copilot Pro: $10.00, 300, `monthly`
* GitHub Copilot Pro+: $39.00, 1500, `monthly`
* ChatGPT Plus: $20.00, 33, `per_5h`
* Claude Pro: $17.00, 40, `per_5h`
* Claude Max 5x: $100.00, 200, `per_5h`
* OpenCode Go: $10.00, 880, `per_5h`

*Formula for Subscriptions:* `usable_requests` = If limit_type is 'per_5h', multiply Limit by `rolling_5h_blocks_per_month`. Otherwise, use Limit.
`cost_per_request` = Cost / `usable_requests`

**API Data to Fetch & Calculate:**
* Source: `https://openrouter.ai/api/v1/models` (Use local JSON cache `openrouter_cache.json` to prevent network blocks).
* Target Models to filter for:
    * `anthropic/claude-3.5-sonnet`
    * `anthropic/claude-3-opus`
    * `openai/gpt-4o`
    * `openai/gpt-4o-mini`
    * `google/gemma-4-26b-a4b-it`
    * `z-ai/glm-5.1`
* API JSON Schema points: `id`, `name`, `pricing.prompt` (cost per 1 token), `pricing.completion` (cost per 1 token).

*Formula for APIs:*
`cost_per_request` = (`pricing.prompt` * 3000) + (`pricing.completion` * 1000)
`usable_requests` = "Unlimited"

**Required CSV Columns:**
1. Solution Name
2. Type ("Subscription" or "API")
3. Monthly Cost ($)
4. Usable Requests/Month
5. Cost per Request ($)

**Sorting:**
Sort the final combined list of dictionaries ascending by "Cost per Request ($)" before writing to the CSV. Provide fallback hardcoded API data in case the OpenRouter fetch fails.
