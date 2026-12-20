# Coding model benchmarks (December 2026)

Benchmarked comparison of coding models relevant to the subscriptions in
[subscription_vs_api_comparison.csv](../../subscription_vs_api_comparison.csv),
captured so plan recommendations are grounded in measured scores instead of
release-date assumptions.

Retrieved December 13, 2026 from the sources at the bottom. Scores go stale
fast; re-verify before relying on them.

## How this data is maintained (the update method)

1. **Measurements live in data files, not in code:**
   [data/models.json](../../data/models.json) (one entry per model: coding
   index, SWE-bench Verified, Terminal-Bench, output price, cost per solved
   task, evidence grade) and [data/plans.json](../../data/plans.json) (each
   plan's model lineup, by model id).
2. **Refresh procedure:** re-check the source boards below, edit
   `data/models.json` (add entries for new models; update scores; change
   evidence grades), then run `make reports`. If a new subscription model
   appears without a benchmark entry, the run prints a
   `NOTE: ... lack benchmark rows` TODO listing exactly which models to
   research next.
3. **Evidence grades** (how much to trust a row):
   - **A** — multi-board independent index (the Vibe Coding Index combines
     SWE-bench (Vals), Terminal-Bench 4, Vibe Code Bench, LiveBench Coding,
     FrontierCode, WebDev Arena) or the official SWE-bench Verified board.
   - **B** — a single independent or maker-published coding board.
   - **C** — a lineage estimate from an adjacent measured model. Always marked;
     never silently mixed with measured scores.
   - **D** — no coding benchmark found. Stays visible in the leaderboard so the
     gap is explicit rather than hidden.
4. **Budget cap**: `BUDGET_CAP = 50.00` in `scripts/make_reports.py`, inclusive -
   a plan costing exactly $50 is in scope, so the reports cover sub-$51.
5. **Tier rules** (implemented in `scripts/make_reports.py`): a model is
   *frontier* at coding index >= 74, or SWE-bench Verified >= 95%, or
   Terminal-Bench >= 60%; *strong* at index >= 63 or SWE-bench >= 85%;
   *capable* at index >= 50 or SWE-bench >= 75%; else *budget* if any score
   exists. The flash/value tier (for the flash plan suggestion) is
   output <= $1.50/Mtok with SWE-bench >= 85% or index >= 60.
6. **Reports generated from it:**
   [reports/model_coding_leaderboard.csv](../../reports/model_coding_leaderboard.csv)
   (every model on every subscription within BUDGET_CAP, ranked by evidence then score)
   [reports/coding_subscription_picks.csv](../../reports/coding_subscription_picks.csv)
   (the two plan suggestions, computed from the data files) and
   [reports/coding_plan_value.csv](../../reports/coding_plan_value.csv)
   (per-provider tier value: which tier of a family is the best rate per dollar,
   and which larger tiers pay more per request for the same catalog).

## The two headline boards (Dec 13, 2026)

**Vibe Coding Index** (llmbenchmark.ai, multi-board, 100 scored models):

| Model | Index | SWE-bench (Vals) | Terminal-Bench 4 |
| :--- | ---: | ---: | ---: |
| GPT-6.3 Astra | 88.8 | - | 68.7% |
| Claude Opus 5.5 | 84.6 | - | 65.2% |
| Claude Fable 5.2 | 84.4 | - | 65.2% |
| GPT-6.2 Astra | 83.9 | - | 63.1% |
| Claude Sonnet 5.5 | 81.6 | - | 64.1% |
| GPT-6 Astra | 81.0 | - | 59.6% |
| GPT-6.1 Sol | 76.6 | - | 55.0% |
| Kimi K3.1 Pro | 75.1 | - | 63.6% |
| GPT-6.1 Terra | 74.3 | - | 49.5% |
| Qwen3.8-27B | 72.2 | 86.0% | - |
| GLM-5.3 | 65.7 | 95.4% | - |
| DeepSeek V4.1 Flash-1017 | 63.0 | (Pro v2 Hard 89.7%) | 31.8% |
| DeepSeek V4.1 Flash-1214 | (63.0)* | (89.7%)* | (31.8%)* |
| GLM-5.3-Flash | 54.0 | 92.0% | 37.4% |
| DeepSeek V4 Flash (0731) | 43.4 | 88.8% | - |
| GPT-5.6 Luna | 48.6 | 93.0% | - |
| Kimi K3 | 58.2 | 93.3% | 17.2% |
| Grok 4.5 | 47.2 | 86.6% | - |

**Cost per solved SWE-bench Verified task** (llmbenchmark.ai, cheapest of 75
measured models): DeepSeek V4 Flash 0731 **$0.01**, GLM 5.3 Flash **$0.02**,
GPT-5.6 Luna $0.04, DeepSeek V4 Pro 0813 **$0.10**, GLM 5.3 $0.36,
Kimi K2.7 Code $0.35.

## Notes that matter for the plan suggestions

- **Kimi K3.1 Pro** (Oct 23, 2026) is frontier class: Vibe index 75.1 (#14),
  Terminal-Bench 4.0 65.7% (top of AA's board), DeepSWE v1.1 75.5%
  (vendor-run). Kimi Code **Plus/Moderato ($19) and above include it**
  (262K context on Moderato; 1M context from Allegretto). Kimi K3 is retiring
  from Kimi Code on 2026-12-18.
- **Copilot Fusion** (router, not a model) is Terminal-Bench 4.1 #1 at 71.2%
  max effort, and Fusion Max needs Copilot Pro+ or above.
- **DeepSeek V4 Pro (0813)** has elite SWE-bench Verified (96.4%) but a low
  multi-board index (51.9, weak Terminal-Bench). Both numbers are kept side by
  side; the tier rule calls it frontier via the SWE-bench threshold.
- **Older models demoted on measured evidence**: Kimi K3 (index 58.2, weak
  Terminal-Bench), Kimi K2.7 Code (56.5), GPT-5.6 Luna (48.6, older
  generation), MiniMax M3 (29.3), Qwen3.7 Max (59.3), GLM-4.7-Flash (maker
  SWE-bench 59.2% - budget filler), gpt-oss-120b (62.4%).
- **MiMo-V2.5 / V2.5-Pro** (Vals SWE-bench 71.0% / 74.0%) were retired from
  OpenRouter on 2026-11-24.
- **Hy3** is Tencent Hunyuan's 295B-A21B coding/agent model (Jul 2026); no
  direct coding score, so it carries a lineage estimate below Hy4 (index 60.7).
- **DeepSeek V4.1 Flash-1214** (2026-12-15): the 1214 build had no independent
  board entry then, so it inherited the 1017 build's scores as a lineage
  estimate. **Superseded 2026-12-19**: the Vibe Coding Index now measures the
  1214 build directly at index 71.0 (see the resweep section below).
- **Charm Hyper** correction (2026-12-13): earlier notes treated "all
  available models" as no published lineup. Wrong - Charm publishes a
  hand-picked coding catalog at hyper.charm.land/docs/models (public
  /v1/models), with ~19-24 models on every Shred tier: Kimi K3, DeepSeek V4
  Pro, DeepSeek V4.1 Flash-1017, DeepSeek V4 Flash, GLM-5.3, GLM-5.3-Flash,
  GLM-5.2, Qwen3.8 Max, Qwen3.8-27B, Qwen3.7 Max/Plus, MiniMax M3, MiniMax
  M2.7, Kimi K2.7 Code, gpt-oss-120b, plus Prism (router) and a few
  unscored models. Both Shred tiers now carry the lineup in
  data/plans.json and rank in the plan suggestions.
- Board disagreements are normal (harness and effort differ): the official
  SWE-bench board ranks Claude Opus 5.5 first, while independent Verified
  indexes can rank DeepSeek V4 Pro 0813 (96.4%) first. The data files keep
  both numbers rather than averaging them away.

## Flash-named models (retrieved 2026-12-15)

The flash filter matches models with "flash" in the name, so every flash-named
model needs benchmark evidence. This pass closed what the boards could close:

- **MiniMax M3.1 Flash** - Terminal-Bench 4.0 **25.8%** (Artificial Analysis via
  TrustTheBench, snapshot 2026-12-14). MiniMax's own launch claims TB 4.0 38.1%;
  the independent number is the one recorded. Index 50.9 unchanged.
- **MiMo-V2.6-Flash** - Terminal-Bench 4.0 **16.1%** (Benchmark Almanac,
  AA-sourced). Xiaomi's HF card reports DeepSWE v1.1 67.9%. Index 46.6 unchanged.
- **Qwen3.8 Flash** - maker numbers only: SWE-Bench Pro 62.5% (via LLM Stats)
  and DeepSWE 1.1 58.7% (Spezia). SWE-Bench Pro and DeepSWE are different
  boards from the tracked ones, so no tracked score is recorded - evidence B
  with the maker numbers in notes.
- **Step 3.7 Flash** - maker launch blog (2026-05-29): SWE-Bench Pro 56.3%,
  Terminal-Bench 2.1 59.5%, Hermes Agent 67.5%. Again different boards -
  evidence B, notes only.
- **Hy4 flash** - no coding board had measured the flash build on 2026-12-15,
  so it carried DeepSeek V4 Flash's tracked scores as an always-marked lineage
  estimate. **Superseded 2026-12-19**: the Vibe Coding Index measures it at
  41.3 (index), see the resweep section below.

Version discipline: SWE-Bench Pro is not SWE-bench Verified, and
Terminal-Bench 2.1 is not Terminal-Bench 4. Maker numbers on those boards are
kept in notes, never written into the tracked columns.

## Coding resweep (retrieved 2026-12-19)

A second pass over <https://llmbenchmark.ai> (Vibe Coding Index, CC BY 4.0;
credit "Source: LLMBenchmark.ai (https://llmbenchmark.ai), CC BY 4.0"; robots.txt
allows all, no terms page) filled **13 of the 34 models that had no coding
index**:

| Model | Coding index | Terminal-Bench 4 (Vals) | Evidence |
| :--- | ---: | ---: | :--- |
| GPT-6.3 Astra | 90.3 (#1) | 68.7% | A |
| GPT-6.2 Astra | 81.8 (#4) | 63.1% | A |
| GPT-6.2 Sol | 79.6 (#9) | 60.6% | A |
| Gemini 4 Argon | 74.5 (#14) | 57.6% | A |
| MiniMax M4 | 67.0 (#24) | 45.0% | A |
| Qwen4 Max | 65.3 (#29) | 48.5% | A |
| Claude Haiku 5.5 | 63.6 (#31) | 36.4% | A |
| Grok 4.7 | 56.7 (#53) | 28.8% | A |
| GLM-5 | 56.3 (#55) | - | B (2 benchmarks) |
| MiMo-V2.5 | 56.2 | - | B (2 benchmarks, retired) |
| MiniMax M2.5 | 55.2 (#59) | - | B (2 benchmarks) |
| Step 5 Preview | 49.7 | 31.8% | A (retired) |
| MiMo-V2.5-Pro | 30.5 | 0.5% | A (retired; the 0.5% Terminal-Bench drags it below MiMo-V2.5) |

The other 21 models still have no coding index: the board marks them "Not
benchmarked" or "not enough data" (one benchmark only), or the maker reports a
SWE-bench number that is not an index board (GPT-OSS 20B 60.7%,
Step 3.7 Flash 76.5%, GLM-4.7-Flash 59.2%, gpt-oss-120b 62.4% - all maker
self-reported, already in notes). Qwen3.5 Plus has one index board only
(SWE-bench Vals 71.2%). Apertus 70B, Brick v1 Beta, Copilot Fusion, LongCat 2.5,
Seed-Code, Dola Seed 2.0 and the Muse Spark Contributor builds are not in the
board's catalog at all.

A second source pass checked the other coding boards the same day. Terminal-Bench
4.1 (tbench.ai, official board, Apache-2.0 code, usable; attribute
Terminal-Bench) confirmed the new models' harness numbers and filled the
`terminal_bench` gap for five already-scored models: GLM-5.3 41.2%, GLM-5.4
44.2%, Hy4 37.9%, Hy4 flash 11.8%, MiMo-V2.6-Pro 27.0%. The official SWE-bench
board is unchanged since Dec 13. LLM Stats is usable with attribution but every
row it holds is maker self-reported, so it stays in notes only.
**Artificial Analysis was rejected on its terms**: its ToS (15 Sep 2026, 2.1 /
2.2(d) / 3.3(b)(vi)) forbids automated requests, scraping and redistribution
even though robots.txt allows crawling - nothing was taken from it.

**Values that moved since Dec 13, now applied** to `data/models.json` (board
snapshot 2026-12-19): DeepSeek V4.1 Flash 1214 is now measured at **71.0**
(was a lineage copy of 1017 at 63.0) and Hy4 flash at **41.3** (also was a
lineage copy); Kimi K3.1 Pro 75.1 -> 71.5, MiMo-V2.6-Pro 55.9 -> 51.1,
DeepSeek V4.1 Flash-1017 63.0 -> 59.5, GPT-6.1 Terra 74.3 -> 71.8, Claude
Opus 5.5 84.6 -> 83.2, Claude Sonnet 5.5 81.6 -> 80.0, GLM-5.4 64.3 -> 61.2,
GPT-6 Astra 81.0 -> 79.6, GPT-6.1 Sol 76.6 -> 75.5, GPT-6 Luna 51.1 -> 48.9,
Kimi K3 58.2 -> 59.1, GLM-5.2 59.7 -> 59.8, GLM-5.3-Flash 54.0 -> 52.9,
MiniMax M3.1 Flash 50.9 -> 47.7, Claude Fable 5.2 84.4 -> 84.5, Qwen3.8 Max
64.1 -> 64.8, Qwen3.8-27B 72.2 -> 73.9 (19 moved, 21 identical).

Four index scores have been **withdrawn by the board** (Gemma 4 31B,
Qwen3.7 Plus, Nemotron 3 Super, GPT-6.1 Luna - three of those are lineage
estimates). Their Dec 13 values stay in `data/models.json` so no model is left
without any score; the withdrawal is recorded here instead.

The Dec 13 index figures for GPT-6.3 Astra (88.8) and GPT-6.2 Astra (83.9)
quoted in the table above are no longer the board values; the current ones are
90.3 and 81.8.

## Sources (all retrieved December 13, 2026)

- Vibe Coding Index / cost-per-solved rankings: <https://llmbenchmark.ai/rankings/vibe-coding>, <https://llmbenchmark.ai/best/cheapest-working-answer>, <https://llmbenchmark.ai/benchmarks/swe-bench-verified>
- SWE-bench Verified official: <https://www.swebench.com/verified.html>, Kaggle mirror <https://www.kaggle.com/benchmarks/swe-bench/swe-bench-verified>; independent index <https://anotherwrapper.com/tools/llm-pricing/evals/swe-bench-verified>
- Terminal-Bench 4.1: <https://www.tbench.ai/>
- Kimi K3.1 Pro: <https://huggingface.co/moonshotai/Kimi-K3.1-Pro>, independent reads <https://danmanreal.com/tests/kimi-k3-1-pro-public-benchmarks>, <https://k31pro.novcog.us.com/benchmarks>
- Kimi Code plan models and retirement of K3: <https://www.kimi.com/code/docs/en/kimi-code/models>, <https://www.kimi.com/code/docs/en/kimi-code/membership>
- Grok 4.5: <https://ridgebench.com/models/grok-4.5> (Vals 86.6%), <https://benchmarks.company/models/grok-4-5>
- MiniMax M3: <https://www.minimax.io/blog/minimax-m3> (vendor), <https://benchmarks.company/models/minimax-m3>
- GLM-4.7-Flash: <https://huggingface.co/zai-org/GLM-4.7-Flash> (maker SWE-bench 59.2%)
- gpt-oss-120b: <https://arxiv.org/html/2508.10925> (maker SWE-bench 62.4%)
- MiMo-V2.5 retirement: <https://llmbenchmark.ai/models/xiaomi-mimo-v2-5>; scores <https://fluxevia.com/models/mimo-v2-5>, <https://www.gradually.ai/en/llm-comparison/mimo-v2.5-vs-mimo-v2.5-pro/>
- Hy3 / Hy4: <https://huggingface.co/tencent/Hy3>, <https://models.opencode.ai/models/tencent/hy3/>
- Flash pass (2026-12-15): MiniMax M3.1 Flash <https://trustthebench.com/models/minimax-m3-1-flash>, <https://llmbenchmark.ai/launches/minimax-minimax-m3-1-flash>; MiMo-V2.6-Flash <https://www.benchmarkalmanac.com/models/mimo-v2-6-flash/>, <https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Flash-RL/raw/main/README.md>; Qwen3.8 Flash <https://spezia.ai/models/qwen3.8-flash>, <https://llmbenchmark.ai/models/qwen3-8-flash>; Step 3.7 Flash <https://static.stepfun.com/blog/step-3.7-flash/>; Hy4 flash <https://github.com/Tencent-Hunyuan/Hy4-Flash> (pretraining comparison with DeepSeek-V4-flash), <https://dataconomy.com/ai-models/tencent-hy4-flash/>
- DeepSeek V4.1 Flash-1017: <https://modelspike.com/model/deepseek/deepseek-v4-1-flash>, <https://spec-kitty.ai/blog/benchmarking-open-weight-models-swe-bench>
- Copilot Fusion plans/effort: <https://docs.github.com/en/copilot/concepts/models/copilot-fusion>, <https://blog.github.com/ai-and-ml/copilot-fusion-1-among-coding-agents-at-one-third-the-cost/>, independent check <https://sxz.io/github-copilot-fusion-first-on-coding-agent-index-1-5-point-lead-terminal-bench-max-not-on-pro/>
- BytePlus ModelArk lineup (saved page in this repo): [docs/Subscription overview _ ModelArk _ BytePlus.html](../Subscription%20overview%20_%20ModelArk%20_%20BytePlus.html)
- Charm Hyper catalog: live `/v1/models` probe via agent-browser 2026-12-13 (24 models
  incl. Kimi K3.1 Pro and GLM-5.4; Kimi K2.7 Code / GLM-5.2-era listings from
  November trackers are gone), <https://hyper.charm.land/docs/models>,
  <https://tokenplans.dev/changelog/2026-11-15-hyper--models/>
- Ollama Cloud catalog: <https://ollama.com/pricing> model-pricing table
  (browser-retrieved 2026-12-13): DeepSeek V4 Pro / V4.1 Flash, GLM-5.2/5.3/
  5.3-Flash/5.4, Kimi K3.1 Pro / K3 / K2.7 Code / K2.6, MiniMax M3 / M3.1
  Flash, Hy4, MiMo-V2.6, Nemotron 3, gpt-oss, Muse Spark Open, Mistral
  Large 4; Pro = $60 usage credits/mo metered at those prices
- DevPass: <https://devpass.llmgateway.io/pricing> (browser-retrieved
  2026-12-13): "All 100+ models - Claude, GPT-5, Gemini, GLM, Qwen";
  versions not pinned; frontier fair-use capped at 10% of credits/week
- Featherless: <https://featherless.ai/models> (browser-retrieved
  2026-12-13): 55k+ open-weight catalog; the $25 Chat tier is the consumer
  tier (small models, 32K context, 4 concurrent units)
- Regolo full model list (supplied by the user 2026-12-13 from
  <https://regolo.ai/pricing/#token-multipliers>): 12 models included on
  Core/Boost/Pro/Scale - apertus-70b, brick-v1-beta, deepseek-v4.1-flash,
  gemma4-31b, glm5.2, glm5.3, gpt-oss-120b, gpt-oss-20b,
  mistral-small-4-119b, qwen3.5-122b, qwen3.5-9b, qwen3.8-27b. Scored ones:
  Qwen3.8-27B (72.2), GLM-5.3 (65.7), GLM-5.2 (59.7), DeepSeek V4.1 Flash
  (50.3), gpt-oss-120b, Gemma 4 31B (21.9)
- Awan LLM: <https://www.awanllm.com/models> (retrieved 2026-12-13) - the
  small pool is Llama 3.1 8B class, the large pool is Llama 3.1 70B. Older
  generation, so Awan's very large request quotas buy little coding
  capability
- StepFun Token Plan lineup: <https://platform.stepfun.ai/docs/en/guides/models/overview>
  (retrieved 2026-12-13) - Step 5 (step-5, 1M context agentic flagship),
  Step 5 Preview, Step 3.7 Flash. No independent coding benchmark yet
- Standard Compute (user finding 2026-12-13): metered at API list prices with
  no subscription discount, so it is a pay-as-you-go wallet rather than a
  discounted coding plan

Caveat: Aider polyglot mirrors are stale in December 2026 (still led by GPT-5
from Aug 2025), so they were not used. Benchmark scores say nothing about
latency, privacy, or tool compatibility.
