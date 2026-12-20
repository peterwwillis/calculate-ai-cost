#!/usr/bin/env python

import os
import json
import csv
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import audit
import catalog
import normalize

# Outputs live at the repo root regardless of the caller's working directory.
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE_FILE = os.path.join(ROOT_DIR, "openrouter_cache.json")
ENDPOINTS_CACHE_FILE = os.path.join(ROOT_DIR, "openrouter_endpoints_cache.json")
CSV_OUTPUT_FILE = os.path.join(ROOT_DIR, "subscription_vs_api_comparison.csv")
CACHE_MAX_AGE_DAYS = 7
OPENROUTER_ENDPOINTS_URL = "https://openrouter.ai/api/v1/models/{}/endpoints"

# Shared assumptions come from data/assumptions.json, never from a copy here.
_PROFILE = catalog.request_profile()
_MONTH = catalog.working_month()

# Assumptions for "Usable Requests" figure
WORKING_DAYS_PER_MONTH = _MONTH["days_per_month"]
WORKING_HOURS_PER_DAY = _MONTH["hours_per_day"]
WORKING_HOURS_PER_MONTH = WORKING_DAYS_PER_MONTH * WORKING_HOURS_PER_DAY
BLOCKS_OF_5H_PER_MONTH = WORKING_HOURS_PER_MONTH / 5
DAILY_BLOCKS_PER_MONTH = WORKING_DAYS_PER_MONTH
WORKING_WEEKS_PER_MONTH = WORKING_DAYS_PER_MONTH / _MONTH["days_per_week"]

# Power User Tokens (Kept for accurate API pricing)
AVG_INPUT_TOKENS = _PROFILE["input_tokens"]
AVG_OUTPUT_TOKENS = _PROFILE["output_tokens"]
CACHE_HIT_RATE = _PROFILE["cache_hit_rate"]

# Benchmark conversion for plans that publish credits or token allowances.
# This is a current direct-API reference point, not a provider-specific quote.
_BENCH = catalog.assumptions()["benchmark_model"]
BENCHMARK_MODEL = _BENCH["name"]
BENCHMARK_PROMPT_PRICE = _BENCH["prompt_price_per_token"]
BENCHMARK_CACHED_PROMPT_PRICE = _BENCH["cached_prompt_price_per_token"]
BENCHMARK_COMPLETION_PRICE = _BENCH["completion_price_per_token"]
BENCHMARK_REQUEST_COST = (
    (AVG_INPUT_TOKENS * (1.0 - CACHE_HIT_RATE) * BENCHMARK_PROMPT_PRICE)
    + (AVG_INPUT_TOKENS * CACHE_HIT_RATE * BENCHMARK_CACHED_PROMPT_PRICE)
    + (AVG_OUTPUT_TOKENS * BENCHMARK_COMPLETION_PRICE)
)
BENCHMARK_REQUEST_TOKENS = catalog.tokens_per_request()
WORST_CASE_CACHE_HIT_RATE = _PROFILE["worst_case_cache_hit_rate"]
WORST_CASE_CACHE_HIT_RATE = 0.50
WORST_CASE_REQUEST_COST = (
    (AVG_INPUT_TOKENS * (1.0 - WORST_CASE_CACHE_HIT_RATE) * BENCHMARK_PROMPT_PRICE)
    + (AVG_INPUT_TOKENS * WORST_CASE_CACHE_HIT_RATE * BENCHMARK_CACHED_PROMPT_PRICE)
    + (AVG_OUTPUT_TOKENS * BENCHMARK_COMPLETION_PRICE)
)

# Z.ai's current GLM-5.3 credit multipliers. The estimate uses peak pricing;
# off-peak usage is charged at half the standard credit rate.
_ZAI = catalog.assumptions()["zai_credit_multipliers"]
ZAI_INPUT_MULTIPLIER = _ZAI["input"]
ZAI_CACHED_INPUT_MULTIPLIER = _ZAI["cached_input"]
ZAI_OUTPUT_MULTIPLIER = _ZAI["output"]
# The GLM-5.3 credit formula lives in normalize.py (zai_credit_pool routine).
ZAI_CREDITS_PER_BENCHMARK_REQUEST = normalize.zai_credits_per_request()
ZAI_CREDITS_PER_WORST_CASE_REQUEST = normalize.zai_credits_per_request(
    worst_case=True)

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


def _get_json(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read().decode())


def _trim_endpoint(endpoint):
    """Only the fields a price comparison needs from one endpoint."""
    pricing = endpoint.get("pricing", {})
    return {
        "provider": endpoint.get("provider_name", ""),
        "tag": endpoint.get("tag", ""),
        "quantization": endpoint.get("quantization", ""),
        "prompt": pricing.get("prompt"),
        "completion": pricing.get("completion"),
        "input_cache_read": pricing.get("input_cache_read"),
    }


