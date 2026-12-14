# AI Pricing Comparison

Reviewed: **2025-11-24**

This document records the current pricing and quota evidence used by `scripts/calculate.py`. The authoritative numbers live in [data/](../data/README.md): this page explains them in prose, so treat the data files as correct when the two disagree. The calculator distinguishes finite published request quotas from model-dependent benchmark estimates. See [README.md](../README.md) for the formulas and assumptions.

## API Model Pricing

### OpenAI

Prices below are per 1M tokens for short-context standard processing. The calculator's benchmark uses GPT-6.1 Terra with an 85% cache hit rate.

| Model | Input | Cached input | Output |
| :--- | ---: | ---: | ---: |
| GPT-6.1 Sol | $2.00 | $0.10 | $10.00 |
| GPT-6.1 Terra | $1.00 | $0.05 | $5.00 |
| GPT-6.1 Luna | $0.20 | $0.02 | $1.20 |
| GPT-6 Sol | $2.00 | $0.05 | $10.00 |
| GPT-6 Astra | $2.50 | $0.25 | $12.00 |

Fast and Ultrafast modes are charged at a higher rate. Data-residency processing can add a 10% uplift for eligible models.

GPT-5.6 Sol, Terra, and Luna models have been retired from OpenAI's Codex. Source: [OpenAI API pricing](https://developers.openai.com/api/docs/pricing).

### Anthropic

| Model | Input | 5-minute cache write | Cache read | Output |
| :--- | ---: | ---: | ---: | ---: |
| Claude Fable 5 | $10.00 | $12.50 | $1.00 | $50.00 |
| Claude Opus 5 | $5.00 | $6.25 | $0.50 | $25.00 |
| Claude Sonnet 5 | $2.00 | $2.50 | $0.20 | $10.00 |
| Claude Haiku 4.5 | $1.00 | $1.25 | $0.10 | $5.00 |

Batch processing is discounted by 50%. Fast mode for Opus is charged at 2x standard rates. US-only inference adds a 1.1x multiplier where enabled.

