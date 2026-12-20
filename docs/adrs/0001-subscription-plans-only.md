# ADR 0001: Track subscription plans only

- Status: Accepted
- Date: 2026-12-19

## Context

This repository compares AI **subscription plans** with API pay-per-use
pricing. Every entry in `plans` in `data/plans.json` is a recurring product
with a monthly cost, a published allowance or a variable-usage subscription
tier.

A provider that sells only prepaid pay-as-you-go API credits has no
subscription plan to compare. Adding one anyway (the former
`routing-run-basic` row, cost $0, `variable_usage`) made a PAYG API provider
look like a free subscription plan in the wizard's Free budget and in the
report tables.

## Decision

- `plans` in `data/plans.json` lists subscription products only.
- Prepaid/PAYG-only API providers are not added as plans, and are not listed
  in `data/providers.json` unless an API offer row uses them.
- Hand-maintained direct API price rows stay in `api_offers`; they are API
  rows, never subscription plans.
- When a tracked provider moves to PAYG-only pricing, remove its plan row
  instead of keeping a $0 placeholder.
- routing.run was removed on 2026-12-19: its page has no Basic or monthly
  plan, only prepaid PAYG credits from $5.

## Consequences

- The wizard's Free budget lists free subscription plans, not PAYG providers.
- Subscription reports and tables no longer include routing.run.
- `scripts/test_catalog.py` and the audit still validate every remaining plan.
- See `data/README.md` ("Rules") and the `add-pricing-provider` project skill
  for the working instruction.
