#!/usr/bin/env python

import os
import json
import csv
import time
import urllib.request

# Outputs live at the repo root regardless of the caller's working directory.
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_FILE = os.path.join(ROOT_DIR, "openrouter_cache.json")
CSV_OUTPUT_FILE = os.path.join(ROOT_DIR, "subscription_vs_api_comparison.csv")
CACHE_MAX_AGE_DAYS = 7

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

# Benchmark conversion for plans that publish credits or token allowances.
# This is a current direct-API reference point, not a provider-specific quote.
BENCHMARK_MODEL = "GPT-6.1 Terra"
BENCHMARK_PROMPT_PRICE = 0.000002
BENCHMARK_CACHED_PROMPT_PRICE = 0.0000002
BENCHMARK_COMPLETION_PRICE = 0.000012
BENCHMARK_REQUEST_COST = (
    (AVG_INPUT_TOKENS * (1.0 - CACHE_HIT_RATE) * BENCHMARK_PROMPT_PRICE)
    + (AVG_INPUT_TOKENS * CACHE_HIT_RATE * BENCHMARK_CACHED_PROMPT_PRICE)
    + (AVG_OUTPUT_TOKENS * BENCHMARK_COMPLETION_PRICE)
)
BENCHMARK_REQUEST_TOKENS = AVG_INPUT_TOKENS + AVG_OUTPUT_TOKENS
WORST_CASE_CACHE_HIT_RATE = 0.50
WORST_CASE_REQUEST_COST = (
    (AVG_INPUT_TOKENS * (1.0 - WORST_CASE_CACHE_HIT_RATE) * BENCHMARK_PROMPT_PRICE)
    + (AVG_INPUT_TOKENS * WORST_CASE_CACHE_HIT_RATE * BENCHMARK_CACHED_PROMPT_PRICE)
    + (AVG_OUTPUT_TOKENS * BENCHMARK_COMPLETION_PRICE)
)

# Z.ai's current GLM-5.3 credit multipliers. The estimate uses peak pricing;
# off-peak usage is charged at half the standard credit rate.
ZAI_INPUT_MULTIPLIER = 6.9
ZAI_CACHED_INPUT_MULTIPLIER = 1.7
ZAI_OUTPUT_MULTIPLIER = 24
ZAI_CREDITS_PER_BENCHMARK_REQUEST = (
    (
        (AVG_INPUT_TOKENS * (1.0 - CACHE_HIT_RATE) * ZAI_INPUT_MULTIPLIER)
        + (AVG_INPUT_TOKENS * CACHE_HIT_RATE * ZAI_CACHED_INPUT_MULTIPLIER)
        + (AVG_OUTPUT_TOKENS * ZAI_OUTPUT_MULTIPLIER)
    )
    / 10000
)
ZAI_CREDITS_PER_WORST_CASE_REQUEST = (
    (AVG_INPUT_TOKENS * (1.0 - WORST_CASE_CACHE_HIT_RATE) * ZAI_INPUT_MULTIPLIER)
    + (AVG_INPUT_TOKENS * WORST_CASE_CACHE_HIT_RATE * ZAI_CACHED_INPUT_MULTIPLIER)
    + (AVG_OUTPUT_TOKENS * ZAI_OUTPUT_MULTIPLIER)
) / 10000

def get_openrouter_pricing():
    """Fetches OpenRouter pricing and uses a local JSON file as a cache."""
    cached_models = None
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            cached_models = json.load(f)
        cache_age = time.time() - os.path.getmtime(CACHE_FILE)
        if cache_age <= CACHE_MAX_AGE_DAYS * 24 * 60 * 60:
            return cached_models

    url = "https://openrouter.ai/api/v1/models"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})

    try:
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode())
    except OSError:
        if cached_models is not None:
            return cached_models
        raise

    models_data = data.get("data", [])
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(models_data, f, indent=4)

    return models_data


