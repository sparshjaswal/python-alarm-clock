"""Alarm manager: persistence, scheduling, and background monitoring."""

from __future__ import annotations

import json
import logging
import os
import threading
import time as time_module
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional

from alarm_clock.models import Alarm, RepeatMode
from alarm_clock.sound import play_alarm_sound

logger = logging.getLogger(__name__)

DEFAULT_STORAGE_PATH = Path.home() / ".alarm_clock" / "alarms.json"


class AlarmManager:
    """Manages alarm CRUD operations, persistence, and background monitoring."""

    def __init__(
        self,
        storage_path: Optional[Path] = None,
        on_alarm_trigger: Optional[Callable[[Alarm], None]] = None,
    ) -> None:
        self._storage_path: Path = storage_path or DEFAULT_STORAGE_PATH
        self._alarms: Dict[str, Alarm] = {}
        self._on_alarm_trigger = on_alarm_trigger
        self._monitor_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._snooze_map: Dict[str, datetime] = {}  # alarm_id -> snooze_until

        self._ensure_storage_dir()
        self.load_alarms()

    # ------------------------------------------------------------------ #
    # Storage helpers
    # ------------------------------------------------------------------ #

    def _ensure_storage_dir(self) -> None:
        """Create the storage directory if it does not exist."""
        self._storage_path.parent.mkdir(parents=True, exist_ok=True)

    def load_alarms(self) -> None:
        """Load alarms from the JSON storage file."""
        if not self._storage_path.exists():
            logger.debug("No alarm storage file found; starting fresh.")
            return
        try:
            with open(self._storage_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            self._alarms = {item["alarm_id"]: Alarm.from_dict(item) for item in data}
            logger.info("Loaded %d alarm(s) from %s", len(self._alarms), self._storage_path)
        except (json.JSONDecodeError, KeyError, ValueError) as exc:
            logger.error("Failed to load alarms: %s", exc)

    def save_alarms(self) -> None:
        """Persist alarms to the JSON storage file."""
        try:
            with open(self._storage_path, "w", encoding="utf-8") as fh:
                json.dump([a.to_dict() for a in self._alarms.values()], fh, indent=2)
            logger.debug("Saved %d alarm(s) to %s", len(self._alarms), self._storage_path)
        except OSError as exc:
            logger.error("Failed to save alarms: %s", exc)

    # ------------------------------------------------------------------ #
    # CRUD
    # ------------------------------------------------------------------ #

    def add_alarm(self, alarm: Alarm) -> Alarm:
        """Add a new alarm and persist."""
        self._alarms[alarm.alarm_id] = alarm
        self.save_alarms()
        logger.info("Added alarm %s (%s)", alarm.alarm_id, alarm.label)
        return alarm

    def get_alarm(self, alarm_id: str) -> Optional[Alarm]:
        """Return the alarm with the given ID, or None."""
        return self._alarms.get(alarm_id)

    def list_alarms(self) -> List[Alarm]:
        """Return all alarms sorted by time."""
        return sorted(self._alarms.values(), key=lambda a: (a.alarm_time.hour, a.alarm_time.minute))

    def update_alarm(self, alarm: Alarm) -> None:
        """Update an existing alarm and persist."""
        if alarm.alarm_id not in self._alarms:
            raise KeyError(f"Alarm {alarm.alarm_id} not found.")
        self._alarms[alarm.alarm_id] = alarm
        self.save_alarms()
        logger.info("Updated alarm %s", alarm.alarm_id)

    def delete_alarm(self, alarm_id: str) -> bool:
        """Delete an alarm by ID. Returns True if deleted, False if not found."""
        if alarm_id not in self._alarms:
            return False
        del self._alarms[alarm_id]
        self._snooze_map.pop(alarm_id, None)
        self.save_alarms()
        logger.info("Deleted alarm %s", alarm_id)
        return True

    def toggle_alarm(self, alarm_id: str) -> Optional[bool]:
        """Toggle enabled/disabled. Returns new state or None if not found."""
        alarm = self._alarms.get(alarm_id)
        if alarm is None:
            return None
        alarm.enabled = not alarm.enabled
        self.save_alarms()
        return alarm.enabled

    def snooze_alarm(self, alarm_id: str) -> Optional[int]:
        """Snooze an alarm. Returns snooze duration in minutes or None."""
        alarm = self._alarms.get(alarm_id)
        if alarm is None:
            return None
        snooze_until = datetime.now().replace(second=0, microsecond=0)
        from datetime import timedelta
        snooze_until += timedelta(minutes=alarm.snooze_minutes)
        self._snooze_map[alarm_id] = snooze_until
        logger.info("Snoozed alarm %s until %s", alarm_id, snooze_until)
        return alarm.snooze_minutes

    # ------------------------------------------------------------------ #
    # Background monitor
    # ------------------------------------------------------------------ #

    def start_monitoring(self) -> None:
        """Start the background thread that checks alarms every second."""
        if self._monitor_thread and self._monitor_thread.is_alive():
            return
        self._stop_event.clear()
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True,
            name="alarm-monitor",
        )
        self._monitor_thread.start()
        logger.info("Alarm monitor started.")

    def stop_monitoring(self) -> None:
        """Stop the background monitoring thread."""
        self._stop_event.set()
        if self._monitor_thread:
            self._monitor_thread.join(timeout=3)
        logger.info("Alarm monitor stopped.")

    def _monitor_loop(self) -> None:
        """Internal loop: check alarms every second."""
        while not self._stop_event.is_set():
            now = datetime.now()
            for alarm in list(self._alarms.values()):
                self._check_alarm(alarm, now)
            time_module.sleep(1)

    def _check_alarm(self, alarm: Alarm, now: datetime) -> None:
        """Evaluate a single alarm and fire if due."""
        # Check snooze
        snooze_until = self._snooze_map.get(alarm.alarm_id)
        if snooze_until and now < snooze_until:
            return
        if snooze_until and now >= snooze_until:
            del self._snooze_map[alarm.alarm_id]

        if alarm.is_due(now):
            alarm.last_triggered = now
            # Disable ONCE alarms after firing
            if alarm.repeat_mode == RepeatMode.ONCE:
                alarm.enabled = False
            self.save_alarms()

            logger.info("Alarm triggered: %s (%s)", alarm.alarm_id, alarm.label)
            play_alarm_sound()

            if self._on_alarm_trigger:
                try:
                    self._on_alarm_trigger(alarm)
                except Exception as exc:  # pragma: no cover
                    logger.error("on_alarm_trigger callback raised: %s", exc)
