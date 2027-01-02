# Quest 1: Your First Tool-Using AI

A Python tool-calling agent for the **Nexlevr Agentic AI Developer Internship** built with the **Google GenAI SDK** (`google-genai`) and **`gemini-3.5-flash-lite`**. Instead of guessing, the model calls a local Python function—`get_product_price`—to look up product prices (in INR) and stock availability from [`products.json`](products.json).

---

## How the 5-Step Tool-Use Loop Works

An LLM cannot directly read files on disk or run local Python functions. Instead, `main.py`, Gemini, and `tool_lookup.py` collaborate in a **5-step, 2-call relay loop**:

```mermaid
sequenceDiagram
    participant U as User (CLI)
    participant M as main.py (Orchestrator)
    participant G as Gemini (gemini-3.5-flash-lite)
    participant T as tool_lookup.py
    participant J as products.json

    U->>M: 1. Asks "How much does the wireless mouse cost and is it in stock?"
    M->>G: 2. Sends prompt + FunctionDeclaration schema (temperature=0)
    G-->>M: 3. Returns function_call: get_product_price(product_name="wireless mouse")
    M->>M: Appends model tool-call turn to contents
    M->>T: 4. Runs get_product_price() locally
    T->>J: Reads catalog & matches item
    J-->>T: Returns item record (or not found)
    T-->>M: Returns dict {found, name, price_inr, in_stock}
    M->>G: 5. Sends full contents + function_response (role="user")
    G-->>M: Returns grounded final answer
    M-->>U: Prints final answer & prompts for optional interactive CLI
```

### Step-by-Step Breakdown

1. **User Question:** The user asks a question requiring local store data (e.g., *"How much does the wireless mouse cost and is it in stock?"*).
2. **Prompt + Tool Schema:** `main.py` sends the message (`role="user"`), system instruction, and the `get_product_price` `FunctionDeclaration` (`tools`) to Gemini (`gemini-3.5-flash-lite`) with `temperature=0`.
3. **Tool Call Request:** Instead of guessing, Gemini returns a `function_call` requesting `get_product_price` with `product_name`. `_extract_text_and_calls()` inspects `candidates[0].content.parts` directly (avoiding `response.text` on mixed tool responses so the SDK does not emit non-text warnings), and `main.py` appends the model's tool-call turn to `contents` so conversation history stays paired.
4. **Local Execution:** Python runs `get_product_price()` in `tool_lookup.py` against `products.json`, wraps the returned dictionary in `types.Part.from_function_response(...)`, and appends it to `contents` as `types.Content(role="user", ...)` (matching the `google-genai` API's expected role for tool responses).
5. **Grounded Final Answer:** A second `generate_content` call sends the full `contents` history so Gemini can generate the final INR price/stock response—or honestly report when an item is missing (`found: False`).

---

## Project Structure

```text
quest-01-first-tool-using-ai/
├── main.py          # Entry point, FunctionDeclaration, 5-step loop, error guards, interactive CLI
├── tool_lookup.py   # Offline-testable catalog lookup & JSON validation logic
├── products.json    # Local product catalog (INR prices & stock flags)
├── requirements.txt # Python dependencies
├── .env.example     # Environment variable template
├── .env             # Local secrets (GEMINI_API_KEY, ignored by Git)
└── README.md        # Project documentation
```

---

## Setup & Run

```bash
cd quest-01-first-tool-using-ai
py -3.10 -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env   # add your GEMINI_API_KEY
python tool_lookup.py  # verify local lookup without API calls
python main.py         # run the full tool-use loop + optional interactive CLI
```

After running the two built-in demo queries (an in-catalog item and a missing item), `main.py` asks whether you want to try your own product questions interactively (`y`/`n`). Type `back` to exit the question loop, or `Ctrl+C` anytime to quit safely.

---

## Sample Output

```text
[Step 1-2] User asked: 'How much does the wireless mouse cost and is it in stock?'
[Step 3] Gemini requested tool: get_product_price({'product_name': 'wireless mouse'})
[Step 4] Executed locally -> {'found': True, 'name': 'Wireless Mouse', 'price_inr': 1299, 'in_stock': True}
[Step 5] Final answer generated.
Final Answer: The Wireless Mouse costs ₹1,299 and is currently in stock.

[Step 1-2] User asked: 'Do you have a webcam in stock?'
[Step 3] Gemini requested tool: get_product_price({'product_name': 'webcam'})
[Step 4] Executed locally -> {'found': False, 'query': 'webcam', 'error': 'Product not found'}
[Step 5] Final answer generated.
Final Answer: We currently don't have a webcam in our catalog.
```

SDK warnings.
* **Resilient I/O:** Guarded `tool_lookup.py` against blank queries, unreadable/invalid JSON, and missing items, and wrapped `main.py` API calls and `safe_input()` against transient network/DNS errors (`getaddrinfo failed`) and interrupts (`Ctrl+C`/`EOF`).
