import hashlib
from collections import deque
from typing import Deque
from pydantic import BaseModel, Field
from utils.logger import logger
from core.tagger import classify_niches

class GigEntry(BaseModel):
    source: str
    content: str
    link: str
    timestamp: str
    credibility_score: int = 5
    metadata: dict = Field(default_factory=dict)

class FilterProcessor:
    def __init__(self, cache_size: int = 1000):
        self.seen_hashes = set()
        self.seen_queue: Deque[str] = deque()
        self.cache_size = cache_size

    def _get_hash(self, content: str) -> str:
        return hashlib.md5(content.strip().lower().encode()).hexdigest()

    def is_duplicate(self, content: str) -> bool:
        h = self._get_hash(content)
        if h in self.seen_hashes:
            return True

        # Maintain cache size with simple FIFO eviction
        if len(self.seen_hashes) >= self.cache_size:
            oldest = self.seen_queue.popleft()
            self.seen_hashes.discard(oldest)

        self.seen_hashes.add(h)
        self.seen_queue.append(h)
        return False

    def calculate_score(self, entry: GigEntry) -> int:
        score = entry.credibility_score
        content_lower = entry.content.lower()
        
        # Keywords that boost score
        high_value = ["hiring", "looking for", "bounty", "grant", "stipend", "remote"]
        for word in high_value:
            if word in content_lower:
                score += 1
                
        # Keywords that lower score (scam indicators)
        scam_indicators = ["dm for more", "whatsapp", "easy money", "investment", "guaranteed"]
        for word in scam_indicators:
            if word in content_lower:
                score -= 3
        
        return max(0, min(10, score))

    def enrich_entry(self, entry: GigEntry) -> GigEntry:
        tags = classify_niches(entry.content)
        if tags:
            entry.metadata["tags"] = tags
        return entry

    def _source_enabled(self, entry: GigEntry, user_prefs) -> bool:
        if not user_prefs.enabled_sources:
            return True

        source = entry.source.strip().lower()
        source_map = {
            "x (twitter)": "x",
            "x": "x",
            "twitter": "x",
            "github": "github",
            "discord": "discord",
            "telegram": "telegram",
            "reddit": "reddit",
            "hacker news": "hn",
            "hn": "hn",
        }
        normalized = source_map.get(source, source)
        return normalized in [s.strip().lower() for s in user_prefs.enabled_sources]

    def matches_user_prefs(self, entry: GigEntry, user_prefs) -> bool:
        content_lower = entry.content.lower()

        self.enrich_entry(entry)
        tags = [t.lower() for t in entry.metadata.get("tags", [])]

        if not self._source_enabled(entry, user_prefs):
            return False
        
        # Remote check
        if user_prefs.remote_only:
            remote_keywords = ["remote", "work from home", "distributed", "anywhere"]
            onsite_keywords = ["on-site", "onsite", "relocate", "in office", "in-office"]
            if any(word in content_lower for word in onsite_keywords):
                return False

            if not any(word in content_lower for word in remote_keywords):
                # Allow if remote isn't explicit but no onsite signal is found
                logger.debug("Remote-only preference: no explicit remote keyword found.")

        # Skill matching
        skill_match = True
        if user_prefs.skills:
            skill_match = False
            for skill in user_prefs.skills:
                if skill.lower() in content_lower:
                    skill_match = True
                    break

            if not skill_match:
                return False

        keyword_match = True
        if user_prefs.keywords:
            keyword_match = False
            for keyword in user_prefs.keywords:
                if keyword.lower() in content_lower:
                    keyword_match = True
                    break

        if not keyword_match:
            return False

        if user_prefs.niches:
            if not any(niche.lower() in tags for niche in user_prefs.niches):
                return False
            
        # Credibility check
        if self.calculate_score(entry) < user_prefs.min_credibility:
            return False
            
        return True

filter_processor = FilterProcessor()
