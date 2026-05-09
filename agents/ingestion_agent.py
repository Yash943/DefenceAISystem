"""
GICAP — Data Ingestion Agent
Pluggable source adapter framework for collecting OSINT from multiple channels.
Each source is a lightweight adapter that fetches, normalizes, and deduplicates data.
All processing happens via cloud APIs — zero heavy work on your PC.
"""

import os
import sys
import hashlib
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.schemas import RawEvent, Severity


# ─── BASE SOURCE ADAPTER ──────────────────────────────────────────────────────
class SourceAdapter(ABC):
    """Base class for all OSINT source adapters."""

    @property
    @abstractmethod
    def source_name(self) -> str:
        """Unique identifier for this source."""
        ...

    @abstractmethod
    def fetch(self, since_hours: int = 24) -> list[RawEvent]:
        """Fetch recent events from this source."""
        ...

    def health_check(self) -> bool:
        """Check if the source is reachable. Override for custom checks."""
        return True


# ─── GDELT ADAPTER (Free, No API Key Needed) ──────────────────────────────────
class GDELTAdapter(SourceAdapter):
    """
    Fetches global events from the GDELT Project.
    GDELT monitors news from every country in 100+ languages, updated every 15 minutes.
    Completely free, no API key required.
    """
    GDELT_DOC_API = "https://api.gdeltproject.org/api/v2/doc/doc"

    @property
    def source_name(self) -> str:
        return "GDELT"

    def fetch(self, since_hours: int = 24, query: str = "conflict OR war OR military OR sanctions") -> list[RawEvent]:
        import httpx

        params = {
            "query": query,
            "mode": "ArtList",
            "maxrecords": "50",
            "format": "json",
            "timespan": f"{since_hours}h",
            "sort": "DateDesc",
        }

        print(f"[GDELT] Fetching events for query: '{query}' (last {since_hours}h)...")
        try:
            response = httpx.get(self.GDELT_DOC_API, params=params, timeout=15.0)
            response.raise_for_status()
            data = response.json()
        except Exception as e:
            print(f"[GDELT] Error: {e}")
            return []

        articles = data.get("articles", [])
        events = []
        for article in articles:
            events.append(RawEvent(
                source_name="GDELT",
                published_date=datetime.fromisoformat(
                    article.get("seendate", datetime.now().isoformat())[:19]
                ) if article.get("seendate") else datetime.now(),
                content=article.get("title", ""),
                url=article.get("url"),
            ))

        print(f"[GDELT] Retrieved {len(events)} events")
        return events


# ─── RSS NEWS FEED ADAPTER (Free, No API Key) ─────────────────────────────────
class RSSFeedAdapter(SourceAdapter):
    """
    Fetches news from RSS feeds of major international outlets.
    Reuters, AP, BBC, Al Jazeera, etc. — all free public RSS feeds.
    """
    DEFAULT_FEEDS = [
        ("Reuters World", "https://feeds.reuters.com/Reuters/worldNews"),
        ("BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
        ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),
    ]

    def __init__(self, feeds: list[tuple[str, str]] | None = None):
        self.feeds = feeds or self.DEFAULT_FEEDS

    @property
    def source_name(self) -> str:
        return "RSS_NEWS"

    def fetch(self, since_hours: int = 24) -> list[RawEvent]:
        try:
            import feedparser
        except ImportError:
            print("[RSS] Install feedparser: pip install feedparser")
            return []

        cutoff = datetime.now() - timedelta(hours=since_hours)
        events = []

        for feed_name, feed_url in self.feeds:
            print(f"[RSS] Fetching {feed_name}...")
            try:
                feed = feedparser.parse(feed_url)
                for entry in feed.entries[:20]:  # Bounded: max 20 per feed
                    pub_date = datetime(*entry.published_parsed[:6]) if hasattr(entry, "published_parsed") and entry.published_parsed else datetime.now()
                    if pub_date >= cutoff:
                        summary = entry.get("summary", entry.get("title", ""))
                        events.append(RawEvent(
                            source_name=f"RSS/{feed_name}",
                            published_date=pub_date,
                            content=f"{entry.get('title', '')}. {summary}",
                            url=entry.get("link"),
                        ))
            except Exception as e:
                print(f"[RSS] Error fetching {feed_name}: {e}")

        print(f"[RSS] Retrieved {len(events)} articles from {len(self.feeds)} feeds")
        return events


