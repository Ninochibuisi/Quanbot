import requests
from datetime import datetime, timedelta, timezone
from core.filter import GigEntry, filter_processor
from core.config_manager import config_manager
from core.dispatcher import dispatcher
from utils.logger import logger


class HackerNewsConnector:
    def __init__(self):
        self.search_url = "https://hn.algolia.com/api/v1/search_by_date"
        self.queries = ["hiring remote", "freelance developer", "contractor", "bounty"]

    def poll(self):
        logger.info("Polling Hacker News for new gigs...")
        since = datetime.now(timezone.utc) - timedelta(days=1)
        for query in self.queries:
            try:
                params = {"query": query, "tags": "story", "hitsPerPage": 10}
                response = requests.get(self.search_url, params=params, timeout=10)
                if response.status_code != 200:
                    logger.error(f"HN API error: {response.status_code} {response.text}")
                    continue

                data = response.json()
                for hit in data.get("hits", []):
                    created_at = datetime.fromisoformat(hit.get("created_at").replace("Z", "+00:00"))
                    if created_at < since:
                        continue

                    content = f"{hit.get('title', '')}\n{hit.get('story_text', '')}"
                    if filter_processor.is_duplicate(content):
                        continue

                    entry = GigEntry(
                        source="Hacker News",
                        content=content,
                        link=hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
                        timestamp=created_at.isoformat(),
                        credibility_score=6,
                    )

                    score = filter_processor.calculate_score(entry)
                    for user_id, prefs in config_manager.config.users.items():
                        if filter_processor.matches_user_prefs(entry, prefs):
                            dispatcher.dispatch_to_user(prefs, entry, score)
            except Exception as e:
                logger.error(f"HN polling error for query '{query}': {e}")


hn_connector = HackerNewsConnector()