"""Admin panel handlers."""
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from database import Database
from auth import is_admin
from config import SERVER_NAMES

logger = logging.getLogger(__name__)
db = Database()

# Conversation states
SELECTING_SERVER, SELECTING_FIELD, ENTERING_FOOTER, ENTERING_BUTTON1_TEXT, ENTERING_BUTTON1_URL, \
ENTERING_BUTTON2_TEXT, ENTERING_BUTTON2_URL, ENTERING_TIME_GAP = range(8)


def get_server_config_display(server_id: int):
    """Helper function to get server config display and keyboard."""
    config = db.get_server_config(server_id)
    if not config:
        return "❌ Server configuration not found.", None
    
    keyboard = [
        [InlineKeyboardButton("✏️ Footer Text", callback_data=f"admin_field_footer_{server_id}")],
        [
            InlineKeyboardButton("🔘 Button 1 Text", callback_data=f"admin_field_btn1_text_{server_id}"),
            InlineKeyboardButton("🔗 Button 1 URL", callback_data=f"admin_field_btn1_url_{server_id}")
        ],
        [
            InlineKeyboardButton("🔘 Button 2 Text", callback_data=f"admin_field_btn2_text_{server_id}"),
            InlineKeyboardButton("🔗 Button 2 URL", callback_data=f"admin_field_btn2_url_{server_id}")
        ],
        [InlineKeyboardButton("⏱️ Time Gap Settings", callback_data=f"admin_field_gap_{server_id}")],
        [InlineKeyboardButton("◀️ Back to Main Menu", callback_data="admin_back")],
    ]
    
    # Beautiful formatting
    text = f"🎛️ **{config['server_name']}**\n"
    text += "━━━━━━━━━━━━━━━━━━━━━━\n\n"
    
    # Footer
    footer = config['footer_text'] or "*(Not configured)*"
    text += f"📝 **Footer Text**\n"
    text += f"└─ `{footer}`\n\n"
    
    # Button 1
    btn1_text = config['button1_text'] or "*(Not set)*"
    btn1_url = config['button1_url'] or "*(Not set)*"
    text += f"🔘 **Button 1**\n"
    text += f"├─ Text: `{btn1_text}`\n"
    text += f"└─ URL: `{btn1_url}`\n\n"
    
    # Button 2
    btn2_text = config['button2_text'] or "*(Not set)*"
    btn2_url = config['button2_url'] or "*(Not set)*"
    text += f"🔘 **Button 2**\n"
    text += f"├─ Text: `{btn2_text}`\n"
    text += f"└─ URL: `{btn2_url}`\n\n"
    
    # Time Gap
    text += f"⏱️ **Minimum Time Gap**\n"
    text += f"└─ `{config['min_time_gap_minutes']} minutes`\n\n"
    
    text += "━━━━━━━━━━━━━━━━━━━━━━\n"
    text += "💡 *Tap a field above to edit*"
    
    return text, InlineKeyboardMarkup(keyboard)


