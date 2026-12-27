from __future__ import annotations

import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from src.providers.base import LineStatus
from src.providers.rss_feed import RssTransitProvider, parse_rss_xml

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "sample_transit.xml"


def test_parse_rss_fixture_maps_lines() -> None:
    raw = FIXTURE_PATH.read_bytes()
    alerts = parse_rss_xml(raw, ("Linea A", "Linea B", "Sarmiento"))
    by_line = {a.line: a for a in alerts}

    assert by_line["Linea A"].status == LineStatus.OK
    assert by_line["Linea B"].status == LineStatus.DISRUPTION
    assert by_line["Sarmiento"].status == LineStatus.DELAY


def test_rejects_doctype_xml() -> None:
    xxe_xml = b'<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><rss/>'
    with pytest.raises(ValueError, match="DOCTYPE"):
        parse_rss_xml(xxe_xml, ("Linea A",))


def test_http_provider_with_local_server() -> None:
    payload = FIXTURE_PATH.read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "application/rss+xml")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format: str, *args: object) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        provider = RssTransitProvider(f"http://127.0.0.1:{port}/feed.xml", timeout_s=2.0, max_retries=1)
        alerts = provider.fetch_alerts(("Linea B",))
        assert alerts[0].status == LineStatus.DISRUPTION
    finally:
        server.shutdown()
        server.server_close()


def test_http_provider_times_out_cleanly() -> None:
    class SlowHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            time.sleep(0.5)
            self.send_response(200)
            self.end_headers()

        def log_message(self, format: str, *args: object) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), SlowHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        provider = RssTransitProvider(f"http://127.0.0.1:{port}/slow.xml", timeout_s=0.1, max_retries=1)
        with pytest.raises(RuntimeError, match="No se pudo obtener el feed RSS"):
            provider.fetch_alerts(("Linea A",))
    finally:
        server.shutdown()
        server.server_close()
