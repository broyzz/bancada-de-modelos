from fastapi import FastAPI, Form, UploadFile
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
    return StreamingResponse(extrair_stream(req.texto, req.modelo), media_type="text/plain")


@app.post("/comparacoes/imagem")
async def rota_imagem(
    imagem: UploadFile,
    modelos: str = Form(default=""),
) -> list[ResultadoExtracao]:
    conteudo = await imagem.read()
    lista = [m.strip() for m in modelos.split(",") if m.strip()] or [settings.modelo_padrao]
    return await comparar_imagem(conteudo, lista, imagem.content_type or "image/jpeg")
