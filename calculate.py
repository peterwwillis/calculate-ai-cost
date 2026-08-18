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
WORKING_WEEKS_PER_MONTH = WORKING_DAYS_PER_MONTH / 5  # 22 working days / 5 days per week = 4.4 weeks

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
    subscriptions = [
        {"name": "GitHub Copilot Free", "cost": 0.00, "limit_monthly": 50},
        {"name": "GitHub Copilot Pro", "cost": 10.00, "limit_monthly": 299},
        {"name": "GitHub Copilot Pro+", "cost": 39.00, "limit_monthly": 1393},
        {"name": "GitHub Copilot Max", "cost": 100.00, "limit_monthly": 3980},
        {"name": "ChatGPT Plus (GPT-5.5)", "cost": 20.00, "limit_per_5h": 15},
        {"name": "ChatGPT Pro $100 (GPT-5.5, 5x)", "cost": 100.00, "limit_per_5h": 75},
        {"name": "ChatGPT Pro $200 (GPT-5.5, 20x)", "cost": 200.00, "limit_per_5h": 300},
        {"name": "ChatGPT Plus (GPT-5.4)", "cost": 20.00, "limit_per_5h": 20},
        {"name": "ChatGPT Pro $100 (GPT-5.4, 5x)", "cost": 100.00, "limit_per_5h": 100},
        {"name": "ChatGPT Pro $200 (GPT-5.4, 20x)", "cost": 200.00, "limit_per_5h": 400},
        {"name": "ChatGPT Plus (GPT-5.4-mini)", "cost": 20.00, "limit_per_5h": 60},
        {"name": "ChatGPT Pro $100 (GPT-5.4-mini, 5x)", "cost": 100.00, "limit_per_5h": 300},
        {"name": "ChatGPT Pro $200 (GPT-5.4-mini, 20x)", "cost": 200.00, "limit_per_5h": 1200},
        {"name": "Claude Free", "cost": 0.00, "limit_per_5h": 8},
        {"name": "Claude Pro", "cost": 17.00, "limit_per_5h": 40},
        {"name": "Claude Pro (Monthly)", "cost": 20.00, "limit_per_5h": 40},
        {"name": "Claude Max 5x", "cost": 100.00, "limit_per_5h": 200},
        {"name": "Claude Max 20x", "cost": 200.00, "limit_per_5h": 800},
        {"name": "OpenCode Go", "cost": 10.00, "limit_per_5h": 880},
        {"name": "MiniMax Plus", "cost": 20.00, "limit_per_5h": 4500},
        {"name": "MiniMax Max", "cost": 50.00, "limit_per_5h": 15000},
        {"name": "MiniMax Ultra", "cost": 120.00, "limit_per_5h": 21000},
        {"name": "OpenRouter Free", "cost": 0.00, "limit_daily": 50},
        {"name": "OpenRouter Free ($10+ credits)", "cost": 0.00, "limit_daily": 1000},
        {"name": "BlackBox Pro", "cost": 10.00, "limit_per_5h": 20000},
        {"name": "Kimi Moderato", "cost": 19.00, "limit_per_5h": 300},
        {"name": "Kimi Allegretto", "cost": 39.00, "limit_per_5h": 500},
        {"name": "Kimi Allegro", "cost": 99.00, "limit_per_5h": 800},
        {"name": "Kimi Vivace", "cost": 199.00, "limit_per_5h": 1200},
        {"name": "Alibaba Cloud Studio Pro", "cost": 50.00, "limit_per_5h": 6000, "limit_weekly": 45000, "limit_monthly": 90000},
        {"name": "Z.ai Lite", "cost": 18.00, "limit_per_5h": 80, "limit_weekly": 400},
        {"name": "Z.ai Pro", "cost": 72.00, "limit_per_5h": 400, "limit_weekly": 2000},
        {"name": "Z.ai Max", "cost": 160.00, "limit_per_5h": 1600, "limit_weekly": 8000},
        {"name": "Synthetic Pack", "cost": 30.00, "limit_per_5h": 500},
        {"name": "Regolo Core", "cost": 43.00, "limit_daily": 328},
        {"name": "Regolo Boost", "cost": 98.00, "limit_daily": 819},
        {"name": "StepFun Flash Mini", "cost": 7.00, "limit_per_5h": 1500},
        {"name": "StepFun Plus", "cost": 10.00, "limit_per_5h": 6000},
        {"name": "StepFun Pro", "cost": 29.00, "limit_per_5h": 22500},
        {"name": "StepFun Max", "cost": 99.00, "limit_per_5h": 75000},
        {"name": "Baidu Cloud Lite", "cost": 5.50, "limit_monthly": 18000},
        {"name": "Baidu Cloud Pro", "cost": 27.50, "limit_monthly": 90000},
        {"name": "BytePlus Lite", "cost": 10.00, "limit_per_5h": 1200, "limit_weekly": 9000, "limit_monthly": 18000},
        {"name": "BytePlus Pro", "cost": 50.00, "limit_per_5h": 6000, "limit_weekly": 45000, "limit_monthly": 90000},
        {"name": "routing.run Free", "cost": 0.00, "limit_per_5h": 100},
        {"name": "routing.run Lite", "cost": 10.00, "limit_per_5h": 150},
        {"name": "routing.run Premium", "cost": 20.00, "limit_per_5h": 300},
        {"name": "routing.run Max", "cost": 50.00, "limit_per_5h": 600},
        {"name": "Cerebras Code Pro", "cost": 50.00, "limit_daily": 393},
        {"name": "Cerebras Code Max", "cost": 200.00, "limit_daily": 1967},
        {"name": "Standard Compute Economy", "cost": 39.00, "limit_monthly": 30000},
        {"name": "Standard Compute Standard", "cost": 89.00, "limit_monthly": 70000},
        {"name": "Standard Compute Max", "cost": 249.00, "limit_monthly": 200000},
        {"name": "Featherless Premium", "cost": 25.00, "limit_per_5h": 400, "limit_weekly": 2000, "limit_monthly": 4000},
        {"name": "Featherless Token-Based Business", "cost": 25.00, "limit_per_5h": 800, "limit_weekly": 4000, "limit_monthly": 8000},
        {"name": "Featherless GPU-Based Business", "cost": 0.00, "limit_per_5h": 800, "limit_weekly": 4000, "limit_monthly": 8000},
        {"name": "Featherless Per-Request", "cost": 25.00, "limit_per_5h": 10000, "limit_weekly": 50000, "limit_monthly": 100000},
        {"name": "DevPass Lite", "cost": 29.00, "limit_monthly": 3000},
        {"name": "DevPass Pro", "cost": 79.00, "limit_monthly": 8000},
        {"name": "DevPass Max", "cost": 179.00, "limit_monthly": 18000},
        {"name": "Ollama Cloud Pro", "cost": 20.00, "limit_per_5h": 2000, "limit_weekly": 10000, "limit_monthly": 20000},
        {"name": "Neuralwatt Basic", "cost": 20.00, "limit_monthly": 12000},
        {"name": "Neuralwatt Standard", "cost": 50.00, "limit_monthly": 32000},
        {"name": "Neuralwatt Pro", "cost": 100.00, "limit_monthly": 68000},
        {"name": "Neuralwatt Flex", "cost": 0.00, "limit_monthly": 0},
        {"name": "Synthetic 1-Pack", "cost": 30.00, "limit_per_5h": 500},
        {"name": "Synthetic 5-Pack", "cost": 150.00, "limit_per_5h": 2500},
        {"name": "Synthetic 10-Pack", "cost": 300.00, "limit_per_5h": 5000},
        {"name": "Awan LLM Lite", "cost": 5.00, "limit_daily": 200},
        {"name": "Awan LLM Core", "cost": 10.00, "limit_daily": 5000},
        {"name": "Awan LLM Plus", "cost": 20.00, "limit_daily": 10000},
        {"name": "Awan LLM Pro", "cost": 40.00, "limit_daily": 80000},
        {"name": "Awan LLM Max", "cost": 80.00, "limit_daily": 999999},
    ]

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

    for sub in subscriptions:
        cost = sub["cost"]
        limit_p5 = sub.get("limit_per_5h")
        limit_wk = sub.get("limit_weekly")
        limit_mo = sub.get("limit_monthly")
        limit_dy = sub.get("limit_daily")

        cap_p5 = int(limit_p5 * BLOCKS_OF_5H_PER_MONTH) if limit_p5 is not None else None
        cap_wk = int(limit_wk * WORKING_WEEKS_PER_MONTH) if limit_wk is not None else None
        cap_mo = limit_mo
        cap_dy = int(limit_dy * DAILY_BLOCKS_PER_MONTH) if limit_dy is not None else None

        cpr_p5 = (cost / cap_p5) if cap_p5 is not None and cap_p5 > 0 else None
        cpr_wk = (cost / cap_wk) if cap_wk is not None and cap_wk > 0 else None
        cpr_mo = (cost / cap_mo) if cap_mo is not None and cap_mo > 0 else None
        cpr_dy = (cost / cap_dy) if cap_dy is not None and cap_dy > 0 else None

        if cpr_p5 is not None:
            generic_cpr = cpr_p5
        elif cpr_wk is not None:
            generic_cpr = cpr_wk
        elif cpr_mo is not None:
            generic_cpr = cpr_mo
        else:
            generic_cpr = cpr_dy if cpr_dy is not None else 0.0

        results.append({
            "Solution": sub["name"],
            "Type": "Subscription",
            "Monthly_Cost": cost,
            "Limit_5h": limit_p5,
            "Limit_Weekly": limit_wk,
            "Limit_Monthly": limit_mo,
            "Limit_Daily": limit_dy,
            "Cap_5h": cap_p5,
            "Cap_Weekly": cap_wk,
            "Cap_Monthly": cap_mo,
            "Cap_Daily": cap_dy,
            "CPR_5h": cpr_p5,
            "CPR_Weekly": cpr_wk,
            "CPR_Monthly": cpr_mo,
            "CPR_Daily": cpr_dy,
            "Cost_Per_Request": generic_cpr,
        })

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
            "Limit_5h": None,
            "Limit_Weekly": None,
            "Limit_Monthly": None,
            "Limit_Daily": None,
            "Cap_5h": None,
            "Cap_Weekly": None,
            "Cap_Monthly": None,
            "Cap_Daily": None,
            "CPR_5h": None,
            "CPR_Weekly": None,
            "CPR_Monthly": None,
            "CPR_Daily": None,
            "Cost_Per_Request": cost_per_req,
        })

    deepseek_pricing = [
        {
            "name": "DeepSeek Direct: deepseek-v4-flash",
            "pricing": {"prompt": "0.00000014", "completion": "0.00000028", "prompt_cached": "0.0000000028"},
        },
        {
            "name": "DeepSeek Direct: deepseek-v4-pro",
            "pricing": {"prompt": "0.000000435", "completion": "0.00000087", "prompt_cached": "0.000000003625"},
        },
    ]

    for ds in deepseek_pricing:
        cost_per_req = calculate_api_cost_per_request(ds["pricing"])
        results.append({
            "Solution": ds["name"],
            "Type": "API",
            "Monthly_Cost": 0.0,
            "Limit_5h": None,
            "Limit_Weekly": None,
            "Limit_Monthly": None,
            "Limit_Daily": None,
            "Cap_5h": None,
            "Cap_Weekly": None,
            "Cap_Monthly": None,
            "Cap_Daily": None,
            "CPR_5h": None,
            "CPR_Weekly": None,
            "CPR_Monthly": None,
            "CPR_Daily": None,
            "Cost_Per_Request": cost_per_req,
        })

    def sort_key(x):
        cpr = x["Cost_Per_Request"]
        caps = [x.get("Cap_5h"), x.get("Cap_Weekly"), x.get("Cap_Monthly"), x.get("Cap_Daily")]
        valid_caps = [c for c in caps if c is not None and isinstance(c, (int, float))]
        max_cap = max(valid_caps) if valid_caps else 0
        return (cpr, -max_cap)

    results.sort(key=sort_key)

    with open(CSV_OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Solution", "Type", "Monthly Cost ($)",
            "5-hour Limit", "Weekly Limit", "Monthly Limit", "Daily Limit",
            "5-hour Monthly Capacity", "Weekly Monthly Capacity", "Monthly Capacity", "Daily Monthly Capacity",
            "5-hour Cost per Request ($)", "Weekly Cost per Request ($)", "Monthly Cost per Request ($)", "Daily Cost per Request ($)",
            "Cost per Request ($)",
        ])
        for r in results:
            writer.writerow([
                r["Solution"],
                r["Type"],
                r["Monthly_Cost"],
                r["Limit_5h"] if r["Limit_5h"] is not None else "",
                r["Limit_Weekly"] if r["Limit_Weekly"] is not None else "",
                r["Limit_Monthly"] if r["Limit_Monthly"] is not None else "",
                r["Limit_Daily"] if r["Limit_Daily"] is not None else "",
                r["Cap_5h"] if r["Cap_5h"] is not None else "",
                r["Cap_Weekly"] if r["Cap_Weekly"] is not None else "",
                r["Cap_Monthly"] if r["Cap_Monthly"] is not None else "",
                r["Cap_Daily"] if r["Cap_Daily"] is not None else "",
                f"{r['CPR_5h']:.6f}" if r["CPR_5h"] is not None else "",
                f"{r['CPR_Weekly']:.6f}" if r["CPR_Weekly"] is not None else "",
                f"{r['CPR_Monthly']:.6f}" if r["CPR_Monthly"] is not None else "",
                f"{r['CPR_Daily']:.6f}" if r["CPR_Daily"] is not None else "",
                f"{r['Cost_Per_Request']:.6f}",
            ])

    print("Execution complete.")


if __name__ == "__main__":
    main()
