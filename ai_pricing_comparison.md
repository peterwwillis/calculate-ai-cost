# AI Pricing Comparison

--

## OpenAI Model Pricing
**Prices are per 1M tokens**

### Flagship Models (GPT-5 Family)
| Model | Short Input | Short Cached | Short Output | Long Input | Long Cached | Long Output |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **gpt-5.5** | \$5.00 | \$0.50 | \$30.00 | \$10.00 | \$1.00 | \$45.00 |
| **gpt-5.5-pro** | \$30.00 | - | \$180.00 | \$60.00 | - | \$270.00 |
| **gpt-5.4** | \$2.50 | \$0.25 | \$15.00 | \$5.00 | \$0.50 | \$22.50 |
| **gpt-5.4-mini** | \$0.75 | \$0.075 | \$4.50 | \$5.00 | \$0.50 | \$22.50 |
| **gpt-5.4-nano** | \$0.20 | \$0.02 | \$1.25 | - | - | - |

* GPT-5.5 is the default flagship since April 23, 2026, replacing GPT-5.4 at 2x the per-token pricing.
* Regional processing (data residency) endpoints incur a **10% uplift** for all gpt-5.4/gpt-5.5 models.

### Other Models (Selection)
| Model | Input | Cached Input | Output |
| :--- | :--- | :--- | :--- |
| **gpt-5.2** | \$1.75 | \$0.175 | \$14.00 |
| **gpt-5.1 / gpt-5** | \$1.25 | \$0.125 | \$10.00 |
| **o1-pro** | \$150.00 | - | \$600.00 |
| **o1** | \$15.00 | \$7.50 | \$60.00 |
| **o3-mini / o1-mini**| \$1.10 | \$0.55 | \$4.40 |

---

## Anthropic Model Pricing
**Prices per Million Tokens (MTok)** 

| Model | Base Input | 5m Cache Write | 1h Cache Write | Cache Hits | Output |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Claude Fable 5** | \$10 | \$12.50 | \$20 | \$1.00 | \$50 |
| **Claude Opus 4.8 / 4.7 / 4.6 / 4.5** | \$5 | \$6.25 | \$10 | \$0.50 | \$25 |
| **Claude Opus 4.1 / 4** | \$15 | \$18.75 | \$30 | \$1.50 | \$75 |
| **Claude Sonnet 4.6 / 4.5 / 4** | \$3 | \$3.75 | \$6 | \$0.30 | \$15 |
| **Claude Haiku 4.5** | \$1 | \$1.25 | \$2 | \$0.10 | \$5 |

