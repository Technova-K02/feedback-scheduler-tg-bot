"""Script to verify bot setup and configuration."""
import os
from dotenv import load_dotenv

load_dotenv()

def verify_config():
    """Verify that all required configuration is present."""
    errors = []
    warnings = []

    # Check MongoDB connection
    mongodb_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
    try:
        from pymongo import MongoClient
        from pymongo.errors import ConnectionFailure
        client = MongoClient(mongodb_uri, serverSelectionTimeoutMS=5000)
        client.admin.command('ping')
        client.close()
        print("✅ MongoDB connection successful")
    except ImportError:
        errors.append("❌ pymongo is not installed. Run: pip install pymongo")
    except ConnectionFailure:
        warnings.append(f"⚠️  Cannot connect to MongoDB at {mongodb_uri}. Ensure MongoDB is running.")
    except Exception as e:
        warnings.append(f"⚠️  MongoDB connection issue: {str(e)}")

    # Check BOT_TOKEN
    bot_token = os.getenv("BOT_TOKEN")
    if not bot_token or bot_token == "your_bot_token_here":
        errors.append("❌ BOT_TOKEN is not set or is using placeholder value")

    # Check ADMIN_ID
    admin_id = os.getenv("ADMIN_ID")
    if not admin_id or admin_id == "your_admin_telegram_id_here":
        errors.append("❌ ADMIN_ID is not set or is using placeholder value")
    else:
        try:
            int(admin_id)
        except ValueError:
            errors.append("❌ ADMIN_ID must be a valid integer")

    # Check MANAGER_IDS
    manager_ids = os.getenv("MANAGER_IDS", "")
    if not manager_ids:
        errors.append("❌ MANAGER_IDS is not set")
    else:
        try:
            ids = [int(id.strip()) for id in manager_ids.split(",") if id.strip()]
            if len(ids) != 2:
                warnings.append(f"⚠️  Expected 2 manager IDs, found {len(ids)}")
        except ValueError:
            errors.append("❌ MANAGER_IDS must be comma-separated integers")

    # Check MANAGER_PASSWORDS
    manager_passwords = os.getenv("MANAGER_PASSWORDS", "")
    if not manager_passwords:
        errors.append("❌ MANAGER_PASSWORDS is not set")
    else:
        passwords = [p.strip() for p in manager_passwords.split(",") if p.strip()]
        manager_ids_list = [id.strip() for id in manager_ids.split(",") if id.strip()]
        if len(passwords) != len(manager_ids_list):
            errors.append(f"❌ Number of MANAGER_PASSWORDS ({len(passwords)}) doesn't match number of MANAGER_IDS ({len(manager_ids_list)})")

    # Check CHANNEL_IDS
    channel_ids = os.getenv("CHANNEL_IDS", "")
    if not channel_ids:
        errors.append("❌ CHANNEL_IDS is not set")
    else:
        ids = [id.strip() for id in channel_ids.split(",") if id.strip()]
        if len(ids) != 3:
            warnings.append(f"⚠️  Expected 3 channel IDs, found {len(ids)}")

    # Print results
    print("=" * 50)
    print("Configuration Verification")
    print("=" * 50)

    if errors:
        print("\n❌ ERRORS:")
        for error in errors:
            print(f"  {error}")
        print("\nPlease fix these errors before running the bot.")
        return False

    if warnings:
        print("\n⚠️  WARNINGS:")
        for warning in warnings:
            print(f"  {warning}")

    # Check MongoDB URI and Database Name
    db_name = os.getenv("DATABASE_NAME", "telegram_bot")
    if not mongodb_uri or mongodb_uri == "mongodb://localhost:27017/":
        warnings.append("⚠️  Using default MongoDB URI. Consider setting MONGODB_URI in .env")

    print("\n✅ Configuration looks good!")
    print("\nNext steps:")
    print("1. Make sure MongoDB is running and accessible")
    print("2. Make sure the bot is added as Admin to all 3 channels")
    print("3. Give the bot permission to post messages")
    print("4. Run: python bot.py")
    return True

if __name__ == "__main__":
    verify_config()
