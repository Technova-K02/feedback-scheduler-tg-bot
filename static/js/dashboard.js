// Global variables
let currentServerId = 1;

// Initialize dashboard
document.addEventListener('DOMContentLoaded', () => {
    loadStats();
    loadPage('dashboard');
    
    // Set up navigation
    document.querySelectorAll('.nav-link[data-page]').forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const page = link.dataset.page;
            if (page !== 'logout') {
                loadPage(page);
            }
        });
    });
    
    // Set analytics date to today
    const today = new Date().toISOString().split('T')[0];
    document.getElementById('analytics-date').value = today;
});

// Page navigation
function loadPage(pageName) {
    // Hide all pages
    document.querySelectorAll('.page').forEach(page => {
        page.classList.remove('active');
    });
    
    // Show selected page
    const page = document.getElementById(`${pageName}-page`);
    if (page) {
        page.classList.add('active');
    }
    
    // Update nav links
    document.querySelectorAll('.nav-link').forEach(link => {
        link.classList.remove('active');
    });
    document.querySelectorAll(`.nav-link[data-page="${pageName}"]`).forEach(link => {
        link.classList.add('active');
    });
    
    // Load page-specific content
    switch(pageName) {
        case 'dashboard':
            loadStats();
            break;
        case 'config':
            loadServerConfig(currentServerId);
            break;
        case 'analytics':
            loadAnalytics();
            break;
        case 'posts':
            loadPosts();
            break;
    }
}

// Load dashboard stats
async function loadStats() {
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();
        
        document.getElementById('pending-count').textContent = data.pending_posts;
        document.getElementById('today-count').textContent = data.today_posts;
        document.getElementById('week-count').textContent = data.week_posts;
        document.getElementById('today-total').textContent = data.today_total;
    } catch (error) {
        showNotification('Error loading stats', 'error');
    }
}

// Load server configuration
async function loadServerConfig(serverId) {
    currentServerId = serverId;
    
    // Update active tab
    document.querySelectorAll('.tab-btn').forEach((btn, index) => {
        if (index + 1 === serverId) {
            btn.classList.add('active');
        } else {
            btn.classList.remove('active');
        }
    });
    
    try {
        const response = await fetch(`/api/config/${serverId}`);
        const config = await response.json();
        
        const content = document.getElementById('config-content');
        content.innerHTML = `
            <form class="config-form" onsubmit="saveConfig(event, ${serverId})">
                <div class="config-section">
                    <h3>📝 Footer Text</h3>
                    <textarea 
                        name="footer_text" 
                        rows="3" 
                        placeholder="Enter footer text that will be appended to all posts"
                    >${config.footer_text || ''}</textarea>
                </div>
                
                <div class="config-section">
                    <h3>🔘 Button 1</h3>
                    <div class="form-group">
                        <label>Button Text</label>
                        <input 
                            type="text" 
                            name="button1_text" 
                            placeholder="e.g., Visit Website"
                            value="${config.button1_text || ''}"
                        >
                    </div>
                    <div class="form-group">
                        <label>Button URL</label>
                        <input 
                            type="url" 
                            name="button1_url" 
                            placeholder="https://example.com"
                            value="${config.button1_url || ''}"
                        >
                    </div>
                </div>
                
                <div class="config-section">
                    <h3>🔘 Button 2</h3>
                    <div class="form-group">
                        <label>Button Text</label>
                        <input 
                            type="text" 
                            name="button2_text" 
                            placeholder="e.g., View Channel"
                            value="${config.button2_text || ''}"
                        >
                    </div>
                    <div class="form-group">
                        <label>Button URL</label>
                        <input 
                            type="url" 
                            name="button2_url" 
                            placeholder="https://example.com"
                            value="${config.button2_url || ''}"
                        >
                    </div>
                </div>
                
                <div class="config-section">
                    <h3>⏱️ Time Gap Settings</h3>
                    <div class="form-group">
                        <label>Minimum Time Gap (minutes)</label>
                        <input 
                            type="number" 
                            name="min_time_gap_minutes" 
                            min="1"
                            placeholder="30"
                            value="${config.min_time_gap_minutes || 30}"
                        >
                        <small>Minimum time in minutes between posts on this server</small>
                    </div>
                </div>
                
                <div class="config-section">
                    <h3>📺 Channel ID</h3>
                    <div class="form-group">
                        <label>Channel ID</label>
                        <input 
                            type="text" 
                            name="channel_id" 
                            placeholder="@channelname or -1001234567890"
                            value="${config.channel_id || ''}"
                        >
                        <small>Telegram channel ID where posts will be published</small>
                    </div>
                </div>
                
                <button type="submit" class="btn btn-primary">💾 Save Configuration</button>
            </form>
        `;
    } catch (error) {
        document.getElementById('config-content').innerHTML = 
            '<p class="placeholder-text">Error loading configuration</p>';
    }
}

