import os
import time
from dotenv import load_dotenv
from apscheduler.schedulers.background import BackgroundScheduler
from utils.logger import logger

# Load environment variables before connector initialization
load_dotenv()

from connectors.github_connector import github_connector
from connectors.x_connector import x_connector
from connectors.telegram_connector import telegram_connector
from connectors.discord_connector import start_discord_thread
from connectors.reddit_connector import reddit_connector
from connectors.hn_connector import hn_connector

def main():
    logger.info("🚀 Starting Quan Bot (GigRadar)...")

    # 1. Start Discord Bot in a background thread
    logger.info("Initializing Discord Connector...")
    start_discord_thread()

    # 2. Setup Scheduler for polling sources (GitHub, X)
    scheduler = BackgroundScheduler()
    
    # Poll GitHub every 10 minutes
    scheduler.add_job(github_connector.poll, 'interval', minutes=10, id='poll_github')
    
    # Poll X every 10 minutes (respecting free tier limits)
    scheduler.add_job(x_connector.poll, 'interval', minutes=10, id='poll_x')

    # Poll Reddit every 10 minutes
    scheduler.add_job(reddit_connector.poll, 'interval', minutes=10, id='poll_reddit')

    # Poll Hacker News every 10 minutes
    scheduler.add_job(hn_connector.poll, 'interval', minutes=10, id='poll_hn')
    
    scheduler.start()
    logger.info("Scheduler started for periodic polling (GitHub, X).")

    # 3. Initial poll (optional)
    # github_connector.poll()
    # x_connector.poll()

    # 4. Start Telegram Bot (blocks main thread)
    try:
        logger.info("Starting Telegram Bot (Blocking Main Thread)...")
        telegram_connector.run()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        scheduler.shutdown()

if __name__ == "__main__":
    main()