async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show admin panel menu."""
    try:
        if not is_admin(update.effective_user.id):
            await update.message.reply_text("❌ Access Denied. Admin only.")
            return ConversationHandler.END

        # Clear any previous state to ensure fresh start
        context.user_data.clear()

        keyboard = [
            [InlineKeyboardButton(f"⚙️ Configure {SERVER_NAMES[0]}", callback_data="admin_server_1")],
            [InlineKeyboardButton(f"⚙️ Configure {SERVER_NAMES[1]}", callback_data="admin_server_2")],
            [InlineKeyboardButton(f"⚙️ Configure {SERVER_NAMES[2]}", callback_data="admin_server_3")],
            [InlineKeyboardButton("📊 View Analytics", callback_data="admin_analytics")],
        ]

        reply_markup = InlineKeyboardMarkup(keyboard)
        
        admin_message = (
            "🎛️ **Admin Control Panel**\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "📋 **Configure Server Settings**\n\n"
            "Choose a server to customize:\n"
            "• 📝 Footer text for posts\n"
            "• 🔘 Button labels & URLs\n"
            "• ⏱️ Post timing intervals\n\n"
            "━━━━━━━━━━━━━━━━━━━━━━"
        )
        
        # Check if there's an existing message to edit (from callback query) or send new one
        if update.callback_query:
            # User is clicking from within conversation, edit the message
            try:
                await update.callback_query.edit_message_text(
                    admin_message,
                    reply_markup=reply_markup,
                    parse_mode="Markdown"
                )
            except Exception:
                # If edit fails, send new message
                await update.callback_query.message.reply_text(
                    admin_message,
                    reply_markup=reply_markup,
                    parse_mode="Markdown"
                )
            await update.callback_query.answer()
        else:
            # New /admin command, send new message
            await update.message.reply_text(
                admin_message,
                reply_markup=reply_markup,
                parse_mode="Markdown"
            )
        
        logger.info(f"Admin panel shown to user {update.effective_user.id}")
        return SELECTING_SERVER
    except Exception as e:
        logger.error(f"Error in admin_panel: {e}", exc_info=True)
        if update.callback_query:
            await update.callback_query.answer(f"❌ Error: {str(e)}", show_alert=True)
        else:
            await update.message.reply_text(f"❌ Error: {str(e)}")
        context.user_data.clear()
        return ConversationHandler.END


async def admin_select_server(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle server selection."""
    query = update.callback_query
    try:
        await query.answer()

        if not is_admin(query.from_user.id):
            await query.edit_message_text("❌ Access Denied.")
            return ConversationHandler.END

        server_id = int(query.data.split("_")[-1])
        context.user_data['admin_server_id'] = server_id

        config = db.get_server_config(server_id)
        if not config:
            await query.edit_message_text("❌ Server not found.")
            return ConversationHandler.END

        text, reply_markup = get_server_config_display(server_id)
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")
        return SELECTING_FIELD
    except Exception as e:
        logger.error(f"Error in admin_select_server: {e}", exc_info=True)
        await query.answer(f"❌ Error: {str(e)}", show_alert=True)
        return ConversationHandler.END