* Fable 5 is currently unavailable. [Learn more](https://www.anthropic.com/news/fable-mythos-access)
* Opus 4.8 is current as of June 2026.

### Key Anthropic Pricing Modifiers
* **Batch Processing**: 50% discount on both input and output tokens.
* **Fast Mode (Opus 4.8)**: 2x standard rates (\$10/MTok input, \$50/MTok output).
* **Data Residency**: 1.1x multiplier for US-only inference on Opus 4.6 and newer.
* **Prompt Caching**: Hits cost 10% of the standard input price.
* **Claude Managed Agents**: Standard token rates plus **\$0.08 per session-hour**.

---

## DeepSeek Direct API Pricing
**Prices per 1M tokens** — Direct API (not OpenRouter markup). Significant savings over OpenRouter due to 90% cache hit discount (vs OpenRouter's default 50% cache assumption).

| Model | Input (Cache Miss) | Input (Cache Hit) | Output |
| :--- | :--- | :--- | :--- |
| **deepseek-v4-flash** | \$0.14 | \$0.0028 | \$0.28 |
| **deepseek-v4-pro** | \$0.435 | \$0.003625 | \$0.87 |

* Context caching is available for all DeepSeek models.
* Input cache hit price is 1/120 of cache-miss for flash, 1/120 for pro.
* The v4-pro 75% discount on cache hits became permanent as of 2026/05/31.

(sources: [1](https://api-docs.deepseek.com/quick_start/pricing))

---

## Z.ai Model Pricing
**Prices per 1M tokens**

### Text Models
| Model | Input | Cached Input | Output |
| :--- | :--- | :--- | :--- |
| **GLM-5.2** | $1.40 | $0.26 | $4.40 |
| **GLM-5.1** | $1.40 | $0.26 | $4.40 |
| **GLM-5** | $1.00 | $0.20 | $3.20 |
| **GLM-5-Turbo** | $1.20 | $0.24 | $4.00 |
| **GLM-4.7** | $0.60 | $0.11 | $2.20 |
| **GLM-4.7-FlashX** | $0.07 | $0.01 | $0.40 |
| **GLM-4.5-X** | $2.20 | $0.45 | $8.90 |
| **GLM-4.5-Air** | $0.20 | $0.03 | $1.10 |

### Vision Models
| Model | Input | Cached Input | Output |
| :--- | :--- | :--- | :--- |
| **GLM-5V-Turbo** | $1.20 | $0.24 | $4.00 |
| **GLM-4.6V** | $0.30 | $0.05 | $0.90 |
| **GLM-OCR** | $0.03 | - | $0.03 |

### Built-in Tools
| Tool | Cost |
| :--- | :--- |
| **Web Search** | $0.01/use |

### Image & Video
| Model | Price |
| :--- | :--- |
| **GLM-Image** | $0.015/image |
| **CogView-4** | $0.01/image |
| **CogVideoX-3** | $0.20/video |
| **Vidu Q1** | $0.40/video |

---

## Subscription Plans

### OpenAI Plans

* **Free**: $0/month. GPT-5.3, 10 messages/5h, then falls back to GPT-5.2 Mini. Ads in US.
* **Go**: $8/month. GPT-5.3 (160 msgs/3h), GPT-5.2 Instant (unlimited). No GPT-5.5 or Codex agent.
* **Plus**: $20/month.
  * Includes Codex local messages per 5h (lower bounds):
    * **GPT-5.5**: 15-80
    * **GPT-5.4**: 20-100
    * **GPT-5.4-mini**: 60-350
* **Pro $100 (5x)**: $100/month. GPT-5.5: 75-400, GPT-5.4: 100-500, GPT-5.4-mini: 300-1,750 per 5h.
  * Launched April 9, 2026. Access to GPT-5.5 Pro and o1 Pro mode.
  * 10x Codex boost (vs Plus) through May 31, 2026 (launch promotion).
* **Pro $200 (20x)**: $200/month. GPT-5.5: 300-1,600, GPT-5.4: 400-2,000, GPT-5.4-mini: 1,200-7,000 per 5h.
  * Unlimited Deep Research and Sora. 1M token context window.

(sources: [1](https://developers.openai.com/codex/pricing) [2](https://help.openai.com/en/articles/11909943) [3](https://openai.com/index/introducing-gpt-5-5/))

### Codex Limits: Two Different Pricing Pages

OpenAI maintains **two separate** Codex pricing pages with different model lists:

| Source | URL | Models in limits table |
|--------|-----|----------------------|
| Developer docs | `developers.openai.com/codex/pricing` | GPT-5.5, GPT-5.4, GPT-5.4-mini |
| Consumer pricing | `chatgpt.com/codex/pricing/` | GPT-5.4, GPT-5.4-mini, **GPT-5.3-Codex** |

Key differences:
- The **developer docs** list GPT-5.5 (15–80 local msgs/5h on Plus) but omit GPT-5.3-Codex
- The **consumer page** lists GPT-5.3-Codex (30–150 local msgs/5h on Plus, plus cloud tasks and code reviews) but omits GPT-5.5 from the limits table
- GPT-5.3-Codex-Spark exists as a Pro-only research preview on both pages (no published limits)
- The GPT-5.4 and GPT-5.4-mini ranges are identical across both pages

**This project uses the developer docs** (`developers.openai.com/codex/pricing`) as the primary source because:
1. It is the canonical developer reference (not a marketing page)
2. It includes the current flagship model (GPT-5.5)
3. The consumer page is marketing-oriented and may be less precisely maintained

When updating in the future, **check both pages** and reconcile differences. If the consumer page adds GPT-5.5 to its limits table or the developer docs add GPT-5.3-Codex, update accordingly.

### Claude.ai Plans
* **Free**: \$0/month. ~8 requests/5h (Pro is 5x Free). Basic model access (Haiku 4.5, Sonnet 4.6).
* **Pro**: \$17/month (annual billing, \$200 up front) or \$20/month (monthly).
    * 40 requests/5h. 5x usage vs free tier. Includes Claude Code, Claude Cowork, Claude Design.
* **Max 5x**: \$100/month (monthly only).
    * 200 requests/5h (5x Pro). Priority access to new features.
* **Max 20x**: \$200/month (monthly only).
    * 800 requests/5h (20x Pro). Priority access to new features.
* **Team Standard**: \$20/seat/month (annual) or \$25 (monthly). More usage than Pro.
* **Team Premium**: \$100/seat/month (annual) or \$125 (monthly). 5x more usage than Standard.
* **Enterprise**: \$20/seat + usage at API rates.

*Note: Effective June 15, 2026, Anthropic decouples Agent SDK and claude -p from paid subscriptions. Pro gets a \$20 API credit, Max 5x \$100, Max 20x \$200. Limits doubled May 6, 2026.*

(sources: [1](https://claude.com/pricing) [2](https://support.claude.com/en/articles/8325606-what-is-the-pro-plan) [3](https://support.claude.com/en/articles/11049741-what-is-the-max-plan))

### BlackBox AI
* **Pro**: $10/month. $20 in credits to any model. Agent requests are unlimited/free.
* **Pro Plus**: $20/month. $40 in credits + more features.
* **Pro Max**: $40/month. $80 in credits + all features.

All tiers include unlimited agent requests (no per-5h cap). Credits are used for non-agent chat and features.


### GitHub Copilot
Starting June 1, 2026, Copilot moved to **usage-based billing** (GitHub AI Credits). 1 AI credit = $0.01 USD. Code completions and next-edit suggestions remain unlimited and free.

* **Free**: $0. Includes 50 agent/chat requests and 2,000 completions per month.
* **Pro**: \$10/user/month. Includes \$15 in monthly AI Credits (\$10 base + \$5 flex).
  * At ~\$0.05025/req with GPT-5.4 (60K input, 1K output, 85% cache hit): ~299 requests.
* **Pro+**: \$39/user/month. Includes \$70 in monthly AI Credits (\$39 base + \$31 flex).
  * ~1,393 requests with GPT-5.4 at project token assumptions.
* **Max**: \$100/user/month. Includes \$200 in monthly AI Credits (\$100 base + \$100 flex).
  * ~3,980 requests with GPT-5.4. Priority access to new models.

All paid plans include access to: Claude Opus 4.8, Sonnet 4.6, Haiku 4.5, Fable 5, GPT-5.5, GPT-5.4, GPT-5.4-mini, Gemini 3.5 Flash, Gemini 3.1 Pro, Raptor mini, and more.

Actual request capacity depends on model choice and token consumption. Additional AI Credits can be purchased at \$0.01/credit.

(sources: [1](https://github.com/features/copilot/plans) [2](https://docs.github.com/en/copilot/reference/copilot-billing/models-and-pricing) [3](https://github.blog/news-insights/company-news/github-copilot-is-moving-to-usage-based-billing/))

### OpenCode
* **Go**: $10/month ($5 first month)
* **Zen**: Pay-as-you-go with zero markups.
    * Requires $20 initial balance.

### Kimi Membership
All paid plans include Kimi K2.7 Code model access. System is now credit-based with multipliers. Free tier (Adagio) has **no Kimi Code access**. Per-5h limits are approximate based on credit multipliers.

* **Adagio**: $0/month. No Kimi Code access (chat only).
* **Moderato**: $19/month. 300 requests/5h (est.). 1x credits, ~2,048 req/week.
* **Allegretto**: $39/month. 500 requests/5h (est.). 5x credits, Agent Swarm (50 uses), Kimi Claw.
* **Allegro**: $99/month. 800 requests/5h (est.). 15x credits, 4 concurrent tasks, Agent Swarm (120 uses).
* **Vivace**: $199/month. 1,200 requests/5h (est.). 30x credits, 4 concurrent tasks, Agent Swarm (240 uses, 8 subagents).

Annual billing available (Adagio n/a, Moderato $15/mo, Allegretto $31/mo, Allegro $79/mo, Vivace $159/mo).

(sources: [1](https://www.kimi.com/code) [2](https://www.kimi.com/membership/pricing) [3](https://www.nxcode.io/resources/news/kimi-code-2026-plans-pricing-developer-guide))


### Z.ai GLM Coding Plan
Models: GLM-5.2 (flagship, June 2026), GLM-5.1, GLM-5-Turbo, GLM-4.7, GLM-4.5-Air. Works with Claude Code, Cline, OpenCode, Roo Code, Kilo Code, Goose, OpenClaw, Crush, and more. All plans include Vision Understanding, Web Search, Web Reader, and Zread MCP.

* **Lite**: $18/month. ~80 prompts/5h, ~400 prompts/week. MCP: 100 web searches + web readers/month.
* **Pro**: $72/month. ~400 prompts/5h, ~2,000 prompts/week. MCP: 1,000 web searches + web readers/month.
* **Max**: $160/month. ~1,600 prompts/5h, ~8,000 prompts/week. MCP: 4,000 web searches + web readers/month.

*Note: GLM-5.2 and GLM-5-Turbo have usage multipliers — see [Z.ai Quota Multipliers](#zai-quota-multipliers) below. Limits above are raw prompt counts at 1x rate.*

### Z.ai Quota Multipliers

GLM-5.2 and GLM-5-Turbo usage is deducted at a multiplier relative to prompt count:

| Period | Hours (UTC+8) | Multiplier | Effective for US devs |
|--------|--------------|------------|----------------------|
| Peak | 14:00–18:00 | **3x** | Ends at ~2am EDT / ~6am UTC — minimal overlap |
| Off-peak (promo) | 18:00–14:00 | **1x** | Covers the entire US working day |
| Off-peak (after Sep 2026) | 18:00–14:00 | **2x** | Will halve effective limits for US users |

**The script's limits (80/400/1600 per 5h) assume the current 1x off-peak rate**, which applies to all non-peak hours through September 2026. US developers are almost entirely off-peak. After September, the off-peak multiplier rises to 2x, effectively halving capacity with GLM-5.2/GLM-5-Turbo. GLM-4.7 is always 1x.

For UTC+8 timezone developers, peak hours (14:00–18:00) overlap with the afternoon working window, reducing effective capacity to 1/3 during those 4 hours.

### Z.ai Pricing Verification (do not repeat past mistakes)

Z.ai has undergone multiple price changes. Third-party review sites (e.g. codingplan.run) and search results often report outdated promo/legacy pricing. **Always verify against the official source.**

**Price history (Lite / Pro / Max):**
- **Launch (~Jan 2025)**: $18 / $72 / $160
- **Promo (~Feb 2026)**: $3 / $15 / $49 (deep discount, limited time)
- **Price reset (~Apr 2026)**: Raised from promo back toward original levels
- **Current (June 2026)**: $18 / $72 / $160 — standard pricing

**Pitfalls when researching Z.ai prices:**
1. `codingplan.run` shows Lite $10 / Pro $30 / Max $80 with ~120/360/1100 prompts per 5h — these numbers are **wrong** (outdated and inconsistent with official docs)
2. Search results for "$3 GLM coding plan" reference the expired promo, not current pricing
3. Reddit threads about price increases may refer to intermediate pricing, not the latest

**Correct verification procedure:**
- Primary source: `https://docs.z.ai/devpack/transition` (Legacy Plan Migration Notice — contains current standard prices in the migration table)
- Secondary source: `https://docs.z.ai/devpack/overview` (limits: 80/400/1600 per 5h, 400/2000/8000 per week; quota multipliers for GLM-5.2/GLM-5-Turbo)
- Subscribe page: `https://z.ai/subscribe` (actual checkout prices)
- There is no publicly accessible `/pricing` page — use developer docs pages above
- Annual billing offers ~20% discount; quarterly ~10%
- When checking limits, also verify the current quota multiplier status (1x off-peak promo through Sep 2026; check for extensions or changes)

### Alibaba Cloud Model Studio Coding Plan
Models: qwen3.6-plus (vision), kimi-k2.7 (vision), glm-5.2, MiniMax-M3, qwen3-max, qwen3-coder-next, qwen3-coder-plus, glm-4.7. Works with Claude Code, Codex, OpenCode, OpenClaw, Cline, Cursor, Qwen Code, Kilo Code, and more. Lite plan discontinued for new subscribers since March 20, 2026 (existing users keep access).

* **Pro**: $50/month. 6,000 requests/5h (sliding window), 45,000 requests/week, 90,000 requests/month.

### MiniMax Token Plan
Powered by MiniMax M3 (flagship) with M2.7 and M2.5 also available. Limits now expressed as "agent usage" descriptors; specific request counts are estimates.

* **Plus**: $20/month: 3-4 agents (~4,500 requests/5h)
* **Max**: $50/month: 4-5 agents (~15,000 requests/5h)
* **Ultra**: $120/month: 6-7 agents (~21,000 requests/5h)

Credit packages available for overflow (\$5 for 5k, \$25 for 25k, \$100 for 100k). All tiers cover all models on the API platform. The Starter tier ($10) was removed. Annual Highspeed tiers also available.

(sources: [1](https://platform.minimax.io/docs/guides/pricing-token-plan))

### OpenRouter Free
* **Free**: $0
* **Daily Request Limit**:
    * Base: 50 requests/day (if < $10 in total credits purchased)
    * Increased: 1,000 requests/day (if ≥ $10 in total credits purchased)
* **Rate Limit**: 20 RPM
* Applies to `:free` model variants only.

---

### Synthetic
* **Pack**: $30/month ($1/day). 500 requests/5h. 1 concurrent request per model (buy more packs to increase).
* All-inclusive pricing — no per-token billing.
* Standard models: MiniMax-M3, Kimi-K2.6, NVIDIA-Nemotron-3-Super-120B, GPT-OSS-120B, Qwen3.5-397B-A17B, Qwen3.6-27B, GLM-4.7, GLM-4.7-Flash, GLM-5.1, GLM-5.2.
* LoRA models and embedding models (nomic-embed-text-v1.5) also included.
* Embedding requests don't count against rate limit.
* Usage-based (per-token) pricing also available for enterprise.
* Works with any agent framework.

(sources: [1](https://synthetic.new/pricing))

### Regolo.ai
European inference provider. Token-based subscription converted to daily requests at 61K tokens/request (project default). Models: Qwen3.5-122B, Mistral Small 4 119B, Gemma-4-31B, GPT-OSS-120B, Apertus-70B-2509.

* **Core**: €39/month (~$43). 20M tokens/day (~328 requests/day). Access to Core Chat Models. Email support.
* **Boost**: €89/month (~$98). 50M tokens/day (~819 requests/day). Priority throughput and support.

70% discount on first 3 months for Core. All plans include Zero Data Retention. 30-day free trial available. Pay-as-you-go also available. Prices exclude VAT (Italy).

(sources: [Regolo Pricing](https://regolo.ai/pricing/))

### StepFun Coding Plan
Models: Step 3.7 Flash (flagship), Step 3.5 Flash, Step 2, Step 1. Works with Claude Code, Codex, OpenCode.

Referral program: 5 requesters per plan. Limits in "prompts per 5h" (≈15 requests each).

* **Flash Mini**: $7/month. 100 prompts/5h (~1,500 requests/5h).
* **Plus**: $10/month. 400 prompts/5h (~6,000 requests/5h).
* **Pro**: $29/month. 1,500 prompts/5h (~22,500 requests/5h).
* **Max**: $99/month. 5,000 prompts/5h (~75,000 requests/5h).

Yearly billing: Flash Mini $5.99/mo, Plus $8.99/mo, Pro $25.99/mo, Max $92.99/mo.

(sources: [StepFun Platform](https://platform.stepfun.ai) [StepFun Plan Overview](https://platform.stepfun.ai/docs/en/step-plan/overview))

### Baidu Cloud Coding Plan
Models: ERNIE 5.0 (flagship), ERNIE-Turbo-S, ERNIE-Turbo-X, ERNIE 4.8, ERNIE 4.7. Works with Claude Code, Codex, Cline, OpenCode.

* **Lite**: ¥40/month (~$5.50). 18,000 requests/month, 500 RPM. All ERNIE models.
* **Pro**: ¥200/month (~$27.50). 90,000 requests/month, 500 RPM. Priority access.

(sources: [Baidu Cloud Coding Plan](https://cloud.baidu.com/doc/AppBuilder/s/llz1q88jq))

### BytePlus Coding Plan
Powered by BytePlus ModelArk. Works with Claude Code.

* **Lite**: $10/month. ~1,200 requests/5h, 9,000 requests/week, 18,000 requests/month.
* **Pro**: $50/month. 5x Lite. ~6,000 requests/5h, 45,000 requests/week, 90,000 requests/month.

(sources: [BytePlus ModelArk Docs](https://docs.byteplus.com/en/docs/ModelArk/2165245))

### routing.run
Fully-private (self-hosted) inference provider. Per-5h request caps include all models: Qwen3.6 27B, DeepSeek V4 Flash/Pro, GLM-5.1, Kimi K2.6, MiMo V2.5/V2.5-Pro, MiniMax M2.5/M2.7, Step 3.7 Flash, Step 3.5 Flash, Mistral Large 3, Scribe V1/V2, Gemma 4 31B.

* **Free**: $0/month. 100 requests/5h.
* **Lite**: $10/month. 150 requests/5h.
* **Premium**: $20/month. 300 requests/5h.
* **Max**: $50/month. 600 requests/5h.

All paid plans include 35 concurrent requests, all standard models, managed hosting, and analytics dashboard. Ultra tier ($100) removed. Enterprise 5-10x available on request.

(sources: [routing.run Pricing](https://routing.run/pricing))

### Cerebras Coding Plans
Token-based daily limits. Models run: Codex-Spark, Gemma-4-31B, GPT-OSS-120B, GLM 4.7, plus Llama 4.1 and Llama 3.3 series. 10x faster token generation. **Both plans currently sold out.**

* **Code Pro**: $50/month. 24M tokens/day (~393 requests/day at 61K tokens/req). 4 concurrent slots.
* **Code Max**: $200/month. 120M tokens/day (~1,967 requests/day at 61K tokens/req). 8 concurrent slots.

All plans include zero data retention, enterprise security, and support for all agent frameworks (Claude Code, Codex, Cline, OpenCode, Aider, etc.). Yearly discount available.

(sources: [Cerebras Pricing](https://cerebras.ai/pricing))

* **Kimi K2.7**: 1,850 requests.
* **GLM-5.2**: 880 requests.

### Featherless

Featherless provides serverless access to models with subscription and concurrent unit-based pricing. From `featherless.md`:

> "Featherless plans are subscription and concurrent unit based. Allowing unlimited monthly requests with a fixed number of concurrent units. Subscription tiers differ by the model size limits, context sizes, and concurrent units offered."

#### Subscription Tiers

| Plan | Monthly Cost ($) | Limits | Features |
|------|------------------|--------|----------|
| Premium | $25 | 4 concurrent units | 256K context size, private usage |
| Token-Based Business | $25+ | 8 concurrent units | Credit-based, configurable limits |
| GPU-Based Business | Custom | 8 concurrent units | Dedicated GPU resources |
| Per-Request | $25+ | 100 concurrent units | Pay-per-request model |

#### Concurrent Unit Model Costs

From `featherless.md`:

> "Model category: Small models (less than 16B) = 1 unit per request, Larger models (less than 34B) = 2 units, Very large models (70B or more) = 4 units per request."

### DevPass

DevPass offers usage-based subscriptions with $3 multipliers over provider rates. From `devpass.md`:

> "Every dollar you pay turns into $3 of model usage at provider rates — metered transparently, shown in your dashboard in real time."

#### Subscription Tiers

| Plan | Monthly Cost ($) | Usage Value | Premium Fair-Use |
|------|------------------|-------------|------------------|
| Lite | $29 | $87/month | 12% of credits |
| Pro | $79 | $237/month | 15% of credits |
| Max | $179 | $537/month | 18% of credits |

Key Features:
- 14-day self-serve refund
- All 200+ models included (Claude, GPT-5, Gemini, GLM, Qwen, etc.)
- Real-time dashboard with per-request cost
- Switch tiers anytime, no lock-in

From `devpass.md`:

> "Usage is metered at each provider's published per-token rate (input, output, and cached tokens). Every request shows its dollar value in your dashboard in real time."

### Standard Compute

Standard Compute provides flat-rate subscriptions with no per-token billing. From `standardcompute.com`:

> "Pay for the lane, not the traffic. Three flat-rate plans, no per-token fees — you only choose how fast it runs."

#### Subscription Plans

| Plan | Monthly Cost ($) | Features |
|------|------------------|----------|
| Economy | $39 | Shared execution pool, Standard lane |
| Standard | $89 | Priority scheduling, Priority lane |
| Max | $249 | Highest priority, Maximum lane |

From `standardcompute.com/fair-use`:

> "There is no per-token counter anywhere in the product. Here the price is the price: pick a speed tier, plug the API key into your agent, and stop watching the meter."

Key Notes:
- All plans include "monthly compute budget visible live in your dashboard"
- Smart routing and provider optimization stretch budgets 2-7x beyond per-token rates
- Fair-use policy prevents gaming the system

### Ollama Cloud

Ollama's cloud offerings provide access to larger models without local download requirements. From `ollama.com/pricing`:

#### Cloud Tiers

| Plan | Monthly Cost ($) | Features |
|------|------------------|----------|
| Pro | $20 | 50x more cloud usage than Free, run 3 cloud models at a time |
| Max | $100 | Paused/sold out, run 10 cloud models simultaneously |

Usage Limits:
- Free: Light usage
- Pro: Day-to-day work with larger models, coding automation
- Max: Heavy, sustained usage (when available)

From `ollama.com/pricing`:

> "Each plan has session limits that reset every 5 hours and weekly limits that reset every 7 days."

### Neuralwatt Cloud

Neuralwatt provides energy-based pricing for AI inference. From `neuralwatt.md`:

> "Energy-based pricing aligns your costs with actual GPU resources consumed."

#### Monthly Subscription Plans

| Plan | Monthly Cost ($) | Energy Included |
|------|------------------|-----------------|
| Basic | $20 | 2.35 kWh |
| Standard | $50 | 6.25 kWh |
| Pro | $100 | 13.33 kWh |
| Flex | Custom | Negotiated |

Energy Rate: All plans use $10.00/kWh unless specified otherwise.

From `neuralwatt.md`:

> "Energy-based pricing uses a flat $10.0/kWh rate for all models, up to 95% cheaper on efficient architectures."

#### Model Energy Consumption

From `neuralwatt.md` (examples):
> "DeepSeek V4 Flash: ~190.00 mWh per request"
> "GLM-5.2: ~1.92 Wh per request"

### Synthetic

Synthetic provides all-inclusive model subscriptions with one flat monthly price. From `synthetic.md`:

> "Run any agent for $1/day."

#### Subscription Packs

| Pack Size | Monthly Cost ($) | Requests | Features |
|-----------|------------------|----------|----------|
| 1-Pack | $30 | 500/5h | Base subscription |
| 5-Pack | $150 | 2500/5h | Bulk discount |
| 10-Pack | $300 | 5000/5h | Maximum access |

Included Models:
- MiniMax-M3, Kimi-K2.6, NVIDIA-Nemotron-3-Super-120B, GPT-OSS-120B, Qwen3.5-397B-A17B, Qwen3.6-27B, GLM-4.7, GLM-4.7-Flash, GLM-5.1, GLM-5.2

From `synthetic.md`:

> "All plans include access to all standard models. Embedding requests don't count against rate limit."

### Awan LLM

Awan LLM provides tiered pricing based on request volume and model size limits. From `awanllm.md`:

#### Subscription Tiers

| Plan | Monthly Cost ($) | Small Models | Medium Models | Large Models |
|------|------------------|--------------|---------------|--------------|
| Lite | $5 | 5,000 req/day | 3,000 req/day | 10 req/day |
| Core | $10 | 10,000 req/day | 6,000 req/day | 20 req/day |
| Plus | $20 | 20,000 req/day | 12,000 req/day | 100 req/day |
| Pro | $40 | 80,000 req/day | 40,000 req/day | 2,000 req/day |
| Max | $80 | Unlimited | Unlimited | Unlimited |
| Enterprise | Custom | Unlimited | Unlimited | Unlimited |

From `awanllm.md`:

> "Small models: less than 16B tokens, Medium models: 16-70B tokens, Large models: 70B+ tokens"

Rate Limits:
- 20-200 requests/minute depending on tier
- "Pay per successful request based on model price and token usage"
- "No model size limit"

#### Model Pricing Examples

From `awanllm.md`:

> "Standard usage pricing ($0.000028 per 1,000 input tokens, $0.000088 per 1,000 output tokens for GLM-5.2-Technical-Preview). Custom models available at negotiated rates."

## OpenCode Go Estimated Usage

*Estimated request counts per 5-hour cycle based on typical patterns*:

* **MiniMax M3**: 20,000 requests.
* **MiniMax M2.7**: 14,000 requests.
* **Kimi K2.7**: 1,850 requests.
* **GLM-5.2**: 880 requests.