# ─── REDDIT ADAPTER (Free via PRAW) ───────────────────────────────────────────
class RedditAdapter(SourceAdapter):
    """
    Monitors geopolitical subreddits for trending discussions.
    Uses Reddit's public JSON API (no auth needed for read-only).
    """
    SUBREDDITS = ["worldnews", "geopolitics", "InternationalNews"]

    @property
    def source_name(self) -> str:
        return "REDDIT"

    def fetch(self, since_hours: int = 24) -> list[RawEvent]:
        import httpx

        events = []
        headers = {"User-Agent": "GICAP/1.0 (research)"}

        for subreddit in self.SUBREDDITS:
            url = f"https://www.reddit.com/r/{subreddit}/hot.json?limit=15"
            print(f"[REDDIT] Fetching r/{subreddit}...")
            try:
                resp = httpx.get(url, headers=headers, timeout=10.0, follow_redirects=True)
                resp.raise_for_status()
                posts = resp.json().get("data", {}).get("children", [])
                for post in posts:
                    d = post.get("data", {})
                    events.append(RawEvent(
                        source_name=f"Reddit/r/{subreddit}",
                        published_date=datetime.fromtimestamp(d.get("created_utc", 0)),
                        content=f"{d.get('title', '')}. {d.get('selftext', '')[:500]}",
                        url=f"https://reddit.com{d.get('permalink', '')}",
                    ))
            except Exception as e:
                print(f"[REDDIT] Error on r/{subreddit}: {e}")

        print(f"[REDDIT] Retrieved {len(events)} posts")
        return events


# ─── DEDUPLICATION ENGINE ──────────────────────────────────────────────────────
class Deduplicator:
    """Removes duplicate events using content hashing."""

    def __init__(self):
        self.seen_hashes: set[str] = set()

    def deduplicate(self, events: list[RawEvent]) -> list[RawEvent]:
        unique = []
        for event in events:
            content_hash = hashlib.md5(event.content.lower().strip().encode()).hexdigest()
            if content_hash not in self.seen_hashes:
                self.seen_hashes.add(content_hash)
                unique.append(event)
        removed = len(events) - len(unique)
        if removed > 0:
            print(f"[DEDUP] Removed {removed} duplicates")
        return unique


# ─── DATA INGESTION AGENT ─────────────────────────────────────────────────────
class DataIngestionAgent:
    """
    Orchestrates all source adapters to collect and deduplicate OSINT data.
    Lightweight — your PC just makes HTTP calls, no heavy processing.
    """

    def __init__(self):
        self.adapters: list[SourceAdapter] = []
        self.deduplicator = Deduplicator()

    def register(self, adapter: SourceAdapter):
        """Register a new OSINT source adapter."""
        self.adapters.append(adapter)
        print(f"[INGESTION] Registered source: {adapter.source_name}")

    def collect(self, since_hours: int = 24) -> list[RawEvent]:
        """Collect events from all registered sources."""
        print(f"\n{'='*60}")
        print(f"  GICAP // DATA INGESTION AGENT")
        print(f"  Collecting from {len(self.adapters)} sources (last {since_hours}h)")
        print(f"{'='*60}\n")

        all_events: list[RawEvent] = []
        for adapter in self.adapters:
            try:
                events = adapter.fetch(since_hours=since_hours)
                all_events.extend(events)
            except Exception as e:
                print(f"[ERROR] {adapter.source_name} failed: {e}")

        # Deduplicate across all sources
        unique_events = self.deduplicator.deduplicate(all_events)

        # Sort by date (newest first)
        unique_events.sort(key=lambda e: e.published_date, reverse=True)

        print(f"\n[INGESTION] Total: {len(all_events)} raw -> {len(unique_events)} unique events")
        return unique_events


# ─── CLI TEST RUNNER ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    agent = DataIngestionAgent()

    # Register free sources (no API keys needed for these!)
    agent.register(GDELTAdapter())
    agent.register(RedditAdapter())
    # agent.register(RSSFeedAdapter())  # Uncomment after: pip install feedparser

    events = agent.collect(since_hours=24)

    # Display results
    print(f"\n{'='*60}")
    print(f"  INGESTION REPORT - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")

    for i, event in enumerate(events[:15]):  # Show first 15
        print(f"\n  [{event.source_name}] {event.published_date.strftime('%H:%M')}")
        print(f"  {event.content[:120]}...")
        if event.url:
            print(f"  -> {event.url[:80]}")

    print(f"\n  Total events available: {len(events)}")
    print(f"{'='*60}")
