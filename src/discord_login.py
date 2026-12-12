"""Discord login checks shared by the dashboard and the bot."""

import re

TOKEN_ERROR = 78
TOKEN_HELP = (
    "Open https://discord.com/developers/applications > your app > Bot.\n"
    "Copy the bot token (Reset Token if needed). OAuth2 permissions cannot fix login.\n"
    "Set DISCORD_TOKEN to the token alone. Never share it or your .env file."
)


def looks_like_bot_token(value):
    """Catch common paste mistakes. Only Discord can verify the token."""
    return bool(re.fullmatch(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+){2}", value or ""))
