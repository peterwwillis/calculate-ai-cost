# Source Snapshot

Official source: https://portal.neuralwatt.com/pricing
Reviewed 2026-10-24


Neuralwatt Cloud — powered by Neuralwatt Optimize Learn more
Neuralwatt
Models
Pricing
Docs
Playground
neuralwatt.com
Sign In
Get Started
Industry First
Pay for Compute, Not Token Markups

Energy-based pricing aligns your costs with actual GPU resources consumed.
See live energy per model
Real measured energy from live traffic, by model and request size, updated continuously.
View energy status
Energy-Based
Monthly Subscription Plans

Predictable monthly pricing with included energy allocation. Know exactly what you'll pay each month.
Basic

Perfect for personal projects and light AI workloads.
$20 /month
2.35 kWh included

    Access to all models
    Real-time energy tracking
    Energy dashboard
    Overage at $8.50/kWh when you need more

Get Started
Most Popular
Standard

Great value for everyday AI productivity with priority access.
$50 /month
6.25 kWh included

    Everything in Basic
    2.7x more energy than Basic
    Priority access during high demand
    Usage analytics
    Overage at $8.00/kWh when you need more

Get Started
Pro

For power users with the most energy and highest priority.
$100 /month
13.33 kWh included

    Everything in Standard
    5.5x more energy than Basic
    Highest priority access
    Overage at $7.50/kWh when you need more

Get Started
Max

Maximum self-serve capacity. Sustains the heaviest workloads with shed-last priority routing.
$200 /month
28.57 kWh included

    Everything in Pro
    The most included energy of any self-serve plan
    Shed-last priority: the last requests slowed under load
    Overage at $7.00/kWh when you need more

Get Started
Billing
Monthly · Quarterly — 1 month free/year, billed upfront · Annual — 2 months free, billed upfront

Estimate your monthly bill

Enter the tokens you push through in a month and see what that costs under energy pricing at the $10.00/kWh rate — next to what the same usage would cost at the model's token prices. The input/output/cached mix defaults to real measured traffic; adjust it under "Advanced" if your workload looks different.
Model
Billing plan
Total tokens per month

= 100M tokens, input + output combined (as metered on your bill)

Of 100M tokens: 4M fresh input, 95.32M cached input, 680k output — an estimated 250.77 Wh of energy at this model's measured 2.5 Wh per 1M tokens.
For this usage
1.4×
cheaper with energy pricing at $10.00/kWh
Monthly bill — Pay as you go 	Cost
Energy at $10.00/kWh metered energy × the announced rate 	$2.51
Flex tier (0.65× energy) cheapest charged energy is 0.65× the metered kWh, for deferrable requests 	$1.63
Token pricing, same usage 96% of input cached, billed at $0.000028/1k 	$3.42

The energy figure uses this model's measured energy per million tokens from the trailing 7 days of real traffic, at the traffic's real cache mix. It's an estimate, not a quote — your actual bill meters each request's real energy.

If you change the mix, the energy estimate scales by how many tokens need fresh compute. Cached tokens still use energy (roughly a quarter to a half of a fresh token, model-dependent), so lowering your cache rate raises the estimate gently, not one-for-one. This is a fleet average and your real usage varies — signed-in users see their own figures in "Compare with your usage" below. The token leg bills cached input at the discounted cached-input rate, matching how token-priced requests are actually billed.
Why Subscribe?

Subscriptions are billed in kWh (energy), not tokens. This means the same rate applies to all models: use a small, fast model or a large reasoning model with zero markup. You always know exactly what you'll pay.
All Models

Token-based pricing varies by model. Energy-based pricing uses a flat $10.0/kWh rate for all models, up to 95% cheaper on efficient architectures.
How we measure energy
Model 	Context 	Token Input 	Cached Input† 	Token Output 	Avg Energy/Req* 	Features 	
DeepSeek V4 Flash
DeepSeek
	1048K 	$0.14 /M tokens 	$0.03 /M tokens 	$0.28 /M tokens 	~261.92 mWh 	
R T J
	Try
DeepSeek V4.1 Flash
DeepSeek
	1048K 	$0.15 /M tokens 	$0.02 /M tokens 	$0.60 /M tokens 	~247.04 mWh 	
R T J
	Try
GLM 5.3
ZhipuAI
	1048K 	$1.45 /M tokens 	$0.14 /M tokens 	$4.50 /M tokens 	~1.74 Wh 	
R T
	Try
GLM-5.3 Flash
ZhipuAI
	1048K 	$0.15 /M tokens 	$0.03 /M tokens 	$0.50 /M tokens 	~210.14 mWh 	
R T
	Try
Gemma 4 31B
nvidia
	262K 	$0.14 /M tokens 	$0.01 /M tokens 	$0.42 /M tokens 	~46.25 mWh 	
R V T J
	Try
Kimi K3
MoonshotAI
	1048K 	$3.00 /M tokens 	$0.30 /M tokens 	$15.00 /M tokens 	~1.54 Wh 	
R V T J
	Try
Kimi K3 Fast
MoonshotAI
	1048K 	$3.00 /M tokens 	$0.30 /M tokens 	$15.00 /M tokens 	~1.05 Wh 	
V T J
	Try
MiMo-V2.6-Pro
Xiaomi
	1048K 	$0.87 /M tokens 	$0.04 /M tokens 	$1.74 /M tokens 	~953.69 mWh 	
R V A T J
	Try
Neuralwatt Flash
DeepSeek
	1048K 	$0.15 /M tokens 	$0.02 /M tokens 	$0.60 /M tokens 	~203.81 mWh 	
R V T J
	Try
Neuralwatt Large
MoonshotAI
	1048K 	$3.00 /M tokens 	$0.30 /M tokens 	$15.00 /M tokens 	~1.56 Wh 	
R V T J
	Try
Neuralwatt Small
Qwen
	262K 	$0.45 /M tokens 	$0.25 /M tokens 	$3.20 /M tokens 	~1.32 Wh 	
R V T J
	Try
Qwen 3.8 27B
Qwen
	262K 	$0.45 /M tokens 	$0.25 /M tokens 	$3.20 /M tokens 	~497.34 mWh 	
R V T J
	Try
Qwen3.6 35B
Qwen
	131K 	$0.29 /M tokens 	$0.03 /M tokens 	$1.15 /M tokens 	~38.38 mWh 	
R V T J
	Try
Qwen3.6 35B Fast
Qwen
	131K 	$0.29 /M tokens 	$0.03 /M tokens 	$1.15 /M tokens 	~15.29 mWh 	
V T J
	Try

*Average measured energy at a typical request size from real usage over the trailing 7 days, pooled across all servers, not a fixed rate. Energy scales with request size; see the full grid. Learn more

†By default, cached input tokens are billed at 10% of the input rate. Prefix caching makes long-context requests substantially cheaper when the same prefix is reused. The 10% is the platform default; models with an explicit per-model cached rate bill at that rate instead, and this page shows that rate. This same effective rate is advertised as cached_input_per_million on /v1/models.
Frequently Asked Questions
Neuralwatt

AI inference with energy-based pricing.
Powered by Neuralwatt Optimize.
Neuralwatt Cloud

    Models
    Pricing
    Energy status
    Documentation
    Playground
    Status

Products

    Neuralwatt Optimize
    Neuralwatt Deploy
    Enterprise

Company

    About
    Company
    Contact

Community

    Discord
    LinkedIn

Legal

    Privacy Policy
    Terms of Service

© 2026 Neuralwatt Inc. All rights reserved.
neuralwatt.com
