from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import time
from pathlib import Path
from zoneinfo import ZoneInfo


def parse_windows(raw: str) -> list[tuple[time, time]]:
    windows: list[tuple[time, time]] = []
    for chunk in raw.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        start_str, end_str = chunk.split("-", maxsplit=1)
        sh, sm = (int(x) for x in start_str.strip().split(":"))
        eh, em = (int(x) for x in end_str.strip().split(":"))
        windows.append((time(sh, sm), time(eh, em)))
    return windows


@dataclass(frozen=True)
class BotConfig:
    tz: ZoneInfo
    lines: tuple[str, ...]
    windows: tuple[tuple[time, time], ...]
    state_db: Path
    feed_url: str | None
    http_timeout_s: float
    telegram_token: str | None
    telegram_chat_id: str | None

    @classmethod
    def from_env(cls) -> BotConfig:
        tz_name = os.getenv("BOT_TZ", "America/Argentina/Buenos_Aires")
        lines_raw = os.getenv("BOT_LINES", "Linea A,Linea B,Sarmiento")
        windows_raw = os.getenv("BOT_WINDOWS", "07:30-09:30,18:00-20:00")
        db_path = Path(os.getenv("BOT_STATE_DB", "state/alerts.db"))
        feed_url = os.getenv("BOT_FEED_URL") or None
        timeout_raw = os.getenv("BOT_HTTP_TIMEOUT_S", "8.0")
        http_timeout_s = max(1.0, float(timeout_raw))
        token = os.getenv("TELEGRAM_BOT_TOKEN") or None
        chat_id = os.getenv("TELEGRAM_CHAT_ID") or None

        lines = tuple(x.strip() for x in lines_raw.split(",") if x.strip())
        windows = tuple(parse_windows(windows_raw))
        return cls(
            tz=ZoneInfo(tz_name),
            lines=lines,
            windows=windows,
            state_db=db_path,
            feed_url=feed_url,
            http_timeout_s=http_timeout_s,
            telegram_token=token,
            telegram_chat_id=chat_id,
        )
