import asyncio
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from yt_dlp.utils import DownloadError

from src.playify.services import playback, voice


YOUTUBE_URL = "https://youtu.be/pYmKWHsbtbw"
NO_FORMAT = "ERROR: [youtube] pYmKWHsbtbw: Requested format is not available."
SIGN_IN = "ERROR: [youtube] pYmKWHsbtbw: Sign in to confirm you’re not a bot."


class YouTubeExtractionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

        for name, value in (("PROJECT_ROOT", self.root), ("url_cache", {}), ("process_pool", None)):
            replacement = patch.object(voice, name, value)
            replacement.start()
            self.addCleanup(replacement.stop)

    async def test_only_youtube_playback_checks_selected_formats(self):
        with patch.object(voice, "ydl_worker", return_value={"data": {}}) as worker:
            await voice.fetch_video_info_with_retry(YOUTUBE_URL)
            await voice.fetch_video_info_with_retry(YOUTUBE_URL, for_playback=True)
            await voice.fetch_video_info_with_retry(
                "https://example.com/song.mp3", for_playback=True
            )

        metadata, youtube_stream, other_stream = [
            call.args[0] for call in worker.call_args_list
        ]
        self.assertNotIn("extractor_args", youtube_stream)
        self.assertEqual(set(youtube_stream["js_runtimes"]), {"deno", "node", "quickjs"})
        self.assertEqual(youtube_stream["check_formats"], "selected")
        self.assertNotIn("check_formats", metadata)
        self.assertNotIn("check_formats", other_stream)

    async def test_sign_in_only_retries_with_a_configured_cookie_file(self):
        cookies = self.root / "cookies_3.txt"
        cookies.touch()
        audio_info = {"id": "pYmKWHsbtbw"}
        replies = [{"status": "error", "message": SIGN_IN}, {"data": audio_info}]
        with patch.object(voice, "ydl_worker", side_effect=replies) as worker:
            self.assertEqual(await voice.fetch_video_info_with_retry(YOUTUBE_URL), audio_info)

        self.assertEqual(worker.call_count, 2)
        self.assertIsNone(worker.call_args_list[0].args[2])
        self.assertEqual(worker.call_args_list[1].args[2], str(cookies))

    async def test_missing_cookies_do_not_repeat_anonymous_requests(self):
        with patch.object(
            voice, "ydl_worker", return_value={"status": "error", "message": SIGN_IN}
        ) as worker:
            with self.assertRaisesRegex(DownloadError, "Sign in"):
                await voice.fetch_video_info_with_retry(YOUTUBE_URL)

        worker.assert_called_once()

    async def test_format_failures_do_not_trigger_cookie_retries(self):
        (self.root / "cookies_1.txt").touch()
        with patch.object(
            voice, "ydl_worker", return_value={"status": "error", "message": NO_FORMAT}
        ) as worker:
            with self.assertRaisesRegex(DownloadError, "Requested format"):
                await voice.fetch_video_info_with_retry(YOUTUBE_URL, for_playback=True)

        worker.assert_called_once()


class TrackErrorTests(unittest.IsolatedAsyncioTestCase):
    async def test_reported_youtube_errors_preserve_the_player(self):
        queued = {"title": "Next track"}
        current = {"title": "Current track"}
        player = SimpleNamespace(
            current_info=current,
            text_channel=SimpleNamespace(send=AsyncMock()),
            voice_client=SimpleNamespace(disconnect=AsyncMock()),
            queue=asyncio.Queue(),
        )
        player.queue.put_nowait(queued)
        for locale in (playback.Locale.EN_US, playback.Locale.EN_X_KAWAII):
            state = SimpleNamespace(locale=locale, music_player=player)

            def translate(key, _guild_id):
                return playback.translator.t(key, locale=locale.value)

            with patch.object(playback, "get_guild_state", return_value=state), patch.object(
                playback, "get_messages", side_effect=translate
            ):
                await playback.handle_playback_error(1, DownloadError(NO_FORMAT), YOUTUBE_URL)
                embed = player.text_channel.send.await_args.kwargs["embed"]
                self.assertIn("No Playable Format", embed.title)
                self.assertEqual(embed.fields[0].value, YOUTUBE_URL)

                await playback.handle_playback_error(
                    1, DownloadError(SIGN_IN), YOUTUBE_URL, track_will_be_skipped=True
                )
                embed = player.text_channel.send.await_args.kwargs["embed"]
                self.assertIn("asking the bot host to sign in", embed.description)
                self.assertIn(translate("player.track_will_be_skipped", 1), embed.description)

        player.voice_client.disconnect.assert_not_awaited()
        self.assertIs(player.current_info, current)
        self.assertIs(player.queue.get_nowait(), queued)
