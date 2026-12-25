# AI Pricing Comparison Calculator

## Overview

`scripts/calculate.py` compares AI subscription plans with direct API pricing for a heavy coding-agent workload. It reads the cached OpenRouter model catalog and writes a CSV tha calculates subscription vs API cost.

 
**Want the answer instead of the CSVs?** Open [wizard/index.html](./wizard/index.html). The subscription picker asks your budget, model families and minimum strength, then re-ranks every plan live in the browser. No server needed; it works from `file://`.

The comparison now separates three cases:

1. **Published request quotas and direct API rows** have a directly comparable cost per request.
2. **Benchmark estimates** convert a provider's published credits or token allowance using an explicit model and workload assumption.
3. **Non-comparable plans** remain documented, but do not receive a fabricated request quota or cost per request.

Reviewed: **2026-12-14**. Prices are standard month-to-month list prices unless a note says otherwise. Promotions, annual equivalents, taxes, and currency conversion can change the result.

## Output

The CSV report is in [subscription_vs_api_comparison.csv](./subscription_vs_api_comparison.csv).

<details markdown="1">
<summary>The CSV is sorted in this order</summary>

1. API rows and subscriptions with published finite request quotas.
2. Benchmark estimates.
3. Plans that cannot be assigned a request denominator.

The extended columns include model name, quota basis, estimate flag, source URL, effective capacity, benchmark request and token capacity, conservative worst-case request and token capacity, usage budgets, credit/token/energy allowances, and notes. Blank cost-per-request cells mean that no defensible request comparison was available for that row.
</details>


### Subscription Picker Page

[wizard/index.html](./wizard/index.html) is a static page that answers the
buying question interactively. You pick the benchmark categories to judge
strength on (coding, reasoning, math, knowledge, agentic — or none for the
generic score), a monthly budget, the model families you want, individual
models to leave out, a minimum model tier, an optional strong-flash-model
requirement, and a minimum monthly capacity. The plan list re-ranks on every
change, sorted by combined value and strength, tokens per dollar, capacity,
model strength, or price.

<details markdown="1">
<summary>Subscription Picker Details...</summary>

