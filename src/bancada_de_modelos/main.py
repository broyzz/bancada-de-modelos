from fastapi import FastAPI, Form, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from bancada_de_modelos.comparador import comparar, comparar_imagem
from bancada_de_modelos.extrator import ResultadoExtracao, extrair_stream

app = FastAPI(title="bancada-de-modelos")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


class RequisicaoComparacao(BaseModel):
    texto: str
    modelos: list[str]


@app.post("/comparacoes")
async def rota_comparacoes(req: RequisicaoComparacao) -> list[ResultadoExtracao]:
    return await comparar(req.texto, req.modelos)


class RequisicaoStream(BaseModel):
    texto: str
    modelo: str = "gemini-2.0-flash"


@app.post("/respostas/stream")
def rota_stream(req: RequisicaoStream) -> StreamingResponse:
    return StreamingResponse(extrair_stream(req.texto, req.modelo), media_type="text/plain")


@app.post("/comparacoes/imagem")
async def rota_imagem(
    imagem: UploadFile,
    modelos: str = Form(default="gemini-2.0-flash"),
) -> list[ResultadoExtracao]:
    conteudo = await imagem.read()
    lista = [m.strip() for m in modelos.split(",")]
    return await comparar_imagem(conteudo, lista, imagem.content_type or "image/jpeg")
