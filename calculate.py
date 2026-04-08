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

# Assumed tokens per request for API cost calculation
AVG_INPUT_TOKENS = 3000
AVG_OUTPUT_TOKENS = 1000

def get_openrouter_pricing():
    """Fetches OpenRouter pricing and uses a local JSON file as a cache."""
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    
    url = "https://openrouter.ai/api/v1/models"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    
    with urllib.request.urlopen(req) as response:
        data = json.loads(response.read().decode())
        
    models_data = data.get("data", [])
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(models_data, f, indent=4)
        
    return models_data

def get_subscriptions():
    """Defines subscriptions and calculates the usable monthly requests based on working hours."""
    # Format: Plan Name, Monthly Cost, Limit, Limit Type ('monthly' or 'per_5h')
    raw_subs = [
        {"name": "GitHub Copilot Free", "cost": 0.00, "limit": 50, "limit_type": "monthly"},
        {"name": "GitHub Copilot Pro", "cost": 10.00, "limit": 300, "limit_type": "monthly"},
        {"name": "GitHub Copilot Pro+", "cost": 39.00, "limit": 1500, "limit_type": "monthly"},
        {"name": "ChatGPT Plus", "cost": 20.00, "limit": 33, "limit_type": "per_5h"},
        {"name": "Claude Pro", "cost": 17.00, "limit": 40, "limit_type": "per_5h"},
        {"name": "Claude Max 5x", "cost": 100.00, "limit": 200, "limit_type": "per_5h"},
        {"name": "OpenCode Go", "cost": 10.00, "limit": 880, "limit_type": "per_5h"}
    ]
    
    subscriptions = []
    for sub in raw_subs:
        if sub["limit_type"] == "per_5h":
            usable_requests = int(sub["limit"] * BLOCKS_OF_5H_PER_MONTH)
        else:
            usable_requests = sub["limit"]
            
        subscriptions.append({
            "plan": sub["name"],
            "cost": sub["cost"],
            "usable_requests": usable_requests
        })
        
    return subscriptions

def main():
    api_models = get_openrouter_pricing()
    subscriptions = get_subscriptions()
    
    results = []
    
    for sub in subscriptions:
        sub_plan = sub["plan"]
        sub_cost = sub["cost"]
        usable_reqs = sub["usable_requests"]
        
        for api in api_models:
            api_id = api.get("id", "unknown")
            pricing = api.get("pricing", {})
            
            try:
                prompt_price = float(pricing.get("prompt", 0) or 0)
                completion_price = float(pricing.get("completion", 0) or 0)
            except ValueError:
                prompt_price = 0.0
                completion_price = 0.0
                
            # Cost for a single request
            cost_per_request = (prompt_price * AVG_INPUT_TOKENS) + (completion_price * AVG_OUTPUT_TOKENS)
            
            # API cost for the equivalent number of usable requests
            equivalent_api_cost = cost_per_request * usable_reqs
            
            if equivalent_api_cost < sub_cost:
                cheaper_option = "API"
            elif equivalent_api_cost > sub_cost:
                cheaper_option = "Subscription"
            else:
                cheaper_option = "Equal"
                
            results.append({
                "Subscription_Plan": sub_plan,
                "Subscription_Cost_Monthly": f"${sub_cost:.2f}",
                "Usable_Requests_Monthly": usable_reqs,
                "API_Model_ID": api_id,
                "API_Cost_For_Equivalent_Requests": f"${equivalent_api_cost:.4f}",
                "Cheaper_Option": cheaper_option
            })
            
    # Write to CSV
    keys = results[0].keys()
    with open(CSV_OUTPUT_FILE, 'w', newline='', encoding="utf-8") as output_file:
        dict_writer = csv.DictWriter(output_file, fieldnames=keys)
        dict_writer.writeheader()
        dict_writer.writerows(results)

if __name__ == "__main__":
    main()
