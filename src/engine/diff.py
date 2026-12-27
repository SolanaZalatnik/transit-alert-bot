from __future__ import annotations

from collections.abc import Iterable, Mapping

from src.providers.base import LineAlert, LineStatus


def select_notifications(
    alerts: Iterable[LineAlert],
    last_fingerprints: Mapping[str, str],
) -> list[LineAlert]:
    to_notify: list[LineAlert] = []
    for alert in alerts:
        if alert.status == LineStatus.OK:
            continue
        if last_fingerprints.get(alert.line) == alert.fingerprint:
            continue
        to_notify.append(alert)
    return to_notify
