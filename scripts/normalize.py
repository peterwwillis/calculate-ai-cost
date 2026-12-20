"""Per-provider normalization: translate each provider's published metering
into the repo's standard units.

The repo's standard: one "request" is the benchmark profile from
data/assumptions.json (60k input tokens at the assumed cache-hit rate plus
1k output), and a plan's comparable capacity is how many of those requests
its allowance buys per month.

Providers do not publish in that unit. They publish requests measured on
their own token profile, credits convertible at a provider-stated rate,
token allowances with per-model multipliers, dollar budgets at their own
list prices, or nothing convertible at all. A raw number from one provider
is not comparable with a raw number from another - the OpenCode Go failure
was exactly that: its request count assumed OpenCode's own lighter profile
and overstated capacity 4.5x against the plan's own dollar budget.

So every provider gets an explicit routine here. The routine receives one
merged plan row (the published numbers, untouched) and returns a
normalization: the monthly benchmark-request capacity, the basis text that
states what was assumed, and whether the result is comparable at all.
Published numbers are never altered - the routine only derives from them.

Adding a provider means adding its routine here and a test in
test_normalize.py, not a new branch somewhere else.
"""

import catalog

# Fields a routine may consult, mirroring the published-data schema.


def _profile():
    return catalog.request_profile()


def benchmark_request_cost():
    """What one benchmark request costs at the reference model's list prices."""
    profile = _profile()
    bench = catalog.assumptions()["benchmark_model"]
    return (
        profile["input_tokens"] * (1 - profile["cache_hit_rate"])
        * bench["prompt_price_per_token"]
        + profile["input_tokens"] * profile["cache_hit_rate"]
        * bench["cached_prompt_price_per_token"]
        + profile["output_tokens"] * bench["completion_price_per_token"]
    )


def zai_credits_per_request(worst_case=False):
    """GLM-5.3 credits consumed by one benchmark request (peak multipliers)."""
    profile = _profile()
    hit = (profile["worst_case_cache_hit_rate"] if worst_case
           else profile["cache_hit_rate"])
    mult = catalog.assumptions()["zai_credit_multipliers"]
    credits = (profile["input_tokens"] * (1 - hit) * mult["input"]
               + profile["input_tokens"] * hit * mult["cached_input"]
               + profile["output_tokens"] * mult["output"])
    return credits / 10000


# --- routines ---------------------------------------------------------------
#
# Each returns (capacity, basis, comparable). capacity is monthly benchmark
# requests or None when the provider publishes nothing convertible.


def dollar_budget_at_own_rates(sub):
    """A plan with a dollar model budget metered at its own per-token rates.

    OpenCode Go: the console publishes a request count per model, but that
    count assumes OpenCode's own token profile. The comparable figure is what
    the plan's own budget buys at the benchmark profile, priced with the
    plan's published rates. The published count stays in the Limit columns.
    """
    required = ("usage_budget_usd", "worst_case_input_price_per_million",
                "worst_case_cached_price_per_million",
                "worst_case_output_price_per_million")
    if any(sub.get(key) is None for key in required):
        return None, "", False
    profile = _profile()
    cost = (profile["input_tokens"] * (1 - profile["cache_hit_rate"])
            * sub["worst_case_input_price_per_million"]
            + profile["input_tokens"] * profile["cache_hit_rate"]
            * sub["worst_case_cached_price_per_million"]
            + profile["output_tokens"] * sub["worst_case_output_price_per_million"]
            ) / 1e6
    if cost <= 0:
        return None, "", False
    published = sub.get("limit_monthly")
    note = (f"the provider publishes {published:,} requests/month on its own "
            f"token profile" if published else "the provider publishes no count")
    capacity = sub["usage_budget_usd"] / cost
    basis = (f"Plan's ${sub['usage_budget_usd']:,.0f} model budget at the plan's "
             f"own rates and the benchmark profile ({note})")
    return capacity, basis, True


def dollar_value_allowance(sub):
    """Credits or allowances stated as (or convertible to) dollars of model
    usage at the reference model's list prices.

    GitHub Copilot AI credits, ChatGPT credits, Anthropic API credits: all
    publish a dollar value of usage.
    """
    value = sub.get("benchmark_value_usd")
    if not value:
        return None, "", False
    cost = benchmark_request_cost()
    return value / cost, (
        f"{value:,.2f} dollars of model usage at the reference model's list "
        f"prices (${cost:.4f}/request)"), True


