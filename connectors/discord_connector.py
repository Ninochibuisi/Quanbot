import os
import discord
import asyncio
import threading
from core.tagger import NICHES
from core.filter import GigEntry, filter_processor
from core.config_manager import config_manager
from core.dispatcher import dispatcher
from utils.logger import logger

class DiscordConnector(discord.Client):
    def __init__(self, *args, **kwargs):
        # Set intents
        intents = discord.Intents.default()
        intents.messages = True
        intents.message_content = True
        super().__init__(intents=intents, *args, **kwargs)
        self.token = os.getenv("DISCORD_BOT_TOKEN")

    async def on_ready(self):
        logger.info(f"Logged in as Discord Bot: {self.user.name} (ID: {self.user.id})")

    async def on_message(self, message):
        # Ignore self
        if message.author == self.user:
            return

        content = message.content or ""
        if content.startswith("!"):
            await self._handle_command(message, content)
            return
            
        # We can monitor all accessible channels or specific keywords
        if not content.strip():
            return
            
        if filter_processor.is_duplicate(content):
            return
            
        entry = GigEntry(
            source="Discord",
            content=content,
            link=message.jump_url,
            timestamp=message.created_at.isoformat(),
            credibility_score=6
        )
        
        score = filter_processor.calculate_score(entry)
        
        # Check if it matches any user preferences
        for user_id, prefs in config_manager.config.users.items():
            if filter_processor.matches_user_prefs(entry, prefs):
                dispatcher.dispatch_to_user(prefs, entry, score)

    async def _handle_command(self, message, content: str):
        command, *rest = content[1:].split(" ", 1)
        arg_text = rest[0] if rest else ""
        user_id = str(message.author.id)

        if command in {"start", "help"}:
            prefs = config_manager.get_user_prefs(user_id)
            prefs.discord_id = user_id
            config_manager.save_config()
            help_text = (
                "Welcome to Quan Bot (GigRadar)!\n"
                "Commands:\n"
                "!set_skills python, solidity\n"
                "!set_niches web3, ai, backend\n"
                "!set_keywords audit, rust\n"
                "!set_sources github, x, discord, reddit, hn\n"
                "!set_delivery telegram, discord\n"
                "!remote on|off\n"
                "!prefs\n"
                "!status"
            )
            await message.channel.send(help_text)
            return

        if command == "set_skills":
            if not arg_text:
                await message.channel.send("Usage: !set_skills python, web3")
                return
            skills = [s.strip().lower() for s in arg_text.split(",") if s.strip()]
            config_manager.update_user_prefs(user_id, skills=skills)
            await message.channel.send(f"Skills updated: {', '.join(skills)}")
            return

        if command == "set_sources":
            if not arg_text:
                await message.channel.send("Usage: !set_sources github, x, discord")
                return
            sources = [s.strip().lower() for s in arg_text.split(",") if s.strip()]
            config_manager.update_user_prefs(user_id, enabled_sources=sources)
            await message.channel.send(f"Sources updated: {', '.join(sources)}")
            return

        if command == "set_niches":
            if not arg_text:
                await message.channel.send("Usage: !set_niches web3, ai, backend")
                return
            niches = [s.strip().lower() for s in arg_text.split(",") if s.strip()]
            config_manager.update_user_prefs(user_id, niches=niches)
            await message.channel.send(f"Niches updated: {', '.join(niches)}")
            return

        if command == "set_keywords":
            if not arg_text:
                await message.channel.send("Usage: !set_keywords audit, rust")
                return
            keywords = [s.strip().lower() for s in arg_text.split(",") if s.strip()]
            config_manager.update_user_prefs(user_id, keywords=keywords)
            await message.channel.send(f"Keywords updated: {', '.join(keywords)}")
            return

        if command == "set_delivery":
            if not arg_text:
                await message.channel.send("Usage: !set_delivery telegram, discord")
                return
            channels = [s.strip().lower() for s in arg_text.split(",") if s.strip()]
            config_manager.update_user_prefs(user_id, delivery_channels=channels)
            await message.channel.send(f"Delivery channels updated: {', '.join(channels)}")
            return

        if command == "remote":
            flag = arg_text.strip().lower()
            if flag not in {"on", "off"}:
                await message.channel.send("Usage: !remote on|off")
                return
            config_manager.update_user_prefs(user_id, remote_only=(flag == "on"))
            await message.channel.send(f"Remote only set to: {flag}")
            return

        if command == "prefs":
            prefs = config_manager.get_user_prefs(user_id)
            prefs_text = (
                f"Skills: {', '.join(prefs.skills)}\n"
                f"Remote Only: {'Yes' if prefs.remote_only else 'No'}\n"
                f"Min Credibility: {prefs.min_credibility}/10\n"
                f"Sources: {', '.join(prefs.enabled_sources)}\n"
                f"Delivery: {', '.join(prefs.delivery_channels)}\n"
                f"Niches: {', '.join(prefs.niches)}\n"
                f"Keywords: {', '.join(prefs.keywords)}"
            )
            await message.channel.send(prefs_text)
            return

        if command == "status":
            await message.channel.send("GigRadar is running.")
            return

        if command == "niches":
            options = ", ".join(sorted(NICHES.keys()))
            await message.channel.send(f"Available niches: {options}")
            return

        await message.channel.send("Unknown command. Use !help for options.")

    def run_bot(self):
        if self.token:
            try:
                self.run(self.token)
            except Exception as e:
                logger.error(f"Discord Bot error: {e}")
        else:
            logger.warning("DISCORD_BOT_TOKEN not found, skipping Discord.")

discord_connector = DiscordConnector()

def start_discord_thread():
    thread = threading.Thread(target=discord_connector.run_bot, daemon=True)
    thread.start()
    return thread
