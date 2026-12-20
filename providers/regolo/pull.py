#!/usr/bin/env python3
"""Pull Regolo subscription prices and daily allowance units.

The pricing page is static HTML; prices are published in EUR per month and
the daily allowance in millions of tokens. Run directly:
python3 providers/regolo/pull.py
"""

import os
import re
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS_DIR = os.path.join(ROOT_DIR, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import catalog
import provider_pull as pp

PROVIDER = "regolo"
FETCH_CHAIN = ("http",)  # verified 2026-12-20: static HTML, no bot wall

PLAN_IDS = {
    "Core": "regolo-core",
    "Boost": "regolo-boost",
    "Pro": "regolo-pro",
    "Scale": "regolo-scale",
}


def _model_id(page_name):
    """Map a page model name onto a data model id by normalised name."""
    key = catalog.norm(page_name)
    for model in catalog.models():
        if key == catalog.norm(model["id"]) or key == catalog.norm(model["name"]):
            return model["id"]
    raise ValueError(f"unknown model, add it to data/models.json: {page_name}")


def parse(source):
    """Parse the Regolo pricing page into observed plan facts."""
    text = pp.html_to_text(source)
    cards = {}
    pattern = re.compile(
        r"\b(Core|Boost|Pro|Scale) Plan\b.{0,400}?€([\d.,]+)\s*\*\s*per month"
        r".{0,300}?Tokens per day\s+([\d.,]+)\s+million", re.S)
    for match in pattern.finditer(text):
        cards[match.group(1)] = (match.group(2), match.group(3))
    if not cards:
        raise ValueError("plan cards not found on the page")

    start = text.find("Large Language Models")
    if start == -1:
        raise ValueError("model table not found on the page")
    models = [_model_id(name) for name, included in
              re.findall(r"([a-z0-9][a-z0-9.\-]+)\s+€[\d.]+\s+€[\d.]+\s+(Included|Not included)",
                         text[start:start + 2000])
              if included == "Included"]
    if not models:
        raise ValueError("no included models found on the page")

    plans = {}
    for label, (eur, daily_million) in cards.items():
        tokens_daily = int(float(daily_million.replace(",", "")) * 1_000_000)
        plans[PLAN_IDS[label]] = {
            "cost_eur": float(eur.replace(",", "")),
            "rows": [{"model_id": model_id, "tokens_daily": tokens_daily}
                     for model_id in models],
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
