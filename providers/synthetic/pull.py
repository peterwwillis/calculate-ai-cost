#!/usr/bin/env python3
"""Pull Synthetic plan prices and per-model token allowances.

The pricing page is a Next.js app: the server HTML embeds the plan/token data
as one escaped JSON payload, so plain http works. Run directly:
python3 providers/synthetic/pull.py
"""

import json
import os
import re
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS_DIR = os.path.join(ROOT_DIR, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import catalog
import provider_pull as pp

PROVIDER = "synthetic"
FETCH_CHAIN = ("http",)  # verified 2026-12-20: server HTML carries the data

PLANS = {
    "Go": ("synthetic-go", "go"),
    "Standard": ("synthetic-standard", "standard"),
    "Big": ("synthetic-big", "big"),
}


def _models_payload(html_text):
    """The escaped models array inside the Next.js flight payload."""
    marker = '\\"models\\":['
    start = html_text.find(marker)
    if start == -1:
        raise ValueError("models payload not found in page")
    start += len('\\"models\\":')
    depth = 0
    for index in range(start, len(html_text)):
        char = html_text[index]
        if char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                raw = html_text[start:index + 1].replace('\\"', '"')
                return json.loads(raw)
    raise ValueError("models payload is not closed")


def _model_id(provider_model_name):
    """Map a provider model name (author/slug) onto a data model id."""
    key = catalog.norm(provider_model_name)
    for model in catalog.models():
        keys = {catalog.norm(model["id"]), catalog.norm(model["name"])}
        keys.update(catalog.norm(alias) for alias in model.get("aliases", []))
        if key in keys:
            return model["id"]
    raise ValueError(f"unknown model, add it to data/models.json: "
                     f"{provider_model_name}")


def parse(source):
    """Parse the Synthetic pricing page into observed plan facts."""
    text = pp.html_to_text(source)
    costs = {}
    for match in re.finditer(r"\b(Go|Standard|Big|Bigger)\s*\$\s*([\d,]+)\s*/month",
                             text):
        label = match.group(1)
        if label not in costs:
            costs[label] = float(match.group(2).replace(",", ""))

    plans = {}
    models = _models_payload(source)
    for label, (plan_id, plan_key) in PLANS.items():
        if label not in costs:
            raise ValueError(f"plan price not found: {label}")
        rows = []
        lineup = []
        for model in models:
            model_id = _model_id(model["name"])
            lineup.append(model_id)
            rows.append({
                "model_id": model_id,
                "tokens_monthly": model["tokensByPlan"][plan_key],
            })
        plans[plan_id] = {
            "cost": costs[label],
            "lineup": lineup,
            "rows": rows,
        }
    return {"plans": plans}


def main():
    url = pp.source_url(PROVIDER)
    try:
        body, fetcher = pp.fetch_page(url, PROVIDER, FETCH_CHAIN)
        observed = parse(body)
    except (pp.FetchError, ValueError) as exc:
        pp.emit(pp.result_payload(
            PROVIDER, "needs_review", notes=str(exc)))
        return
    diffs = pp.compare_plans(PROVIDER, observed)
    status = "changed" if diffs else "unchanged"
    pp.emit(pp.result_payload(
        PROVIDER, status, fetcher=fetcher, diffs=diffs,
        observed=observed))


if __name__ == "__main__":
    main()
