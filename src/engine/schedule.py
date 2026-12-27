from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, time
from zoneinfo import ZoneInfo


def in_departure_window(
    now: datetime,
    windows: Sequence[tuple[time, time]],
    tz: ZoneInfo,
) -> bool:
    if not windows:
        return False
    aware_now = now.replace(tzinfo=tz) if now.tzinfo is None else now.astimezone(tz)
    current = aware_now.timetz().replace(tzinfo=None)
    return any(start <= current <= end for start, end in windows)
