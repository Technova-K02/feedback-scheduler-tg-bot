# Quick Start Guide

## 1. Install Dependencies

```bash
pip install -r requirements.txt
```

## 2. Get Your Telegram IDs

1. **Your User ID (Admin)**: Message [@userinfobot](https://t.me/userinfobot) on Telegram
2. **Manager User IDs**: Get from [@userinfobot](https://t.me/userinfobot) for each manager
3. **Channel IDs**: 
   - Public channels: Use `@channelname` format
   - Private channels: Use `-1001234567890` format (get from [@getidsbot](https://t.me/getidsbot))

## 3. Get Bot Token

1. Message [@BotFather](https://t.me/botfather) on Telegram
2. Send `/newbot` and follow instructions
3. Copy the bot token

## 4. Setup MongoDB

**Option A: Local MongoDB**
```bash
# Install MongoDB (Ubuntu/Debian)
sudo apt-get install mongodb

# Start MongoDB
sudo systemctl start mongodb
```

**Option B: MongoDB Atlas (Cloud)**
1. Sign up at [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)
2. Create a free cluster
3. Get your connection string
4. Whitelist your IP address

## 5. Configure Environment

Create a `.env` file:

```env
BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
ADMIN_ID=123456789
MANAGER_IDS=111111111,222222222
MANAGER_PASSWORDS=password1,password2
CHANNEL_IDS=@channel1,@channel2,@channel3

# MongoDB Configuration
# For local MongoDB:
MONGODB_URI=mongodb://localhost:27017/
# For MongoDB Atlas:
# MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/
DATABASE_NAME=telegram_bot
```

## 6. Add Bot to Channels

1. Go to each of your 3 channels
2. Add the bot as an **Admin**
3. Give it permission to **Post Messages**

## 7. Verify Setup

```bash
python verify_setup.py
```

## 8. Run the Bot

```bash
python bot.py
```

## 9. First Steps

### As Admin:
1. Send `/admin` to the bot
2. Configure each server:
   - Set footer text
   - Set button 1 (text + URL)
   - Set button 2 (text + URL)
   - Set minimum time gap (e.g., 30 minutes)

### As Manager:
1. Send `/post` to start posting
2. Follow the workflow to schedule your first post
3. Use `/pending` to view and manage scheduled posts

## Troubleshooting

- **"Access Denied"**: Check that your User ID is in ADMIN_ID or MANAGER_IDS
- **Posts not publishing**: Ensure bot is Admin in channels with post permissions
- **Time format error**: Use `YYYY-MM-DD HH:MM` format (e.g., `2024-12-25 14:30`)
- **Conflict errors**: The bot prevents scheduling posts too close together (based on min time gap)
- **MongoDB connection error**: 
  - Ensure MongoDB is running (`sudo systemctl status mongodb`)
  - Check `MONGODB_URI` is correct in `.env` file
  - For MongoDB Atlas, verify credentials and IP whitelist
