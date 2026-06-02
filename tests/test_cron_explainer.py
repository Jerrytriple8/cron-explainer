"""Tests for cron_explainer."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cron_explainer import (
    expand_field,
    parse_cron,
    explain_cron,
    validate_cron,
    next_executions,
    PRESETS,
)
from datetime import datetime


def test_expand_field_star():
    result = expand_field("*", 0, 59)
    assert result == list(range(60))


def test_expand_field_step():
    result = expand_field("*/15", 0, 59)
    assert result == [0, 15, 30, 45]


def test_expand_field_range():
    result = expand_field("1-5", 0, 23)
    assert result == [1, 2, 3, 4, 5]


def test_expand_field_list():
    result = expand_field("1,3,5", 0, 23)
    assert result == [1, 3, 5]


def test_expand_field_range_step():
    result = expand_field("1-10/3", 1, 31)
    assert result == [1, 4, 7, 10]


def test_expand_field_single():
    result = expand_field("42", 0, 59)
    assert result == [42]


def test_parse_cron():
    m, h, d, mo, w = parse_cron("*/15 9-17 * * 1-5")
    assert m == [0, 15, 30, 45]
    assert h == list(range(9, 18))
    assert d == list(range(1, 32))
    assert mo == list(range(1, 13))
    assert w == [1, 2, 3, 4, 5]


def test_parse_cron_invalid():
    try:
        parse_cron("too many fields here extra")
        assert False, "Should have raised"
    except ValueError:
        pass


def test_explain_cron_every_minute():
    assert explain_cron("* * * * *") == "Every minute"


def test_explain_cron_every_hour():
    result = explain_cron("0 * * * *")
    assert "hour" in result.lower()


def test_explain_cron_weekdays():
    result = explain_cron("0 9 * * 1-5")
    assert "Monday" in result or "Monday" in result


def test_explain_cron_midnight():
    result = explain_cron("0 0 * * *")
    assert "0:00" in result or "midnight" in result.lower() or "00" in result


def test_validate_valid():
    ok, err = validate_cron("*/15 9-17 * * 1-5")
    assert ok is True
    assert err is None


def test_validate_too_few_fields():
    ok, err = validate_cron("*/15 9-17")
    assert ok is False
    assert "Expected 5 fields" in err


def test_validate_out_of_range():
    ok, err = validate_cron("60 * * * *")
    assert ok is False
    assert "out of range" in err.lower() or "60" in err


def test_validate_invalid_field():
    ok, err = validate_cron("abc * * * *")
    assert ok is False


def test_next_executions_basic():
    after = datetime(2025, 1, 6, 8, 0)  # Monday
    times = next_executions("0 9 * * 1-5", count=3, after=after)
    assert len(times) == 3
    for t in times:
        assert t.hour == 9
        assert t.minute == 0


def test_next_executions_count():
    after = datetime(2025, 1, 1, 0, 0)
    times = next_executions("0 * * * *", count=10, after=after)
    assert len(times) == 10


def test_presets_all_valid():
    for name, (expr, desc) in PRESETS.items():
        ok, err = validate_cron(expr)
        assert ok, f"Preset '{name}' has invalid expression '{expr}': {err}"


def test_presets_have_descriptions():
    for name, (expr, desc) in PRESETS.items():
        assert desc, f"Preset '{name}' has no description"
        assert expr, f"Preset '{name}' has no expression"


def test_expand_field_invalid_range():
    try:
        expand_field("60", 0, 59)
        assert False, "Should have raised"
    except ValueError:
        pass


def test_expand_field_invalid_step():
    try:
        expand_field("*/0", 0, 59)
        assert False, "Should have raised"
    except ValueError:
        pass


if __name__ == "__main__":
    tests = [v for k, v in globals().items() if k.startswith("test_") and callable(v)]
    passed = 0
    failed = 0
    for test in tests:
        try:
            test()
            print(f"  ✓ {test.__name__}")
            passed += 1
        except Exception as e:
            print(f"  ✗ {test.__name__}: {e}")
            failed += 1
    print(f"\n  {passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
