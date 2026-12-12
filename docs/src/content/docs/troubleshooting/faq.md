---
title: FAQ & troubleshooting
description: Advanced solutions to common issues.
---


## Why does Discord say "Improper token has been passed"?

Discord rejected the bot token before checking server permissions. Changing OAuth2 scopes or inviting the bot again won't fix this error.

1. In the [Discord Developer Portal](https://discord.com/developers/applications), select the application you invited and open **Bot**.
2. Copy the bot token. If you no longer have it, use **Reset Token**. This invalidates the previous token everywhere it was used.
3. Press **C** in Playify and confirm with **Y** if asked. Paste the token alone into **Discord Bot Token** and save. Leave out the `Bot ` prefix, the variable name and quotes. The application ID, public key and OAuth2 client secret are different values.
4. Alternatively, quit Playify, replace the value of `DISCORD_TOKEN` in the `.env` file next to `start.bat` or `start.sh`, and start Playify again. A system environment variable named `DISCORD_TOKEN` takes priority over the file. For Docker, update the configured secret and recreate the container.

If the problem persists, open a [GitHub issue](https://github.com/alan7383/playify/issues) with your OS, launch method and sanitized error message. Never share your token or `.env`. Reset any token you have exposed.

## YouTube tracks have no playable format

If YouTube reports "Requested format is not available", update Playify and restart it with your usual launcher so it installs the updated yt-dlp dependencies. If you manage the Python environment yourself, run `python -m pip install -U "yt-dlp[default]"` inside the virtual environment used by the bot. Use Python 3.11 or newer for current yt-dlp releases.

For full format support, install a JavaScript runtime and make it available on the bot's `PATH`. Playify enables Deno 2.3+, Node.js 22+ and QuickJS. On a 64-bit Raspberry Pi, Deno or Node.js will work. On Raspberry Pi OS 32-bit on ARMv7, use the Node.js 22 ARMv7 build. The runtime has to be available to the process running Playify, including inside the container if you use Docker. [yt-dlp runtime guide](https://github.com/yt-dlp/yt-dlp/wiki/EJS) · [Node.js 22 releases](https://nodejs.org/dist/latest-v22.x/)

If YouTube asks you to sign in, see the [YouTube sign-in guide](../../configuration/youtube-cookies/). If a video still fails, report the video URL, the bot host's OS and architecture, and the output of `python -m yt_dlp --version` from Playify's environment. Keep cookie files private.

## The music is lagging / stuttering

**Playify is heavily optimized and almost never lags the host machine.** 
The bot runs its FFmpeg audio processing with `IDLE_PRIORITY_CLASS` (on Windows) or `os.nice(19)` (on Linux/Mac) to ensure it yields CPU time to your other applications. 

If the audio is stuttering in Discord, it is almost **always** a network connection issue between the bot's server and Discord's voice servers.
1. Try changing the voice channel's region in Discord settings.
2. If the bot gets stuck in a "zombie state", use the `/reconnect` command.

## How does `/reconnect` work?

Discord's voice connection drops frequently, especially for bots running 24/7.
Playify's `/reconnect` command is special: it saves the exact millisecond (`seek_time`) of the current track, drops the connection entirely, reconnects, and resumes the audio *exactly* where it left off. It's the ultimate fix for audio desync or silence bugs without skipping the song.

## The bot says "FFmpeg is not found"

Playify normally downloads FFmpeg automatically. If it failed:
1. You can manually download `ffmpeg.exe` and place it in the `bin/` folder inside your Playify directory (create the `bin` folder if it doesn't exist).
2. [Download FFmpeg 6.1.1 here](https://www.videohelp.com/download/ffmpeg-6.1.1-full_build.7z?r=zndlFgBq) (extract and grab `ffmpeg.exe` from the `bin` folder).

## Do I need to enter my tokens every time?

Nope! The setup script saves your tokens in a `.env` file. The next time you want to start the bot, just double-click `start.bat` (or run `start.sh`). It will instantly start the bot without asking for tokens again.

## Why does playing a Spotify link stream from YouTube?

Spotify uses DRM (Widevine) to encrypt all audio files and does **not** provide direct audio streaming through their Web API. Spotify Developer tokens only grant access to track and playlist metadata (song titles, artists, albums, etc.).

This is why **every Discord music bot** (including Playify, FredBoat, Rythm, etc.) works by extracting the metadata from Spotify and streaming the matched audio track from YouTube or SoundCloud. 

Playify preserves all Spotify metadata: the music controller displays the genuine Spotify title and artist, links directly back to the song on Spotify, and displays `Source: Spotify 🟢` in the controller footer.