def credits_at_declared_rate(sub):
    """Credits convertible at a provider-stated rate.

    StepFun ($1 ~= 7M credits), Baidu Comate (CNY credits at 7.2 CNY/USD).
    The data stores the published credit count and the declared rate; this
    routine does the arithmetic once.
    """
    if sub.get("credits_per_usd"):
        value = sub["credits_monthly"] / sub["credits_per_usd"]
    elif sub.get("credits_cny") is not None:
        value = sub["credits_cny"] / sub["cny_per_usd"]
    else:
        return None, "", False
    cost = benchmark_request_cost()
    return value / cost, (
        f"{sub.get('credits_monthly', sub.get('credits_cny')):,.0f} credits at "
        f"the provider's declared rate = {value:,.2f} dollars of model usage "
        f"(${cost:.4f}/request)"), True


def weekly_credits_at_face_value(sub):
    """Charm Hyper: 1 Hypercredit = $0.05 of inference, refreshed weekly."""
    if sub.get("credits_weekly") is None or not sub.get("credit_value_usd"):
        return None, "", False
    weeks = (catalog.working_month()["days_per_month"]
             / catalog.working_month()["days_per_week"])
    value = sub["credits_weekly"] * sub["credit_value_usd"] * weeks
    cost = benchmark_request_cost()
    return value / cost, (
        f"{sub['credits_weekly']} credits/week at ${sub['credit_value_usd']} each "
        f"= {value:,.2f} dollars/month of list-price inference "
        f"(${cost:.4f}/request)"), True


def zai_credit_pool(sub):
    """Z.ai: a credit pool consumed at GLM-5.3's peak credit multipliers."""
    pool = sub.get("credit_limit_per_5h")
    if not pool:
        return None, "", False
    month = catalog.working_month()
    blocks = month["days_per_month"] * month["hours_per_day"] / 5
    monthly_credits = pool * blocks
    per_request = zai_credits_per_request()
    capacity = monthly_credits / per_request
    return capacity, (
        f"{pool:,} credits/5h (x{blocks:g} 5h blocks/month) at GLM-5.3 peak "
        f"multipliers ({per_request:.1f} credits/request)"), True


def tokens_with_model_multiplier(sub):
    """Regolo: a daily token allowance consumed at a per-model multiplier.

    The allowance is denominated in allowance units, not tokens: GLM-5.3
    burns x5 units per token, so 20M units/day is 4M tokens/day of GLM-5.3.
    The multiplier comes from the model's registry entry (regolo page).
    """
    tokens_daily = sub.get("tokens_daily")
    if not tokens_daily:
        return None, "", False
    model_id = sub.get("model_id")
    if not model_id:
        return None, "no model row: the multiplier cannot be applied", False
    model = catalog.model(model_id)
    multiplier = (model.get("regolo") or {}).get("usage_multiplier")
    if not multiplier:
        return None, f"no Regolo multiplier recorded for {model['name']}", False
    month = catalog.working_month()
    tokens_monthly = tokens_daily / multiplier * month["days_per_month"]
    capacity = tokens_monthly / catalog.tokens_per_request()
    return capacity, (
        f"{tokens_daily:,} allowance units/day at x{multiplier:g} for "
        f"{model['name']} = {tokens_monthly:,.0f} tokens/month"), True


def synthetic_usage_value(sub):
    """(dollar value of a Synthetic allowance, its subscription rates).

    Synthetic publishes a token allowance per plan and model, and two rate
    sets (usage-based and subscription-discounted). The token count is the
    plan's value divided by the blended discounted rate for Synthetic's fixed
    token mix (data/assumptions.json synthetic_token_mix), so tokens x blended
    rate recovers the dollars of metered usage the allowance represents.
    """
    tokens = sub.get("tokens_monthly")
    model_id = sub.get("model_id") or ""
    if not tokens or not model_id:
        return None, None
    try:
        model = catalog.model(model_id)
    except KeyError:
        return None, None
    rates = (model.get("synthetic") or {}).get("subscription_per_million")
    if not rates:
        return None, None
    mix = catalog.assumptions()["synthetic_token_mix"]
    blend = (mix["fresh_input"] * rates["input"]
             + mix["cached_input"] * rates["cached_input"]
             + mix["output"] * rates["output"])
    return tokens * blend / 1e6, rates


