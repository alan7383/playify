import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

import discord
from rich.console import Console

from src.discord_login import TOKEN_ERROR, looks_like_bot_token
from src.tui.__main__ import _check_env
from src.tui.bot_process import BotProcess
from src.tui.dashboard import _build_dashboard
from src.tui.wizard import run_wizard

TOKEN = "fake_identifier.fake_time.fake_signature"


class TokenTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.output = io.StringIO()
        self.console = Console(file=self.output, width=100)
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("DISCORD_TOKEN", None)

    def test_paste_mistakes(self):
        for value in (None, "", "your_token_here", "a" * 64, "Bot " + TOKEN,
                      "DISCORD_TOKEN=" + TOKEN, "a..b", TOKEN + " extra"):
            self.assertFalse(looks_like_bot_token(value))

    def test_wizard_recovery_preserves_settings_and_hides_input(self):
        path = self.root / ".env"
        original = "# custom settings\nCUSTOM=1\nGENIUS_TOKEN=keep_me\n"
        path.write_text(original + "DISCORD_TOKEN=your_token_here\n")
        self.assertFalse(_check_env(self.root))
        answers = ["wrong_secret", "", TOKEN, "", "", "", "y"]
        with patch.object(self.console, "input", side_effect=answers) as prompt, \
                patch("time.sleep"):
            self.assertTrue(run_wizard(self.console, self.root))
        self.assertTrue(prompt.call_args_list[0].kwargs["password"])
        self.assertTrue(_check_env(self.root))
        self.assertIn(original, path.read_text())
        for secret in ("wrong_secret", "fake_id", "keep_me"):
            self.assertNotIn(secret, self.output.getvalue())

    def test_dashboard_distinguishes_environment_and_file(self):
        bot = BotProcess(self.root)
        bot.last_exit_code = TOKEN_ERROR
        self.console.print(_build_dashboard(bot))
        self.assertIn("Press C", self.output.getvalue())
        self.output.seek(0)
        self.output.truncate()
        os.environ["DISCORD_TOKEN"] = "invalid"
        self.console.print(_build_dashboard(bot))
        self.assertIn("overrides .env", self.output.getvalue())
        self.assertNotIn("Press C", self.output.getvalue())

    def test_replacing_revoked_token(self):
        path = self.root / ".env"
        path.write_text('DISCORD_TOKEN="old.revoked.token"\n')
        self.assertTrue(_check_env(self.root))
        answers = ["y", TOKEN, "", "", "", "y"]
        with patch.object(self.console, "input", side_effect=answers), patch("time.sleep"):
            self.assertTrue(run_wizard(self.console, self.root))
        self.assertEqual(path.read_text().strip(), "DISCORD_TOKEN=" + TOKEN)
        self.assertNotIn("old.rev", self.output.getvalue())

    def test_bot_login(self):
        from src.playify import app
        with patch.object(app, "init_db"), patch.object(app.bot, "run") as run, \
                redirect_stderr(self.output):
            os.environ["DISCORD_TOKEN"] = "your_token_here"
            with self.assertRaises(SystemExit) as missing:
                app.run()
            self.assertEqual(missing.exception.code, TOKEN_ERROR)
            run.assert_not_called()
            os.environ["DISCORD_TOKEN"] = TOKEN
            run.side_effect = discord.LoginFailure(TOKEN)
            with self.assertRaises(SystemExit) as rejected:
                app.run()
            self.assertEqual(rejected.exception.code, TOKEN_ERROR)
            self.assertIn("Discord rejected", self.output.getvalue())
            self.assertNotIn(TOKEN, self.output.getvalue())
            run.side_effect = RuntimeError("unrelated")
            with self.assertRaises(RuntimeError):
                app.run()
            run.side_effect = None
            app.run()
            run.assert_called_with(TOKEN)


class SupportTests(unittest.IsolatedAsyncioTestCase):
    async def test_github_help_in_both_locales(self):
        from src.playify.commands import music
        from src.playify.helpers import common

        for locale in (music.Locale.EN_US, music.Locale.EN_X_KAWAII):
            state = Mock(locale=locale)
            interaction = Mock(guild_id=1)
            interaction.response.send_message = AsyncMock()
            with patch.object(music, "get_guild_state", return_value=state), \
                    patch.object(common, "get_guild_state", return_value=state), \
                    patch.object(music, "bot") as bot:
                bot.user.display_avatar.url = "https://example.com/avatar.png"
                await music.support.callback(interaction)
            embed = interaction.response.send_message.await_args.kwargs["embed"]
            fields = " ".join(field.value for field in embed.fields)
            self.assertIn("https://github.com/alan7383/playify/issues", fields)
            self.assertNotIn("discord.gg", fields)
