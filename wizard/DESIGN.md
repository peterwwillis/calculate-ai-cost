# Subscription picker — design contract

What `wizard/index.html` must do, and what its tests check. The tests in
`scripts/test_wizard_browser.py` load this page in a real browser (Chrome via
agent-browser) and assert these behaviors against the rendered DOM. If a
change breaks one of these, the test fails with the DESIGN.md section named.

## 1. The data contract

- The page reads `window.WIZARD_DATA` from `wizard/data.js` — no `fetch()`, so
  it works from `file://` with no web server. [test: page_loads_and_renders]
- Capacities are shown in **tokens per month**, converted once at load from
  the payload's benchmark requests by multiplying by
  `benchmarkRequestTokens`. No display surface may show a raw request count.
  [tests: capacities_are_tokens, no_raw_request_display]
- The tier floors in the legend come from the payload, not hardcoded text.
  [test: legend_matches_payload]
- The benchmark categories, their tier floors and their tier rules all come
  from the payload (`categories`, `generic`); each model carries `scores` and
  `tiers` per category id. [test: legend_matches_payload]
- Generation-time data gaps (missing benchmarks, unpublished lineups, stale
  providers) are shown in a banner **above** the results, with a count and an
  expandable list. [test: warning_banner]

## 2. Filtering

- **Benchmark categories** (step 1, above the budget): the chips are `Generic`
  plus every category in the payload (Coding, Reasoning, Math, Knowledge,
  Agentic & tool use). Any number can be picked; clicking `Generic` clears the
  selection. **With none picked the wizard uses the generic score** (the mean
  of a model's standardised category scores, discounted when few categories
  back it). A model's score in a selection of one category is that category's
  score; in a selection of several it is the mean of the model's standard
  scores (coding included, on the same standard scale), discounted by the
  share of the selected categories the model has. A category it has no score
  for is skipped, never counted as zero. Each category score is computed in
  `scripts/catalog.py` from standardised benchmark scores (so an easy and a
  hard benchmark count equally, and one benchmark alone cannot lead a
  category). A model reaches a tier when it reaches it in **any** selected
  category. [tests: category_selector, category_changes_ranking,
  several_categories_discount_missing_scores]
- **Budget**: a plan whose `cost` exceeds the budget is hidden. Free plans
  (cost 0) always pass any budget. Under the **Free** budget, a plan that
  includes free models (`freeModels`, from `lineup_uncounted` in
  `data/plans.json`) also passes, and its card names those free models
  (for example OpenCode Go's four free models). [tests: budget_filter,
  free_budget_lists_plans_with_free_models]
- **Model families / picks**: selecting a family puts all its models in use;
  a plan with **no** model meeting the picks is excluded from ranking and
  listed under "Not ranked". [test: family_filter]
- **Strength floor**: a plan only ranks when it offers a model that reaches
  the chosen tier in the selected benchmark categories. Plans whose best model
  is below the floor move to "Not ranked" with the reason "no <category>
  benchmark for its models" only when they have no scored model at all;
  otherwise they are hidden by the strength filter. [test: strength_filter]
- **Flash toggle**: "strong flash model" requires "flash" **in the model's
  name** plus a strong-tier score in the selected categories. A plan with no
  flash-named model in its lineup cannot rank while the toggle is on.
  [test: flash_toggle]

  Two classes are easy to confuse, and the toggle means only the second:
  *cheap fast small* is a price class (output at or under $1.50/Mtok) that
  includes Claude Haiku 5.5, the GPT Luna tiers and gpt-oss-120b - real
  models, but most score capable tier or below. A *strong flash* model
  performs very well while staying cheap and fast: flash-named AND strong
  tier (measured, or an explicitly marked lineage estimate). The Haiku class
  fails the performance half, not the price half, so it stays out - which is
  the point of the toggle.
- **Published only**: hides plans whose capacity is an estimate.
  [test: published_only]
- **Minimum capacity**: hides plans whose displayed capacity is below the
  chosen threshold (in tokens). [test: min_capacity]

## 3. Ranking and sorting

- Default sort is **best overall** = √(normalized tokens-per-$ × normalized
  best score in the active benchmark profile); only plans with both a finite
  rate and a scored model rank. [test: default_sort_is_overall]
- Each sort option ranks strictly by its metric: price ascending; capacity,
  tokens-per-$, strength descending. [test: each_sort_orders_by_its_metric]
- Near-ties: when a cheaper plan is within the same-deal window of the plan
  above (50¢/month for tokens-per-$, 1% for overall), it is promoted above
  the more expensive one. [test: cheaper_tie_promoted]
- Plans that cannot rank under the active metric appear in a "Not ranked"
  block with a human reason. [test: not_ranked_block]
- When **no** plan can be ranked, the matching plans are shown as cards in the
  main list instead — cheapest first, each card stating why it has no rank. A
  filter that matches plans never shows an empty list (the Free budget used to
  show nothing at all). [test: empty_ranked_shows_plans]
- When **every matching plan is free or includes free models** (the Free
  budget), all of them are shown as cards — the ranked ones first, then the
  rest with their reason — instead of hiding half of them in a collapsed
  "Not ranked" block.
  [test: free_budget_lists_every_free_plan_as_a_card]

## 4. Explanations

- Each ranked card states why it holds its position: the metric value and its
  neighbours ("ahead of X (…)", "behind Y (…)"). [test: position_reasons]
- If a plan's allowance and best score come from **different models**, the
  card says so. [test: split_supply_note]
- If the allowance comes from a model with **no score in the active
  categories**, the card says so. [test: unscored_supply_warning]

## 5. State and URL

- Every filter state is mirrored to the URL hash (budget `c=`, families `f=`,
  picks `i=`, strength `s=`, flash `fl=`, min capacity `m=`, published-only
  `p=`, sort `o=`, benchmark categories `b=`) and restored from it on load.
  [test: url_hash_roundtrip]
- Reset restores the default state and clears the hash. [test: reset]

## 6. Presentation invariants

- Dark theme only; the data-gap banner uses the page's own tokens and stays
  readable. [test: warning_banner_styling]
- Model chips display tokens with M/B suffixes, the flash badge only on
  flash-named models, and the active benchmark score. [test: model_chips]

## 7. Explaining the method

- A **collapsed** box (`#how-it-works`, "How this picker scores and sorts")
  above the controls explains the category scores (standardised benchmarks,
  tiers, generic score), the filters and the sorts. Its numbers come from the
  payload (`scale`, `floors`, the coding legend, `benchmarkRequestTokens`), and
  it links the authoritative repository:
  <https://github.com/peterwwillis/calculate-ai-cost>.
  [test: how_it_works_box]

## Running the tests

```bash
cd scripts && python -m unittest test_wizard_browser -v
```

Requires `agent-browser` (Chrome) and `Xvfb` on PATH. The suite launches one browser
session, opens `file://…/wizard/index.html`, and drives it through the same
interactions a user would. It starts its **own hidden Xvfb display** (picked free
from `:9` up) and passes that `DISPLAY` to every `agent-browser` call, so no browser
window ever opens on the user's desktop — inheriting the caller's `DISPLAY` (`:0`)
was a real defect. Without a browser or Xvfb the suite fails loudly — it is never
silently skipped.
