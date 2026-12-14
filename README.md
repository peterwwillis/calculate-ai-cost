# AI Pricing Comparison Calculator

## Overview

`scripts/calculate.py` compares AI subscription plans with direct API pricing for a heavy coding-agent workload. It reads the cached OpenRouter model catalog and writes [subscription_vs_api_comparison.csv](./subscription_vs_api_comparison.csv); `scripts/make_reports.py` derives small decision-support CSVs into [reports/](./reports).

The comparison now separates three cases:

1. **Published request quotas and direct API rows** have a directly comparable cost per request.
2. **Benchmark estimates** convert a provider's published credits or token allowance using an explicit model and workload assumption.
3. **Non-comparable plans** remain documented, but do not receive a fabricated request quota or cost per request.

Reviewed: **2026-12-14**. Prices are standard month-to-month list prices unless a note says otherwise. Promotions, annual equivalents, taxes, and currency conversion can change the result.

## Where the data lives

Everything this repo knows sits in [data/](./data), and every script reads it
through `scripts/catalog.py`. A fact is written once:

| File | Holds |
| :--- | :--- |
| [data/assumptions.json](./data/assumptions.json) | request profile, working month, benchmark model, tier floors, flash threshold, budget cap, tie window |
| [data/providers.json](./data/providers.json) | provider ids, labels, source URLs |
| [data/models.json](./data/models.json) | model ids, display names, families, OpenRouter ids, output price, coding benchmark and evidence grade |
| [data/plans.json](./data/plans.json) | every subscription plan (cost, provider, source, notes, model lineup) and the hand-maintained API offers |

Rows reference plans and models by id, so nothing is matched by name. To
update prices, add a plan or fix a score, edit the JSON file and run `make`;
`make test` checks that every reference resolves and every id is unique.
Everything else in the repo - the master CSV, `reports/`, `wizard/data.js` -
is generated.

## Current Subscription Data

### Published Request Quotas

These rows have a finite request quota published by the provider. The calculator uses the binding quota when a plan publishes multiple windows.

| Plan | Monthly Cost | Published quota | Notes |
| :--- | ---: | :--- | :--- |
| GitHub Copilot Free | $0 | 50 chat/agent requests/month | 2,000 completions/month are separate |
| OpenRouter Free | $0 | 50 free-model requests/day | Applies below $10 lifetime credits |
| OpenRouter Free ($10+ credits) | $0 | 1,000 free-model requests/day | Requires at least $10 lifetime credits |
| Alibaba Cloud Studio Pro | $50 | 6,000/5h, 45,000/week, 90,000/month | Each query may consume multiple model calls |
| BytePlus Lite | $10 | 1,900/5h, 12,000/week, 24,000/month | Model-invocation quota; user prompts consume multiple calls |
| BytePlus Pro | $50 | 9,500/5h, 60,000/week, 120,000/month | Model-invocation quota; approximately 5x Lite |
| Awan LLM Lite | $0 | 200 small, 10 medium, 10 large/day | Free tier |
| Awan LLM Core | $5 | 5,000 small, 3,000 medium, 10 large/day | 20 requests/minute |
| Awan LLM Plus | $10 | 10,000 small, 6,000 medium, 2,000 large/day | 50 requests/minute |
| Awan LLM Pro | $20 | 80,000 small, 40,000 medium, 30,000 large/day | 100 requests/minute |

