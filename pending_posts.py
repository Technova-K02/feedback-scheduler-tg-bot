"""Pending posts management."""
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from datetime import datetime
import pytz
from database import Database
from auth import is_manager, get_manager_index, get_manager_name
from config import SERVER_NAMES

db = Database()


async def show_pending_posts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show pending posts for the manager."""
    user_id = update.effective_user.id

    if not is_manager(user_id):
        await update.message.reply_text(
            "🚫 **Access Denied**\n\n"
            "This command is available to managers only.",
            parse_mode="Markdown"
        )
        return

    manager_index = get_manager_index(user_id)
    if manager_index == -1:
        await update.message.reply_text("❌ Manager not found.")
        return

    manager_name = get_manager_name(manager_index)
    
    # Get pending posts for this manager
    pending_posts = db.get_pending_posts()
    manager_posts = [p for p in pending_posts if p['manager_id'] == user_id]

    if not manager_posts:
        await update.message.reply_text(
            "📭 **No Pending Posts**\n\n"
            "You don't have any scheduled posts.\n\n"
            "💡 Use `/post` to schedule a new post!",
            parse_mode="Markdown"
        )
        return

    # Sort posts by scheduled time
    manager_posts.sort(key=lambda x: x['scheduled_time'])
    
    # Group posts and show them
    text = f"📋 **Pending Posts**\n"
    text += "━━━━━━━━━━━━━━━━━━━━━━\n\n"
    text += f"👤 **Manager:** {manager_name}\n"
    text += f"📊 **Total:** {len(manager_posts)} scheduled post{'s' if len(manager_posts) != 1 else ''}\n\n"
    text += "━━━━━━━━━━━━━━━━━━━━━━\n\n"
    
    keyboard = []
    now = datetime.now(pytz.timezone('Asia/Kolkata'))
    
    for idx, post in enumerate(manager_posts, 1):
        server_name = SERVER_NAMES[post['server_id'] - 1]
        scheduled_time = post['scheduled_time']
        time_str = scheduled_time.strftime('%Y-%m-%d %H:%M')
        post_id = post['post_id']
        
        # Calculate time until post
        time_until = scheduled_time - now
        if time_until.total_seconds() < 0:
            time_info = "⏰ Already past"
        elif time_until.days > 0:
            time_info = f"⏳ In {time_until.days} day{'s' if time_until.days != 1 else ''}"
        elif time_until.seconds >= 3600:
            hours = time_until.seconds // 3600
            time_info = f"⏳ In {hours} hour{'s' if hours != 1 else ''}"
        else:
            minutes = time_until.seconds // 60
            time_info = f"⏳ In {minutes} minute{'s' if minutes != 1 else ''}"
        
        caption_preview = post['custom_caption'][:40] + "..." if len(post['custom_caption']) > 40 else post['custom_caption']
        
        text += f"📌 **Post #{idx}**\n"
        text += f"├─ ID: `{post_id}`\n"
        text += f"├─ 📺 {server_name}\n"
        text += f"├─ 🕐 `{time_str}` IST\n"
        text += f"├─ {time_info}\n"
        text += f"└─ 💬 \"{caption_preview}\"\n\n"
        
        keyboard.append([
            InlineKeyboardButton(
                f"🗑️ Delete Post #{post_id}",
                callback_data=f"delete_confirm_{post_id}"
            )
        ])

    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(text, reply_markup=reply_markup, parse_mode="Markdown")


async def confirm_delete_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show confirmation dialog for deleting a post."""
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id

    if not is_manager(user_id):
        await query.edit_message_text("❌ Access Denied.")
        return

    # Extract post_id from callback data
    post_id = int(query.data.split("_")[-1])

    # Verify the post belongs to this manager
    pending_posts = db.get_pending_posts()
    post = next((p for p in pending_posts if p['post_id'] == post_id and p['manager_id'] == user_id), None)

    if not post:
        await query.answer("❌ Post not found or you don't have permission.", show_alert=True)
        return

    server_name = SERVER_NAMES[post['server_id'] - 1]
    scheduled_time = post['scheduled_time'].strftime('%Y-%m-%d %H:%M')
    
    keyboard = [
        [
            InlineKeyboardButton("✅ Yes, Delete", callback_data=f"delete_post_{post_id}"),
            InlineKeyboardButton("❌ Cancel", callback_data="delete_cancel")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(
        f"⚠️ **Confirm Deletion**\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📌 **Post #{post_id}**\n"
        f"├─ 📺 {server_name}\n"
        f"└─ 🕐 `{scheduled_time}` IST\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"⚠️ Are you sure you want to delete this scheduled post?\n\n"
        f"This action cannot be undone.",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )


async def delete_pending_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Delete a pending post."""
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id

    if not is_manager(user_id):
        await query.edit_message_text("❌ Access Denied.")
        return

    # Extract post_id from callback data
    post_id = int(query.data.split("_")[-1])

    # Verify the post belongs to this manager
    pending_posts = db.get_pending_posts()
    post = next((p for p in pending_posts if p['post_id'] == post_id and p['manager_id'] == user_id), None)

    if not post:
        await query.answer("❌ Post not found or you don't have permission.", show_alert=True)
        return

    # Delete the post from database
    if db.delete_scheduled_post(post_id):
        # Also remove from scheduler
        from scheduler import scheduler
        try:
            scheduler.remove_job(f"post_{post_id}")
        except Exception:
            pass  # Job might not exist
        
        await query.edit_message_text(
            f"✅ **Successfully Deleted!**\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"🗑️ Post `#{post_id}` has been removed from the schedule.\n\n"
            f"💡 Use `/pending` to view remaining posts.",
            parse_mode="Markdown"
        )
    else:
        await query.edit_message_text(
            f"❌ **Failed to Delete**\n\n"
            f"Could not delete post #{post_id}. Please try again.",
            parse_mode="Markdown"
        )


async def cancel_delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel delete operation."""
    query = update.callback_query
    await query.answer()
    
    # Show pending posts again
    await show_pending_posts(update, context)
