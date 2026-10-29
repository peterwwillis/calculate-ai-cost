# Optimizing per-token API use

Paying for per-token LLM generation is, generally speaking, much more expensive than paying for a subscription to an LLM service. If you want to make the API route cost-effective, you have to stop treating your API like a subscription. Subscriptions let you be lazy with your context window; APIs punish you for it.

To flip the math in your favor, the goal is to shift from **"send everything"** to **"surgical precision."** Here is the playbook for maximizing API value:

### **1\. Structure for 95% Cache Hits**

Prompt caching is the single biggest cost-saver in modern AI (saving 50% to 90% on input tokens), but it only works if your prompt is structured correctly. Caching systems read top-to-bottom. If you change a single word in the middle of a prompt, everything below it is invalidated.

* **The Rule of Static on Top:** Put your system instructions, API documentation, and massive, unchanging base files at the *very top* of your payload.  
* **Dynamic on Bottom:** Put the current chat history next, and your immediate task (e.g., "Fix the bug in line 42") at the absolute bottom. This ensures the 50,000 tokens of codebase remain cached across 20 turns of conversation.

### **2\. Put Your Context on a Diet**

Power users often highlight an entire directory and hit send. This burns tokens and actually degrades the AI's reasoning capabilities (the "Lost in the Middle" phenomenon).

* **Use a "Repo Map" instead of full files:** Instead of sending 10 entire `.py` files, generate a structural map of your codebase (just class and function definitions). Only inject the *full* source code of the exact file you are modifying. Tools like Aider use a library called Tree-sitter to do this automatically.  
* **Strip the noise:** Remove comments, minified files, lockfiles (`package-lock.json`), and massive SVG paths from your context window.

### **3\. Implement Model Routing**

You don't need an expensive frontier model to write a regex or explain a console error.

* **The "Brain" vs. The "Typist":** Use a flagship model (like Claude 4.6 Opus or GPT-5.3-Codex) to architect the solution or solve complex logical bugs. Once the plan is established, use a fast, cheap model (like Claude 4.6 Haiku or GPT-5-mini) to actually write out the boilerplate, format the tests, or document the code.  
* **The Math:** Haiku is roughly **1/10th the cost** of Sonnet. Routing just 30% of your simple tasks to a smaller model slashes your monthly bill.

### **4\. Use the Batch API for Background Work**

If you are doing asynchronous tasks - like generating unit tests for 50 files, writing documentation, or summarizing logs - don't use the standard synchronous API.

Both OpenAI and Anthropic offer a **Batch API** that gives an immediate **50% discount** on all tokens. The catch is that results can take up to 24 hours (though they usually finish in under an hour).

### **5\. Use an intelligent AI agent**

**The Developer Stack:** If you are building your own tools, rely on the API. But if you just want to code, use an agent like **OpenCode**, **Cursor**, or **Aider**.

They have spent years optimizing these exact token-saving techniques (repo-mapping, intelligent chunking, and aggressive caching) under the hood so you don't have to manage the raw API payloads yourself.

Read more on [how AI agents can optimize for cost](./How_AI_Agents_Optimize_Cost.md).

