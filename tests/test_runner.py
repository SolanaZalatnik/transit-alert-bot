from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

from src.config import BotConfig
from src.main import run_once
from src.providers.base import LineAlert, LineStatus
from src.providers.mock_feed import MockTransitProvider
from src.storage.sqlite_store import SQLiteStateStore


class FakeNotifier:
    def __init__(self) -> None:
        self.batches: list[list[LineAlert]] = []

    def send_alerts(self, alerts: list[LineAlert]) -> None:
        self.batches.append(list(alerts))


def make_config(tmp_path: Path) -> BotConfig:
    return BotConfig(
        tz=ZoneInfo("America/Argentina/Buenos_Aires"),
        lines=("Linea A", "Linea B"),
        windows=((time(7, 30), time(9, 30)),),
        state_db=tmp_path / "state.db",
        feed_url=None,
        http_timeout_s=8.0,
        telegram_token="fake",
        telegram_chat_id="123",
    )


def test_dry_run_does_not_notify_or_persist(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    provider = MockTransitProvider.from_iterable(
        [LineAlert("Linea B", LineStatus.DISRUPTION, "Demoras")]
    )
    store = SQLiteStateStore(config.state_db)
    notifier = FakeNotifier()
    now = datetime(2026, 12, 26, 8, 0, tzinfo=config.tz)

    notified = run_once(config, provider, store, notifier, now=now, dry_run=True)

    assert notified == ["Linea B"]
    assert notifier.batches == []
    assert store.get_fingerprints(config.lines) == {}


def test_deduplicates_across_runs(tmp_path: Path) -> None:
    config = make_config(tmp_path)
    provider = MockTransitProvider.from_iterable(
        [LineAlert("Linea B", LineStatus.DISRUPTION, "Demoras")]
    )
    store = SQLiteStateStore(config.state_db)
    notifier = FakeNotifier()
    now = datetime(2026, 12, 26, 8, 0, tzinfo=config.tz)

    first = run_once(config, provider, store, notifier, now=now)
    second = run_once(config, provider, store, notifier, now=now)

    assert first == ["Linea B"]
    assert second == []
    assert len(notifier.batches) == 1
