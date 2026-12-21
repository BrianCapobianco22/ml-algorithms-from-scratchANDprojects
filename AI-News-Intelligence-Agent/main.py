# AI News Agent
#
# This file runs the workflow used by the Streamlit button and the daily
# Windows scheduled task. It collects AI news and saves a briefing for the
# dashboard.
#
# Features
# - Collects up to 20 TechCrunch RSS entries and calls the YouTube and
#   Hacker News collectors for more stories.
# - Removes repeated URLs before sending the combined list to the summarizer.
# - Records a warning if a source fails and continues with available sources.
#   If all sources fail, the run stops.
# - Calls the OpenAI summarizer to generate the briefing.
# - Saves the stories, briefing, update time, and warnings together in news.json.
#   The previous results remain available if the run fails before replacement.

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile

import feedparser
import requests

from youtube import get_youtube_news
from hackernews import get_hackernews
from summarizer import summarize_news


def get_techcrunch_news():
    # Download the TechCrunch AI RSS feed and check for HTTP errors.
    rss_url = "https://techcrunch.com/category/artificial-intelligence/feed/"
    response = requests.get(rss_url, timeout=15)
    response.raise_for_status()
    # Parse the downloaded feed. A feed with recoverable entries can still be used.
    feed = feedparser.parse(response.content)
    if feed.bozo and not feed.entries:
        raise ValueError("TechCrunch returned an unreadable RSS feed.")

    techcrunch_articles = []

    # Take up to 20 entries and map them to the same fields used by other sources.
    for entry in feed.entries[:20]:

        article = {
            "source": "TechCrunch",
            "title": entry.get("title", ""),
            "description": entry.get("summary", ""),
            "url": entry.get("link", ""),
            "published": entry.get("published", "")
        }

        techcrunch_articles.append(article)

    return techcrunch_articles


def main():
    # Save results beside this script, regardless of where the command starts.
    folder = Path(__file__).parent
    all_news = []
    warnings = []
    # Track links separately so each URL only appears once in the briefing input.
    seen_urls = set()
    successful_sources = 0

    # Pair each source name with the function that collects its items.
    for source, collect in (
        ("TechCrunch", get_techcrunch_news),
        ("YouTube", get_youtube_news),
        ("Hacker News", get_hackernews),
    ):
        print(f"Collecting {source} news...")
        # If one collector fails, record the warning and move on to the next source.
        try:
            items = collect()
        except Exception as error:
            # Exception messages from HTTP clients may contain API keys in URLs.
            warning = f"{source} collection failed ({type(error).__name__})."
            warnings.append(warning)
            print(warning, file=sys.stderr)
            continue

        # A source counts as successful when it returns, even if it found no items.
        successful_sources += 1
        for item in items:
            # Keep the first copy of each URL and retain entries without a URL.
            url = (item.get("url") or "").strip()
            if url and url in seen_urls:
                continue
            if url:
                seen_urls.add(url)
            all_news.append(item)

    # Keep the previous results if none of the sources could be reached successfully.
    if not successful_sources:
        raise RuntimeError("All news sources failed.")

    print("Total unique news items:", len(all_news))
    print("Generating AI daily report...")
    # Send the combined story list to the summarizer before publishing any results.
    report = summarize_news(all_news)

    # Write both outputs to a sibling temporary file, then replace the snapshot
    # in one operation. A failed run leaves the previous snapshot available.
    snapshot = {
        "news": all_news,
        "report": report,
        # Store the update time as a UTC string the dashboard can read.
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "warnings": warnings,
    }
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=folder, delete=False
    ) as file:
        temporary_path = Path(file.name)
        try:
            json.dump(snapshot, file, indent=4, ensure_ascii=False)
            # Close the temporary file before replacing the dashboard file on Windows.
            file.close()
            temporary_path.replace(folder / "news.json")
        finally:
            # Clean up the temporary file if writing or replacing the results failed.
            file.close()
            temporary_path.unlink(missing_ok=True)

    print("AI News Agent completed.")


# Start the workflow when this file is run directly.
if __name__ == "__main__":
    main()
