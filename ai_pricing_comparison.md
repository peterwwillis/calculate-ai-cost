# AI Pricing Comparison

--

## OpenAI Model Pricing
**Prices are per 1M tokens**

### Flagship Models
| Model | Short Input | Short Cached | Short Output | Long Input | Long Cached | Long Output |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **gpt-5.4** | \$2.50 | \$0.25 | \$15.00 | \$5.00 | \$0.50 | \$22.50 |
| **gpt-5.4-mini** | \$0.75 | \$0.075 | \$4.50 | \$5.00 | \$0.50 | \$22.50 |
| **gpt-5.4-nano** | \$0.20 | \$0.02 | \$1.25 | - | - | - |
| **gpt-5.4-pro** | \$30.00 | - | \$180.00 | \$60.00 | - | \$270.00 |

* Regional processing (data residency) endpoints incur a **10% uplift** for all gpt-5.4 models.

### Other Models (Selection)
| Model | Input | Cached Input | Output |
| :--- | :--- | :--- | :--- |
| **gpt-5.2** | \$1.75 | \$0.175 | \$14.00 |
| **gpt-5.2-pro** | \$21.00 | - | \$168.00 |
| **gpt-5.1 / gpt-5** | \$1.25 | \$0.125 | \$10.00 |
| **o1-pro** | \$150.00 | - | \$600.00 |
| **o1** | \$15.00 | \$7.50 | \$60.00 |
| **o3-mini / o1-mini**| \$1.10 | \$0.55 | \$4.40 |

---

## Anthropic Model Pricing
**Prices per Million Tokens (MTok)** 

| Model | Base Input | 5m Cache Write | 1h Cache Write | Cache Hits | Output |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Claude Opus 4.6 / 4.5** | \$5 | \$6.25 | \$10 | \$0.50 | \$25 |
| **Claude Opus 4.1 / 4** | \$15 | \$18.75 | \$30 | \$1.50 | \$75 |
| **Claude Sonnet 4.6 / 4** | \$3 | \$3.75 | \$6 | \$0.30 | \$15 |
| **Claude Haiku 4.5** | \$1 | \$1.25 | \$2 | \$0.10 | \$5 |

### Key Anthropic Pricing Modifiers
* **Batch Processing**: 50% discount on both input and output tokens.
* **Fast Mode (Opus 4.6)**: 6x standard rates (\$30/MTok input, \$150/MTok output).
* **Data Residency**: 1.1x multiplier for US-only inference on Opus 4.6 and newer.
* **Prompt Caching**: Hits cost 10% of the standard input price.
* **Claude Managed Agents**: Standard token rates plus **\$0.08 per session-hour**.

---