def _synthetic_request_cost(rates, cache_hit_rate):
    profile = _profile()
    return (
        profile["input_tokens"] * (1 - cache_hit_rate) * rates["input"]
        + profile["input_tokens"] * cache_hit_rate * rates["cached_input"]
        + profile["output_tokens"] * rates["output"]
    ) / 1e6


def synthetic_allowance(sub):
    """Synthetic: the token allowance is a dollar value at discounted rates.

    Synthetic deducts usage at its subscription-discounted per-token rates, so
    one benchmark request costs those rates applied to the request profile and
    the plan buys (allowance value / request cost) requests.
    """
    value, rates = synthetic_usage_value(sub)
    if value is None:
        return None, "", False
    cost = _synthetic_request_cost(rates, _profile()["cache_hit_rate"])
    if cost <= 0:
        return None, "", False
    return value / cost, (
        f"${value:,.2f} of discounted usage ({sub['tokens_monthly']:,} token "
        f"allowance at {rates['input']:g}/{rates['cached_input']:g}/{rates['output']:g} "
        f"per-M subscription rates); one benchmark request = ${cost:.6f}"), True


def synthetic_worst_case(sub):
    """Synthetic worst case: same allowance at the 50% cache-hit profile."""
    value, rates = synthetic_usage_value(sub)
    if value is None:
        return None, ""
    cost = _synthetic_request_cost(rates, _profile()["worst_case_cache_hit_rate"])
    if cost <= 0:
        return None, ""
    return value / cost, (
        f"Discounted usage at a "
        f"{_profile()['worst_case_cache_hit_rate']:.0%} cache-hit floor; "
        f"one benchmark request = ${cost:.6f}")


def published_window_and_shared_pool(sub):
    """Kimi Code: a published 5h request window plus a shared monthly
    membership credit pool; the binding one is the honest monthly figure.

    The credit pool is a Kimi-membership credit whose value Kimi does not
    publish, so it cannot be converted; the published 5h request window
    converts through the working-month blocks like any published quota.
    """
    limit_5h = sub.get("limit_per_5h")
    if not limit_5h:
        return None, "", False
    month = catalog.working_month()
    blocks = month["days_per_month"] * month["hours_per_day"] / 5
    capacity = limit_5h * blocks
    pool = sub.get("credits_monthly")
    note = (f"; {pool} shared membership credits/month, unconvertible"
            if pool else "")
    return capacity, (
        f"{limit_5h:,} requests/5h (x{blocks:g} 5h blocks/month){note}"), True


def not_convertible(reason):
    """Routine for providers that publish no comparable allowance."""
    def routine(sub):
        return None, reason, False
    return routine


ROUTINES = {
    "opencode": dollar_budget_at_own_rates,
    "kimi": published_window_and_shared_pool,
    "regolo": tokens_with_model_multiplier,
    "zai": zai_credit_pool,
    "charm": weekly_credits_at_face_value,
    "stepfun": credits_at_declared_rate,
    "baidu": credits_at_declared_rate,
    "github-copilot": dollar_value_allowance,
    "devpass": dollar_value_allowance,
    "openai": dollar_value_allowance,
    "anthropic": dollar_value_allowance,
    "synthetic": synthetic_allowance,
    # published but not convertible into monthly benchmark requests
    "neuralwatt": not_convertible(
        "energy allowance (kWh of GPU work); no token or request rate published"),
    "featherless": not_convertible(
        "concurrency allowance (simultaneous requests); no request rate published"),
    "standard-compute": not_convertible(
        "private compute budget metered at API list prices; no published rate"),
}


def has_routine(provider_id):
    return provider_id in ROUTINES


def normalize(sub):
    """(capacity, basis, comparable) for one merged plan row.

    Falls back to None for providers without a routine; the calculator's
    generic conversions still apply to those.
    """
    routine = ROUTINES.get(sub.get("provider") or "")
    if routine is None:
        return None, "", False
    return routine(sub)


def worst_case(sub):
    """(capacity, basis) at the 50% cache-hit profile when the provider's own
    rates apply to it; (None, '') when the calculator's generic branches should
    handle the row instead."""
    if (sub.get("provider") or "") == "synthetic":
        return synthetic_worst_case(sub)
    return None, ""
