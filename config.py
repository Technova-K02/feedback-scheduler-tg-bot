"""Configuration management for the Telegram bot."""
import os
from dotenv import load_dotenv

load_dotenv()

# Bot Configuration
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN not found in environment variables")

# User IDs
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
MANAGER_IDS = [int(id.strip()) for id in os.getenv("MANAGER_IDS", "").split(",") if id.strip()]

# Manager Passwords (index corresponds to MANAGER_IDS)
MANAGER_PASSWORDS = os.getenv("MANAGER_PASSWORDS", "").split(",")

# Channel IDs
CHANNEL_IDS = [id.strip() for id in os.getenv("CHANNEL_IDS", "").split(",") if id.strip()]

# Database
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
DATABASE_NAME = os.getenv("DATABASE_NAME", "management")

# Timezone
TIMEZONE = "Asia/Kolkata"

# Server Names
SERVER_NAMES = ["Channel1", "Channel2", "Channel3"]
