# 🕐 Cron Explainer

A Python CLI tool that parses, explains, and validates cron expressions in human-readable language. Never stare at `*/5 * * * *` again wondering what it means.

## Features

- **Explain** any cron expression in plain English
- **Show next N execution times** for any schedule
- **Generate** cron expressions from common presets
- **Validate** cron expressions with helpful error messages
- **Watch mode** — show upcoming executions in real-time
- Colorful, readable terminal output

## Installation

```bash
pip install cron-explainer
```

Or run directly:

```bash
python cron_explainer.py "*/15 9-17 * * 1-5"
```

## Usage

### Explain a cron expression

```bash
$ python cron_explainer.py "*/15 9-17 * * 1-5"

  Cron: */15 9-17 * * 1-5
  ─────────────────────────────────
  Every 15 minutes, between 09:00 and 17:59, Monday through Friday

  Next 5 executions:
    1. Mon 2025-01-06 09:00
    2. Mon 2025-01-06 09:15
    3. Mon 2025-01-06 09:30
    4. Mon 2025-01-06 09:45
    5. Mon 2025-01-06 10:00
```

### Show more upcoming executions

```bash
python cron_explainer.py "0 0 * * 0" --next 10
```

### Use presets

```bash
python cron_explainer.py --preset weekdays-9am
python cron_explainer.py --preset every-hour
python cron_explainer.py --preset midnight-daily
```

### List all presets

```bash
python cron_explainer.py --list-presets
```

### Validate an expression

```bash
python cron_explainer.py --validate "60 * * * *"
# Error: Minutes field '60' out of range (0-59)
```

## Presets

| Preset | Expression | Description |
|--------|-----------|-------------|
| `every-minute` | `* * * * *` | Every minute |
| `every-5-min` | `*/5 * * * *` | Every 5 minutes |
| `every-15-min` | `*/15 * * * *` | Every 15 minutes |
| `every-hour` | `0 * * * *` | Every hour |
| `every-6-hours` | `0 */6 * * *` | Every 6 hours |
| `midnight-daily` | `0 0 * * *` | Every day at midnight |
| `noon-daily` | `0 12 * * *` | Every day at noon |
| `weekdays-9am` | `0 9 * * 1-5` | Weekdays at 9 AM |
| `weekends-10am` | `0 10 * * 0,6` | Weekends at 10 AM |
| `first-of-month` | `0 0 1 * *` | First day of every month |
| `quarterly` | `0 0 1 1,4,7,10 *` | Start of each quarter |
| `yearly` | `0 0 1 1 *` | January 1st at midnight |

## Cron Format Reference

```
┌───────────── minute (0 - 59)
│ ┌───────────── hour (0 - 23)
│ │ ┌───────────── day of month (1 - 31)
│ │ │ ┌───────────── month (1 - 12)
│ │ │ │ ┌───────────── day of week (0 - 6, Sunday=0)
│ │ │ │ │
* * * * *
```

Special characters:
- `*` — any value
- `,` — value list (e.g., `1,3,5`)
- `-` — range (e.g., `1-5`)
- `/` — step (e.g., `*/5`)

## License

MIT
