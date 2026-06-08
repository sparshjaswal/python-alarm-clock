"""Non-interactive command-line interface for the Alarm Clock application.

Supports direct shell commands:
    alarm add "07:00" --label "Gym"
    alarm add "09:00" --repeat daily
    alarm list
    alarm remove <id_or_index>
    alarm snooze <minutes> [--id <alarm_id>]
"""

from __future__ import annotations

import argparse
import logging
import sys
from typing import List, Optional

from alarm_clock.alarm_manager import AlarmManager
from alarm_clock.models import Alarm, RepeatMode
from alarm_clock.utils import colorize, format_time_12h, parse_time

logger = logging.getLogger(__name__)

# Valid repeat mode strings accepted on the CLI
REPEAT_CHOICES = ["once", "daily", "weekdays", "weekends"]
REPEAT_MAP = {
    "once": RepeatMode.ONCE,
    "daily": RepeatMode.DAILY,
    "weekdays": RepeatMode.WEEKDAYS,
    "weekends": RepeatMode.WEEKENDS,
}


# --------------------------------------------------------------------------- #
# Top-level parser
# --------------------------------------------------------------------------- #

def build_parser() -> argparse.ArgumentParser:
    """Build and return the top-level argument parser."""
    parser = argparse.ArgumentParser(
        prog="alarm",
        description="⏰ Alarm Clock CLI — manage alarms from the command line.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            '  alarm add "07:00" --label "Gym"\n'
            '  alarm add "09:00" --repeat daily\n'
            "  alarm list\n"
            "  alarm remove 1\n"
            "  alarm snooze 10\n"
        ),
    )

    subparsers = parser.add_subparsers(dest="command", metavar="<command>")
    subparsers.required = True

    _add_add_parser(subparsers)
    _add_list_parser(subparsers)
    _add_remove_parser(subparsers)
    _add_snooze_parser(subparsers)
    _add_toggle_parser(subparsers)

    return parser


def _add_add_parser(subparsers: argparse._SubParsersAction) -> None:  # noqa: SLF001
    p = subparsers.add_parser(
        "add",
        help="Add a new alarm.",
        description="Create a new alarm at the specified time.",
    )
    p.add_argument(
        "time",
        metavar="TIME",
        help='Alarm time in HH:MM (24-hour) format, e.g. "07:00".',
    )
    p.add_argument(
        "--label", "-l",
        default="Alarm",
        metavar="LABEL",
        help='Human-readable label for the alarm (default: "Alarm").',
    )
    p.add_argument(
        "--repeat", "-r",
        choices=REPEAT_CHOICES,
        default="once",
        metavar="MODE",
        help=(
            f"Repeat mode: {', '.join(REPEAT_CHOICES)} (default: once)."
        ),
    )
    p.add_argument(
        "--snooze", "-s",
        type=int,
        default=5,
        metavar="MINUTES",
        help="Snooze duration in minutes (1–60, default: 5).",
    )


def _add_list_parser(subparsers: argparse._SubParsersAction) -> None:  # noqa: SLF001
    subparsers.add_parser(
        "list",
        help="List all alarms.",
        description="Display all configured alarms with their status.",
    )


def _add_remove_parser(subparsers: argparse._SubParsersAction) -> None:  # noqa: SLF001
    p = subparsers.add_parser(
        "remove",
        aliases=["delete", "rm"],
        help="Remove an alarm by index (1-based) or ID.",
        description="Delete an alarm. Accepts the 1-based list index or the alarm's short ID.",
    )
    p.add_argument(
        "target",
        metavar="INDEX_OR_ID",
        help="1-based index from 'alarm list', or the alarm's short ID.",
    )


