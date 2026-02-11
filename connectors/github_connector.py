import os
from github import Github
from core.filter import GigEntry, filter_processor
from core.config_manager import config_manager
from core.dispatcher import dispatcher
from utils.logger import logger
from datetime import datetime, timedelta

class GitHubConnector:
    def __init__(self):
        token = os.getenv("GITHUB_TOKEN")
        self.gh = Github(token) if token else Github()
        self.job_terms = [
            "hiring",
            "contract",
            "contractor",
            "freelance",
            "bounty",
            "paid",
            "stipend",
        ]
        self.niche_terms = ["web3", "defi", "solidity", "rust", "ai", "ml", "python", "frontend", "backend"]

    def _is_job_issue(self, title: str, body: str) -> bool:
        text = f"{title}\n{body}".lower()
        if not any(term in text for term in self.job_terms):
            return False

        noisy_terms = ["chore", "refactor", "bump", "release", "merge", "dependency update"]
        if any(term in title.lower() for term in noisy_terms):
            return False

        return True

    def _build_queries(self):
        base = "is:issue is:open archived:false in:title,body"
        queries = []
        for job_term in self.job_terms[:4]:
            for niche_term in self.niche_terms[:5]:
                queries.append(f"{base} {job_term} {niche_term}")
        # Add a label-focused query without OR blocks
        queries.append(f"{base} label:help-wanted")
        return queries[:10]

    def poll(self):
        logger.info("Polling GitHub for new gigs...")
        for query in self._build_queries():
            try:
                # Search for issues in the last 24 hours
                since = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%dT%H:%M:%SZ')
                issues = self.gh.search_issues(query, sort="created", order="desc")
                
                # Limit to first 5 results per query for free tier safety
                for issue in issues[:5]:
                    title = issue.title or ""
                    body = issue.body or ""
                    if not self._is_job_issue(title, body):
                        continue

                    if filter_processor.is_duplicate(body or title):
                        continue
                        
                    entry = GigEntry(
                        source="GitHub",
                        content=f"{title}\n{body[:300]}",
                        link=issue.html_url,
                        timestamp=issue.created_at.isoformat(),
                        credibility_score=7 # GitHub issues are generally higher quality
                    )
                    
                    score = filter_processor.calculate_score(entry)
                    
                    # Notify all users who match
                    for user_id, prefs in config_manager.config.users.items():
                        if filter_processor.matches_user_prefs(entry, prefs):
                            dispatcher.dispatch_to_user(prefs, entry, score)
                            
            except Exception as e:
                logger.error(f"GitHub polling error for query '{query}': {e}")

github_connector = GitHubConnector()