Source: [Claude pricing](https://claude.com/pricing).

### DeepSeek Direct API

Prices are per 1M tokens. DeepSeek V4 Flash and V4 Pro now resolve to the latest dated model versions while retaining the stable model IDs. Peak and off-peak rows are kept separate because off-peak prices are half the peak prices.

| Model | Period | Cache miss input | Cache hit input | Output |
| :--- | :--- | ---: | ---: | ---: |
| DeepSeek V4 Flash | Off-peak | $0.22 | $0.007 | $0.66 |
| DeepSeek V4 Flash | Peak | $0.44 | $0.014 | $1.32 |
| DeepSeek V4 Pro | Off-peak | $0.66 | $0.022 | $1.98 |
| DeepSeek V4 Pro | Peak | $1.32 | $0.044 | $3.96 |

Peak hours are 01:00-04:00 and 06:00-10:00 UTC. Both models have a 1M context window. Source: [DeepSeek Models and Pricing](https://api-docs.deepseek.com/quick_start/pricing).

### Other API Providers

OpenRouter model prices are intentionally not duplicated here. `calculate.py` reads the current model catalog from [OpenRouter](https://openrouter.ai/api/v1/models) and caches it locally in `openrouter_cache.json`.

## Subscription Plans

### OpenAI ChatGPT and Codex

ChatGPT and Codex share usage, credits, and five-hour windows. OpenAI publishes model-specific ranges rather than a universal request quota. The calculator uses the lower end of each range as a conservative benchmark estimate. OpenAI credits convert to dollar value using the following per-1M-token rates:

| Model | Input (credits) | Cached input (credits) | Output (credits) |
| :--- | ---: | ---: | ---: |
| GPT-6 Astra | 250 | 25 | 1,250 |
| GPT-6.1 Sol | 50 | 2.5 | 250 |
| GPT-6.1 Terra | 25 | 1.25 | 125 |
| GPT-6 Sol | 50 | 5 | 250 |
| GPT-6 Luna | 2.5 | 0.25 | 12.5 |

| Plan | Monthly price | GPT-6 Astra | GPT-6 Sol | GPT-6.1 Terra | GPT-6.1 Sol | GPT-6.1 Luna |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Go | $8 | Not included | Not included | Not included | Default model | Not included |
| Plus | $20 | 5-45/5h | 15-150/5h | 35-285/5h | 15-160/5h | 350-3K/5h |
| Pro ($100) | $100 | No limit | No limit | No limit | No limit | No limit |
| Pro ($200) | $200 | No limit | No limit | No limit | No limit | No limit |

OpenAI describes the five-hour range as dependent on task size, context, reasoning, tools, caching, and speed mode. The Pro plans do not publish a fixed request count and instead offer "5x" or "20x" Premium Pro capacity. Pro plans do not have five-hour limits.

Source: [Codex pricing and limits](https://developers.openai.com/codex/pricing), [GPT-6 reference](https://openai.com/index/introducing-gpt-6-introducing-gpt-6-and-gpt-6-1a/).

### Claude

| Plan | Monthly price | Usage |
| :--- | ---: | :--- |
| Free | $0 | Variable usage |
| Pro | $20 monthly, or $17 effective annual | More usage than Free; includes Claude Code |
| Max 5x | $100 | 5x Pro usage |
| Max 20x | $200 | 20x Pro usage |

Claude explicitly does not publish a fixed message count. Limits depend on model, context, task complexity, features, and demand. Paid plans use rolling five-hour limits and can have weekly or other caps. The calculator therefore does not assign Claude a request cost.

Source: [Claude plans and pricing](https://claude.com/pricing), [usage limit best practices](https://support.claude.com/en/articles/9797557-usage-limit-best-practices).

### GitHub Copilot

GitHub AI Credits are used by chat, agent mode, code review, cloud agent, Copilot CLI, and related features. Code completions and next-edit suggestions remain unlimited on paid plans.

| Plan | Monthly price | Included AI credits |
| :--- | ---: | ---: |
| Free | $0 | 50 chat/agent requests and 2,000 completions/month |
| Pro | $10 | $15 total credit value |
| Pro+ | $39 | $70 total credit value |
| Max | $100 | $200 total credit value |

Paid plans do not publish a fixed agent request count. The calculator gives them a GPT-5.6 Terra benchmark estimate only.

Sources: [Copilot plans](https://github.com/features/copilot/plans), [Copilot AI Credits](https://docs.github.com/en/copilot/concepts/billing/copilot-requests).

### OpenCode Go

OpenCode Go costs $10/month after a $5 first month. The current limits are dollar-value limits: $12 per 5 hours, $30 per week, and $60 per month. OpenCode publishes model-specific typical request estimates, token profiles, and model usage budgets. The calculator tracks all 19 published model rows; examples include:

| Model | 5 hours | Week | Month |
| :--- | ---: | ---: | ---: |
| GLM-5.2 | 880 | 2,150 | 4,300 |
| GPT-5.6 Luna | 2,050 | 5,100 | 10,250 |
| DeepSeek V4 Flash | 7,600 | 18,900 | 37,800 |

The CSV also calculates a separate conservative 50%-cache scenario from each model's published peak prices and usage budget. This is intentionally lower than the typical request table while still allowing the reasonable caching expected in coding sessions.

Source: [OpenCode Go documentation](https://opencode.ai/docs/go/).

### Kimi Code Membership

Kimi Code is included with Kimi membership. Kimi K3 is available to Moderato and above; Allegretto and above unlock K3's 1M context. Kimi K2.7 Code is available to all members, while HighSpeed requires Allegretto or higher.

| Plan | Monthly price | Approximate 5-hour requests | Shared monthly agent credits |
| :--- | ---: | ---: | ---: |
| Moderato | $19 | 300 | 60 |
| Allegretto | $39 | 500 | 150 |
| Allegro | $99 | 800 | 360 |
| Vivace | $199 | 1,200 | 720 |

These are approximate comparison estimates. The current membership page publishes shared monthly agent credits, while Kimi Code has a separate five-hour and weekly rate limit. Both the credits and rate limit vary with membership, model, context, speed tier, and feature usage. Annual equivalents are $15, $31, $79, and $159 per month.

Source: [Kimi pricing details](https://www.kimi.ai/help/membership/membership-pricing), [Kimi Code overview](https://www.kimi.com/code/docs/en/kimi-code/), [membership benefits](https://www.kimi.com/code/docs/en/kimi-code/membership.html).

### Z.ai GLM Coding Plan

Current plans are $18, $72, and $160 per month. The current system uses credits rather than fixed request counts and automatically routes older GLM-5.2/5.1 requests to GLM-5.3.

| Plan | 5-hour credits | Weekly credits |
| :--- | ---: | ---: |
| Lite | 2,000 | 10,000 |
| Pro | 12,000 | 60,000 |
| Max | 28,000 | 140,000 |

Credit usage is calculated from input, cached input, output, and MCP calls. Off-peak model usage is charged at 50% of the standard credit rate. The calculator estimates request capacity using GLM-5.3, the project token baseline, and conservative peak multipliers.

Sources: [Z.ai DevPack overview](https://docs.z.ai/devpack/overview), [plan migration notice](https://docs.z.ai/devpack/transition), [Z.ai subscription page](https://z.ai/subscribe).

### Alibaba Cloud Model Studio Coding Plan

The Pro plan costs $50/month and supports qwen3.7-plus, qwen3.6-plus, kimi-k2.5, glm-5, MiniMax-M2.5, qwen3-coder-next, qwen3-coder-plus, glm-4.7, and other exact allowlisted model IDs.

| Plan | 5-hour quota | Weekly quota | Monthly quota |
| :--- | ---: | ---: | ---: |
| Pro | 6,000 requests | 45,000 requests | 90,000 requests |

Quota consumption is based on model calls. A single user query can consume 5-10 calls for simple tasks and 10-30 or more for complex tasks. The Lite plan is no longer available for new subscriptions, renewals, or upgrades.

Source: [Alibaba Coding Plan overview](https://www.alibabacloud.com/help/en/model-studio/coding-plan).

### MiniMax Token Plan

| Plan | Monthly price | Published usage |
| :--- | ---: | :--- |
| Plus | $20 | 3-4 agents |
| Max | $50 | 4-5 agents |
| Ultra | $120 | 6-7 agents |

MiniMax uses a monthly usage quota with rolling five-hour and weekly windows. The current page does not publish a universal request count; model, modality, and task usage consume the shared allowance. The calculator keeps these plans documented but does not rank them by request cost.

Source: [MiniMax Token Plan pricing](https://platform.minimax.io/docs/guides/pricing-token-plan).

### OpenRouter Free

Free model variants are limited to 50 requests/day when fewer than $10 in lifetime credits have been purchased, or 1,000 requests/day after at least $10 in lifetime credits. The free-model rate limit is 20 requests/minute. These limits apply only to model IDs ending in `:free`.

Source: [OpenRouter limits](https://openrouter.ai/docs/limits).

### Synthetic

Synthetic has three subscription tiers:

| Plan | Monthly price | Positioning |
| :--- | ---: | :--- |
| Go | $9 | Generous limits and reliable access |
| Standard | $30 | Larger limits for more demanding projects |
| Big | $90 | Biggest limits for the biggest projects |

Limits are weekly credits that regenerate continuously (2% of the weekly limit every ~3.4 hours; full regeneration in one week). There are no 5-hour or monthly request limits. The pricing page publishes a monthly token allowance per model per plan, which the calculator converts to a benchmark request estimate using the 60,000-input/1,000-output-token workload (61,000 tokens/request). This is not a provider-published request quota. Extra usage is billed at usage-based, subscription-discounted rates. Fast mode doubles credit consumption and speed; Infinite mode (DeepSeek V4.1 Flash only) never counts against the rate limit but runs much slower.

| Model | Go tokens/mo | Standard tokens/mo | Big tokens/mo |
| :--- | ---: | ---: | ---: |
| gpt-oss-120b | 2.20B | 7.32B | 21.95B |
| GLM-4.7-Flash | 2.20B | 7.32B | 21.95B |
| DeepSeek-V4.1-Flash | 811M | 2.70B | 8.11B |
| DeepSeek-V4.1-Flash-1017 (Beta) | 811M | 2.70B | 8.11B |
| GLM-5.3-Flash | 305M | 1.02B | 3.05B |
| Nemotron-3-Super-120B | 290M | 968M | 2.90B |
| Qwen3.8-27B | 117M | 391M | 1.17B |
| GLM-5.3 (Beta) | 74M | 248M | 744M |
| Kimi-K3 | 22M | 72M | 216M |

Sources: [Synthetic pricing](https://synthetic.new/pricing), [Synthetic rate limits](https://synthetic.new/rate-limits), [Synthetic model pricing](https://synthetic.new/pricing/models).

### Regolo.ai

Regolo plans are token-based subscriptions. Prices are in EUR and exclude VAT; the calculator uses approximate USD values for comparison.

| Plan | Price | Token limit/day | Monthly capacity |
| :--- | ---: | ---: | ---: |
| Core | EUR 39, about $43 | 20M | up to 600M |
| Boost | EUR 89, about $98 | 50M | up to 1.5B |
| Pro | EUR 169, about $186 | 100M | up to 3B |
| Scale | EUR 319, about $352 | 200M | up to 6B |

The calculator converts token allowances to a benchmark request estimate using 60,000 input plus 1,000 output tokens. This is not a provider-published request quota.

Source: [Regolo pricing](https://regolo.ai/pricing/).

### StepFun Token Plan

On July 24, 2026, StepFun replaced the request-based Coding Plan with a monthly credit allowance called Token Plan.

| Plan | Monthly price | Monthly credits |
| :--- | ---: | ---: |
| Flash Mini | $6.99 | 400M |
| Flash Plus | $9.99 | 1.6B |
| Flash Pro | $29 | 8B |
| Flash Max | $99 | 40B |

Credits are approximately $1 per 7M credits, are issued monthly, and do not roll over. Booster packs are available after the monthly allowance is exhausted. Any request count is model- and token-dependent.

Source: [StepFun Token Plan overview](https://platform.stepfun.ai/docs/en/step-plan/overview), [upgrade notice](https://platform.stepfun.ai/docs/en/step-plan/upgrade-notice).

### Baidu Comate

The current Baidu product is Comate rather than the old request-count table previously tracked here.

| Plan | Monthly price | Included agent credits |
| :--- | ---: | ---: |
| Personal Standard | Free | CNY 10 first-use gift |
| Personal Professional | CNY 100 | CNY 55/month |
| Personal Flagship | CNY 299 | CNY 199/month |

Agent credits are consumed by token count and model price. After included credits are exhausted, Auto-Free modes and separately purchased request packages are available. The calculator tracks the two fixed paid personal plans as benchmark credit allowances using an approximate 7.2 CNY/USD conversion.

Source: [Baidu Comate pricing](https://cloud.baidu.com/doc/COMATE/s/rlnvnio4a), last updated July 15, 2026.

### BytePlus Coding Plan

| Plan | Monthly price | 5-hour quota | Weekly quota | Monthly quota |
| :--- | ---: | ---: | ---: | ---: |
| Lite | $10 | 1,900 | 12,000 | 24,000 |
| Pro | $50 | 9,500 | 60,000 | 120,000 |

BytePlus defines a request as a model invocation. A single user prompt commonly consumes 5-15 model calls for simple Q&A or code generation and 15-30+ calls for refactors and complex tasks, so the number of end-user prompts is lower than the quota shown above.

Source: [BytePlus Coding Plan overview](https://docs.byteplus.com/en/docs/ModelArk/1925114), current snapshot updated August 17, 2026.

### routing.run

routing.run currently has one Basic plan at $10/month, including $10 in routing credit. Model usage is charged at live provider list prices, so there is no fixed request quota or universal cost per request.

Source: [routing.run pricing](https://routing.run/pricing).

### Charm Hyper

Charm Hyper offers inference for coding agents with a credit-based model. Hypercredits map directly to token costs at 1 Hypercredit = $0.05 of inference. Subscription Hypercredits refresh every week (Sunday 00:00 UTC) with a 5-hour rolling window, so part of the weekly allocation becomes available again over time. Every plan includes all available models and the Prism routing model.

Personal plans (billed per month):

| Plan | Price | Hypercredits/week | Inference/week | Credits per 5h | Concurrent |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Shred Diet | $10/mo | 180 | ≈ $9.00 | 100 | 2 |
| Shred Classic | $20/mo | 250 | ≈ $12.50 | 150 | 3 |
| Shred Energy | $50/mo | 400 | ≈ $20.00 | 250 | 4 |
| Shred Nitro | $100/mo | 690 | ≈ $34.50 | 400 | 8 |
| Shred Animal | $200/mo | 1,200 | ≈ $60.00 | 700 | 12 |

Team plans are the same tiers billed per user per month ($30 / $40 / $70 / $120 / $220) and are always Zero Data Retention (ZDR). Prepaid Hypercredit bundles start at $5, never expire, are always ZDR, and stack on top of a subscription; auto top-up is available.

There is no free tier. Pay As You Go is prepaid-only: no subscription and no free credit allocation — you spend Hypercredits you buy (from $5) and can enable auto top-up. Because it carries no fixed allowance or published request quota, it is not tracked as a subscription row. The paid plans are converted to benchmark request estimates using the weekly inference value (60,000-input/1,000-output-token workload, ≈$0.0402/request benchmark).

Because credit consumption varies by model and token count, these are estimates, not provider-published request quotas.

Sources: [Charm Hyper plans & billing](https://hyper.charm.land/docs/plans-billing.html), [Charm Hyper](https://hyper.charm.land).

### Standard Compute

| Plan | Monthly price | Published basis |
| :--- | ---: | :--- |
| Economy | $39 | Shared execution pool and monthly compute budget |
| Standard | $89 | Priority scheduling and higher-capacity pool |
| Max | $249 | Maximum priority and 24/7 fleet positioning |

Standard Compute uses smart routing and a private monthly compute budget. The public pages do not publish a numeric request quota, so the calculator does not invent one.

Sources: [Standard Compute](https://standardcompute.com/), [fair-use policy](https://standardcompute.com/fair-use).

### Featherless

Featherless subscriptions are based on concurrent units and allow unlimited monthly requests.

| Plan | Monthly price | Published basis |
| :--- | ---: | :--- |
| Premium | $25 | 4 concurrent units; chat plan |

Business, GPU, and per-request tiers are custom or $25+ and are excluded from the fixed-price comparison. Concurrent units depend on model size, so they are not request quotas.

Source: [Featherless plans](https://featherless.ai/docs/plans), [concurrency limits](https://featherless.ai/docs/concurrency-limits).

### DevPass

The local `docs/devpass.md` snapshot describes a $3 provider-rate usage multiplier:

| Plan | Monthly price | Stated provider-rate value |
| :--- | ---: | ---: |
| Lite | $29 | $87 |
| Pro | $79 | $237 |
| Max | $179 | $537 |

The official page states that usage is metered at each provider's published per-token rate. The values remain benchmark conversions rather than published request quotas.

Source: [DevPass pricing](https://devpass.llmgateway.io/pricing).

### Ollama Cloud

| Plan | Monthly price | Published basis |
| :--- | ---: | :--- |
| Pro | $20 | 50x Free cloud usage; 3 concurrent cloud models |

Ollama measures individual-plan usage by model and input, cached-input, and output tokens. It publishes five-hour and weekly windows but not a universal token or request count. Max is currently paused for new sign-ups and is excluded.

Source: [Ollama pricing](https://ollama.com/pricing).

### Neuralwatt Cloud

| Plan | Monthly price | Energy included |
| :--- | ---: | ---: |
| Basic | $20 | 2.35 kWh |
| Standard | $50 | 6.25 kWh |
| Pro | $100 | 13.33 kWh |

Neuralwatt measures actual energy per request and charges energy pricing at $10/kWh, with plan-specific overage rates. Energy varies by model and request size, so a request count would require choosing a specific model and traffic profile.

Source: [Neuralwatt Cloud pricing](https://portal.neuralwatt.com/pricing).

### Awan LLM

| Plan | Monthly price | Small/day | Medium/day | Large/day |
| :--- | ---: | ---: | ---: | ---: |
| Lite | Free | 200 | 10 | 10 |
| Core | $5 | 5,000 | 3,000 | 10 |
| Plus | $10 | 10,000 | 6,000 | 2,000 |
| Pro | $20 | 80,000 | 40,000 | 30,000 |
| Max | $80 | Unlimited | Unlimited | Unlimited |

All tiers advertise unlimited tokens. The finite request quotas are model-size dependent and are tracked as separate rows in the CSV. The previous $5/$10/$20/$40 tier prices and the single 200/5,000/10,000/80,000 quota sequence were incorrect.

Source: [Awan LLM pricing](https://awanllm.com/pricing), [Awan LLM models](https://awanllm.com/models).

## Removed From Ranking

BlackBox no longer advertises the former $10 individual subscription; its current pricing is enterprise committed token spend. Cerebras currently advertises Free Trial, Developer, and Enterprise inference access rather than the previously listed $50/$200 Code subscriptions, and the old plans were sold out. Charm Hyper no longer offers a free tier; Pay As You Go is prepaid-only, so the former Free (Pay As You Go) row was removed. Those plans are not included in the current calculator.
