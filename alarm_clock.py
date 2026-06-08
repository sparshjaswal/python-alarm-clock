#!/usr/bin/env python3
"""Main entry point for the Alarm Clock CLI application.

Two entry points are exposed:
  alarm-clock   → interactive TUI menu  (main)
  alarm         → non-interactive sub-commands  (alarm_cmd)
"""

import sys
import signal
from alarm_clock.cli import AlarmClockCLI
from alarm_clock.utils import setup_logging


def handle_shutdown(signum: int, frame) -> None:
    """Handle graceful shutdown on SIGINT/SIGTERM."""
    print("\n\n⏰ Alarm Clock shutting down gracefully. Goodbye!")
    sys.exit(0)


def main() -> None:
    """Interactive TUI entry point (alarm-clock command)."""
    setup_logging()

    signal.signal(signal.SIGINT, handle_shutdown)
    signal.signal(signal.SIGTERM, handle_shutdown)

    cli = AlarmClockCLI()
    cli.run()


def alarm_cmd() -> None:
    """Non-interactive CLI entry point (alarm command).

    Delegates to alarm_clock.alarm_cli_commands.run_command so that
    commands like::

        alarm add "07:00" --label "Gym"
        alarm list
        alarm remove 1
        alarm snooze 10

    work directly from the shell.
    """
    setup_logging()
    from alarm_clock.alarm_cli_commands import run_command  # local import keeps startup fast
    sys.exit(run_command())


if __name__ == "__main__":
    main()
