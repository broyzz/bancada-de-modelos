import time
from unittest.mock import patch

from fastapi.testclient import TestClient

from bancada_de_modelos.config import settings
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
        resp = client.post("/comparacoes", json={"texto": "nota", "modelos": ["gemini-3.6-flash"]})

    assert resp.status_code == 200
    dados = resp.json()
    assert len(dados) == 1
    assert dados[0]["modelo"] == "gemini-3.6-flash"
    assert dados[0]["nota"]["fornecedor"] == "Papelaria Central"


def test_rota_stream_devolve_texto_em_partes() -> None:
    def _stream_mock(texto: str, modelo: str):
        yield "fornecedor: "
        yield "Papelaria Central"

    with (
        patch("bancada_de_modelos.main.extrair_stream", side_effect=_stream_mock),
        client.stream("POST", "/respostas/stream", json={"texto": "nota"}) as r,
    ):
        conteudo = r.read()

    assert r.status_code == 200
    assert b"Papelaria Central" in conteudo


def test_rota_stream_aceita_modelo_customizado() -> None:
    modelo_recebido = []

    def _stream_mock(texto: str, modelo: str):
        modelo_recebido.append(modelo)
        yield "ok"

    with patch("bancada_de_modelos.main.extrair_stream", side_effect=_stream_mock):
        client.post("/respostas/stream", json={"texto": "nota", "modelo": "gemma3:1b"})

    assert modelo_recebido[0] == "gemma3:1b"


def test_rotas_usam_modelo_padrao_da_configuracao(monkeypatch) -> None:
    monkeypatch.setattr(settings, "modelo_padrao", "gemma3:1b")
    recebidos: list[str] = []

    async def _comparar_mock(texto: str, modelos: list[str]):
        recebidos.extend(modelos)
        return []

    async def _imagem_mock(imagem: bytes, modelos: list[str], mime_type: str):
        recebidos.extend(modelos)
        return []

    def _stream_mock(texto: str, modelo: str):
        recebidos.append(modelo)
        yield "ok"

    with (
        patch("bancada_de_modelos.main.comparar", side_effect=_comparar_mock),
        patch("bancada_de_modelos.main.comparar_imagem", side_effect=_imagem_mock),
        patch("bancada_de_modelos.main.extrair_stream", side_effect=_stream_mock),
    ):
        client.post("/comparacoes", json={"texto": "nota"})
        client.post("/comparacoes/imagem", files={"imagem": ("n.jpg", b"x", "image/jpeg")})
        client.post("/respostas/stream", json={"texto": "nota"})

    assert recebidos == ["gemma3:1b"] * 3


def test_rota_stream_mede_tempo_ate_o_primeiro_trecho() -> None:
    def _stream_mock(texto: str, modelo: str):
        time.sleep(0.1)
        yield "primeiro "
        time.sleep(0.5)
        yield "segundo"

    with patch("bancada_de_modelos.main.extrair_stream", side_effect=_stream_mock):
        resp = client.post("/respostas/stream", json={"texto": "nota"})

    tempo = float(resp.headers["X-Tempo-Primeiro-Trecho"])
    assert 0.09 <= tempo < 0.5  # não inclui a espera pelo segundo trecho
    assert resp.text == "primeiro segundo"


def test_rota_stream_devolve_502_se_o_modelo_falhar_no_inicio() -> None:
    def _stream_mock(texto: str, modelo: str):
        raise RuntimeError("modelo offline")
        yield

    with patch("bancada_de_modelos.main.extrair_stream", side_effect=_stream_mock):
        resp = client.post("/respostas/stream", json={"texto": "nota"})

    assert resp.status_code == 502
