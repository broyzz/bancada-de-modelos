import time
from itertools import chain

from fastapi import FastAPI, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from bancada_de_modelos.comparador import comparar, comparar_imagem
from bancada_de_modelos.config import settings
from bancada_de_modelos.extrator import ResultadoExtracao, extrair_stream

app = FastAPI(title="bancada-de-modelos")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


class RequisicaoComparacao(BaseModel):
    texto: str
    modelos: list[str] = Field(default_factory=lambda: [settings.modelo_padrao], min_length=1)


@app.post("/comparacoes")
async def rota_comparacoes(req: RequisicaoComparacao) -> list[ResultadoExtracao]:
    return await comparar(req.texto, req.modelos)


class RequisicaoStream(BaseModel):
    texto: str
    modelo: str = Field(default_factory=lambda: settings.modelo_padrao)


@app.post("/respostas/stream")
def rota_stream(req: RequisicaoStream) -> StreamingResponse:
    inicio = time.perf_counter()
    trechos = extrair_stream(req.texto, req.modelo)
    try:
        primeiro = next(trechos, "")  # os cabeçalhos só saem depois do primeiro trecho
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Falha no modelo: {exc}") from exc
    tempo = time.perf_counter() - inicio

    return StreamingResponse(
        chain([primeiro], trechos),
        media_type="text/plain",
        headers={"X-Tempo-Primeiro-Trecho": f"{tempo:.3f}"},
    )


@app.post("/comparacoes/imagem")
async def rota_imagem(
    imagem: UploadFile,
    modelos: str = Form(default=""),
) -> list[ResultadoExtracao]:
    conteudo = await imagem.read()
    lista = [m.strip() for m in modelos.split(",") if m.strip()] or [settings.modelo_padrao]
    return await comparar_imagem(conteudo, lista, imagem.content_type or "image/jpeg")
