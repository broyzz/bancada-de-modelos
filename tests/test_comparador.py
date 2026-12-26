import asyncio
import threading
import time
from unittest.mock import patch

from bancada_de_modelos.comparador import comparar
from bancada_de_modelos.extrator import ResultadoExtracao
from bancada_de_modelos.nota import NotaFiscal


def _resultado_ok(modelo: str) -> ResultadoExtracao:
    nota = NotaFiscal(
        fornecedor="X",
        cnpj="12.345.678/0001-90",
        data="2024-01-01",
        valor="10",
    )
    return ResultadoExtracao(modelo=modelo, nota=nota, tentativas=1)


def test_comparar_retorna_um_resultado_por_modelo() -> None:
    with patch(
        "bancada_de_modelos.comparador.extrair",
        side_effect=lambda texto, modelo: _resultado_ok(modelo),
    ):
        resultados = asyncio.run(comparar("texto", ["a", "b"]))
    assert len(resultados) == 2
    assert resultados[0].modelo == "a"
    assert resultados[1].modelo == "b"


def test_comparacao_simultanea_e_mais_rapida_que_sequencial() -> None:
    def _extrair_lento(texto: str, modelo: str) -> ResultadoExtracao:
        time.sleep(1)
        return _resultado_ok(modelo)

    with patch("bancada_de_modelos.comparador.extrair", side_effect=_extrair_lento):
        inicio = time.perf_counter()
        asyncio.run(comparar("texto", ["a", "b"]))
        duracao = time.perf_counter() - inicio

    assert duracao < 1.5


def test_semaforo_limita_chamadas_simultaneas() -> None:
    lock = threading.Lock()
    ativas = [0]
    max_simultaneas = [0]

    def _extrair_rastreado(texto: str, modelo: str) -> ResultadoExtracao:
        with lock:
            ativas[0] += 1
            max_simultaneas[0] = max(max_simultaneas[0], ativas[0])
        time.sleep(0.05)
        with lock:
            ativas[0] -= 1
        return _resultado_ok(modelo)

    with patch("bancada_de_modelos.comparador.extrair", side_effect=_extrair_rastreado):
        asyncio.run(comparar("texto", [f"m{i}" for i in range(10)], limite=2))

    assert max_simultaneas[0] <= 2


def test_modelo_que_falha_nao_cancela_outros() -> None:
    def _extrair_com_falha(texto: str, modelo: str) -> ResultadoExtracao:
        if modelo == "modelo-ruim":
            raise RuntimeError("API offline")
        return _resultado_ok(modelo)

    with patch("bancada_de_modelos.comparador.extrair", side_effect=_extrair_com_falha):
        resultados = asyncio.run(comparar("texto", ["modelo-bom", "modelo-ruim"]))

    assert resultados[0].nota is not None
    assert resultados[1].nota is None
    assert resultados[1].erro is not None