def get_subscriptions():
    subscriptions = [
        {"name": "GitHub Copilot Free", "cost": 0.00, "limit_monthly": 50, "quota_basis": "published_request", "source": "https://github.com/features/copilot/plans", "notes": "50 chat/agent requests per month; 2,000 completions are separate"},
        {"name": "GitHub Copilot Pro", "cost": 10.00, "benchmark_value_usd": 15.00, "quota_basis": "credit_allowance", "estimate": True, "source": "https://github.com/features/copilot/plans", "notes": "$15 monthly AI credits; request count varies by model and task"},
        {"name": "GitHub Copilot Pro+", "cost": 39.00, "benchmark_value_usd": 70.00, "quota_basis": "credit_allowance", "estimate": True, "source": "https://github.com/features/copilot/plans", "notes": "$70 monthly AI credits; request count varies by model and task"},
        {"name": "GitHub Copilot Max", "cost": 100.00, "benchmark_value_usd": 200.00, "quota_basis": "credit_allowance", "estimate": True, "source": "https://github.com/features/copilot/plans", "notes": "$200 monthly AI credits; request count varies by model and task"},

        {"name": "ChatGPT Go", "cost": 8.00, "quota_basis": "variable_usage", "source": "https://developers.openai.com/codex/pricing", "notes": "GPT-6 Luna at Standard speed in the desktop app, subject to rollout"},
        {"name": "ChatGPT Plus (GPT-6 Sol)", "cost": 20.00, "limit_per_5h": 15, "quota_basis": "published_range_lower_bound", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "Published range: 15-150 local messages per 5h"},
        {"name": "ChatGPT Plus (GPT-6.1 Terra)", "cost": 20.00, "limit_per_5h": 35, "quota_basis": "published_range_lower_bound", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "Published range: 35-285 local messages per 5h"},
        {"name": "ChatGPT Plus (GPT-6.1 Sol)", "cost": 20.00, "limit_per_5h": 15, "quota_basis": "published_range_lower_bound", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "Published range: 15-160 local messages per 5h"},
        {"name": "ChatGPT Plus (GPT-6.1 Luna)", "cost": 20.00, "limit_per_5h": 350, "quota_basis": "published_range_lower_bound", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "Published range: 350-3,000 local messages per 5h"},
        {"name": "ChatGPT Plus (GPT-6 Astra)", "cost": 20.00, "limit_per_5h": 5, "quota_basis": "published_range_lower_bound", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "Published range: 5-45 local messages per 5h"},
        {"name": "ChatGPT Pro ($100) (GPT-6 Astra)", "cost": 100.00, "quota_basis": "variable_usage", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "No fixed request count published; 5x Pro usage"},
        {"name": "ChatGPT Pro ($100) (GPT-6 Sol)", "cost": 100.00, "quota_basis": "variable_usage", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "No fixed request count published; 5x Pro usage"},
        {"name": "ChatGPT Pro ($100) (GPT-6.1 Terra)", "cost": 100.00, "quota_basis": "variable_usage", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "No fixed request count published; 5x Pro usage"},
        {"name": "ChatGPT Pro ($100) (GPT-6.1 Sol)", "cost": 100.00, "quota_basis": "variable_usage", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "No fixed request count published; 5x Pro usage"},
        {"name": "ChatGPT Pro ($100) (GPT-6.1 Luna)", "cost": 100.00, "quota_basis": "variable_usage", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "No fixed request count published; 5x Pro usage"},
        {"name": "ChatGPT Pro ($200) (GPT-6 Astra)", "cost": 200.00, "quota_basis": "variable_usage", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "No fixed request count published; 20x Pro usage"},
        {"name": "ChatGPT Pro ($200) (GPT-6 Sol)", "cost": 200.00, "quota_basis": "variable_usage", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "No fixed request count published; 20x Pro usage"},
        {"name": "ChatGPT Pro ($200) (GPT-6.1 Terra)", "cost": 200.00, "quota_basis": "variable_usage", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "No fixed request count published; 20x Pro usage"},
        {"name": "ChatGPT Pro ($200) (GPT-6.1 Sol)", "cost": 200.00, "quota_basis": "variable_usage", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "No fixed request count published; 20x Pro usage"},
        {"name": "ChatGPT Pro ($200) (GPT-6.1 Luna)", "cost": 200.00, "quota_basis": "variable_usage", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "No fixed request count published; 20x Pro usage"},
        {"name": "ChatGPT Plus (GPT-5.5)", "cost": 20.00, "limit_per_5h": 15, "quota_basis": "published_range_lower_bound", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "Published range: 15-80 local messages per 5h"},
        {"name": "ChatGPT Pro $100 (GPT-5.5, 5x)", "cost": 100.00, "limit_per_5h": 75, "quota_basis": "published_range_lower_bound", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "Published range: 75-400 local messages per 5h"},
        {"name": "ChatGPT Pro $200 (GPT-5.5, 20x)", "cost": 200.00, "limit_per_5h": 300, "quota_basis": "published_range_lower_bound", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "Published range: 300-1,600 local messages per 5h"},
        {"name": "ChatGPT Plus (GPT-5.4)", "cost": 20.00, "limit_per_5h": 20, "quota_basis": "published_range_lower_bound", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "Published range: 20-100 local messages per 5h"},
        {"name": "ChatGPT Pro $100 (GPT-5.4, 5x)", "cost": 100.00, "limit_per_5h": 100, "quota_basis": "published_range_lower_bound", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "Published range: 100-500 local messages per 5h"},
        {"name": "ChatGPT Pro $200 (GPT-5.4, 20x)", "cost": 200.00, "limit_per_5h": 400, "quota_basis": "published_range_lower_bound", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "Published range: 400-2,000 local messages per 5h"},
        {"name": "ChatGPT Plus (GPT-5.4-mini)", "cost": 20.00, "limit_per_5h": 60, "quota_basis": "published_range_lower_bound", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "Published range: 60-350 local messages per 5h"},
        {"name": "ChatGPT Pro $100 (GPT-5.4-mini, 5x)", "cost": 100.00, "limit_per_5h": 300, "quota_basis": "published_range_lower_bound", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "Published range: 300-1,750 local messages per 5h"},
        {"name": "ChatGPT Pro $200 (GPT-5.4-mini, 20x)", "cost": 200.00, "limit_per_5h": 1200, "quota_basis": "published_range_lower_bound", "estimate": True, "source": "https://developers.openai.com/codex/pricing", "notes": "Published range: 1,200-7,000 local messages per 5h"},

        {"name": "Claude Free", "cost": 0.00, "quota_basis": "variable_usage", "source": "https://claude.com/pricing", "notes": "No fixed message count; usage depends on model, task, and context"},
        {"name": "Claude Pro", "cost": 20.00, "quota_basis": "variable_usage", "source": "https://claude.com/pricing", "notes": "$17/month effective annual price is documented separately"},
        {"name": "Claude Max 5x", "cost": 100.00, "quota_basis": "variable_usage", "source": "https://claude.com/pricing", "notes": "5x Pro usage; no fixed request count published"},
        {"name": "Claude Max 20x", "cost": 200.00, "quota_basis": "variable_usage", "source": "https://claude.com/pricing", "notes": "20x Pro usage; no fixed request count published"},

        {"name": "MiniMax Plus", "cost": 20.00, "quota_basis": "variable_usage", "source": "https://platform.minimax.io/docs/guides/pricing-token-plan", "notes": "3-4 agent usage descriptor; no fixed request quota"},
        {"name": "MiniMax Max", "cost": 50.00, "quota_basis": "variable_usage", "source": "https://platform.minimax.io/docs/guides/pricing-token-plan", "notes": "4-5 agent usage descriptor; no fixed request quota"},
        {"name": "MiniMax Ultra", "cost": 120.00, "quota_basis": "variable_usage", "source": "https://platform.minimax.io/docs/guides/pricing-token-plan", "notes": "6-7 agent usage descriptor; no fixed request quota"},

        {"name": "OpenRouter Free", "cost": 0.00, "limit_daily": 50, "quota_basis": "published_request", "source": "https://openrouter.ai/docs/limits", "notes": "Free model variants; under $10 lifetime credits"},
        {"name": "OpenRouter Free ($10+ credits)", "cost": 0.00, "limit_daily": 1000, "quota_basis": "published_request", "source": "https://openrouter.ai/docs/limits", "notes": "Free model variants; requires at least $10 lifetime credits"},

        {"name": "Kimi Moderato", "cost": 19.00, "limit_per_5h": 300, "credits_monthly": 60, "quota_basis": "benchmark_request", "estimate": True, "source": "https://www.kimi.ai/help/membership/membership-pricing", "notes": "Approximate lower-tier Kimi Code estimate; 60 shared monthly agent credits; Code docs publish roughly 300-1,200 requests per 5h"},
        {"name": "Kimi Allegretto", "cost": 39.00, "limit_per_5h": 500, "credits_monthly": 150, "quota_basis": "benchmark_request", "estimate": True, "source": "https://www.kimi.ai/help/membership/membership-pricing", "notes": "Approximate Kimi Code estimate; 150 shared monthly agent credits; quota is shared with Kimi membership"},
        {"name": "Kimi Allegro", "cost": 99.00, "limit_per_5h": 800, "credits_monthly": 360, "quota_basis": "benchmark_request", "estimate": True, "source": "https://www.kimi.ai/help/membership/membership-pricing", "notes": "Approximate Kimi Code estimate; 360 shared monthly agent credits; quota is shared with Kimi membership"},
        {"name": "Kimi Vivace", "cost": 199.00, "limit_per_5h": 1200, "credits_monthly": 720, "quota_basis": "benchmark_request", "estimate": True, "source": "https://www.kimi.ai/help/membership/membership-pricing", "notes": "Approximate upper-tier Kimi Code estimate; 720 shared monthly agent credits; quota is shared with Kimi membership"},

        {"name": "Alibaba Cloud Studio Pro", "cost": 50.00, "limit_per_5h": 6000, "limit_weekly": 45000, "limit_monthly": 90000, "quota_basis": "published_request", "source": "https://www.alibabacloud.com/help/en/model-studio/coding-plan", "notes": "Each query may consume multiple model calls; Lite is no longer available to new subscribers"},
        {"name": "Z.ai Lite (GLM-5.3 benchmark)", "cost": 18.00, "credit_limit_per_5h": 2000, "credit_limit_weekly": 10000, "benchmark_credits_per_request": ZAI_CREDITS_PER_BENCHMARK_REQUEST, "quota_basis": "benchmark_credits", "estimate": True, "source": "https://docs.z.ai/devpack/overview", "notes": "2,000/10,000 credits; request estimate uses GLM-5.3 and peak multipliers"},
        {"name": "Z.ai Pro (GLM-5.3 benchmark)", "cost": 72.00, "credit_limit_per_5h": 12000, "credit_limit_weekly": 60000, "benchmark_credits_per_request": ZAI_CREDITS_PER_BENCHMARK_REQUEST, "quota_basis": "benchmark_credits", "estimate": True, "source": "https://docs.z.ai/devpack/overview", "notes": "12,000/60,000 credits; request estimate uses GLM-5.3 and peak multipliers"},
        {"name": "Z.ai Max (GLM-5.3 benchmark)", "cost": 160.00, "credit_limit_per_5h": 28000, "credit_limit_weekly": 140000, "benchmark_credits_per_request": ZAI_CREDITS_PER_BENCHMARK_REQUEST, "quota_basis": "benchmark_credits", "estimate": True, "source": "https://docs.z.ai/devpack/overview", "notes": "28,000/140,000 credits; request estimate uses GLM-5.3 and peak multipliers"},

        {"name": "Regolo Core", "cost": 43.00, "tokens_daily": 20000000, "tokens_monthly": 600000000, "quota_basis": "benchmark_tokens", "estimate": True, "source": "https://regolo.ai/pricing/", "notes": "EUR 39/month; 20M tokens/day and up to 600M tokens/month, before VAT"},
        {"name": "Regolo Boost", "cost": 98.00, "tokens_daily": 50000000, "tokens_monthly": 1500000000, "quota_basis": "benchmark_tokens", "estimate": True, "source": "https://regolo.ai/pricing/", "notes": "EUR 89/month; 50M tokens/day and up to 1.5B tokens/month, before VAT"},
        {"name": "Regolo Pro", "cost": 186.00, "tokens_daily": 100000000, "tokens_monthly": 3000000000, "quota_basis": "benchmark_tokens", "estimate": True, "source": "https://regolo.ai/pricing/", "notes": "EUR 169/month; 100M tokens/day and up to 3B tokens/month, before VAT"},
        {"name": "Regolo Scale", "cost": 352.00, "tokens_daily": 200000000, "tokens_monthly": 6000000000, "quota_basis": "benchmark_tokens", "estimate": True, "source": "https://regolo.ai/pricing/", "notes": "EUR 319/month; 200M tokens/day and up to 6B tokens/month, before VAT"},

        {"name": "StepFun Flash Mini", "cost": 6.99, "credits_monthly": 400000000, "benchmark_value_usd": 400000000 / 7000000, "quota_basis": "credit_allowance", "estimate": True, "source": "https://platform.stepfun.ai/docs/en/step-plan/overview", "notes": "400M monthly credits; old request-based Coding Plan replaced by Token Plan"},
        {"name": "StepFun Flash Plus", "cost": 9.99, "credits_monthly": 1600000000, "benchmark_value_usd": 1600000000 / 7000000, "quota_basis": "credit_allowance", "estimate": True, "source": "https://platform.stepfun.ai/docs/en/step-plan/overview", "notes": "1.6B monthly credits; old request-based Coding Plan replaced by Token Plan"},
        {"name": "StepFun Flash Pro", "cost": 29.00, "credits_monthly": 8000000000, "benchmark_value_usd": 8000000000 / 7000000, "quota_basis": "credit_allowance", "estimate": True, "source": "https://platform.stepfun.ai/docs/en/step-plan/overview", "notes": "8B monthly credits; old request-based Coding Plan replaced by Token Plan"},
        {"name": "StepFun Flash Max", "cost": 99.00, "credits_monthly": 40000000000, "benchmark_value_usd": 40000000000 / 7000000, "quota_basis": "credit_allowance", "estimate": True, "source": "https://platform.stepfun.ai/docs/en/step-plan/overview", "notes": "40B monthly credits; old request-based Coding Plan replaced by Token Plan"},

        {"name": "Baidu Comate Personal Professional", "cost": 100 / 7.2, "benchmark_value_usd": 55 / 7.2, "quota_basis": "credit_allowance", "estimate": True, "source": "https://cloud.baidu.com/doc/COMATE/s/rlnvnio4a", "notes": "CNY 100/month with CNY 55 agent credits; USD values use 7.2 CNY/USD"},
        {"name": "Baidu Comate Personal Flagship", "cost": 299 / 7.2, "benchmark_value_usd": 199 / 7.2, "quota_basis": "credit_allowance", "estimate": True, "source": "https://cloud.baidu.com/doc/COMATE/s/rlnvnio4a", "notes": "CNY 299/month with CNY 199 agent credits; USD values use 7.2 CNY/USD"},
        {"name": "BytePlus Lite", "cost": 10.00, "limit_per_5h": 1900, "limit_weekly": 12000, "limit_monthly": 24000, "quota_basis": "published_request", "source": "https://docs.byteplus.com/en/docs/ModelArk/1925114", "notes": "Current Coding Plan quota; approximately 5-15 model calls per user prompt"},
        {"name": "BytePlus Pro", "cost": 50.00, "limit_per_5h": 9500, "limit_weekly": 60000, "limit_monthly": 120000, "quota_basis": "published_request", "source": "https://docs.byteplus.com/en/docs/ModelArk/1925114", "notes": "Current Coding Plan quota; approximately 5x Lite"},

        {"name": "routing.run Basic", "cost": 10.00, "benchmark_value_usd": 10.00, "quota_basis": "credit_allowance", "estimate": True, "source": "https://routing.run/pricing", "notes": "$10/month includes $10 routing credit; usage-based with no fixed request quota"},
        {"name": "Standard Compute Economy", "cost": 39.00, "quota_basis": "variable_compute", "source": "https://standardcompute.com/", "notes": "Flat-rate smart routing with a private monthly compute budget; no public numeric request quota"},
        {"name": "Standard Compute Standard", "cost": 89.00, "quota_basis": "variable_compute", "source": "https://standardcompute.com/", "notes": "Flat-rate smart routing with a private monthly compute budget; no public numeric request quota"},
        {"name": "Standard Compute Max", "cost": 249.00, "quota_basis": "variable_compute", "source": "https://standardcompute.com/", "notes": "Flat-rate smart routing with a private monthly compute budget; no public numeric request quota"},
        {"name": "Featherless Chat", "cost": 25.00, "concurrent_units": 4, "quota_basis": "concurrency", "source": "https://featherless.ai/docs/plans", "notes": "Unlimited monthly requests; four concurrent units, context up to 32K, model-dependent concurrency"},
        {"name": "DevPass Lite", "cost": 29.00, "benchmark_value_usd": 58.00, "quota_basis": "credit_allowance", "estimate": True, "source": "https://devpass.llmgateway.io/pricing", "notes": "2x provider-rate usage; 10% weekly frontier fair-use allowance"},
        {"name": "DevPass Pro", "cost": 79.00, "benchmark_value_usd": 158.00, "quota_basis": "credit_allowance", "estimate": True, "source": "https://devpass.llmgateway.io/pricing", "notes": "2x provider-rate usage; 12% weekly frontier fair-use allowance"},
        {"name": "DevPass Max", "cost": 179.00, "benchmark_value_usd": 358.00, "quota_basis": "credit_allowance", "estimate": True, "source": "https://devpass.llmgateway.io/pricing", "notes": "2x provider-rate usage; 15% weekly frontier fair-use allowance"},
        {"name": "Ollama Cloud Pro", "cost": 20.00, "quota_basis": "variable_usage", "source": "https://ollama.com/pricing", "notes": "Usage is model- and token-dependent; session and weekly limits are not published numerically"},
        {"name": "Neuralwatt Basic", "cost": 20.00, "energy_kwh": 2.35, "quota_basis": "energy", "source": "https://portal.neuralwatt.com/pricing", "notes": "2.35 kWh/month; energy allocation, not a request quota"},
        {"name": "Neuralwatt Standard", "cost": 50.00, "energy_kwh": 6.25, "quota_basis": "energy", "source": "https://portal.neuralwatt.com/pricing", "notes": "6.25 kWh/month; energy allocation, not a request quota"},
        {"name": "Neuralwatt Pro", "cost": 100.00, "energy_kwh": 13.33, "quota_basis": "energy", "source": "https://portal.neuralwatt.com/pricing", "notes": "13.33 kWh/month; energy allocation, not a request quota"},
        {"name": "Neuralwatt Max", "cost": 200.00, "energy_kwh": 28.57, "quota_basis": "energy", "source": "https://portal.neuralwatt.com/pricing", "notes": "28.57 kWh/month; energy allocation, not a request quota"},

        {"name": "Awan LLM Lite (small models)", "cost": 0.00, "limit_daily": 200, "quota_basis": "published_request", "source": "https://awanllm.com/pricing", "notes": "Free tier; small-model quota"},
        {"name": "Awan LLM Lite (medium models)", "cost": 0.00, "limit_daily": 10, "quota_basis": "published_request", "source": "https://awanllm.com/pricing", "notes": "Free tier; medium-model quota"},
        {"name": "Awan LLM Lite (large models)", "cost": 0.00, "limit_daily": 10, "quota_basis": "published_request", "source": "https://awanllm.com/pricing", "notes": "Free tier; large-model quota"},
        {"name": "Awan LLM Core (small models)", "cost": 5.00, "limit_daily": 5000, "quota_basis": "published_request", "source": "https://awanllm.com/pricing", "notes": "Small-model quota; 20 requests/minute"},
        {"name": "Awan LLM Core (medium models)", "cost": 5.00, "limit_daily": 3000, "quota_basis": "published_request", "source": "https://awanllm.com/pricing", "notes": "Medium-model quota; 20 requests/minute"},
        {"name": "Awan LLM Core (large models)", "cost": 5.00, "limit_daily": 10, "quota_basis": "published_request", "source": "https://awanllm.com/pricing", "notes": "Large-model quota; 20 requests/minute"},
        {"name": "Awan LLM Plus (small models)", "cost": 10.00, "limit_daily": 10000, "quota_basis": "published_request", "source": "https://awanllm.com/pricing", "notes": "Small-model quota; 50 requests/minute"},
        {"name": "Awan LLM Plus (medium models)", "cost": 10.00, "limit_daily": 6000, "quota_basis": "published_request", "source": "https://awanllm.com/pricing", "notes": "Medium-model quota; 50 requests/minute"},
        {"name": "Awan LLM Plus (large models)", "cost": 10.00, "limit_daily": 2000, "quota_basis": "published_request", "source": "https://awanllm.com/pricing", "notes": "Large-model quota; 50 requests/minute"},
        {"name": "Awan LLM Pro (small models)", "cost": 20.00, "limit_daily": 80000, "quota_basis": "published_request", "source": "https://awanllm.com/pricing", "notes": "Small-model quota; 100 requests/minute"},
        {"name": "Awan LLM Pro (medium models)", "cost": 20.00, "limit_daily": 40000, "quota_basis": "published_request", "source": "https://awanllm.com/pricing", "notes": "Medium-model quota; 100 requests/minute"},
        {"name": "Awan LLM Pro (large models)", "cost": 20.00, "limit_daily": 30000, "quota_basis": "published_request", "source": "https://awanllm.com/pricing", "notes": "Large-model quota; 100 requests/minute"},
        {"name": "Awan LLM Max", "cost": 80.00, "quota_basis": "unlimited_usage", "source": "https://awanllm.com/pricing", "notes": "Unlimited requests/day for all model sizes; no finite CPR denominator"},
    ]

    # OpenCode publishes model-specific request estimates, token profiles,
    # and usage budgets. Keep one row per model so the comparison is useful
    # instead of hiding the plan's large model-to-model differences.
    opencode_go_estimates = [
        ("Grok 4.5", 120, 300, 600, 1100, 71500, 220, 15),
        ("GPT-5.6 Luna", 2050, 5100, 10250, 1000, 50000, 220, 15),
        ("GLM-5.3", 220, 540, 1080, 700, 52000, 150, 15),
        ("GLM-5.2", 880, 2150, 4300, 700, 52000, 150, 60),
        ("GLM-5.1", 880, 2150, 4300, 700, 52000, 150, 60),
        ("Kimi K3", 110, 250, 490, 1050, 76500, 300, 15),
        ("Kimi K2.7 Code", 1350, 3380, 6750, 870, 55000, 200, 60),
        ("Kimi K2.6", 1150, 2880, 5750, 870, 55000, 200, 60),
        ("MiMo-V2.5", 30100, 75200, 150400, 830, 71500, 295, 60),
        ("MiMo-V2.5-Pro", 3250, 8150, 16300, 790, 86000, 305, 15),
        ("MiniMax M3", 3200, 8000, 16000, 510, 56000, 190, 60),
        ("MiniMax M2.7", 3400, 8500, 17000, 300, 55000, 125, 60),
        ("Qwen3.8 Max", 160, 400, 810, 420, 66000, 200, 15),
        ("Qwen3.7 Max", 340, 840, 1690, 420, 66000, 200, 60),
        ("Qwen3.7 Plus", 4300, 10800, 21600, 500, 57000, 190, 60),
        ("Qwen3.6 Plus", 3300, 8200, 16300, 500, 57000, 190, 60),
        ("DeepSeek V4 Pro", 1050, 2600, 5200, 750, 82000, 290, 15),
        ("DeepSeek V4 Flash", 7600, 18900, 37800, 410, 71300, 310, 30),
        ("Hy3", 4300, 10750, 21500, 830, 71500, 295, 60),
    ]
    opencode_go_peak_prices = {
        "Grok 4.5": (2.00, 0.30, 6.00),
        "GPT-5.6 Luna": (0.20, 0.02, 1.20),
        "GLM-5.3": (1.40, 0.26, 4.40),
        "GLM-5.2": (1.40, 0.26, 4.40),
        "GLM-5.1": (1.40, 0.26, 4.40),
        "Kimi K3": (3.00, 0.30, 15.00),
        "Kimi K2.7 Code": (0.95, 0.19, 4.00),
        "Kimi K2.6": (0.95, 0.16, 4.00),
        "MiMo-V2.5": (0.14, 0.0028, 0.28),
        "MiMo-V2.5-Pro": (0.435, 0.003625, 0.87),
        "MiniMax M3": (0.30, 0.06, 1.20),
        "MiniMax M2.7": (0.30, 0.06, 1.20),
        "Qwen3.8 Max": (2.00, 0.25, 6.00),
        "Qwen3.7 Max": (2.50, 0.50, 7.50),
        "Qwen3.7 Plus": (0.40, 0.04, 1.60),
        "Qwen3.6 Plus": (0.50, 0.05, 3.00),
        "DeepSeek V4 Pro": (1.32, 0.044, 3.96),
        "DeepSeek V4 Flash": (0.44, 0.014, 1.32),
        "Hy3": (0.14, 0.035, 0.58),
    }
    for model, limit_p5, limit_wk, limit_mo, fresh_input, cached_input, output, usage_budget in opencode_go_estimates:
        input_price, cached_price, output_price = opencode_go_peak_prices[model]
        subscriptions.append({
            "name": f"OpenCode Go ({model})",
            "model": model,
            "cost": 10.00,
            "limit_per_5h": limit_p5,
            "limit_weekly": limit_wk,
            "limit_monthly": limit_mo,
            "usage_limit_per_5h_usd": 12.00,
            "usage_limit_weekly_usd": 30.00,
            "usage_limit_monthly_usd": 60.00,
            "usage_budget_usd": usage_budget,
            "benchmark_fresh_input_tokens": fresh_input,
            "benchmark_cached_input_tokens": cached_input,
            "benchmark_output_tokens": output,
            "worst_case_input_price_per_million": input_price,
            "worst_case_cached_price_per_million": cached_price,
            "worst_case_output_price_per_million": output_price,
            "quota_basis": "published_model_estimate",
            "estimate": True,
            "source": "https://opencode.ai/docs/go/",
            "notes": "Official model-specific typical-use request estimate; counts vary by model and token profile",
        })

    # Synthetic: three subscription tiers (Go $9/mo, Standard $30/mo, Big $90/mo).
    # Limits are weekly credits that regenerate continuously (2% of the weekly limit
    # every ~3.4 hours; full regeneration in one week). There are no 5-hour or monthly
    # request limits. The pricing page publishes a monthly token allowance per model
    # per plan (tokensByPlan), which the calculator converts to a benchmark request
    # estimate. Extra usage is billed at usage-based, subscription-discounted rates.
    # Fast mode (2x credits and speed) and Infinite mode (uncounted, slower, DeepSeek
    # V4.1 Flash only) are included; Infinite mode is Beta on the Big plan.
    synthetic_plans = [
        ("Synthetic Go", "go", 9.00, "Generous limits and reliable access"),
        ("Synthetic Standard", "standard", 30.00, "Larger limits for more demanding projects"),
        ("Synthetic Big", "big", 90.00, "Biggest limits for the biggest projects"),
    ]
    synthetic_models = [
        ("openai/gpt-oss-120b", "gpt-oss-120b", False, 2_195_121_951, 7_317_073_171, 21_951_219_512),
        ("zai-org/GLM-5.3-Flash", "GLM-5.3-Flash", False, 305_084_746, 1_016_949_153, 3_050_847_458),
        ("zai-org/GLM-4.7-Flash", "GLM-4.7-Flash", False, 2_195_121_951, 7_317_073_171, 21_951_219_512),
        ("deepseek-ai/DeepSeek-V4.1-Flash", "DeepSeek-V4.1-Flash", False, 810_810_811, 2_702_702_703, 8_108_108_108),
        ("deepseek-ai/DeepSeek-V4.1-Flash-1017", "DeepSeek-V4.1-Flash-1017", True, 810_810_811, 2_702_702_703, 8_108_108_108),
        ("zai-org/GLM-5.3", "GLM-5.3", True, 74_380_165, 247_933_884, 743_801_653),
        ("nvidia/NVIDIA-Nemotron-3-Super-120B-A12B-NVFP4", "Nemotron-3-Super-120B", False, 290_322_581, 967_741_935, 2_903_225_806),
        ("Qwen/Qwen3.8-27B", "Qwen3.8-27B", False, 117_340_287, 391_134_289, 1_173_402_868),
        ("moonshotai/Kimi-K3", "Kimi-K3", False, 21_582_734, 71_942_446, 215_827_338),
    ]
    for plan_name, plan_key, plan_cost, plan_desc in synthetic_plans:
        for model_id, model_short, beta, go_tok, std_tok, big_tok in synthetic_models:
            tokens = {"go": go_tok, "standard": std_tok, "big": big_tok}[plan_key]
            notes = (
                f"{plan_desc}. ${plan_cost:.0f}/month; weekly credit limit regenerates "
                "(2% every ~3.4 h, full reset in 1 week); no 5-hour or monthly limits. "
                "Token allowance is per model and is the published monthly equivalent; "
                "discounted subscription rates apply. Fast mode (2x credits and speed) "
                "and Infinite mode (uncounted, slower, DeepSeek V4.1 Flash only) included."
            )
            if beta:
                notes += " Model is in Beta."
            subscriptions.append({
                "name": f"Synthetic {plan_name.split(' ', 1)[1]} ({model_short})",
                "model": model_id,
                "cost": plan_cost,
                "tokens_monthly": tokens,
                "quota_basis": "benchmark_tokens",
                "estimate": True,
                "source": "https://synthetic.new/pricing",
                "notes": notes,
            })

    # Charm Hyper: credits refresh weekly (Sunday 00:00 UTC) with a 5-hour rolling window.
    # 1 Hypercredit = $0.05 of inference; every plan includes all models + Prism routing.
    # Personal plans are billed per month. Monthly inference value = weekly inference * 4.4 weeks.
    charm_rows = [
        ("Charm Hyper Shred Diet", 10.00, 180, 9.00, 100, 2, "$10/month; 180 Hypercredits/week (≈$9.00 inference/week); 100 credits per 5-hour window; 2 concurrent requests"),
        ("Charm Hyper Shred Classic", 20.00, 250, 12.50, 150, 3, "$20/month; 250 Hypercredits/week (≈$12.50 inference/week); 150 credits per 5-hour window; 3 concurrent requests"),
        ("Charm Hyper Shred Energy", 50.00, 400, 20.00, 250, 4, "$50/month; 400 Hypercredits/week (≈$20.00 inference/week); 250 credits per 5-hour window; 4 concurrent requests"),
        ("Charm Hyper Shred Nitro", 100.00, 690, 34.50, 400, 8, "$100/month; 690 Hypercredits/week (≈$34.50 inference/week); 400 credits per 5-hour window; 8 concurrent requests"),
        ("Charm Hyper Shred Animal", 200.00, 1200, 60.00, 700, 12, "$200/month; 1,200 Hypercredits/week (≈$60.00 inference/week); 700 credits per 5-hour window; 12 concurrent requests"),
    ]
    for name, cost, credits_week, inference_week, credits_5h, concurrent, notes in charm_rows:
        subscriptions.append({
            "name": name,
            "cost": cost,
            "benchmark_value_usd": inference_week * WORKING_WEEKS_PER_MONTH,
            "quota_basis": "credit_allowance",
            "estimate": True,
            "source": "https://hyper.charm.land/docs/plans-billing.html",
            "notes": notes + ". Credits refresh weekly (Sunday 00:00 UTC) with a 5-hour rolling window; 1 Hypercredit = $0.05 of inference. Team plans (per-user, ZDR) and Pay As You Go prepaid bundles (from $5) also available.",
            "limit_per_5h": credits_5h,
            "concurrent_units": concurrent,
        })
    # Free tier is now Pay As You Go: no fixed subscription credit allocation; buy prepaid
    # bundles from $5 or enable auto top-up. No honest request denominator, so not ranked.
    subscriptions.append({
        "name": "Charm Hyper Free (Pay As You Go)",
        "cost": 0.00,
        "quota_basis": "variable_usage",
        "source": "https://hyper.charm.land/docs/plans-billing.html",
        "notes": "No fixed subscription credit allocation; spend prepaid Hypercredits purchased from $5 (never expire, always ZDR, no rate limits). No published request quota.",
    })

    return subscriptions

