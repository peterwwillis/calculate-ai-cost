# Benchmark categories for the subscription picker (December 2026)

The picker wizard (`wizard/`) judges model strength on one or more **benchmark
categories**. This file records where those scores come from, what the source
licences allow, and what was deliberately left out.

Retrieved **2026-12-19**. Scores go stale fast; re-verify before relying on them.

## 1. The categories and what feeds them

A model's score in a category comes from `scripts/catalog.py`. Each benchmark
is **standardised** against the models this repo tracks (z = (score − mean) ÷ sd)
so an easy benchmark and a hard one count the same. A model's category score is
the mean of its z-scores on that category's benchmarks, discounted when few
benchmarks back it (factor √(n ÷ (n+1))), mapped to 0–100 as `50 + 15 × z`.
Without this, a model measured on only GPQA Diamond (easy, high) outranked one
measured on GPQA Diamond and SimpleQA Verified both. A benchmark the model was
never run on is skipped, never counted as zero. The **generic score** (used
when no category is picked) is the mean of the model's standardised category
scores - the coding index standardised the same way - discounted by how many
categories back it (√(n ÷ (n+1))). Without that discount a model with only a
coding score (DeepSeek V4.1 Flash 1214) outranked models measured in all five
categories and put OpenCode Go above ChatGPT under the strongest-model sort.

When **several categories are selected** in the picker, a model's score is the
mean of its standard scores for them (coding standardised with the rest, so the
raw coding index's 0–100 scale cannot outweigh a standardised category),
discounted by the share of the selected categories the model actually has:
× √(present ÷ selected). Without that, OpenCode Go's Kimi K3.1 Pro (coding score
only) sat above ChatGPT in a Coding + Knowledge selection.

| Category | Benchmarks (all in `data/assumptions.json` → `benchmark_categories.benchmarks`) | Models scored |
| :--- | :--- | ---: |
| Coding | the repo's existing `coding_index` (Vibe Coding Index) + the SWE-bench Verified / Terminal-Bench tier rule in `coding_tiers` | 44 / 78 |
| Reasoning | DTBench, LMCA, Chess Puzzles, Mystery Game Puzzles, SimpleBench, ARC-AGI-2 | 56 / 78 |
| Math | OTIS Mock AIME 2024-2025, FrontierMath Tiers 1-3 (v2), FrontierMath Tier 4 (v2), ProofBench | 58 / 78 |
| Knowledge | GPQA Diamond, SimpleQA Verified | 50 / 78 |
| Agentic & tool use | APEX-Agents, Blueprint-Bench 2, MazeBench v1.1 | 36 / 78 |
| Generic (no category picked) | mean of the model's category scores | 67 / 78 |

Per benchmark (models scored of 78): OTIS Mock AIME 49, GPQA Diamond 48, DTBench
42, LMCA 42, Chess Puzzles 41, SimpleQA Verified 39, Mystery Game Puzzles 38,
ProofBench 38, FrontierMath Tiers 1-3 37, APEX-Agents 35, FrontierMath Tier 4 34,
SimpleBench 31, ARC-AGI-2 27, Blueprint-Bench 2 20, MazeBench v1.1 18.

The tier floors (`frontier / strong / capable` = 62 / 53 / 46, shared by every
standardised category and the generic score) sit near the 15th / 30th / 55th
percentile of the tracked models, so a floor means the same thing in every
category. Coding keeps the three-measure rule in `coding_tiers`.

## 2. Sources and their terms

Every number above is a **published aggregate score** from an independent
evaluator or leaderboard. No lab marketing figure was used directly, nothing was
scraped from behind a login, and no ToS forbids reading these boards.

### Epoch AI benchmarking hub — the main source