def _add_snooze_parser(subparsers: argparse._SubParsersAction) -> None:  # noqa: SLF001
    p = subparsers.add_parser(
        "snooze",
        help="Snooze an alarm for N minutes.",
        description=(
            "Snooze the most-recently triggered alarm (or a specific alarm) "
            "for the given number of minutes."
        ),
    )
    p.add_argument(
        "minutes",
        type=int,
        metavar="MINUTES",
        help="Number of minutes to snooze (overrides the alarm's default snooze).",
    )
    p.add_argument(
        "--id",
        dest="alarm_id",
        default=None,
        metavar="ALARM_ID",
        help="Short alarm ID to snooze (optional; defaults to the first enabled alarm).",
    )


def _add_toggle_parser(subparsers: argparse._SubParsersAction) -> None:  # noqa: SLF001
    p = subparsers.add_parser(
        "toggle",
        help="Enable or disable an alarm.",
        description="Toggle an alarm's enabled/disabled state.",
    )
    p.add_argument(
        "target",
        metavar="INDEX_OR_ID",
        help="1-based index from 'alarm list', or the alarm's short ID.",
    )


# --------------------------------------------------------------------------- #
# Command handlers
# --------------------------------------------------------------------------- #

def cmd_add(manager: AlarmManager, args: argparse.Namespace) -> int:
    """Handle: alarm add <TIME> [--label LABEL] [--repeat MODE] [--snooze N]"""
    alarm_time = parse_time(args.time)
    if alarm_time is None:
        _err(f"Invalid time format '{args.time}'. Use HH:MM (e.g. 07:00).")
        return 1

    snooze = max(1, min(60, args.snooze))
    repeat_mode = REPEAT_MAP.get(args.repeat, RepeatMode.ONCE)
    label = (args.label or "Alarm").strip()[:40] or "Alarm"

    alarm = Alarm(
        alarm_time=alarm_time,
        label=label,
        repeat_mode=repeat_mode,
        snooze_minutes=snooze,
    )
    manager.add_alarm(alarm)

    _ok(
        f"Alarm added — ID: {colorize(alarm.alarm_id, 'cyan')}  "
        f"Time: {colorize(format_time_12h(alarm_time), 'bold')}  "
        f"Label: {label}  "
        f"Repeat: {alarm.repeat_description()}"
    )
    return 0


def cmd_list(manager: AlarmManager, _args: argparse.Namespace) -> int:
    """Handle: alarm list"""
    alarms = manager.list_alarms()

    if not alarms:
        print(colorize("  No alarms configured. Use 'alarm add' to create one.", "dim"))
        return 0

    header = (
        f"  {'#':<4} {'ID':<10} {'Time':<12} {'Label':<22} "
        f"{'Repeat':<14} {'Next Trigger':<20} {'Status'}"
    )
    print(colorize(header, "bold"))
    print("  " + "─" * 92)

    for idx, alarm in enumerate(alarms, start=1):
        status = colorize("● ON ", "green") if alarm.enabled else colorize("○ OFF", "dim")
        next_t = alarm.next_trigger() or "—"
        row = (
            f"  {idx:<4}"
            f" {alarm.alarm_id:<10}"
            f" {format_time_12h(alarm.alarm_time):<12}"
            f" {alarm.label:<22}"
            f" {alarm.repeat_description():<14}"
            f" {next_t:<20}"
            f" {status}"
        )
        print(row)

    total = len(alarms)
    active = sum(1 for a in alarms if a.enabled)
    print()
    print(colorize(f"  {active}/{total} alarm(s) active.", "dim"))
    return 0


def cmd_remove(manager: AlarmManager, args: argparse.Namespace) -> int:
    """Handle: alarm remove <INDEX_OR_ID>"""
    alarm_id = _resolve_target(manager, args.target)
    if alarm_id is None:
        _err(f"Alarm '{args.target}' not found. Run 'alarm list' to see available alarms.")
        return 1

    alarm = manager.get_alarm(alarm_id)
    label = alarm.label if alarm else alarm_id
    deleted = manager.delete_alarm(alarm_id)
    if deleted:
        _ok(f"Alarm '{label}' (ID: {alarm_id}) removed.")
        return 0
    else:
        _err(f"Failed to remove alarm '{alarm_id}'.")
        return 1