def calculate_api_cost_per_request(pricing):
    prompt_price = float(pricing.get("prompt", 0) or 0)
    completion_price = float(pricing.get("completion", 0) or 0)

    cached_price = pricing.get("prompt_cached", None)
    if cached_price is None:
        cached_price = pricing.get("input_cache_read", None)
    if cached_price is None:
        cached_price = prompt_price * 0.50
    else:
        cached_price = float(cached_price)

    cached_tokens = AVG_INPUT_TOKENS * CACHE_HIT_RATE
    uncached_tokens = AVG_INPUT_TOKENS * (1.0 - CACHE_HIT_RATE)

    return ((uncached_tokens * prompt_price) + (cached_tokens * cached_price) + (AVG_OUTPUT_TOKENS * completion_price))


def _limits_from_credits(sub):
    """Convert credit quotas to conservative request estimates when possible."""
    limits = {
        "limit_per_5h": sub.get("limit_per_5h"),
        "limit_weekly": sub.get("limit_weekly"),
        "limit_monthly": sub.get("limit_monthly"),
        "limit_daily": sub.get("limit_daily"),
    }
    credits_per_request = sub.get("benchmark_credits_per_request")
    if credits_per_request is None or credits_per_request <= 0:
        return limits

    for limit_name, credit_name in (
        ("limit_per_5h", "credit_limit_per_5h"),
        ("limit_weekly", "credit_limit_weekly"),
        ("limit_monthly", "credit_limit_monthly"),
        ("limit_daily", "credit_limit_daily"),
    ):
        credits = sub.get(credit_name)
        if credits is not None:
            limits[limit_name] = int(credits / credits_per_request)

    return limits


