# Changelog

## 2026-12-24

- On the published GitHub Pages site, the `<details>` sections of `README.md` showed their markdown as literal text, because the Jekyll kramdown renderer does not parse markdown inside a block HTML tag unless the tag has `markdown="1"`. Added `markdown="1"` to all six `<details>` tags, which GitHub's own README view ignores, so both renderers now show lists, tables, headings and code blocks inside those sections. Also replaced the stray `\le` in the strong-flash section with `≤`.

## 2026-12-20

- Sort the rows of the ranking reports by price, lowest first, so the cheapest option is at the top of the sheet. Value ranks in `Rank` and `Rank in Model` stay as they were; only the row order changed.
- In `model_value_ranking.csv`, rows are now globally ordered by cost per request, unpriced rows follow by monthly cost, and free offerings show `0.000000` instead of a blank price.
