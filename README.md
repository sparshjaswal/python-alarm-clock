# ⏰ Alarm Clock CLI

A feature-rich, cross-platform **command-line alarm clock** built with pure Python (standard library only — no third-party dependencies required).

Two interfaces are provided:

| Interface | Command | Description |
|---|---|---|
| **Non-interactive CLI** | `alarm <sub-command>` | Run single commands directly from your shell |
| **Interactive TUI** | `alarm-clock` | Full menu-driven terminal UI |

---

## Features

| Feature | Details |
|---|---|
| **Multiple alarms** | Create, edit, delete, and list as many alarms as you need |
| **Repeat modes** | Once, Daily, Weekdays (Mon–Fri), Weekends (Sat–Sun), Custom days |
| **Snooze** | Per-alarm configurable snooze duration (1–60 min) |
| **Enable / Disable** | Toggle any alarm without deleting it |
| **Persistence** | Alarms are saved to `~/.alarm_clock/alarms.json` |
| **Audio** | Cross-platform sound (macOS `afplay`, Linux `paplay`/`aplay`/`beep`, Windows `winsound`, terminal bell fallback) |
| **Coloured UI** | ANSI colour output (auto-disabled when stdout is not a TTY) |
| **Graceful shutdown** | SIGINT / SIGTERM handled cleanly |

---

## Requirements

- Python **3.9+**
- No third-party packages required

---

## Installation

```bash
# Clone / download the project, then:
cd alarm_clock

# (Optional) create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install in editable mode (exposes both 'alarm' and 'alarm-clock' commands)
pip install -e .
```

After installation, two shell commands are available:

```bash
alarm --help        # non-interactive sub-command interface
alarm-clock         # interactive TUI menu
```

---

## 🚀 Non-Interactive CLI Commands (`alarm`)

Use the `alarm` command to manage alarms directly from your shell — no menus required.

### `alarm add` — Add a new alarm

```bash
alarm add "<HH:MM>" [--label <LABEL>] [--repeat <MODE>] [--snooze <MINUTES>]
```

| Argument / Flag | Required | Default | Description |
|---|---|---|---|
| `TIME` | ✅ | — | Alarm time in 24-hour `HH:MM` format |
| `--label`, `-l` | ❌ | `Alarm` | Human-readable label |
| `--repeat`, `-r` | ❌ | `once` | Repeat mode: `once` \| `daily` \| `weekdays` \| `weekends` |
| `--snooze`, `-s` | ❌ | `5` | Snooze duration in minutes (1–60) |

**Examples:**

```bash
# Add a one-time alarm at 07:00 with a label
alarm add "07:00" --label "Gym"

# Add a daily alarm at 09:00
alarm add "09:00" --repeat daily

# Add a weekday alarm at 06:30 with a 10-minute snooze
alarm add "06:30" --label "Work" --repeat weekdays --snooze 10

# Add a weekend alarm
alarm add "08:00" --label "Weekend lie-in" --repeat weekends
```

---

### `alarm list` — List all alarms

```bash
alarm list
```

Displays a table of all configured alarms with their index, ID, time, label, repeat mode, next trigger, and status.

**Example output:**

```
  #    ID         Time         Label                  Repeat         Next Trigger         Status
  ────────────────────────────────────────────────────────────────────────────────────────────────
  1    a1b2c3d4   07:00 AM     Gym                    Once           2026-06-09 07:00     ● ON
  2    e5f6g7h8   09:00 AM     Alarm                  Every day      2026-06-08 09:00     ● ON

  2/2 alarm(s) active.
```

---

### `alarm remove` — Remove an alarm

```bash
alarm remove <INDEX_OR_ID>
alarm delete <INDEX_OR_ID>   # alias
alarm rm <INDEX_OR_ID>        # alias
```

| Argument | Description |
|---|---|
| `INDEX_OR_ID` | The **1-based index** shown in `alarm list`, or the alarm's **short ID** |

**Examples:**

```bash
# Remove the first alarm in the list
alarm remove 1

# Remove by short alarm ID
alarm remove a1b2c3d4

# Using aliases
alarm delete 2
alarm rm a1b2c3d4
```

---

### `alarm snooze` — Snooze an alarm

```bash
alarm snooze <MINUTES> [--id <ALARM_ID>]
```

