#!/usr/bin/env python

import pandas as pd

def get_pricing_data():
    """Consolidates API token costs and subscription limits from the provided PDF."""
    
    # API Models (Prices per 1M tokens)
    api_models = [
        {"Provider": "OpenAI", "Model": "gpt-5.4", "Input_1M": 2.50, "Output_1M": 15.00},
        {"Provider": "OpenAI", "Model": "gpt-5.4-mini", "Input_1M": 0.25, "Output_1M": 4.50},
        {"Provider": "OpenAI", "Model": "gpt-5.4-nano", "Input_1M": 0.20, "Output_1M": 1.25},
        {"Provider": "OpenAI", "Model": "gpt-4o", "Input_1M": 2.50, "Output_1M": 10.00},
        {"Provider": "OpenAI", "Model": "gpt-4o-mini", "Input_1M": 0.15, "Output_1M": 0.60},
        {"Provider": "OpenAI", "Model": "o1", "Input_1M": 15.00, "Output_1M": 60.00},
        {"Provider": "OpenAI", "Model": "o3-mini", "Input_1M": 1.10, "Output_1M": 4.40},
        {"Provider": "Anthropic", "Model": "Claude Opus 4.6", "Input_1M": 5.00, "Output_1M": 25.00},
        {"Provider": "Anthropic", "Model": "Claude Sonnet 4.6", "Input_1M": 3.00, "Output_1M": 15.00},
        {"Provider": "Anthropic", "Model": "Claude Haiku 4.5", "Input_1M": 1.00, "Output_1M": 5.00},
        {"Provider": "Anthropic", "Model": "Claude Haiku 3.5", "Input_1M": 0.80, "Output_1M": 4.00},
    ]

    # Subscriptions (Limits normalized to Monthly estimated requests)
    subscriptions = [
        {"Provider": "Anthropic", "Plan": "Claude Pro", "Cost": 17.00, "Monthly_Limits": 1440},
        {"Provider": "Anthropic", "Plan": "Claude Max 5x", "Cost": 100.00, "Monthly_Limits": 7200},
        {"Provider": "GitHub", "Plan": "Copilot Pro", "Cost": 10.00, "Monthly_Limits": 300},
        {"Provider": "GitHub", "Plan": "Copilot Pro+", "Cost": 39.00, "Monthly_Limits": 1500},
        {"Provider": "OpenAI", "Plan": "ChatGPT Plus", "Cost": 20.00, "Monthly_Limits": 4752},
        {"Provider": "OpenCode", "Plan": "Go", "Cost": 10.00, "Monthly_Limits": 126720}
    ]
    
    return api_models, subscriptions

def calculate_best_value(budgets, in_tokens=3000, out_tokens=1000):
    """Calculates and sorts the best plans based on available budget."""
    api_models, subscriptions = get_pricing_data()
    
    for budget in budgets:
        print(f"\n{'='*50}\n BUDGET: ${budget}.00 \n{'='*50}")
        results = []

        # 1. Calculate Subscription Returns
        for sub in subscriptions:
            if budget >= sub["Cost"]:
                results.append({
                    "Type": "Subscription",
                    "Provider": sub["Provider"],
                    "Plan/Model": sub["Plan"],
                    "Cost": f"${sub['Cost']:.2f}",
                    "Total Requests": sub["Monthly_Limits"]
                })

        # 2. Calculate API Returns
        for api in api_models:
            # Formula: (Input cost per token * input tokens) + (Output cost per token * output tokens)
            cost_per_req = (api["Input_1M"] / 1_000_000 * in_tokens) + (api["Output_1M"] / 1_000_000 * out_tokens)
            
            if cost_per_req > 0:
                total_reqs = int(budget / cost_per_req)
                results.append({
                    "Type": "API",
                    "Provider": api["Provider"],
                    "Plan/Model": api["Model"],
                    "Cost": f"${cost_per_req:.4f}/req",
                    "Total Requests": total_reqs
                })

        # 3. Sort and Display
        df = pd.DataFrame(results)
        df = df.sort_values(by="Total Requests", ascending=False).reset_index(drop=True)
        print(df.to_string(index=False))

if __name__ == "__main__":
    # Define your specific constraints
    target_budgets = [20, 40, 100]
    avg_input_tokens = 3000
    avg_output_tokens = 1000
    
    calculate_best_value(target_budgets, avg_input_tokens, avg_output_tokens)