## DeepSeek Direct API Pricing
**Prices per 1M tokens** — Direct API (not OpenRouter markup). Significant savings over OpenRouter due to 90% cache hit discount (vs OpenRouter's default 50% cache assumption).

| Model | Input (Cache Miss) | Input (Cache Hit) | Output |
| :--- | :--- | :--- | :--- |
| **deepseek-v4-flash** | \$0.14 | \$0.0028 | \$0.28 |
| **deepseek-v4-pro (75% off until 2026/05/31)** | \$0.435 | \$0.0145 | \$0.87 |
| **deepseek-v4-pro (full price after discount ends)** | \$1.74 | \$0.058 | \$3.48 |

* Context caching is available for all DeepSeek models.
* Input cache hit price is 1/10 of the launch price since 2026/04/26.
* The v4-pro 75% discount promotion ends 2026/05/31. Post-discount pricing will be 4x current.

(sources: [1](https://api-docs.deepseek.com/quick_start/pricing))

---

## Z.ai Model Pricing
**Prices per 1M tokens**

### Text Models
| Model | Input | Cached Input | Output |
| :--- | :--- | :--- | :--- |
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

* **Go**: $8/month
* **Plus**: $20/month
  * Includes number of local messages\* per 5h:
    * **GPT-5.4**: 20-100
    * **GPT-5.4-mini**: 60-350
    * **GPT-5.3-Codex**: 30-150
  * *\*The usage limits for local messages and cloud tasks share a five-hour window. Additional weekly limits may apply.*
* **Pro $100 (5x)**: $100/month. GPT-5.4: 200-1000, GPT-5.4-mini: 600-3500, GPT-5.3-Codex: 300-1500 per 5h.
* **Pro $200 (20x)**: $200/month. GPT-5.4: 400-2000, GPT-5.4-mini: 1200-7000, GPT-5.3-Codex: 600-3000 per 5h.

(sources: [1](https://developers.openai.com/codex/pricing) [2](https://help.openai.com/en/articles/20001106-codex-rate-card))

### Claude.ai Plans
* **Free**: \$0/month. ~8 requests/5h (Pro is 5x Free). Basic model access.
* **Pro**: \$17/month (annual billing, \$200 up front) or \$20/month (monthly).
    * 40 requests/5h. 5x usage vs free tier. Includes Claude Code and Claude Cowork.
* **Max 5x**: \$100/month (monthly only).
    * 200 requests/5h (5x Pro). Priority access to new features.
* **Max 20x**: \$200/month (monthly only).
    * 800 requests/5h (20x Pro). Priority access to new features.
* **Team Standard**: \$20/seat/month (annual) or \$25 (monthly). More usage than Pro.
* **Team Premium**: \$100/seat/month (annual) or \$125 (monthly). 5x more usage than Standard.
* **Enterprise**: \$20/seat + usage at API rates.

(sources: [1](https://claude.com/pricing) [2](https://support.claude.com/en/articles/8325606-what-is-the-pro-plan) [3](https://support.claude.com/en/articles/11049741-what-is-the-max-plan))

### BlackBox AI
* **Pro**: $10/month.
    * $20 in credits to any model.
    * **Unlimited MiniMax-M2.5**: ~704,000 requests/month (20,000/5h × 35.2).
* **Pro Plus**: $20/month.
    * $40 in credits + more features.
* **Pro Max**: $40/month.
    * $80 in credits + all features.

### GitHub Copilot
Starting June 1, 2026, Copilot moves from premium request-based billing to **usage-based billing** (GitHub AI Credits). Base plan prices unchanged. Code completions and next-edit suggestions remain unlimited and free.

* **Free**: $0. Includes 50 agent/chat requests and 2,000 completions per month (unchanged).
* **Pro**: \$10/user/month. Includes \$10 in monthly AI Credits at per-token model rates (\~199 requests with GPT-5.4 at our token assumptions).
* **Pro+**: \$39/user/month. Includes \$39 in monthly AI Credits at per-token model rates (\~776 requests with GPT-5.4 at our token assumptions).

Actual request capacity depends on model choice and token consumption. Additional AI Credits can be purchased at \$0.01/credit.

(sources: [1](https://github.blog/news-insights/company-news/github-copilot-is-moving-to-usage-based-billing/) [2](https://docs.github.com/en/copilot/reference/copilot-billing/models-and-pricing) [3](https://github.blog/news-insights/company-news/github-copilot-is-moving-to-usage-based-billing/) [4](https://github.blog/news-insights/company-news/changes-to-github-copilot-individual-plans/) [5](https://docs.github.com/en/copilot/reference/copilot-billing/model-multipliers-for-annual-plans))

### OpenCode
* **Go**: $10/month ($5 first month)
* **Zen**: Pay-as-you-go with zero markups.
    * Requires $20 initial balance.

### Chutes AI
* **Base**: $3/month. 300 requests/day, $15 monthly cap.
* **Plus**: $10/month. 2,000 requests/day, $50 monthly cap. Includes frontier models (GLM-5, Kimi K2.5, Qwen 3.5, MiniMax M2.5).
* **Pro**: $20/month. 5,000 requests/day, $100 monthly cap.

### Kimi Membership
All plans include Kimi K2.5 model access. Agent Usage = number of agent invocations per month.

* **Adagio**: $0/month. 6 Agent Usage, 200 Professional Data requests.
* **Moderato**: $19/month. 60 Agent Usage, 2,000 Professional Data requests, 2 concurrent tasks, 4x priority speed, Kimi Code 1x credits.
* **Allegretto**: $39/month. 150 Agent Usage, 5,000 Professional Data requests, 2 concurrent tasks, Agent Swarm (50 uses, 4 subagents), Kimi Code 5x credits, Kimi Claw + Android access.
* **Allegro**: $99/month. 360 Agent Usage, 12,000 Professional Data requests, 4 concurrent tasks, Agent Swarm (120 uses, 4 subagents), Kimi Code 15x credits.
* **Vivace**: $199/month. 720 Agent Usage, 24,000 Professional Data requests, 4 concurrent tasks, Agent Swarm (240 uses, 8 subagents), Kimi Code 30x credits.

There appears to only be one range of requests per 5 hours documented, it being **300-1,200** requests per 5h. Therefore the calculation only uses this one rate for all plans. This doesn't really make sense since their pricing page claims more Kimi Code credits per plan, but without further information, I'm going with the lower/more realistic limit.

(sources: [1](https://getalai.com/blog/best-kimi-alternatives) [2](https://www.nxcode.io/resources/news/kimi-code-2026-plans-pricing-developer-guide) [3](https://www.kimi.com/code) [4](https://www.kimi.com/membership/pricing) [5](https://forum.moonshot.ai/t/on-99-plan-but-ran-out-of-quota-in-3-days/287/2))


### Z.ai GLM Coding Plan
Models: GLM-5.1, GLM-5-Turbo, GLM-4.7, GLM-4.5-Air. Works with Claude Code, Cline, OpenCode, Roo Code, Kilo Code, Goose, OpenClaw, Crush, and more. All plans include Vision Understanding, Web Search, Web Reader, and Zread MCP.

* **Lite**: $18/month. ~80 prompts/5h, ~400 prompts/week. MCP: 100 web searches + web readers/month.
* **Pro**: $72/month. ~400 prompts/5h, ~2,000 prompts/week. MCP: 1,000 web searches + web readers/month.
* **Max**: $160/month. ~1,600 prompts/5h, ~8,000 prompts/week. MCP: 4,000 web searches + web readers/month.

*Note*: GLM-5.1 and GLM-5-Turbo consume at 3x during peak hours (14:00-18:00 UTC+8) and 2x off-peak. Limited-time benefit: 1x during off-peak through end of April. GLM-4.7 is comparable to Claude Sonnet-level; GLM-5.1 is comparable to Claude Opus-level.

### Alibaba Cloud Model Studio Coding Plan
Models: qwen3.5-plus (vision), kimi-k2.5 (vision), glm-5, MiniMax-M2.5, qwen3-max, qwen3-coder-next, qwen3-coder-plus, glm-4.7. Works with Claude Code, Codex, OpenCode, OpenClaw, Cline, Cursor, Qwen Code, Kilo Code, and more. Lite plan no longer accepts new subscribers (existing users keep access).

* **Pro**: $50/month. 6,000 requests/5h (sliding window), 45,000 requests/week, 90,000 requests/month.

### MiniMax Token Plan
* **Starter**: $10/month: 1,500 requests/5h (M2.7)
* **Plus**: $20/month: 4,500 requests/5h (M2.7), 4,000 chars/day (Speech 2.8), 50 images/day (image-01)
* **Max**: $50/month: 15,000 requests/5h (M2.7), 11,000 chars/day (Speech 2.8), 120 images/day (image-01), 4 songs/day (Music 2.5)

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
* All standard models included: DeepSeek-R1-0528, DeepSeek-V3/V3.2, Llama-3.3-70B, MiniMax-M2.5, Kimi-K2.5/K2.6, NVIDIA Nemotron, GPT-OSS-120B, Qwen3-235B, Qwen3-Coder-480B, Qwen3.5-397B, GLM-4.7/4.7-Flash/5/5.1.
* LoRA models and embedding models (nomic-embed-text-v1.5) also included.
* Embedding requests don't count against rate limit.
* Usage-based (per-token) pricing also available for enterprise.
* Works with any agent framework.

(sources: [1](https://synthetic.new/pricing))

### Wafer Pass
Models: MiniMax-M2.7, DeepSeek-V4-Pro, Qwen3.5-397B-A17B, GLM-5.1. Works with Claude Code, Codex, Conductor, OpenClaw, Cline, Roo Code, Kilo Code, OpenHands, and more.
* **Lite**: $12/month ($3/wk). 100 requests/5h. Hobby projects, casual chat.
* **Starter**: $40/month ($10/wk). 1,000 requests/5h. Solo devs, daily agents.
* **Privacy**: $100/month ($25/wk). 2,000 requests/5h. Zero Data Retention. Production agents.

Yearly billing saves 20% off weekly rate. Overage available for Qwen3.5-397B ($0.60/$3.60/$0.06 per M tokens in/out/cached) and GLM-5.1 ($1.50/$4.50/$0.15).

(sources: [1](https://www.wafer.ai/) [2](https://docs.wafer.ai/wafer-pass))

### CrofAI
Plans: Hobby $5, Pro $10, Intermediate $20, Scale $50, Max $100. All plans include access to all models. Daily request limits.

* **Hobby**: $5/month. 500 daily requests. Access to all models.
* **Pro**: $10/month. 1,000 daily requests. Priority Support.
* **Intermediate**: $20/month. 2,500 daily requests.
* **Scale**: $50/month. 7,500 daily requests.
* **Max**: $100/month. 15,000 daily requests.

(sources: [CrofAI Pricing](https://crof.ai/pricing))

### Regolo.ai
European inference provider. Token-based subscription converted to daily requests at 61K tokens/request (project default).

* **Core**: €39/month (~$43). 20M tokens/day (~328 requests/day). Access to Core Chat Models. Email support.
* **Boost**: €89/month (~$98). 50M tokens/day (~819 requests/day). Priority throughput and support.

70% discount on first 3 months for Core. All plans include Zero Data Retention. Pay-as-you-go also available. Prices exclude VAT (Italy).

(sources: [Regolo Pricing](https://regolo.ai/pricing/))

### LLM Gateway Free
Free tier with access to free models (zero-cost models). Rate-limited.

* **Free**: $0/month. ~150 requests/5h (5 requests per 10 minutes rate limit).
* **Elevated**: Adding any credits raises rate limit to 20 req/min (~6,000/5h) without deducting credits.

Paid DevPass plans (Lite $29, Pro $79, Max $179) offer credit-based usage at 3x provider rates.

(sources: [LLM Gateway Pricing](https://llmgateway.io/pricing) [Rate Limits](https://docs.llmgateway.io/resources/rate-limits))

### StepFun Coding Plan
Models: Step-3 (Pro/Agent/Chat), Step-3-Nano, Step-2.14B, Step-3-Turbo, Step-3-Image, Step-3-Video. Works with Claude Code, Codex, OpenCode.

Referral program: 5 requesters per plan. Limits in "prompts per 5h" (≈15 requests each).

* **Flash Mini**: $7/month. 100 prompts/5h (~1,500 requests/5h).
* **Plus**: $10/month. 400 prompts/5h (~6,000 requests/5h).
* **Pro**: $29/month. 1,500 prompts/5h (~22,500 requests/5h).
* **Max**: $99/month. 5,000 prompts/5h (~75,000 requests/5h).

Yearly billing: Flash Mini $5.99/mo, Plus $8.99/mo, Pro $25.99/mo, Max $92.99/mo.

(sources: [StepFun Platform](https://platform.stepfun.ai) [StepFun Plan Overview](https://platform.stepfun.ai/docs/en/step-plan/overview))

### Baidu Cloud Coding Plan
Models: ERNIE-Turbo-S, ERNIE-Turbo-X, ERNIE 4.7, ERNIE 4.8, ERNIE-3.5. Works with Claude Code, Codex, Cline, OpenCode.

* **Lite**: ¥40/month (~$5.50). 18,000 requests/month, 500 RPM. All ERNIE models.
* **Pro**: ¥200/month (~$27.50). 90,000 requests/month, 500 RPM. Priority access.

(sources: [Baidu Cloud Coding Plan](https://cloud.baidu.com/doc/AppBuilder/s/llz1q88jq))

### BytePlus Coding Plan
Powered by BytePlus ModelArk. Works with Claude Code.

* **Lite**: $10/month. ~1,200 requests/5h, 9,000 requests/week, 18,000 requests/month.
* **Pro**: $50/month. 5x Lite. ~6,000 requests/5h, 45,000 requests/week, 90,000 requests/month.

(sources: [BytePlus ModelArk Docs](https://docs.byteplus.com/en/docs/ModelArk/2165245))

### routing.run
Fully-private (self-hosted) inference provider. Daily request caps include all models (leading opensource coding models).

* **Free**: $0/month. 20 requests/day.
* **Lite**: $10/month. 500 requests/day.
* **Premium**: $20/month. 1,500 requests/day.
* **Max**: $50/month. 3,000 requests/day.
* **Ultra**: $100/month. 10,000 requests/day.

All paid plans include 35 concurrent requests, all standard models, managed hosting, and analytics dashboard. Enterprise 5-10x Ultra available on request.

(sources: [routing.run Pricing](https://routing.run/pricing))

### Cerebras Coding Plans
Token-based daily limits. Uses Llama 4.1 series or Llama 3.3 models. 10x faster token generation.

* **Code Pro**: $50/month. 24M tokens/day (~393 requests/day at 61K tokens/req). 4 concurrent slots.
* **Code Max**: $200/month. 120M tokens/day (~1,967 requests/day at 61K tokens/req). 8 concurrent slots.

All plans include zero data retention, enterprise security, and support for all agent frameworks (Claude Code, Codex, Cline, OpenCode, Aider, etc.). Yearly discount available.

(sources: [Cerebras Pricing](https://cerebras.ai/pricing))

## OpenCode Go Estimated Usage
*Estimated request counts per 5-hour cycle based on typical patterns*:

* **MiniMax M2.5**: 20,000 requests.
* **MiniMax M2.7**: 14,000 requests.
* **Kimi K2.5**: 1,850 requests.
* **GLM-5.1**: 880 requests.
