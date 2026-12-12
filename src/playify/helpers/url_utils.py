"""URL parsing and query sanitization helpers."""

from ..core import *

def sanitize_query(query):
    query = re.sub(r"[\x00-\x1F\x7F]", "", query)  # Remove control chars
    query = re.sub(r"\s+", " ", query).strip()  # Normalize spaces
    return query


# YouTube Mix and SoundCloud Stations utilities
def get_video_id(url):
    parsed = urlparse(url)
    if parsed.hostname in ("youtube.com", "www.youtube.com", "youtu.be"):
        if parsed.hostname == "youtu.be":
            return parsed.path[1:]
        if parsed.path == "/watch":
            query = parse_qs(parsed.query)
            return query.get("v", [None])[0]
    return None


def get_mix_playlist_url(video_url):
    video_id = get_video_id(video_url)
    if video_id:
        return f"https://www.youtube.com/watch?v={video_id}&list=RD{video_id}"
    return None


def get_soundcloud_track_id(url):
    if "soundcloud.com" in url:
        try:
            ydl_opts = {
                "quiet": True,
                "no_warnings": True,
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                return info.get("id")
        except Exception:
            return None
    return None


def get_soundcloud_station_url(track_id):
    if track_id:
        return f"https://soundcloud.com/discover/sets/track-stations:{track_id}"
    return


def youtube_requires_sign_in(error_string: str) -> bool:
    message = error_string.casefold().replace("’", "'")
    return ("[youtube]" in message or "[youtube:" in message) and any(
        reason in message
        for reason in (
            "sign in to confirm your age",
            "age-restricted",
            "sign in to confirm you're not a bot",
            "please sign in",
        )
    )


def parse_yt_dlp_error(error_string: str) -> str | None:
    """Return the translation key for a recognized track access or format error."""
    message = error_string.casefold()
    if "sign in to confirm your age" in message or "age-restricted" in message:
        return "error.age_restricted"
    if youtube_requires_sign_in(error_string):
        return "error.youtube_sign_in"
    if "requested format is not available" in message or "no video formats found" in message:
        return "error.format_unavailable"
    if "private video" in message:
        return "error.private"
    if "video is unavailable" in message:
        return "error.unavailable"
    return None