```bash
make          # calculate, reports, wizard payload and docs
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

This option is deliberately narrow: cheap output (≤ $1.50/Mtok) **and** at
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

</details>


### Decision Reports

Small decision-supporting CSVs are generated by `scripts/make_reports.py`  into [reports/](./reports) based on the master CSV. Every file below can be downloaded from the published site:

<!-- BEGIN GENERATED: decision-reports -->

| Report | Question it answers |
| :--- | :--- |
| [coding_subscription_picks.csv](./reports/coding_subscription_picks.csv) | Two coding plan suggestions within a $50/month budget (inclusive): one built on the best flash coding models, one on the strongest coding models? |
| [model_coding_leaderboard.csv](./reports/model_coding_leaderboard.csv) | Every model on every subscription up to $50/month (inclusive) with its measured coding score, evidence grade, and tier? |
| [coding_plan_value.csv](./reports/coding_plan_value.csv) | For each provider, which tier is the best value per dollar - and does a bigger tier buy more capacity at a *worse* rate? |
| [budget_tiers.csv](./reports/budget_tiers.csv) | Best options at fixed $0-$200 monthly budgets? |
| [subscription_value_ranking.csv](./reports/subscription_value_ranking.csv) | Which paid plan gives the most benchmark tokens per dollar? |
| [subscription_worst_case_ranking.csv](./reports/subscription_worst_case_ranking.csv) | Same, under the conservative 50%-cache scenario? |
| [model_value_ranking.csv](./reports/model_value_ranking.csv) | For each model, which plan or API offers the best rate? |
| [subscription_vs_api_break_even.csv](./reports/subscription_vs_api_break_even.csv) | At what monthly usage does a subscription beat same-model API pay-per-use? |
| [best_case_ranking.csv](./reports/best_case_ranking.csv) | Best-case cost per request (API with 100% cache hits vs fixed subscription quotas)? |
| [rate_limit_bottlenecks.csv](./reports/rate_limit_bottlenecks.csv) | Which quota window (5-hour/weekly/monthly/daily) binds each plan? |
| [data_gaps.csv](./reports/data_gaps.csv) | Which facts are missing (price, benchmark, rate limit, lineup) and why no public source has them? |
| [data_freshness.csv](./reports/data_freshness.csv) | How old is each provider's pricing data, and which providers are stale? |
| [docs/research/coding-model-benchmarks.md](./docs/research/coding-model-benchmarks.md) | Measured coding benchmark comparison with sources, retrieval dates, and the update method |
| [docs/research/benchmark-categories.md](./docs/research/benchmark-categories.md) | Sources, licences and coverage for the picker's benchmark categories (coding, reasoning, math, knowledge, agentic) |

<!-- END GENERATED: decision-reports -->

<details markdown="1">
<summary>Report Details...</summary>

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
provider are compared as a group, benchmark requests per dollar are computed for each, and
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

#### Ranking Reports

`reports/subscription_value_ranking.csv` and `reports/subscription_worst_case_ranking.csv` rank paid plans by value per dollar, then apply a 50-cent rule between neighbouring plans: a better rate only outranks a cheaper plan if it saves at least **$0.50 a month at that cheaper plan's price**.

```text
waste = cheaper_cost * (1 - cheaper_value / better_value)
```

Below $0.50 the two plans count as the same deal and the cheaper one is listed first. That is why a provider selling one rate at several tiers - Synthetic Go/Standard/Big, DevPass Lite/Pro/Max, BytePlus Lite/Pro - is represented by its entry tier instead of its most expensive one, and why `Best Deal for Provider` lands on the low tier. The threshold is `VALUE_TIE_WASTE_USD` in `scripts/make_reports.py`. Measuring it in monthly dollars keeps it self-scaling: it absorbs rounding artifacts such as Synthetic Go returning 99.998% of Standard's rate, without merging rates that genuinely differ.

Every ranking report lists its rows cheapest first. `subscription_value_ranking.csv`, `subscription_worst_case_ranking.csv`, `coding_plan_value.csv`, `subscription_vs_api_break_even.csv`, and `rate_limit_bottlenecks.csv` sort by monthly cost; `budget_tiers.csv` sorts by monthly cost inside each budget; `best_case_ranking.csv` and `model_value_ranking.csv` sort by cost per request, with rows that have no per-request price last by monthly cost. The `Rank` and `Rank in Model` columns still hold the value-based ranks, so they do not run in row order.

</details>


## Calculations

### Capacity Assumptions

<!-- BEGIN GENERATED: capacity-assumptions -->

* **Working days per month**: 22
* **Working hours per day**: 8
* **Working hours per month**: 176
* **5-hour blocks per month**: 35.2
* **Working weeks per month**: 4.4
* **Tokens per benchmark request**: 61,000 (60,000 input at 85% cache hit plus 1,000 output)

<!-- END GENERATED: capacity-assumptions -->

These are a workday scenario, not a claim that calendar-day quotas reset only on workdays.

### Published Request Cost

For each documented request quota, the calculator converts each window to a monthly scenario capacity:

<!-- BEGIN GENERATED: capacity-formulas -->

```text
5-hour capacity = 5-hour limit * 35.2
weekly capacity = weekly limit * 4.4
monthly capacity = monthly limit
```

<!-- END GENERATED: capacity-formulas -->

The effective capacity is the **smallest positive capacity across all published windows**. This matters for plans such as Alibaba and BytePlus, where the monthly quota is tighter than the 5-hour quota.

```text
effective_capacity = min(all available window capacities)
published_cost_per_request = monthly_cost / effective_capacity
```

The CSV still includes the cost per request for each individual window. `Cost per Request ($) - exact/comparable` is populated for plans with a published finite request quota and for direct API rows.

### Benchmark Conversion

The benchmark workload is:

<!-- BEGIN GENERATED: benchmark-workload -->

* **Input tokens**: 60,000 per request
* **Output tokens**: 1,000 per request
* **Cache hit rate**: 85% of input tokens
* **Total tokens for token allowances**: 61,000 per request

Credits and dollar-value allowances use **GPT-6.1 Terra** direct API short-context prices: $2.00/M input, $0.20/M cached input, and $12.00/M output. That produces a benchmark direct-API request cost of approximately **$0.0402**.

```text
benchmark_cost = (60,000 * 0.15 * $0.000002)
                + (60,000 * 0.85 * $0.0000002)
                + (1,000 * $0.000012)