| Argument / Flag | Required | Default | Description |
|---|---|---|---|
| `MINUTES` | ✅ | — | Number of minutes to snooze |
| `--id` | ❌ | first enabled alarm | Short alarm ID to snooze |

**Examples:**

```bash
# Snooze the first enabled alarm for 10 minutes
alarm snooze 10

# Snooze a specific alarm by ID for 5 minutes
alarm snooze 5 --id a1b2c3d4
```

---

### `alarm toggle` — Enable or disable an alarm

```bash
alarm toggle <INDEX_OR_ID>
```

**Examples:**

```bash
# Toggle the second alarm in the list
alarm toggle 2

# Toggle by alarm ID
alarm toggle a1b2c3d4
```

---

### Quick Reference — All Commands

```bash
# ── Add alarms ──────────────────────────────────────────────────────────────
alarm add "07:00" --label "Gym"              # one-time alarm with label
alarm add "09:00" --repeat daily             # daily alarm
alarm add "06:30" --label "Work" --repeat weekdays --snooze 10
alarm add "08:00" --label "Weekend" --repeat weekends

# ── View alarms ─────────────────────────────────────────────────────────────
alarm list

# ── Remove alarms ───────────────────────────────────────────────────────────
alarm remove 1                               # by list index (1-based)
alarm remove a1b2c3d4                        # by short ID
alarm delete 2                               # alias for remove
alarm rm 3                                   # alias for remove

# ── Snooze alarms ───────────────────────────────────────────────────────────
alarm snooze 10                              # snooze first enabled alarm
alarm snooze 5 --id a1b2c3d4                 # snooze specific alarm

# ── Toggle alarms ───────────────────────────────────────────────────────────
alarm toggle 1                               # enable/disable by index
alarm toggle a1b2c3d4                        # enable/disable by ID

# ── Help ────────────────────────────────────────────────────────────────────
alarm --help
alarm add --help
alarm remove --help
alarm snooze --help
```

---

## 🖥️ Interactive TUI (`alarm-clock`)

For a full menu-driven experience, launch the interactive interface:

```bash
alarm-clock
# or
python alarm_clock.py
# or
python -m alarm_clock
```

Once started you will see an interactive menu:

```
  ═══════════════ ⏰  Alarm Clock  [07:45:12] ════════════════

  1. List alarms          (2/3 active)
  2. Add alarm
  3. Toggle alarm (on/off)
  4. Delete alarm
  5. Snooze alarm
  6. Edit alarm
  7. Show current time
  0. Exit
```

### Adding an alarm (interactive)

1. Choose **2** from the menu.
2. Enter the time in **HH:MM** (24-hour) format, e.g. `07:30`.
3. Enter a label (e.g. `Wake up`).
4. Choose a repeat mode.
5. Set the snooze duration.

The alarm runs in the background while you continue using the menu.

### When an alarm fires

The terminal bell sounds and a notification banner is printed:

```
  ★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★
  ⏰  ALARM: Wake up
      Time: 07:30 AM
  ★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★★

  To snooze, choose option 5 and enter ID: a1b2c3d4
```

---

## Running Tests

```bash
# Install pytest (one-time)
pip install pytest pytest-cov

# Run all tests
pytest

# Run with coverage report
pytest --cov=alarm_clock --cov-report=term-missing
```

---

## Project Structure

```
alarm_clock/
├── alarm_clock.py              # Entry point (main + alarm_cmd)
├── pyproject.toml              # Build & tool config
├── requirements.txt            # (no runtime deps)
├── README.md
├── alarm_clock/                # Application package
│   ├── __init__.py
│   ├── alarm_cli_commands.py   # Non-interactive 'alarm' sub-commands
│   ├── cli.py                  # Interactive TUI menus
│   ├── alarm_manager.py        # CRUD + background monitor
│   ├── models.py               # Alarm dataclass & RepeatMode
│   ├── sound.py                # Cross-platform audio
│   └── utils.py                # Helpers (parsing, colours, formatting)
└── tests/
    ├── __init__.py
    └── test_alarm_clock.py     # Comprehensive unit tests
```

---

## Alarm Storage

Alarms are persisted to `~/.alarm_clock/alarms.json` automatically. Both the `alarm` and `alarm-clock` interfaces share the same storage file, so changes made via one are immediately visible in the other.

---

## License

MIT
