"""Unit tests for the Alarm Clock CLI application."""

from __future__ import annotations

import json
import tempfile
from datetime import datetime, time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from alarm_clock.alarm_manager import AlarmManager
from alarm_clock.models import Alarm, RepeatMode
from alarm_clock.utils import format_time_12h, parse_time


# ─────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────

@pytest.fixture
def tmp_storage(tmp_path: Path) -> Path:
    """Return a temporary path for alarm storage."""
    return tmp_path / "alarms.json"


@pytest.fixture
def manager(tmp_storage: Path) -> AlarmManager:
    """Return an AlarmManager backed by a temp file."""
    return AlarmManager(storage_path=tmp_storage)


@pytest.fixture
def sample_alarm() -> Alarm:
    """Return a simple once-off alarm."""
    return Alarm(alarm_time=time(7, 30), label="Morning", repeat_mode=RepeatMode.ONCE)


# ─────────────────────────────────────────────
# utils.parse_time
# ─────────────────────────────────────────────

class TestParseTime:
    def test_valid_time(self):
        assert parse_time("07:30") == time(7, 30)

    def test_valid_midnight(self):
        assert parse_time("00:00") == time(0, 0)

    def test_valid_end_of_day(self):
        assert parse_time("23:59") == time(23, 59)

    def test_single_digit_hour(self):
        assert parse_time("9:05") == time(9, 5)

    def test_invalid_hour(self):
        assert parse_time("25:00") is None

    def test_invalid_minute(self):
        assert parse_time("12:60") is None

    def test_invalid_format(self):
        assert parse_time("730") is None

    def test_empty_string(self):
        assert parse_time("") is None

    def test_whitespace_stripped(self):
        assert parse_time("  08:00  ") == time(8, 0)


# ─────────────────────────────────────────────
# utils.format_time_12h
# ─────────────────────────────────────────────

class TestFormatTime12h:
    def test_midnight(self):
        assert format_time_12h(time(0, 0)) == "12:00 AM"

    def test_noon(self):
        assert format_time_12h(time(12, 0)) == "12:00 PM"

    def test_morning(self):
        assert format_time_12h(time(7, 30)) == "07:30 AM"

    def test_afternoon(self):
        assert format_time_12h(time(15, 45)) == "03:45 PM"

    def test_11pm(self):
        assert format_time_12h(time(23, 59)) == "11:59 PM"


# ─────────────────────────────────────────────
# Alarm model
# ─────────────────────────────────────────────

class TestAlarmModel:
    def test_is_due_once(self, sample_alarm: Alarm):
        now = datetime.now().replace(hour=7, minute=30, second=0, microsecond=0)
        sample_alarm.last_triggered = None
        assert sample_alarm.is_due(now) is True

    def test_not_due_wrong_time(self, sample_alarm: Alarm):
        now = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
        assert sample_alarm.is_due(now) is False

    def test_not_due_when_disabled(self, sample_alarm: Alarm):
        sample_alarm.enabled = False
        now = datetime.now().replace(hour=7, minute=30, second=0, microsecond=0)
        assert sample_alarm.is_due(now) is False

    def test_not_due_already_triggered(self, sample_alarm: Alarm):
        now = datetime.now().replace(hour=7, minute=30, second=0, microsecond=0)
        sample_alarm.last_triggered = now
        assert sample_alarm.is_due(now) is False

    def test_daily_repeat(self):
        alarm = Alarm(alarm_time=time(8, 0), repeat_mode=RepeatMode.DAILY)
        now = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
        assert alarm.is_due(now) is True

    def test_weekdays_on_monday(self):
        alarm = Alarm(alarm_time=time(9, 0), repeat_mode=RepeatMode.WEEKDAYS)
        # Find a Monday
        now = datetime(2025, 1, 6, 9, 0)  # 2025-01-06 is a Monday
        assert alarm.is_due(now) is True

    def test_weekdays_on_saturday(self):
        alarm = Alarm(alarm_time=time(9, 0), repeat_mode=RepeatMode.WEEKDAYS)
        now = datetime(2025, 1, 4, 9, 0)  # 2025-01-04 is a Saturday
        assert alarm.is_due(now) is False

    def test_weekends_on_saturday(self):
        alarm = Alarm(alarm_time=time(10, 0), repeat_mode=RepeatMode.WEEKENDS)
        now = datetime(2025, 1, 4, 10, 0)  # Saturday
        assert alarm.is_due(now) is True

    def test_custom_days(self):
        alarm = Alarm(
            alarm_time=time(7, 0),
            repeat_mode=RepeatMode.CUSTOM,
            repeat_days=[0, 2, 4],  # Mon, Wed, Fri
        )
        monday = datetime(2025, 1, 6, 7, 0)   # Monday
        tuesday = datetime(2025, 1, 7, 7, 0)  # Tuesday
        assert alarm.is_due(monday) is True
        assert alarm.is_due(tuesday) is False

    def test_serialise_roundtrip(self, sample_alarm: Alarm):
        data = sample_alarm.to_dict()
        restored = Alarm.from_dict(data)
        assert restored.alarm_id == sample_alarm.alarm_id
        assert restored.alarm_time == sample_alarm.alarm_time
        assert restored.label == sample_alarm.label
        assert restored.repeat_mode == sample_alarm.repeat_mode

    def test_repeat_description_once(self, sample_alarm: Alarm):
        assert sample_alarm.repeat_description() == "Once"

    def test_repeat_description_daily(self):
        a = Alarm(alarm_time=time(6, 0), repeat_mode=RepeatMode.DAILY)
        assert a.repeat_description() == "Every day"


