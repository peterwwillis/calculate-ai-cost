# How AI agents optimize context for cost savings

If you feed an entire 100,000-line codebase into an LLM, you will hit two walls: massive API costs and the "Lost in the Middle" phenomenon, where the AI forgets the surrounding context and hallucinates variables.

Tools like Aider solve this by generating a **Repo Map** - an X-ray of your project that compresses hundreds of thousands of tokens into just a few thousand. It gives the AI the architectural blueprint (classes, functions, and variables) without the implementation details (the actual logic inside the functions).

To do this across dozens of programming languages reliably, Aider relies on **Tree-sitter**. Here is exactly how that pipeline works.

---

## **The Compression Pipeline**

Tree-sitter is an incredibly fast, robust parsing library originally built for the Atom text editor. Unlike Regex (which breaks on complex, multi-line nested code), Tree-sitter understands the actual grammar of over 40 languages and builds a concrete syntax tree (AST).

- **1. Parse into an AST**
  *Tree-sitter reads the raw code*

  Aider passes every file in your repository through Tree-sitter. Tree-sitter converts the raw text into a queryable, hierarchical tree of nodes. It identifies exactly what is a `class_definition`, a `function_declaration`, or a `comment`.

- **2. Extract the 'Tags'**
  *Stripping the meat, keeping the bones*

  Aider runs language-specific queries against the AST to extract only the structural identifiers (called "tags"). It throws away the implementation blocks.

  A 50-line function shrinks to a single line: `def process_payment(user_id: int, amount: float) -> bool:`

- **3. Build the Dependency Graph**
  *Who calls whom?*

  Aider looks at how these tags interact. If `order.py` imports a class from `database.py`, Aider draws a directional edge between those two files. This turns your entire repository into a massive, interconnected mathematical graph.

- **4. Score via PageRank**
  *The secret sauce*

  If the codebase is huge, even the skeletal tags might exceed the token limit. Aider runs a **personalized PageRank algorithm** on the dependency graph. It artificially boosts the "importance" of the files you are currently discussing in the chat, and the algorithm flows that importance outward to the files and functions they depend on.

- **5. Format for the LLM**
  *The final string*

  Aider takes the top-scoring tags and formats them into a clean, hierarchical string that looks similar to a terminal `tree` command, optimized for an LLM's spatial reasoning.

---

## **The Output: What the LLM actually sees**

Instead of parsing 5,000 tokens of raw Python, the LLM receives a compressed, 150-token map that looks like this:

```
src/
│
├── auth/
│   ├── jwt.py
│   │   class TokenManager:
│   │       def encode(self, payload: dict) \-\> str:
│   │       def decode(self, token: str) \-\> dict:
│   │
│   └── middleware.py
│       def require\_auth(request):
│
└── payment/
    └── stripe\_gateway.py
        class StripeProcessor:
            def charge\_card(self, amount: int):
            def refund(self, transaction\_id: str):
```

**Why this is brilliant:** When you ask the agent to "fix the token expiration bug," the LLM looks at this map, realizes the bug is likely inside `TokenManager.decode`, and uses a tool call to say: *"Please read the full contents of `src/auth/jwt.py`."* It only spends tokens to read the exact file it needs, while still knowing perfectly well that `StripeProcessor` exists if it needs to call it later. This drops input token usage by 90% while actually *increasing* the AI's coding accuracy.

