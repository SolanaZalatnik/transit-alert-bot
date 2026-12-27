from __future__ import annotations

from collections.abc import Iterable

from src.providers.base import LineAlert, LineStatus


class MockTransitProvider:
    def __init__(self, alerts_by_line: dict[str, LineAlert] | None = None) -> None:
        self._alerts_by_line = alerts_by_line or {}

    @classmethod
    def from_iterable(cls, alerts: Iterable[LineAlert]) -> MockTransitProvider:
        return cls({alert.line: alert for alert in alerts})

    def fetch_alerts(self, lines: tuple[str, ...]) -> list[LineAlert]:
        results: list[LineAlert] = []
        for line in lines:
            alert = self._alerts_by_line.get(line)
            if alert is None:
                alert = LineAlert(line=line, status=LineStatus.OK, detail="Servicio normal")
            results.append(alert)
        return results
