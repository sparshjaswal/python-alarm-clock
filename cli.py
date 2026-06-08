"""Interactive CLI interface for the Alarm Clock application."""

from __future__ import annotations

import logging
import sys
from datetime import datetime
from typing import Optional

from alarm_clock.alarm_manager import AlarmManager
from alarm_clock.models import Alarm, DAY_ABBR, DAY_NAMES, RepeatMode
from alarm_clock.utils import (
    center_text,
    colorize,
    format_time_12h,
    parse_time,
)

logger = logging.getLogger(__name__)


class AlarmClockCLI:
    """Text-based interactive CLI for managing alarms."""

    BANNER = r"""
  ___  _                         ___ _            _
 / _ \| | __ _ _ __ _ __ ___   / __| | ___   ___| | __
| | | | |/ _` | '__| '_ ` _ \ | |  | |/ _ \ / __| |/ /
| |_| | | (_| | |  | | | | | || |__| | (_) | (__|   <
 \___/|_|\__,_|_|  |_| |_| |_| \___|_|\___/ \___|_|\_\
"""

    def __init__(self) -> None:
        self._manager = AlarmManager(on_alarm_trigger=self._on_alarm_trigger)
        self._triggered_alarm: Optional[Alarm] = None

    # ------------------------------------------------------------------ #
    # Public entry point
    # ------------------------------------------------------------------ #

    def run(self) -> None:
        """Start the interactive CLI loop."""
        self._print_banner()
        self._manager.start_monitoring()

        while True:
            self._check_triggered_alarm()
            self._print_menu()
            choice = self._prompt("Enter choice").strip()
            self._dispatch(choice)

    # ------------------------------------------------------------------ #
    # Menu dispatch
    # ------------------------------------------------------------------ #

    def _dispatch(self, choice: str) -> None:
        """Route menu selection to the appropriate handler."""
        handlers = {
            "1": self._handle_list_alarms,
            "2": self._handle_add_alarm,
            "3": self._handle_toggle_alarm,
            "4": self._handle_delete_alarm,
            "5": self._handle_snooze,
            "6": self._handle_edit_alarm,
            "7": self._handle_current_time,
            "0": self._handle_exit,
        }
        handler = handlers.get(choice)
        if handler:
            handler()
        else:
            self._warn("Invalid option. Please choose from the menu.")

    # ------------------------------------------------------------------ #
    # Handlers
    # ------------------------------------------------------------------ #

    def _handle_list_alarms(self) -> None:
        """Display all alarms in a formatted table."""
        alarms = self._manager.list_alarms()
        self._section_header("Your Alarms")

        if not alarms:
            print(colorize("  No alarms set. Add one with option 2.", "dim"))
            self._pause()
            return

        header = f"  {'ID':<10} {'Time':<12} {'Label':<20} {'Repeat':<14} {'Next Trigger':<20} {'Status'}"
        print(colorize(header, "bold"))
        print("  " + "─" * 88)

        for alarm in alarms:
            status = colorize("● ON ", "green") if alarm.enabled else colorize("○ OFF", "dim")
            next_t = alarm.next_trigger()
            row = (
                f"  {alarm.alarm_id:<10}"
                f" {format_time_12h(alarm.alarm_time):<12}"
                f" {alarm.label:<20}"
                f" {alarm.repeat_description():<14}"
                f" {next_t:<20}"
                f" {status}"
            )
            print(row)

        print()
        self._pause()

    def _handle_add_alarm(self) -> None:
        """Interactively create a new alarm."""
        self._section_header("Add New Alarm")

        # --- Time ---
        alarm_time = None
        while alarm_time is None:
            raw = self._prompt("Enter alarm time (HH:MM, 24-hour)")
            alarm_time = parse_time(raw)
            if alarm_time is None:
                self._warn("Invalid time format. Use HH:MM (e.g. 07:30).")

        # --- Label ---
        label = self._prompt("Enter label (default: Alarm)").strip() or "Alarm"
        if len(label) > 40:
            label = label[:40]

        # --- Repeat ---
        repeat_mode = self._prompt_repeat_mode()
        repeat_days: list = []
        if repeat_mode == RepeatMode.CUSTOM:
            repeat_days = self._prompt_custom_days()

        # --- Snooze ---
        snooze_str = self._prompt("Snooze duration in minutes (default: 5)").strip()
        try:
            snooze_minutes = max(1, min(60, int(snooze_str))) if snooze_str else 5
        except ValueError:
            snooze_minutes = 5

        alarm = Alarm(
            alarm_time=alarm_time,
            label=label,
            repeat_mode=repeat_mode,
            repeat_days=repeat_days,
            snooze_minutes=snooze_minutes,
        )
        self._manager.add_alarm(alarm)
        self._success(
            f"Alarm '{label}' set for {format_time_12h(alarm_time)} "
            f"[{alarm.repeat_description()}] (ID: {alarm.alarm_id})"
        )
        self._pause()

    def _handle_toggle_alarm(self) -> None:
        """Enable or disable an alarm."""
        self._section_header("Toggle Alarm")
        alarm_id = self._prompt("Enter alarm ID to toggle").strip()
        new_state = self._manager.toggle_alarm(alarm_id)
        if new_state is None:
            self._warn(f"Alarm '{alarm_id}' not found.")
        else:
            state_str = colorize("enabled", "green") if new_state else colorize("disabled", "dim")
            self._success(f"Alarm {alarm_id} is now {state_str}.")
        self._pause()

    def _handle_delete_alarm(self) -> None:
        """Delete an alarm after confirmation."""
        self._section_header("Delete Alarm")
        alarm_id = self._prompt("Enter alarm ID to delete").strip()
        alarm = self._manager.get_alarm(alarm_id)
        if alarm is None:
            self._warn(f"Alarm '{alarm_id}' not found.")
            self._pause()
            return

        confirm = self._prompt(
            f"Delete alarm '{alarm.label}' at {format_time_12h(alarm.alarm_time)}? [y/N]"
        ).strip().lower()
        if confirm == "y":
            self._manager.delete_alarm(alarm_id)
            self._success(f"Alarm {alarm_id} deleted.")
        else:
            print("  Deletion cancelled.")
        self._pause()

    def _handle_snooze(self) -> None:
        """Snooze an alarm."""
        self._section_header("Snooze Alarm")
        alarm_id = self._prompt("Enter alarm ID to snooze").strip()
        minutes = self._manager.snooze_alarm(alarm_id)
        if minutes is None:
            self._warn(f"Alarm '{alarm_id}' not found.")
        else:
            self._success(f"Alarm {alarm_id} snoozed for {minutes} minute(s).")
        self._pause()

    def _handle_edit_alarm(self) -> None:
        """Edit an existing alarm's properties."""
        self._section_header("Edit Alarm")
        alarm_id = self._prompt("Enter alarm ID to edit").strip()
        alarm = self._manager.get_alarm(alarm_id)
        if alarm is None:
            self._warn(f"Alarm '{alarm_id}' not found.")
            self._pause()
            return

        print(f"  Editing alarm: {alarm.label} at {format_time_12h(alarm.alarm_time)}")
        print(colorize("  (Press Enter to keep current value)", "dim"))

        # Time
        raw_time = self._prompt(f"  New time [{format_time_12h(alarm.alarm_time)}]").strip()
        if raw_time:
            new_time = parse_time(raw_time)
            if new_time:
                alarm.alarm_time = new_time
            else:
                self._warn("  Invalid time; keeping original.")

        # Label
        raw_label = self._prompt(f"  New label [{alarm.label}]").strip()
        if raw_label:
            alarm.label = raw_label[:40]

        # Snooze
        raw_snooze = self._prompt(f"  New snooze minutes [{alarm.snooze_minutes}]").strip()
        if raw_snooze:
            try:
                alarm.snooze_minutes = max(1, min(60, int(raw_snooze)))
            except ValueError:
                self._warn("  Invalid snooze value; keeping original.")

        self._manager.update_alarm(alarm)
        self._success(f"Alarm {alarm_id} updated successfully.")
        self._pause()

    def _handle_current_time(self) -> None:
        """Display the current date and time."""
        self._section_header("Current Time")
        now = datetime.now()
        print(colorize(f"  {now.strftime('%A, %B %d %Y')}", "cyan"))
        print(colorize(f"  {now.strftime('%H:%M:%S')} (24h)  /  {now.strftime('%I:%M:%S %p')}", "bold"))
        print()
        self._pause()

    def _handle_exit(self) -> None:
        """Exit the application."""
        self._manager.stop_monitoring()
        print(colorize("\n  Goodbye! ⏰\n", "cyan"))
        sys.exit(0)

    # ------------------------------------------------------------------ #
    # Alarm trigger callback
    # ------------------------------------------------------------------ #

    def _on_alarm_trigger(self, alarm: Alarm) -> None:
        """Called from the monitor thread when an alarm fires."""
        self._triggered_alarm = alarm

    def _check_triggered_alarm(self) -> None:
        """Print a notification if an alarm fired since the last menu render."""
        alarm = self._triggered_alarm
        if alarm is None:
            return
        self._triggered_alarm = None

        print()
        print(colorize("  " + "★" * 60, "yellow"))
        print(colorize(f"  ⏰  ALARM: {alarm.label}", "bold"))
        print(colorize(f"      Time: {format_time_12h(alarm.alarm_time)}", "yellow"))
        print(colorize("  " + "★" * 60, "yellow"))
        print()
        print(f"  To snooze, choose option 5 and enter ID: {colorize(alarm.alarm_id, 'cyan')}")
        print()

    # ------------------------------------------------------------------ #
    # Prompts
    # ------------------------------------------------------------------ #

    def _prompt_repeat_mode(self) -> RepeatMode:
        """Ask the user to select a repeat mode."""
        modes = {
            "1": (RepeatMode.ONCE,     "Once (no repeat)"),
            "2": (RepeatMode.DAILY,    "Every day"),
            "3": (RepeatMode.WEEKDAYS, "Weekdays (Mon–Fri)"),
            "4": (RepeatMode.WEEKENDS, "Weekends (Sat–Sun)"),
            "5": (RepeatMode.CUSTOM,   "Custom days"),
        }
        print("  Repeat mode:")
        for key, (_, label) in modes.items():
            print(f"    {key}. {label}")
        while True:
            choice = self._prompt("  Select repeat mode [1]").strip() or "1"
            if choice in modes:
                return modes[choice][0]
            self._warn("  Invalid choice.")

    def _prompt_custom_days(self) -> list:
        """Ask the user to select specific weekdays."""
        print("  Select days (comma-separated numbers):")
        for i, name in enumerate(DAY_NAMES):
            print(f"    {i}. {name}")
        while True:
            raw = self._prompt("  Days (e.g. 0,1,4)").strip()
            try:
                days = [int(d.strip()) for d in raw.split(",") if d.strip()]
                if all(0 <= d <= 6 for d in days) and days:
                    return sorted(set(days))
            except ValueError:
                pass
            self._warn("  Invalid input. Enter numbers 0–6 separated by commas.")

    # ------------------------------------------------------------------ #
    # UI helpers
    # ------------------------------------------------------------------ #

    def _print_banner(self) -> None:
        """Print the application banner."""
        print(colorize(self.BANNER, "cyan", "bold"))

    def _print_menu(self) -> None:
        """Render the main menu."""
        now = datetime.now().strftime("%H:%M:%S")
        alarm_count = len(self._manager.list_alarms())
        active_count = sum(1 for a in self._manager.list_alarms() if a.enabled)

        print()
        print(colorize(center_text(f" ⏰  Alarm Clock  [{now}] ", 62, "═"), "blue", "bold"))
        print()
        print(f"  {colorize('1', 'cyan')}. List alarms          "
              f"{colorize(f'({active_count}/{alarm_count} active)', 'dim')}")
        print(f"  {colorize('2', 'cyan')}. Add alarm")
        print(f"  {colorize('3', 'cyan')}. Toggle alarm (on/off)")
        print(f"  {colorize('4', 'cyan')}. Delete alarm")
        print(f"  {colorize('5', 'cyan')}. Snooze alarm")
        print(f"  {colorize('6', 'cyan')}. Edit alarm")
        print(f"  {colorize('7', 'cyan')}. Show current time")
        print(f"  {colorize('0', 'red')}. Exit")
        print()

    @staticmethod
    def _prompt(message: str) -> str:
        """Display a prompt and return stripped user input."""
        try:
            return input(f"  {colorize('▶', 'cyan')} {message}: ")
        except EOFError:
            return ""

    @staticmethod
    def _warn(message: str) -> None:
        """Print a warning message."""
        print(colorize(f"  ⚠  {message}", "yellow"))

    @staticmethod
    def _success(message: str) -> None:
        """Print a success message."""
        print(colorize(f"  ✔  {message}", "green"))

    @staticmethod
    def _section_header(title: str) -> None:
        """Print a section header."""
        print()
        print(colorize(f"  ── {title} ", "bold"))
        print()

    @staticmethod
    def _pause() -> None:
        """Wait for the user to press Enter."""
        try:
            input(colorize("  Press Enter to continue...", "dim"))
        except EOFError:
            pass
