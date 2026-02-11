import os
import hashlib
from collections import deque
import requests
import telebot
from telebot import types
from core.filter import GigEntry
from core.config_manager import config_manager
from utils.logger import logger

class AlertDispatcher:
    def __init__(self):
        self.tg_token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.tg_bot = telebot.TeleBot(self.tg_token) if self.tg_token else None
        self.alert_cache = {}
        self.alert_queue = deque()
        self.alert_cache_size = 500

        self.discord_token = os.getenv("DISCORD_BOT_TOKEN")
        
        # In a real scenario, we might want to store user IDs to send DMs
        # For now, we'll focus on the admin/test ID from .env
        self.admin_tg_id = os.getenv("TELEGRAM_ADMIN_ID")
        self.admin_discord_webhook = os.getenv("DISCORD_WEBHOOK_URL") # Alternative to bot DM

    def _cache_entry(self, entry: GigEntry) -> str:
        seed = f"{entry.link}:{entry.timestamp}".encode("utf-8")
        entry_id = hashlib.sha1(seed).hexdigest()[:12]
        if entry_id not in self.alert_cache:
            self.alert_cache[entry_id] = entry
            self.alert_queue.append(entry_id)
            if len(self.alert_queue) > self.alert_cache_size:
                oldest = self.alert_queue.popleft()
                self.alert_cache.pop(oldest, None)
        return entry_id

    def format_message(self, entry: GigEntry, score: int) -> str:
        content = entry.content.strip()
        if len(content) > 180:
            content = f"{content[:180]}..."
        tags = entry.metadata.get("tags", [])
        tag_line = f"Tags: {', '.join(tags)}" if tags else ""
        content_lower = entry.content.lower()
        remote_line = "Remote: Yes" if "remote" in content_lower else ""
        return (
            "New Opportunity\n\n"
            f"{content}\n\n"
            f"{remote_line}\n"
            f"{tag_line}\n"
            f"Source: {entry.source}\n"
            f"Posted: {entry.timestamp}"
        ).strip()

    def _build_alert_keyboard(self, entry: GigEntry, entry_id: str):
        keyboard = types.InlineKeyboardMarkup(row_width=3)
        keyboard.add(
            types.InlineKeyboardButton("🔗 View Source", url=entry.link),
            types.InlineKeyboardButton("⭐ Save", callback_data=f"save:{entry_id}"),
            types.InlineKeyboardButton("❌ Not Relevant", callback_data=f"nr:{entry_id}"),
        )
        return keyboard

    def send_to_telegram(self, chat_id: str, entry: GigEntry, score: int):
        if not self.tg_bot:
            logger.error("Telegram Bot not initialized")
            return

        entry_id = self._cache_entry(entry)
        message = self.format_message(entry, score)
        keyboard = self._build_alert_keyboard(entry, entry_id)
        try:
            self.tg_bot.send_message(chat_id, message, reply_markup=keyboard)
            logger.info(f"Alert sent to Telegram user {chat_id}")
        except Exception as e:
            logger.error(f"Failed to send Telegram message: {e}")

    def send_to_discord_webhook(self, webhook_url: str, entry: GigEntry, score: int):
        # Using webhooks is often easier for simple alerts
        if not webhook_url:
            return
            
        message = self.format_message(entry, score)
        # Discord markdown for links is [text](url)
        try:
            payload = {"content": message}
            requests.post(webhook_url, json=payload, timeout=10)
            logger.info("Alert sent to Discord via Webhook")
        except Exception as e:
            logger.error(f"Failed to send Discord message: {e}")

    def send_to_discord_dm(self, discord_user_id: str, entry: GigEntry, score: int):
        if not self.discord_token or not discord_user_id:
            return

        headers = {"Authorization": f"Bot {self.discord_token}"}
        try:
            channel_resp = requests.post(
                "https://discord.com/api/v10/users/@me/channels",
                headers=headers,
                json={"recipient_id": discord_user_id},
                timeout=10,
            )
            if channel_resp.status_code >= 400:
                logger.error(f"Discord DM channel error: {channel_resp.status_code} {channel_resp.text}")
                return

            channel_id = channel_resp.json().get("id")
            if not channel_id:
                logger.error("Discord DM channel missing id")
                return

            message = self.format_message(entry, score)
            message_resp = requests.post(
                f"https://discord.com/api/v10/channels/{channel_id}/messages",
                headers=headers,
                json={"content": message},
                timeout=10,
            )
            if message_resp.status_code >= 400:
                logger.error(f"Discord DM send error: {message_resp.status_code} {message_resp.text}")
                return

            logger.info(f"Alert sent to Discord DM {discord_user_id}")
        except Exception as e:
            logger.error(f"Failed to send Discord DM: {e}")

    def dispatch_to_user(self, prefs, entry: GigEntry, score: int):
        channels = [c.strip().lower() for c in prefs.delivery_channels]
        if "telegram" in channels and prefs.telegram_id:
            self.send_to_telegram(prefs.telegram_id, entry, score)
        if "discord" in channels and prefs.discord_id:
            self.send_to_discord_dm(prefs.discord_id, entry, score)

    def broadcast_announcement(self, text: str):
        if not text:
            return

        message = f"Quan Update\n{text}"

        for user_id, prefs in config_manager.config.users.items():
            if not prefs.announce_opt_in:
                continue
            if self.tg_bot and prefs.telegram_id and "telegram" in prefs.delivery_channels:
                try:
                    self.tg_bot.send_message(prefs.telegram_id, message)
                except Exception as e:
                    logger.error(f"Telegram announce failed for {user_id}: {e}")

        if self.admin_discord_webhook:
            try:
                requests.post(
                    self.admin_discord_webhook,
                    json={"content": f"Quan Update\n{text}"},
                    timeout=10,
                )
            except Exception as e:
                logger.error(f"Discord announce failed: {e}")

dispatcher = AlertDispatcher()
