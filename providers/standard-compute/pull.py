#!/usr/bin/env python3
"""Pull Standard Compute individual plan prices.

The site publishes its plans as schema.org Offer records in JSON-LD, so plain
http works. Run directly: python3 providers/standard-compute/pull.py
"""

import json
import os
import re
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS_DIR = os.path.join(ROOT_DIR, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import provider_pull as pp

PROVIDER = "standard-compute"
FETCH_CHAIN = ("http",)  # verified 2026-12-20: static HTML with JSON-LD offers

PLAN_IDS = {
    "Starter": "standard-compute-starter",
    "Economy": "standard-compute-economy",
    "Standard": "standard-compute-standard",
    "Pro": "standard-compute-pro",
}


def _offers(source):
    """schema.org Offer records from the page's JSON-LD blocks."""
    offers = []
    pattern = re.compile(
        r"<\s*script[^>]*application/ld\+json[^>]*>(.*?)<\s*/\s*script>",
        re.S | re.I)
    for match in pattern.finditer(source):
        try:
            payload = json.loads(match.group(1))
        except ValueError:
            continue
        for record in payload if isinstance(payload, list) else [payload]:
            if isinstance(record, dict) and record.get("offers"):
                offers.extend(record["offers"])
    return offers


def parse(source):
    """Parse the Standard Compute pricing page into observed plan facts."""
    plans = {}
    for offer in _offers(source):
        if offer.get("category") != "Individual plan":
            continue
        name = offer.get("name", "")
        if name not in PLAN_IDS:
            raise ValueError(f"unknown plan tier on the page: {name}")
        plans[PLAN_IDS[name]] = {"cost": float(offer["price"])}
    if not plans:
        raise ValueError("no individual plan offers found in the page")
    return {"plans": plans}


def main():
    url = pp.source_url(PROVIDER)
    try:
        body, fetcher = pp.fetch_page(url, PROVIDER, FETCH_CHAIN)
        observed = parse(body)
    except (pp.FetchError, ValueError, KeyError) as exc:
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
