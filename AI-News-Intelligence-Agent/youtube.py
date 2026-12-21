# 1. Search YouTube for recent AI-related videos
# 2. Collect video information and return it to main.py
# 3. Use the YouTube Data API to automatically retrieve videos
# 4. Extract titles, descriptions, channels, publication dates, and URLs
# 5. Filter out videos with non-English titles
# 6. Organize the information into Python dictionaries
# 7. Store the dictionaries in a list
# 8. Return the list to main.py, where it is combined with other news sources

import requests
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta, timezone
from langdetect import detect, DetectorFactory, LangDetectException

# Make language detection consistent
DetectorFactory.seed = 0

# Load API keys from .env
load_dotenv()

api_key = os.getenv("YOUTUBE_API_KEY")


# Check whether a video title is in English
def is_english(title):
    try:
        return detect(title) == "en"
    except LangDetectException:
        return False


# Collect recent AI news videos from YouTube
def get_youtube_news():

    # Make sure the API key exists
    if not api_key:
        raise ValueError("YouTube API key not found")

    # YouTube search API endpoint
    url = "https://www.googleapis.com/youtube/v3/search"

    # Calculate the time 24 hours ago
    yesterday = datetime.now(timezone.utc) - timedelta(hours=24)

    # Format the date for YouTube
    published_after = yesterday.isoformat().replace("+00:00", "Z")

    # YouTube search parameters
    params = {
        "part": "snippet",
        "q": "artificial intelligence news",
        "type": "video",
        "order": "date",
        "maxResults": 30,
        "relevanceLanguage": "en",
        "regionCode": "US",
        "publishedAfter": published_after,
        "key": api_key
    }

    # Request videos from YouTube
    response = requests.get(
        url,
        params=params,
        timeout=15
    )

    # Check for API errors
    response.raise_for_status()

    # Convert response to a Python dictionary
    data = response.json()

    # Store English-language videos
    videos = []

    # Loop through the returned videos
    for item in data.get("items", []):

        # Extract the title
        title = item["snippet"]["title"]

        # Skip titles that are not detected as English
        if not is_english(title):
            continue

        # Extract video information
        video = {
            "source": "YouTube",
            "title": title,
            "description": item["snippet"].get("description", ""),
            "summary": item["snippet"].get("description", ""),
            "published": item["snippet"]["publishedAt"],
            "channel": item["snippet"]["channelTitle"],
            "url": "https://www.youtube.com/watch?v=" + item["id"]["videoId"]
        }

        # Add the video to our list
        videos.append(video)

        # Stop once we have 10 English videos
        if len(videos) == 10:
            break

    # Return the collected videos
    return videos


# Run this section only when executing youtube.py directly
if __name__ == "__main__":

    # Collect YouTube videos
    videos = get_youtube_news()

    # Display total collected
    print("Total English YouTube videos:", len(videos))

    # Display each video
    for video in videos:
        print(video["title"])
        print(video["url"])
        print()
