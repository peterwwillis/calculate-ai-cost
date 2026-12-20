# Changelog

## 2026-12-20

- Sort the rows of the ranking reports by price, lowest first, so the cheapest option is at the top of the sheet. Value ranks in `Rank` and `Rank in Model` stay as they were; only the row order changed.
- In `model_value_ranking.csv`, rows are now globally ordered by cost per request, unpriced rows follow by monthly cost, and free offerings show `0.000000` instead of a blank price.