async def admin_select_field(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle field selection."""
    query = update.callback_query
    await query.answer()

    parts = query.data.split("_")
    server_id = int(parts[-1])
    
    # Parse field name correctly
    # Format: admin_field_footer_1 -> field = "footer"
    # Format: admin_field_btn1_text_1 -> field = "btn1_text"
    # Format: admin_field_btn1_url_1 -> field = "btn1_url"
    if len(parts) == 4:
        # Simple field like "footer" or "gap"
        field = parts[2]
    elif len(parts) == 5:
        # Button field like "btn1_text" or "btn1_url"
        field = f"{parts[2]}_{parts[3]}"
    else:
        await query.edit_message_text("❌ Invalid field format.")
        return SELECTING_FIELD

    context.user_data['admin_field'] = field
    context.user_data['admin_server_id'] = server_id

    # Get current value for reference
    config = db.get_server_config(server_id)
    
    # Create prompts with examples based on field type
    prompts = {
        'footer': {
            'title': 'Footer Text',
            'description': 'Text that will be appended to every post caption.',
            'example': 'Example: "Follow us for more updates! 📱"',
            'current': config.get('footer_text') if config else None
        },
        'btn1_text': {
            'title': 'Button 1 Text',
            'description': 'The label text displayed on the first button.',
            'example': 'Example: "Visit Website" or "Download App"',
            'current': config.get('button1_text') if config else None
        },
        'btn1_url': {
            'title': 'Button 1 URL',
            'description': 'The link URL for the first button. Must start with http:// or https://',
            'example': 'Example: https://example.com',
            'current': config.get('button1_url') if config else None
        },
        'btn2_text': {
            'title': 'Button 2 Text',
            'description': 'The label text displayed on the second button.',
            'example': 'Example: "Join Channel" or "Contact Us"',
            'current': config.get('button2_text') if config else None
        },
        'btn2_url': {
            'title': 'Button 2 URL',
            'description': 'The link URL for the second button. Must start with http:// or https://',
            'example': 'Example: https://example.com',
            'current': config.get('button2_url') if config else None
        },
        'gap': {
            'title': 'Minimum Time Gap',
            'description': 'Minimum minutes required between two posts on this server.',
            'example': 'Example: 30 (means 30 minutes between posts)',
            'current': str(config.get('min_time_gap_minutes', 30)) if config else None
        }
    }

    prompt = prompts.get(field, {})
    if not prompt:
        await query.edit_message_text("❌ Invalid field selected.")
        return SELECTING_FIELD

    # Build beautiful message with examples
    message = f"✨ **{prompt['title']}**\n"
    message += "━━━━━━━━━━━━━━━━━━━━━━\n\n"
    message += f"📖 **Description**\n"
    message += f"└─ {prompt['description']}\n\n"
    
    if prompt['current']:
        message += f"📌 **Current Setting**\n"
        message += f"└─ `{prompt['current']}`\n\n"
    
    message += f"💡 **Example**\n"
    message += f"└─ {prompt['example']}\n\n"
    message += "━━━━━━━━━━━━━━━━━━━━━━\n"
    message += f"✍️ **Enter new value:**\n\n"
    message += f"💬 *Send /cancel to abort*"

    await query.edit_message_text(message, parse_mode="Markdown")

    if field == 'footer':
        return ENTERING_FOOTER
    elif field == 'btn1_text':
        return ENTERING_BUTTON1_TEXT
    elif field == 'btn1_url':
        return ENTERING_BUTTON1_URL
    elif field == 'btn2_text':
        return ENTERING_BUTTON2_TEXT
    elif field == 'btn2_url':
        return ENTERING_BUTTON2_URL
    elif field == 'gap':
        return ENTERING_TIME_GAP


async def admin_save_footer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Save footer text."""
    try:
        server_id = context.user_data.get('admin_server_id')
        if not server_id:
            await update.message.reply_text("❌ Error: Server not selected. Use /admin to start over.")
            return ConversationHandler.END
            
        footer_text = update.message.text
        db.update_server_config(server_id, footer_text=footer_text)
        await update.message.reply_text(
            "✅ **Success!**\n\n"
            "Footer text has been updated successfully!",
            parse_mode="Markdown"
        )

        # Return to server config
        text, reply_markup = get_server_config_display(server_id)
        await update.message.reply_text(text, reply_markup=reply_markup, parse_mode="Markdown")
        return SELECTING_FIELD
    except Exception as e:
        logger.error(f"Error in admin_save_footer: {e}", exc_info=True)
        await update.message.reply_text(f"❌ Error saving footer: {str(e)}")
        return SELECTING_FIELD


async def admin_save_button1_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Save button 1 text."""
    try:
        server_id = context.user_data.get('admin_server_id')
        if not server_id:
            await update.message.reply_text("❌ Error: Server not selected. Use /admin to start over.")
            return ConversationHandler.END
            
        button_text = update.message.text
        db.update_server_config(server_id, button1_text=button_text)
        await update.message.reply_text(
            "✅ **Success!**\n\n"
            "Button 1 text has been updated successfully!",
            parse_mode="Markdown"
        )

        # Return to server config
        text, reply_markup = get_server_config_display(server_id)
        await update.message.reply_text(text, reply_markup=reply_markup, parse_mode="Markdown")
        return SELECTING_FIELD
    except Exception as e:
        logger.error(f"Error in admin_save_button1_text: {e}", exc_info=True)
        await update.message.reply_text(f"❌ Error saving button text: {str(e)}")
        return SELECTING_FIELD


async def admin_save_button1_url(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Save button 1 URL."""
    try:
        server_id = context.user_data.get('admin_server_id')
        if not server_id:
            await update.message.reply_text("❌ Error: Server not selected. Use /admin to start over.")
            return ConversationHandler.END
            
        button_url = update.message.text.strip()

        if not button_url.startswith(('http://', 'https://')):
            await update.message.reply_text(
                "⚠️ **Invalid URL Format**\n"
                "━━━━━━━━━━━━━━━━━━━━━━\n\n"
                "❌ URL must start with `http://` or `https://`\n\n"
                "💡 **Valid Examples:**\n"
                "• `https://example.com`\n"
                "• `https://t.me/yourchannel`\n"
                "• `http://website.com/page`\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━\n"
                "Please enter a valid URL or send `/cancel` to abort.",
                parse_mode="Markdown"
            )
            return ENTERING_BUTTON1_URL

        db.update_server_config(server_id, button1_url=button_url)
        await update.message.reply_text(
            "✅ **Success!**\n\n"
            "Button 1 URL has been updated successfully!",
            parse_mode="Markdown"
        )

        # Return to server config
        text, reply_markup = get_server_config_display(server_id)
        await update.message.reply_text(text, reply_markup=reply_markup, parse_mode="Markdown")
        return SELECTING_FIELD
    except Exception as e:
        logger.error(f"Error in admin_save_button1_url: {e}", exc_info=True)
        await update.message.reply_text(f"❌ Error saving button URL: {str(e)}")
        return ENTERING_BUTTON1_URL


async def admin_save_button2_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Save button 2 text."""
    try:
        server_id = context.user_data.get('admin_server_id')
        if not server_id:
            await update.message.reply_text("❌ Error: Server not selected. Use /admin to start over.")
            return ConversationHandler.END
            
        button_text = update.message.text
        db.update_server_config(server_id, button2_text=button_text)
        await update.message.reply_text(
            "✅ **Success!**\n\n"
            "Button 2 text has been updated successfully!",
            parse_mode="Markdown"
        )

        # Return to server config
        text, reply_markup = get_server_config_display(server_id)
        await update.message.reply_text(text, reply_markup=reply_markup, parse_mode="Markdown")
        return SELECTING_FIELD
    except Exception as e:
        logger.error(f"Error in admin_save_button2_text: {e}", exc_info=True)
        await update.message.reply_text(f"❌ Error saving button text: {str(e)}")
        return SELECTING_FIELD


async def admin_save_button2_url(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Save button 2 URL."""
    try:
        server_id = context.user_data.get('admin_server_id')
        if not server_id:
            await update.message.reply_text("❌ Error: Server not selected. Use /admin to start over.")
            return ConversationHandler.END
            
        button_url = update.message.text.strip()

        if not button_url.startswith(('http://', 'https://')):
            await update.message.reply_text(
                "⚠️ **Invalid URL Format**\n"
                "━━━━━━━━━━━━━━━━━━━━━━\n\n"
                "❌ URL must start with `http://` or `https://`\n\n"
                "💡 **Valid Examples:**\n"
                "• `https://example.com`\n"
                "• `https://t.me/yourchannel`\n"
                "• `http://website.com/page`\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━\n"
                "Please enter a valid URL or send `/cancel` to abort.",
                parse_mode="Markdown"
            )
            return ENTERING_BUTTON2_URL

        db.update_server_config(server_id, button2_url=button_url)
        await update.message.reply_text(
            "✅ **Success!**\n\n"
            "Button 2 URL has been updated successfully!",
            parse_mode="Markdown"
        )

        # Return to server config
        text, reply_markup = get_server_config_display(server_id)
        await update.message.reply_text(text, reply_markup=reply_markup, parse_mode="Markdown")
        return SELECTING_FIELD
    except Exception as e:
        logger.error(f"Error in admin_save_button2_url: {e}", exc_info=True)
        await update.message.reply_text(f"❌ Error saving button URL: {str(e)}")
        return ENTERING_BUTTON2_URL


async def admin_save_time_gap(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Save minimum time gap."""
    try:
        server_id = context.user_data.get('admin_server_id')
        if not server_id:
            await update.message.reply_text("❌ Error: Server not selected. Use /admin to start over.")
            return ConversationHandler.END
            
        try:
            time_gap = int(update.message.text.strip())
            if time_gap < 1:
                raise ValueError("Time gap must be at least 1 minute")
        except ValueError:
            await update.message.reply_text(
                "❌ Please enter a valid positive integer (minutes).\n\n"
                "Example: 30\n\n"
                "Send /cancel to cancel."
            )
            return ENTERING_TIME_GAP

        db.update_server_config(server_id, min_time_gap_minutes=time_gap)
        await update.message.reply_text(
            f"✅ **Success!**\n\n"
            f"Minimum time gap updated to `{time_gap} minutes`",
            parse_mode="Markdown"
        )

        # Return to server config
        text, reply_markup = get_server_config_display(server_id)
        await update.message.reply_text(text, reply_markup=reply_markup, parse_mode="Markdown")
        return SELECTING_FIELD
    except Exception as e:
        logger.error(f"Error in admin_save_time_gap: {e}", exc_info=True)
        await update.message.reply_text(f"❌ Error saving time gap: {str(e)}")
        return ENTERING_TIME_GAP


async def admin_back(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Go back to admin panel."""
    query = update.callback_query
    await query.answer()

    keyboard = [
        [InlineKeyboardButton(f"🎯 {SERVER_NAMES[0]}", callback_data="admin_server_1")],
        [InlineKeyboardButton(f"🎯 {SERVER_NAMES[1]}", callback_data="admin_server_2")],
        [InlineKeyboardButton(f"🎯 {SERVER_NAMES[2]}", callback_data="admin_server_3")],
        [InlineKeyboardButton("📊 View Analytics Report", callback_data="admin_analytics")],
    ]

    reply_markup = InlineKeyboardMarkup(keyboard)
    admin_message = (
        "🎛️ **Admin Control Panel**\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "📋 **Configure Server Settings**\n\n"
        "Choose a server to customize:\n"
        "• 📝 Footer text for posts\n"
        "• 🔘 Button labels & URLs\n"
        "• ⏱️ Post timing intervals\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━"
    )
    await query.edit_message_text(
        admin_message,
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )
    return SELECTING_SERVER


async def admin_analytics(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show analytics."""
    query = update.callback_query
    await query.answer()

    from datetime import datetime

    # Get today's analytics
    today = datetime.now()
    start_date = today.replace(hour=0, minute=0, second=0, microsecond=0)
    end_date = today.replace(hour=23, minute=59, second=59, microsecond=999999)

    analytics = db.get_analytics(start_date, end_date)

    text = "📊 **Daily Analytics Report**\n"
    text += "━━━━━━━━━━━━━━━━━━━━━━\n\n"
    text += f"📅 **Date:** `{today.strftime('%B %d, %Y')}`\n"
    text += f"🕐 **Time:** `{today.strftime('%I:%M %p')}` IST\n\n"
    text += "━━━━━━━━━━━━━━━━━━━━━━\n\n"
    
    if not analytics:
        text += "📭 *No posts scheduled today*\n\n"
        text += "💡 *Posts will appear here once they're published*"
    else:
        total_all = 0
        for manager_name, servers in analytics.items():
            manager_total = sum(servers.values())
            total_all += manager_total
            text += f"👤 **{manager_name}**\n"
            text += f"└─ Total: `{manager_total} post{'s' if manager_total != 1 else ''}`\n\n"
            # Sort by server_id for consistent display
            for server_id in sorted(servers.keys()):
                count = servers[server_id]
                server_name = SERVER_NAMES[server_id - 1]
                text += f"   • {server_name}: `{count}`\n"
            text += "\n"
        
        text += "━━━━━━━━━━━━━━━━━━━━━━\n"
        text += f"📈 **Grand Total:** `{total_all} post{'s' if total_all != 1 else ''}`\n"

    keyboard = [[InlineKeyboardButton("◀️ Back", callback_data="admin_back")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")
    return SELECTING_SERVER


async def admin_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel admin operation."""
    context.user_data.clear()
    await update.message.reply_text(
        "❌ **Operation Cancelled**\n\n"
        "No changes were made.\n"
        "Use `/admin` to start again.",
        parse_mode="Markdown"
    )
    return ConversationHandler.END
