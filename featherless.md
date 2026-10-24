## Source Snapshot

Official source: https://featherless.ai/docs/plans
Last edited by the provider: Sep 15, 2026

Plans

Explaining how our different subscription tiers work.

Featherless provides serverless access to AI models and agent runtimes, allowing you to power AI applications without managing your own inference infrastructure.

Featherless offers two primary types of plans:

Chat plans are subscription and concurrent-unit based, providing unlimited monthly requests with a fixed number of concurrent units. Subscription tiers vary by supported model sizes, context lengths, and the number of concurrent units included. These plans range from smaller consumer tiers designed for interactive chat, assistants, and role-playing to larger plans built for coding and agentic workloads.

Developer and Pay-As-You-Go Plans

Developer and Pay-As-You-Go plans are subscription and credit based. Instead of unlimited requests tied to concurrent units, usage is deducted from a monthly credit balance based on the models and inference consumed. Pay-As-You-Go plans are designed for API-driven applications and workloads where usage may vary over time. Pay-As-You-Go plans are scalable, allowing users to purchase larger amounts of inference to for coding or to power production applications - whether agent fleets or other AI applications.

Plan
	

Price (/unit/month)
	

Features

Developer
	

From $50 credits/month
	

    Credit-based API access with monthly prepaid credits

    Pay per successful request based on model price and token usage

    No model size limit

    100 concurrent units*

    Context size up to 256K

    See Developer and Credits for billing details

Pay-As-You-Go
	

Pay for what you use
	

    No monthly commitment — add credits whenever you need them

    Pay per successful request based on model price and token usage

    No model size limit

    100 concurrent units*

    Context size up to 256K

Chat Plans

Plan
	

Tier
	

Price (/month)
	

Features

Featherless Chat
	

Chat
	

$25
	

    Private, secure, and anonymous usage (no logs)

    Access any model in the catalogue (including Kimi, DeepSeek & GLM)

    4 concurrent units*

    Context size up to 32K

Business - Dedicated GPUs with custom pricing

Dedicated GPU deployments are available for workloads that need more capacity, custom infrastructure, or greater control than our standard plans provide. They are a good fit for larger models, specialized configurations, consistently high-throughput workloads, or applications whose growth has reached the point where token-based billing is no longer the most economical option.

Dedicated deployments can be tailored around your model, performance, and scaling requirements, giving you reserved capacity and predictable infrastructure costs.

GPU
	

RAM
	

Models
	

Price

NVIDIA B300
	

288 GB · HBM3
	

288 GB

1.5B per month

1B per month
	

Contact Us

AMD MI325X
	

256 GB · HBM3
	

256 GB

500M per month

675M per month
	

Contact Us

NVIDIA B200
	

180 GB · HBM3E
	

180 GB

1B per month

700M per month
	

Contact Us

NVIDIA RTX PRO 6000
	

96 GB · GDDR7
	

96 GB

NA

10M per month
	

Contact Us

NVIDIA H100
	

80 GB · HBM2E
	

80 GB

200M per month

70M per month
	

Contact Us

*For more info on how the concurrent unit limits work visit:

---

Concurrent Unit Limits

How plan concurrent units translate into parallel inference capacity.

For fixed monthly pricing plans, Featherless uses reservations of capacity, that determine your model size limit and how many requests can run in parallel.

Individual fixed plans include a fixed concurrent unit budget for interactive use. Business plans make that budget explicit and scalable, from a few concurrent units to as many as your workload needs.

For plan-specific model limits, included concurrent units, and availability, see the plans.
Model Concurrent Unit Costs

Each model has a concurrent unit cost based on its size.

When a request starts, it reserves that model's concurrent unit cost from your plan budget. The units are released when the request completes or is cancelled, so higher-cost models reduce the number of requests that can run in parallel.
How concurrent units are reserved

This example uses a 4-unit plan budget. Units are reserved while requests are in flight and released when they finish.
Example plan budget
4 concurrent units
Small model request
1 unit per request.
Larger model request
2 units per request.
Very large model request
4 units per request.

More concurrent units mean more parallel requests. Exact unit cost is set per model class and shown on model pages.

Model category
	

Concurrent Unit Cost
	

Examples

Small models (less than 16B)
	

1
	

Qwen, Llama

Larger models (less than 34B)
	

2
	

Qwen Coder, Mistral

Very large models (70B or more)
	

4
	

MiniMax, Kimi, DeepSeek

There are some exceptions. Exact concurrent unit cost is set per model class and shown on model pages.
How to read your plan

Your plan shows a concurrent unit budget. Each request reserves units based on the model category while it is running.

For example, with a 4-unit budget you can run:

    4 small-model requests at the same time

    2 larger-model requests at the same time

    1 very-large-model request at the same time

    Any mix that adds up to 4 concurrent units

With an 8-unit budget, double those examples.

For scalable plans, multiply the included concurrent units by the number of plan units you have purchased.

Requests that would take your total reserved units above your plan budget are rejected with HTTP 429.
