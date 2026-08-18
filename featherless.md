## Source Snapshot

Official source: https://featherless.ai/docs/plans
Last edited by the provider: 2026-05-07

Plans

Explaining how our different subscription tiers work.

Featherless provides serverless access to models as well agent runtimes, enabling you to power AI-applications without needing to manage infrastructure.

Our plans are subscription and concurrent unit based. Allowing unlimited monthly requests with a fixed number of concurrent units. Subscription tiers differ by the model size limits, context sizes, and concurrent units offered.

Featherless offers consumer plans with smaller plans for interactive chat for assistants and role-playing, and two larger plans for agentic inference and coding plans.
Consumer Plans

Plan
	

Tier
	

Price (/month)
	

Features

Featherless Premium
	

Chat
	

$25
	

    Private, secure, and anonymous usage (no logs)

    Access any model in the catalogue (including Kimi & GLM)

    4 concurrent units*

Featherless Token-Based Business
	

Agentic
	

$25+
	

    Private, secure, and anonymous usage (no logs)

    Credit-based monthly billing that scales with usage

    8 concurrent units*

    Context size up to 256K

    One agent sandbox

Featherless GPU-Based Business
	

Agentic
	

Custom
	

    Private, secure, and anonymous usage (no logs)

    Access any model in the catalogue (including DeepSeek, Kimi & GLM)

    8 concurrent units*

    Context size up to 256K

    One agent sandbox

*smaller models allow for higher concurrency than larger models. See more below.
Business Plans

Business plans are scalable, allowing users to purchase larger amounts of inference to power production applications - whether agent fleets or other AI applications.

Plan
	

Price (/unit/month)
	

Features

Feather Token-Based API
	

$25+
	

    Private, secure, and anonymous usage (no logs)

    Credit-based monthly billing with prepaid tiers

    8 concurrent units*

    Context size up to 256K

    One sandbox per unit

Feather GPU-Based
	

Custom
	

    Private, secure, and anonymous usage (no logs)

    Access any model in the catalogue (including DeepSeek, Kimi & GLM)

    8 concurrent units*

    Context size up to 256K

    One sandbox per unit

Feather Per-Request
	

$25+
	

    Credit-based API access with monthly prepaid credits

    Pay per successful request based on model price and token usage

    No model size limit

    100 concurrent units

    See Request Pricing and Credits for billing details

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
