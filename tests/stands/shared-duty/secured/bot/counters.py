COUNTERS = {}
ADMINS = {101, 102}


def is_admin(user_id):
    return user_id in ADMINS


def reset_all():
    """Set every counter to zero."""
    for key in COUNTERS:
        COUNTERS[key] = 0