def _monthly_capacity_from_credits(sub, credits_per_request):
    if credits_per_request is None or credits_per_request <= 0:
        return None

    capacities = []
    for credit_name, multiplier in (
        ("credit_limit_per_5h", BLOCKS_OF_5H_PER_MONTH),
        ("credit_limit_weekly", WORKING_WEEKS_PER_MONTH),
        ("credit_limit_monthly", 1),
        ("credit_limit_daily", DAILY_BLOCKS_PER_MONTH),
    ):
        credits = sub.get(credit_name)
        if credits is not None:
            capacities.append(int(credits / credits_per_request) * multiplier)
    return min(capacities) if capacities else None


def _token_capacities(sub):
    """Return monthly request estimates for published token allowances."""
    capacities = []
    if sub.get("tokens_daily") is not None:
        capacities.append(int(sub["tokens_daily"] * DAILY_BLOCKS_PER_MONTH / BENCHMARK_REQUEST_TOKENS))
    if sub.get("tokens_weekly") is not None:
        capacities.append(int(sub["tokens_weekly"] * WORKING_WEEKS_PER_MONTH / BENCHMARK_REQUEST_TOKENS))
    if sub.get("tokens_monthly") is not None:
        capacities.append(int(sub["tokens_monthly"] / BENCHMARK_REQUEST_TOKENS))
    return min(capacities) if capacities else None


