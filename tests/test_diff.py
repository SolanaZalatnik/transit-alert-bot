from src.engine.diff import select_notifications
from src.providers.base import LineAlert, LineStatus


def test_ignores_ok_status() -> None:
    alerts = [LineAlert("Linea A", LineStatus.OK, "Normal")]
    assert select_notifications(alerts, {}) == []


def test_suppresses_duplicate_fingerprint() -> None:
    alert = LineAlert("Linea B", LineStatus.DISRUPTION, "Interrumpida")
    assert select_notifications([alert], {"Linea B": alert.fingerprint}) == []


def test_notifies_when_detail_changes() -> None:
    prev = LineAlert("Linea B", LineStatus.DISRUPTION, "Interrumpida")
    curr = LineAlert("Linea B", LineStatus.DELAY, "Servicio limitado")
    selected = select_notifications([curr], {"Linea B": prev.fingerprint})
    assert selected == [curr]
