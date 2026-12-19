# AI Pricing Comparison

Reviewed: **2026-12-14**

This page is generated from [data/](../data/README.md), which is the single
source of truth for every provider, model, plan and assumption in this repo.
The tables below come from `scripts/make_docs.py`; `make test` fails when they
are stale. Edit the JSON, not this file.

## API Model Pricing

API comparison prices come from the live OpenRouter catalogue, cached in
`openrouter_cache.json` (OpenRouter's API response stores prices per token; this
page and the CSV show the per-million-token equivalent). Those prices are not
copied here. The only hand-maintained API prices are the direct offers below,
which the calculator adds as API rows of their own.

<!-- BEGIN GENERATED: api-offers -->
| Model | Period | Cache miss input | Cache hit input | Output |
| :--- | :--- | ---: | ---: | ---: |
| DeepSeek V4.1 Flash 1214 | Off-peak | $0.22 | $0.007 | $0.66 |
| DeepSeek V4.1 Flash 1214 | Peak | $0.44 | $0.014 | $1.32 |
| DeepSeek V4 Pro | Off-peak | $0.66 | $0.022 | $1.98 |
| DeepSeek V4 Pro | Peak | $1.32 | $0.044 | $3.96 |

DeepSeek's API now serves deepseek-v4-flash as DeepSeek-V4.1-Flash-1214, billed at the Flash price; prices per the docs table 2026-12-15; peak hours 01:00-04:00 and 06:00-10:00 UTC Mon-Fri. Source: [DeepSeek](https://api-docs.deepseek.com/quick_start/pricing).
<!-- END GENERATED: api-offers -->

## Subscription Plans

One table per provider: what you buy, what the provider publishes, and how big
the model lineup is. "not published" means the provider does not list the
models a plan covers, so the reports keep the gap visible instead of guessing.

<!-- BEGIN GENERATED: subscription-plans -->
### Alibaba Cloud (retrieved 2026-12-15)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| Alibaba Cloud Studio Pro | $50 | 6,000/5h; 45,000/week; 90,000/month | 6 models | Each prompt deducts quota per model call (5-10 per simple task); quota replenishes daily at 00:00 UTC+8; limited-time offer. Lite is no longer available to new subscribers. |