# ─────────────────────────────────────────────
# AlarmManager
# ─────────────────────────────────────────────

class TestAlarmManager:
    def test_add_and_list(self, manager: AlarmManager, sample_alarm: Alarm):
        manager.add_alarm(sample_alarm)
        alarms = manager.list_alarms()
        assert len(alarms) == 1
        assert alarms[0].alarm_id == sample_alarm.alarm_id

    def test_get_alarm(self, manager: AlarmManager, sample_alarm: Alarm):
        manager.add_alarm(sample_alarm)
        found = manager.get_alarm(sample_alarm.alarm_id)
        assert found is not None
        assert found.label == "Morning"

    def test_get_alarm_not_found(self, manager: AlarmManager):
        assert manager.get_alarm("nonexistent") is None

    def test_delete_alarm(self, manager: AlarmManager, sample_alarm: Alarm):
        manager.add_alarm(sample_alarm)
        result = manager.delete_alarm(sample_alarm.alarm_id)
        assert result is True
        assert manager.get_alarm(sample_alarm.alarm_id) is None

    def test_delete_nonexistent(self, manager: AlarmManager):
        assert manager.delete_alarm("ghost") is False

    def test_toggle_alarm(self, manager: AlarmManager, sample_alarm: Alarm):
        manager.add_alarm(sample_alarm)
        new_state = manager.toggle_alarm(sample_alarm.alarm_id)
        assert new_state is False  # was True, now False
        new_state = manager.toggle_alarm(sample_alarm.alarm_id)
        assert new_state is True

    def test_toggle_nonexistent(self, manager: AlarmManager):
        assert manager.toggle_alarm("ghost") is None

    def test_snooze_alarm(self, manager: AlarmManager, sample_alarm: Alarm):
        manager.add_alarm(sample_alarm)
        minutes = manager.snooze_alarm(sample_alarm.alarm_id)
        assert minutes == sample_alarm.snooze_minutes

    def test_snooze_nonexistent(self, manager: AlarmManager):
        assert manager.snooze_alarm("ghost") is None

    def test_persistence(self, tmp_storage: Path, sample_alarm: Alarm):
        """Alarms saved by one manager are loaded by a new instance."""
        mgr1 = AlarmManager(storage_path=tmp_storage)
        mgr1.add_alarm(sample_alarm)

        mgr2 = AlarmManager(storage_path=tmp_storage)
        alarms = mgr2.list_alarms()
        assert len(alarms) == 1
        assert alarms[0].alarm_id == sample_alarm.alarm_id

    def test_update_alarm(self, manager: AlarmManager, sample_alarm: Alarm):
        manager.add_alarm(sample_alarm)
        sample_alarm.label = "Updated"
        manager.update_alarm(sample_alarm)
        assert manager.get_alarm(sample_alarm.alarm_id).label == "Updated"

    def test_update_nonexistent_raises(self, manager: AlarmManager, sample_alarm: Alarm):
        with pytest.raises(KeyError):
            manager.update_alarm(sample_alarm)

    def test_list_sorted_by_time(self, manager: AlarmManager):
        a1 = Alarm(alarm_time=time(10, 0), label="Late")
        a2 = Alarm(alarm_time=time(6, 0),  label="Early")
        manager.add_alarm(a1)
        manager.add_alarm(a2)
        alarms = manager.list_alarms()
        assert alarms[0].label == "Early"
        assert alarms[1].label == "Late"

    def test_corrupt_storage_handled(self, tmp_storage: Path):
        """A corrupt JSON file should not crash the manager."""
        tmp_storage.parent.mkdir(parents=True, exist_ok=True)
        tmp_storage.write_text("not valid json", encoding="utf-8")
        mgr = AlarmManager(storage_path=tmp_storage)
        assert mgr.list_alarms() == []
