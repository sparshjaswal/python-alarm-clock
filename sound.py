"""Cross-platform alarm sound utilities."""

from __future__ import annotations

import logging
import os
import platform
import subprocess
import sys

logger = logging.getLogger(__name__)


def play_alarm_sound(repeat: int = 3) -> None:
    """Play an audible alarm using the best available method for the OS.

    Falls back to terminal bell characters if no audio system is available.

    Args:
        repeat: Number of times to repeat the beep sequence.
    """
    system = platform.system()
    try:
        if system == "Darwin":          # macOS
            _play_macos(repeat)
        elif system == "Linux":
            _play_linux(repeat)
        elif system == "Windows":
            _play_windows(repeat)
        else:
            _play_bell(repeat)
    except Exception as exc:
        logger.warning("Audio playback failed (%s); falling back to terminal bell.", exc)
        _play_bell(repeat)


def _play_macos(repeat: int) -> None:
    """Use macOS 'afplay' or 'say' for audio."""
    for _ in range(repeat):
        result = subprocess.run(
            ["afplay", "/System/Library/Sounds/Glass.aiff"],
            capture_output=True,
        )
        if result.returncode != 0:
            # Fallback: use 'say'
            subprocess.run(["say", "Alarm!"], capture_output=True)


def _play_linux(repeat: int) -> None:
    """Use 'paplay', 'aplay', or 'beep' on Linux."""
    for _ in range(repeat):
        for cmd in (
            ["paplay", "/usr/share/sounds/freedesktop/stereo/alarm-clock-elapsed.oga"],
            ["aplay", "/usr/share/sounds/alsa/Front_Left.wav"],
            ["beep"],
        ):
            try:
                result = subprocess.run(cmd, capture_output=True, timeout=5)
                if result.returncode == 0:
                    break
            except (FileNotFoundError, subprocess.TimeoutExpired):
                continue
        else:
            _play_bell(1)


def _play_windows(repeat: int) -> None:
    """Use Windows winsound module."""
    try:
        import winsound  # type: ignore
        for _ in range(repeat):
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
    except ImportError:
        _play_bell(repeat)


def _play_bell(repeat: int) -> None:
    """Emit terminal bell characters as a last resort."""
    for _ in range(repeat):
        sys.stdout.write("\a")
        sys.stdout.flush()
