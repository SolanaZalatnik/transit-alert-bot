from __future__ import annotations

import argparse
import json
import logging
from datetime import datetime

from src.config import BotConfig
from src.engine.diff import select_notifications
from src.engine.schedule import in_departure_window
from src.notifiers.telegram import Notifier, TelegramNotifier
from src.providers.base import TransitProvider
from src.providers.mock_feed import MockTransitProvider
from src.providers.rss_feed import RssTransitProvider
from src.storage.sqlite_store import SQLiteStateStore

logger = logging.getLogger("transit_alert_bot")


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")


def log_event(event: str, **fields: object) -> None:
    logger.info(json.dumps({"event": event, **fields}, ensure_ascii=False))


def run_once(
    config: BotConfig,
    provider: TransitProvider,
    store: SQLiteStateStore,
    notifier: Notifier | None,
    *,
    now: datetime,
    dry_run: bool = False,
    ignore_schedule: bool = False,
) -> list[str]:
    if not ignore_schedule and not in_departure_window(now, config.windows, config.tz):
        log_event("skipped_outside_window", at=now.isoformat())
        return []

    alerts = provider.fetch_alerts(config.lines)
    last_fps = store.get_fingerprints(config.lines)
    to_notify = select_notifications(alerts, last_fps)

    if not to_notify:
        log_event("no_new_alerts", checked_lines=len(alerts), dry_run=dry_run)
        return []

    if dry_run:
        log_event(
            "dry_run_alerts",
            count=len(to_notify),
            alerts=[{"line": a.line, "status": a.status.value, "detail": a.detail} for a in to_notify],
        )
        return [a.line for a in to_notify]

    if notifier is None:
        raise RuntimeError("Falta configurar TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID")

    notifier.send_alerts(to_notify)

    for alert in alerts:
        store.upsert_state(alert.line, alert.status.value, alert.fingerprint)

    log_event("alerts_sent", count=len(to_notify), lines=[a.line for a in to_notify])
    return [a.line for a in to_notify]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Bot de alertas de transporte")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--ignore-schedule", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    configure_logging()
    args = build_parser().parse_args(argv)
    config = BotConfig.from_env()

    provider: TransitProvider
    if config.feed_url:
        provider = RssTransitProvider(config.feed_url, timeout_s=config.http_timeout_s)
    else:
        provider = MockTransitProvider()

    store = SQLiteStateStore(config.state_db)
    notifier: Notifier | None = None
    if config.telegram_token and config.telegram_chat_id:
        notifier = TelegramNotifier(config.telegram_token, config.telegram_chat_id)

    now = datetime.now(config.tz)
    run_once(
        config,
        provider,
        store,
        notifier,
        now=now,
        dry_run=args.dry_run,
        ignore_schedule=args.ignore_schedule,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
