# Web Dashboard for Admin Panel

A beautiful web-based admin dashboard for managing the Telegram Feedback Scheduling Bot.

## Features

✨ **Modern Dashboard UI**
- Clean, responsive design
- Real-time statistics
- Beautiful color scheme

📊 **Dashboard Overview**
- Pending posts count
- Posts today/week statistics
- Quick access to all features

⚙️ **Server Configuration**
- Configure all 3 servers (Channel1, Channel2, Channel3)
- Set footer text
- Configure button labels and URLs
- Set minimum time gap between posts
- Update channel IDs

📈 **Analytics Dashboard**
- View daily analytics reports
- Posts per manager per server
- Grand total statistics
- Date selector for historical data

📋 **Scheduled Posts**
- View all scheduled posts
- See manager, server, and scheduled time
- Post preview with captions

## Setup

1. **Install Dependencies**
```bash
pip install -r requirements.txt
```

2. **Configure Environment**
Add to your `.env` file:
```env
SECRET_KEY=your-secret-key-change-this-in-production
```

Generate a secret key:
```python
import secrets
print(secrets.token_hex(32))
```

3. **Run the Web App**
```bash
python webapp.py
```

4. **Access Dashboard**
Open your browser and navigate to:
```
http://localhost:5000
```

## Usage

### Login
1. Enter your Admin Telegram User ID
2. Click "Login"
3. You'll be redirected to the dashboard

### Dashboard
- View real-time statistics
- Quick access buttons to all features

### Configuration
1. Click "⚙️ Configuration" in the navigation
2. Select a server tab (Channel1, Channel2, or Channel3)
3. Edit the configuration fields
4. Click "💾 Save Configuration"

### Analytics
1. Click "📈 Analytics" in the navigation
2. Select a date using the date picker
3. Click "Load" to view analytics for that date
4. View posts per manager per server

### Scheduled Posts
1. Click "📋 Scheduled Posts" in the navigation
2. View all scheduled posts in a table
3. Click "Refresh" to reload the list

## Architecture

- **Backend**: Flask (Python)
- **Frontend**: HTML/CSS/JavaScript
- **Database**: MongoDB (shared with Telegram bot)
- **Authentication**: Session-based (Telegram Admin ID)

## Security Notes

⚠️ **Important**:
- Change `SECRET_KEY` in production
- Use HTTPS in production (`SESSION_COOKIE_SECURE = True`)
- The web app runs separately from the Telegram bot
- Both can run simultaneously

## Integration with Telegram Bot

The web dashboard and Telegram bot share the same MongoDB database:
- ✅ Server configurations are synced
- ✅ Analytics are shared
- ✅ Scheduled posts are visible in both

The Telegram bot (`bot.py`) continues to work as before:
- Managers use `/post` command in Telegram
- Admin can use either:
  - Telegram: `/admin` command
  - Web Dashboard: http://localhost:5000

## Troubleshooting

**Port Already in Use**:
```bash
# Change port in webapp.py
app.run(debug=True, host='0.0.0.0', port=5001)
```

**Login Not Working**:
- Verify your `ADMIN_ID` in `.env` matches your Telegram User ID
- Check that `SECRET_KEY` is set in `.env`

**Database Connection**:
- Ensure MongoDB is running
- Verify `MONGODB_URI` in `.env` is correct

## Production Deployment

For production deployment:

1. **Set Environment Variables**:
```env
SECRET_KEY=your-production-secret-key
FLASK_ENV=production
```

2. **Use Production WSGI Server**:
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 webapp:app
```

3. **Enable HTTPS**:
- Update `SESSION_COOKIE_SECURE = True` in `webapp.py`
- Use a reverse proxy (nginx) with SSL certificate

4. **Security Headers**:
Consider adding security headers and rate limiting for production use.
