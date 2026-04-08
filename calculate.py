#!/usr/bin/env python

import os
import json
import requests
import pandas as pd

CACHE_FILE = "openrouter_cache.json"

def get_openrouter_pricing():
    """Fetches OpenRouter pricing and uses a local JSON file as a cache."""
    # 1. Use Cache if it exists
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r") as f:
            return json.load(f)

    # 2. Fetch from API if no cache
    url = "https://openrouter.ai/api/v1/models"
    response = requests.get(url)
    response.raise_for_status()
    data = response.json().get("data", [])

    # 3. Save to Cache
    with open(CACHE_FILE, "w") as f:
        json.dump(data, f, indent=4)

    return data

def main():
    api_data = get_openrouter_pricing()

    # Define models to compare based on the PDF & typical coding workflows
    target_models = {
        "anthropic/claude-3.5-sonnet": "Claude 3.5 Sonnet",
        "anthropic/claude-3-opus": "Claude 3 Opus",
        "openai/gpt-4o": "GPT-4o",
        "openai/gpt-4o-mini": "GPT-4o-mini"
    }

    api_costs = {}
    # Assume an average coding request: 3000 input, 1000 output
    in_tokens = 3000
    out_tokens = 1000

    for model in api_data:
        model_id = model.get("id")
        if model_id in target_models:
            pricing = model.get("pricing", {})
            prompt_price = float(pricing.get("prompt", 0))
            completion_price = float(pricing.get("completion", 0))

            # Calculate total cost per request via API
            cost_per_req = (prompt_price * in_tokens) + (completion_price * out_tokens)
            api_costs[target_models[model_id]] = cost_per_req

    # Subscription data extracted from PDF limits
    subscriptions = [
        {"Plan": "GitHub Copilot Pro", "Cost": 10.00, "Limit": 300, "Comparable API": "GPT-4o"},
        {"Plan": "GitHub Copilot Pro+", "Cost": 39.00, "Limit": 1500, "Comparable API": "Claude 3 Opus"},
        {"Plan": "Claude Pro", "Cost": 17.00, "Limit": 1440, "Comparable API": "Claude 3.5 Sonnet"},
        {"Plan": "Claude Max 5x", "Cost": 100.00, "Limit": 7200, "Comparable API": "Claude 3.5 Sonnet"},
        {"Plan": "ChatGPT Plus", "Cost": 20.00, "Limit": 4752, "Comparable API": "GPT-4o"},
        {"Plan": "OpenCode Go", "Cost": 10.00, "Limit": 126720, "Comparable API": "GPT-4o-mini"}
    ]

    results = []
    for sub in subscriptions:
        sub_cost_per_req = sub["Cost"] / sub["Limit"]
        api_model = sub["Comparable API"]
        api_cost_per_req = api_costs.get(api_model, 0)

        # Calculate what it would cost to hit the subscription's max limit using the API
        total_api_cost_for_limit = api_cost_per_req * sub["Limit"]

        # Determine which path is cheaper for maximum usage
        cheaper = "API" if total_api_cost_for_limit < sub["Cost"] else "Subscription"

        results.append({
            "Subscription Plan": sub["Plan"],
            "Monthly Cost ($)": sub["Cost"],
            "Max Request Limit": sub["Limit"],
            "Sub Cost per Request ($)": round(sub_cost_per_req, 4),
            "Comparable API Model": api_model,
            "API Cost per Request ($)": round(api_cost_per_req, 4),
            "API Cost for Max Limit ($)": round(total_api_cost_for_limit, 2),
            "Cheaper Option": cheaper
        })

    df = pd.DataFrame(results)
    df.to_csv("pricing_comparison.csv", index=False)
    print("Files successfully generated: openrouter_cache.json, pricing_comparison.csv")

if __name__ == "__main__":
    main()
