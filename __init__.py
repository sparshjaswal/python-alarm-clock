"""Alarm Clock CLI Application Package."""

from __future__ import annotations

import signal
import sys

__version__ = "1.0.0"
__author__ = "Alarm Clock CLI"
__description__ = "A feature-rich command-line alarm clock application"


def _handle_shutdown(signum: int, frame) -> None:  # noqa: ANN001
    """Handle graceful shutdown on SIGINT/SIGTERM."""
    print("\n\n\u23f0 Alarm Clock shutting down gracefully. Goodbye!")
    sys.exit(0)


def main() -> None:
    """Interactive TUI entry point (alarm-clock command)."""
    from alarm_clock.utils import setup_logging
    from alarm_clock.cli import AlarmClockCLI

    setup_logging()
    signal.signal(signal.SIGINT, _handle_shutdown)
    signal.signal(signal.SIGTERM, _handle_shutdown)

    cli = AlarmClockCLI()
    cli.run()


def alarm_cmd() -> None:
    """Non-interactive CLI entry point (alarm command).

    Supports commands such as::

        alarm add "07:00" --label "Gym"
        alarm add "09:00" --repeat daily
        alarm list
        alarm remove 1
        alarm snooze 10
    """
    from alarm_clock.utils import setup_logging
    from alarm_clock.alarm_cli_commands import run_command

    setup_logging()
    sys.exit(run_command())
