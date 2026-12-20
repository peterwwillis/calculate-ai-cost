#!/usr/bin/env python3
"""Pull Charm Hyper Shred plan prices and Hypercredit limits.

The homepage is a JavaScript app, so the plan cards are read through the
r.jina.ai reader (markdown). Run directly: python3 providers/charm/pull.py
"""

import os
import re
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS_DIR = os.path.join(ROOT_DIR, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import provider_pull as pp

PROVIDER = "charm"
FETCH_CHAIN = ("jina",)  # verified 2026-12-20: http returns only the JS shell

TIERS = {
    "Diet": "charm-hyper-shred-diet",
    "Classic": "charm-hyper-shred-classic",
    "Energy": "charm-hyper-shred-energy",
    "Nitro": "charm-hyper-shred-nitro",
    "Animal": "charm-hyper-shred-animal",
}


def parse(source):
    """Parse the Charm homepage markdown into observed plan facts."""
    credit_cents = re.search(r"1 Hypercredit is (\d+)¢", source)
    if not credit_cents:
        raise ValueError("Hypercredit value not found on the page")
    credit_value_usd = float(credit_cents.group(1)) / 100

    plans = {}
    for tier, plan_id in TIERS.items():
        match = re.search(
            r"### Shred " + tier +
            r"\s+\$([\d,]+) per month\s+"
            r"\*\*([\d,]+)\*\*Hypercredits / week\s+"
            r".*?Hypercredits / 5 hours\*\*([\d,]+)\*\*\s+"
            r".*?Concurrent requests\*\*([\d,]+)\*\*",
            source, re.S)
        if not match:
            raise ValueError(f"Shred {tier} card not found on the page")
        cost, weekly, per_5h, concurrent = (
            float(match.group(1).replace(",", "")),
            int(match.group(2).replace(",", "")),
            int(match.group(3).replace(",", "")),
            int(match.group(4).replace(",", "")),
        )
        plans[plan_id] = {
            "cost": cost,
            "rows": [{
                "limit_per_5h": per_5h,
                "credits_weekly": weekly,
                "credit_value_usd": credit_value_usd,
                "concurrent_units": concurrent,
            }],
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
