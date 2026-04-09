#!/usr/bin/env python

import os
import json
import csv
import urllib.request

CACHE_FILE = "openrouter_cache.json"
CSV_OUTPUT_FILE = "subscription_vs_api_comparison.csv"

# Assumptions for "Usable Requests" figure
WORKING_DAYS_PER_MONTH = 22
WORKING_HOURS_PER_DAY = 8
WORKING_HOURS_PER_MONTH = WORKING_DAYS_PER_MONTH * WORKING_HOURS_PER_DAY
BLOCKS_OF_5H_PER_MONTH = WORKING_HOURS_PER_MONTH / 5
DAILY_BLOCKS_PER_MONTH = WORKING_DAYS_PER_MONTH

# Assumed tokens per request for API cost calculation
AVG_INPUT_TOKENS = 3000
AVG_OUTPUT_TOKENS = 1000


def get_openrouter_pricing():
    """Fetches OpenRouter pricing and uses a local JSON file as a cache."""
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)

    url = "https://openrouter.ai/api/v1/models"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})

    with urllib.request.urlopen(req) as response:
        data = json.loads(response.read().decode())

    models_data = data.get("data", [])
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(models_data, f, indent=4)

    return models_data


def get_subscriptions():
    """Defines subscriptions and calculates the usable monthly requests based on working hours."""
    # Format: Plan Name, Monthly Cost, Limit, Limit Type ('monthly', 'per_5h', 'daily', 'unlimited')
    raw_subs = [
        {
            "name": "GitHub Copilot Free",
            "cost": 0.00,
            "limit": 50,
            "limit_type": "monthly",
        },
        {
            "name": "GitHub Copilot Pro",
            "cost": 10.00,
            "limit": 300,
            "limit_type": "monthly",
        },
        {
            "name": "GitHub Copilot Pro+",
            "cost": 39.00,
            "limit": 1500,
            "limit_type": "monthly",
        },
        {"name": "ChatGPT Plus", "cost": 20.00, "limit": 33, "limit_type": "per_5h"},
        {"name": "Claude Pro", "cost": 17.00, "limit": 40, "limit_type": "per_5h"},
        {"name": "Claude Max 5x", "cost": 100.00, "limit": 200, "limit_type": "per_5h"},
        {"name": "OpenCode Go", "cost": 10.00, "limit": 880, "limit_type": "per_5h"},
        {
            "name": "MiniMax Starter",
            "cost": 10.00,
            "limit": 1500,
            "limit_type": "per_5h",
        },
        {"name": "MiniMax Plus", "cost": 20.00, "limit": 4500, "limit_type": "per_5h"},
        {"name": "MiniMax Max", "cost": 50.00, "limit": 15000, "limit_type": "per_5h"},
        {"name": "OpenRouter Free", "cost": 0.00, "limit": 50, "limit_type": "daily"},
        {
            "name": "OpenRouter Free ($10+ credits)",
            "cost": 0.00,
            "limit": 1000,
            "limit_type": "daily",
        },
        {
            "name": "BlackBox Pro (M2.5 unlimited)",
            "cost": 10.00,
            "limit": 20000,
            "limit_type": "per_5h",
        },
        {"name": "Chutes Base", "cost": 3.00, "limit": 300, "limit_type": "daily"},
        {"name": "Chutes Plus", "cost": 10.00, "limit": 2000, "limit_type": "daily"},
        {"name": "Chutes Pro", "cost": 20.00, "limit": 5000, "limit_type": "daily"},
    ]

    subscriptions = []
    for sub in raw_subs:
        if sub["limit_type"] == "per_5h":
            usable_requests = int(sub["limit"] * BLOCKS_OF_5H_PER_MONTH)
        elif sub["limit_type"] == "daily":
            usable_requests = int(sub["limit"] * DAILY_BLOCKS_PER_MONTH)
        else:
            usable_requests = sub["limit"]

        subscriptions.append(
            {
                "plan": sub["name"],
                "cost": sub["cost"],
                "usable_requests": usable_requests,
            }
        )

    return subscriptions


def main():
    api_models = get_openrouter_pricing()
    subscriptions = get_subscriptions()

    results = []

    # Add subscriptions
    for sub in subscriptions:
        cost_per_request = (
            sub["cost"] / sub["usable_requests"] if sub["usable_requests"] > 0 else 0
        )
        results.append(
            {
                "Solution": sub["plan"],
                "Type": "Subscription",
                "Monthly_Cost": sub["cost"],
                "Usable_Requests_Monthly": sub["usable_requests"],
                "Cost_Per_Request": cost_per_request,
                "Input_Tokens": "-",
                "Output_Tokens": "-",
                "Prompt_Price": "-",
                "Completion_Price": "-",
            }
        )

    # Add all APIs from cache
    for api in api_models:
        pricing = api.get("pricing", {})
        try:
            prompt_price = float(pricing.get("prompt", 0) or 0)
            completion_price = float(pricing.get("completion", 0) or 0)
        except ValueError:
            prompt_price = 0.0
            completion_price = 0.0

        if prompt_price <= 0 or completion_price <= 0:
            continue

        cost_per_request = (prompt_price * AVG_INPUT_TOKENS) + (
            completion_price * AVG_OUTPUT_TOKENS
        )

        results.append(
            {
                "Solution": api.get("name", api.get("id", "")),
                "Type": "API",
                "Monthly_Cost": 0,
                "Usable_Requests_Monthly": "Unlimited",
                "Cost_Per_Request": cost_per_request,
                "Input_Tokens": AVG_INPUT_TOKENS,
                "Output_Tokens": AVG_OUTPUT_TOKENS,
                "Prompt_Price": f"{prompt_price:.10f}".rstrip("0").rstrip("."),
                "Completion_Price": f"{completion_price:.10f}".rstrip("0").rstrip("."),
            }
        )

    # Sort by Cost per Request (ascending)
    results.sort(key=lambda x: x["Cost_Per_Request"])

    keys = [
        "Solution",
        "Type",
        "Monthly Cost ($)",
        "Usable Requests/Month",
        "Cost per Request ($)",
    ]
    with open(CSV_OUTPUT_FILE, "w", newline="", encoding="utf-8") as output_file:
        dict_writer = csv.DictWriter(
            output_file, fieldnames=keys, extrasaction="ignore"
        )
        dict_writer.writeheader()
        for row in results:
            cost = row["Cost_Per_Request"]
            if cost == 0:
                cost_str = "0.0"
            else:
                cost_str = f"{cost:.5f}".rstrip("0").rstrip(".")
                if cost_str == "":
                    cost_str = "0.0"
            formatted_row = {
                "Solution": row["Solution"],
                "Type": row["Type"],
                "Monthly Cost ($)": row["Monthly_Cost"],
                "Usable Requests/Month": row["Usable_Requests_Monthly"],
                "Cost per Request ($)": cost_str,
            }
            dict_writer.writerow(formatted_row)


if __name__ == "__main__":
    main()
