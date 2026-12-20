#!/usr/bin/env python3
"""Pull Awan LLM plan costs and daily request limits.

The pricing page is plain static HTML, so the fetch chain starts at http.
Run directly: python3 providers/awan/pull.py
"""

import os
import re
import sys

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS_DIR = os.path.join(ROOT_DIR, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import provider_pull as pp

PROVIDER = "awan"
FETCH_CHAIN = ("http",)  # verified 2026-12-19: static HTML, no bot wall

TIERS = {
    "Lite": ("awan-llm-lite", 0.0, "published_request"),
    "Core": ("awan-llm-core", 5.0, "published_request"),
    "Plus": ("awan-llm-plus", 10.0, "published_request"),
    "Pro": ("awan-llm-pro", 20.0, "published_request"),
    "Max": ("awan-llm-max", 80.0, "unlimited_usage"),
}


def _number(text):
    text = text.replace(",", "")
    return int(text)


def _parse_tier_body(body):
    """Return rows from one plan card body, or [] for unlimited."""
    rows = []
    pattern = re.compile(
        r"(Small|Medium|Large)\s+Models\s+(Unlimited|[\d,]+)\s*req/day",
        re.I)
    for match in pattern.finditer(body):
        size = match.group(1).lower()
        amount = match.group(2)
        if amount.lower() == "unlimited":
            continue
        rows.append({
            "variant": f"{size} models",
            "limit_daily": _number(amount),
        })
    return rows


def parse(source):
    """Parse the Awan pricing page into observed plan facts."""
    text = pp.html_to_text(source)
    start = text.find("Pricing Tiers")
    if start == -1:
        raise ValueError("pricing tiers section not found")
    end = text.find("Enterprise", start)
    section = text[start:end if end != -1 else len(text)]

    blocks = {}
    pattern = re.compile(
        r"\b(Lite|Core|Plus|Pro|Max)\b(.*?)(?=\b(?:Lite|Core|Plus|Pro|Max)\b|$)",
        re.S)
    for match in pattern.finditer(section):
        label = match.group(1)
        if label in blocks:
            continue
        blocks[label] = match.group(2)

    plans = {}
    for label, (plan_id, expected_cost, basis) in TIERS.items():
        body = blocks.get(label)
        if body is None:
            raise ValueError(f"plan card not found: {label}")
        if re.search(r"Free\s+forever", body, re.I):
            cost = 0.0
        else:
            price = re.search(r"\$([\d,]+)\s*/month", body)
            if not price:
                raise ValueError(f"price not found for {label}")
            cost = float(_number(price.group(1)))
        if abs(cost - expected_cost) > 1e-6:
            # keep the page's figure; the diff reports the data change
            pass
        plan = {"cost": cost, "quota_basis": basis}
        if basis != "unlimited_usage":
            plan["rows"] = _parse_tier_body(body)
        plans[plan_id] = plan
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
