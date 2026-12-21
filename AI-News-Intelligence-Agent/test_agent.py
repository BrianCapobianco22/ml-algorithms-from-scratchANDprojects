"""
1. Duplicate links
   TechCrunch and Hacker News return the same URL. Check that the report
   generator gets one story and news.json saves that story and the briefing.
2. One source times out
   YouTube times out while TechCrunch returns a story. Check that news.json
   still saves the TechCrunch story and records a YouTube timeout warning.
3. Report generation fails
   Save a good run, then make the report generator fail on the next run.
   Check that the error is raised and news.json still holds the old results.
4. All three sources time out
   After a good run, make TechCrunch, YouTube, and Hacker News all time out.
   Check that the agent stops before asking for a report and keeps news.json.
5. All sources return empty lists
   Check that the report generator receives zero stories and that news.json
   saves an empty list, the supplied no-news message, and no warnings.
6. Two stories have no usable link
   One story has no URL field and the other has an empty URL. Check that
   both stories reach the report generator.
7. A duplicate link has extra spaces
   Add spaces around the Hacker News copy of a TechCrunch URL. Check that
   only the TechCrunch story reaches the report generator.
8. One Hacker News story request times out
   The first story request times out and the second returns an AI story.
   Check that the collector returns the second story.
9. A Hacker News story is exactly 24 hours old
   Freeze the clock and give the collector two AI stories. Check that it
   returns the one exactly 24 hours old and skips the one a second older.

The tests use fake API responses and save results in temporary files.
"""

import importlib.util
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import ModuleType
from unittest.mock import Mock, patch

import hackernews


# Each test starts with fresh sample data.
class AgentTests(unittest.TestCase):
    def setUp(self):
        # Use fake YouTube and OpenAI functions so tests need no API keys.
        youtube = ModuleType("youtube")
        youtube.get_youtube_news = Mock(return_value=[])
        summarizer = ModuleType("summarizer")
        summarizer.summarize_news = Mock(return_value="Sample briefing")

        # Load the agent with those fake functions.
        script = Path(__file__).with_name("main.py")
        spec = importlib.util.spec_from_file_location("agent_under_test", script)
        self.agent = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"youtube": youtube, "summarizer": summarizer}):
            spec.loader.exec_module(self.agent)

        # Save test results in a temporary folder.
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.agent.__file__ = str(folder / "main.py")
        self.output = folder / "news.json"

        # Start with one TechCrunch story and no Hacker News stories.
        self.story = {"source": "TechCrunch", "url": "https://example.com/story"}
        self.agent.get_techcrunch_news = Mock(return_value=[self.story])
        self.agent.get_hackernews = Mock(return_value=[])

    def test_removes_duplicate_links_before_summarizing(self):
        # Give two sources the same link.
        self.agent.get_hackernews.return_value = [
            {**self.story, "source": "Hacker News"}
        ]

        self.agent.main()

        # Check that the agent passes along and saves the story only once.
        self.agent.summarize_news.assert_called_once_with([self.story])
        saved = json.loads(self.output.read_text(encoding="utf-8"))
        self.assertEqual(saved["news"], [self.story])
        self.assertEqual(saved["report"], "Sample briefing")

    def test_saves_warning_and_continues_when_source_fails(self):
        # Pretend YouTube is down. The agent should still save the story and a warning.
        self.agent.get_youtube_news.side_effect = TimeoutError()

        self.agent.main()

        saved = json.loads(self.output.read_text(encoding="utf-8"))
        self.assertEqual(saved["news"], [self.story])
        self.assertEqual(saved["warnings"], ["YouTube collection failed (TimeoutError)."])

    def test_preserves_previous_results_when_summarizer_fails(self):
        self.agent.main()
        # Keep a copy of the good report, then make the next run fail.
        previous = self.output.read_bytes()
        self.agent.summarize_news.side_effect = RuntimeError("Summarizer unavailable")

        with self.assertRaisesRegex(RuntimeError, "Summarizer unavailable"):
            self.agent.main()

        # Check that the saved file still matches the original copy.
        self.assertEqual(self.output.read_bytes(), previous)

    def test_keeps_previous_results_when_all_sources_fail(self):
        self.agent.main()
        previous = self.output.read_bytes()
        self.agent.summarize_news.reset_mock()

        # Make all three sources fail on the next run.
        self.agent.get_techcrunch_news.side_effect = TimeoutError()
        self.agent.get_youtube_news.side_effect = TimeoutError()
        self.agent.get_hackernews.side_effect = TimeoutError()

        with self.assertRaisesRegex(RuntimeError, "All news sources failed"):
            self.agent.main()

        self.agent.summarize_news.assert_not_called()
        self.assertEqual(self.output.read_bytes(), previous)

    def test_saves_empty_story_list_and_no_news_message(self):
        self.agent.get_techcrunch_news.return_value = []

        # Stand in for the message the summarizer returns when there are no stories.
        message = "No AI news articles were found for today's report."
        self.agent.summarize_news.return_value = message

        self.agent.main()

        self.agent.summarize_news.assert_called_once_with([])
        saved = json.loads(self.output.read_text(encoding="utf-8"))
        self.assertEqual(saved["news"], [])
        self.assertEqual(saved["report"], message)
        self.assertEqual(saved["warnings"], [])

    def test_keeps_two_stories_without_links(self):
        # Test a missing URL field and an empty URL.
        first = {"title": "First story"}
        second = {"title": "Second story", "url": ""}
        self.agent.get_techcrunch_news.return_value = [first, second]

        self.agent.main()

        self.agent.summarize_news.assert_called_once_with([first, second])

    def test_treats_links_with_extra_spaces_as_duplicates(self):
        self.agent.get_hackernews.return_value = [
            {**self.story, "url": " " + self.story["url"] + " "}
        ]

        self.agent.main()

        self.agent.summarize_news.assert_called_once_with([self.story])


class HackerNewsTests(unittest.TestCase):
    def setUp(self):
        # Freeze the clock so the cutoff is the same every time.
        self.now = datetime(2026, 11, 21, 12, tzinfo=timezone.utc)
        clock = self.enterContext(patch.object(hackernews, "datetime", wraps=datetime))
        clock.now.return_value = self.now
        self.request = self.enterContext(patch.object(hackernews.requests, "get"))

    def test_skips_failed_request_and_keeps_next_story(self):
        story = {"title": "New AI tools", "time": int(self.now.timestamp())}
        self.request.side_effect = [
            Mock(json=Mock(return_value=[1, 2])),
            hackernews.requests.Timeout(),
            Mock(json=Mock(return_value=story)),
        ]

        articles = hackernews.get_hackernews()

        self.assertEqual([article["title"] for article in articles], ["New AI tools"])

    def test_includes_story_at_cutoff_and_skips_older_story(self):
        cutoff = int((self.now - timedelta(hours=24)).timestamp())
        at_cutoff = {"title": "AI story at cutoff", "time": cutoff}
        too_old = {"title": "Older AI story", "time": cutoff - 1}
        self.request.side_effect = [
            Mock(json=Mock(return_value=[1, 2])),
            Mock(json=Mock(return_value=at_cutoff)),
            Mock(json=Mock(return_value=too_old)),
        ]

        articles = hackernews.get_hackernews()

        self.assertEqual([article["title"] for article in articles], ["AI story at cutoff"])


# Run the tests when you start this file with Python.
if __name__ == "__main__":
    unittest.main()
