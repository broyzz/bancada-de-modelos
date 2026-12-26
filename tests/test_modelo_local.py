"""Testa a integração com o Ollama (modelo local) sem fazer chamadas reais."""

import json
from unittest.mock import MagicMock, patch

from bancada_de_modelos.extrator import _chamar_ollama, extrair

_NOTA_JSON = json.dumps(
    {
        "fornecedor": "Papelaria Central",
        "cnpj": "12.345.678/0001-90",
        "data": "2024-03-15",
        "valor": "150.00",
    }
)


def test_chamar_ollama_envia_requisicao_correta() -> None:
    resposta_mock = MagicMock()
    resposta_mock.json.return_value = {
        "response": _NOTA_JSON,
        "prompt_eval_count": 80,
        "eval_count": 30,
    }
    with patch("httpx.post", return_value=resposta_mock) as mock_post:
        _chamar_ollama("prompt de teste", "gemma3:1b")

    mock_post.assert_called_once()
    chamada = mock_post.call_args
    assert "api/generate" in chamada.args[0]
    assert chamada.kwargs["json"]["model"] == "gemma3:1b"
    assert chamada.kwargs["json"]["stream"] is False
    assert chamada.kwargs["json"]["format"] == "json"
    assert chamada.kwargs["timeout"] == 60


def test_chamar_ollama_retorna_tokens_do_ollama() -> None:
    resposta_mock = MagicMock()
    resposta_mock.json.return_value = {
        "response": _NOTA_JSON,
        "prompt_eval_count": 80,
        "eval_count": 30,
    }
    with patch("httpx.post", return_value=resposta_mock):
        _, tokens_in, tokens_out = _chamar_ollama("prompt", "gemma3:1b")

    assert tokens_in == 80
    assert tokens_out == 30


def test_modelo_local_e_escolhido_automaticamente_por_nome() -> None:
    """Trocar o nome do modelo na config é suficiente — nenhum código muda."""
    ok = (_NOTA_JSON, 80, 30)
    with patch("bancada_de_modelos.extrator._chamar_ollama", return_value=ok) as mock_ollama:
        extrair("texto", "gemma3:1b")
    mock_ollama.assert_called_once()


def test_modelo_ollama_sem_tokens_retorna_custo_nulo() -> None:
    """Ollama local não tem custo — resultado deve ter custo None."""
    ok = (_NOTA_JSON, None, None)
    with patch("bancada_de_modelos.extrator._chamar_modelo", return_value=ok):
        resultado = extrair("texto", "gemma3:1b")
    assert resultado.medicao is not None
    assert resultado.medicao.custo is None
