import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

from tool_lookup import get_product_price

ENV_PATH = Path(__file__).parent / ".env"
load_dotenv(ENV_PATH)

MODEL_ID = "gemini-3.5-flash-lite"

get_product_price_declaration = types.FunctionDeclaration(
    name="get_product_price",
    description="Look up a product's price (in INR) and stock status from the local catalog.",
    parameters={
        "type": "OBJECT",
        "properties": {
            "product_name": {
                "type": "STRING",
                "description": "Name or keyword of the product to look up, e.g. 'mouse' or 'USB-C Hub'.",
            }
        },
        "required": ["product_name"],
    },
)

tools = [types.Tool(function_declarations=[get_product_price_declaration])]


def _extract_text_and_calls(response) -> tuple[str, list]:
    """Safely extract fallback text and function calls from a Gemini response."""
    candidates = getattr(response, "candidates", None) or []
    if not candidates:
        return getattr(response, "text", None) or "", []

    candidate = candidates[0]
    content = getattr(candidate, "content", None)
    parts = getattr(content, "parts", None) or []

    calls = [
        part.function_call
        for part in parts
        if getattr(part, "function_call", None) is not None
    ]
    text_parts = [
        part.text
        for part in parts
        if getattr(part, "text", None)
    ]
    fallback_text = "\n".join(text_parts)
    return fallback_text, calls


def ask_with_tool(question: str) -> str:
    question = (question or "").strip()
    if not question:
        return "Please enter a valid question."

    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key or api_key == "your_api_key_here":
        return "Error: Missing GEMINI_API_KEY in quest-01-first-tool-using-ai/.env"

    config = types.GenerateContentConfig(
        tools=tools,
        temperature=0,
        system_instruction=(
            "You are a helpful store assistant. Always use get_product_price "
            "for product prices or stock checks instead of guessing."
        ),
    )
    contents = [
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=question)],
        )
    ]

    print(f"\n[Step 1-2] User asked: {question!r}")

    client = None
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=MODEL_ID,
            contents=contents,
            config=config,
        )

        fallback_text, function_calls = _extract_text_and_calls(response)
        if not function_calls:
            print("[Step 3] No tool call requested; returning direct answer.")
            return fallback_text or "No response returned by the model."

        candidate_content = response.candidates[0].content
        contents.append(candidate_content)

        response_parts = []
        for call in function_calls:
            call_name = getattr(call, "name", "") or ""
            raw_args = getattr(call, "args", None) or {}
            args = dict(raw_args) if isinstance(raw_args, dict) else {}
            print(f"[Step 3] Gemini requested tool: {call_name}({args})")

            if call_name == "get_product_price":
                product_arg = str(args.get("product_name", "") or "")
                result = get_product_price(product_name=product_arg)
            else:
                result = {"error": f"Unknown tool: {call_name}"}

            print(f"[Step 4] Executed locally -> {result}")
            response_parts.append(
                types.Part.from_function_response(
                    name=call_name,
                    response={"result": result},
                )
            )

        contents.append(types.Content(role="user", parts=response_parts))

        final_response = client.models.generate_content(
            model=MODEL_ID,
            contents=contents,
            config=config,
        )
        print("[Step 5] Final answer generated.")
        final_text, _ = _extract_text_and_calls(final_response)
        return final_text or "No final answer returned by the model."
    except Exception as exc:
        return f"Error during request: {exc}"
    finally:
        if client is not None and hasattr(client, "close"):
            try:
                client.close()
            except Exception:
                pass


def safe_input(prompt: str) -> str | None:
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        print("\nExiting.")
        return None


def run_interactive_loop() -> None:
    while True:
        choice = safe_input("\nWould you like to try asking your own product questions? (y/n): ")
        if choice is None:
            return
        normalized = choice.strip().lower()
        if normalized in {"n", "no", "q", "quit", "exit"}:
            print("Done.")
            return
        if normalized not in {"y", "yes"}:
            print("Please enter 'y' or 'n'.")
            continue

        while True:
            user_question = safe_input("Ask a product question (or type 'back' to stop): ")
            if user_question is None:
                return
            cleaned = user_question.strip()
            if not cleaned:
                print("Empty question skipped—try again or type 'back'.")
                continue
            if cleaned.lower() in {"back", "exit", "quit"}:
                break

            answer = ask_with_tool(cleaned)
            print(f"Final Answer: {answer}\n")


if __name__ == "__main__":
    sample_queries = [
        "How much does the wireless mouse cost and is it in stock?",
        "Do you have a webcam in stock?",
    ]
    for query in sample_queries:
        answer = ask_with_tool(query)
        print(f"Final Answer: {answer}\n")

    run_interactive_loop()