```

<!-- END GENERATED: benchmark-workload -->

The benchmark is useful for scale comparisons, but it is not a provider guarantee. Change `request_profile` in [data/assumptions.json](./data/assumptions.json) to model a different agent workload.

### Conservative Worst Case

The CSV also includes `Worst-case Monthly Requests`, `Worst-case Cost per Request ($)`, and `Worst-case Monthly Tokens`. For dollar-value allowances:

<!-- BEGIN GENERATED: worst-case-costs -->

With a conservative **50% cache hit rate** for the same request, the GPT-6.1 Terra reference prices give $0.0780 per request instead of the typical cached benchmark's $0.0402.

<!-- END GENERATED: worst-case-costs -->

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


## Where the data lives

Everything this repo knows sits in [data/](./data), and every script reads it
through `scripts/catalog.py`. A fact is written once:

| File | Holds |
| :--- | :--- |
| [data/assumptions.json](./data/assumptions.json) | request profile, working month, benchmark model, tier floors, flash threshold, budget cap, tie window |
| [data/providers.json](./data/providers.json) | provider ids, labels, source URLs |
| [data/models.json](./data/models.json) | model ids, display names, families, OpenRouter ids, output price, coding benchmark and evidence grade |
| [data/plans.json](./data/plans.json) | every subscription plan (cost, provider, source, notes, model lineup) and the hand-maintained API offers |

`data/plans.json` tracks subscription plans only: prepaid/PAYG-only API
providers are not plans (see [ADR 0001](./docs/adrs/0001-subscription-plans-only.md)).
Rows reference plans and models by id, so nothing is matched by name. To
update prices, add a plan or fix a score, edit the JSON file and run `make`;
`make test` checks that every reference resolves and every id is unique.
Everything else in the repo - the master CSV, `reports/`, `wizard/data.js` and
the data tables in this README and in `docs/` - is generated by `make`.

## Current Subscription Data

### Published Request Quotas

These rows have a finite request quota published by the provider. The calculator uses the binding quota when a plan publishes multiple windows.

<details markdown="1">
<summary>Table of Published Request Quotas</summary>

<!-- BEGIN GENERATED: published-request-quotas -->

| Plan | Monthly Cost | Published quota | Notes |
| :--- | ---: | :--- | :--- |
| Awan LLM Lite | $0 | 200 small, 10 medium, 10 large/day | Free tier; small-model quota |
| OpenRouter Free | $0 | 50/day | Free model variants; under $10 lifetime credits |
| OpenRouter Free ($10+ credits) | $0 | 1,000/day | Free model variants; requires at least $10 lifetime credits |
| Awan LLM Core | $5 | 5,000 small, 3,000 medium, 10 large/day | Small-model quota; 20 requests/minute |
| Awan LLM Plus | $10 | 10,000 small, 6,000 medium, 2,000 large/day | Small-model quota; 50 requests/minute |
| BytePlus Lite | $10 | 1,900/5h; 12,000/week; 24,000/month | Current Coding Plan quota; verified 2026-12-15: quotas unchanged (1,900/5h, 12,000/week, 24,000/month); quota is model invocations, shared across models |
| Awan LLM Pro | $20 | 80,000 small, 40,000 medium, 30,000 large/day | Small-model quota; 100 requests/minute |
| Alibaba Cloud Studio Pro | $50 | 6,000/5h; 45,000/week; 90,000/month | Each prompt deducts quota per model call (5-10 per simple task); quota replenishes daily at 00:00 UTC+8; limited-time offer. Lite is no longer available to new subscribers |
| BytePlus Pro | $50 | 9,500/5h; 60,000/week; 120,000/month | Current Coding Plan quota; verified 2026-12-15: quotas unchanged (1,900/5h, 12,000/week, 24,000/month); quota is model invocations, shared across models |

Sources: [Alibaba Cloud](https://www.alibabacloud.com/help/en/model-studio/coding-plan), [Awan LLM](https://awanllm.com/pricing), [BytePlus](https://docs.byteplus.com/en/docs/ModelArk/1925114), [OpenRouter](https://openrouter.ai/docs/limits).

<!-- END GENERATED: published-request-quotas -->

</details>

### Benchmark Estimates

These plans do not publish a universal request count. The CSV marks them with `Estimate=yes` and puts the result in `Benchmark Cost per Request ($)` rather than the exact/comparable column.

<details markdown="1">
<summary>Table of Benchmark Estimates</summary>

<!-- BEGIN GENERATED: benchmark-estimates -->

| Plan | Monthly Cost | Current basis | Estimate caveat |
| :--- | ---: | :--- | :--- |
| StepFun Flash Mini | $6.99 | 400M monthly credits | 400M monthly credits; no longer available for new purchases (grandfathered subscribers keep the tier) |
| Synthetic Go | $9 | 47.2M-2.2B/month | Generous limits and reliable access. $9/month; weekly credit limit regenerates (2% every ~3.4 h, full reset in 1 week); no 5-hour or monthly limits. |
| Baidu Comate Personal Professional | $9.72 | 25K monthly credits | CNY 70/month (listed; resellers note 59 promo) with 25,000 credits/month; credits burn per token at per-model rates; Auto-Free fallback at 150k tokens/h |
| StepFun Flash Plus | $9.99 | 1.6B monthly credits | 1.6B monthly credits; old request-based Coding Plan replaced by Token Plan |
| Charm Hyper Shred Diet | $10 | 100/5h; 180/week credits; 2 concurrent requests | $10/month; 180 Hypercredits/week (≈$9.00 inference/week); 100 credits per 5-hour window; 2 concurrent requests. |
| GitHub Copilot Pro | $10 | $15 of usage value | $15 monthly AI credits; request count varies by model and task; plus a variable flex allotment ($5/month) |
| OpenCode Go | $10 | 98-60,700/5h; 245-151,750/week; 490-303,500/month | Console estimate of model requests per 5 hours; billed at the plan's own per-token rates |
| Z.ai Lite | $18 | 2,000/5h credits; 10,000/week credits | 2,000/10,000 credits; request estimate uses GLM-5.3 and peak multipliers |
| Kimi Moderato | $19 | 300/5h; 60 monthly credits | Approximate lower-tier Kimi Code estimate; 60 shared monthly agent credits; Code docs publish roughly 300-1,200 requests per 5h |
| Charm Hyper Shred Classic | $20 | 150/5h; 250/week credits; 3 concurrent requests | $20/month; 250 Hypercredits/week (≈$12.50 inference/week); 150 credits per 5-hour window; 3 concurrent requests. |
| ChatGPT Plus | $20 | 5-350/5h | Published range: 15-150 local messages per 5h |
| DevPass Lite | $29 | $58 of usage value | 2x provider-rate usage; 10% weekly frontier fair-use allowance |
| StepFun Flash Pro | $29 | 8B monthly credits | 8B monthly credits; old request-based Coding Plan replaced by Token Plan |
| Synthetic Standard | $30 | 157M-7.32B/month | Larger limits for more demanding projects. $30/month; weekly credit limit regenerates (2% every ~3.4 h, full reset in 1 week); no 5-hour or monthly limits. |
| Baidu Comate Personal Flagship | $38.89 | 100K monthly credits | CNY 280/month (listed; resellers note 199 promo) with 100,000 credits/month; credits burn per token at per-model rates; Auto-Free fallback at 500k tokens/h |
| GitHub Copilot Pro+ | $39 | $70 of usage value | $70 monthly AI credits; request count varies by model and task; plus a variable flex allotment ($31/month) |
| Kimi Allegretto | $39 | 500/5h; 150 monthly credits | Approximate Kimi Code estimate; 150 shared monthly agent credits; quota is shared with Kimi membership |
| Regolo Core | $42.90 | 20M/day | EUR 39/month; 20M tokens/day and up to 600M tokens/month, before VAT |
| Charm Hyper Shred Energy | $50 | 250/5h; 400/week credits; 4 concurrent requests | $50/month; 400 Hypercredits/week (≈$20.00 inference/week); 250 credits per 5-hour window; 4 concurrent requests. |
| StepFun Flash Max | $59 | 20B monthly credits | 20B monthly credits; tier repriced from $99/40B (verified 2026-12-15) |
| Z.ai Pro | $72 | 12,000/5h credits; 60,000/week credits | 12,000/60,000 credits; request estimate uses GLM-5.3 and peak multipliers |
| DevPass Pro | $79 | $158 of usage value | 2x provider-rate usage; 12% weekly frontier fair-use allowance |
| Synthetic Big | $90 | 472M-22B/month | Biggest limits for the biggest projects. $90/month; weekly credit limit regenerates (2% every ~3.4 h, full reset in 1 week); no 5-hour or monthly limits. |
| Regolo Boost | $97.90 | 50M/day | EUR 89/month; 50M tokens/day and up to 1.5B tokens/month, before VAT |
| Kimi Allegro | $99 | 800/5h; 360 monthly credits | Approximate Kimi Code estimate; 360 shared monthly agent credits; quota is shared with Kimi membership |
| Charm Hyper Shred Nitro | $100 | 400/5h; 690/week credits; 8 concurrent requests | $100/month; 690 Hypercredits/week (≈$34.50 inference/week); 400 credits per 5-hour window; 8 concurrent requests. |
| GitHub Copilot Max | $100 | $200 of usage value | $200 monthly AI credits; request count varies by model and task; plus a variable flex allotment ($100/month) |
| Z.ai Max | $160 | 28,000/5h credits; 140,000/week credits | 28,000/140,000 credits; request estimate uses GLM-5.3 and peak multipliers |
| DevPass Max | $179 | $358 of usage value | 2x provider-rate usage; 15% weekly frontier fair-use allowance |
| Regolo Pro | $185.90 | 100M/day | EUR 169/month; 100M tokens/day and up to 3B tokens/month, before VAT |
| Kimi Vivace | $199 | 1,200/5h; 720 monthly credits | Approximate upper-tier Kimi Code estimate; 720 shared monthly agent credits; quota is shared with Kimi membership |
| Charm Hyper Shred Animal | $200 | 700/5h; 1,200/week credits; 12 concurrent requests | $200/month; 1,200 Hypercredits/week (≈$60.00 inference/week); 700 credits per 5-hour window; 12 concurrent requests. |
| Regolo Scale | $350.90 | 200M/day | EUR 319/month; 200M tokens/day and up to 6B tokens/month, before VAT |

Sources: [Baidu Comate](https://cloud.baidu.com/doc/COMATE/s/rlnvnio4a), [Charm Hyper](https://hyper.charm.land/), [DevPass](https://devpass.llmgateway.io/pricing), [GitHub Copilot](https://github.com/features/copilot/plans), [Kimi](https://www.kimi.ai/help/membership/membership-pricing), [OpenAI](https://developers.openai.com/codex/pricing), [OpenCode](https://opencode.ai/console/go), [Regolo](https://regolo.ai/pricing/), [StepFun](https://platform.stepfun.ai/docs/en/step-plan/overview), [Synthetic](https://synthetic.new/pricing), [Z.ai](https://docs.z.ai/devpack/overview).

<!-- END GENERATED: benchmark-estimates -->

</details>

OpenCode Go is a first-class published model estimate, not an unquantified plan. The [Go console](https://opencode.ai/console/go) lists every included model with an estimated request count per 5 hours and a monthly dollar limit (what the plan covers if that model is used alone). Because the 5-hour limit is 20% of the monthly allowance and the weekly limit is 50%, the calculator derives the weekly and monthly request limits from the published 5-hour figure. It keeps one row per model, so the plan's large model-to-model differences stay visible. The row set was refreshed from the console on **2026-12-14** (27 models); four further models are uncounted and have no row - Beam Contributor, Iceman Contributor Free, Muse Ember 1.1 Free, and SubQ Savant 1.4 Free, all listed as unlimited and free.

### Tracked but Not Ranked by Request Cost

No honest single request denominator is available for these plans from the published information:

Here, a "numeric budget" means a finite allowance such as dollars of model usage, tokens, credits, or kWh that can be converted using a named model and workload. A concurrency count alone only says how many requests may run at once; without request duration or a finite usage allowance it does not say how many requests a month the subscription supports.

<details markdown="1">
<summary>Table of Tracked but Not Ranked</summary>

<!-- BEGIN GENERATED: tracked-not-ranked -->

| Plan | Monthly Cost | Published basis |
| :--- | ---: | :--- |
| Claude Free | $0 | No fixed message count; usage depends on model, task, and context |
| GitHub Copilot Free | $0 | Limited chat and agent usage (no published request count); 2,000 inline suggestions per month |
| ChatGPT Go | $8 | GPT-6 Luna at Standard speed in the desktop app, subject to rollout |
| Standard Compute Starter | $19 | Flat-rate smart routing with a private monthly compute budget; no public numeric request quota |
| Claude Pro | $20 | $17/month effective annual price is documented separately |
| Neuralwatt Basic | $20 | $20/month buys 2.35 kWh at $8.50/kWh; covers about $23.53 of listed token prices; energy allowance, monthly; every request is held to its listed token price |
| Ollama Cloud Pro | $20 | Usage is model- and token-dependent; session and weekly limits are not published numerically |
| MiniMax Go | $22 | 1x Go usage; no 5-hour limit on M4, DeepSeek V4.1 Flash and M3.1 Flash; usage relative, no fixed prompt count |
| Featherless Chat | $25 | Unlimited monthly requests; four concurrent units, context up to 32K, model-dependent concurrency |
| Standard Compute Economy | $39 | Flat-rate smart routing with a private monthly compute budget; no public numeric request quota |
| Neuralwatt Standard | $50 | $50/month buys 6.25 kWh at $8.00/kWh; covers about $62.50 of listed token prices; energy allowance, monthly; every request is held to its listed token price |
| MiniMax Explore | $55 | 3x Go usage; no 5-hour limit on M4, DeepSeek V4.1 Flash and M3.1 Flash; usage relative, no fixed prompt count |
| Awan LLM Max | $80 | Unlimited requests/day for all model sizes; no finite CPR denominator |
| Standard Compute Standard | $89 | Flat-rate smart routing with a private monthly compute budget; no public numeric request quota |
| ChatGPT Pro $100 | $100 | No fixed request count published; 5x Pro usage |
| Claude Max 5x | $100 | 5x Pro usage every 5 hours and weekly; $100/month in API credits |
| Neuralwatt Pro | $100 | $100/month buys 13.33 kWh at $7.50/kWh; covers about $133.33 of listed token prices; energy allowance, monthly; every request is held to its listed token price |
| MiniMax Build | $132 | 7.5x Go usage; usage relative, no fixed prompt count |
| ChatGPT Pro $200 | $200 | No fixed request count published; 20x Pro usage |
| Claude Ultra | $200 | 20x Pro usage every week; no 5-hour limit for verified accounts; $200/month in API credits |
| MiniMax Scale | $200 | 11.5x Go usage; all models subject only to the weekly limit; usage relative, no fixed prompt count |
| Neuralwatt Max | $200 | $200/month buys 28.57 kWh at $7.00/kWh; covers about $285.71 of listed token prices; energy allowance, monthly; every request is held to its listed token price |
| Standard Compute Pro | $249 | Flat-rate smart routing with a private monthly compute budget; no public numeric request quota |

Sources: [Anthropic](https://claude.com/pricing), [Awan LLM](https://awanllm.com/pricing), [Featherless](https://featherless.ai/docs/plans), [GitHub Copilot](https://github.com/features/copilot/plans), [MiniMax](https://platform.minimax.io/docs/guides/pricing-token-plan), [Neuralwatt](https://portal.neuralwatt.com/pricing), [Ollama](https://ollama.com/pricing), [OpenAI](https://developers.openai.com/codex/pricing), [Standard Compute](https://standardcompute.com/).

<!-- END GENERATED: tracked-not-ranked -->

</details>

Unavailable or custom tiers are excluded from the calculator: BlackBox individual plans, Cerebras Code Pro/Max, Ollama Max, enterprise/custom tiers, and Featherless business/custom tiers.


## Limitations

* A request is not a consistent unit across providers. Some agent products count model calls, while others count tokens, credits, or weighted tasks.
* ChatGPT, Claude, Kimi, and OpenCode usage can vary with context size, model choice, tool calls, reasoning, and server demand.
* Daily, weekly, and 5-hour windows may be rolling or calendar based; the monthly conversion is only a workday scenario.
* Currency conversions are approximate and do not include tax.
* A low cost per request says nothing about model quality, latency, privacy, availability, or tool compatibility.

## License

This repository and its contents are licensed under [the MIT license](./LICENSE).

## Notes on Efficient LLM Use

* [Optimizing API Usage](./docs/Optimizing_API_Usage.md)
* [How AI Agents Optimize Cost](./docs/How_AI_Agents_Optimize_Cost.md)
* [Prompt best practice](https://platform.kimi.ai/docs/guide/prompt-best-practice)
