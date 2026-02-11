import os
from datetime import datetime, timedelta
import praw
from core.filter import GigEntry, filter_processor
from core.config_manager import config_manager
from core.dispatcher import dispatcher
from utils.logger import logger


class RedditConnector:
    def __init__(self):
        self.client_id = os.getenv("REDDIT_CLIENT_ID")
        self.client_secret = os.getenv("REDDIT_CLIENT_SECRET")
        self.user_agent = os.getenv("REDDIT_USER_AGENT", "gigradar/0.1")
        self.subreddits = ["forhire", "freelance", "Jobs4Bitcoins", "remotejs"]
        self.queries = ["hiring", "bounty", "looking for", "remote", "web3", "ai"]

        placeholder = {"your_reddit_client_id_here", "your_reddit_client_secret_here"}
        if self.client_id and self.client_secret and self.client_id not in placeholder and self.client_secret not in placeholder:
            self.reddit = praw.Reddit(
                client_id=self.client_id,
                client_secret=self.client_secret,
                user_agent=self.user_agent,
            )
        else:
            self.reddit = None

    def poll(self):
        if not self.reddit:
            logger.warning("Reddit API credentials not set, skipping Reddit polling.")
            return

        logger.info("Polling Reddit for new gigs...")
        since = datetime.utcnow() - timedelta(days=1)
        for subreddit in self.subreddits:
            try:
                for query in self.queries:
                    results = self.reddit.subreddit(subreddit).search(query, sort="new", limit=10)
                    for post in results:
                        if datetime.utcfromtimestamp(post.created_utc) < since:
                            continue
                        content = f"{post.title}\n{post.selftext[:300]}"
                        if filter_processor.is_duplicate(content):
                            continue

                        entry = GigEntry(
                            source="Reddit",
                            content=content,
                            link=f"https://reddit.com{post.permalink}",
                            timestamp=datetime.utcfromtimestamp(post.created_utc).isoformat(),
                            credibility_score=5,
                        )

                        score = filter_processor.calculate_score(entry)
                        for user_id, prefs in config_manager.config.users.items():
                            if filter_processor.matches_user_prefs(entry, prefs):
                                dispatcher.dispatch_to_user(prefs, entry, score)
            except Exception as e:
                logger.error(f"Reddit polling error for r/{subreddit}: {e}")


reddit_connector = RedditConnector()