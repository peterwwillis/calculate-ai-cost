# Source Snapshot

Official source: https://portal.neuralwatt.com/pricing
Reviewed 2026-08-17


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
Estimate your monthly bill

Enter the tokens you push through in a month and see what that costs under energy pricing at the $10.00/kWh rate — next to what the same usage would cost at the model's token prices. The input/output/cached mix defaults to real measured traffic; adjust it under “Advanced” if your workload looks different.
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

If you change the mix, the energy estimate scales with the tokens that need fresh compute. Cached tokens still use energy (roughly a quarter to a half of a fresh token, model-dependent), so lowering your cache rate raises the estimate gently, not one-for-one. This is a fleet average and your real usage varies — signed-in users see their own figures in "Compare with your usage" below. The token leg bills cached input at the discounted cached-input rate, matching how token-priced requests are actually billed.
Why Subscribe?

Subscriptions are billed in kWh (energy), not tokens. This means the same rate applies to all models: use a small, fast model or a large reasoning model with zero markup. You always know exactly what you'll pay.
All Models

Token-based pricing varies by model. Energy-based pricing uses a flat $10.0/kWh rate for all models, up to 95% cheaper on efficient architectures.
How we measure energy
Model 	Context 	Token Input 	Cached Input† 	Token Output 	Avg Energy/Req* 	Features 	
DeepSeek V4 Flash
DeepSeek
	1048K 	$0.14 /M tokens 	$0.03 /M tokens 	$0.28 /M tokens 	~190.00 mWh 	
R T J
	Try
GLM-5.2
ZhipuAI
	1048K 	$1.45 /M tokens 	$0.14 /M tokens 	$4.50 /M tokens 	~1.92 Wh 	
R T
	Try
GLM-5.2 (fast)
ZhipuAI
	1048K 	$1.45 /M tokens 	$0.14 /M tokens 	$4.50 /M tokens 	~742.22 mWh 	
R T
	Try
GLM-5.2 (short)
ZhipuAI
	200K 	$1.45 /M tokens 	$0.14 /M tokens 	$4.50 /M tokens 	~1.19 Wh 	
R T
	Try
GLM-5.2 (short, fast)
ZhipuAI
	200K 	$1.45 /M tokens 	$0.14 /M tokens 	$4.50 /M tokens 	~871.10 mWh 	
R T
	Try
Gemma 4 31B
nvidia
	262K 	$0.14 /M tokens 	$0.01 /M tokens 	$0.42 /M tokens 	~50.64 mWh 	
R V T J
	Try
Kimi K2.7 Code
MoonshotAI
	262K 	$0.95 /M tokens 	$0.10 /M tokens 	$4.00 /M tokens 	~495.48 mWh 	
R V T J
	Try
Kimi K2.7 Code Fast
MoonshotAI
	262K 	$0.95 /M tokens 	$0.10 /M tokens 	$4.00 /M tokens 	~1.03 Wh 	
R V T J
	Try
Kimi K3
MoonshotAI
	1048K 	$3.00 /M tokens 	$0.30 /M tokens 	$15.00 /M tokens 	~7.34 Wh 	
R V T J
	Try
Kimi K3 Fast
MoonshotAI
	1048K 	$3.00 /M tokens 	$0.30 /M tokens 	$15.00 /M tokens 	~3.59 Wh 	
V T J
	Try
Qwen3.6 35B
Qwen
	131K 	$0.29 /M tokens 	$0.03 /M tokens 	$1.15 /M tokens 	~118.26 mWh 	
R V T J
	Try
Qwen3.6 35B Fast
Qwen
	131K 	$0.29 /M tokens 	$0.03 /M tokens 	$1.15 /M tokens 	~31.91 mWh 	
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
