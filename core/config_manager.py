import json
import os
from pydantic import BaseModel, Field
from typing import List, Dict, Optional
from utils.logger import logger

class UserPreferences(BaseModel):
    skills: List[str] = Field(default_factory=lambda: ["python", "solidity", "web3"])
    remote_only: bool = True
    enabled_sources: List[str] = Field(default_factory=lambda: ["github", "x", "discord", "reddit", "hn"])
    delivery_channels: List[str] = Field(default_factory=lambda: ["telegram"])
    role: str = "developer"
    opportunity_types: List[str] = Field(default_factory=lambda: ["freelance", "full_time", "bounties", "grants", "startup"])
    alert_style: str = "instant"
    niches: List[str] = Field(default_factory=lambda: [
        "web3",
        "defi",
        "ai",
        "backend",
        "frontend",
        "fullstack",
        "devops",
        "security",
        "data",
    ])
    keywords: List[str] = Field(default_factory=list)
    min_credibility: int = 5
    telegram_id: Optional[str] = None
    discord_id: Optional[str] = None
    announce_opt_in: bool = True
    onboarded: bool = False

class Config(BaseModel):
    users: Dict[str, UserPreferences] = Field(default_factory=dict)

class ConfigManager:
    def __init__(self, config_file: str = "config.json"):
        self.config_file = config_file
        self.config = self.load_config()

    def load_config(self) -> Config:
        if not os.path.exists(self.config_file) or os.path.getsize(self.config_file) == 0:
            return Config()
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return Config(**data)
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            return Config()

    def save_config(self):
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.config.dict(), f, indent=4)
        except Exception as e:
            logger.error(f"Error saving config: {e}")

    def get_user_prefs(self, user_id: str) -> UserPreferences:
        if user_id not in self.config.users:
            self.config.users[user_id] = UserPreferences()
            self.save_config()
        return self.config.users[user_id]

    def update_user_prefs(self, user_id: str, **kwargs):
        prefs = self.get_user_prefs(user_id)
        list_keys = {"skills", "enabled_sources", "delivery_channels", "niches", "keywords", "opportunity_types"}
        for key, value in kwargs.items():
            if hasattr(prefs, key):
                if key in list_keys:
                    normalized = [str(item).strip().lower() for item in value if str(item).strip()]
                    setattr(prefs, key, normalized)
                else:
                    setattr(prefs, key, value)
        self.save_config()

config_manager = ConfigManager()
