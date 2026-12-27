from __future__ import annotations

import hashlib
from dataclasses import dataclass
from enum import Enum
from typing import Protocol


class LineStatus(str, Enum):
    OK = "OK"
    DELAY = "DELAY"
    DISRUPTION = "DISRUPTION"


@dataclass(frozen=True)
class LineAlert:
    line: str
    status: LineStatus
    detail: str

    @property
    def fingerprint(self) -> str:
        payload = f"{self.line}|{self.status.value}|{self.detail.strip().lower()}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


class TransitProvider(Protocol):
    def fetch_alerts(self, lines: tuple[str, ...]) -> list[LineAlert]:
        ...