def _subscription_result(sub):
    cost = sub["cost"]
    limits = _limits_from_credits(sub)
    limit_p5 = limits["limit_per_5h"]
    limit_wk = limits["limit_weekly"]
    limit_mo = limits["limit_monthly"]
    limit_dy = limits["limit_daily"]

    cap_p5 = int(limit_p5 * BLOCKS_OF_5H_PER_MONTH) if limit_p5 is not None else None
    cap_wk = int(limit_wk * WORKING_WEEKS_PER_MONTH) if limit_wk is not None else None
    cap_mo = limit_mo
    cap_dy = int(limit_dy * DAILY_BLOCKS_PER_MONTH) if limit_dy is not None else None
    request_capacities = [cap for cap in (cap_p5, cap_wk, cap_mo, cap_dy) if cap is not None and cap > 0]
    effective_capacity = min(request_capacities) if request_capacities else None

    cpr_p5 = (cost / cap_p5) if cap_p5 is not None and cap_p5 > 0 else None
    cpr_wk = (cost / cap_wk) if cap_wk is not None and cap_wk > 0 else None
    cpr_mo = (cost / cap_mo) if cap_mo is not None and cap_mo > 0 else None
    cpr_dy = (cost / cap_dy) if cap_dy is not None and cap_dy > 0 else None

    benchmark_capacity = None
    benchmark_basis = None
    token_capacity = _token_capacities(sub)
    if token_capacity is not None:
        benchmark_capacity = token_capacity
        benchmark_basis = f"{BENCHMARK_REQUEST_TOKENS:,} tokens/request benchmark"
    elif sub.get("benchmark_value_usd") is not None and BENCHMARK_REQUEST_COST > 0:
        benchmark_capacity = sub["benchmark_value_usd"] / BENCHMARK_REQUEST_COST
        benchmark_basis = f"{BENCHMARK_MODEL} direct-API equivalent at ${BENCHMARK_REQUEST_COST:.4f}/request"
    elif effective_capacity is not None and sub.get("quota_basis") != "published_request":
        benchmark_capacity = effective_capacity
        benchmark_basis = sub.get("notes", "Provider estimate")

    benchmark_cpr = (cost / benchmark_capacity) if benchmark_capacity is not None and benchmark_capacity > 0 else None
    published_cpr = (cost / effective_capacity) if effective_capacity is not None and sub.get("quota_basis") == "published_request" else None
    benchmark_fresh_input = sub.get("benchmark_fresh_input_tokens")
    benchmark_cached_input = sub.get("benchmark_cached_input_tokens")
    benchmark_output = sub.get("benchmark_output_tokens")
    benchmark_tokens_per_request = None
    benchmark_monthly_tokens = None
    if benchmark_capacity is not None:
        benchmark_fresh_input = benchmark_fresh_input if benchmark_fresh_input is not None else AVG_INPUT_TOKENS * (1.0 - CACHE_HIT_RATE)
        benchmark_cached_input = benchmark_cached_input if benchmark_cached_input is not None else AVG_INPUT_TOKENS * CACHE_HIT_RATE
        benchmark_output = benchmark_output if benchmark_output is not None else AVG_OUTPUT_TOKENS
        benchmark_tokens_per_request = benchmark_fresh_input + benchmark_cached_input + benchmark_output
        benchmark_monthly_tokens = benchmark_capacity * benchmark_tokens_per_request

    worst_case_capacity = None
    worst_case_basis = None
    worst_case_input_price = sub.get("worst_case_input_price_per_million")
    worst_case_cached_price = sub.get("worst_case_cached_price_per_million")
    worst_case_output_price = sub.get("worst_case_output_price_per_million")
    if sub.get("usage_budget_usd") is not None and worst_case_input_price is not None and worst_case_cached_price is not None and worst_case_output_price is not None:
        total_input_tokens = (benchmark_fresh_input or AVG_INPUT_TOKENS) + (benchmark_cached_input or 0)
        worst_case_fresh_input = total_input_tokens * (1.0 - WORST_CASE_CACHE_HIT_RATE)
        worst_case_cached_input = total_input_tokens * WORST_CASE_CACHE_HIT_RATE
        worst_case_request_cost = (
            (worst_case_fresh_input * worst_case_input_price)
            + (worst_case_cached_input * worst_case_cached_price)
            + (benchmark_output or AVG_OUTPUT_TOKENS) * worst_case_output_price
        ) / 1000000
        if worst_case_request_cost > 0:
            worst_case_capacity = sub["usage_budget_usd"] / worst_case_request_cost
            worst_case_basis = "Provider model budget at peak list price with a 50% cache-hit floor"
    elif sub.get("benchmark_credits_per_request") is not None:
        worst_case_capacity = _monthly_capacity_from_credits(sub, ZAI_CREDITS_PER_WORST_CASE_REQUEST)
        worst_case_basis = "Provider credits at peak multipliers with a 50% cache-hit floor"
    elif sub.get("benchmark_value_usd") is not None and WORST_CASE_REQUEST_COST > 0:
        worst_case_capacity = sub["benchmark_value_usd"] / WORST_CASE_REQUEST_COST
        worst_case_basis = f"{BENCHMARK_MODEL} direct-API equivalent at ${WORST_CASE_REQUEST_COST:.4f}/request with a 50% cache-hit floor"
    elif token_capacity is not None:
        worst_case_capacity = token_capacity
        worst_case_basis = "Published token allowance; request count uses the same token profile"

    worst_case_cpr = (cost / worst_case_capacity) if worst_case_capacity is not None and worst_case_capacity > 0 else None
    worst_case_monthly_tokens = worst_case_capacity * benchmark_tokens_per_request if worst_case_capacity is not None and benchmark_tokens_per_request is not None else None

    return {
        "Solution": sub["name"],
        "Type": "Subscription",
        "Model": sub.get("model", ""),
        "Monthly_Cost": cost,
        "Quota_Basis": sub.get("quota_basis", "unknown"),
        "Estimate": sub.get("estimate", False),
        "Source": sub.get("source", ""),
        "Notes": sub.get("notes", ""),
        "Limit_5h": limit_p5,
        "Limit_Weekly": limit_wk,
        "Limit_Monthly": limit_mo,
        "Limit_Daily": limit_dy,
        "Cap_5h": cap_p5,
        "Cap_Weekly": cap_wk,
        "Cap_Monthly": cap_mo,
        "Cap_Daily": cap_dy,
        "Effective_Monthly_Capacity": effective_capacity,
        "CPR_5h": cpr_p5,
        "CPR_Weekly": cpr_wk,
        "CPR_Monthly": cpr_mo,
        "CPR_Daily": cpr_dy,
        "Cost_Per_Request": published_cpr,
        "Benchmark_Monthly_Requests": benchmark_capacity,
        "Benchmark_Cost_Per_Request": benchmark_cpr,
        "Benchmark_Basis": benchmark_basis or "",
        "Benchmark_Fresh_Input_Tokens": benchmark_fresh_input,
        "Benchmark_Cached_Input_Tokens": benchmark_cached_input,
        "Benchmark_Output_Tokens": benchmark_output,
        "Benchmark_Tokens_Per_Request": benchmark_tokens_per_request,
        "Benchmark_Monthly_Tokens": benchmark_monthly_tokens,
        "Worst_Case_Monthly_Requests": worst_case_capacity,
        "Worst_Case_Cost_Per_Request": worst_case_cpr,
        "Worst_Case_Basis": worst_case_basis or "",
        "Worst_Case_Monthly_Tokens": worst_case_monthly_tokens,
        "Monthly_Usage_Value_USD": sub.get("benchmark_value_usd"),
        "Usage_Limit_5h_USD": sub.get("usage_limit_per_5h_usd"),
        "Usage_Limit_Weekly_USD": sub.get("usage_limit_weekly_usd"),
        "Usage_Limit_Monthly_USD": sub.get("usage_limit_monthly_usd"),
        "Model_Usage_Budget_USD": sub.get("usage_budget_usd"),
        "Credits_5h": sub.get("credit_limit_per_5h"),
        "Credits_Weekly": sub.get("credit_limit_weekly"),
        "Credits_Monthly": sub.get("credits_monthly") or sub.get("credit_limit_monthly"),
        "Tokens_Daily": sub.get("tokens_daily"),
        "Tokens_Weekly": sub.get("tokens_weekly"),
        "Tokens_Monthly": sub.get("tokens_monthly"),
        "Energy_kWh": sub.get("energy_kwh"),
        "Concurrent_Units": sub.get("concurrent_units"),
    }


