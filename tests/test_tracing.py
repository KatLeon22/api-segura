"""3.3 c) Recorrido interno de una solicitud: verifica (y deja evidencia en el log) que
GET /documents/{id} pasa por autenticación -> consulta acotada -> decisión de autorización
con el MISMO request_id. Es instrumentación local, no IAST."""
import json
import logging


def _events(caplog, rid):
    out = []
    for rec in caplog.records:
        if rec.name == "api.trace":
            data = json.loads(rec.getMessage())
            if data["request_id"] == rid:
                out.append(data)
    return out


def test_recorrido_de_solicitud_denegada(client, bob, alice_doc_id, caplog):
    caplog.set_level(logging.INFO, logger="api.trace")
    rid = "traza0001"
    r = client.get(f"/documents/{alice_doc_id}", headers={**bob, "X-Request-ID": rid})
    assert r.status_code == 404
    assert r.headers["x-request-id"] == rid

    events = _events(caplog, rid)
    names = [e["event"] for e in events]
    assert names == [
        "http.request.start",
        "authn.result",
        "db.query",
        "authz.decision",
        "http.request.end",
    ]
    assert events[2]["op"] == "get_document_for_owner"
    assert events[3]["allowed"] is False
    for e in events:  # imprime la traza para adjuntarla como evidencia (pytest -s)
        print(json.dumps(e, ensure_ascii=False))
