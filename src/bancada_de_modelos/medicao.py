"""Medição de tempo, tokens consumidos e custo estimado de uma chamada."""

import json
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel


class Medicao(BaseModel):
    tempo_segundos: float
    tokens_entrada: int | None = None
    tokens_saida: int | None = None
    custo: Decimal | None = None


def calcular_custo(
    modelo: str,
    tokens_entrada: int | None,
    tokens_saida: int | None,
) -> Decimal | None:
    """Retorna o custo em USD ou None se o modelo não estiver na tabela de preços."""
    if tokens_entrada is None or tokens_saida is None:
        return None
    precos = _carregar_precos()
    if modelo not in precos:
        return None
    p = precos[modelo]
    custo = Decimal(str(tokens_entrada)) / Decimal("1000000") * Decimal(
        str(p["entrada_por_milhao"])
    ) + Decimal(str(tokens_saida)) / Decimal("1000000") * Decimal(str(p["saida_por_milhao"]))
    return custo.quantize(Decimal("0.000001"))


def _carregar_precos() -> dict:
    caminho = Path(__file__).parent / "precos.json"
    return json.loads(caminho.read_text(encoding="utf-8"))["modelos"]
