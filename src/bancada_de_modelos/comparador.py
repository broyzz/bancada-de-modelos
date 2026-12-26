"""Envia a mesma tarefa a vários modelos de forma concorrente."""

import asyncio

from bancada_de_modelos.extrator import ResultadoExtracao, extrair, extrair_imagem


async def comparar(
    texto: str,
    modelos: list[str],
    limite: int = 5,
) -> list[ResultadoExtracao]:
    """Chama todos os modelos ao mesmo tempo, respeitando o limite de simultâneas."""
    semaforo = asyncio.Semaphore(limite)

    async def _chamar(modelo: str) -> ResultadoExtracao:
        async with semaforo:
            return await asyncio.to_thread(extrair, texto, modelo)

    resultados = await asyncio.gather(*[_chamar(m) for m in modelos], return_exceptions=True)

    saida: list[ResultadoExtracao] = []
    for modelo, r in zip(modelos, resultados, strict=True):
        if isinstance(r, BaseException):
            saida.append(ResultadoExtracao(modelo=modelo, erro=str(r), tentativas=0))
        else:
            saida.append(r)
    return saida


async def comparar_imagem(
    imagem_bytes: bytes,
    modelos: list[str],
    mime_type: str = "image/jpeg",
    limite: int = 5,
) -> list[ResultadoExtracao]:
    """Envia a imagem de uma nota a vários modelos de forma concorrente."""
    semaforo = asyncio.Semaphore(limite)

    async def _chamar(modelo: str) -> ResultadoExtracao:
        async with semaforo:
            return await asyncio.to_thread(extrair_imagem, imagem_bytes, modelo, mime_type)

    resultados = await asyncio.gather(*[_chamar(m) for m in modelos], return_exceptions=True)

    saida: list[ResultadoExtracao] = []
    for modelo, r in zip(modelos, resultados, strict=True):
        if isinstance(r, BaseException):
            saida.append(ResultadoExtracao(modelo=modelo, erro=str(r), tentativas=0))
        else:
            saida.append(r)
    return saida
