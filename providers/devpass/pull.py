#!/usr/bin/env python3
"""Pull DevPass plan prices and their included model-usage value.

The pricing page is static HTML and its FAQ states each tier's price and
monthly usage allowance, so plain http works.
Run directly: python3 providers/devpass/pull.py
"""

import os
import re
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS_DIR = os.path.join(ROOT_DIR, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import provider_pull as pp

PROVIDER = "devpass"
FETCH_CHAIN = ("http",)  # verified 2026-12-20: static HTML, no bot wall

PLAN_IDS = {
    "Lite": "devpass-lite",
    "Pro": "devpass-pro",
    "Max": "devpass-max",
}


def parse(source):
    """Parse the DevPass pricing page into observed plan facts."""
    text = pp.html_to_text(source)
    offers = {}
    pattern = re.compile(
        r"\b(Lite|Pro|Max)\s+—\s+\$\s*([\d,]+)\s*/mo:\s*\$\s*([\d,]+)\s+in monthly model usage")
    for match in pattern.finditer(text):
        offers[match.group(1)] = (
            float(match.group(2).replace(",", "")),
            float(match.group(3).replace(",", "")),
        )
    plans = {}
    for label, (plan_id) in PLAN_IDS.items():
        if label not in offers:
            raise ValueError(f"plan not found on the page: {label}")
        cost, usage = offers[label]
        plans[plan_id] = {"cost": cost, "rows": [{"benchmark_value_usd": usage}]}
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