Source: [Alibaba Cloud](https://www.alibabacloud.com/help/en/model-studio/coding-plan).

### Anthropic (retrieved 2026-12-15)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| Claude Free | $0 | not published | 2 models listed | No fixed message count; usage depends on model, task, and context. |
| Claude Pro | $20 | not published | 3 models | $17/month effective annual price is documented separately. |
| Claude Max 5x | $100 | not published | 3 models | 5x Pro usage every 5 hours and weekly; $100/month in API credits. |
| Claude Ultra | $200 | not published | 3 models | 20x Pro usage every week; no 5-hour limit for verified accounts; $200/month in API credits. |

Source: [Anthropic](https://claude.com/pricing).

### Awan LLM (retrieved 2026-12-13)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| Awan LLM Lite | $0 | 200 small, 10 medium, 10 large/day | 2 models | Free tier; small-model quota. |
| Awan LLM Core | $5 | 5,000 small, 3,000 medium, 10 large/day | 2 models | Small-model quota; 20 requests/minute. |
| Awan LLM Plus | $10 | 10,000 small, 6,000 medium, 2,000 large/day | 2 models | Small-model quota; 50 requests/minute. |
| Awan LLM Pro | $20 | 80,000 small, 40,000 medium, 30,000 large/day | 2 models | Small-model quota; 100 requests/minute. |
| Awan LLM Max | $80 | not published | 2 models | Unlimited requests/day for all model sizes; no finite CPR denominator. |

Source: [Awan LLM](https://awanllm.com/pricing).

### Baidu Comate (retrieved 2026-12-15)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| Baidu Comate Personal Professional | $9.72 | 25K monthly credits | not published | CNY 70/month (listed; resellers note 59 promo) with 25,000 credits/month; credits burn per token at per-model rates; Auto-Free fallback at 150k tokens/h. |
| Baidu Comate Personal Flagship | $38.89 | 100K monthly credits | not published | CNY 280/month (listed; resellers note 199 promo) with 100,000 credits/month; credits burn per token at per-model rates; Auto-Free fallback at 500k tokens/h. |

Source: [Baidu Comate](https://cloud.baidu.com/doc/COMATE/s/rlnvnio4a).

### BytePlus (retrieved 2026-12-15)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| BytePlus Lite | $10 | 1,900/5h; 12,000/week; 24,000/month | 6 models | Current Coding Plan quota; verified 2026-12-15: quotas unchanged (1,900/5h, 12,000/week, 24,000/month); quota is model invocations, shared across models. |
| BytePlus Pro | $50 | 9,500/5h; 60,000/week; 120,000/month | 6 models | Current Coding Plan quota; verified 2026-12-15: quotas unchanged (1,900/5h, 12,000/week, 24,000/month); quota is model invocations, shared across models. |

Source: [BytePlus](https://docs.byteplus.com/en/docs/ModelArk/1925114).

### Charm Hyper (retrieved 2026-12-13)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| Charm Hyper Shred Diet | $10 | 100/5h; 180/week credits; 2 concurrent requests | 11 models | $10/month; 180 Hypercredits/week (≈$9.00 inference/week); 100 credits per 5-hour window; 2 concurrent requests. Credits refresh weekly (Sunday 00:00 UTC) with a 5-hour rolling window; 1 Hypercredit = $0.05 of inference. Team plans (per-user, ZDR) and Pay As You Go prepaid bundles (from $5) also available. |
| Charm Hyper Shred Classic | $20 | 150/5h; 250/week credits; 3 concurrent requests | 11 models | $20/month; 250 Hypercredits/week (≈$12.50 inference/week); 150 credits per 5-hour window; 3 concurrent requests. Credits refresh weekly (Sunday 00:00 UTC) with a 5-hour rolling window; 1 Hypercredit = $0.05 of inference. Team plans (per-user, ZDR) and Pay As You Go prepaid bundles (from $5) also available. |
| Charm Hyper Shred Energy | $50 | 250/5h; 400/week credits; 4 concurrent requests | 11 models | $50/month; 400 Hypercredits/week (≈$20.00 inference/week); 250 credits per 5-hour window; 4 concurrent requests. Credits refresh weekly (Sunday 00:00 UTC) with a 5-hour rolling window; 1 Hypercredit = $0.05 of inference. Team plans (per-user, ZDR) and Pay As You Go prepaid bundles (from $5) also available. |
| Charm Hyper Shred Nitro | $100 | 400/5h; 690/week credits; 8 concurrent requests | 11 models | $100/month; 690 Hypercredits/week (≈$34.50 inference/week); 400 credits per 5-hour window; 8 concurrent requests. Credits refresh weekly (Sunday 00:00 UTC) with a 5-hour rolling window; 1 Hypercredit = $0.05 of inference. Team plans (per-user, ZDR) and Pay As You Go prepaid bundles (from $5) also available. |
| Charm Hyper Shred Animal | $200 | 700/5h; 1,200/week credits; 12 concurrent requests | 11 models | $200/month; 1,200 Hypercredits/week (≈$60.00 inference/week); 700 credits per 5-hour window; 12 concurrent requests. Credits refresh weekly (Sunday 00:00 UTC) with a 5-hour rolling window; 1 Hypercredit = $0.05 of inference. Team plans (per-user, ZDR) and Pay As You Go prepaid bundles (from $5) also available. |

Source: [Charm Hyper](https://hyper.charm.land/docs/plans-billing.md).

### DevPass (retrieved 2026-12-13)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| DevPass Lite | $29 | $58 of usage value | not published | 2x provider-rate usage; 10% weekly frontier fair-use allowance. |
| DevPass Pro | $79 | $158 of usage value | not published | 2x provider-rate usage; 12% weekly frontier fair-use allowance. |
| DevPass Max | $179 | $358 of usage value | not published | 2x provider-rate usage; 15% weekly frontier fair-use allowance. |

Source: [DevPass](https://devpass.llmgateway.io/pricing).

### Featherless (retrieved 2026-12-15)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| Featherless Chat | $25 | 4 concurrent requests | not published | Unlimited monthly requests; four concurrent units, context up to 32K, model-dependent concurrency. |

Source: [Featherless](https://featherless.ai/docs/plans).

### GitHub Copilot (retrieved 2026-12-15)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| GitHub Copilot Free | $0 | not published | not published | Limited chat and agent usage (no published request count); 2,000 inline suggestions per month. |
| GitHub Copilot Pro | $10 | $15 of usage value | 1 model | $15 monthly AI credits; request count varies by model and task; plus a variable flex allotment ($5/month). |
| GitHub Copilot Pro+ | $39 | $70 of usage value | 1 model listed | $70 monthly AI credits; request count varies by model and task; plus a variable flex allotment ($31/month). |
| GitHub Copilot Max | $100 | $200 of usage value | 1 model | $200 monthly AI credits; request count varies by model and task; plus a variable flex allotment ($100/month). |

Source: [GitHub Copilot](https://github.com/features/copilot/plans).

### Kimi (retrieved 2026-12-15)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| Kimi Moderato | $19 | 300/5h; 60 monthly credits | 2 models | Approximate lower-tier Kimi Code estimate; 60 shared monthly agent credits; Code docs publish roughly 300-1,200 requests per 5h. |
| Kimi Allegretto | $39 | 500/5h; 150 monthly credits | 1 model | Approximate Kimi Code estimate; 150 shared monthly agent credits; quota is shared with Kimi membership. |
| Kimi Allegro | $99 | 800/5h; 360 monthly credits | 2 models | Approximate Kimi Code estimate; 360 shared monthly agent credits; quota is shared with Kimi membership. |
| Kimi Vivace | $199 | 1,200/5h; 720 monthly credits | 2 models | Approximate upper-tier Kimi Code estimate; 720 shared monthly agent credits; quota is shared with Kimi membership. |

Source: [Kimi](https://www.kimi.ai/help/membership/membership-pricing).

### MiniMax (retrieved 2026-12-15)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| MiniMax Go | $22 | not published | 3 models | 1x Go usage; no 5-hour limit on M4, DeepSeek V4.1 Flash and M3.1 Flash; usage relative, no fixed prompt count. |
| MiniMax Explore | $55 | not published | 3 models | 3x Go usage; no 5-hour limit on M4, DeepSeek V4.1 Flash and M3.1 Flash; usage relative, no fixed prompt count. |
| MiniMax Build | $132 | not published | 3 models | 7.5x Go usage; usage relative, no fixed prompt count. |
| MiniMax Scale | $200 | not published | 3 models | 11.5x Go usage; all models subject only to the weekly limit; usage relative, no fixed prompt count. |

Source: [MiniMax](https://platform.minimax.io/docs/guides/pricing-token-plan).

### Neuralwatt (retrieved 2026-12-15)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| Neuralwatt Basic | $20 | 2.35 kWh/month | not published | $20/month buys 2.35 kWh at $8.50/kWh; covers about $23.53 of listed token prices; energy allowance, monthly; every request is held to its listed token price. |
| Neuralwatt Standard | $50 | 6.25 kWh/month | not published | $50/month buys 6.25 kWh at $8.00/kWh; covers about $62.50 of listed token prices; energy allowance, monthly; every request is held to its listed token price. |
| Neuralwatt Pro | $100 | 13.33 kWh/month | not published | $100/month buys 13.33 kWh at $7.50/kWh; covers about $133.33 of listed token prices; energy allowance, monthly; every request is held to its listed token price. |
| Neuralwatt Max | $200 | 28.57 kWh/month | not published | $200/month buys 28.57 kWh at $7.00/kWh; covers about $285.71 of listed token prices; energy allowance, monthly; every request is held to its listed token price. |

Source: [Neuralwatt](https://portal.neuralwatt.com/pricing).

### Ollama (retrieved 2026-12-13)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| Ollama Cloud Pro | $20 | not published | 17 models listed | Usage is model- and token-dependent; session and weekly limits are not published numerically. |

Source: [Ollama](https://ollama.com/pricing).

### OpenAI (retrieved 2026-12-15)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| ChatGPT Go | $8 | not published | 1 model | GPT-6 Luna at Standard speed in the desktop app, subject to rollout. |
| ChatGPT Plus | $20 | 5-350/5h | 8 models | Published range: 15-150 local messages per 5h. |
| ChatGPT Pro $100 | $100 | not published | 8 models | No fixed request count published; 5x Pro usage. |
| ChatGPT Pro $200 | $200 | not published | 8 models | No fixed request count published; 20x Pro usage. |

Source: [OpenAI](https://developers.openai.com/codex/pricing).

### OpenCode (retrieved 2026-12-14)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| OpenCode Go | $10 | 98-60,700/5h; 245-151,750/week; 490-303,500/month | 27 models | Console estimate of model requests per 5 hours; billed at the plan's own per-token rates. Also included with unlimited usage: Beam Contributor, Iceman Contributor Free, Muse Ember 1.1 Free, SubQ Savant 1.4 Free. |

Source: [OpenCode](https://opencode.ai/console/go).

### OpenRouter (retrieved 2026-12-15)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| OpenRouter Free | $0 | 50/day | 2 models listed | Free model variants; under $10 lifetime credits. |
| OpenRouter Free ($10+ credits) | $0 | 1,000/day | 2 models listed | Free model variants; requires at least $10 lifetime credits. |

Source: [OpenRouter](https://openrouter.ai/docs/limits).

### Regolo (retrieved 2026-12-13)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| Regolo Core | $43 | 20M/day | 12 models | EUR 39/month; 20M tokens/day and up to 600M tokens/month, before VAT. |
| Regolo Boost | $98 | 50M/day | 12 models | EUR 89/month; 50M tokens/day and up to 1.5B tokens/month, before VAT. |
| Regolo Pro | $186 | 100M/day | 12 models | EUR 169/month; 100M tokens/day and up to 3B tokens/month, before VAT. |
| Regolo Scale | $352 | 200M/day | 12 models | EUR 319/month; 200M tokens/day and up to 6B tokens/month, before VAT. |

Source: [Regolo](https://regolo.ai/pricing/).

### Standard Compute (retrieved 2026-12-13)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| Standard Compute Economy | $39 | not published | not published | Flat-rate smart routing with a private monthly compute budget; no public numeric request quota. |
| Standard Compute Standard | $89 | not published | not published | Flat-rate smart routing with a private monthly compute budget; no public numeric request quota. |
| Standard Compute Max | $249 | not published | not published | Flat-rate smart routing with a private monthly compute budget; no public numeric request quota. |

Source: [Standard Compute](https://standardcompute.com/).

### StepFun (retrieved 2026-12-15)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| StepFun Flash Mini | $6.99 | 400M monthly credits | 3 models | 400M monthly credits; no longer available for new purchases (grandfathered subscribers keep the tier). |
| StepFun Flash Plus | $9.99 | 1.6B monthly credits | 3 models | 1.6B monthly credits; old request-based Coding Plan replaced by Token Plan. |
| StepFun Flash Pro | $29 | 8B monthly credits | 3 models | 8B monthly credits; old request-based Coding Plan replaced by Token Plan. |
| StepFun Flash Max | $59 | 20B monthly credits | 3 models | 20B monthly credits; tier repriced from $99/40B (verified 2026-12-15). |

Source: [StepFun](https://platform.stepfun.ai/docs/en/step-plan/overview).

### Synthetic (retrieved 2026-12-15)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| Synthetic Go | $9 | 21.6M-2.2B/month | 9 models | Generous limits and reliable access. $9/month; weekly credit limit regenerates (2% every ~3.4 h, full reset in 1 week); no 5-hour or monthly limits. Token allowance is per model and is the published monthly equivalent; discounted subscription rates apply. Fast and Infinite modes need the Big plan or higher. |
| Synthetic Standard | $30 | 71.9M-7.32B/month | 9 models | Larger limits for more demanding projects. $30/month; weekly credit limit regenerates (2% every ~3.4 h, full reset in 1 week); no 5-hour or monthly limits. Token allowance is per model and is the published monthly equivalent; discounted subscription rates apply. Fast and Infinite modes need the Big plan or higher. |
| Synthetic Big | $90 | 216M-22B/month | 9 models | Biggest limits for the biggest projects. $90/month; weekly credit limit regenerates (2% every ~3.4 h, full reset in 1 week); no 5-hour or monthly limits. Token allowance is per model and is the published monthly equivalent; discounted subscription rates apply. Fast mode (2x credits and speed) and Infinite mode (uncounted, slower, DeepSeek V4.1 Flash only) are included with Big and Bigger ($300/month, untracked). |

Source: [Synthetic](https://synthetic.new/pricing).

### Z.ai (retrieved 2026-12-15)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| Z.ai Lite | $18 | 2,000/5h credits; 10,000/week credits | 3 models | 2,000/10,000 credits; request estimate uses GLM-5.3 and peak multipliers. |
| Z.ai Pro | $72 | 12,000/5h credits; 60,000/week credits | 3 models | 12,000/60,000 credits; request estimate uses GLM-5.3 and peak multipliers. |
| Z.ai Max | $160 | 28,000/5h credits; 140,000/week credits | 3 models | 28,000/140,000 credits; request estimate uses GLM-5.3 and peak multipliers. |

Source: [Z.ai](https://docs.z.ai/devpack/overview).

### routing.run (retrieved 2026-12-15)

| Plan | Monthly cost | Published basis | Model lineup | Notes |
| :--- | ---: | :--- | :--- | :--- |
| routing.run Basic | $0 | not published | 22 models listed | Prepaid credits, pay-as-you-go from $5 minimum top-up; every model priced under list (30-80% below on the 2026-12-15 page); credits do not expire. |

Source: [routing.run](https://routing.run/pricing).
<!-- END GENERATED: subscription-plans -->

## Caveats That Are Not Data

These apply to the tables above but are not stored in `data/`, because no
calculation uses them:

* OpenAI charges a higher rate for Fast and Ultrafast modes, and data-residency
  processing can add a 10% uplift for eligible models.
* Anthropic discounts batch processing by 50%, charges 2x standard rates for
  Opus fast mode, and applies a 1.1x multiplier for US-only inference where
  enabled.
* Currency conversions are approximate and exclude tax.

## Removed From Ranking

BlackBox no longer advertises the former $10 individual subscription; its
current pricing is enterprise committed token spend. Cerebras currently
advertises Free Trial, Developer, and Enterprise inference access rather than
the previously listed $50/$200 Code subscriptions, and the old plans were sold
out. Charm Hyper no longer offers a free tier; Pay As You Go is prepaid-only,
so the former Free (Pay As You Go) row was removed. Those plans are not
included in the current calculator.
