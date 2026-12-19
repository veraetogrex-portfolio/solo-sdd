from bot.counters import is_admin, reset_all


def on_reset_command(user_id, reply):
    """The chat command /reset."""
    if not is_admin(user_id):
        return reply("Only admins can reset the counters.")
    reset_all()
    return reply("Counters reset.")
