import json
from unittest.mock import patch

from bancada_de_modelos.extrator import ResultadoExtracao, extrair

_NOTA_JSON = json.dumps(
    {
        "fornecedor": "Papelaria Central",
        "cnpj": "12.345.678/0001-90",
        "data": "2024-03-15",
        "valor": "150.00",
    }
)

_NOTA_INVALIDA_JSON = json.dumps(
    {
        "fornecedor": "Acme",
        "cnpj": "12.345.678/0001-90",
        "data": "2024-01-01",
        "valor": "-50.00",
    }
)


def test_extrair_retorna_nota_valida_em_uma_tentativa() -> None:
    with patch("bancada_de_modelos.extrator._chamar_modelo", return_value=_NOTA_JSON):
        resultado = extrair("texto qualquer", "gemini-2.0-flash")
    assert resultado.nota is not None
    assert resultado.nota.fornecedor == "Papelaria Central"
    assert resultado.tentativas == 1
    assert resultado.erro is None


def test_extrair_tenta_novamente_apos_resposta_invalida() -> None:
    with patch(
        "bancada_de_modelos.extrator._chamar_modelo",
        side_effect=[_NOTA_INVALIDA_JSON, _NOTA_JSON],
    ):
        resultado = extrair("texto", "gemini-2.0-flash")
    assert resultado.nota is not None
    assert resultado.tentativas == 2
    assert resultado.erro is None


def test_extrair_registra_erro_quando_ambas_tentativas_falham() -> None:
    with patch(
        "bancada_de_modelos.extrator._chamar_modelo",
        side_effect=[_NOTA_INVALIDA_JSON, _NOTA_INVALIDA_JSON],
    ):
        resultado = extrair("texto", "gemini-2.0-flash")
    assert resultado.nota is None
    assert resultado.tentativas == 2
    assert resultado.erro is not None


def test_extrair_registra_erro_em_json_invalido() -> None:
    with patch("bancada_de_modelos.extrator._chamar_modelo", side_effect=["não json", "não json"]):
        resultado = extrair("texto", "gemini-2.0-flash")
    assert resultado.nota is None
    assert resultado.erro is not None


def test_resultado_tem_campo_modelo() -> None:
    with patch("bancada_de_modelos.extrator._chamar_modelo", return_value=_NOTA_JSON):
        resultado = extrair("texto", "gemini-2.0-flash")
    assert resultado.modelo == "gemini-2.0-flash"


def test_chamar_modelo_escolhe_gemini() -> None:
    with patch("bancada_de_modelos.extrator._chamar_gemini", return_value=_NOTA_JSON) as mock:
        extrair("texto", "gemini-2.0-flash")
    mock.assert_called()


def test_chamar_modelo_escolhe_ollama() -> None:
    with patch("bancada_de_modelos.extrator._chamar_ollama", return_value=_NOTA_JSON) as mock:
        extrair("texto", "gemma3:1b")
    mock.assert_called()


# Mantém compatibilidade com o critério de aceite R3
def test_resultado_e_aceito_e_registra_duas_tentativas() -> None:
    with patch(
        "bancada_de_modelos.extrator._chamar_modelo",
        side_effect=[_NOTA_INVALIDA_JSON, _NOTA_JSON],
    ):
        resultado = extrair("texto", "gemini-2.0-flash")
    assert isinstance(resultado, ResultadoExtracao)
    assert resultado.nota is not None
    assert resultado.tentativas == 2
