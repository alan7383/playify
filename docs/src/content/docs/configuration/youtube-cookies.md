---
title: YouTube cookies
description: How to configure YouTube sign-in for Playify.
---

Playify first tries to open YouTube tracks without signing in. If YouTube requests sign-in, Playify can retry with a local cookie file for an account that can access the track.

1. Export your YouTube cookies as a Netscape-format file. Follow [yt-dlp's YouTube cookie export guide](https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies).
2. Save the file as `cookies_1.txt` in the Playify folder next to `playify.py`. If you already have files named `cookies_2.txt` through `cookies_5.txt`, Playify still recognizes them.
3. Try `/play` again. Playify checks for the files on the next sign-in request.

Keep cookie files private. They contain active account credentials. If yt-dlp reports "Requested format is not available", check the [YouTube playback requirements](../../troubleshooting/faq/#youtube-tracks-have-no-playable-format).
