from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Protocol

from src.providers.base import LineAlert


class Notifier(Protocol):
    def send_alerts(self, alerts: list[LineAlert]) -> None: ...


class TelegramNotifier:
    def __init__(
        self,
        token: str,
        chat_id: str,
        timeout_s: float = 10.0,
        max_retries: int = 3,
    ) -> None:
        self.token = token
        self.chat_id = chat_id
        self.timeout_s = timeout_s
        self.max_retries = max_retries

    @staticmethod
    def format_message(alerts: list[LineAlert]) -> str:
        lines = ["?? *Alertas de transporte*"]
        for alert in alerts:
            lines.append(f"? *{alert.line}* ({alert.status.value}): {alert.detail}")
        return "\n".join(lines)

    def send_alerts(self, alerts: list[LineAlert]) -> None:
        if not alerts:
            return
        url = f"https://api.telegram.org/bot{self.token}/sendMessage"
        payload = json.dumps(
            {
                "chat_id": self.chat_id,
                "text": self.format_message(alerts),
                "parse_mode": "Markdown",
            }
        ).encode("utf-8")

        last_err: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            req = urllib.request.Request(
                url,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                    if 200 <= resp.status < 300:
                        return
            except (urllib.error.URLError, TimeoutError) as exc:
                last_err = exc
                if attempt < self.max_retries:
                    time.sleep(0.5 * attempt)

        raise RuntimeError(f"Fall? el env?o a Telegram tras {self.max_retries} intentos") from last_err
