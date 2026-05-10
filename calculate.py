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

# Power User Tokens (Kept for accurate API pricing)
AVG_INPUT_TOKENS = 60000
AVG_OUTPUT_TOKENS = 1000
CACHE_HIT_RATE = 0.85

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
        {"name": "GitHub Copilot Free", "cost": 0.00, "limit": 50, "limit_type": "monthly"},
        {"name": "GitHub Copilot Pro", "cost": 10.00, "limit": 199, "limit_type": "monthly"},
        {"name": "GitHub Copilot Pro+", "cost": 39.00, "limit": 776, "limit_type": "monthly"},
        {"name": "ChatGPT Plus (GPT-5.4)", "cost": 20.00, "limit": 20, "limit_type": "per_5h"},
        {"name": "ChatGPT Plus (GPT-5.4-mini)", "cost": 20.00, "limit": 60, "limit_type": "per_5h"},
        {"name": "ChatGPT Plus (GPT-5.3-Codex)", "cost": 20.00, "limit": 30, "limit_type": "per_5h"},
        {"name": "ChatGPT Pro $100 (GPT-5.4, 5x)", "cost": 100.00, "limit": 200, "limit_type": "per_5h"},
        {"name": "ChatGPT Pro $100 (GPT-5.4-mini, 5x)", "cost": 100.00, "limit": 600, "limit_type": "per_5h"},
        {"name": "ChatGPT Pro $100 (GPT-5.3-Codex, 5x)", "cost": 100.00, "limit": 300, "limit_type": "per_5h"},
        {"name": "ChatGPT Pro $200 (GPT-5.4, 20x)", "cost": 200.00, "limit": 400, "limit_type": "per_5h"},
        {"name": "ChatGPT Pro $200 (GPT-5.4-mini, 20x)", "cost": 200.00, "limit": 1200, "limit_type": "per_5h"},
        {"name": "ChatGPT Pro $200 (GPT-5.3-Codex, 20x)", "cost": 200.00, "limit": 600, "limit_type": "per_5h"},
        {"name": "Claude Free", "cost": 0.00, "limit": 8, "limit_type": "per_5h"},
        {"name": "Claude Pro", "cost": 17.00, "limit": 40, "limit_type": "per_5h"},
        {"name": "Claude Pro (Monthly)", "cost": 20.00, "limit": 40, "limit_type": "per_5h"},
        {"name": "Claude Max 5x", "cost": 100.00, "limit": 200, "limit_type": "per_5h"},
        {"name": "Claude Max 20x", "cost": 200.00, "limit": 800, "limit_type": "per_5h"},
        {"name": "OpenCode Go", "cost": 10.00, "limit": 880, "limit_type": "per_5h"},
        {"name": "MiniMax Starter", "cost": 10.00, "limit": 1500, "limit_type": "per_5h"},
        {"name": "MiniMax Plus", "cost": 20.00, "limit": 4500, "limit_type": "per_5h"},
        {"name": "MiniMax Max", "cost": 50.00, "limit": 15000, "limit_type": "per_5h"},
        {"name": "OpenRouter Free", "cost": 0.00, "limit": 50, "limit_type": "daily"},
        {
            "name": "OpenRouter Free ($10+ credits)",
            "cost": 0.00,
            "limit": 1000,
            "limit_type": "daily",
        },
        {"name": "BlackBox Pro (M2.5 unlimited)", "cost": 10.00, "limit": 20000, "limit_type": "per_5h"},
        {"name": "Chutes Base", "cost": 3.00, "limit": 300, "limit_type": "daily"},
        {"name": "Chutes Plus", "cost": 10.00, "limit": 2000, "limit_type": "daily"},
        {"name": "Chutes Pro", "cost": 20.00, "limit": 5000, "limit_type": "daily"},
        {"name": "Kimi Adagio", "cost": 0.00, "limit": 300, "limit_type": "per_5h"},
        {"name": "Kimi Moderato", "cost": 19.00, "limit": 300, "limit_type": "per_5h"},
        {"name": "Kimi Allegretto", "cost": 39.00, "limit": 300, "limit_type": "per_5h"},
        {"name": "Kimi Allegro", "cost": 99.00, "limit": 300, "limit_type": "per_5h"},
        {"name": "Kimi Vivace", "cost": 199.00, "limit": 300, "limit_type": "per_5h"},
        {"name": "Alibaba Cloud Studio Pro", "cost": 50.00, "limit": 6000, "limit_type": "per_5h"},
        {"name": "Z.ai Lite", "cost": 18.00, "limit": 80, "limit_type": "per_5h"},
        {"name": "Z.ai Pro", "cost": 72.00, "limit": 400, "limit_type": "per_5h"},
        {"name": "Z.ai Max", "cost": 160.00, "limit": 1600, "limit_type": "per_5h"},
        {"name": "Synthetic Pack", "cost": 30.00, "limit": 500, "limit_type": "per_5h"},
        {"name": "Wafer Lite", "cost": 12.00, "limit": 100, "limit_type": "per_5h"},
        {"name": "Wafer Starter", "cost": 40.00, "limit": 1000, "limit_type": "per_5h"},
        {"name": "Wafer Privacy", "cost": 100.00, "limit": 2000, "limit_type": "per_5h"},
        {"name": "CrofAI Hobby", "cost": 5.00, "limit": 500, "limit_type": "daily"},
        {"name": "CrofAI Pro", "cost": 10.00, "limit": 1000, "limit_type": "daily"},
        {"name": "CrofAI Intermediate", "cost": 20.00, "limit": 2500, "limit_type": "daily"},
        {"name": "CrofAI Scale", "cost": 50.00, "limit": 7500, "limit_type": "daily"},
        {"name": "CrofAI Max", "cost": 100.00, "limit": 15000, "limit_type": "daily"},
        {"name": "Regolo Core", "cost": 43.00, "limit": 328, "limit_type": "daily"},
        {"name": "Regolo Boost", "cost": 98.00, "limit": 819, "limit_type": "daily"},
        {"name": "LLM Gateway Free", "cost": 0.00, "limit": 150, "limit_type": "per_5h"},
        {"name": "StepFun Flash Mini", "cost": 7.00, "limit": 1500, "limit_type": "per_5h"},
        {"name": "StepFun Plus", "cost": 10.00, "limit": 6000, "limit_type": "per_5h"},
        {"name": "StepFun Pro", "cost": 29.00, "limit": 22500, "limit_type": "per_5h"},
        {"name": "StepFun Max", "cost": 99.00, "limit": 75000, "limit_type": "per_5h"},
        {"name": "Baidu Cloud Lite", "cost": 5.50, "limit": 18000, "limit_type": "monthly"},
        {"name": "Baidu Cloud Pro", "cost": 27.50, "limit": 90000, "limit_type": "monthly"},
        {"name": "BytePlus Lite", "cost": 10.00, "limit": 1200, "limit_type": "per_5h"},
        {"name": "BytePlus Pro", "cost": 50.00, "limit": 6000, "limit_type": "per_5h"},
        {"name": "routing.run Free", "cost": 0.00, "limit": 20, "limit_type": "daily"},
        {"name": "routing.run Lite", "cost": 10.00, "limit": 500, "limit_type": "daily"},
        {"name": "routing.run Premium", "cost": 20.00, "limit": 1500, "limit_type": "daily"},
        {"name": "routing.run Max", "cost": 50.00, "limit": 3000, "limit_type": "daily"},
        {"name": "routing.run Ultra", "cost": 100.00, "limit": 10000, "limit_type": "daily"},
        {"name": "Cerebras Code Pro", "cost": 50.00, "limit": 393, "limit_type": "daily"},
        {"name": "Cerebras Code Max", "cost": 200.00, "limit": 1967, "limit_type": "daily"},
    ]

    subscriptions = []
    for sub in raw_subs:
        if sub["limit_type"] == "per_5h":
            usable_requests = int(sub["limit"] * BLOCKS_OF_5H_PER_MONTH)
        elif sub["limit_type"] == "daily":
            usable_requests = int(sub["limit"] * DAILY_BLOCKS_PER_MONTH)
        elif sub["limit_type"] == "monthly":
            usable_requests = sub["limit"]
        else:
            raise Exception

        subscriptions.append({
            "plan": sub["name"],
            "cost": sub["cost"],
            "usable_requests": usable_requests,
        })

    return subscriptions

