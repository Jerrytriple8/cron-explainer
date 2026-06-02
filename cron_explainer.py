#!/usr/bin/env python3
"""Cron Explainer — Parse, explain, validate, and preview cron expressions."""

import argparse
import re
import sys
from datetime import datetime, timedelta
from typing import List, Optional, Tuple

__version__ = "1.0.0"

# ── ANSI Colors ──────────────────────────────────────────────────────────────

class C:
    BOLD = "\033[1m"
    DIM = "\033[2m"
    CYAN = "\033[36m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    RED = "\033[31m"
    MAGENTA = "\033[35m"
    RESET = "\033[0m"

    @staticmethod
    def disable():
        for attr in ("BOLD", "DIM", "CYAN", "GREEN", "YELLOW", "RED", "MAGENTA", "RESET"):
            setattr(C, attr, "")


# ── Constants ────────────────────────────────────────────────────────────────

DAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
DAY_ABBR = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
MONTH_NAMES = [
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]
MONTH_ABBR = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
ORDINAL_SUFFIX = {1: "st", 2: "nd", 3: "rd", 21: "st", 22: "nd", 23: "rd", 31: "st"}

PRESETS = {
    "every-minute": ("* * * * *", "Every minute"),
    "every-5-min": ("*/5 * * * *", "Every 5 minutes"),
    "every-15-min": ("*/15 * * * *", "Every 15 minutes"),
    "every-30-min": ("*/30 * * * *", "Every 30 minutes"),
    "every-hour": ("0 * * * *", "Every hour on the hour"),
    "every-2-hours": ("0 */2 * * *", "Every 2 hours"),
    "every-6-hours": ("0 */6 * * *", "Every 6 hours"),
    "every-12-hours": ("0 */12 * * *", "Every 12 hours"),
    "midnight-daily": ("0 0 * * *", "Every day at midnight"),
    "noon-daily": ("0 12 * * *", "Every day at noon"),
    "weekdays-9am": ("0 9 * * 1-5", "Weekdays at 9:00 AM"),
    "weekdays-6pm": ("0 18 * * 1-5", "Weekdays at 6:00 PM"),
    "weekends-10am": ("0 10 * * 0,6", "Weekends at 10:00 AM"),
    "monday-morning": ("0 8 * * 1", "Every Monday at 8:00 AM"),
    "friday-afternoon": ("0 16 * * 5", "Every Friday at 4:00 PM"),
    "first-of-month": ("0 0 1 * *", "First day of every month at midnight"),
    "quarterly": ("0 0 1 1,4,7,10 *", "Start of each quarter at midnight"),
    "yearly": ("0 0 1 1 *", "January 1st at midnight"),
    "every-sunday": ("0 10 * * 0", "Every Sunday at 10:00 AM"),
}


# ── Parsing ──────────────────────────────────────────────────────────────────

def expand_field(field: str, low: int, high: int) -> List[int]:
    """Expand a single cron field into a sorted list of integers."""
    values = set()
    for part in field.split(","):
        # Handle step: */5 or 1-10/2
        step = 1
        if "/" in part:
            range_part, step_str = part.split("/", 1)
            step = int(step_str)
            if step <= 0:
                raise ValueError(f"Step value must be positive, got {step}")
        else:
            range_part = part

        if range_part == "*":
            start, end = low, high
        elif "-" in range_part:
            s, e = range_part.split("-", 1)
            start, end = int(s), int(e)
        else:
            start = end = int(range_part)

        if start < low or end > high or start > end:
            raise ValueError(
                f"Value '{part}' out of range ({low}-{high})"
            )

        for v in range(start, end + 1, step):
            values.add(v)

    return sorted(values)


def parse_cron(expr: str) -> Tuple[List[int], List[int], List[int], List[int], List[int]]:
    """Parse a 5-field cron expression."""
    parts = expr.strip().split()
    if len(parts) != 5:
        raise ValueError(
            f"Expected 5 fields (minute hour day month weekday), got {len(parts)}"
        )

    minutes = expand_field(parts[0], 0, 59)
    hours = expand_field(parts[1], 0, 23)
    days = expand_field(parts[2], 1, 31)
    months = expand_field(parts[3], 1, 12)
    weekdays = expand_field(parts[4], 0, 6)

    return minutes, hours, days, months, weekdays


# ── Human-readable explanation ───────────────────────────────────────────────

def explain_field(field: str, low: int, high: int, names: Optional[List[str]] = None,
                  unit: str = "", plural_suffix: str = "s") -> str:
    """Generate human-readable explanation for a single cron field."""
    if field == "*":
        return f"every {unit}"

    # Step patterns
    if field.startswith("*/"):
        step = int(field[2:])
        if step == 1:
            return f"every {unit}"
        return f"every {step} {unit}{plural_suffix}"

    # Range with step: 1-10/2
    if "/" in field and "-" in field.split("/")[0]:
        range_part, step = field.split("/")
        s, e = range_part.split("-")
        step = int(step)
        if names:
            return f"every {step} {unit}{plural_suffix} from {names[int(s)]} through {names[int(e)]}"
        return f"every {step} {unit}{plural_suffix} from {s} through {e}"

    # List
    if "," in field:
        vals = field.split(",")
        if names:
            named = [names[int(v)] for v in vals]
            return ", ".join(named[:-1]) + f" and {named[-1]}"
        return ", ".join(vals[:-1]) + f" and {vals[-1]}"

    # Range: 1-5
    if "-" in field:
        s, e = field.split("-")
        if names:
            return f"{names[int(s)]} through {names[int(e)]}"
        return f"{s} through {e}"

    # Single value
    val = int(field)
    if names:
        return names[val]
    return str(val)


def explain_cron(expr: str) -> str:
    """Generate a full human-readable explanation of a cron expression."""
    parts = expr.strip().split()
    if len(parts) != 5:
        raise ValueError("Expected 5 fields")

    minute_part, hour_part, day_part, month_part, weekday_part = parts

    minute_desc = explain_field(minute_part, 0, 59, unit="minute")
    hour_desc = explain_field(hour_part, 0, 23, unit="hour")
    day_desc = explain_field(day_part, 1, 31, unit="day", plural_suffix="s of the month")
    month_desc = explain_field(month_part, 1, 12, names=MONTH_NAMES, unit="month")
    weekday_desc = explain_field(weekday_part, 0, 6, names=DAY_NAMES, unit="day of the week")

    # Build the sentence
    is_every_minute = minute_part == "*"
    is_every_hour = hour_part == "*"
    is_every_day = day_part == "*"
    is_every_month = month_part == "*"
    is_every_weekday = weekday_part == "*"

    # Special case: every minute
    if is_every_minute and is_every_hour and is_every_day and is_every_month and is_every_weekday:
        return "Every minute"

    # Build parts
    parts_desc = []

    # Frequency (minute + hour)
    if is_every_minute and is_every_hour:
        parts_desc.append("Every minute")
    elif is_every_minute:
        if is_every_hour:
            parts_desc.append("Every minute")
        else:
            parts_desc.append(f"Every minute during {hour_desc}")
    elif is_every_hour:
        if minute_part.startswith("*/"):
            parts_desc.append(f"{minute_desc} of every hour")
        else:
            parts_desc.append(f"Minute {minute_desc} of every hour")
    else:
        if minute_part == "0" and not is_every_hour:
            parts_desc.append(f"{hour_desc}:00")
        elif not is_every_hour:
            parts_desc.append(f"{hour_desc}:{minute_part.zfill(2)}")
        else:
            parts_desc.append(f"At minute {minute_desc}")

    # Day constraints
    if not is_every_weekday:
        if not is_every_day:
            parts_desc.append(f"on day {day_desc} and {weekday_desc}")
        else:
            parts_desc.append(f"on {weekday_desc}")
    elif not is_every_day:
        parts_desc.append(f"on day {day_desc} of the month")

    # Month
    if not is_every_month:
        parts_desc.append(f"in {month_desc}")

    sentence = ", ".join(parts_desc)

    # Try to make it more natural
    if sentence.startswith("0 *"):
        sentence = sentence  # won't happen with our logic

    return sentence


# ── Next execution times ────────────────────────────────────────────────────

def next_executions(expr: str, count: int = 5, after: Optional[datetime] = None) -> List[datetime]:
    """Calculate the next N execution times for a cron expression."""
    minutes, hours, days, months, weekdays = parse_cron(expr)

    if after is None:
        after = datetime.now()

    # Start from the next whole minute
    start = after.replace(second=0, microsecond=0) + timedelta(minutes=1)

    results = []
    current = start
    max_iterations = 525_600  # One year of minutes, safety limit
    iteration = 0

    while len(results) < count and iteration < max_iterations:
        iteration += 1
        if (current.month in months and
            current.day in days and
            current.hour in hours and
            current.minute in minutes and
            (current.weekday() + 1) % 7 in weekdays):  # Convert: Python 0=Mon → Cron 0=Sun
            results.append(current)
        current += timedelta(minutes=1)

    return results


# ── Validation ───────────────────────────────────────────────────────────────

def validate_cron(expr: str) -> Tuple[bool, Optional[str]]:
    """Validate a cron expression. Returns (is_valid, error_message)."""
    parts = expr.strip().split()
    if len(parts) != 5:
        return False, f"Expected 5 fields, got {len(parts)}. Format: minute hour day month weekday"

    field_names = ["Minutes", "Hours", "Day of month", "Month", "Day of week"]
    ranges = [(0, 59), (0, 23), (1, 31), (1, 12), (0, 6)]

    for i, (part, (low, high)) in enumerate(zip(parts, ranges)):
        try:
            expand_field(part, low, high)
        except ValueError as e:
            return False, f"{field_names[i]} field '{part}': {e}"

    return True, None


# ── Output formatting ───────────────────────────────────────────────────────

def format_output(expr: str, count: int = 5, after: Optional[datetime] = None):
    """Format the full explanation output."""
    # Validate first
    valid, err = validate_cron(expr)
    if not valid:
        print(f"\n  {C.RED}✗ Invalid expression:{C.RESET} {err}\n")
        sys.exit(1)

    explanation = explain_cron(expr)
    executions = next_executions(expr, count, after)

    print()
    print(f"  {C.CYAN}Cron:{C.RESET} {C.BOLD}{expr}{C.RESET}")
    print(f"  {'─' * (len(expr) + 10)}")
    print(f"  {C.GREEN}{explanation}{C.RESET}")
    print()

    if executions:
        print(f"  {C.YELLOW}Next {len(executions)} execution{'s' if len(executions) > 1 else ''}:{C.RESET}")
        for i, dt in enumerate(executions, 1):
            day_name = DAY_ABBR[dt.weekday() % 7]  # weekday() returns 0=Mon, we want 0=Sun
            # Actually datetime.weekday() returns 0=Mon. Cron uses 0=Sun.
            # We already filter by weekday in next_executions, so display is just cosmetic
            day_abbr = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][dt.weekday()]
            print(f"    {C.DIM}{i}.{C.RESET} {day_abbr} {dt.strftime('%Y-%m-%d %H:%M')}")
    print()


