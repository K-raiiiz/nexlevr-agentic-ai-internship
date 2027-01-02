import feedparser

TECH_FEEDS = {
    "TechCrunch": "https://techcrunch.com/feed/",
    "The Verge": "https://www.theverge.com/rss/index.xml",
    "Ars Technica": "https://feeds.arstechnica.com/arstechnica/index",
    "Wired": "https://www.wired.com/feed/rss",
    "Hacker News": "https://news.ycombinator.com/rss",
}


def fetch_daily_trends(max_per_source: int = 2) -> dict:
    """Fetch the latest headlines and links from 5 tech RSS feeds."""
    try:
        limit = max(1, min(int(max_per_source), 5))
    except (TypeError, ValueError):
        limit = 2

    articles = []
    errors = []

    for source_name, url in TECH_FEEDS.items():
        try:
            feed = feedparser.parse(url)
            entries = getattr(feed, "entries", []) or []
            for entry in entries[:limit]:
                title = (entry.get("title") or "").strip()
                link = (entry.get("link") or "").strip()
                if title and link:
                    articles.append(
                        {
                            "source": source_name,
                            "title": title,
                            "link": link,
                        }
                    )
        except Exception as exc:
            errors.append(f"{source_name}: {exc}")

    return {
        "industry": "tech",
        "sources_checked": len(TECH_FEEDS),
        "article_count": len(articles),
        "articles": articles,
        "errors": errors,
    }


if __name__ == "__main__":
    data = fetch_daily_trends(max_per_source=2)
    print(f"Fetched {data['article_count']} articles from {data['sources_checked']} sources.")
    for item in data["articles"]:
        print(f"- [{item['source']}] {item['title']} -> {item['link']}")
    if data["errors"]:
        print("Errors:", data["errors"])