def cmd_snooze(manager: AlarmManager, args: argparse.Namespace) -> int:
    """Handle: alarm snooze <MINUTES> [--id ALARM_ID]"""
    minutes = max(1, min(1440, args.minutes))  # cap at 24 h

    # Determine which alarm to snooze
    alarm_id = args.alarm_id
    if alarm_id is None:
        # Default: snooze the first enabled alarm
        alarms = manager.list_alarms()
        enabled = [a for a in alarms if a.enabled]
        if not enabled:
            _err("No enabled alarms found to snooze.")
            return 1
        alarm_id = enabled[0].alarm_id

    alarm = manager.get_alarm(alarm_id)
    if alarm is None:
        _err(f"Alarm '{alarm_id}' not found. Run 'alarm list' to see available alarms.")
        return 1

    # Temporarily override snooze duration
    original_snooze = alarm.snooze_minutes
    alarm.snooze_minutes = minutes
    manager.update_alarm(alarm)
    manager.snooze_alarm(alarm_id)
    # Restore original snooze setting
    alarm.snooze_minutes = original_snooze
    manager.update_alarm(alarm)

    _ok(
        f"Alarm '{alarm.label}' (ID: {alarm_id}) snoozed for "
        f"{colorize(str(minutes), 'cyan')} minute(s)."
    )
    return 0


def cmd_toggle(manager: AlarmManager, args: argparse.Namespace) -> int:
    """Handle: alarm toggle <INDEX_OR_ID>"""
    alarm_id = _resolve_target(manager, args.target)
    if alarm_id is None:
        _err(f"Alarm '{args.target}' not found. Run 'alarm list' to see available alarms.")
        return 1

    new_state = manager.toggle_alarm(alarm_id)
    alarm = manager.get_alarm(alarm_id)
    label = alarm.label if alarm else alarm_id
    state_str = colorize("enabled", "green") if new_state else colorize("disabled", "dim")
    _ok(f"Alarm '{label}' (ID: {alarm_id}) is now {state_str}.")
    return 0


# --------------------------------------------------------------------------- #
# Dispatch
# --------------------------------------------------------------------------- #

COMMAND_HANDLERS = {
    "add": cmd_add,
    "list": cmd_list,
    "remove": cmd_remove,
    "delete": cmd_remove,
    "rm": cmd_remove,
    "snooze": cmd_snooze,
    "toggle": cmd_toggle,
}


def run_command(argv: Optional[List[str]] = None) -> int:
    """Parse *argv* and execute the matching sub-command.

    Returns the process exit code (0 = success, non-zero = error).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    manager = AlarmManager()  # loads persisted alarms automatically

    handler = COMMAND_HANDLERS.get(args.command)
    if handler is None:
        _err(f"Unknown command '{args.command}'.")
        parser.print_help()
        return 1

    try:
        return handler(manager, args)
    except KeyboardInterrupt:
        print()
        return 130
    except Exception as exc:  # pragma: no cover
        logger.exception("Unexpected error: %s", exc)
        _err(f"Unexpected error: {exc}")
        return 1


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

def _resolve_target(manager: AlarmManager, target: str) -> Optional[str]:
    """Resolve a 1-based index string or alarm ID to an alarm_id.

    Returns the alarm_id string, or None if not found.
    """
    alarms = manager.list_alarms()

    # Try numeric index first (1-based)
    try:
        idx = int(target)
        if 1 <= idx <= len(alarms):
            return alarms[idx - 1].alarm_id
        return None
    except ValueError:
        pass

    # Try direct ID match
    alarm = manager.get_alarm(target)
    return alarm.alarm_id if alarm else None


def _ok(message: str) -> None:
    """Print a success message."""
    print(colorize(f"  ✔  {message}", "green"))


def _err(message: str) -> None:
    """Print an error message to stderr."""
    print(colorize(f"  ✖  {message}", "red"), file=sys.stderr)
