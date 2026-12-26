"""Script de avaliação: compara modelos em um conjunto de notas conferidas.

Uso:
    python -m bancada_de_modelos.avaliar
    python -m bancada_de_modelos.avaliar gemini-3.6-flash,gemma3:1b
"""

from __future__ import annotations

import json
import sys
import time
from decimal import Decimal
from pathlib import Path
from statistics import median
from typing import Any

from bancada_de_modelos.config import settings
from bancada_de_modelos.extrator import extrair
from bancada_de_modelos.nota import NotaFiscal

CAMPOS = ["fornecedor", "cnpj", "data", "valor"]
_NOTAS_PADRAO = Path(__file__).parent.parent.parent / "data" / "notas_avaliacao.json"


def _carregar_notas(caminho: Path) -> list[dict[str, Any]]:
    return json.loads(caminho.read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def avaliar_modelo(notas: list[dict[str, Any]], modelo: str) -> dict[str, Any]:
    """Roda a extração em todas as notas e agrega os resultados."""
    acertos: dict[str, int] = {c: 0 for c in CAMPOS}
    invalidas = 0
    falhas = 0
    tempos: list[float] = []
    custos: list[Decimal] = []

    for indice, item in enumerate(notas):
        if indice > 0 and "gemini" in modelo.lower():
            time.sleep(settings.pausa_gemini_segundos)  # respeita o limite gratuito por minuto
        try:
            resultado = extrair(item["texto"], modelo)
        except Exception as exc:  # uma chamada com falha não pode derrubar a avaliação
            falhas += 1
            print(f"Falha em {item['id']} com {modelo}: {exc}", file=sys.stderr)
            continue

        if resultado.nota is None:
            invalidas += 1
        else:
            # Validar o esperado converte os tipos: Decimal("150.0") == Decimal("150.00")
            esperado = NotaFiscal(**item["esperado"])
            for campo in CAMPOS:
                if getattr(esperado, campo) == getattr(resultado.nota, campo):
                    acertos[campo] += 1
        if resultado.medicao:
            tempos.append(resultado.medicao.tempo_segundos)
            if resultado.medicao.custo is not None:
                custos.append(resultado.medicao.custo)

    total = len(notas)
    return {
        "modelo": modelo,
        "total": total,
        "invalidas": invalidas,
        "falhas": falhas,
        "acertos": acertos,
        "tempo_mediano": round(median(tempos), 2) if tempos else None,
        "custo_por_100": round(sum(custos) / len(custos) * 100, 4) if custos else None,
    }


def gerar_tabela(resultados: list[dict[str, Any]]) -> str:
    """Converte os resultados em uma tabela Markdown."""
    modelos = [r["modelo"] for r in resultados]
    sep = " | ".join(["---"] * len(modelos))
    linhas = [
        f"| Métrica | {' | '.join(modelos)} |",
        f"| --- | {sep} |",
    ]

    total = resultados[0]["total"]
    for campo in CAMPOS:
        valores = [f"{r['acertos'][campo]}/{total}" for r in resultados]
        linhas.append(f"| {campo} | {' | '.join(valores)} |")

    invalidas = [f"{r['invalidas']}/{total}" for r in resultados]
    linhas.append(f"| formato inválido | {' | '.join(invalidas)} |")

    falhas = [f"{r['falhas']}/{total}" for r in resultados]
    linhas.append(f"| falhas na chamada | {' | '.join(falhas)} |")

    tempos = [
        f"{r['tempo_mediano']} s" if r["tempo_mediano"] is not None else "—" for r in resultados
    ]
    linhas.append(f"| tempo mediano | {' | '.join(tempos)} |")

    custos = [
        f"${r['custo_por_100']}" if r["custo_por_100"] is not None else "—" for r in resultados
    ]
    linhas.append(f"| custo/100 notas (simulado) | {' | '.join(custos)} |")

    return "\n".join(linhas)


def main() -> None:
    args = sys.argv[1:]
    informados = args[0].split(",") if args else []
    modelos = [m.strip() for m in informados if m.strip()] or [settings.modelo_padrao]
    notas = _carregar_notas(_NOTAS_PADRAO)

    print(f"Avaliando {len(notas)} notas com {len(modelos)} modelo(s)...\n")
    resultados = [avaliar_modelo(notas, m) for m in modelos]
    print(gerar_tabela(resultados))


if __name__ == "__main__":
    main()
