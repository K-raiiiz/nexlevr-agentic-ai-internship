import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

from feeds import fetch_daily_trends

ENV_PATH = Path(__file__).parent / ".env"
load_dotenv(ENV_PATH)

MODEL_ID = "gemini-3.5-flash-lite"

fetch_trends_declaration = types.FunctionDeclaration(
    name="fetch_daily_trends",
    description=(
        "Fetch recent news headlines and source links from 5 tech RSS feeds "
        "to build a daily trends digest."
    ),
    parameters={
        "type": "OBJECT",
        "properties": {
            "max_per_source": {
                "type": "INTEGER",
                "description": "How many recent headlines to pull per RSS feed (1 to 5).",
            }
        },
        "required": [],
    },
)

tools = [types.Tool(function_declarations=[fetch_trends_declaration])]


def _extract_text_and_calls(response) -> tuple[str, list]:
    candidates = getattr(response, "candidates", None) or []
    if not candidates:
        return "", []
    parts = getattr(candidates[0].content, "parts", None) or []
    calls = [p.function_call for p in parts if getattr(p, "function_call", None) is not None]
    texts = [p.text for p in parts if getattr(p, "text", None)]
    return "\n".join(texts), calls


def generate_daily_digest(brand_focus: str = "a modern tech brand") -> str:
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key or api_key == "your_actual_api_key_here":
        return "Error: Missing GEMINI_API_KEY in quest-02-daily-trends-digest/.env"

    today = datetime.now().strftime("%B %d, %Y")
    prompt = (
        f"Create today's ({today}) daily trends digest for {brand_focus}. "
        "Call fetch_daily_trends to get real headlines and links from the 5 RSS feeds. "
        "Then output EXACTLY 5 bullet points. Each bullet must include:\n"
        "- A crisp summary of the trend/news\n"
        "- The exact source name and source URL from the tool output\n"
        "- One practical social media post idea the brand could publish today\n"
        "Do not invent links or news that were not returned by the tool."
    )

    config = types.GenerateContentConfig(
        tools=tools,
        temperature=0.2,
        system_instruction=(
            "You are a daily industry trends agent. Always call fetch_daily_trends "
            "before writing the digest, and only cite URLs returned by the tool."
        ),
    )
    contents = [types.Content(role="user", parts=[types.Part.from_text(text=prompt)])]

    client = None
    try:
        client = genai.Client(api_key=api_key)
        print("[Step 1-2] Asking Gemini to gather today's 5-source tech digest...")
        response = client.models.generate_content(
            model=MODEL_ID,
            contents=contents,
            config=config,
        )

        fallback_text, function_calls = _extract_text_and_calls(response)
        if not function_calls:
            return fallback_text or "No response returned by the model."

        contents.append(response.candidates[0].content)

        response_parts = []
        for call in function_calls:
            args = dict(call.args or {})
            print(f"[Step 3] Gemini requested tool: {call.name}({args})")

            if call.name == "fetch_daily_trends":
                result = fetch_daily_trends(max_per_source=args.get("max_per_source", 2))
                print(
                    f"[Step 4] Fetched {result['article_count']} articles "
                    f"from {result['sources_checked']} sources."
                )
            else:
                result = {"error": f"Unknown tool: {call.name}"}

            response_parts.append(
                types.Part.from_function_response(
                    name=call.name,
                    response={"result": result},
                )
            )

        contents.append(types.Content(role="user", parts=response_parts))

        final_response = client.models.generate_content(
            model=MODEL_ID,
            contents=contents,
            config=config,
        )
        print("[Step 5] Daily 5-bullet digest generated.\n")
        final_text, _ = _extract_text_and_calls(final_response)
        return final_text or "No digest returned by the model."
    except Exception as exc:
        return f"Error during digest generation: {exc}"
    finally:
        if client is not None and hasattr(client, "close"):
            try:
                client.close()
            except Exception:
                pass


if __name__ == "__main__":
    digest = generate_daily_digest(brand_focus="a tech and AI startup")
    print(digest)
