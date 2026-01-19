"""Manager workflow handlers for posting."""
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes, ConversationHandler
from datetime import datetime, timedelta
import pytz
from database import Database
from auth import is_manager, get_manager_index, verify_manager_password, get_manager_name
from config import TIMEZONE, SERVER_NAMES

logger = logging.getLogger(__name__)
db = Database()
IST = pytz.timezone(TIMEZONE)

# Conversation states
ENTERING_PASSWORD, SELECTING_SERVER, UPLOADING_PHOTO, \
ENTERING_CAPTION, SELECTING_DATE, SELECTING_TIME, CONFIRMING = range(7)


async def start_manager_workflow(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start manager workflow - go directly to password input."""
    user_id = update.effective_user.id
    
    if not is_manager(user_id):
        await update.message.reply_text("❌ Access Denied. You are not authorized.")
        return ConversationHandler.END

    # Automatically determine manager index from user ID
    manager_index = get_manager_index(user_id)
    if manager_index == -1:
        await update.message.reply_text("❌ Manager not found.")
        return ConversationHandler.END

    # Store manager info
    context.user_data['manager_index'] = manager_index
    context.user_data['manager_id'] = user_id

    # Go directly to password input
    manager_name = get_manager_name(manager_index)
    await update.message.reply_text(
        f"✨ **Welcome, {manager_name}!** ✨\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "🔐 **Authentication Required**\n\n"
        "Please enter your password to continue:",
        parse_mode="Markdown"
    )
    return ENTERING_PASSWORD


async def manager_verify_password(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Verify manager password."""
    password = update.message.text
    manager_index = context.user_data.get('manager_index')

    if not verify_manager_password(manager_index, password):
        await update.message.reply_text(
            "🔒 **Access Denied**\n\n"
            "❌ Incorrect password.\n\n"
            "Please try again or send `/cancel` to abort.",
            parse_mode="Markdown"
        )
        return ENTERING_PASSWORD

    # Password verified
    context.user_data['manager_name'] = get_manager_name(manager_index)
    context.user_data['authenticated'] = True

    # Show server selection with "All" option
    keyboard = [
        [InlineKeyboardButton(f"📺 {SERVER_NAMES[0]}", callback_data="manager_server_1")],
        [InlineKeyboardButton(f"📺 {SERVER_NAMES[1]}", callback_data="manager_server_2")],
        [InlineKeyboardButton(f"📺 {SERVER_NAMES[2]}", callback_data="manager_server_3")],
        [InlineKeyboardButton("🌐 Post to All Channels", callback_data="manager_server_all")],
    ]

    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        f"✅ **Authentication Successful!**\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"👋 Welcome, {context.user_data['manager_name']}!\n\n"
        "📺 **Select Destination Channel(s)**\n\n"
        "Choose where to post:\n"
        "• Single channel (select one)\n"
        "• All channels (broadcast to all)",
        reply_markup=reply_markup,
        parse_mode="Markdown"
    )
    return SELECTING_SERVER


