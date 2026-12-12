"""Application assembly and runtime entrypoint for Playify."""

from src.discord_login import TOKEN_ERROR, TOKEN_HELP, looks_like_bot_token
from .core import *
from .models.lazy_search import *
from .helpers.common import *
from .helpers.url_utils import *
from .services.voice import *
from .ui.controller import *
from .services.playback import *
from .ui.interactions import *
from .services.lyrics import *
from .services.platforms import *
from .commands.music import *
from .commands.admin import *

if bot.tree.get_command("setup") is None:
    bot.tree.add_command(SetupCommands(bot))

from .events import *


def run():
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if not looks_like_bot_token(token):
        print("DISCORD_TOKEN is missing or malformed.", TOKEN_HELP, sep="\n", file=sys.stderr)
        raise SystemExit(TOKEN_ERROR)

    init_db()
    bot.start_time = time.time()
    try:
        bot.run(token)
    except discord.LoginFailure:
        print("Discord rejected DISCORD_TOKEN.", TOKEN_HELP, sep="\n", file=sys.stderr)
        raise SystemExit(TOKEN_ERROR) from None