// Save configuration
async function saveConfig(event, serverId) {
    event.preventDefault();
    
    const formData = new FormData(event.target);
    const data = {};
    
    for (const [key, value] of formData.entries()) {
        if (key === 'min_time_gap_minutes') {
            data[key] = parseInt(value);
        } else {
            data[key] = value;
        }
    }
    
    try {
        const response = await fetch(`/api/config/${serverId}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            showNotification('Configuration saved successfully!', 'success');
        } else {
            showNotification(result.error || 'Error saving configuration', 'error');
        }
    } catch (error) {
        showNotification('Error saving configuration', 'error');
    }
}

// Load analytics
async function loadAnalytics() {
    const date = document.getElementById('analytics-date').value;
    const content = document.getElementById('analytics-content');
    content.innerHTML = '<div class="loading">Loading analytics...</div>';
    
    try {
        const response = await fetch(`/api/analytics?date=${date}`);
        const data = await response.json();
        
        let html = `
            <div class="analytics-header">
                <h2>📊 Daily Analytics Report</h2>
                <p>Date: ${data.date_display}</p>
            </div>
        `;
        
        if (Object.keys(data.analytics).length === 0) {
            html += '<p class="placeholder-text">No posts found for this date.</p>';
        } else {
            for (const [managerName, managerData] of Object.entries(data.analytics)) {
                html += `
                    <div class="manager-section">
                        <h3>👤 ${managerName} (Total: ${managerData.total})</h3>
                        <div class="server-stats">
                `;
                
                for (const [serverName, count] of Object.entries(managerData.servers)) {
                    html += `
                        <div class="server-stat">
                            <div class="server-stat-label">${serverName}</div>
                            <div class="server-stat-value">${count}</div>
                        </div>
                    `;
                }
                
                html += '</div></div>';
            }
            
            html += `
                <div class="analytics-total">
                    <h3>📈 Grand Total</h3>
                    <p style="font-size: 24px; font-weight: bold;">${data.total} posts</p>
                </div>
            `;
        }
        
        content.innerHTML = html;
    } catch (error) {
        content.innerHTML = '<p class="placeholder-text">Error loading analytics</p>';
    }
}

// Load scheduled posts
async function loadPosts() {
    const content = document.getElementById('posts-content');
    content.innerHTML = '<div class="loading">Loading posts...</div>';
    
    try {
        const response = await fetch('/api/posts');
        const data = await response.json();
        
        if (data.posts.length === 0) {
            content.innerHTML = '<p class="placeholder-text">No scheduled posts found.</p>';
            return;
        }
        
        let html = `
            <table class="posts-table">
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Manager</th>
                        <th>Server</th>
                        <th>Scheduled Time</th>
                        <th>Caption Preview</th>
                    </tr>
                </thead>
                <tbody>
        `;
        
        data.posts.forEach(post => {
            html += `
                <tr>
                    <td>#${post.post_id}</td>
                    <td>${post.manager_name}</td>
                    <td><span class="badge badge-primary">${post.server_name}</span></td>
                    <td>${post.scheduled_time_display}</td>
                    <td>${post.caption_preview}</td>
                </tr>
            `;
        });
        
        html += '</tbody></table>';
        content.innerHTML = html;
    } catch (error) {
        content.innerHTML = '<p class="placeholder-text">Error loading posts</p>';
    }
}

// Show notification
function showNotification(message, type = 'success') {
    const notification = document.getElementById('notification');
    notification.textContent = message;
    notification.className = `notification ${type} show`;
    
    setTimeout(() => {
        notification.classList.remove('show');
    }, 3000);
}