def _fetch_model_endpoints(model_id):
    """Every provider's price for one model; [] when the call fails."""
    try:
        data = _get_json(OPENROUTER_ENDPOINTS_URL.format(model_id))
    except (OSError, ValueError):
        return model_id, []
    rows = data.get("data", {}).get("endpoints", [])
    return model_id, [_trim_endpoint(endpoint) for endpoint in rows]


def get_openrouter_endpoints(api_models):
    """Per-provider OpenRouter prices, cached for CACHE_MAX_AGE_DAYS.

    /api/v1/models gives one price per model - whichever endpoint OpenRouter
    marks as the default - so the cheapest provider never shows up in a
    ranking. /endpoints lists every provider, which is what a cheapest-API
    comparison needs.
    """
    if os.path.exists(ENDPOINTS_CACHE_FILE):
        age = time.time() - os.path.getmtime(ENDPOINTS_CACHE_FILE)
        if age <= CACHE_MAX_AGE_DAYS * 24 * 60 * 60:
            with open(ENDPOINTS_CACHE_FILE, encoding="utf-8") as handle:
                return json.load(handle)
    model_ids = [model.get("id", "") for model in api_models
                 if model.get("id") and not is_batch_api(model.get("id", ""))]
    endpoints = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        for model_id, rows in pool.map(_fetch_model_endpoints, model_ids):
            endpoints[model_id] = rows
    with open(ENDPOINTS_CACHE_FILE, "w", encoding="utf-8") as handle:
        json.dump(endpoints, handle, indent=2, sort_keys=True)
    return endpoints


def cheapest_openrouter_endpoint(endpoints):
    """(cost_per_request, endpoint) for the cheapest provider, else None.

    Ranked by the cost of one benchmark request, so the cache-hit mix counts:
    a cheap cached price beats a cheap output price.
    """
    best = None
    for endpoint in endpoints or []:
        pricing = {"prompt": endpoint.get("prompt"),
                   "completion": endpoint.get("completion")}
        if endpoint.get("input_cache_read") is not None:
            pricing["prompt_cached"] = endpoint["input_cache_read"]
        try:
            cost = calculate_api_cost_per_request(pricing)
        except (TypeError, ValueError):
            continue
        if cost <= 0:
            continue
        if best is None or cost < best[0]:
            best = (cost, endpoint)
    return best


def endpoint_solution_name(model_name, endpoint):
    """'ModelRun: DeepSeek V4.1 Flash 1214 (fp4)' - provider first."""
    title = model_name.split(": ", 1)[-1]
    quant = (endpoint.get("quantization") or "").lower()
    suffix = f" ({quant})" if quant and quant != "unknown" else ""
    return f"{endpoint.get('provider') or 'OpenRouter'}: {title}{suffix}"


def endpoint_notes(endpoint, count):
    return (f"Cheapest of {count} OpenRouter endpoints "
            f"(tag {endpoint.get('tag') or '?'})")


def is_batch_api(model_id):
    """True for an OpenRouter batch endpoint (id ending ":batch").

    Batch is a discounted queue for offline jobs (data pipelines, evals).
    Interactive coding cannot use it, so it is not a price a coding agent can
    pay and it must not win a ranking.
    """
    return ":batch" in model_id.lower()


def _apply_published_conversions(sub):
    """Turn published numbers in a plan row into the figures to compare.

    A row records what the provider publishes: credits per month, a weekly
    credit allowance, a price in CNY. The comparison needs dollars and
    requests, so the conversion lives here, once, using the shared
    assumptions. Every conversion is declared by the data, never guessed.
    """
    if sub.get("cost_cny") is not None and sub.get("cny_per_usd"):
        sub["cost"] = sub["cost_cny"] / sub["cny_per_usd"]
    if sub.get("cost_eur") is not None and sub.get("usd_per_eur"):
        sub["cost"] = sub["cost_eur"] * sub["usd_per_eur"]
    if sub.get("credits_cny") is not None and sub.get("cny_per_usd"):
        sub["benchmark_value_usd"] = sub["credits_cny"] / sub["cny_per_usd"]
    if sub.get("credits_per_usd"):
        sub["benchmark_value_usd"] = sub["credits_monthly"] / sub["credits_per_usd"]
    if sub.get("credits_weekly") is not None and sub.get("credit_value_usd"):
        sub["benchmark_value_usd"] = (
            sub["credits_weekly"] * sub["credit_value_usd"] * WORKING_WEEKS_PER_MONTH)
    if sub.get("credits_from") == "zai_peak_multipliers":
        sub["benchmark_credits_per_request"] = ZAI_CREDITS_PER_BENCHMARK_REQUEST
    return sub


