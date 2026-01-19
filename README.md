# Telegram Feedback Scheduling Bot

A comprehensive Telegram bot for managing scheduled posts to multiple Telegram channels with role-based access control, conflict checking, and analytics.

## Features

- **Role-Based Access Control**: Admin and Manager roles with ID-based authentication
- **Admin Panel**: Configure server settings (footer text, buttons, time gaps) for each of 3 servers
- **Manager Workflow**: Schedule posts with photo, caption, and automatic conflict checking
- **Smart Scheduling**: Minimum time gap enforcement between posts on the same server
- **Queue Management**: View and delete pending posts before they go live
- **Analytics**: Daily reports showing post counts per manager per server
- **Persistence**: Scheduled posts survive bot restarts

## Setup

### 1. Prerequisites

- Python 3.8 or higher
- A Telegram Bot Token (get it from [@BotFather](https://t.me/botfather))
- Admin access to 3 Telegram channels where posts will be published

### 2. Installation

```bash
# Clone or navigate to the project directory
cd tg-bot

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration

1. Create a `.env` file in the project root:

```bash
cp .env.example .env
```

2. Edit `.env` and fill in the following:

```env
# Telegram Bot Configuration
BOT_TOKEN=your_bot_token_here

# Admin Telegram User ID (get it from @userinfobot)
ADMIN_ID=your_admin_telegram_id_here

# Manager Telegram User IDs (comma-separated)
MANAGER_IDS=manager1_id,manager2_id

# Manager Passwords (comma-separated, same order as MANAGER_IDS)
MANAGER_PASSWORDS=password1,password2

# Channel IDs for the 3 servers (comma-separated)
# Use @username format (e.g., @channel1) or channel ID (e.g., -1001234567890)
CHANNEL_IDS=@channel1,@channel2,@channel3

# MongoDB Configuration
MONGODB_URI=mongodb://localhost:27017/
DATABASE_NAME=telegram_bot
```

### 4. Get Required IDs

- **Your Telegram User ID**: Message [@userinfobot](https://t.me/userinfobot) on Telegram
- **Manager User IDs**: Get from [@userinfobot](https://t.me/userinfobot) for each manager
- **Channel IDs**: 
  - For public channels: Use `@channelname`
  - For private channels: Forward a message from the channel to [@getidsbot](https://t.me/getidsbot) or use `-1001234567890` format

### 5. Bot Setup

1. Add the bot as an **Admin** to all 3 destination channels
2. Give the bot permission to post messages in each channel

### 6. Run the Bot

```bash
python bot.py
```

## Usage

### For Admins

1. **Access Admin Panel**: Send `/admin` to the bot
2. **Configure Servers**: Select a server and configure:
   - Footer text (appended to every post)
   - Button 1 text and URL
   - Button 2 text and URL
   - Minimum time gap (in minutes) between posts

3. **View Analytics**: Use the Admin Panel to view daily analytics

### For Managers

1. **Start Posting**: Send `/post` to the bot
2. **Select Identity**: Choose your manager identity
3. **Enter Password**: Authenticate with your password
4. **Select Server**: Choose which server/channel to post to
5. **Upload Photo**: Send the photo you want to post
6. **Enter Caption**: Type your custom caption
7. **Schedule Time**: Enter the posting time in IST format (`YYYY-MM-DD HH:MM`) or send `now`
8. **Preview & Confirm**: Review the preview and confirm to schedule

**View Pending Posts**: Send `/pending` to see all your scheduled posts and delete any if needed.

## Commands

- `/start` - Start the bot and see available options
- `/admin` - Access Admin Panel (Admin only)
- `/post` - Start posting workflow (Managers only)
- `/pending` - View and manage pending posts (Managers only)

## Post Structure

Each published post contains:
- **Photo**: The uploaded image
- **Caption**: Custom caption + Pre-defined footer text
- **Inline Buttons**: 2 buttons (configured by Admin) with custom text and URLs

## Timezone

All scheduling uses **Asia/Kolkata (IST)** timezone.

## Database

The bot uses MongoDB for data storage. The database includes:
- Server configurations
- Scheduled posts
- Post logs (for analytics)

**MongoDB Setup:**
- Install MongoDB locally or use MongoDB Atlas (cloud)
- Default connection: `mongodb://localhost:27017/`
- Default database name: `telegram_bot`
- Configure `MONGODB_URI` and `DATABASE_NAME` in your `.env` file

## Security

- Access is restricted to specific Telegram User IDs
- Managers must authenticate with passwords
- Unauthorized users receive "Access Denied" message

## Troubleshooting

1. **Bot not responding**: Check if BOT_TOKEN is correct
2. **Posts not publishing**: Ensure bot is Admin in the channels
3. **Time conflicts**: The bot automatically checks and prevents scheduling conflicts
4. **Database errors**: 
   - Ensure MongoDB is running and accessible
   - Check that `MONGODB_URI` is correct in your `.env` file
   - For MongoDB Atlas, ensure your IP is whitelisted and credentials are correct

## License

This project is provided as-is for your use.
