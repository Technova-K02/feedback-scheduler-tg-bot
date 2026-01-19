"""Script to fix channel IDs in the database by adding @ prefix if missing."""
from database import Database
from config import CHANNEL_IDS

def fix_channel_ids():
    """Fix channel IDs in database by adding @ prefix if missing."""
    db = Database()
    
    print("Checking and fixing channel IDs...")
    
    for server_id in [1, 2, 3]:
        config = db.get_server_config(server_id)
        if config:
            channel_id = config.get('channel_id', '')
            original_channel_id = channel_id
            
            # Fix channel_id format
            if channel_id:
                # If it doesn't start with @ or -, add @
                if not channel_id.startswith('@') and not channel_id.startswith('-'):
                    channel_id = f"@{channel_id}"
                    
                    # Update in database directly (channel_id is now allowed)
                    db.server_configs.update_one(
                        {"server_id": server_id},
                        {"$set": {"channel_id": channel_id}}
                    )
                    print(f"Server {server_id}: Fixed '{original_channel_id}' → '{channel_id}'")
                else:
                    print(f"Server {server_id}: Channel ID '{channel_id}' is already correct")
            else:
                # Try to get from config
                if server_id <= len(CHANNEL_IDS):
                    channel_id = CHANNEL_IDS[server_id - 1]
                    if channel_id and not channel_id.startswith('@') and not channel_id.startswith('-'):
                        channel_id = f"@{channel_id}"
                    db.server_configs.update_one(
                        {"server_id": server_id},
                        {"$set": {"channel_id": channel_id}}
                    )
                    print(f"Server {server_id}: Set channel ID to '{channel_id}' from config")
                else:
                    print(f"Server {server_id}: No channel ID found")
    
    print("\nDone! Please verify:")
    print("1. Channel IDs are correct (should start with @ or -)")
    print("2. Bot is added as Admin to all channels")
    print("3. Bot has permission to post messages")

if __name__ == "__main__":
    fix_channel_ids()
