# Quest 1: Your First Tool-Using AI

A minimal Python tool-calling agent for the **Nexlevr Agentic AI Developer Internship** that answers product price and stock questions by invoking a local Python function (`get_product_price`) against `products.json`.

## How the 5-Step Tool-Use Loop Works

1. **User Question:** The user asks a question requiring local store data (e.g., *"How much does the wireless mouse cost and is it in stock?"*).
2. **Prompt + Tool Schema:** `main.py` sends the message, system instruction, and the `get_product_price` `FunctionDeclaration` to Gemini (`gemini-3.5-flash-lite`).
3. **Tool Call Request:** Instead of guessing, Gemini returns a `function_call` requesting `get_product_price` with `product_name`.
4. **Local Execution:** Python runs `get_product_price()` in `tool_lookup.py` against `products.json` and wraps the result in a `Part.from_function_response(...)` sent back with `role="user"`.
5. **Grounded Final Answer:** Gemini reads the tool output and generates the final response (or reports that the item is missing).

## Setup & Run

```bash
cd quest-01-first-tool-using-ai
py -3.10 -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env   # add your GEMINI_API_KEY
python tool_lookup.py  # verify local lookup without API calls
python main.py         # run the full tool-use loop