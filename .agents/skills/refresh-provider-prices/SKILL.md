---
name: refresh-provider-prices
description: >-
  Refresh every AI provider's plans, prices and model lineups from their
  source URLs with deterministic per-provider pull scripts, then review diffs
  and regenerate data, reports and the wizard.
license: MIT
compatibility: Python 3.12+, this calculate-ai-cost repository
metadata:
  repo: https://github.com/peterwwillis/calculate-ai-cost
  agent-skills: https://agentskills.io/specification
  category: pricing-calculation
---

## What I do

Run one deterministic script per provider and use an agent only where the
script cannot finish:

1. Run `scripts/refresh_providers.py` to execute
   `providers/<provider-id>/pull.py` scripts.
2. Advance `retrieved` dates when a provider is `unchanged`.
3. Fix or create pull scripts for providers that are `needs_review`,
   `error` or `no_script`, using `scripts/provider_pull.py` and the existing
   web-fetch skills (HTTP, r.jina.ai, hidden-Xvfb `agent-browser`).
4. Apply reviewed data edits, run `make` and `make test`, and commit.

`data/` remains the only source of truth. Pull scripts observe and compare;
they never invent numbers. Only subscription products are tracked as plans
(see `docs/adrs/0001-subscription-plans-only.md`).

## Step 1: run the programmatic refresh

```bash
python3 scripts/refresh_providers.py                    # stale providers only
python3 scripts/refresh_providers.py --all              # every provider
python3 scripts/refresh_providers.py --provider awan    # one provider
python3 scripts/refresh_providers.py --all --json ~/.cache/tmp/providers-$PI_SESSION_ID.json
```

Status meanings:

- `unchanged`: facts match `data/`; safe to advance the date.
- `changed`: `diffs` lists the changed paths and observed values.
- `needs_review`: blocked page, parser drift, or ambiguous fact.
- `no_script`: no `providers/<id>/pull.py` yet.
- `error`: script crashed, timed out, or printed invalid JSON.

For unchanged providers, advance the date and regenerate:

```bash
python3 scripts/refresh_providers.py --provider awan --update-dates
make
```

## Step 2: handle changed providers

For each `changed` provider:

1. Inspect `diffs` and `observed` from the pull result. Confirm the observed
   value against the source URL.
2. Update the matching field in `data/plans.json` (or `data/models.json` for a
   model addition) with `edit`/`write`, and update the provider's `retrieved`
   date in `data/providers.json`.
3. Run `python3 providers/<id>/pull.py` again; it must say `unchanged`.
4. Never silently change a plan name, drop a model, or add a PAYG-only
   provider as a plan (ADR 0001).

## Step 3: create or repair a pull.py

Use this for `no_script`, `needs_review` or `error`. Read
`providers/README.md` first and copy the shape of `providers/awan/pull.py`.

1. Read the source URL from `data/providers.json`.
2. Determine the fetch method by probing cheapest first:
   - `http` (static HTML)
   - `jina` / `jina-html` (Cloudflare wall; rung 4 of
     `global-web-fetch-instructions`)
   - `browser` (JS app or click/scroll needed; `provider_pull.browser_get`
     starts its own hidden Xvfb display, so no window opens on the desktop)
3. Record the smallest working chain in `pull.py`, e.g.
   `FETCH_CHAIN = ("http", "jina", "browser")  # verified 2026-12-19`.
4. Parse deterministically into normalized facts:
   - plan fields: `name`, `cost`, `quota_basis`, `estimate`, `lineup`,
     `lineup_complete`, `lineup_uncounted`
   - row fields: `variant`/`model_id` plus quota fields such as
     `limit_daily`, `limit_per_5h`, `limit_monthly`, `benchmark_value_usd`
   Compare with `provider_pull.compare_plans(provider_id, observed)`.
5. If the page does not state a fact clearly, emit `needs_review` with a note
   instead of guessing.
6. Add an offline parser test and small fixture in
   `providers/<id>/fixtures/`, mirroring the Awan test in
   `scripts/test_provider_pull.py`.
7. Run `python3 providers/<id>/pull.py` and `python3 scripts/refresh_providers.py --provider <id>`.

## Step 4: review and commit

```bash
make            # regenerate CSV, reports, wizard/data.js and doc tables
make test       # data invariants, docs and unit tests
git diff        # check only the expected data/report changes
```

Add `make test-browser` when wizard rendering changed. Commit the data change
with its generated files in one commit, explaining what the provider page now
says and why.

## Running several providers in parallel

When many providers lack pull scripts, spawn one subagent per provider. Give
each subagent: the provider id, source URL, `providers/README.md`,
`scripts/provider_pull.py`, and the instruction to work only in
`providers/<id>/` plus a small test entry. The parent applies the data edits,
runs `make`/`make test`, and commits so generated files never race.
