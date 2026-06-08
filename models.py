"""Data models for the Alarm Clock application."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, time
from enum import Enum
from typing import List, Optional


class RepeatMode(Enum):
    """Alarm repeat modes."""
    ONCE = "once"
    DAILY = "daily"
    WEEKDAYS = "weekdays"       # Mon-Fri
    WEEKENDS = "weekends"       # Sat-Sun
    CUSTOM = "custom"           # Specific days


DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAY_ABBR  = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


@dataclass
class Alarm:
    """Represents a single alarm."""

    alarm_time: time
    label: str = "Alarm"
    enabled: bool = True
    repeat_mode: RepeatMode = RepeatMode.ONCE
    repeat_days: List[int] = field(default_factory=list)  # 0=Mon … 6=Sun
    snooze_minutes: int = 5
    alarm_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    created_at: datetime = field(default_factory=datetime.now)
    last_triggered: Optional[datetime] = None

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def is_due(self, now: Optional[datetime] = None) -> bool:
        """Return True if the alarm should fire at *now* (minute precision)."""
        now = now or datetime.now()
        if not self.enabled:
            return False

        # Time match (hour + minute only)
        if now.hour != self.alarm_time.hour or now.minute != self.alarm_time.minute:
            return False

        # Avoid double-triggering within the same minute
        if self.last_triggered and self.last_triggered.minute == now.minute \
                and self.last_triggered.hour == now.hour \
                and self.last_triggered.date() == now.date():
            return False

        weekday = now.weekday()  # 0=Mon … 6=Sun

        if self.repeat_mode == RepeatMode.ONCE:
            return True
        if self.repeat_mode == RepeatMode.DAILY:
            return True
        if self.repeat_mode == RepeatMode.WEEKDAYS:
            return weekday < 5
        if self.repeat_mode == RepeatMode.WEEKENDS:
            return weekday >= 5
        if self.repeat_mode == RepeatMode.CUSTOM:
            return weekday in self.repeat_days

        return False

    def next_trigger(self, now: Optional[datetime] = None) -> Optional[str]:
        """Return a human-readable string for when this alarm will next fire."""
        from datetime import timedelta

        now = now or datetime.now()
        if not self.enabled:
            return "Disabled"

        alarm_dt = now.replace(
            hour=self.alarm_time.hour,
            minute=self.alarm_time.minute,
            second=0,
            microsecond=0,
        )

        if self.repeat_mode == RepeatMode.ONCE:
            if alarm_dt <= now:
                alarm_dt += timedelta(days=1)
            return alarm_dt.strftime("%Y-%m-%d %H:%M")

        if self.repeat_mode == RepeatMode.DAILY:
            if alarm_dt <= now:
                alarm_dt += timedelta(days=1)
            return alarm_dt.strftime("%Y-%m-%d %H:%M")

        if self.repeat_mode in (RepeatMode.WEEKDAYS, RepeatMode.WEEKENDS, RepeatMode.CUSTOM):
            valid_days = (
                list(range(5)) if self.repeat_mode == RepeatMode.WEEKDAYS
                else list(range(5, 7)) if self.repeat_mode == RepeatMode.WEEKENDS
                else self.repeat_days
            )
            if not valid_days:
                return "No days selected"

            for offset in range(8):
                candidate = alarm_dt + timedelta(days=offset)
                if candidate <= now:
                    continue
                if candidate.weekday() in valid_days:
                    return candidate.strftime("%Y-%m-%d %H:%M")

        return "Unknown"

    def repeat_description(self) -> str:
        """Return a short human-readable repeat description."""
        if self.repeat_mode == RepeatMode.ONCE:
            return "Once"
        if self.repeat_mode == RepeatMode.DAILY:
            return "Every day"
        if self.repeat_mode == RepeatMode.WEEKDAYS:
            return "Mon–Fri"
        if self.repeat_mode == RepeatMode.WEEKENDS:
            return "Sat–Sun"
        if self.repeat_mode == RepeatMode.CUSTOM:
            return ", ".join(DAY_ABBR[d] for d in sorted(self.repeat_days)) or "None"
        return ""

    def to_dict(self) -> dict:
        """Serialise to a JSON-compatible dictionary."""
        return {
            "alarm_id": self.alarm_id,
            "alarm_time": self.alarm_time.strftime("%H:%M"),
            "label": self.label,
            "enabled": self.enabled,
            "repeat_mode": self.repeat_mode.value,
            "repeat_days": self.repeat_days,
            "snooze_minutes": self.snooze_minutes,
            "created_at": self.created_at.isoformat(),
            "last_triggered": self.last_triggered.isoformat() if self.last_triggered else None,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Alarm":
        """Deserialise from a dictionary (e.g. loaded from JSON)."""
        alarm_time_parts = data["alarm_time"].split(":")
        return cls(
            alarm_id=data.get("alarm_id", str(uuid.uuid4())[:8]),
            alarm_time=time(int(alarm_time_parts[0]), int(alarm_time_parts[1])),
            label=data.get("label", "Alarm"),
            enabled=data.get("enabled", True),
            repeat_mode=RepeatMode(data.get("repeat_mode", "once")),
            repeat_days=data.get("repeat_days", []),
            snooze_minutes=data.get("snooze_minutes", 5),
            created_at=datetime.fromisoformat(data["created_at"]) if data.get("created_at") else datetime.now(),
            last_triggered=datetime.fromisoformat(data["last_triggered"]) if data.get("last_triggered") else None,
        )