async def manager_select_server(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle server selection."""
    query = update.callback_query
    await query.answer()

    server_data = query.data.split("_")[-1]
    
    if server_data == "all":
        # Store all server IDs and clear single channel data
        context.user_data['server_ids'] = [1, 2, 3]
        context.user_data['post_to_all'] = True
        # Remove server_id to ensure we're in "all" mode
        context.user_data.pop('server_id', None)
        logger.info(f"Selected: All channels (server_ids: {context.user_data['server_ids']})")
        await query.edit_message_text(
            "📸 **Upload Photo**\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "🌐 **Posting to:** All Channels\n\n"
            "Please upload the photo you want to post:",
            parse_mode="Markdown"
        )
    else:
        server_id = int(server_data)
        # Clear any "all" settings and set single channel
        context.user_data['server_id'] = server_id
        context.user_data['post_to_all'] = False
        # Remove server_ids if it exists to ensure single channel mode
        context.user_data.pop('server_ids', None)
        logger.info(f"Selected: Single channel (server_id: {server_id})")
        await query.edit_message_text(
            f"📸 **Upload Photo**\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"📺 **Channel:** {SERVER_NAMES[server_id - 1]}\n\n"
            "Please upload the photo you want to post:",
            parse_mode="Markdown"
        )
    
    return UPLOADING_PHOTO


async def manager_receive_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle photo upload."""
    if not update.message.photo:
        await update.message.reply_text(
            "⚠️ **Invalid Input**\n\n"
            "Please send a photo to continue.\n\n"
            "💬 Send `/cancel` to abort.",
            parse_mode="Markdown"
        )
        return UPLOADING_PHOTO

    # Get the largest photo
    photo = update.message.photo[-1]
    context.user_data['photo_file_id'] = photo.file_id

    post_to_all = context.user_data.get('post_to_all', False)
    if post_to_all:
        await update.message.reply_text(
            "✅ **Photo Received!**\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "📝 **Write Your Caption**\n\n"
            "🌐 This caption will be posted to **all channels**\n\n"
            "💡 *You can use emojis, formatting, and line breaks!*",
            parse_mode="Markdown"
        )
    else:
        server_name = SERVER_NAMES[context.user_data.get('server_id', 1) - 1]
        await update.message.reply_text(
            f"✅ **Photo Received!**\n"
            "━━━━━━━━━━━━━━━━━━━━━━\n\n"
            "📝 **Write Your Caption**\n\n"
            f"📺 **Channel:** {server_name}\n\n"
            "💡 *You can use emojis, formatting, and line breaks!*",
            parse_mode="Markdown"
        )
    return ENTERING_CAPTION


async def manager_receive_caption(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle caption input."""
    custom_caption = update.message.text
    context.user_data['custom_caption'] = custom_caption

    # Show date/time picker with "Now" button
    await show_date_time_picker(update, context)
    return SELECTING_DATE


async def show_date_time_picker(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show date/time picker with calendar and 'Now' button."""
    now = datetime.now(IST)
    current_date = context.user_data.get('selected_date', now.date())
    
    # Show calendar for current month
    await show_calendar(update, context, current_date.year, current_date.month)


async def show_calendar(update: Update, context: ContextTypes.DEFAULT_TYPE, year: int, month: int):
    """Show calendar for date selection."""
    import calendar
    
    # Get calendar for the month
    cal = calendar.monthcalendar(year, month)
    month_name = calendar.month_name[month]
    
    # Get pending posts to show conflicts
    post_to_all = context.user_data.get('post_to_all', False)
    if post_to_all:
        server_ids = context.user_data.get('server_ids', [1, 2, 3])
        all_posts = []
        for sid in server_ids:
            all_posts.extend(db.get_scheduled_posts(server_id=sid))
    else:
        server_id = context.user_data.get('server_id')
        all_posts = db.get_scheduled_posts(server_id=server_id) if server_id else []
    
    # Get dates with scheduled posts this month
    scheduled_dates = set()
    for post in all_posts:
        post_date = post['scheduled_time'].date()
        if post_date.year == year and post_date.month == month:
            scheduled_dates.add(post_date.day)
    
    # Create calendar keyboard
    keyboard = []
    
    # Month/Year navigation
    keyboard.append([
        InlineKeyboardButton("◀️ Prev", callback_data=f"date_prev_{year}_{month}"),
        InlineKeyboardButton(f"📅 {month_name} {year}", callback_data="date_nav"),
        InlineKeyboardButton("Next ▶️", callback_data=f"date_next_{year}_{month}")
    ])
    
    # Day names header (non-clickable)
    keyboard.append([
        InlineKeyboardButton("Mo", callback_data="date_header_ignore"),
        InlineKeyboardButton("Tu", callback_data="date_header_ignore"),
        InlineKeyboardButton("We", callback_data="date_header_ignore"),
        InlineKeyboardButton("Th", callback_data="date_header_ignore"),
        InlineKeyboardButton("Fr", callback_data="date_header_ignore"),
        InlineKeyboardButton("Sa", callback_data="date_header_ignore"),
        InlineKeyboardButton("Su", callback_data="date_header_ignore"),
    ])
    
    # Calendar days
    today = datetime.now(IST).date()
    for week in cal:
        row = []
        for day in week:
            if day == 0:
                row.append(InlineKeyboardButton(" ", callback_data="date_empty_ignore"))
            else:
                date_obj = datetime(year, month, day).date()
                if date_obj < today:
                    row.append(InlineKeyboardButton(" ", callback_data="date_past_ignore"))
                else:
                    # Mark dates with scheduled posts
                    if day in scheduled_dates:
                        button_text = f"📌{day}"
                    else:
                        button_text = str(day)
                    row.append(InlineKeyboardButton(button_text, callback_data=f"date_select_{year}_{month}_{day}"))
        keyboard.append(row)
    
    # Add info about scheduled posts
    if scheduled_dates:
        info_text = f"📌 = Has scheduled posts ({len(scheduled_dates)} date{'s' if len(scheduled_dates) != 1 else ''})"
    
    # Action buttons
    keyboard.append([
        InlineKeyboardButton("⚡ Post Immediately", callback_data="time_now"),
        InlineKeyboardButton("❌ Cancel", callback_data="manager_cancel_post")
    ])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    # Build beautiful calendar message
    calendar_message = "📅 **Schedule Your Post**\n"
    calendar_message += "━━━━━━━━━━━━━━━━━━━━━━\n\n"
    calendar_message += f"🗓️ **Select Date** (IST)\n"
    calendar_message += f"📅 {month_name} {year}\n\n"
    if scheduled_dates:
        calendar_message += f"📌 = Scheduled ({len(scheduled_dates)} date{'s' if len(scheduled_dates) != 1 else ''})\n\n"
    calendar_message += "━━━━━━━━━━━━━━━━━━━━━━\n"
    
    if update.callback_query:
        await update.callback_query.edit_message_text(
            calendar_message,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    else:
        await update.message.reply_text(
            calendar_message,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )


async def handle_date_navigation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle calendar navigation (prev/next month)."""
    query = update.callback_query
    await query.answer()
    
    try:
        parts = query.data.split("_")
        direction = parts[1]  # prev or next
        year = int(parts[2])
        month = int(parts[3])
        
        if direction == "prev":
            if month == 1:
                month = 12
                year -= 1
            else:
                month -= 1
        else:  # next
            if month == 12:
                month = 1
                year += 1
            else:
                month += 1
        
        await show_calendar(update, context, year, month)
        return SELECTING_DATE
    except Exception as e:
        logger.error(f"Error in handle_date_navigation: {e}", exc_info=True)
        await query.answer("❌ Error navigating calendar", show_alert=True)
        return SELECTING_DATE


async def handle_date_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle date selection and show time picker."""
    query = update.callback_query
    await query.answer()
    
    parts = query.data.split("_")
    year = int(parts[2])
    month = int(parts[3])
    day = int(parts[4])
    
    selected_date = datetime(year, month, day).date()
    context.user_data['selected_date'] = selected_date
    
    # Show time picker
    await show_time_picker(update, context)
    return SELECTING_TIME


async def show_time_picker(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show time picker for hour and minute selection."""
    selected_date = context.user_data.get('selected_date')
    
    # If no time selected yet, default to current IST time
    if 'selected_hour' not in context.user_data or 'selected_minute' not in context.user_data:
        now = datetime.now(IST)
        context.user_data['selected_hour'] = now.hour
        context.user_data['selected_minute'] = (now.minute // 15) * 15  # Round to nearest 15 minutes
    
    selected_hour = context.user_data.get('selected_hour', 12)
    selected_minute = context.user_data.get('selected_minute', 0)
    
    # Get scheduled posts for this date to show conflicts
    post_to_all = context.user_data.get('post_to_all', False)
    if post_to_all:
        server_ids = context.user_data.get('server_ids', [1, 2, 3])
        all_posts = []
        for sid in server_ids:
            all_posts.extend(db.get_scheduled_posts(server_id=sid))
    else:
        server_id = context.user_data.get('server_id')
        all_posts = db.get_scheduled_posts(server_id=server_id) if server_id else []
    
    # Filter posts for selected date
    date_posts = []
    for post in all_posts:
        post_date = post['scheduled_time'].date()
        if post_date == selected_date:
            date_posts.append(post)
    
    # Create time picker keyboard
    keyboard = []
    
    # Hour selection (0-23)
    hour_rows = []
    for hour in range(0, 24, 4):
        row = []
        for h in range(hour, min(hour + 4, 24)):
            label = f"{h:02d}"
            if h == selected_hour:
                label = f"•{h:02d}•"
            row.append(InlineKeyboardButton(label, callback_data=f"time_hour_{h}"))
        hour_rows.append(row)
    keyboard.extend(hour_rows)
    
    # Minute selection (0, 15, 30, 45)
    minute_row = []
    for minute in [0, 15, 30, 45]:
        label = f"{minute:02d}"
        if minute == selected_minute:
            label = f"•{minute:02d}•"
        minute_row.append(InlineKeyboardButton(label, callback_data=f"time_minute_{minute}"))
    keyboard.append(minute_row)
    
    # Action buttons
    keyboard.append([
        InlineKeyboardButton("✅ Confirm Time", callback_data="time_confirm"),
        InlineKeyboardButton("◀️ Back", callback_data="time_back_calendar")
    ])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    date_str = selected_date.strftime("%Y-%m-%d")
    date_display = selected_date.strftime("%B %d, %Y")
    time_str = f"{selected_hour:02d}:{selected_minute:02d}"
    
    # Get current IST time
    now = datetime.now(IST)
    current_time_str = now.strftime("%H:%M")
    current_date_str = now.strftime("%B %d, %Y")
    
    # Build beautiful time picker message with conflict info
    time_message = f"⏰ **Set Posting Time**\n"
    time_message += "━━━━━━━━━━━━━━━━━━━━━━\n\n"
    time_message += f"📅 **Date:** {date_display}\n"
    time_message += f"🕐 **Selected Time:** `{time_str}` IST\n"
    time_message += f"🕒 **Current Time:** `{current_time_str}` IST ({current_date_str})\n\n"
    
    if date_posts:
        time_message += "📌 **Already Scheduled Today:**\n"
        for post in sorted(date_posts, key=lambda x: x['scheduled_time']):
            post_time = post['scheduled_time'].strftime("%H:%M")
            server_name = SERVER_NAMES[post['server_id'] - 1]
            time_message += f"└─ `{post_time}` IST → {server_name}\n"
        time_message += "\n"
    time_message += "━━━━━━━━━━━━━━━━━━━━━━\n"
    
    if update.callback_query:
        await update.callback_query.edit_message_text(
            time_message,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    else:
        await update.message.reply_text(
            time_message,
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )


async def handle_time_hour(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle hour selection."""
    query = update.callback_query
    await query.answer()
    
    hour = int(query.data.split("_")[-1])
    context.user_data['selected_hour'] = hour
    
    await show_time_picker(update, context)
    return SELECTING_TIME


async def handle_time_minute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle minute selection."""
    query = update.callback_query
    await query.answer()
    
    minute = int(query.data.split("_")[-1])
    context.user_data['selected_minute'] = minute
    
    await show_time_picker(update, context)
    return SELECTING_TIME


async def handle_time_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle time confirmation and check for conflicts."""
    query = update.callback_query
    try:
        await query.answer()
        
        selected_date = context.user_data.get('selected_date')
        selected_hour = context.user_data.get('selected_hour', 12)
        selected_minute = context.user_data.get('selected_minute', 0)
        
        if not selected_date:
            await query.answer("❌ Error: Date not selected. Please go back and select a date.", show_alert=True)
            return SELECTING_TIME
        
        # Create datetime in IST
        # Combine date and time, then localize to IST
        naive_dt = datetime.combine(selected_date, datetime.min.time().replace(
            hour=selected_hour, minute=selected_minute
        ))
        scheduled_time = IST.localize(naive_dt)
        
        # Ensure we have a proper IST timezone-aware datetime
        if scheduled_time.tzinfo is None:
            scheduled_time = IST.localize(scheduled_time)
        elif scheduled_time.tzinfo != IST:
            scheduled_time = scheduled_time.astimezone(IST)
        
        # Check if time is in the past
        now = datetime.now(IST)
        if scheduled_time < now:
            time_past = (now - scheduled_time).total_seconds() / 60
            if time_past < 60:
                past_msg = f"{int(time_past)} minute{'s' if int(time_past) != 1 else ''} ago"
            elif time_past < 1440:
                past_msg = f"{int(time_past / 60)} hour{'s' if int(time_past / 60) != 1 else ''} ago"
            else:
                past_msg = f"{int(time_past / 1440)} day{'s' if int(time_past / 1440) != 1 else ''} ago"
            
            await query.answer(
                f"⚠️ **Invalid Time Selected**\n\n"
                f"❌ Selected time is in the past!\n\n"
                f"Selected: {scheduled_time.strftime('%B %d, %Y at %I:%M %p')} IST\n"
                f"Current: {now.strftime('%B %d, %Y at %I:%M %p')} IST\n"
                f"({past_msg})\n\n"
                f"💡 Please select a future time.",
                show_alert=True
            )
            await show_time_picker(update, context)
            return SELECTING_TIME
        
        # Check for conflicts
        post_to_all = context.user_data.get('post_to_all', False)
        
        if post_to_all:
            # Check conflicts for all servers
            server_ids = context.user_data.get('server_ids', [1, 2, 3])
            for server_id in server_ids:
                config = db.get_server_config(server_id)
                if not config:
                    continue
                    
                min_gap_minutes = config.get('min_time_gap_minutes', 30)
                scheduled_posts = db.get_scheduled_posts(server_id=server_id)
                
                for post in scheduled_posts:
                    existing_time = post['scheduled_time']
                    # Ensure both are timezone-aware
                    if existing_time.tzinfo is None:
                        existing_time = IST.localize(existing_time)
                    elif existing_time.tzinfo != scheduled_time.tzinfo:
                        existing_time = existing_time.astimezone(scheduled_time.tzinfo)
                    
                    time_diff = abs((scheduled_time - existing_time).total_seconds() / 60)
                    
                    # Use <= to catch exact matches (time_diff == 0)
                    if time_diff <= min_gap_minutes:
                        # Conflict found
                        next_available = existing_time + timedelta(minutes=min_gap_minutes + 1)
                        gap_remaining = min_gap_minutes - time_diff
                        
                        await query.answer(
                            f"⚠️ **Time Conflict Detected**\n\n"
                            f"❌ Slot busy on {SERVER_NAMES[server_id - 1]}!\n\n"
                            f"Selected: {scheduled_time.strftime('%B %d, %Y at %I:%M %p')} IST\n"
                            f"Existing: {existing_time.strftime('%B %d, %Y at %I:%M %p')} IST\n"
                            f"Gap: {int(time_diff)} min (required: {min_gap_minutes} min)\n\n"
                            f"✅ Next available: {next_available.strftime('%B %d, %Y at %I:%M %p')} IST",
                            show_alert=True
                        )
                        await show_time_picker(update, context)
                        return SELECTING_TIME
        else:
            # Check conflicts for single server
            server_id = context.user_data.get('server_id')
            if not server_id:
                await query.answer("❌ Error: Server not selected. Please try again.", show_alert=True)
                return SELECTING_TIME
                
            config = db.get_server_config(server_id)
            if not config:
                await query.answer("❌ Error: Server configuration not found.", show_alert=True)
                return SELECTING_TIME
                
            min_gap_minutes = config.get('min_time_gap_minutes', 30)
            
            # Get all scheduled posts for this server
            scheduled_posts = db.get_scheduled_posts(server_id=server_id)
            
            for post in scheduled_posts:
                existing_time = post['scheduled_time']
                # Ensure both are timezone-aware
                if existing_time.tzinfo is None:
                    existing_time = IST.localize(existing_time)
                elif existing_time.tzinfo != scheduled_time.tzinfo:
                    existing_time = existing_time.astimezone(scheduled_time.tzinfo)
                
                time_diff = abs((scheduled_time - existing_time).total_seconds() / 60)
                
                # Use <= to catch exact matches (time_diff == 0)
                if time_diff <= min_gap_minutes:
                    # Conflict found
                    next_available = existing_time + timedelta(minutes=min_gap_minutes + 1)
                    gap_remaining = min_gap_minutes - time_diff
                    
                    await query.answer(
                        f"⚠️ **Time Conflict Detected**\n\n"
                        f"❌ Slot busy!\n\n"
                        f"Selected: {scheduled_time.strftime('%B %d, %Y at %I:%M %p')} IST\n"
                        f"Existing: {existing_time.strftime('%B %d, %Y at %I:%M %p')} IST\n"
                        f"Gap: {int(time_diff)} min (required: {min_gap_minutes} min)\n\n"
                        f"✅ Next available: {next_available.strftime('%B %d, %Y at %I:%M %p')} IST",
                        show_alert=True
                    )
                    await show_time_picker(update, context)
                    return SELECTING_TIME
        
        # No conflict, save time
        context.user_data['scheduled_time'] = scheduled_time
        
        logger.info(f"Time confirmed: {scheduled_time.strftime('%Y-%m-%d %H:%M')} IST")
        
        # Show preview
        await show_preview(update, context)
        return CONFIRMING
        
    except Exception as e:
        logger.error(f"Error in handle_time_confirm: {e}", exc_info=True)
        await query.answer(f"❌ Error: {str(e)}", show_alert=True)
        return SELECTING_TIME


async def handle_time_now(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle 'Post Now' button."""
    query = update.callback_query
    await query.answer()
    
    scheduled_time = datetime.now(IST)
    
    # Check for conflicts even when posting "now"
    post_to_all = context.user_data.get('post_to_all', False)
    
    if post_to_all:
        # Check conflicts for all servers
        server_ids = context.user_data.get('server_ids', [1, 2, 3])
        for server_id in server_ids:
            config = db.get_server_config(server_id)
            if not config:
                continue
                
            min_gap_minutes = config.get('min_time_gap_minutes', 30)
            scheduled_posts = db.get_scheduled_posts(server_id=server_id)
            
            for post in scheduled_posts:
                existing_time = post['scheduled_time']
                # Ensure both are timezone-aware
                if existing_time.tzinfo is None:
                    existing_time = IST.localize(existing_time)
                elif existing_time.tzinfo != scheduled_time.tzinfo:
                    existing_time = existing_time.astimezone(scheduled_time.tzinfo)
                
                time_diff = abs((scheduled_time - existing_time).total_seconds() / 60)
                
                # Use <= to catch exact matches
                if time_diff <= min_gap_minutes:
                    next_available = existing_time + timedelta(minutes=min_gap_minutes + 1)
                    await query.answer(
                        f"⚠️ **Time Conflict Detected**\n\n"
                        f"❌ Slot busy on {SERVER_NAMES[server_id - 1]}!\n\n"
                        f"Selected: {scheduled_time.strftime('%B %d, %Y at %I:%M %p')} IST\n"
                        f"Existing: {existing_time.strftime('%B %d, %Y at %I:%M %p')} IST\n"
                        f"Gap: {int(time_diff)} min (required: {min_gap_minutes} min)\n\n"
                        f"✅ Next available: {next_available.strftime('%B %d, %Y at %I:%M %p')} IST",
                        show_alert=True
                    )
                    return SELECTING_TIME
    else:
        # Check conflicts for single server
        server_id = context.user_data.get('server_id')
        if server_id:
            config = db.get_server_config(server_id)
            if config:
                min_gap_minutes = config.get('min_time_gap_minutes', 30)
                scheduled_posts = db.get_scheduled_posts(server_id=server_id)
                
                for post in scheduled_posts:
                    existing_time = post['scheduled_time']
                    # Ensure both are timezone-aware
                    if existing_time.tzinfo is None:
                        existing_time = IST.localize(existing_time)
                    elif existing_time.tzinfo != scheduled_time.tzinfo:
                        existing_time = existing_time.astimezone(scheduled_time.tzinfo)
                    
                    time_diff = abs((scheduled_time - existing_time).total_seconds() / 60)
                    
                    # Use <= to catch exact matches
                    if time_diff <= min_gap_minutes:
                        next_available = existing_time + timedelta(minutes=min_gap_minutes + 1)
                        await query.answer(
                            f"⚠️ **Time Conflict Detected**\n\n"
                            f"❌ Slot busy!\n\n"
                            f"Selected: {scheduled_time.strftime('%B %d, %Y at %I:%M %p')} IST\n"
                            f"Existing: {existing_time.strftime('%B %d, %Y at %I:%M %p')} IST\n"
                            f"Gap: {int(time_diff)} min (required: {min_gap_minutes} min)\n\n"
                            f"✅ Next available: {next_available.strftime('%B %d, %Y at %I:%M %p')} IST",
                            show_alert=True
                        )
                        return SELECTING_TIME
    
    # No conflict, save time
    context.user_data['scheduled_time'] = scheduled_time
    
    # Show preview
    await show_preview(update, context)
    return CONFIRMING


async def handle_time_back_calendar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Go back to calendar."""
    query = update.callback_query
    await query.answer()
    
    now = datetime.now(IST)
    current_date = context.user_data.get('selected_date', now.date())
    await show_calendar(update, context, current_date.year, current_date.month)
    return SELECTING_DATE


async def handle_ignore_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle ignore callbacks (header, empty, past dates)."""
    query = update.callback_query
    await query.answer()  # Just acknowledge the click, do nothing
    return SELECTING_DATE


async def show_preview(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show preview of the post."""
    post_to_all = context.user_data.get('post_to_all', False)
    photo_file_id = context.user_data.get('photo_file_id')
    custom_caption = context.user_data.get('custom_caption')
    scheduled_time = context.user_data.get('scheduled_time')

    # Determine which server(s) to show preview for
    if post_to_all:
        # Use first server config for preview (all will have same buttons/footer)
        server_id = 1
        server_name = "All Channels"
    else:
        server_id = context.user_data.get('server_id')
        server_name = SERVER_NAMES[server_id - 1]

    config = db.get_server_config(server_id)
    footer_text = config.get('footer_text', '')
    
    # Combine caption and footer
    full_caption = custom_caption
    if footer_text:
        full_caption += f"\n\n{footer_text}"

    # Create inline keyboard with buttons
    keyboard = []
    if config.get('button1_text') and config.get('button1_url'):
        keyboard.append([InlineKeyboardButton(
            config['button1_text'],
            url=config['button1_url']
        )])
    if config.get('button2_text') and config.get('button2_url'):
        keyboard.append([InlineKeyboardButton(
            config['button2_text'],
            url=config['button2_url']
        )])

    reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None

    # Show confirmation buttons
    confirm_keyboard = [
        [
            InlineKeyboardButton("✅ Schedule Post", callback_data="manager_confirm"),
            InlineKeyboardButton("❌ Cancel", callback_data="manager_cancel_post")
        ],
    ]
    confirm_markup = InlineKeyboardMarkup(confirm_keyboard)

    # Get the chat to send messages to
    if update.callback_query:
        chat = update.callback_query.message.chat
        # Answer the callback first
        await update.callback_query.answer()
    else:
        chat = update.message.chat

    # Calculate time until posting
    now = datetime.now(IST)
    time_until = scheduled_time - now
    if time_until.total_seconds() < 0:
        time_info = "⚠️ Time has passed"
    elif time_until.days > 0:
        time_info = f"⏳ Scheduled in {time_until.days} day{'s' if time_until.days != 1 else ''}"
    elif time_until.seconds >= 3600:
        hours = time_until.seconds // 3600
        time_info = f"⏳ Scheduled in {hours} hour{'s' if hours != 1 else ''}"
    else:
        minutes = max(1, time_until.seconds // 60)
        time_info = f"⏳ Scheduled in {minutes} minute{'s' if minutes != 1 else ''}"
    
    # Build footer text separately (to avoid backslash in f-string)
    footer_display = ""
    if footer_text:
        footer_preview = footer_text[:40] + ('...' if len(footer_text) > 40 else '')
        footer_display = f"📎 **Footer:**\n└─ {footer_preview}\n\n"
    
    # Build beautiful confirmation message
    if post_to_all:
        server_list = "\n".join([f"   • {SERVER_NAMES[i-1]}" for i in context.user_data.get('server_ids', [1, 2, 3])])
        preview_text = (
            f"📋 **Post Preview**\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"🌐 **Destination:** All Channels\n"
            f"{server_list}\n\n"
            f"🕐 **Scheduled Time**\n"
            f"└─ `{scheduled_time.strftime('%B %d, %Y at %I:%M %p')}` IST\n"
            f"   {time_info}\n\n"
            f"💬 **Caption Preview**\n"
            f"└─ {custom_caption[:60]}{'...' if len(custom_caption) > 60 else ''}\n"
            f"{footer_display}"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"✅ **Ready to publish?**"
        )
    else:
        preview_text = (
            f"📋 **Post Preview**\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"📺 **Channel:** {server_name}\n\n"
            f"🕐 **Scheduled Time**\n"
            f"└─ `{scheduled_time.strftime('%B %d, %Y at %I:%M %p')}` IST\n"
            f"   {time_info}\n\n"
            f"💬 **Caption Preview**\n"
            f"└─ {custom_caption[:60]}{'...' if len(custom_caption) > 60 else ''}\n"
            f"{footer_display}"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"✅ **Ready to publish?**"
        )
    
    # Show confirmation message (disable link previews)
    await chat.send_message(
        preview_text,
        reply_markup=confirm_markup,
        parse_mode="Markdown",
        disable_web_page_preview=True
    )


async def manager_confirm_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Confirm and schedule the post."""
    query = update.callback_query
    await query.answer()

    manager_id = context.user_data.get('manager_id')
    manager_name = context.user_data.get('manager_name')
    photo_file_id = context.user_data.get('photo_file_id')
    custom_caption = context.user_data.get('custom_caption')
    scheduled_time = context.user_data.get('scheduled_time')
    post_to_all = context.user_data.get('post_to_all', False)

    from scheduler import schedule_post_job
    bot = context.bot

    if post_to_all:
        # Post to all channels
        server_ids = context.user_data.get('server_ids', [1, 2, 3])
        post_ids = []
        
        logger.info(f"Posting to all channels: {server_ids}")
        
        for server_id in server_ids:
            # Schedule the post in database
            post_id = db.schedule_post(
                manager_id=manager_id,
                manager_name=manager_name,
                server_id=server_id,
                photo_file_id=photo_file_id,
                custom_caption=custom_caption,
                scheduled_time=scheduled_time
            )
            post_ids.append(post_id)
            
            # Schedule the post in the scheduler
            schedule_post_job(bot, post_id, scheduled_time)
        
        server_names = ", ".join([SERVER_NAMES[sid-1] for sid in server_ids])
        await query.edit_message_text(
            f"🎉 **Successfully Scheduled!**\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"🌐 **Posted to:** All Channels\n"
            f"└─ {server_names}\n\n"
            f"🕐 **Schedule Time**\n"
            f"└─ `{scheduled_time.strftime('%B %d, %Y at %I:%M %p')}` IST\n\n"
            f"📋 **Post IDs:** `{', '.join(map(str, post_ids))}`\n\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"💡 Use `/pending` to manage your posts",
            parse_mode="Markdown"
        )
    else:
        # Post to single channel
        server_id = context.user_data.get('server_id')
        
        if not server_id:
            await query.answer("❌ Error: Server ID not found. Please try again.", show_alert=True)
            return ConversationHandler.END
        
        logger.info(f"Posting to single channel: Server {server_id}")
        
        # Schedule the post in database
        post_id = db.schedule_post(
            manager_id=manager_id,
            manager_name=manager_name,
            server_id=server_id,
            photo_file_id=photo_file_id,
            custom_caption=custom_caption,
            scheduled_time=scheduled_time
        )

        # Schedule the post in the scheduler
        schedule_post_job(bot, post_id, scheduled_time)

        await query.edit_message_text(
            f"🎉 **Successfully Scheduled!**\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"📺 **Channel:** {SERVER_NAMES[server_id - 1]}\n\n"
            f"🕐 **Schedule Time**\n"
            f"└─ `{scheduled_time.strftime('%B %d, %Y at %I:%M %p')}` IST\n\n"
            f"📋 **Post ID:** `{post_id}`\n\n"
            f"━━━━━━━━━━━━━━━━━━━━━━\n"
            f"💡 Use `/pending` to manage your posts",
            parse_mode="Markdown"
        )

    # Clear user data
    context.user_data.clear()
    return ConversationHandler.END


async def manager_cancel_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel the post."""
    query = update.callback_query
    await query.answer()

    await query.edit_message_text(
        "❌ **Post Cancelled**\n\n"
        "No post was scheduled.\n"
        "Use `/post` to start over.",
        parse_mode="Markdown"
    )
    context.user_data.clear()
    return ConversationHandler.END


async def manager_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancel manager workflow."""
    await update.message.reply_text(
        "❌ **Operation Cancelled**\n\n"
        "No changes were made.\n"
        "Use `/post` to start over.",
        parse_mode="Markdown"
    )
    context.user_data.clear()
    return ConversationHandler.END
