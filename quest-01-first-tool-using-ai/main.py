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


def ask_with_tool(question: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "your_api_key_here":
        raise RuntimeError("Missing GEMINI_API_KEY in quest-01-first-tool-using-ai/.env")

    client = genai.Client(api_key=api_key)

    # Step 1 & 2: Send user question + tool schema to Gemini
    contents = [
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=question)],
        )
    ]
    config = types.GenerateContentConfig(
        tools=tools,
        temperature=0,
        system_instruction=(
            "You are a helpful store assistant. Always use get_product_price "
            "for product prices or stock checks instead of guessing."
        ),
    )

    print(f"\n[Step 1-2] User asked: {question!r}")
    response = client.models.generate_content(
        model=MODEL_ID,
        contents=contents,
        config=config,
    )

    # Step 3: Check if Gemini requested a tool call
    candidate = response.candidates[0]
    function_calls = [
        part.function_call
        for part in candidate.content.parts
        if part.function_call is not None
    ]

    if not function_calls:
        print("[Step 3] No tool call requested; returning direct answer.")
        return response.text or ""

    # Append Gemini's tool-call turn to conversation history
    contents.append(candidate.content)

    # Step 4: Execute the local Python function(s) and collect results
    response_parts = []
    for call in function_calls:
        args = dict(call.args or {})
        print(f"[Step 3] Gemini requested tool: {call.name}({args})")

        if call.name == "get_product_price":
            result = get_product_price(product_name=args.get("product_name", ""))
        else:
            result = {"error": f"Unknown tool: {call.name}"}

        print(f"[Step 4] Executed locally -> {result}")
        response_parts.append(
            types.Part.from_function_response(
                name=call.name,
                response={"result": result},
            )
        )

    # Send tool outputs back to Gemini
    contents.append(types.Content(role="user", parts=response_parts))

    # Step 5: Gemini synthesizes the final answer from the tool output
    final_response = client.models.generate_content(
        model=MODEL_ID,
        contents=contents,
        config=config,
    )
    print("[Step 5] Final answer generated.")
    return final_response.text or ""


if __name__ == "__main__":
    for query in [
        "How much does the wireless mouse cost and is it in stock?",
        "Do you have a webcam in stock?",
    ]:
        answer = ask_with_tool(query)
        print(f"Final Answer: {answer}\n")
