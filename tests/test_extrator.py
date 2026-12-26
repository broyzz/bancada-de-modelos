import json
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from bancada_de_modelos.extrator import extrair
from bancada_de_modelos.nota import NotaFiscal

_NOTA_JSON = json.dumps(
    {
        "fornecedor": "Papelaria Central",
        "cnpj": "12.345.678/0001-90",
        "data": "2024-03-15",
        "valor": "150.00",
    }
)


def test_extrair_retorna_nota_valida() -> None:
    with patch("bancada_de_modelos.extrator._chamar_modelo", return_value=_NOTA_JSON):
        nota = extrair("texto qualquer", "gemini-2.0-flash")
    assert isinstance(nota, NotaFiscal)
    assert nota.fornecedor == "Papelaria Central"


def test_extrair_levanta_erro_em_json_invalido() -> None:
    with (
        patch("bancada_de_modelos.extrator._chamar_modelo", return_value="não é json"),
        pytest.raises(json.JSONDecodeError),
    ):
        extrair("texto qualquer", "gemini-2.0-flash")


def test_extrair_levanta_erro_com_valor_negativo() -> None:
    invalido = json.dumps(
        {
            "fornecedor": "Acme",
            "cnpj": "12.345.678/0001-90",
            "data": "2024-01-01",
            "valor": "-50.00",
        }
    )
    with (
        patch("bancada_de_modelos.extrator._chamar_modelo", return_value=invalido),
        pytest.raises(ValidationError),
    ):
        extrair("texto qualquer", "gemini-2.0-flash")


def test_chamar_modelo_escolhe_gemini_para_modelos_gemini() -> None:
    with patch("bancada_de_modelos.extrator._chamar_gemini", return_value=_NOTA_JSON) as mock:
        extrair("texto", "gemini-2.0-flash")
    mock.assert_called_once()


def test_chamar_modelo_escolhe_ollama_para_outros_modelos() -> None:
    with patch("bancada_de_modelos.extrator._chamar_ollama", return_value=_NOTA_JSON) as mock:
        extrair("texto", "gemma3:1b")
    mock.assert_called_once()
