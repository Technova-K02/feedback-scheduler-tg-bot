"""Main Telegram bot application."""
import logging
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    filters,
)
from config import BOT_TOKEN
from auth import is_admin, is_manager, is_authorized
from admin_panel import (
    admin_panel,
    admin_select_server,
    admin_select_field,
    admin_save_footer,
    admin_save_button1_text,
    admin_save_button1_url,
    admin_save_button2_text,
    admin_save_button2_url,
    admin_save_time_gap,
    admin_back,
    admin_analytics,
    admin_cancel,
    SELECTING_SERVER,
    SELECTING_FIELD,
    ENTERING_FOOTER,
    ENTERING_BUTTON1_TEXT,
    ENTERING_BUTTON1_URL,
    ENTERING_BUTTON2_TEXT,
    ENTERING_BUTTON2_URL,
    ENTERING_TIME_GAP,
)
from manager_workflow import (
    start_manager_workflow,
    manager_verify_password,
    manager_select_server,
    manager_receive_photo,
    manager_receive_caption,
    manager_confirm_post,
    manager_cancel_post,
    manager_cancel,
    handle_date_navigation,
    handle_date_selection,
    handle_time_hour,
    handle_time_minute,
    handle_time_confirm,
    handle_time_now,
    handle_time_back_calendar,
    handle_ignore_callback,
    ENTERING_PASSWORD,
    SELECTING_SERVER as MGR_SELECTING_SERVER,
    UPLOADING_PHOTO,
    ENTERING_CAPTION,
    SELECTING_DATE,
    SELECTING_TIME,
    CONFIRMING,
)
from pending_posts import show_pending_posts, delete_pending_post, confirm_delete_post, cancel_delete
from scheduler import start_scheduler, stop_scheduler

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


async def start(update: Update, context):
    """Handle /start command."""
    user_id = update.effective_user.id

    if not is_authorized(user_id):
        await update.message.reply_text(
            "🚫 **Access Denied**\n\n"
            "You are not authorized to use this bot.\n"
            "Please contact the administrator.",
            parse_mode="Markdown"
        )
        return

    text = "✨ **Welcome to Feedback Scheduler Bot!** ✨\n\n"
    text += "━━━━━━━━━━━━━━━━━━━━━━\n\n"
    
    if is_admin(user_id):
        text += "👑 **Admin Access**\n"
        text += "• Use `/admin` to access Admin Panel\n"
        text += "• Configure server settings\n"
        text += "• View analytics & reports\n\n"
    
    if is_manager(user_id):
        text += "📋 **Manager Access**\n"
        text += "• Use `/post` to schedule new posts\n"
        text += "• Use `/pending` to manage scheduled posts\n\n"
    
    text += "━━━━━━━━━━━━━━━━━━━━━━"
    text += "\n\n💡 *Ready to get started?*"

    await update.message.reply_text(text, parse_mode="Markdown")


def main():
    """Start the bot."""
    # Create application
    application = Application.builder().token(BOT_TOKEN).build()

    # Add command handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("pending", show_pending_posts))

    # Admin panel conversation handler (must be added before /post handler to avoid conflicts)
    admin_conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler("admin", admin_panel),
            CallbackQueryHandler(admin_panel, pattern="^admin_new_menu$")
        ],
        states={
            SELECTING_SERVER: [
                CallbackQueryHandler(admin_select_server, pattern="^admin_server_"),
                CallbackQueryHandler(admin_analytics, pattern="^admin_analytics$"),
                CallbackQueryHandler(admin_back, pattern="^admin_back$"),
            ],
            SELECTING_FIELD: [
                CallbackQueryHandler(admin_select_field, pattern="^admin_field_"),
                CallbackQueryHandler(admin_back, pattern="^admin_back$"),
            ],
            ENTERING_FOOTER: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, admin_save_footer),
                CommandHandler("cancel", admin_cancel),
            ],
            ENTERING_BUTTON1_TEXT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, admin_save_button1_text),
                CommandHandler("cancel", admin_cancel),
            ],
            ENTERING_BUTTON1_URL: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, admin_save_button1_url),
                CommandHandler("cancel", admin_cancel),
            ],
            ENTERING_BUTTON2_TEXT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, admin_save_button2_text),
                CommandHandler("cancel", admin_cancel),
            ],
            ENTERING_BUTTON2_URL: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, admin_save_button2_url),
                CommandHandler("cancel", admin_cancel),
            ],
            ENTERING_TIME_GAP: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, admin_save_time_gap),
                CommandHandler("cancel", admin_cancel),
            ],
        },
        fallbacks=[
            CommandHandler("cancel", admin_cancel),
            CommandHandler("admin", admin_panel),  # Allow /admin to restart from any state
        ],
        per_chat=False,
        per_user=True,
    )

    application.add_handler(admin_conv_handler)

    # Manager workflow conversation handler
    manager_conv_handler = ConversationHandler(
        entry_points=[CommandHandler("post", start_manager_workflow)],
        states={
            ENTERING_PASSWORD: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, manager_verify_password),
                CommandHandler("cancel", manager_cancel),
            ],
            MGR_SELECTING_SERVER: [
                CallbackQueryHandler(manager_select_server, pattern="^manager_server_"),
            ],
            UPLOADING_PHOTO: [
                MessageHandler(filters.PHOTO, manager_receive_photo),
                CommandHandler("cancel", manager_cancel),
            ],
            ENTERING_CAPTION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, manager_receive_caption),
                CommandHandler("cancel", manager_cancel),
            ],
            SELECTING_DATE: [
                CallbackQueryHandler(handle_date_navigation, pattern="^date_(prev|next)_"),
                CallbackQueryHandler(handle_date_selection, pattern="^date_select_"),
                CallbackQueryHandler(handle_time_now, pattern="^time_now$"),
                CallbackQueryHandler(manager_cancel_post, pattern="^manager_cancel_post$"),
                CallbackQueryHandler(handle_ignore_callback, pattern="^date_(header|empty|past|nav)_"),
            ],
            SELECTING_TIME: [
                CallbackQueryHandler(handle_time_hour, pattern="^time_hour_"),
                CallbackQueryHandler(handle_time_minute, pattern="^time_minute_"),
                CallbackQueryHandler(handle_time_confirm, pattern="^time_confirm$"),
                CallbackQueryHandler(handle_time_back_calendar, pattern="^time_back_calendar$"),
            ],
            CONFIRMING: [
                CallbackQueryHandler(manager_confirm_post, pattern="^manager_confirm$"),
                CallbackQueryHandler(manager_cancel_post, pattern="^manager_cancel_post$"),
            ],
        },
        fallbacks=[CommandHandler("cancel", manager_cancel)],
        per_chat=False,
        per_user=True,
    )

    application.add_handler(manager_conv_handler)

    # Pending posts handlers
    application.add_handler(
        CallbackQueryHandler(confirm_delete_post, pattern="^delete_confirm_")
    )
    application.add_handler(
        CallbackQueryHandler(delete_pending_post, pattern="^delete_post_")
    )
    application.add_handler(
        CallbackQueryHandler(cancel_delete, pattern="^delete_cancel$")
    )

    # Start scheduler
    bot = application.bot
    start_scheduler(bot)

    # Run the bot
    logger.info("Bot starting...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

    # Stop scheduler on shutdown
    stop_scheduler()


if __name__ == '__main__':
    main()
