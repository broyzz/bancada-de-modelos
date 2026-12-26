from decimal import Decimal

from bancada_de_modelos.medicao import Medicao, calcular_custo


def test_custo_calculado_corretamente() -> None:
    # gemini-3.6-flash: entrada $1.50/M, saída $7.50/M
    # 1000 tokens entrada = $0.0015, 500 tokens saída = $0.00375 → total $0.00525
    custo = calcular_custo("gemini-3.6-flash", 1000, 500)
    assert custo == Decimal("0.005250")


def test_custo_nulo_para_modelo_sem_preco() -> None:
    custo = calcular_custo("modelo-desconhecido", 1000, 500)
    assert custo is None


def test_custo_nulo_quando_tokens_ausentes() -> None:
    assert calcular_custo("gemini-3.6-flash", None, 500) is None
    assert calcular_custo("gemini-3.6-flash", 1000, None) is None
    assert calcular_custo("gemini-3.6-flash", None, None) is None


def test_medicao_aceita_custo_nulo() -> None:
    m = Medicao(tempo_segundos=1.5, tokens_entrada=100, tokens_saida=50, custo=None)
    assert m.custo is None
    assert m.tempo_segundos == 1.5
