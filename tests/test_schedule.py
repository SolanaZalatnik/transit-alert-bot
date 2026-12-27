from datetime import datetime, time
from zoneinfo import ZoneInfo

from src.engine.schedule import in_departure_window


def test_inside_morning_window() -> None:
    tz = ZoneInfo("America/Argentina/Buenos_Aires")
    windows = [(time(7, 30), time(9, 30)), (time(18, 0), time(20, 0))]
    now = datetime(2026, 12, 26, 8, 15, tzinfo=tz)
    assert in_departure_window(now, windows, tz) is True


def test_outside_windows() -> None:
    tz = ZoneInfo("America/Argentina/Buenos_Aires")
    windows = [(time(7, 30), time(9, 30)), (time(18, 0), time(20, 0))]
    now = datetime(2026, 12, 26, 13, 0, tzinfo=tz)
    assert in_departure_window(now, windows, tz) is False