def calculate_api_cost_per_request(pricing):
    prompt_price = float(pricing.get("prompt", 0) or 0)
    completion_price = float(pricing.get("completion", 0) or 0)

    cached_price = pricing.get("prompt_cached", None)
    if cached_price is None:
        cached_price = prompt_price * 0.50
    else:
        cached_price = float(cached_price)

    cached_tokens = AVG_INPUT_TOKENS * CACHE_HIT_RATE
    uncached_tokens = AVG_INPUT_TOKENS * (1.0 - CACHE_HIT_RATE)

    return ((uncached_tokens * prompt_price) + (cached_tokens * cached_price) + (AVG_OUTPUT_TOKENS * completion_price))

def main():
    api_models = get_openrouter_pricing()
    subscriptions = get_subscriptions()
    results = []

    # Add subscriptions
    for sub in subscriptions:
        cpr = sub["cost"] / sub["usable_requests"] if sub["usable_requests"] > 0 else 0
        results.append({
            "Solution": sub["plan"],
            "Type": "Subscription",
            "Monthly_Cost": sub["cost"],
            "Max_Capacity_Per_Month": sub["usable_requests"],
            "Cost_Per_Request": cpr
        })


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

        cost_per_req = calculate_api_cost_per_request(pricing)

        results.append({
            "Solution": api.get("name", api.get("id", "")),
            "Type": "API",
            "Monthly_Cost": 0.0,
            "Max_Capacity_Per_Month": "Unlimited",
            "Cost_Per_Request": cost_per_req
        })

    results.sort(key=lambda x: (x["Cost_Per_Request"], -x["Max_Capacity_Per_Month"] if isinstance(x["Max_Capacity_Per_Month"], int) else 0))

    with open(CSV_OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Solution", "Type", "Monthly Cost ($)", "Max Monthly Capacity (Requests)", "Cost per Request ($)"])
        for r in results:
            writer.writerow([
                r["Solution"],
                r["Type"],
                r["Monthly_Cost"],
                r["Max_Capacity_Per_Month"],
                f"{r['Cost_Per_Request']:.6f}"
            ])

    print("Execution complete.")


if __name__ == "__main__":
    main()
