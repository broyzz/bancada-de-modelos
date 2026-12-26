import json
from unittest.mock import patch

from bancada_de_modelos.extrator import ResultadoExtracao, extrair

# Retorno padrão de _chamar_modelo: (texto_json, tokens_entrada, tokens_saida)
_NOTA_JSON = json.dumps(
    {
        "fornecedor": "Papelaria Central",
        "cnpj": "12.345.678/0001-90",
        "data": "2024-03-15",
        "valor": "150.00",
    }
)
_OK = (_NOTA_JSON, 100, 50)

_NOTA_INVALIDA_JSON = json.dumps(
    {
        "fornecedor": "Acme",
        "cnpj": "12.345.678/0001-90",
        "data": "2024-01-01",
        "valor": "-50.00",
    }
)
_INVALIDO = (_NOTA_INVALIDA_JSON, 90, 40)


def test_extrair_retorna_nota_valida_em_uma_tentativa() -> None:
    with patch("bancada_de_modelos.extrator._chamar_modelo", return_value=_OK):
        resultado = extrair("texto qualquer", "gemini-2.0-flash")
    assert resultado.nota is not None
    assert resultado.nota.fornecedor == "Papelaria Central"
    assert resultado.tentativas == 1
    assert resultado.erro is None


def test_resultado_inclui_medicao() -> None:
    with patch("bancada_de_modelos.extrator._chamar_modelo", return_value=_OK):
        resultado = extrair("texto", "gemini-2.0-flash")
    assert resultado.medicao is not None
    assert resultado.medicao.tempo_segundos >= 0
    assert resultado.medicao.tokens_entrada == 100
    assert resultado.medicao.tokens_saida == 50


def test_custo_calculado_para_modelo_conhecido() -> None:
    with patch("bancada_de_modelos.extrator._chamar_modelo", return_value=_OK):
        resultado = extrair("texto", "gemini-2.0-flash")
    assert resultado.medicao is not None
    assert resultado.medicao.custo is not None
    assert resultado.medicao.custo > 0


def test_custo_nulo_para_modelo_desconhecido() -> None:
    with patch("bancada_de_modelos.extrator._chamar_modelo", return_value=_OK):
        resultado = extrair("texto", "gemma3:1b")
    assert resultado.medicao is not None
    assert resultado.medicao.custo is None


def test_tokens_acumulados_em_duas_tentativas() -> None:
    with patch(
        "bancada_de_modelos.extrator._chamar_modelo",
        side_effect=[_INVALIDO, _OK],
    ):
        resultado = extrair("texto", "gemini-2.0-flash")
    assert resultado.tentativas == 2
    assert resultado.medicao is not None
    assert resultado.medicao.tokens_entrada == 90 + 100
    assert resultado.medicao.tokens_saida == 40 + 50


def test_extrair_tenta_novamente_apos_resposta_invalida() -> None:
    with patch(
        "bancada_de_modelos.extrator._chamar_modelo",
        side_effect=[_INVALIDO, _OK],
    ):
        resultado = extrair("texto", "gemini-2.0-flash")
    assert resultado.nota is not None
    assert resultado.tentativas == 2
    assert resultado.erro is None


def test_extrair_registra_erro_quando_ambas_tentativas_falham() -> None:
    with patch(
        "bancada_de_modelos.extrator._chamar_modelo",
        side_effect=[_INVALIDO, _INVALIDO],
    ):
        resultado = extrair("texto", "gemini-2.0-flash")
    assert resultado.nota is None
    assert resultado.tentativas == 2
    assert resultado.erro is not None


def test_extrair_registra_erro_em_json_invalido() -> None:
    nao_json = ("não json", None, None)
    with patch("bancada_de_modelos.extrator._chamar_modelo", side_effect=[nao_json, nao_json]):
        resultado = extrair("texto", "gemini-2.0-flash")
    assert resultado.nota is None
    assert resultado.erro is not None


def test_resultado_tem_campo_modelo() -> None:
    with patch("bancada_de_modelos.extrator._chamar_modelo", return_value=_OK):
        resultado = extrair("texto", "gemini-2.0-flash")
    assert resultado.modelo == "gemini-2.0-flash"


def test_chamar_modelo_escolhe_gemini() -> None:
    with patch("bancada_de_modelos.extrator._chamar_gemini", return_value=_OK) as mock:
        extrair("texto", "gemini-2.0-flash")
    mock.assert_called()


def test_chamar_modelo_escolhe_ollama() -> None:
    with patch("bancada_de_modelos.extrator._chamar_ollama", return_value=_OK) as mock:
        extrair("texto", "gemma3:1b")
    mock.assert_called()


def test_resultado_e_aceito_e_registra_duas_tentativas() -> None:
    with patch(
        "bancada_de_modelos.extrator._chamar_modelo",
        side_effect=[_INVALIDO, _OK],
    ):
        resultado = extrair("texto", "gemini-2.0-flash")
    assert isinstance(resultado, ResultadoExtracao)
    assert resultado.nota is not None
    assert resultado.tentativas == 2
