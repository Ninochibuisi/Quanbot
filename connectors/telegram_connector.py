import os
from typing import Dict, List
import telebot
from telebot import types
from core.tagger import NICHES
from core.config_manager import config_manager
from core.dispatcher import dispatcher
from utils.logger import logger

ROLE_OPTIONS = [
    ("developer", "💻 Developer"),
    ("designer", "🎨 Designer"),
    ("marketer", "📈 Marketer"),
    ("founder", "🧠 Founder"),
    ("other", "🛠 Other"),
]

SKILL_OPTIONS = ["Python", "Solidity", "React", "Rust", "AI", "Web3", "UI/UX", "Other"]
NICHE_OPTIONS = ["web3", "defi", "ai", "backend", "frontend", "fullstack", "devops", "security", "data"]
OPPORTUNITY_OPTIONS = [
    ("freelance", "🧑‍💻 Freelance gigs"),
    ("full_time", "💼 Full-time roles"),
    ("bounties", "🎯 Bounties"),
    ("grants", "💰 Grants"),
    ("startup", "🚀 Startup opportunities"),
]
ALERT_OPTIONS = [
    ("instant", "⚡ Instant alerts"),
    ("digest", "📬 Daily digest"),
    ("priority", "🎯 High-priority only"),
]
SOURCE_OPTIONS = ["github", "x", "discord", "reddit", "hn"]
DELIVERY_OPTIONS = ["telegram", "discord"]

