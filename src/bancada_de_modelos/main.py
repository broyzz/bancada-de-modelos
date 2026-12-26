from fastapi import FastAPI
from pydantic import BaseModel

from bancada_de_modelos.comparador import comparar
from bancada_de_modelos.extrator import ResultadoExtracao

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
