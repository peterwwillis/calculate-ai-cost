# providers/ - one deterministic pull script per provider

Each directory holds the programmatic refresh routine for one provider in
`data/providers.json`:

```text
providers/<provider-id>/
  pull.py       # fetch + parse + compare with data/, print one JSON result
  fixtures/     # optional saved samples for offline parser tests
```

`data/` stays the single source of truth. A `pull.py` only observes a page
and compares it with `data/`; it never invents a value or silently rewrites a
plan. Subscription scope is defined in
[ADR 0001](../docs/adrs/0001-subscription-plans-only.md).

## Contract

`pull.py` uses `scripts/provider_pull.py` and prints one JSON object:

```json
{
  "provider": "awan",
  "status": "unchanged",
  "source": "https://awanllm.com/pricing",
  "retrieved": "2026-12-19",
  "fetcher": "http",
  "diffs": [],
  "observed": {"plans": {}},
  "notes": ""
}
```

Statuses:

- `unchanged`: fetched and parsed facts match `data/` (the runner can advance
  the provider `retrieved` date).
- `changed`: parsed facts differ from `data/`; `diffs` lists each path with
  current and observed values.
- `needs_review`: page blocked, parser found an unexpected shape, or a fact is
  ambiguous. An agent or human must inspect it.

## Fetch modes

`provider_pull.fetch_page(url, provider_id, chain)` tries modes in order:

| Mode | What it does |
| :--- | :--- |
| `http` | Plain HTTP GET with a normal browser User-Agent. Fast; use it when the page is static. |
| `jina` | Markdown through `https://r.jina.ai/<url>`; use for Cloudflare-walled pages. |
| `jina-html` | Rendered HTML through the reader; needed for embedded JSON-LD/data. |
| `browser` | Headed Chrome through `agent-browser` on its **own hidden Xvfb display** (`:9` up), never the user's desktop. |

When creating a `pull.py`, probe the modes from cheapest to most expensive
(`http` -> `jina`/`jina-html` -> `browser`) and record the smallest working
chain in `FETCH_CHAIN` with a comment saying when it was verified. The
browser mode follows `global-web-fetch-instructions.md` section 0: hidden
display, `agent-browser close --all`, cleanup. It must stay programmatic.

## Adding a pull script

1. Read the provider's `source` URL from `data/providers.json`.
2. Probe the fetch modes and choose `FETCH_CHAIN`.
3. Write `providers/<provider-id>/pull.py` using `provider_pull`. Return only
   the facts the page states; omit fields the page does not publish.
4. Compare with `provider_pull.compare_plans(provider_id, observed)`.
5. Add an offline parser test in `scripts/test_provider_pull.py` with a small
   fixture under `providers/<provider-id>/fixtures/`.
6. Run `python3 providers/<provider-id>/pull.py`, then
   `python3 scripts/refresh_providers.py --provider <provider-id>`.

See `providers/awan/pull.py` for a complete static-HTML example, and
`.agents/skills/refresh-provider-prices/SKILL.md` for the orchestrated
workflow.
