# Quest 2: Daily Trends Digest Agent

A Python tool-calling agent for the **Nexlevr Agentic AI Developer Internship** built with the **Google GenAI SDK** (`google-genai`), **`gemini-3.5-flash-lite`**, and **`feedparser`**. Instead of relying on static training data or inventing news, the model calls a local Python tool—`fetch_daily_trends`—to pull live headlines and links from 5 tech RSS feeds, then synthesizes a grounded 5-bullet daily digest with social media post ideas.

---

## RSS Feed Sources

Defined in [`feeds.py`](feeds.py) (`TECH_FEEDS`):

| Source | RSS Feed URL |
| :--- | :--- |
| **TechCrunch** | `https://techcrunch.com/feed/` |
| **The Verge** | `https://www.theverge.com/rss/index.xml` |
| **Ars Technica** | `https://feeds.arstechnica.com/arstechnica/index` |
| **Wired** | `https://www.wired.com/feed/rss` |
| **Hacker News** | `https://news.ycombinator.com/rss` |

---

## How the 5-Step Tool-Calling Loop Works

`main.py` orchestrates a **5-step, 2-call relay** between `gemini-3.5-flash-lite`, `feeds.py`, and the 5 tech RSS feeds:

```mermaid
sequenceDiagram
    participant M as main.py (Orchestrator)
    participant G as Gemini (gemini-3.5-flash-lite)
    participant F as feeds.py
    participant R as 5 Tech RSS Feeds

    M->>G: 1-2. Sends prompt + fetch_daily_trends FunctionDeclaration (temperature=0.2)
    G-->>M: 3. Returns function_call: fetch_daily_trends(max_per_source)
    M->>M: Appends model tool-call turn to contents
    M->>F: 4. Executes fetch_daily_trends(max_per_source) locally
    F->>R: Fetches & parses feeds via feedparser
    R-->>F: Returns latest entries (title & link)
    F-->>M: Returns dict (industry, sources_checked, article_count, articles, errors)
    M->>G: 5. Sends full contents + function_response (role="user")
    G-->>M: Returns 5-bullet digest with source URLs & post ideas
```

### Step-by-Step Breakdown

1. **Prompt Setup:** `main.py` builds today's prompt for the configured `brand_focus` (defaulting to `"a tech and AI startup"` when run as a script) requesting a 5-bullet digest with exact source names, URLs, and one social media post idea per bullet.
2. **Model Request with Tool Schema:** `main.py` sends the prompt, system instruction, and the `fetch_daily_trends` `FunctionDeclaration` (optional integer `max_per_source`, 1 to 5) to `gemini-3.5-flash-lite` with `temperature=0.2`.
3. **Tool Call Request:** Gemini responds with a `function_call` for `fetch_daily_trends`. `_extract_text_and_calls()` reads `candidates[0].content.parts` directly, and `main.py` appends the model's tool-call turn to `contents` to keep the conversation history properly paired.
4. **Local RSS Fetch:** `main.py` runs `fetch_daily_trends(max_per_source=args.get("max_per_source", 2))` in `feeds.py` (which clamps `max_per_source` to `1..5` and returns `{industry, sources_checked, article_count, articles, errors}`). The result is wrapped with `types.Part.from_function_response(...)` and appended as `types.Content(role="user", ...)`.
5. **Grounded Digest Generation:** A second `generate_content` call sends the full `contents` history back to `gemini-3.5-flash-lite`, which outputs the final 5-bullet digest using only the links returned by the tool.

---

## Project Structure

```text
quest-02-daily-trends-digest/
├── main.py          # Entry point, MODEL_ID, FunctionDeclaration, 5-step tool-calling loop
├── feeds.py         # Offline-testable RSS fetcher using feedparser across 5 tech feeds
├── requirements.txt # Python dependencies (google-genai, python-dotenv, feedparser)
├── .env.example     # Environment variable template (GEMINI_API_KEY placeholder)
├── .env             # Local secrets (ignored by Git)
└── README.md        # Project documentation
```

---

## Setup & Run

```bash
cd quest-02-daily-trends-digest
py -3.10 -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env   # replace placeholder with your GEMINI_API_KEY
python feeds.py        # verify RSS fetcher independently without Gemini API calls
python main.py         # run the full 5-step digest agent
```

- `python feeds.py` runs `fetch_daily_trends(max_per_source=2)` directly without calling Gemini or needing `GEMINI_API_KEY` (internet access is still needed to fetch the live RSS feeds).
- `main.py` loads `GEMINI_API_KEY` from `quest-02-daily-trends-digest/.env` (which is ignored by the repository's `.gitignore`).
- No CLI flags are required or defined.

---

## Sample Output

*Illustrative example — actual headlines, links, and `max_per_source` values depend on the live RSS feeds and model call at runtime.*

```text
[Step 1-2] Asking Gemini to gather today's 5-source tech digest...
[Step 3] Gemini requested tool: fetch_daily_trends({'max_per_source': 3})
[Step 4] Fetched 15 articles from 5 sources.
[Step 5] Daily 5-bullet digest generated.

- **Trend summary:** AI coding tools continue shifting toward multi-step autonomous workflows for engineering teams.
  - **Source:** TechCrunch — https://techcrunch.com/...
  - **Social media post idea:** Share a short poll asking developers which repetitive coding task they would delegate to an agent first.
- **Trend summary:** Hardware makers are highlighting tighter on-device AI integration across upcoming consumer laptops and phones.
  - **Source:** The Verge — https://www.theverge.com/...
  - **Social media post idea:** Post a quick comparison graphic outlining cloud vs. on-device inference trade-offs (latency, privacy, cost).
- **Trend summary:** Security researchers flag new supply-chain risks around unverified open-source dependencies and automated CI pipelines.
  - **Source:** Ars Technica — https://arstechnica.com/...
  - **Social media post idea:** Publish a 3-point checklist showing how your startup audits third-party packages before shipping.
- **Trend summary:** New regulation and policy debates focus on transparency and evaluation standards for deployed AI systems.
  - **Source:** Wired — https://www.wired.com/...
  - **Social media post idea:** Write a LinkedIn post explaining one practical step your team takes to ground AI outputs in verifiable sources.
- **Trend summary:** Developers on Hacker News are debating lightweight, single-purpose agent architectures over heavy orchestration frameworks.
  - **Source:** Hacker News — https://news.ycombinator.com/...
  - **Social media post idea:** Share a brief thread breaking down your minimal Python tool-calling loop and why you keep the stack small.
```
