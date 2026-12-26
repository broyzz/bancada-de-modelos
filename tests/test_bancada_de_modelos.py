from fastapi.testclient import TestClient

from bancada_de_modelos.main import app


def test_health() -> None:
    resposta = TestClient(app).get("/health")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}
