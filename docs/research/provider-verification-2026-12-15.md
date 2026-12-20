# Provider verification - 2026-12-15

Live check of every provider's pricing page against `data/`. This pass exists
because the retrieval dates had been set to the repo's review date rather than
the date each provider was actually read; `reports/data_freshness.csv` now
tracks the honest dates.

Method: each page below was fetched on 2026-12-15 and compared with the plan
rows in `data/plans.json`. "No change" means every tracked price, quota and
lineup figure matched. Findings that could not be re-confirmed are stated as
such, never smoothed over.

## Changed and corrected

| Provider | Finding | Action |
| :--- | :--- | :--- |
| StepFun | Flash Max now $59 with 20B credits (was $99/40B). Flash Mini closed to new purchases on 2026-11-24 (grandfathered subscribers keep it). Peak hours (Mon-Fri 09:00-12:00, 14:00-18:00 UTC+8) cost 2x credits on Step 5 / Step 5 Preview. | Repriced Flash Max; Flash Mini notes updated; peak-hour fact in every StepFun `lineup_basis` |
| Alibaba Cloud | The coding plan page now publishes its model lineup: qwen3.7-plus, qwen3.6-plus, kimi-k2.5, glm-5, MiniMax-M2.5, plus qwen3.5-plus. Quota (6,000/5h, 45,000/week, 90,000/month, $50) unchanged; replenishes daily 00:00 UTC+8, limited-time offer. | Lineup added; quota notes updated |
| OpenAI (ChatGPT/Codex) | The published estimates table no longer lists GPT-5.5, GPT-5.4 or GPT-5.4-mini; it now covers GPT-6.3 Astra (18-150/5h), GPT-6.2 Astra (6-50) and GPT-6.2 Sol (17-180) alongside the existing 6.x rows. ChatGPT Go ($8, GPT-6 Luna at Standard speed) unchanged. | 9 retired GPT-5.x estimate rows removed; 9 rows added for the three new models (Plus, Pro $100, Pro $200); model entries added at evidence D |
| Anthropic | "Max 20x" is now "Ultra": $200/month, 10x Pro usage weekly, no 5-hour limit for verified accounts, $200/month in API credits. Max is $100 with 5x usage and $100/month API credits. Pro $17/$20 unchanged. | Plan renamed claude-ultra; notes updated on both tiers |
| GitHub Copilot | The Free plan no longer publishes "50 requests/month" - the page says "Limited chat and agent usage" plus 2,000 inline suggestions/month. Pro/Pro+/Max base credits unchanged ($15/$70/$200) with variable flex allotments ($5/$31/$100). | Free plan moved to published_request -> variable_usage (no fabricated quota); flex allotments noted |
| Synthetic | Fast and Infinite modes are included with the Big plan and the new Bigger tier ($300/month, untracked) - not with every plan. The published model list changed (Inkling 2 Mini, DeepSeek V4.1 Flash 12/14, Kimi K3.1 Pro, Amazon Ergo appear; the full per-plan token table was only partially readable). | Notes corrected on all three tiers; full model-list re-read is a follow-up |
| Z.ai | All plans support GLM-5.4, GLM-5.3 and GLM-5.3-Flash. Credit table unchanged (2,000/10,000, 12,000/60,000, 28,000/140,000). | Lineup corrected from GLM-5.3-only to the published three (done in the previous pass) |

## Checked, no change

| Provider | Checked | Result |
| :--- | :--- | :--- |
| OpenCode Go | Console-derived lineup and per-model rates | Unchanged (verified 2026-12-14, still current) |
| Kimi | Membership pricing + Kimi Code docs | Legacy plans (Moderato/Allegretto/Allegro/Vivace) keep their prices and quota rules; new tiers Plus $19 / Pro $39 / Max $99 / Ultra $199 exist with no weekly limit but no published request counts - not tracked yet. K3 retires 2026-12-18 as already noted |
| Charm Hyper | Page moved to /docs/plans-billing.md; third-party tracker (tokenplans.dev, verified 2026-11-15) shows the same five tiers and weekly credits | Registry source URL fixed; tiers unchanged |
| Regolo | Daily caps confirmed: 20M (Core), 50M (Boost), 100M (Pro), 200M (Scale); full 12-model library unchanged | Daily caps match the data. The EUR plan prices were not shown in the fetched page - prices not re-verified this pass |
| Awan LLM | All request quotas match exactly (Lite 200/10/10 ... Pro 80,000/40,000/30,000, Max unlimited, now 200 req/min) | Quotas unchanged; plan prices did not render in the fetch, not re-verified |
| Featherless | Chat $25, 4 concurrent units, 32K context, unlimited requests; page last edited 2026-12-02 | Unchanged |
| BytePlus | Page updated 2026-12-15 but the fetch returned only navigation | **Not verified this pass** - quotas date from 2026-10-28 evidence |

