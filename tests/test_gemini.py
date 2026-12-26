"""Testa a integração com o Gemini sem fazer chamadas reais."""

import json
from unittest.mock import MagicMock, patch

from bancada_de_modelos.extrator import _chamar_gemini, extrair


def _cliente_simulado(raciocinio: int | None) -> MagicMock:
    cliente = MagicMock()
    resposta = cliente.models.generate_content.return_value
    resposta.text = "{}"
    resposta.usage_metadata.prompt_token_count = 100
    resposta.usage_metadata.candidates_token_count = 50
    resposta.usage_metadata.thoughts_token_count = raciocinio
    return cliente


def test_gemini_tem_tempo_maximo_de_60_segundos() -> None:
    with patch("google.genai.Client", return_value=_cliente_simulado(None)) as mock:
        _chamar_gemini("prompt", "gemini-3.6-flash")
    assert mock.call_args.kwargs["http_options"].timeout == 60_000


def test_tokens_de_raciocinio_contam_como_saida() -> None:
    with patch("google.genai.Client", return_value=_cliente_simulado(30)):
        _, entrada, saida = _chamar_gemini("prompt", "gemini-3.6-flash")
    assert (entrada, saida) == (100, 80)


def test_json_que_nao_e_objeto_gera_nova_tentativa() -> None:
    lista = (json.dumps(["não", "é", "uma", "nota"]), 10, 5)
    with patch("bancada_de_modelos.extrator._chamar_modelo", return_value=lista):
        resultado = extrair("texto", "gemini-3.6-flash")
    assert resultado.tentativas == 2
    assert resultado.nota is None
    assert resultado.erro is not None
