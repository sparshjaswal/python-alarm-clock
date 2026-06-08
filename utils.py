"""Utility helpers for the Alarm Clock CLI."""

from __future__ import annotations

import logging
import re
import sys
from datetime import time
from typing import Optional


def setup_logging(level: int = logging.WARNING) -> None:
    """Configure root logger with a sensible format."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stderr,
    )


def parse_time(time_str: str) -> Optional[time]:
    """Parse a time string in HH:MM or H:MM (24-hour) format.

    Args:
        time_str: A string like "07:30" or "23:59".

    Returns:
        A :class:`datetime.time` object, or ``None`` if parsing fails.
    """
    pattern = re.compile(r"^(?P<hour>\d{1,2}):(?P<minute>\d{2})$")
    match = pattern.match(time_str.strip())
    if not match:
        return None
    hour = int(match.group("hour"))
    minute = int(match.group("minute"))
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    return time(hour, minute)


def format_time_12h(t: time) -> str:
    """Return a 12-hour formatted time string, e.g. '07:30 AM'."""
    hour = t.hour
    suffix = "AM" if hour < 12 else "PM"
    display_hour = hour % 12 or 12
    return f"{display_hour:02d}:{t.minute:02d} {suffix}"


def center_text(text: str, width: int = 60, fill: str = "─") -> str:
    """Return *text* centred within *width* columns, padded with *fill*."""
    pad = max(0, width - len(text) - 2)
    left = pad // 2
    right = pad - left
    return f"{fill * left} {text} {fill * right}"


COLORS = {
    "reset":  "\033[0m",
    "bold":   "\033[1m",
    "red":    "\033[91m",
    "green":  "\033[92m",
    "yellow": "\033[93m",
    "blue":   "\033[94m",
    "cyan":   "\033[96m",
    "white":  "\033[97m",
    "dim":    "\033[2m",
}


def colorize(text: str, *color_keys: str) -> str:
    """Wrap *text* with ANSI colour codes.

    Args:
        text: The string to colorise.
        *color_keys: One or more keys from :data:`COLORS`.

    Returns:
        ANSI-escaped string (or plain *text* if stdout is not a TTY).
    """
    if not sys.stdout.isatty():
        return text
    prefix = "".join(COLORS.get(k, "") for k in color_keys)
    return f"{prefix}{text}{COLORS['reset']}"