- URL: <https://epoch.ai/benchmarks>
- Licence: **CC BY 4.0** — "Epoch AI's data is free to use, distribute, and
  reproduce provided the source and authors are credited under the Creative
  Commons Attribution license."
  (<https://epoch.ai/benchmarks/use-this-data#licensing>)
- Terms: no general ToS page; robots.txt allows the site except the CAPTCHA log
  viewer and the benchmark-problem pages (both avoided). Bulk export offered.
- Attribution required:
  > Epoch AI, 'Capabilities & benchmarking'. Published online at epoch.ai.
  > Retrieved from https://epoch.ai/benchmarks. Accessed 19 Dec 2026.
- Benchmarks **Epoch ran itself** (in this repo's data): GPQA Diamond, OTIS Mock
  AIME 2024-2025, FrontierMath Tiers 1-3 v2, FrontierMath Tier 4 v2, Chess
  Puzzles, Mystery Game Puzzles, SimpleQA Verified.
- Benchmarks **collected by Epoch from third-party leaderboards** — those keep
  their own licence, so credit the board as well: DTBench and LMCA
  (conceptualreasoning.ai), SimpleBench (simple-bench.com / lmcouncil.ai),
  ARC-AGI-2 (ARC Prize), ProofBench (Vals AI), APEX-Agents (Mercor),
  Blueprint-Bench 2 (Andon Labs), MazeBench v1.1 (mazebench.com).
- Variant choice: the effort setting Epoch's own Capability Index plots for that
  model (e.g. `max` for most Claude/OpenAI/GLM models, `high` for Gemini 4
  Argon); if missing on a benchmark, the highest effort available.

### Checked and usable, but not kept

| Source | Licence | Why not kept |
| :--- | :--- | :--- |
| HELM Capabilities (Stanford CRFM) — <https://crfm.stanford.edu/helm/capabilities/latest/> | Apache 2.0 (repo), public GCS JSON | Board frozen at v1.15.0 (2025-11-24): only 4 of 78 models appear |
| MathArena — <https://matharena.ai/> | MIT (code); HF outputs CC-BY-NC-SA (not copied) | best single table covers 15 of 78; rows flagged when a model postdates the competition |
| τ²-bench / τ³-bench — <https://taubench.com/> | MIT (code), robots.txt `Allow: /` | 7 of 78 models |
| BFCL V4 — <https://gorilla.cs.berkeley.edu/leaderboard.html> | Apache 2.0 (repo) | 1 of 78; board stale since 2026-04-12 |
| Vectara Hallucination Leaderboard — <https://github.com/vectara/hallucination-leaderboard> | Apache 2.0 (numbers), re-run restricted | 26 of 78, and it is a hallucination *rate*, not a capability score |
| SWE-bench official boards — <https://www.swebench.com/> | MIT (benchmark repo); leaderboard data repo has no LICENSE | 4–6 of 78; bash-only numbers are not comparable with the vendor full-scaffold `swe_verified` values |
| EvalPlus — <https://evalplus.github.io/leaderboard.html> | Apache 2.0 | Llama 3.1 8B only |
| BigCodeBench — <https://bigcode-bench.github.io/> | Apache 2.0 (benchmark repo) | Llama 3.1 only |

### Checked and rejected

| Source | Reason |
| :--- | :--- |
| Kagi LLM Benchmark — <https://help.kagi.com/kagi/ai/llm-benchmark.html> | Terms: "Only Kagi API products are licensed for commercial use… Frontend products… may only be used for non commercial purposes", and "Kagi does not grant you any intellectual property rights in the Services that are not specifically stated". No reuse licence. Ask Kagi first. |
| Lech Mazur leaderboards — <https://github.com/lechmazur> | Public scores but no LICENSE and no reuse statement. Do not copy prompts/questions/articles. |
| Noometry (noometry.com) | An aggregator; its terms do not grant reuse of its index. Used only as a pointer to the primary sources above; none of its scores are stored. |

## 3. How the data is maintained

1. `data/models.json` → each model's `benchmark.scores` holds the raw benchmark
   percentage per benchmark id. `data/assumptions.json` →
   `benchmark_categories` holds the categories, their benchmarks, tier floors and
   the Epoch attribution.
2. Refresh procedure: re-read the Epoch export
   (`https://epoch.ai/benchmarks/use-this-data`), update the scores in
   `data/models.json`, recheck the floors if the score distribution moved, then
   run `make` and `make test`. A model with no Epoch score simply keeps no entry.
3. The wizard reads `category_scores()` in `scripts/catalog.py`; nothing is
   recomputed in the page beyond averaging the selected categories.

## 4. Known gaps

- 11 of 78 models have no category score at all (e.g. Apertus 70B, Brick v1
  Beta, LongCat 2.5, Seed-Code): no independent board has measured them.
- Agentic coverage is the thinnest (36 of 78) because the field is young.
- A model's generic score is the mean of whatever categories it has, so a model
  scored in one category only carries that one number as its generic score.