## Not re-verified this pass

These providers were not fetched on 2026-12-15; their dates keep the last
confirmed read and they stay on the stale list:

MiniMax, Baidu Comate, Neuralwatt, routing.run, Standard Compute, DevPass,
Ollama, DeepSeek, OpenRouter (limits page), Charm (prices via third party).

## Follow-ups opened

1. Re-read Synthetic's full per-model token table and decide whether to track
   the $300 Bigger tier.
2. Track Kimi's new Plus/Pro/Max/Ultra tiers (variable_usage) or note why not.
3. BytePlus quota re-verification (page changed 2026-12-15).
4. Regolo and Awan plan prices were not visible in this fetch - confirm EUR/USD
   figures next pass.


## Second pass - the seven stale providers (retrieved 2026-12-15)

The staleness report flagged these as past the 30-day limit; each page was
fetched and the data corrected:

- **DeepSeek** - the API now serves `deepseek-v4-flash` as **DeepSeek-V4.1-Flash-1214**
  (legacy names still accepted, billed at the Flash price). Prices unchanged
  and confirmed exactly: Flash $0.15/$0.003/$0.60 off-peak, $0.30/$0.006/$1.20
  peak; V4 Pro $0.66/$0.022/$1.98 off-peak. API offer rows renamed to
  `deepseek-flash` and re-pointed at the 1214 build.
- **MiniMax** - Plus/Max/Ultra no longer exist. M Plan has four tiers:
  **Go $22, Explore $55, Build $132, Scale $200**, all including M4, M3.1 Flash
  and DeepSeek V4.1 Flash. Usage is relative (1x/3x/7.5x/11.5x) with no
  published prompt count - tracked as variable_usage.
- **Baidu Comate** - personal tiers are now Standard (free, 5,000 trial
  credits), Pro **CNY 70/month with 25,000 credits**, Max **CNY 280/month with
  100,000 credits** (resellers note 59/199 promos). Credits burn per token at
  per-model rates with no published conversion; Auto-Free fallback capped at
  150k/500k tokens per hour.
- **BytePlus** - quotas confirmed unchanged (1,900/5h, 12,000/week,
  24,000/month on Lite; 5x on Pro). Mainline coding models are now Dola Seed
  2.0, GLM and DeepSeek; first-purchase promos suspended from 2026-03-17.
- **Neuralwatt** - plans rebuilt: $0 monthly fee with kWh allowances
  (Basic 2.35 kWh at $8.50/kWh, Standard 6.25 at $8.00, Pro 13.33 at $7.50,
  Max 28.57 at $7.00), each covering roughly $23.53/$62.50/$133.33/$285.71 of
  listed token prices, with every request held to its listed token price and
  a free daily Flash grant through 2027-03-31.
- **routing.run** - there is no monthly plan: it is prepaid credits,
  pay-as-you-go from a $5 minimum top-up, credits never expiring, 29 models
  from 12 labs at 30-80% under list. The old "$10/month includes $10 credit"
  row was wrong. On 2026-12-19 the remaining $0 placeholder was removed too:
  PAYG-only providers are not subscription plans
  ([ADR 0001](../adrs/0001-subscription-plans-only.md)).
- **OpenRouter** - free-tier limits confirmed: 50 requests/day below
  10 credits purchased, 1,000/day at 10+ (the higher tier kicks in at 9
  credits), 20 requests/minute on both. Data unchanged.