Sources: [OpenRouter limits](https://openrouter.ai/docs/limits), [Alibaba Coding Plan](https://www.alibabacloud.com/help/en/model-studio/coding-plan), [Synthetic pricing](https://synthetic.new/pricing), [Synthetic rate limits](https://synthetic.new/rate-limits), [BytePlus Coding Plan](https://docs.byteplus.com/en/docs/ModelArk/1925114), [Awan LLM pricing](https://awanllm.com/pricing).

### Benchmark Estimates

These plans do not publish a universal request count. The CSV marks them with `Estimate=yes` and puts the result in `Benchmark Cost per Request ($)` rather than the exact/comparable column.

| Plan or family | Current basis | Estimate caveat |
| :--- | :--- | :--- |
| ChatGPT Plus and Pro | Lower end of each published 5-hour range | Actual usage varies by model, context, reasoning, and tools |
| GitHub Copilot Pro, Pro+, Max | $15, $70, and $200 monthly AI credits | Credit usage varies by model and task |
| OpenCode Go | Console estimates per model, given as requests per 5 hours plus a monthly dollar limit; $12/5h, $30/week, and $60/month plan budgets | 27 counted models; three unlimited models are excluded (see below) |
| Kimi Moderato through Vivace | Approximate 300-1,200 requests/5h; 60/150/360/720 shared agent credits | Kimi Code rate limits and membership credits are separate |
| Z.ai Lite, Pro, Max | 2,000/12,000/28,000 credits per 5h; 10,000/60,000/140,000 weekly | Estimate uses GLM-5.3 multipliers at peak pricing |
| Regolo Core, Boost, Pro, Scale | 20M, 50M, 100M, and 200M tokens/day | Converted with the 61,000-token benchmark request |
| StepFun Flash Mini, Plus, Pro, Max | 400M, 1.6B, 8B, and 40B monthly credits | The former request-based plans were replaced by Token Plan |
| DevPass Lite, Pro, Max | $87, $237, and $537 provider-rate usage value | Official pricing says usage is metered at provider rates |
| Baidu Comate Professional, Flagship | CNY 55 and CNY 199 monthly agent credits | USD conversion uses 7.2 CNY/USD; request count is token/model dependent |
| routing.run Basic | $10 monthly routing credit | Usage based; no fixed request quota |
| Synthetic Go / Standard / Big | $9 / $30 / $90 per month; monthly token allowance per model and plan (71.9M–21.95B tokens/mo); converted with the 61,000-token benchmark request | Weekly credit limit regenerates (2% every ~3.4 h; full reset in 1 week); no 5-hour or monthly limits; extra usage billed at API pricing; fast/infinite modes change burn rate |
| Charm Hyper Shred Diet / Classic / Energy / Nitro / Animal | $10 / $20 / $50 / $100 / $200 per month; 180 / 250 / 400 / 690 / 1,200 Hypercredits per week | Credits refresh weekly (Sunday 00:00 UTC) with a 5-hour rolling window; 1 Hypercredit = $0.05; 2/3/4/8/12 concurrent requests; all models + Prism routing |

Sources: [OpenAI Codex pricing](https://developers.openai.com/codex/pricing), [GitHub Copilot plans](https://github.com/features/copilot/plans), [OpenCode Go](https://opencode.ai/docs/go/), [Kimi pricing details](https://www.kimi.ai/help/membership/membership-pricing), [Kimi Code](https://www.kimi.com/code/docs/en/kimi-code/), [Z.ai DevPack](https://docs.z.ai/devpack/overview), [Regolo pricing](https://regolo.ai/pricing/), [StepFun Token Plan](https://platform.stepfun.ai/docs/en/step-plan/overview), [Baidu Comate pricing](https://cloud.baidu.com/doc/COMATE/s/rlnvnio4a), [routing.run pricing](https://routing.run/pricing), [DevPass pricing](https://devpass.llmgateway.io/pricing), [Charm Hyper plans & billing](https://hyper.charm.land/docs/plans-billing.html).

OpenCode Go is a first-class published model estimate, not an unquantified plan. The [Go console](https://opencode.ai/console/go) lists every included model with an estimated request count per 5 hours and a monthly dollar limit (what the plan covers if that model is used alone). Because the 5-hour limit is 20% of the monthly allowance and the weekly limit is 50%, the calculator derives the weekly and monthly request limits from the published 5-hour figure. It keeps one row per model, so the plan's large model-to-model differences stay visible. The row set was refreshed from the console on **2026-12-14** (27 models); three further models are uncounted and have no row - Beam Contributor, Iceman Contributor Free, and SubQ Savant 1.4 Free, all listed as unlimited.

### Tracked but Not Ranked by Request Cost

No honest single request denominator is available for these plans from the published information:

Here, a "numeric budget" means a finite allowance such as dollars of model usage, tokens, credits, or kWh that can be converted using a named model and workload. A concurrency count alone only says how many requests may run at once; without request duration or a finite usage allowance it does not say how many requests a month the subscription supports.

| Plan or family | Monthly Cost | Published basis |
| :--- | ---: | :--- |
| ChatGPT Go | $8 | Variable usage; GPT-5.6 Luna |
| Claude Free, Pro, Max 5x, Max 20x | $0, $20, $100, $200 | Variable usage; no fixed message count |
| MiniMax Plus, Max, Ultra | $20, $50, $120 | 3-4, 4-5, and 6-7 agent descriptors |
| Standard Compute Economy, Standard, Max | $39, $89, $249 | Smart-routed monthly compute budget; no public request quota |
| Featherless Premium | $25 | Unlimited monthly requests and 4 concurrent units |
| Ollama Cloud Pro | $20 | Model- and token-dependent cloud usage |
| OpenCode Go: Beam Contributor, Iceman Contributor Free, SubQ Savant 1.4 Free | $10 | Unlimited usage; no request count |
| Neuralwatt Basic, Standard, Pro | $20, $50, $100 | 2.35, 6.25, and 13.33 kWh |
| Awan LLM Max | $80 | Unlimited requests/day |

Unavailable or custom tiers are excluded from the calculator: BlackBox individual plans, Cerebras Code Pro/Max, Ollama Max, enterprise/custom tiers, and Featherless business/custom tiers.

## Calculations

### Capacity Assumptions

* **Working days per month**: 22
* **Working hours per day**: 8
* **Working hours per month**: 176
* **5-hour blocks per month**: 35.2
* **Working weeks per month**: 4.4

These are a workday scenario, not a claim that calendar-day quotas reset only on workdays.

### Published Request Cost

For each documented request quota, the calculator converts each window to a monthly scenario capacity:

```text
5-hour capacity = 5-hour limit * 35.2
weekly capacity = weekly limit * 4.4
monthly capacity = monthly limit
```

The effective capacity is the **smallest positive capacity across all published windows**. This matters for plans such as Alibaba and BytePlus, where the monthly quota is tighter than the 5-hour quota.

```text
effective_capacity = min(all available window capacities)
published_cost_per_request = monthly_cost / effective_capacity
```

The CSV still includes the cost per request for each individual window. `Cost per Request ($) - exact/comparable` is populated for plans with a published finite request quota and for direct API rows.

### Benchmark Conversion

The benchmark workload is:

* **Input tokens**: 60,000 per request
* **Output tokens**: 1,000 per request
* **Cache hit rate**: 85% of input tokens
* **Total tokens for token allowances**: 61,000 per request

Credits and dollar-value allowances use **GPT-5.6 Terra** direct API short-context prices: $2.00/M input, $0.20/M cached input, and $12.00/M output. That produces a benchmark direct-API request cost of approximately **$0.0402**.

```text
uncached_input = 60,000 * 0.15
cached_input = 60,000 * 0.85
benchmark_cost = (uncached_input * $0.000002)
                + (cached_input * $0.0000002)
                + (1,000 * $0.000012)
```

The benchmark is useful for scale comparisons, but it is not a provider guarantee. Change `request_profile` in [data/assumptions.json](./data/assumptions.json) to model a different agent workload.

### Conservative Worst Case

The CSV also includes `Worst-case Monthly Requests`, `Worst-case Cost per Request ($)`, and `Worst-case Monthly Tokens`. For dollar-value allowances, this scenario assumes the same 60,000 input and 1,000 output tokens with a conservative **50% cache hit rate**. At the GPT-5.6 Terra reference prices, that is $0.078 per request instead of the typical cached benchmark's $0.0402.

For OpenCode Go, the worst-case calculation uses each model's usage budget and its list prices taken from the cached OpenRouter catalog (`openrouter_cache.json`), the same source as the API rows, rather than a hand-kept price copy. The console's request table remains the typical-use estimate; the worst-case columns show how far that estimate moves when caching is only moderately effective. A model that the catalog lacks (LongCat 2.5) keeps no worst-case figure instead of an invented price.

### Published Model Estimates

Some providers publish request counts only for a named model and a representative token profile. These are still useful for the goal of this project, but they must not be presented as universal plan limits. The calculator keeps them as `Estimate=yes` rows, preserves the published 5-hour, weekly, and monthly counts, and includes token totals when the provider publishes the token profile.

OpenCode Go is the clearest example: the console publishes 27 model rows with a request count and a dollar limit each. Those rows are included in the benchmark section of the CSV rather than being discarded as "no request count". Model rows use the calculator's 61,000-token benchmark profile, so they stay comparable with every other plan; the per-model token profiles that older console versions published are no longer available.

### Z.ai Credit Estimate

Z.ai credits are calculated from model-specific multipliers. The CSV uses GLM-5.3 at peak pricing:

```text
credits = (input * 6.9 + cached_input * 1.7 + output * 24) / 10,000
```

Off-peak usage is charged at half the standard rate, so the real request capacity can be roughly twice the conservative estimate. MCP calls also consume credits and are not included in the request calculation.

### API Pricing

OpenRouter model prices are cached locally in `openrouter_cache.json`. OpenRouter's API response stores prices per token; the documentation tables generally display the equivalent price per million tokens. The API request formula is:

```text
cost = (uncached_input * input_price)
     + (cached_input * cached_input_price)
     + (output * output_price)
```

If a model does not expose a cached-input price, the script assumes a 50% discount for the cached portion. DeepSeek direct API rows use the current peak and off-peak rates separately.

## Limitations

* A request is not a consistent unit across providers. Some agent products count model calls, while others count tokens, credits, or weighted tasks.
* ChatGPT, Claude, Kimi, and OpenCode usage can vary with context size, model choice, tool calls, reasoning, and server demand.
* Daily, weekly, and 5-hour windows may be rolling or calendar based; the monthly conversion is only a workday scenario.
* Currency conversions are approximate and do not include tax.
* A low cost per request says nothing about model quality, latency, privacy, availability, or tool compatibility.

## Output

The CSV is sorted in this order:

1. API rows and subscriptions with published finite request quotas.
2. Benchmark estimates.
3. Plans that cannot be assigned a request denominator.

The extended columns include model name, quota basis, estimate flag, source URL, effective capacity, benchmark request and token capacity, conservative worst-case request and token capacity, usage budgets, credit/token/energy allowances, and notes. Blank cost-per-request cells mean that no defensible request comparison was available for that row.

### How Ties Are Ordered in the Ranking Reports

`reports/subscription_value_ranking.csv` and `reports/subscription_worst_case_ranking.csv` rank paid plans by value per dollar, then apply a 50-cent rule between neighbouring plans: a better rate only outranks a cheaper plan if it saves at least **$0.50 a month at that cheaper plan's price**.

```text
waste = cheaper_cost * (1 - cheaper_value / better_value)
```

Below $0.50 the two plans count as the same deal and the cheaper one is listed first. That is why a provider selling one rate at several tiers - Synthetic Go/Standard/Big, DevPass Lite/Pro/Max, BytePlus Lite/Pro - is represented by its entry tier instead of its most expensive one, and why `Best Deal for Provider` lands on the low tier. The threshold is `VALUE_TIE_WASTE_USD` in `scripts/make_reports.py`. Measuring it in monthly dollars keeps it self-scaling: it absorbs rounding artifacts such as Synthetic Go returning 99.998% of Standard's rate, without merging rates that genuinely differ.

### Decision Reports

`scripts/make_reports.py` derives the small CSVs in [reports/](./reports) from the master CSV:

| Report | Question it answers |
| :--- | :--- |
| `coding_subscription_picks.csv` | Two coding plan suggestions within a $50/month budget (inclusive): one built on the best flash coding models, one on the strongest coding models? |
| `model_coding_leaderboard.csv` | Every model on every subscription up to $50/month (inclusive) with its measured coding score, evidence grade, and tier? |
| `coding_plan_value.csv` | For each provider, which tier is the best value per dollar — and does a bigger tier buy more capacity at a *worse* rate? |
| `docs/research/coding-model-benchmarks.md` | Measured coding benchmark comparison with sources, retrieval dates, and the update method |
| `budget_tiers.csv` | Best options at fixed $0-$200 monthly budgets? |
| `subscription_value_ranking.csv` | Which paid plan gives the most benchmark tokens per dollar? |
| `subscription_worst_case_ranking.csv` | Same, under the conservative 50%-cache scenario? |
| `model_value_ranking.csv` | For each model, which plan or API offers the best rate? |
| `subscription_vs_api_break_even.csv` | At what monthly usage does a subscription beat same-model API pay-per-use? |
| `best_case_ranking.csv` | Best-case cost per request (API with 100% cache hits vs fixed subscription quotas)? |
| `rate_limit_bottlenecks.csv` | Which quota window (5-hour/weekly/monthly/daily) binds each plan? |

Both coding reports are computed from versioned data files, not hand-written
lists: [data/models.json](./data/models.json) holds each model's measured
scores with an evidence grade (A multi-board index, B single board, C lineage
estimate, D no data), and [data/plans.json](./data/plans.json) holds each
plan's model lineup. Grounding, sources, and the refresh procedure are in
[docs/research/coding-model-benchmarks.md](./docs/research/coding-model-benchmarks.md)
(retrieved 2026-12-13). The budget cap is `budget_cap_usd` in
[data/assumptions.json](./data/assumptions.json), inclusive, so a
plan costing exactly $50 counts (the reports cover sub-$51).

`coding_plan_value.csv` answers the tier question directly. Plans of the same
provider are grouped, benchmark requests per dollar are computed for each, and
the best-rate tier is marked. A bigger tier that buys only capacity at a worse
rate is flagged in words (for example Charm Hyper Shred Energy at $50 pays
2.25x the price per request of Shred Diet at $10 for the same catalog), so the
cheapest adequate tier is never hidden behind a larger one. The picks report
repeats that warning in its caveat column wherever a suggested plan is not the
value leader of its provider. When a new model
appears on a subscription without a benchmark row, `make reports` prints a
TODO naming it. The flash picks are the
models with the cheapest measured cost per solved SWE-bench task (DeepSeek
V4.1 Flash-1017, DeepSeek V4 Flash, GLM-5.3-Flash); the strongest picks are
the frontier tier of the boards (Claude Opus 5.5 / Sonnet 5.5 / Fable 5.2,
GPT-6.1 Sol/Terra, Kimi K3.1 Pro, Copilot Fusion, DeepSeek V4 Pro, GLM-5.3).

### Subscription Picker Page

[wizard/index.html](./wizard/index.html) is a static page that answers the
buying question interactively. You set a monthly budget, the model families
you want, individual models to leave out, a minimum model tier, an optional
strong-flash-model requirement, and a minimum monthly capacity. The plan list
re-ranks on every change, sorted by combined value and strength, requests per
dollar, capacity, model strength, or price.

```bash
make wizard   # writes wizard/data.js
```

Then open `wizard/index.html` in a browser. No web server is needed: the data
is a plain script assignment (`window.WIZARD_DATA`), not a `fetch()`, so it
loads from `file://`.

`scripts/make_wizard.py` builds the payload from the same master CSV, model
benchmarks and plan lineups as the reports, so the page and the CSVs cannot
disagree. It aggregates per-model master rows into one entry per plan you can
actually buy (`OpenCode Go`, not nineteen `OpenCode Go (model)` rows) and
labels every capacity with its source. Plans with no published capacity, no
published lineup or no coding benchmark stay visible as a separate **not
ranked** list with the reason stated, instead of being dropped or guessed.

#### What "requests per dollar" means on the page

A plan's capacity is **one** number: either the allowance of the single model
with the most monthly requests among the models that pass your filters, or a
quota the plan shares across its whole lineup (BytePlus, Alibaba). It is not
the sum of the lineup, because a plan's models do not each get the full quota.

Consequences, which the cards now state in words:

* The card names the model that supplied the number, so the figure is never
  anonymous.
* When that model has **no coding score at all**, the card says so in a warning
  ("the allowance comes from GLM-4.7-Flash, which has no coding score"). Such a
  model can carry a large allowance, so it can carry a plan to the top of the
  value sort. Set a strength floor to exclude it.
* When the allowance and the best coding index come from **different models**,
  the card says that too, rather than implying one model gives both.
* Each card names the number the current sort used, so a re-order after a filter
  change is explained instead of surprising.

#### Choosing models

Step 2 picks families and step 3 picks individual models. One rule governs both:
**the models in use**, plus the left-out tray underneath it.

* Picking a family puts every model of that family in use.
* Clicking a model in the in-use list moves it to **left out**. Clicking it in
the left-out tray moves it back. Nothing is filtered by plan: a plan keeps its
remaining models, so its capacity, value and rank all recompute. That is how
"no DeepSeek V4 Flash" changes the answer rather than just hiding rows.
* Picking a family again **clears its models from the left-out tray**, which is
what makes "select the family" mean "I want all of it".
* A family chip shows three states: off, dashed and cyan (**partly in use**, for
example one of its models is left out), and solid cyan (**all of it in use**).
Clicking a partly-used family fills it back up instead of switching it off, so
one click never removes models you meant to keep.

Leaving every family and every model alone means no model restriction at all;
the **Any** button restores that state.

Example: with a $50 budget and the DeepSeek family, OpenCode Go leads because
its allowance comes from `DeepSeek V4.1 Flash 1017` (216,500 requests a month,
21,650 per $1). Leave out both `DeepSeek V4.1 Flash 1017` and
`DeepSeek V4 Flash` and it drops out of the ranking entirely: its only
remaining DeepSeek model, `V4 Pro`, publishes 5,200 requests a month. BytePlus
Lite then takes the top spot.

#### Why each row sits where it does

Every card states the number the active sort used, then compares it with the
row directly above and the row directly below, naming the deciding factor:

```text
Best of 8 · 3,780 requests per $1 — ahead of BytePlus Lite (3,780 vs 2,400 requests per $1).
#3 of 8 · 0.58 combined score — behind BytePlus Lite (0.73 vs 0.58 combined score);
         ahead of Synthetic Standard (the same combined score; $9 instead of $30 a month).
```

When two plans tie on the metric, the sentence says so and gives the tie-break
that actually applied (cheaper price, then larger allowance). A separate line
names the models the two headline numbers came from. Together these explain a
re-order after any filter change instead of leaving it unexplained.

#### The "strong flash model" toggle

This option is deliberately narrow: cheap output (\le $1.50/Mtok) **and** at
least the strong tier. `is_flash_model()` in `scripts/make_reports.py` is the
wider reports test; `is_strong_flash()` in `scripts/make_wizard.py` adds the
tier floor, so a cheap model with no coding score, or one that is only capable
tier (`Hy4`), does not count.

Turning it on can re-order the list, and that is correct. The toggle removes
models from the matching set, so the model that used to supply a plan's
allowance can disappear, and its requests per dollar falls. Example: Synthetic
Go/Standard get their headline allowance from `GLM-4.7-Flash` (a 30B model with
no coding index, described in `data/models.json` as "capacity filler
only"). The toggle rejects that model, so Synthetic's value drops from 3,998 to
1,477 requests per dollar. OpenCode Go is unaffected at 21,650 per dollar,
because its allowance already comes from strong flash models
(`DeepSeek V4.1 Flash 1017` and `GLM-5.3-Flash`).

A strength floor of capable or above already disqualifies `GLM-4.7-Flash`
entirely, because model tiers filter the matching set before capacity is taken.

## License

This repository and its contents are licensed under [the MIT license](./LICENSE).

## Notes on Efficient LLM Use

* [Optimizing API Usage](./docs/Optimizing_API_Usage.md)
* [How AI Agents Optimize Cost](./docs/How_AI_Agents_Optimize_Cost.md)
* [Prompt best practice](https://platform.kimi.ai/docs/guide/prompt-best-practice)
