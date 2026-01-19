"""Authentication and authorization utilities."""
from config import ADMIN_ID, MANAGER_IDS, MANAGER_PASSWORDS


def is_admin(user_id: int) -> bool:
    """Check if user is admin."""
    return user_id == ADMIN_ID


def is_manager(user_id: int) -> bool:
    """Check if user is manager."""
    return user_id in MANAGER_IDS


def is_authorized(user_id: int) -> bool:
    """Check if user has any access."""
    return is_admin(user_id) or is_manager(user_id)


def get_manager_index(user_id: int) -> int:
    """Get manager index in MANAGER_IDS list."""
    try:
        return MANAGER_IDS.index(user_id)
    except ValueError:
        return -1


def verify_manager_password(manager_index: int, password: str) -> bool:
    """Verify manager password."""
    if 0 <= manager_index < len(MANAGER_PASSWORDS):
        return MANAGER_PASSWORDS[manager_index] == password
    return False


def get_manager_name(manager_index: int) -> str:
    """Get manager name by index."""
    return f"Manager {manager_index + 1}"
