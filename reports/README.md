# Decision Reports

Small CSVs derived from
[subscription_vs_api_comparison.csv](../subscription_vs_api_comparison.csv) by
`scripts/make_reports.py` (`make reports`). The main README explains what each
report answers under [Decision Reports](../README.md#decision-reports).

Every CSV in this directory is published as-is, so click a link below to
download it.

<!-- BEGIN GENERATED: report-downloads -->

| Report | Question it answers |
| :--- | :--- |
| [coding_subscription_picks.csv](./coding_subscription_picks.csv) | Two coding plan suggestions within a $50/month budget (inclusive): one built on the best flash coding models, one on the strongest coding models? |
| [model_coding_leaderboard.csv](./model_coding_leaderboard.csv) | Every model on every subscription up to $50/month (inclusive) with its measured coding score, evidence grade, and tier? |
| [coding_plan_value.csv](./coding_plan_value.csv) | For each provider, which tier is the best value per dollar - and does a bigger tier buy more capacity at a *worse* rate? |
| [budget_tiers.csv](./budget_tiers.csv) | Best options at fixed $0-$200 monthly budgets? |
| [subscription_value_ranking.csv](./subscription_value_ranking.csv) | Which paid plan gives the most benchmark tokens per dollar? |
| [subscription_worst_case_ranking.csv](./subscription_worst_case_ranking.csv) | Same, under the conservative 50%-cache scenario? |
| [model_value_ranking.csv](./model_value_ranking.csv) | For each model, which plan or API offers the best rate? |
| [subscription_vs_api_break_even.csv](./subscription_vs_api_break_even.csv) | At what monthly usage does a subscription beat same-model API pay-per-use? |
| [best_case_ranking.csv](./best_case_ranking.csv) | Best-case cost per request (API with 100% cache hits vs fixed subscription quotas)? |
| [rate_limit_bottlenecks.csv](./rate_limit_bottlenecks.csv) | Which quota window (5-hour/weekly/monthly/daily) binds each plan? |
| [data_gaps.csv](./data_gaps.csv) | Which facts are missing (price, benchmark, rate limit, lineup) and why no public source has them? |
| [data_freshness.csv](./data_freshness.csv) | How old is each provider's pricing data, and which providers are stale? |

<!-- END GENERATED: report-downloads -->

These files are generated: edit `data/` and run `make`, never edit a CSV by
hand. `data_gaps.csv` comes from `scripts/audit.py` (run by every `make`
step); the rest come from `scripts/make_reports.py`.
