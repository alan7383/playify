"""Playify TUI — Interactive setup wizard for .env configuration."""

from pathlib import Path

from dotenv import dotenv_values, set_key
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.align import Align
from rich.table import Table
from rich import box

from src.discord_login import looks_like_bot_token
from .theme import (
    PLAYIFY_THEME, ICON_CHECK, ICON_CROSS, ICON_ARROW, ICON_GEAR, ICON_SPARK,
    BLUE, BLUE_NAVY, BLUE_LIGHT, BLUE_ICE, BLUE_PALE, BLUE_ELECTRIC,
    GREEN, RED, YELLOW, GRAY, WHITE
)


# ─── Field definitions ───────────────────────────────────────────────────────

FIELDS = [
    {
        "key": "DISCORD_TOKEN",
        "label": "Discord Bot Token",
        "required": True,
        "hint": "https://discord.com/developers/applications",
        "help": "Your app -> Bot -> Reset Token if needed -> Copy.\n    Use only the bot token. Keep it private.",
        "validate": looks_like_bot_token,
        "error_msg": "Paste the bot token alone, without 'Bot ', quotes or DISCORD_TOKEN=. Check that you copied it from Bot, not OAuth2.",
    },
    {
        "key": "SPOTIFY_CLIENT_ID",
        "label": "Spotify Client ID",
        "required": False,
        "hint": "Get one at: https://developer.spotify.com/dashboard",
        "help": "Create an App -> Settings -> Client ID",
        "validate": lambda v: len(v) == 32 if v else True,
        "error_msg": "Spotify Client IDs are exactly 32 characters.",
    },
    {
        "key": "SPOTIFY_CLIENT_SECRET",
        "label": "Spotify Client Secret",
        "required": False,
        "hint": "Same dashboard as Client ID",
        "help": "Create an App -> Settings -> View Client Secret",
        "validate": lambda v: len(v) == 32 if v else True,
        "error_msg": "Spotify Client Secrets are exactly 32 characters.",
    },
    {
        "key": "GENIUS_TOKEN",
        "label": "Genius API Token (for lyrics)",
        "required": False,
        "hint": "Get one at: https://genius.com/api-clients",
        "help": "Create an API Client -> Generate Access Token",
        "validate": lambda v: True,
        "error_msg": "",
    },
]


def _build_field_panel(field: dict, step: int, total: int) -> Panel:
    """Build a styled panel for a single config field prompt."""
    content = Text()

    # Step counter
    content.append(f"  Step {step}/{total}", style=f"bold {BLUE_ICE}")
    content.append("\n\n")

    # Field name
    if field["required"]:
        required_tag = Text(" REQUIRED ", style=f"bold white on red")
    else:
        required_tag = Text(" OPTIONAL ", style=f"bold white on {GRAY}")

    content.append(f"  {ICON_GEAR} ", style=f"{BLUE_LIGHT}")
    content.append(field["label"], style=f"bold {WHITE}")
    content.append("  ")
    content.append_text(required_tag)
    content.append("\n\n")

    # Hint
    content.append(f"  {ICON_ARROW} ", style=f"{BLUE_ICE}")
    content.append(field["hint"], style=f"italic {GRAY}")
    content.append("\n")
    content.append(f"    {field['help']}", style=f"{GRAY}")
    content.append("\n\n")

    # Prompt instruction
    if field["required"]:
        content.append("  Paste your token below (input hidden):", style=f"{BLUE_ICE}")
    else:
        content.append("  Paste a value (hidden) or press Enter to keep/skip:", style=f"{BLUE_ICE}")
    content.append("\n")

    return Panel(
        content,
        border_style=BLUE_NAVY,
        title=Text(f" {ICON_SPARK} Configuration {ICON_SPARK} ", style=f"bold {BLUE_LIGHT}"),
        padding=(1, 2),
    )