def main():
    api_models = get_openrouter_pricing()
    subscriptions = get_subscriptions()
    results = []

    for sub in subscriptions:
        results.append(_subscription_result(sub))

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
            "Model": api.get("id", ""),
            "Monthly_Cost": 0.0,
            "Quota_Basis": "api_token_pricing",
            "Estimate": False,
            "Source": "https://openrouter.ai/api/v1/models",
            "Notes": "OpenRouter cached model pricing",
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
            "Effective_Monthly_Capacity": None,
            "Benchmark_Monthly_Requests": None,
            "Benchmark_Cost_Per_Request": None,
            "Benchmark_Basis": "",
            "Benchmark_Fresh_Input_Tokens": None,
            "Benchmark_Cached_Input_Tokens": None,
            "Benchmark_Output_Tokens": None,
            "Benchmark_Tokens_Per_Request": None,
            "Benchmark_Monthly_Tokens": None,
            "Worst_Case_Monthly_Requests": None,
            "Worst_Case_Cost_Per_Request": None,
            "Worst_Case_Basis": "",
            "Worst_Case_Monthly_Tokens": None,
            "Monthly_Usage_Value_USD": None,
            "Usage_Limit_5h_USD": None,
            "Usage_Limit_Weekly_USD": None,
            "Usage_Limit_Monthly_USD": None,
            "Model_Usage_Budget_USD": None,
            "Credits_5h": None,
            "Credits_Weekly": None,
            "Credits_Monthly": None,
            "Tokens_Daily": None,
            "Tokens_Weekly": None,
            "Tokens_Monthly": None,
            "Energy_kWh": None,
            "Concurrent_Units": None,
        })

    deepseek_pricing = [
        {
            "name": "DeepSeek Direct: deepseek-v4-flash (off-peak)",
            "pricing": {"prompt": "0.00000022", "completion": "0.00000066", "prompt_cached": "0.000000007"},
        },
        {
            "name": "DeepSeek Direct: deepseek-v4-flash (peak)",
            "pricing": {"prompt": "0.00000044", "completion": "0.00000132", "prompt_cached": "0.000000014"},
        },
        {
            "name": "DeepSeek Direct: deepseek-v4-pro (off-peak)",
            "pricing": {"prompt": "0.00000066", "completion": "0.00000198", "prompt_cached": "0.000000022"},
        },
        {
            "name": "DeepSeek Direct: deepseek-v4-pro (peak)",
            "pricing": {"prompt": "0.00000132", "completion": "0.00000396", "prompt_cached": "0.000000044"},
        },
    ]

    for ds in deepseek_pricing:
        cost_per_req = calculate_api_cost_per_request(ds["pricing"])
        results.append({
            "Solution": ds["name"],
            "Type": "API",
            "Model": ds["name"],
            "Monthly_Cost": 0.0,
            "Quota_Basis": "api_token_pricing",
            "Estimate": False,
            "Source": "https://api-docs.deepseek.com/quick_start/pricing",
            "Notes": "Direct API pricing; peak hours are 01:00-04:00 and 06:00-10:00 UTC",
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
            "Effective_Monthly_Capacity": None,
            "Benchmark_Monthly_Requests": None,
            "Benchmark_Cost_Per_Request": None,
            "Benchmark_Basis": "",
            "Benchmark_Fresh_Input_Tokens": None,
            "Benchmark_Cached_Input_Tokens": None,
            "Benchmark_Output_Tokens": None,
            "Benchmark_Tokens_Per_Request": None,
            "Benchmark_Monthly_Tokens": None,
            "Worst_Case_Monthly_Requests": None,
            "Worst_Case_Cost_Per_Request": None,
            "Worst_Case_Basis": "",
            "Worst_Case_Monthly_Tokens": None,
            "Monthly_Usage_Value_USD": None,
            "Usage_Limit_5h_USD": None,
            "Usage_Limit_Weekly_USD": None,
            "Usage_Limit_Monthly_USD": None,
            "Model_Usage_Budget_USD": None,
            "Credits_5h": None,
            "Credits_Weekly": None,
            "Credits_Monthly": None,
            "Tokens_Daily": None,
            "Tokens_Weekly": None,
            "Tokens_Monthly": None,
            "Energy_kWh": None,
            "Concurrent_Units": None,
        })

    def sort_key(x):
        if x["Cost_Per_Request"] is not None:
            return (0, x["Cost_Per_Request"], -(x.get("Effective_Monthly_Capacity") or 0), x["Solution"])
        if x["Benchmark_Cost_Per_Request"] is not None:
            return (1, x["Benchmark_Cost_Per_Request"], -(x.get("Benchmark_Monthly_Requests") or 0), x["Solution"])
        return (2, x["Monthly_Cost"], 0, x["Solution"])

    results.sort(key=sort_key)

    with open(CSV_OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow([
            "Solution", "Type", "Model", "Monthly Cost ($)", "Quota Basis", "Estimate", "Source", "Notes",
            "5-hour Limit", "Weekly Limit", "Monthly Limit", "Daily Limit",
            "5-hour Monthly Capacity", "Weekly Monthly Capacity", "Monthly Capacity", "Daily Monthly Capacity",
            "Effective Monthly Capacity",
            "5-hour Cost per Request ($)", "Weekly Cost per Request ($)", "Monthly Cost per Request ($)", "Daily Cost per Request ($)",
            "Cost per Request ($) - exact/comparable",
            "Benchmark Monthly Requests", "Benchmark Cost per Request ($)", "Benchmark Basis",
            "Fresh Input Tokens", "Cached Input Tokens", "Output Tokens", "Tokens per Benchmark Request", "Benchmark Monthly Tokens",
            "Worst-case Monthly Requests", "Worst-case Cost per Request ($)", "Worst-case Basis", "Worst-case Monthly Tokens",
            "Monthly Usage Value ($)", "5-hour Usage Budget ($)", "Weekly Usage Budget ($)", "Monthly Usage Budget ($)", "Model Usage Budget ($)",
            "5-hour Credits", "Weekly Credits", "Monthly Credits",
            "Daily Tokens", "Weekly Tokens", "Monthly Tokens", "Energy (kWh)", "Concurrent Units",
        ])
        for r in results:
            writer.writerow([
                r["Solution"],
                r["Type"],
                r["Model"],
                f"{r['Monthly_Cost']:.2f}",
                r["Quota_Basis"],
                "yes" if r["Estimate"] else "no",
                r["Source"],
                r["Notes"],
                r["Limit_5h"] if r["Limit_5h"] is not None else "",
                r["Limit_Weekly"] if r["Limit_Weekly"] is not None else "",
                r["Limit_Monthly"] if r["Limit_Monthly"] is not None else "",
                r["Limit_Daily"] if r["Limit_Daily"] is not None else "",
                r["Cap_5h"] if r["Cap_5h"] is not None else "",
                r["Cap_Weekly"] if r["Cap_Weekly"] is not None else "",
                r["Cap_Monthly"] if r["Cap_Monthly"] is not None else "",
                r["Cap_Daily"] if r["Cap_Daily"] is not None else "",
                r["Effective_Monthly_Capacity"] if r["Effective_Monthly_Capacity"] is not None else "",
                f"{r['CPR_5h']:.6f}" if r["CPR_5h"] is not None else "",
                f"{r['CPR_Weekly']:.6f}" if r["CPR_Weekly"] is not None else "",
                f"{r['CPR_Monthly']:.6f}" if r["CPR_Monthly"] is not None else "",
                f"{r['CPR_Daily']:.6f}" if r["CPR_Daily"] is not None else "",
                f"{r['Cost_Per_Request']:.6f}" if r["Cost_Per_Request"] is not None else "",
                f"{r['Benchmark_Monthly_Requests']:.2f}" if r["Benchmark_Monthly_Requests"] is not None else "",
                f"{r['Benchmark_Cost_Per_Request']:.6f}" if r["Benchmark_Cost_Per_Request"] is not None else "",
                r["Benchmark_Basis"],
                f"{r['Benchmark_Fresh_Input_Tokens']:.2f}" if r["Benchmark_Fresh_Input_Tokens"] is not None else "",
                f"{r['Benchmark_Cached_Input_Tokens']:.2f}" if r["Benchmark_Cached_Input_Tokens"] is not None else "",
                f"{r['Benchmark_Output_Tokens']:.2f}" if r["Benchmark_Output_Tokens"] is not None else "",
                f"{r['Benchmark_Tokens_Per_Request']:.2f}" if r["Benchmark_Tokens_Per_Request"] is not None else "",
                f"{r['Benchmark_Monthly_Tokens']:.2f}" if r["Benchmark_Monthly_Tokens"] is not None else "",
                f"{r['Worst_Case_Monthly_Requests']:.2f}" if r["Worst_Case_Monthly_Requests"] is not None else "",
                f"{r['Worst_Case_Cost_Per_Request']:.6f}" if r["Worst_Case_Cost_Per_Request"] is not None else "",
                r["Worst_Case_Basis"],
                f"{r['Worst_Case_Monthly_Tokens']:.2f}" if r["Worst_Case_Monthly_Tokens"] is not None else "",
                f"{r['Monthly_Usage_Value_USD']:.2f}" if r["Monthly_Usage_Value_USD"] is not None else "",
                f"{r['Usage_Limit_5h_USD']:.2f}" if r["Usage_Limit_5h_USD"] is not None else "",
                f"{r['Usage_Limit_Weekly_USD']:.2f}" if r["Usage_Limit_Weekly_USD"] is not None else "",
                f"{r['Usage_Limit_Monthly_USD']:.2f}" if r["Usage_Limit_Monthly_USD"] is not None else "",
                f"{r['Model_Usage_Budget_USD']:.2f}" if r["Model_Usage_Budget_USD"] is not None else "",
                r["Credits_5h"] if r["Credits_5h"] is not None else "",
                r["Credits_Weekly"] if r["Credits_Weekly"] is not None else "",
                r["Credits_Monthly"] if r["Credits_Monthly"] is not None else "",
                r["Tokens_Daily"] if r["Tokens_Daily"] is not None else "",
                r["Tokens_Weekly"] if r["Tokens_Weekly"] is not None else "",
                r["Tokens_Monthly"] if r["Tokens_Monthly"] is not None else "",
                r["Energy_kWh"] if r["Energy_kWh"] is not None else "",
                r["Concurrent_Units"] if r["Concurrent_Units"] is not None else "",
            ])

    print("Execution complete.")


if __name__ == "__main__":
    main()
