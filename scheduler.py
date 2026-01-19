"""Post scheduler and publisher."""
from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.date import DateTrigger
from datetime import datetime
import pytz
from database import Database
from config import TIMEZONE

db = Database()
IST = pytz.timezone(TIMEZONE)
scheduler = AsyncIOScheduler(timezone=IST)


async def publish_post(bot: Bot, post_data: dict):
    """Publish a post to the channel."""
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        channel_id = post_data['channel_id']
        photo_file_id = post_data['photo_file_id']
        custom_caption = post_data['custom_caption']
        footer_text = post_data.get('footer_text', '')
        button1_text = post_data.get('button1_text')
        button1_url = post_data.get('button1_url')
        button2_text = post_data.get('button2_text')
        button2_url = post_data.get('button2_url')
        post_id = post_data['post_id']
        manager_id = post_data['manager_id']
        manager_name = post_data['manager_name']
        server_id = post_data['server_id']

        # Fix channel_id format - add @ if it's a username without @
        if channel_id and not channel_id.startswith('@') and not channel_id.startswith('-'):
            channel_id = f"@{channel_id}"
        elif not channel_id:
            logger.error(f"Post {post_id}: Empty channel_id for server {server_id}")
            return

        # Combine caption and footer
        full_caption = custom_caption
        if footer_text:
            full_caption += f"\n\n{footer_text}"

        # Create inline keyboard
        keyboard = []
        if button1_text and button1_url:
            keyboard.append([InlineKeyboardButton(button1_text, url=button1_url)])
        if button2_text and button2_url:
            keyboard.append([InlineKeyboardButton(button2_text, url=button2_url)])

        reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None

        # Send the post (disable link previews)
        await bot.send_photo(
            chat_id=channel_id,
            photo=photo_file_id,
            caption=full_caption,
            reply_markup=reply_markup,
            disable_web_page_preview=True
        )

        # Log the post
        db.log_post(post_id, manager_id, manager_name, server_id)

        # Remove from scheduled posts (it's already published)
        db.delete_scheduled_post(post_id)
        
        logger.info(f"Successfully published post {post_id} to {channel_id}")

    except Exception as e:
        error_msg = str(e)
        logger.error(f"Error publishing post {post_data.get('post_id', 'unknown')} to channel {post_data.get('channel_id', 'unknown')}: {error_msg}")
        
        # If it's a "Chat not found" error, log more details
        if "Chat not found" in error_msg or "chat not found" in error_msg.lower():
            logger.error(f"Channel ID issue - Post {post_data.get('post_id')}: channel_id='{post_data.get('channel_id')}', server_id={post_data.get('server_id')}")
            logger.error("Possible causes:")
            logger.error("1. Channel ID is incorrect (should be @channelname or -1001234567890)")
            logger.error("2. Bot is not added to the channel as admin")
            logger.error("3. Bot doesn't have permission to post messages")


async def check_and_publish_posts(bot: Bot):
    """Check for posts that need to be published and publish them."""
    posts_to_publish = db.get_posts_to_publish()

    for post_data in posts_to_publish:
        await publish_post(bot, post_data)


def schedule_post_job(bot: Bot, post_id: int, scheduled_time: datetime):
    """Schedule a post to be published at a specific time."""
    # Ensure scheduled_time is timezone-aware in IST
    if scheduled_time.tzinfo is None:
        scheduled_time = IST.localize(scheduled_time)
    elif scheduled_time.tzinfo != IST:
        scheduled_time = scheduled_time.astimezone(IST)

    # Convert to UTC for APScheduler (it expects UTC)
    scheduled_time_utc = scheduled_time.astimezone(pytz.UTC)

    # Get post data
    posts = db.get_scheduled_posts()
    post = next((p for p in posts if p['post_id'] == post_id), None)

    if not post:
        print(f"Post {post_id} not found for scheduling")
        return

    # Get server config
    config = db.get_server_config(post['server_id'])
    if not config:
        print(f"Server config not found for post {post_id}")
        return

    # Combine post and config data
    post_data = {
        **post,
        'channel_id': config['channel_id'],
        'footer_text': config['footer_text'],
        'button1_text': config['button1_text'],
        'button1_url': config['button1_url'],
        'button2_text': config['button2_text'],
        'button2_url': config['button2_url'],
    }

    # Schedule the job (APScheduler expects UTC)
    # Use the UTC time we converted from the IST time the user selected
    scheduler.add_job(
        publish_post,
        trigger=DateTrigger(run_date=scheduled_time_utc),
        args=[bot, post_data],
        id=f"post_{post_id}",
        replace_existing=True
    )


def start_scheduler(bot: Bot):
    """Start the scheduler and load existing scheduled posts."""
    scheduler.start()

    # Load all pending posts and schedule them
    pending_posts = db.get_pending_posts()
    for post in pending_posts:
        schedule_post_job(bot, post['post_id'], post['scheduled_time'])

    # Also add a periodic job to check for posts (as backup)
    from apscheduler.triggers.interval import IntervalTrigger
    scheduler.add_job(
        check_and_publish_posts,
        trigger=IntervalTrigger(minutes=1),
        args=[bot],
        id="check_posts",
        replace_existing=True
    )


def stop_scheduler():
    """Stop the scheduler."""
    scheduler.shutdown()
