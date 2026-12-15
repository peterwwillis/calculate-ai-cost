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
- Generation-time data gaps (missing benchmarks, unpublished lineups, stale
  providers) are shown in a banner **above** the results, with a count and an
  expandable list. [test: warning_banner]

## 2. Filtering

- **Budget**: a plan whose `cost` exceeds the budget is hidden. Free plans
  (cost 0) always pass any budget. [test: budget_filter]
- **Model families / picks**: selecting a family puts all its models in use;
  a plan with **no** model meeting the picks is excluded from ranking and
  listed under "Not ranked". [test: family_filter]
- **Strength floor**: a plan only ranks when it offers a model whose coding
  index meets the chosen tier. Plans whose best model is below the floor move
  to "Not ranked" with the reason "no coding benchmark for its models" only
  when they have no scored model at all; otherwise they are hidden by the
  strength filter. [test: strength_filter]
- **Flash toggle**: "strong flash model" requires "flash" **in the model's
  name** plus a strong-tier score. A plan with no flash-named model in its
  lineup cannot rank while the toggle is on. [test: flash_toggle]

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
  best coding index); only plans with both a finite rate and a scored model
  rank. [test: default_sort_is_overall]
- Each sort option ranks strictly by its metric: price ascending; capacity,
  tokens-per-$, strength descending. [test: each_sort_orders_by_its_metric]
- Near-ties: when a cheaper plan is within the same-deal window of the plan
  above (50¢/month for tokens-per-$, 1% for overall), it is promoted above
  the more expensive one. [test: cheaper_tie_promoted]
- Plans that cannot rank under the active metric appear in a "Not ranked"
  block with a human reason. [test: not_ranked_block]

## 4. Explanations

- Each ranked card states why it holds its position: the metric value and its
  neighbours ("ahead of X (…)", "behind Y (…)"). [test: position_reasons]
- If a plan's allowance and best index come from **different models**, the
  card says so. [test: split_supply_note]
- If the allowance comes from a model with **no coding score**, the card says
  so. [test: unscored_supply_warning]

## 5. State and URL

- Every filter state is mirrored to the URL hash (budget `c=`, families `f=`,
  picks `i=`, strength `s=`, flash `fl=`, min capacity `m=`, published-only
  `p=`, sort `o=`) and restored from it on load. [test: url_hash_roundtrip]
- Reset restores the default state and clears the hash. [test: reset]

## 6. Presentation invariants

- Dark theme only; the data-gap banner uses the page's own tokens and stays
  readable. [test: warning_banner_styling]
- Model chips display tokens with M/B suffixes, the flash badge only on
  flash-named models, and the coding index. [test: model_chips]

## Running the tests

```bash
cd scripts && python -m unittest test_wizard_browser -v
```

Requires `agent-browser` (Chrome) on PATH. The suite launches one browser
session, opens `file://…/wizard/index.html`, and drives it through the same
interactions a user would. Without a browser the suite fails loudly — it is
never silently skipped.
