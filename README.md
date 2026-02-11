# Quan Bot (GigRadar)

Autonomous Gig Alert System for Web3/Dev opportunities.

## Setup Instructions

1. **Install Python**: Ensure you have Python 3.8+ installed.
2. **Clone/Download**: Keep the files in a dedicated folder.
3. **Environment Variables**: Open the `.env` file and fill in your API tokens:
   - `TELEGRAM_BOT_TOKEN`: Get from @BotFather.
   - `DISCORD_BOT_TOKEN`: Get from Discord Developer Portal.
   - `GITHUB_TOKEN`: Get a Personal Access Token from GitHub settings.
   - `X_BEARER_TOKEN`: Get from X Developer Portal (Project settings).
   - `TELEGRAM_ADMIN_ID`: Your Telegram ID (to receive initial alerts).
4. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
5. **Run the Bot**:
   ```bash
   python main.py
   ```

## Features

- **Multi-Source**: Monitors GitHub, X (Twitter), Discord, Reddit, and Hacker News.
- **Smart Filtering**: Uses keywords (Skills) and credibility scoring to filter out scams and noise.
- **Deduplication**: Never see the same gig twice.
- **User Preference**: Configure skills and remote focus via Telegram bot commands.

## Bot Commands (Telegram)
- `/start`: Start onboarding (button-based).
- `/help`: Show help and dashboard.
- `/status`: Check if the bot is running.
- `/feedback <text>`: Send feedback.
- `/announce <text>`: Admin-only broadcast announcement.

## Bot Commands (Discord)
- `!start`: Initialize your preferences.
- `!prefs`: View your current settings.
- `!status`: Check if the bot is running.

## Reddit Setup (Free)
1. Create a Reddit app at https://www.reddit.com/prefs/apps
2. Set the app type to "script"
3. Put `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`, and `REDDIT_USER_AGENT` in .env

## Local Windows Hosting
To run this 24/7 on your Windows machine:
- Use **Task Scheduler** to run `main.py` on startup.
- Ensure your PC stays awake or use a "Keep Awake" utility.
# Quanbot