def _build_summary_panel(values: dict) -> Panel:
    """Build a summary panel showing all configured values."""
    table = Table(
        show_header=True,
        header_style=f"bold {BLUE_LIGHT}",
        border_style=BLUE_NAVY,
        box=box.ROUNDED,
        expand=True,
        padding=(0, 2),
    )
    table.add_column("Setting", style=f"bold {WHITE}", ratio=1)
    table.add_column("Status", style=f"{WHITE}", ratio=2)

    for field in FIELDS:
        val = values.get(field["key"], "")
        if val:
            status = Text(f"[{ICON_CHECK}] Configured", style=f"bold {GREEN}")
        elif field["required"]:
            status = Text(f"[{ICON_CROSS}] Missing!", style=f"bold {RED}")
        else:
            status = Text("[ ] Skipped", style=f"{GRAY}")
        table.add_row(field["label"], status)

    return Panel(
        table,
        border_style=BLUE_NAVY,
        title=Text(f" {ICON_SPARK} Configuration Summary {ICON_SPARK} ", style=f"bold {BLUE_LIGHT}"),
        padding=(1, 2),
    )


def _save_env(values: dict, env_path: Path) -> None:
    """Keep comments, custom settings and skipped optional credentials."""
    for key, value in values.items():
        if value:
            set_key(env_path, key, value, quote_mode="never")


def run_wizard(console: Console, project_root: Path) -> bool:
    """
    Run the interactive setup wizard.
    Returns True if configuration was completed, False if user cancelled.
    """
    env_path = project_root / ".env"
    existing = dotenv_values(env_path)

    # If .env exists and has a token, ask if reconfiguration is wanted
    if looks_like_bot_token(existing.get("DISCORD_TOKEN")):
        console.print()
        panel = Panel(
            Text.from_markup(
                f"  [bold {BLUE_LIGHT}]A configuration already exists.[/]\n\n"
                f"  [bold {BLUE_ICE}]Do you want to reconfigure? (y/N)[/]"
            ),
            border_style=BLUE_NAVY,
            title=Text(f" {ICON_GEAR} Existing Configuration ", style=f"bold {BLUE_LIGHT}"),
            padding=(1, 2),
        )
        console.print(Align.center(panel, width=70))
        console.print()

        try:
            answer = console.input(f"  [{BLUE_ICE}]>[/] ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            return True

        if answer not in ("y", "yes", "o", "oui"):
            return True  # Keep existing config

    values = {}
    total = len(FIELDS)

    for i, field in enumerate(FIELDS, 1):
        while True:
            console.clear()
            console.print("\n")
            console.print(Align.center(_build_field_panel(field, i, total), width=70))
            console.print()

            try:
                raw = console.input(f"  [bold {BLUE_ICE}]>[/] ", password=True).strip()
            except (EOFError, KeyboardInterrupt):
                console.print(f"\n  [{RED}]Setup cancelled.[/]\n")
                return False

            # Allow skipping optional fields
            if not raw and not field["required"]:
                break

            # Required field must have a value
            if not raw and field["required"]:
                console.print(f"\n  [{RED}]  [{ICON_CROSS}] This field is required![/]")
                console.input(f"  [{GRAY}]Press Enter to try again...[/]")
                continue

            # Validate
            if field["validate"] and not field["validate"](raw):
                console.print(f"\n  [{YELLOW}]  [{ICON_CROSS}] {field['error_msg']}[/]")
                console.input(f"\n  [{GRAY}]Press Enter to try again...[/]")
                continue

            values[field["key"]] = raw
            break

    # Show summary
    console.clear()
    console.print("\n")
    console.print(Align.center(_build_summary_panel({**existing, **values}), width=70))
    console.print()

    # Confirm save
    console.print(Align.center(
        Text.from_markup(f"  [bold {BLUE_ICE}]Save this configuration? (Y/n)[/]"),
        width=70
    ))
    console.print()

    try:
        confirm = console.input(f"  [bold {BLUE_ICE}]>[/] ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        return False

    if confirm in ("", "y", "yes", "o", "oui"):
        _save_env(values, env_path)
        console.print(f"\n  [bold {GREEN}][{ICON_CHECK}] Configuration saved successfully![/]\n")
        import time
        time.sleep(1)
        return True
    else:
        console.print(f"\n  [{RED}][{ICON_CROSS}] Configuration not saved.[/]\n")
        return False