class TelegramConnector:
    def __init__(self):
        token = os.getenv("TELEGRAM_BOT_TOKEN")
        if not token:
            logger.error("TELEGRAM_BOT_TOKEN not found in environment")
            self.bot = None
            return
            
        self.bot = telebot.TeleBot(token)
        self._setup_handlers()
        self.onboarding_state: Dict[str, Dict[str, List[str] | str]] = {}
        self.last_bot_message: Dict[str, int] = {}

    def _setup_handlers(self):
        def _safe_answer(call):
            try:
                self.bot.answer_callback_query(call.id)
            except Exception:
                return

        def _safe_delete(chat_id: str, message_id: int | None):
            if not message_id:
                return
            try:
                self.bot.delete_message(chat_id, message_id)
            except Exception:
                return

        def _send_clean(chat_id: str, text: str, reply_markup=None):
            _safe_delete(chat_id, self.last_bot_message.get(chat_id))
            sent = self.bot.send_message(chat_id, text, reply_markup=reply_markup)
            self.last_bot_message[chat_id] = sent.message_id
            return sent

        def _send_dashboard(chat_id: str):
            prefs = config_manager.get_user_prefs(chat_id)
            text = (
                "📊 Your Quan Dashboard\n\n"
                f"Role: {prefs.role}\n"
                f"Skills: {', '.join(prefs.skills)}\n"
                f"Niches: {', '.join(prefs.niches)}\n"
                f"Alerts: {prefs.alert_style}\n"
                f"Remote Only: {'On' if prefs.remote_only else 'Off'}"
            )
            keyboard = types.InlineKeyboardMarkup(row_width=2)
            keyboard.add(
                types.InlineKeyboardButton("⚙️ Edit Preferences", callback_data="menu:prefs"),
                types.InlineKeyboardButton("🧠 Update Skills", callback_data="menu:skills"),
                types.InlineKeyboardButton("📡 Change Sources", callback_data="menu:sources"),
                types.InlineKeyboardButton("🔔 Notification Settings", callback_data="menu:alerts"),
                types.InlineKeyboardButton("🌍 Toggle Remote", callback_data="menu:remote"),
                types.InlineKeyboardButton("📈 My Activity", callback_data="menu:activity"),
                types.InlineKeyboardButton("💬 Feedback", callback_data="menu:feedback"),
            )
            _send_clean(chat_id, text, reply_markup=keyboard)

        def _build_toggle_keyboard(options: List[str], selected: List[str], prefix: str, continue_data: str, include_back: bool = True):
            keyboard = types.InlineKeyboardMarkup(row_width=2)
            buttons = []
            for option in options:
                key = option.lower()
                label = f"✅ {option}" if key in selected else option
                buttons.append(types.InlineKeyboardButton(label, callback_data=f"{prefix}:{key}"))
            keyboard.add(*buttons)
            keyboard.add(types.InlineKeyboardButton("✅ Continue", callback_data=continue_data))
            if include_back:
                keyboard.add(types.InlineKeyboardButton("⬅️ Back to Dashboard", callback_data="menu:dashboard"))
            return keyboard

        def _send_role_step(chat_id: str):
            keyboard = types.InlineKeyboardMarkup(row_width=2)
            for key, label in ROLE_OPTIONS:
                keyboard.add(types.InlineKeyboardButton(label, callback_data=f"role:{key}"))
            _send_clean(chat_id, "What best describes you?", reply_markup=keyboard)

        def _send_skills_step(chat_id: str, selected: List[str]):
            keyboard = _build_toggle_keyboard(SKILL_OPTIONS, selected, "skill", "skill:continue")
            _send_clean(chat_id, "Select your skills:", reply_markup=keyboard)

        def _send_niches_step(chat_id: str, selected: List[str]):
            keyboard = _build_toggle_keyboard(NICHE_OPTIONS, selected, "niche", "niche:continue")
            _send_clean(chat_id, "Select your niches:", reply_markup=keyboard)

        def _send_opportunity_step(chat_id: str, selected: List[str]):
            keyboard = types.InlineKeyboardMarkup(row_width=1)
            for key, label in OPPORTUNITY_OPTIONS:
                is_selected = key in selected
                text = f"✅ {label}" if is_selected else label
                keyboard.add(types.InlineKeyboardButton(text, callback_data=f"opptype:{key}"))
            keyboard.add(types.InlineKeyboardButton("✅ Continue", callback_data="opptype:continue"))
            keyboard.add(types.InlineKeyboardButton("⬅️ Back to Dashboard", callback_data="menu:dashboard"))
            _send_clean(chat_id, "What are you looking for?", reply_markup=keyboard)

        def _send_alert_step(chat_id: str):
            keyboard = types.InlineKeyboardMarkup(row_width=1)
            for key, label in ALERT_OPTIONS:
                keyboard.add(types.InlineKeyboardButton(label, callback_data=f"alert:{key}"))
            keyboard.add(types.InlineKeyboardButton("⬅️ Back to Dashboard", callback_data="menu:dashboard"))
            _send_clean(chat_id, "How should Quan notify you?", reply_markup=keyboard)

        def _send_sources_step(chat_id: str, selected: List[str]):
            keyboard = _build_toggle_keyboard(SOURCE_OPTIONS, selected, "source", "source:continue")
            _send_clean(chat_id, "Choose your sources:", reply_markup=keyboard)

        def _send_delivery_step(chat_id: str, selected: List[str]):
            keyboard = _build_toggle_keyboard(DELIVERY_OPTIONS, selected, "delivery", "delivery:continue")
            _send_clean(chat_id, "Choose delivery channels:", reply_markup=keyboard)

        @self.bot.message_handler(commands=['start', 'help'])
        def send_welcome(message):
            chat_id = str(message.chat.id)
            user_prefs = config_manager.get_user_prefs(chat_id)
            user_prefs.telegram_id = chat_id
            config_manager.save_config()

            if user_prefs.onboarded:
                _send_dashboard(chat_id)
                return

            text = (
                "Welcome to Quan.\n"
                "Your personal opportunity intelligence system.\n"
                "Let’s personalize your feed in under 30 seconds."
            )
            keyboard = types.InlineKeyboardMarkup()
            keyboard.add(types.InlineKeyboardButton("🚀 Get Started", callback_data="start:onboard"))
            _send_clean(chat_id, text, reply_markup=keyboard)

        @self.bot.callback_query_handler(func=lambda call: call.data == "start:onboard")
        def start_onboarding(call):
            chat_id = str(call.message.chat.id)
            _safe_delete(chat_id, call.message.message_id)
            self.onboarding_state[chat_id] = {
                "step": "role",
                "skills": [],
                "niches": [],
                "opportunity_types": [],
                "sources": [],
                "delivery": [],
            }
            _safe_answer(call)
            _send_role_step(chat_id)

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith("role:"))
        def handle_role(call):
            chat_id = str(call.message.chat.id)
            role = call.data.split(":", 1)[1]
            config_manager.update_user_prefs(chat_id, role=role)
            self.onboarding_state[chat_id]["step"] = "skills"
            _safe_answer(call)
            _send_skills_step(chat_id, [])

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith("skill:"))
        def handle_skills(call):
            chat_id = str(call.message.chat.id)
            state = self.onboarding_state.get(chat_id, {})
            selected = state.get("skills", [])
            action = call.data.split(":", 1)[1]
            if action == "continue":
                config_manager.update_user_prefs(chat_id, skills=selected)
                state["step"] = "niches"
                _safe_answer(call)
                _send_niches_step(chat_id, [])
                return

            if action in [s.lower() for s in SKILL_OPTIONS]:
                if action in selected:
                    selected.remove(action)
                else:
                    selected.append(action)
                state["skills"] = selected
                keyboard = _build_toggle_keyboard(SKILL_OPTIONS, selected, "skill", "skill:continue")
                self.bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=keyboard)
            _safe_answer(call)

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith("niche:"))
        def handle_niches(call):
            chat_id = str(call.message.chat.id)
            state = self.onboarding_state.get(chat_id, {})
            selected = state.get("niches", [])
            action = call.data.split(":", 1)[1]
            if action == "continue":
                config_manager.update_user_prefs(chat_id, niches=selected)
                state["step"] = "opportunities"
                _safe_answer(call)
                _send_opportunity_step(chat_id, [])
                return

            if action in [n.lower() for n in NICHE_OPTIONS]:
                if action in selected:
                    selected.remove(action)
                else:
                    selected.append(action)
                state["niches"] = selected
                keyboard = _build_toggle_keyboard(NICHE_OPTIONS, selected, "niche", "niche:continue")
                self.bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=keyboard)
            _safe_answer(call)

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith("opptype:"))
        def handle_opportunities(call):
            chat_id = str(call.message.chat.id)
            state = self.onboarding_state.get(chat_id, {})
            selected = state.get("opportunity_types", [])
            action = call.data.split(":", 1)[1]
            if action == "continue":
                config_manager.update_user_prefs(chat_id, opportunity_types=selected)
                state["step"] = "alerts"
                _safe_answer(call)
                _send_alert_step(chat_id)
                return

            if action in [opt[0] for opt in OPPORTUNITY_OPTIONS]:
                if action in selected:
                    selected.remove(action)
                else:
                    selected.append(action)
                state["opportunity_types"] = selected
                keyboard = types.InlineKeyboardMarkup(row_width=1)
                for key, label in OPPORTUNITY_OPTIONS:
                    text = f"✅ {label}" if key in selected else label
                    keyboard.add(types.InlineKeyboardButton(text, callback_data=f"opptype:{key}"))
                keyboard.add(types.InlineKeyboardButton("✅ Continue", callback_data="opptype:continue"))
                self.bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=keyboard)
            _safe_answer(call)

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith("source:"))
        def handle_sources(call):
            chat_id = str(call.message.chat.id)
            state = self.onboarding_state.get(chat_id, {})
            selected = state.get("sources", [])
            action = call.data.split(":", 1)[1]
            if action == "continue":
                config_manager.update_user_prefs(chat_id, enabled_sources=selected)
                state["step"] = "delivery"
                _safe_answer(call)
                _send_delivery_step(chat_id, [])
                return

            if action in [s.lower() for s in SOURCE_OPTIONS]:
                if action in selected:
                    selected.remove(action)
                else:
                    selected.append(action)
                state["sources"] = selected
                keyboard = _build_toggle_keyboard(SOURCE_OPTIONS, selected, "source", "source:continue")
                self.bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=keyboard)
            _safe_answer(call)

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith("delivery:"))
        def handle_delivery(call):
            chat_id = str(call.message.chat.id)
            state = self.onboarding_state.get(chat_id, {})
            selected = state.get("delivery", [])
            action = call.data.split(":", 1)[1]
            if action == "continue":
                config_manager.update_user_prefs(chat_id, delivery_channels=selected, onboarded=True)
                self.onboarding_state.pop(chat_id, None)
                _safe_answer(call)
                _send_clean(chat_id, "You’re all set. Quan is now scanning opportunities for you. Your first relevant alert will arrive shortly.")
                _send_dashboard(chat_id)
                return

            if action in [d.lower() for d in DELIVERY_OPTIONS]:
                if action in selected:
                    selected.remove(action)
                else:
                    selected.append(action)
                state["delivery"] = selected
                keyboard = _build_toggle_keyboard(DELIVERY_OPTIONS, selected, "delivery", "delivery:continue")
                self.bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=keyboard)
            _safe_answer(call)

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith("alert:"))
        def handle_alert_style(call):
            chat_id = str(call.message.chat.id)
            style = call.data.split(":", 1)[1]
            if style in {"instant", "digest", "priority"}:
                config_manager.update_user_prefs(chat_id, alert_style=style)
                state = self.onboarding_state.get(chat_id)
                if state and state.get("step") == "alerts":
                    state["step"] = "sources"
                    _safe_answer(call)
                    _send_sources_step(chat_id, [])
                    return
                _safe_answer(call)
                _send_clean(chat_id, "Your feed just got smarter.")
                _send_dashboard(chat_id)
                return
            _safe_answer(call)

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith("menu:"))
        def handle_menu(call):
            chat_id = str(call.message.chat.id)
            action = call.data.split(":", 1)[1]
            _safe_answer(call)
            if action == "prefs":
                prefs = config_manager.get_user_prefs(chat_id)
                text = (
                    "Your Current Profile\n\n"
                    f"Skills: {', '.join(prefs.skills)}\n"
                    f"Niches: {', '.join(prefs.niches)}\n"
                    f"Opportunities: {', '.join(prefs.opportunity_types)}\n"
                    f"Delivery: {prefs.alert_style}\n"
                    f"Remote Only: {'On' if prefs.remote_only else 'Off'}"
                )
                _send_clean(chat_id, text)
                return
            if action == "dashboard":
                _send_dashboard(chat_id)
                return
            if action == "skills":
                _send_skills_step(chat_id, config_manager.get_user_prefs(chat_id).skills)
                return
            if action == "sources":
                _send_sources_step(chat_id, config_manager.get_user_prefs(chat_id).enabled_sources)
                return
            if action == "alerts":
                _send_alert_step(chat_id)
                return
            if action == "remote":
                prefs = config_manager.get_user_prefs(chat_id)
                config_manager.update_user_prefs(chat_id, remote_only=not prefs.remote_only)
                _send_clean(chat_id, "Remote preference updated.")
                return
            if action == "activity":
                _send_clean(chat_id, "No saved alerts yet. Tap ⭐ Save on an alert to track it here.")
                return
            if action == "feedback":
                _send_clean(chat_id, "Share feedback with /feedback <message>.")
                return

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith("save:"))
        def handle_save(call):
            _safe_answer(call)
            self.bot.send_message(call.message.chat.id, "Saved. We’ll surface more like this.")

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith("nr:"))
        def handle_not_relevant(call):
            _safe_answer(call)
            keyboard = types.InlineKeyboardMarkup(row_width=2)
            keyboard.add(
                types.InlineKeyboardButton("Wrong skills", callback_data="fb:skills"),
                types.InlineKeyboardButton("Wrong niche", callback_data="fb:niche"),
                types.InlineKeyboardButton("Not remote", callback_data="fb:remote"),
                types.InlineKeyboardButton("Low quality", callback_data="fb:quality"),
                types.InlineKeyboardButton("Other", callback_data="fb:other"),
            )
            _send_clean(call.message.chat.id, "Got it. What was off?", reply_markup=keyboard)

        @self.bot.callback_query_handler(func=lambda call: call.data.startswith("fb:"))
        def handle_feedback_choice(call):
            _safe_answer(call)
            choice = call.data.split(":", 1)[1]
            logger.info(f"Structured feedback: {call.message.chat.id} -> {choice}")
            _send_clean(call.message.chat.id, "Thanks. Your feed just got smarter.")

        @self.bot.message_handler(func=lambda message: self.onboarding_state.get(str(message.chat.id)) == "skills")
        def onboarding_skills(message):
            chat_id = str(message.chat.id)
            skills = [s.strip().lower() for s in message.text.split(',') if s.strip()]
            if not skills:
                self.bot.reply_to(message, "Please send at least one skill. Example: python, solidity")
                return
            config_manager.update_user_prefs(chat_id, skills=skills)
            self.onboarding_state[chat_id] = "niches"
            self.bot.reply_to(message, "Great. Now pick niches: web3, defi, ai, backend, frontend, fullstack, devops, security, data")

        @self.bot.message_handler(func=lambda message: self.onboarding_state.get(str(message.chat.id)) == "niches")
        def onboarding_niches(message):
            chat_id = str(message.chat.id)
            niches = [s.strip().lower() for s in message.text.split(',') if s.strip()]
            if not niches:
                self.bot.reply_to(message, "Please pick at least one niche. Example: web3, ai")
                return
            config_manager.update_user_prefs(chat_id, niches=niches)
            self.onboarding_state[chat_id] = "sources"
            self.bot.reply_to(message, "Which sources? github, x, discord, reddit, hn")

        @self.bot.message_handler(func=lambda message: self.onboarding_state.get(str(message.chat.id)) == "sources")
        def onboarding_sources(message):
            chat_id = str(message.chat.id)
            sources = [s.strip().lower() for s in message.text.split(',') if s.strip()]
            if not sources:
                self.bot.reply_to(message, "Please pick sources. Example: github, reddit")
                return
            config_manager.update_user_prefs(chat_id, enabled_sources=sources)
            self.onboarding_state[chat_id] = "delivery"
            self.bot.reply_to(message, "Delivery channels? telegram, discord")

        @self.bot.message_handler(func=lambda message: self.onboarding_state.get(str(message.chat.id)) == "delivery")
        def onboarding_delivery(message):
            chat_id = str(message.chat.id)
            channels = [s.strip().lower() for s in message.text.split(',') if s.strip()]
            if not channels:
                self.bot.reply_to(message, "Please choose delivery channels. Example: telegram")
                return
            config_manager.update_user_prefs(chat_id, delivery_channels=channels)
            self.onboarding_state.pop(chat_id, None)
            self.bot.reply_to(message, "All set. Use /prefs to review your settings.")

        @self.bot.message_handler(commands=['set_skills'])
        def set_skills(message):
            chat_id = str(message.chat.id)
            try:
                skills_str = message.text.split(' ', 1)[1]
                skills = [s.strip().lower() for s in skills_str.split(',')]
                config_manager.update_user_prefs(chat_id, skills=skills)
                self.bot.reply_to(message, "Added. You’ll now receive more relevant matches.")
            except IndexError:
                self.bot.reply_to(message, "That doesn’t look right. Try selecting from the options or add skills separated by commas.")

        @self.bot.message_handler(commands=['set_sources'])
        def set_sources(message):
            chat_id = str(message.chat.id)
            try:
                sources_str = message.text.split(' ', 1)[1]
                sources = [s.strip().lower() for s in sources_str.split(',') if s.strip()]
                config_manager.update_user_prefs(chat_id, enabled_sources=sources)
                self.bot.reply_to(message, "Sources updated. We’ll scan only what you selected.")
            except IndexError:
                self.bot.reply_to(message, "That doesn’t look right. Try: /set_sources github, reddit")

        @self.bot.message_handler(commands=['set_niches'])
        def set_niches(message):
            chat_id = str(message.chat.id)
            try:
                niches_str = message.text.split(' ', 1)[1]
                niches = [s.strip().lower() for s in niches_str.split(',') if s.strip()]
                config_manager.update_user_prefs(chat_id, niches=niches)
                self.bot.reply_to(message, "Your feed just got smarter.")
            except IndexError:
                self.bot.reply_to(message, "That doesn’t look right. Try: /set_niches web3, ai")

        @self.bot.message_handler(commands=['set_keywords'])
        def set_keywords(message):
            chat_id = str(message.chat.id)
            try:
                keywords_str = message.text.split(' ', 1)[1]
                keywords = [s.strip().lower() for s in keywords_str.split(',') if s.strip()]
                config_manager.update_user_prefs(chat_id, keywords=keywords)
                self.bot.reply_to(message, "Added. You’ll now receive more relevant matches.")
            except IndexError:
                self.bot.reply_to(message, "That doesn’t look right. Try: /set_keywords audit, rust")

        @self.bot.message_handler(commands=['set_delivery'])
        def set_delivery(message):
            chat_id = str(message.chat.id)
            try:
                channels_str = message.text.split(' ', 1)[1]
                channels = [s.strip().lower() for s in channels_str.split(',') if s.strip()]
                config_manager.update_user_prefs(chat_id, delivery_channels=channels)
                self.bot.reply_to(message, "Delivery updated. You’re in control.")
            except IndexError:
                self.bot.reply_to(message, "That doesn’t look right. Try: /set_delivery telegram")

        @self.bot.message_handler(commands=['prefs'])
        def view_prefs(message):
            chat_id = str(message.chat.id)
            prefs = config_manager.get_user_prefs(chat_id)
            prefs_text = (
                "Your Current Profile\n\n"
                f"Skills: {', '.join(prefs.skills)}\n"
                f"Niches: {', '.join(prefs.niches)}\n"
                f"Opportunities: {', '.join(prefs.opportunity_types)}\n"
                f"Delivery: {prefs.alert_style}\n"
                f"Remote Only: {'On' if prefs.remote_only else 'Off'}\n"
                f"Sources: {', '.join(prefs.enabled_sources)}"
            )
            self.bot.reply_to(message, prefs_text)

        @self.bot.message_handler(commands=['remote'])
        def set_remote(message):
            chat_id = str(message.chat.id)
            try:
                flag = message.text.split(' ', 1)[1].strip().lower()
                if flag not in {"on", "off"}:
                    raise ValueError("invalid")
                config_manager.update_user_prefs(chat_id, remote_only=(flag == "on"))
                self.bot.reply_to(message, "Remote preference updated.")
            except Exception:
                self.bot.reply_to(message, "That doesn’t look right. Try: /remote on")

        @self.bot.message_handler(commands=['status'])
        def status(message):
            self.bot.reply_to(message, "✅ GigRadar is running.")

        @self.bot.message_handler(commands=['feedback'])
        def feedback(message):
            chat_id = str(message.chat.id)
            try:
                text = message.text.split(' ', 1)[1]
            except IndexError:
                self.bot.reply_to(message, "❌ Example: /feedback too many alerts, but great sources")
                return
            logger.info(f"User feedback from {chat_id}: {text}")
            self.bot.reply_to(message, "Thanks. Your feed just got smarter.")

        @self.bot.message_handler(commands=['niches'])
        def list_niches(message):
            options = ", ".join(sorted(NICHES.keys()))
            self.bot.reply_to(message, f"Available niches: {options}")

        @self.bot.message_handler(commands=['announce'])
        def announce(message):
            admin_id = os.getenv("TELEGRAM_ADMIN_ID")
            if not admin_id or str(message.chat.id) != str(admin_id):
                self.bot.reply_to(message, "You are not authorized to announce.")
                return
            try:
                text = message.text.split(' ', 1)[1]
            except IndexError:
                self.bot.reply_to(message, "Example: /announce New features live!")
                return
            dispatcher.broadcast_announcement(text)
            self.bot.reply_to(message, "Announcement sent.")

    def run(self):
        if self.bot:
            logger.info("Starting Telegram Bot long polling...")
            self.bot.infinity_polling()

telegram_connector = TelegramConnector()