def format_presets():
    """List all available presets."""
    print(f"\n  {C.CYAN}Available Presets{C.RESET}")
    print(f"  {'─' * 40}\n")
    for name, (expr, desc) in sorted(PRESETS.items()):
        print(f"  {C.GREEN}{name:20s}{C.RESET} {C.DIM}{expr:16s}{C.RESET} {desc}")
    print()


def format_validate(expr: str):
    """Format validation output."""
    valid, err = validate_cron(expr)
    if valid:
        explanation = explain_cron(expr)
        print(f"\n  {C.GREEN}✓ Valid{C.RESET} — {explanation}\n")
    else:
        print(f"\n  {C.RED}✗ Invalid{C.RESET} — {err}\n")
    return valid


# ── CLI ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        prog="cron-explainer",
        description="🕐 Explain cron expressions in plain English",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
examples:
  cron-explainer "*/15 9-17 * * 1-5"
  cron-explainer "0 0 * * 0" --next 10
  cron-explainer --preset weekdays-9am
  cron-explainer --list-presets
  cron-explainer --validate "60 * * * *"
  cron-explainer --validate "* * * * *"
""",
    )
    parser.add_argument("expression", nargs="?", help="Cron expression to explain")
    parser.add_argument("--next", "-n", type=int, default=5, help="Number of upcoming executions to show (default: 5)")
    parser.add_argument("--preset", "-p", metavar="NAME", help="Use a named preset")
    parser.add_argument("--list-presets", "-l", action="store_true", help="List all available presets")
    parser.add_argument("--validate", "-v", metavar="EXPR", help="Validate a cron expression")
    parser.add_argument("--no-color", action="store_true", help="Disable colored output")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    args = parser.parse_args()

    if args.no_color:
        C.disable()

    if args.list_presets:
        format_presets()
        return

    if args.validate:
        ok = format_validate(args.validate)
        sys.exit(0 if ok else 1)

    if args.preset:
        if args.preset not in PRESETS:
            print(f"\n  {C.RED}Unknown preset:{C.RESET} {args.preset}")
            print(f"  Use --list-presets to see available options.\n")
            sys.exit(1)
        expr = PRESETS[args.preset][0]
        format_output(expr, args.next)
        return

    if not args.expression:
        parser.print_help()
        sys.exit(1)

    format_output(args.expression, args.next)


if __name__ == "__main__":
    main()
