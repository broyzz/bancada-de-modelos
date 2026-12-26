from unittest.mock import patch

from fastapi.testclient import TestClient

from bancada_de_modelos.extrator import ResultadoExtracao
from bancada_de_modelos.main import app
from bancada_de_modelos.nota import NotaFiscal

client = TestClient(app)


def _resultado_ok(modelo: str) -> ResultadoExtracao:
    nota = NotaFiscal(
        fornecedor="Papelaria Central",
        cnpj="12.345.678/0001-90",
        data="2024-03-15",
        valor="150.00",
    )
    return ResultadoExtracao(modelo=modelo, nota=nota, tentativas=1)


def test_rota_comparacoes_retorna_lista() -> None:
    async def _comparar_mock(texto: str, modelos: list[str], limite: int = 5):
        return [_resultado_ok(m) for m in modelos]

    with patch("bancada_de_modelos.main.comparar", side_effect=_comparar_mock):
        resp = client.post("/comparacoes", json={"texto": "nota", "modelos": ["gemini-2.0-flash"]})

    assert resp.status_code == 200
    dados = resp.json()
    assert len(dados) == 1
    assert dados[0]["modelo"] == "gemini-2.0-flash"
    assert dados[0]["nota"]["fornecedor"] == "Papelaria Central"
