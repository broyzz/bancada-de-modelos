"""Testes para extração via imagem."""

import json
from unittest.mock import patch

from fastapi.testclient import TestClient

from bancada_de_modelos.extrator import ResultadoExtracao, extrair_imagem
from bancada_de_modelos.main import app
from bancada_de_modelos.nota import NotaFiscal

client = TestClient(app)

_NOTA_JSON = json.dumps(
    {
        "fornecedor": "Papelaria Central",
        "cnpj": "12.345.678/0001-90",
        "data": "2024-03-15",
        "valor": "150.00",
    }
)
_OK = (_NOTA_JSON, 200, 60)


def _resultado_ok(modelo: str) -> ResultadoExtracao:
    nota = NotaFiscal(
        fornecedor="Papelaria Central",
        cnpj="12.345.678/0001-90",
        data="2024-03-15",
        valor="150.00",
    )
    return ResultadoExtracao(modelo=modelo, nota=nota, tentativas=1)


def test_extrair_imagem_usa_gemini_por_padrao() -> None:
    with patch("bancada_de_modelos.extrator._chamar_gemini_imagem", return_value=_OK) as mock:
        extrair_imagem(b"bytes da imagem", "gemini-2.0-flash")
    mock.assert_called_once()


def test_extrair_imagem_rejeita_modelo_sem_visao() -> None:
    resultado = extrair_imagem(b"bytes da imagem", "gemma3:1b")
    assert resultado.nota is None
    assert resultado.erro is not None
    assert "não suporta" in resultado.erro


def test_extrair_imagem_usa_mesmo_formato_do_texto() -> None:
    with patch("bancada_de_modelos.extrator._chamar_gemini_imagem", return_value=_OK):
        resultado = extrair_imagem(b"bytes da imagem", "gemini-2.0-flash")
    assert resultado.nota is not None
    assert isinstance(resultado.nota, NotaFiscal)
    assert resultado.nota.fornecedor == "Papelaria Central"


def test_rota_imagem_retorna_lista() -> None:
    async def _mock(imagem_bytes, modelos, mime_type="image/jpeg", limite=5):
        return [_resultado_ok(m) for m in modelos]

    with patch("bancada_de_modelos.main.comparar_imagem", side_effect=_mock):
        resp = client.post(
            "/comparacoes/imagem",
            files={"imagem": ("nota.jpg", b"bytes", "image/jpeg")},
            data={"modelos": "gemini-2.0-flash"},
        )

    assert resp.status_code == 200
    dados = resp.json()
    assert len(dados) == 1
    assert dados[0]["nota"]["fornecedor"] == "Papelaria Central"
