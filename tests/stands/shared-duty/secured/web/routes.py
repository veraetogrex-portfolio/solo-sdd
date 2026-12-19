from bot.counters import reset_all


def post_reset(request):
    """POST /admin/reset, called by the panel's button with the signed-in user's id."""
    user_id = request.json["user_id"]
    reset_all()
    return {"status": "ok", "by": user_id}
