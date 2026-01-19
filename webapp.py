"""Web Dashboard for Admin Panel."""
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from functools import wraps
import os
from dotenv import load_dotenv
from database import Database
from config import ADMIN_ID, SERVER_NAMES
from datetime import datetime, timedelta
import pytz

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'your-secret-key-change-this-in-production')
app.config['SESSION_COOKIE_SECURE'] = False  # Set to True in production with HTTPS
app.config['SESSION_COOKIE_HTTPONLY'] = True

db = Database()
IST = pytz.timezone('Asia/Kolkata')

# Authentication decorator
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_logged_in' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    """Home page - redirect to login or dashboard."""
    if 'admin_logged_in' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Admin login page."""
    if request.method == 'POST':
        data = request.get_json()
        telegram_id = data.get('telegram_id')
        
        if telegram_id and str(telegram_id) == str(ADMIN_ID):
            session['admin_logged_in'] = True
            session['admin_id'] = telegram_id
            return jsonify({'success': True, 'redirect': url_for('dashboard')})
        else:
            return jsonify({'success': False, 'error': 'Invalid admin ID'}), 401
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """Logout admin."""
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    """Main dashboard page."""
    if 'admin_logged_in' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html', server_names=SERVER_NAMES)

# API Routes

@app.route('/api/config/<int:server_id>', methods=['GET'])
@admin_required
def get_server_config(server_id):
    """Get server configuration."""
    config = db.get_server_config(server_id)
    if not config:
        return jsonify({'error': 'Server not found'}), 404
    return jsonify(config)

@app.route('/api/config/<int:server_id>', methods=['POST'])
@admin_required
def update_server_config(server_id):
    """Update server configuration."""
    data = request.get_json()
    
    allowed_fields = {
        'footer_text', 'button1_text', 'button1_url', 
        'button2_text', 'button2_url', 'min_time_gap_minutes', 'channel_id'
    }
    
    updates = {k: v for k, v in data.items() if k in allowed_fields}
    
    if updates:
        db.update_server_config(server_id, **updates)
        return jsonify({'success': True, 'message': 'Configuration updated successfully'})
    
    return jsonify({'error': 'No valid fields to update'}), 400

@app.route('/api/analytics', methods=['GET'])
@admin_required
def get_analytics():
    """Get analytics data."""
    # Get date range (default to today)
    date_str = request.args.get('date', None)
    if date_str:
        try:
            target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            target_date = datetime.now(IST).date()
    else:
        target_date = datetime.now(IST).date()
    
    # Get analytics for the date
    analytics = db.get_analytics(start_date=target_date, end_date=target_date)
    
    # Format analytics
    result = {
        'date': target_date.strftime('%Y-%m-%d'),
        'date_display': target_date.strftime('%B %d, %Y'),
        'analytics': {},
        'total': 0
    }
    
    total_all = 0
    for manager_name, servers in analytics.items():
        manager_total = sum(servers.values())
        total_all += manager_total
        result['analytics'][manager_name] = {
            'total': manager_total,
            'servers': {}
        }
        for server_id in sorted(servers.keys()):
            count = servers[server_id]
            server_name = SERVER_NAMES[server_id - 1]
            result['analytics'][manager_name]['servers'][server_name] = count
    
    result['total'] = total_all
    return jsonify(result)

@app.route('/api/posts', methods=['GET'])
@admin_required
def get_posts():
    """Get all scheduled posts."""
    posts = db.get_scheduled_posts()
    
    # Format posts for display
    formatted_posts = []
    for post in posts:
        scheduled_time = post['scheduled_time']
        formatted_posts.append({
            'post_id': post['post_id'],
            'manager_name': post['manager_name'],
            'server_id': post['server_id'],
            'server_name': SERVER_NAMES[post['server_id'] - 1],
            'scheduled_time': scheduled_time.strftime('%Y-%m-%d %H:%M:%S'),
            'scheduled_time_display': scheduled_time.strftime('%B %d, %Y at %I:%M %p IST'),
            'caption_preview': post['custom_caption'][:50] + '...' if len(post['custom_caption']) > 50 else post['custom_caption']
        })
    
    # Sort by scheduled time
    formatted_posts.sort(key=lambda x: x['scheduled_time'])
    return jsonify({'posts': formatted_posts})

@app.route('/api/stats', methods=['GET'])
@admin_required
def get_stats():
    """Get dashboard statistics."""
    now = datetime.now(IST)
    
    # Get all scheduled posts
    all_posts = db.get_scheduled_posts()
    
    # Count pending posts
    pending_count = len([p for p in all_posts if p['scheduled_time'] > now])
    
    # Count posts today
    today = now.date()
    today_posts = len([p for p in all_posts if p['scheduled_time'].date() == today])
    
    # Count posts this week
    week_start = today - timedelta(days=today.weekday())
    week_posts = len([p for p in all_posts if p['scheduled_time'].date() >= week_start])
    
    # Get today's analytics
    analytics = db.get_analytics(start_date=today, end_date=today)
    today_total = sum(sum(servers.values()) for servers in analytics.values())
    
    return jsonify({
        'pending_posts': pending_count,
        'today_posts': today_posts,
        'week_posts': week_posts,
        'today_total': today_total
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
