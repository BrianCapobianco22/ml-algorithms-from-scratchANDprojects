
# HACKER NEWS API - OVERVIEW
#
# 1. Connect to the Hacker News public API
# 2. Retrieve the IDs of the top 50 technology stories
# 3. Make API requests to collect each story's information
# 4. Filter stories published within the last 24 hours
# 5. Match AI-related terms and skip temporarily unavailable stories
# 6. Extract article titles, URLs, and publication dates
# 7. Organize the information into Python dictionaries
# 8. Store up to 10 AI-related articles in a list
# 9. Return the list to main.py to combine with other news sources
#
# PURPOSE:
# Automatically collect recent AI-related technology news from Hacker News
# so it can be included in the daily AI intelligence report.


# Import requests so Python can communicate with the Hacker News API
import re
import sys

import requests

# Import datetime tools to filter articles by publication date
from datetime import datetime, timezone, timedelta


AI_TERMS = re.compile(r"\b(?:AI|LLMs?|OpenAI|artificial intelligence)\b", re.IGNORECASE)


# Define a function that collects AI-related Hacker News articles
def get_hackernews():

    # URL for the Hacker News API's top stories
    url = "https://hacker-news.firebaseio.com/v0/topstories.json"

    # Send an HTTP GET request to the API
    # timeout=15 means stop waiting if the request takes over 15 seconds
    response = requests.get(url, timeout=15)

    # Raise an error if the API request was unsuccessful
    response.raise_for_status()

    # Convert the JSON response into a Python list of story IDs
    story_ids = response.json()

    # Create an empty list to store our AI-related articles
    articles = []
    failed_requests = 0
    candidates = story_ids[:50]

    # Calculate the time exactly 24 hours ago
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)

    # Loop through the first 50 top story IDs
    for story_id in candidates:

        # Build the API URL for an individual story
        # Each story has its own unique ID
        story_url = (
            "https://hacker-news.firebaseio.com/v0/item/"
            + str(story_id)
            + ".json"
        )

        # A failed item request should not discard the other stories.
        try:
            response = requests.get(story_url, timeout=15)
            response.raise_for_status()
            story = response.json()
        except (requests.RequestException, ValueError):
            failed_requests += 1
            continue

        # Skip the story if the API returned no data
        if not story:
            continue

        # Get the article's publication timestamp
        timestamp = story.get("time", 0)

        # Convert the Unix timestamp into a datetime object
        published = datetime.fromtimestamp(
            timestamp,
            tz=timezone.utc
        )

        # Skip articles published more than 24 hours ago
        if published < cutoff:
            continue

        # Extract the story's title
        # Use an empty string if the title is missing
        title = story.get("title", "")

        # Match whole terms so words like "paid" and "train" do not qualify.
        if not AI_TERMS.search(title):
            continue

        # Create a dictionary with standardized article information
        # This format matches the structure used by other news sources
        article = {

            # Identify where the article came from
            "source": "Hacker News",

            # Store the article's headline
            "title": title,

            # Hacker News does not always provide a description
            "description": "",

            # Get the original article URL
            # If no external URL exists, use its Hacker News discussion page
            "url": story.get(
                "url",
                "https://news.ycombinator.com/item?id="
                + str(story_id)
            ),

            # Store the publication time as a Unix timestamp
            "published": timestamp
        }

        # Add the article dictionary to our list
        articles.append(article)

        # Stop collecting once we have 10 matching articles
        if len(articles) == 10:
            break

    if candidates and failed_requests == len(candidates):
        raise RuntimeError("All Hacker News item requests failed.")
    if failed_requests:
        print(f"Hacker News skipped {failed_requests} failed item requests.", file=sys.stderr)

    # Return the collected articles to the code that called this function
    # main.py uses this list to combine Hacker News with other sources
    return articles


# This section only runs when hackernews.py is executed directly
# It does not run when main.py imports get_hackernews()
if __name__ == "__main__":

    # Call the function and store the returned articles
    articles = get_hackernews()

    # Print how many articles were collected
    print("Hacker News articles:", len(articles))

    # Loop through the collected articles
    for article in articles:

        # Print each article's title to the terminal
        print(article["title"])
