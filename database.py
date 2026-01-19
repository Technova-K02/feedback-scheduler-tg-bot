"""Database models and operations using MongoDB."""
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
from datetime import datetime
from typing import List, Optional, Dict
import pytz
from bson import ObjectId
from config import TIMEZONE, MONGODB_URI, DATABASE_NAME

IST = pytz.timezone(TIMEZONE)


class Database:
    def __init__(self, mongodb_uri: str = None, db_name: str = None):
        """Initialize MongoDB connection."""
        self.mongodb_uri = mongodb_uri or MONGODB_URI
        self.db_name = db_name or DATABASE_NAME
        
        try:
            self.client = MongoClient(self.mongodb_uri)
            # Test connection
            self.client.admin.command('ping')
            self.db = self.client[self.db_name]
            
            # Get collections
            self.server_configs = self.db.server_configs
            self.scheduled_posts = self.db.scheduled_posts
            self.post_logs = self.db.post_logs
            self.counters = self.db.counters
            
            self.init_database()
        except ConnectionFailure:
            raise ConnectionError(f"Failed to connect to MongoDB at {self.mongodb_uri}")

    def get_next_sequence(self, sequence_name: str) -> int:
        """Get next sequence number for auto-incrementing IDs."""
        result = self.counters.find_one_and_update(
            {"_id": sequence_name},
            {"$inc": {"seq": 1}},
            upsert=True,
            return_document=True
        )
        return result["seq"]

    def init_database(self):
        """Initialize database collections and indexes."""
        # Create indexes
        self.server_configs.create_index("server_id", unique=True)
        self.scheduled_posts.create_index("scheduled_time")
        self.scheduled_posts.create_index("manager_id")
        self.scheduled_posts.create_index("server_id")
        self.post_logs.create_index("posted_at")
        self.post_logs.create_index("manager_id")
        self.post_logs.create_index("server_id")

        # Initialize default server configs if they don't exist
        self.init_default_configs()

    def init_default_configs(self):
        """Initialize default server configurations."""
        from config import SERVER_NAMES, CHANNEL_IDS

        # Ensure we have channel IDs (use placeholder if not set)
        channel_ids = CHANNEL_IDS if CHANNEL_IDS else ["", "", ""]

        for i, server_name in enumerate(SERVER_NAMES, 1):
            existing = self.server_configs.find_one({"server_id": i})
            if not existing:
                channel_id = channel_ids[i - 1] if i <= len(channel_ids) else ""
                # Ensure channel_id has @ prefix if it's a username
                if channel_id and not channel_id.startswith('@') and not channel_id.startswith('-'):
                    channel_id = f"@{channel_id}"
                self.server_configs.insert_one({
                    "server_id": i,
                    "server_name": server_name,
                    "channel_id": channel_id,
                    "footer_text": "",
                    "button1_text": "",
                    "button1_url": "",
                    "button2_text": "",
                    "button2_url": "",
                    "min_time_gap_minutes": 30
                })

    def get_server_config(self, server_id: int) -> Optional[Dict]:
        """Get server configuration."""
        config = self.server_configs.find_one({"server_id": server_id})
        if config:
            # Convert ObjectId to string for JSON serialization
            config.pop("_id", None)
            return config
        return None

    def update_server_config(self, server_id: int, **kwargs):
        """Update server configuration."""
        allowed_fields = [
            'footer_text', 'button1_text', 'button1_url', 'button2_text', 
            'button2_url', 'min_time_gap_minutes', 'channel_id'
        ]
        
        updates = {k: v for k, v in kwargs.items() if k in allowed_fields}
        if not updates:
            return

        self.server_configs.update_one(
            {"server_id": server_id},
            {"$set": updates}
        )

    def schedule_post(self, manager_id: int, manager_name: str, server_id: int, 
                     photo_file_id: str, custom_caption: str, scheduled_time: datetime) -> int:
        """Schedule a new post."""
        # Convert scheduled_time to UTC for storage
        if scheduled_time.tzinfo is None:
            scheduled_time = IST.localize(scheduled_time)
        scheduled_time_utc = scheduled_time.astimezone(pytz.UTC)

        # Get next post_id
        post_id = self.get_next_sequence("post_id")
        
        post_doc = {
            "post_id": post_id,
            "manager_id": manager_id,
            "manager_name": manager_name,
            "server_id": server_id,
            "photo_file_id": photo_file_id,
            "custom_caption": custom_caption,
            "scheduled_time": scheduled_time_utc,
            "created_at": datetime.now(pytz.UTC)
        }
        
        self.scheduled_posts.insert_one(post_doc)
        return post_id

    def get_scheduled_posts(self, manager_id: Optional[int] = None, 
                           server_id: Optional[int] = None) -> List[Dict]:
        """Get scheduled posts, optionally filtered by manager or server."""
        query = {}
        
        if manager_id:
            query["manager_id"] = manager_id
        
        if server_id:
            query["server_id"] = server_id

        posts = list(self.scheduled_posts.find(query).sort("scheduled_time", 1))
        
        result = []
        for post in posts:
            post_dict = {k: v for k, v in post.items() if k != "_id"}
            # Convert UTC back to IST for display
            if isinstance(post_dict['scheduled_time'], datetime):
                scheduled_time = post_dict['scheduled_time']
                # Ensure the datetime from MongoDB is treated as UTC
                if scheduled_time.tzinfo is None:
                    # MongoDB returns naive datetime as UTC
                    scheduled_time = pytz.UTC.localize(scheduled_time)
                elif scheduled_time.tzinfo != pytz.UTC:
                    # If it has timezone info, convert to UTC first
                    scheduled_time = scheduled_time.astimezone(pytz.UTC)
                # Now convert UTC to IST
                scheduled_time_ist = scheduled_time.astimezone(IST)
                post_dict['scheduled_time'] = scheduled_time_ist
            result.append(post_dict)

        return result

    def get_pending_posts(self) -> List[Dict]:
        """Get all pending posts (scheduled for future)."""
        now_ist = datetime.now(IST)
        now_utc = now_ist.astimezone(pytz.UTC)
        
        posts = list(self.scheduled_posts.find({
            "scheduled_time": {"$gt": now_utc}
        }).sort("scheduled_time", 1))
        
        result = []
        for post in posts:
            post_dict = {k: v for k, v in post.items() if k != "_id"}
            # Convert UTC back to IST for display
            if isinstance(post_dict['scheduled_time'], datetime):
                scheduled_time = post_dict['scheduled_time']
                # Ensure the datetime from MongoDB is treated as UTC
                if scheduled_time.tzinfo is None:
                    # MongoDB returns naive datetime as UTC
                    scheduled_time = pytz.UTC.localize(scheduled_time)
                elif scheduled_time.tzinfo != pytz.UTC:
                    # If it has timezone info, convert to UTC first
                    scheduled_time = scheduled_time.astimezone(pytz.UTC)
                # Now convert UTC to IST
                scheduled_time_ist = scheduled_time.astimezone(IST)
                post_dict['scheduled_time'] = scheduled_time_ist
            result.append(post_dict)

        return result

    def delete_scheduled_post(self, post_id: int) -> bool:
        """Delete a scheduled post."""
        result = self.scheduled_posts.delete_one({"post_id": post_id})
        return result.deleted_count > 0

    def get_posts_to_publish(self) -> List[Dict]:
        """Get posts that should be published now."""
        now_utc = datetime.now(pytz.UTC)
        
        # Find posts where scheduled_time <= now
        posts = list(self.scheduled_posts.find({
            "scheduled_time": {"$lte": now_utc}
        }))
        
        result = []
        for post in posts:
            post_dict = {k: v for k, v in post.items() if k != "_id"}
            
            # Get server config and join
            server_id = post_dict['server_id']
            config = self.get_server_config(server_id)
            
            if config:
                post_dict['channel_id'] = config['channel_id']
                post_dict['footer_text'] = config.get('footer_text', '')
                post_dict['button1_text'] = config.get('button1_text', '')
                post_dict['button1_url'] = config.get('button1_url', '')
                post_dict['button2_text'] = config.get('button2_text', '')
                post_dict['button2_url'] = config.get('button2_url', '')
            
            result.append(post_dict)

        return result

    def log_post(self, post_id: int, manager_id: int, manager_name: str, server_id: int):
        """Log a published post."""
        log_doc = {
            "post_id": post_id,
            "manager_id": manager_id,
            "manager_name": manager_name,
            "server_id": server_id,
            "posted_at": datetime.now(pytz.UTC)
        }
        
        self.post_logs.insert_one(log_doc)

    def get_analytics(self, start_date: Optional[datetime] = None, 
                     end_date: Optional[datetime] = None) -> Dict:
        """Get analytics data."""
        query = {}
        
        if start_date:
            if start_date.tzinfo is None:
                start_date = IST.localize(start_date)
            start_date_utc = start_date.astimezone(pytz.UTC)
            query["posted_at"] = {"$gte": start_date_utc}
        
        if end_date:
            if end_date.tzinfo is None:
                end_date = IST.localize(end_date)
            end_date_utc = end_date.astimezone(pytz.UTC)
            if "posted_at" in query:
                query["posted_at"]["$lte"] = end_date_utc
            else:
                query["posted_at"] = {"$lte": end_date_utc}

        # Aggregate to get counts by manager and server
        pipeline = [
            {"$match": query},
            {
                "$group": {
                    "_id": {
                        "manager_name": "$manager_name",
                        "server_id": "$server_id"
                    },
                    "count": {"$sum": 1}
                }
            }
        ]
        
        results = list(self.post_logs.aggregate(pipeline))
        
        analytics = {}
        for result in results:
            manager_name = result["_id"]["manager_name"]
            server_id = result["_id"]["server_id"]
            count = result["count"]

            if manager_name not in analytics:
                analytics[manager_name] = {}

            analytics[manager_name][server_id] = count

        return analytics

    def close(self):
        """Close database connection."""
        if self.client:
            self.client.close()