def get_subscriptions():
    """Every plan row from data/plans.json, ready to score."""
    return [_apply_published_conversions(dict(row)) for row in catalog.plan_rows()]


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

    # Per-provider normalization first: each provider's published metering
    # translated into benchmark requests by its own routine
    # (scripts/normalize.py). Providers without a routine fall back to the
    # generic conversions below.
    normalized_capacity, normalized_basis, normalized_ok = normalize.normalize(sub)
    if normalized_ok:
        benchmark_capacity = normalized_capacity
        benchmark_basis = normalized_basis
    elif token_capacity is not None:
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
    routed_worst_capacity, routed_worst_basis = normalize.worst_case(sub)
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
    elif routed_worst_capacity is not None:
        worst_case_capacity = routed_worst_capacity
        worst_case_basis = routed_worst_basis
    elif token_capacity is not None:
        worst_case_capacity = token_capacity
        worst_case_basis = "Published token allowance; request count uses the same token profile"

    worst_case_cpr = (cost / worst_case_capacity) if worst_case_capacity is not None and worst_case_capacity > 0 else None
    worst_case_monthly_tokens = worst_case_capacity * benchmark_tokens_per_request if worst_case_capacity is not None and benchmark_tokens_per_request is not None else None

    return {
        "Solution": sub["name"],
        "Type": "Subscription",
        "Model": sub.get("model", ""),
        "Plan_ID": sub.get("plan_id", ""),
        "Provider_ID": sub.get("provider", ""),
        "Model_ID": sub.get("model_id", ""),
        "Provider_Retrieved": (catalog.provider(sub["provider"])["retrieved"]
                               if sub.get("provider") else ""),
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


def _api_result(name, model, cost_per_req, source, notes,
                provider_id="", model_id=""):
    """One API row: pay-per-token pricing, no quota windows."""
    return {
        "Solution": name,
        "Type": "API",
        "Model": model,
        "Plan_ID": "",
        "Provider_ID": provider_id,
        "Model_ID": model_id,
        "Provider_Retrieved": "",
        "Monthly_Cost": 0.0,
        "Quota_Basis": "api_token_pricing",
        "Estimate": False,
        "Source": source,
        "Notes": notes,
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
    }


def main():
    audit.report()
    api_models = get_openrouter_pricing()
    subscriptions = get_subscriptions()
    results = []

    for sub in subscriptions:
        results.append(_subscription_result(sub))

    endpoints_by_model = get_openrouter_endpoints(api_models)

    for api in api_models:
        if is_batch_api(api.get("id", "")):
            continue
        pricing = api.get("pricing", {})
        try:
            prompt_price = float(pricing.get("prompt", 0) or 0)
            completion_price = float(pricing.get("completion", 0) or 0)
        except ValueError:
            prompt_price = 0.0
            completion_price = 0.0

        if prompt_price <= 0 or completion_price <= 0:
            continue

        model_name = api.get("name", api.get("id", ""))
        endpoints = endpoints_by_model.get(api.get("id", ""), [])
        cheapest = cheapest_openrouter_endpoint(endpoints)
        if cheapest:
            cost_per_req, endpoint = cheapest
            name = endpoint_solution_name(model_name, endpoint)
            notes = endpoint_notes(endpoint, len(endpoints))
            source = OPENROUTER_ENDPOINTS_URL.format(api.get("id", ""))
        else:
            cost_per_req = calculate_api_cost_per_request(pricing)
            name = model_name
            notes = "OpenRouter cached model pricing"
            source = "https://openrouter.ai/api/v1/models"

        results.append(_api_result(
            name=name,
            model=api.get("id", ""),
            cost_per_req=cost_per_req,
            source=source,
            notes=notes,
            provider_id="openrouter",
            model_id=catalog.model_id_for_openrouter(api.get("id", "")),
        ))

    for offer in catalog.api_offers():
        prices = offer["prices_per_million"]
        pricing = {
            "prompt": prices["input"] / 1000000,
            "completion": prices["output"] / 1000000,
            "prompt_cached": prices["cached_input"] / 1000000,
        }
        cost_per_req = calculate_api_cost_per_request(pricing)
        results.append(_api_result(
            name=offer["name"],
            model=catalog.model(offer["model_id"])["name"],
            cost_per_req=cost_per_req,
            source=offer["source"],
            notes=offer["notes"],
            provider_id=offer["provider"],
            model_id=offer["model_id"],
        ))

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
            "Solution", "Type", "Model", "Plan ID", "Provider ID", "Model ID",
            "Provider Retrieved", "Monthly Cost ($)", "Quota Basis", "Estimate",
            "Source", "Notes",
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
                r["Plan_ID"],
                r["Provider_ID"],
                r["Model_ID"],
                r["Provider_Retrieved"],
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
