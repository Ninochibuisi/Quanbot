import os
import requests
from core.filter import GigEntry, filter_processor
from core.config_manager import config_manager
from core.dispatcher import dispatcher
from utils.logger import logger
from datetime import datetime

class XConnector:
    def __init__(self):
        self.bearer_token = os.getenv("X_BEARER_TOKEN")
        self.search_url = "https://api.twitter.com/2/tweets/search/recent"
        self.query = "(hiring OR bounty OR 'looking for') (solidity OR web3 OR python) -is:retweet lang:en"

    def _create_headers(self):
        return {"Authorization": f"Bearer {self.bearer_token}"}

    def poll(self):
        if not self.bearer_token:
            logger.warning("X_BEARER_TOKEN not set, skipping X polling.")
            return

        logger.info("Polling X for new gigs...")
        params = {
            'query': self.query,
            'max_results': 10,
            'tweet.fields': 'created_at,author_id'
        }

        try:
            response = requests.get(self.search_url, headers=self._create_headers(), params=params)
            if response.status_code != 200:
                logger.error(f"X API error: {response.status_code} {response.text}")
                return

            data = response.json()
            tweets = data.get('data', [])
            
            for tweet in tweets:
                content = tweet['text']
                if filter_processor.is_duplicate(content):
                    continue
                
                tweet_id = tweet['id']
                link = f"https://twitter.com/i/web/status/{tweet_id}"
                
                entry = GigEntry(
                    source="X (Twitter)",
                    content=content,
                    link=link,
                    timestamp=tweet['created_at'],
                    credibility_score=4 # X is noisier
                )
                
                score = filter_processor.calculate_score(entry)
                
                for user_id, prefs in config_manager.config.users.items():
                    if filter_processor.matches_user_prefs(entry, prefs):
                        dispatcher.dispatch_to_user(prefs, entry, score)
                            
        except Exception as e:
            logger.error(f"X polling error: {e}")

x_connector = XConnector()
