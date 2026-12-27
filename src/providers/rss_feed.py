from __future__ import annotations

import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from src.providers.base import LineAlert, LineStatus

DISRUPTION_KEYWORDS = (
    "interrumpido",
    "suspendido",
    "cancelado",
    "sin servicio",
    "cortado",
    "disruption",
    "suspended",
)
DELAY_KEYWORDS = (
    "demora",
    "demoras",
    "limitado",
    "reducido",
    "lento",
    "delay",
    "delays",
)


@dataclass(frozen=True)
class FeedFetcherConfig:
    timeout_s: float = 8.0
    max_retries: int = 2
    max_bytes: int = 1_000_000
    user_agent: str = "transit-alert-bot/0.1 (+https://github.com/example/transit-alert-bot)"


def classify_status(text: str) -> LineStatus:
    normalized = text.lower()
    if any(kw in normalized for kw in DISRUPTION_KEYWORDS):
        return LineStatus.DISRUPTION
    if any(kw in normalized for kw in DELAY_KEYWORDS):
        return LineStatus.DELAY
    return LineStatus.OK


def parse_rss_xml(raw_xml: bytes, lines: tuple[str, ...]) -> list[LineAlert]:
    root = _safe_parse_xml(raw_xml)
    entries = _extract_entries(root)

    best_by_line: dict[str, LineAlert] = {}
    rank = {LineStatus.OK: 0, LineStatus.DELAY: 1, LineStatus.DISRUPTION: 2}

    for title, summary in entries:
        combined = f"{title} ? {summary}".strip(" ?")
        combined_lower = combined.lower()
        status = classify_status(combined)
        if status == LineStatus.OK:
            continue

        for line in lines:
            if line.lower() not in combined_lower:
                continue
            candidate = LineAlert(line=line, status=status, detail=combined[:240])
            current = best_by_line.get(line)
            if current is None or rank[candidate.status] > rank[current.status]:
                best_by_line[line] = candidate

    return [
        best_by_line.get(
            line,
            LineAlert(line=line, status=LineStatus.OK, detail="Sin incidencias en el feed"),
        )
        for line in lines
    ]


def _safe_parse_xml(raw_xml: bytes) -> ET.Element:
    upper = raw_xml[:4096].upper()
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise ValueError("Feed XML rechazado por contener DOCTYPE o ENTITY")
    return ET.fromstring(raw_xml)


def _extract_entries(root: ET.Element) -> list[tuple[str, str]]:
    entries: list[tuple[str, str]] = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        desc = (item.findtext("description") or "").strip()
        entries.append((title, desc))

    if entries:
        return entries

    for elem in root.iter():
        if elem.tag.endswith("entry"):
            title = ""
            summary = ""
            for child in elem:
                tag = child.tag.split("}")[-1]
                if tag == "title" and child.text:
                    title = child.text.strip()
                elif tag in {"summary", "content"} and child.text:
                    summary = child.text.strip()
            entries.append((title, summary))
    return entries


class RssTransitProvider:
    def __init__(self, feed_url: str, timeout_s: float = 8.0, max_retries: int = 2) -> None:
        parsed = urllib.parse.urlparse(feed_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError(f"URL de feed inv?lida: {feed_url}")
        self.feed_url = feed_url
        self.config = FeedFetcherConfig(timeout_s=timeout_s, max_retries=max_retries)

    def fetch_bytes(self) -> bytes:
        last_err: Exception | None = None
        for attempt in range(1, self.config.max_retries + 1):
            req = urllib.request.Request(
                self.feed_url,
                headers={"User-Agent": self.config.user_agent, "Accept": "application/rss+xml, */*"},
                method="GET",
            )
            try:
                with urllib.request.urlopen(req, timeout=self.config.timeout_s) as resp:
                    payload = resp.read(self.config.max_bytes + 1)
                    if len(payload) > self.config.max_bytes:
                        raise ValueError("El feed excedi? el tama?o m?ximo permitido")
                    return payload
            except (urllib.error.URLError, TimeoutError, ValueError) as exc:
                last_err = exc
                if attempt < self.config.max_retries:
                    time.sleep(0.25 * attempt)

        raise RuntimeError(f"No se pudo obtener el feed RSS: {self.feed_url}") from last_err

    def fetch_alerts(self, lines: tuple[str, ...]) -> list[LineAlert]:
        return parse_rss_xml(self.fetch_bytes(), lines)
