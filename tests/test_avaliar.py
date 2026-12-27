"""Testes para o script de avaliação."""

from decimal import Decimal
from unittest.mock import patch

import pytest

from bancada_de_modelos.avaliar import avaliar_modelo, gerar_tabela, main
from bancada_de_modelos.config import settings
from bancada_de_modelos.extrator import ResultadoExtracao
from bancada_de_modelos.medicao import Medicao
from bancada_de_modelos.nota import NotaFiscal

_NOTAS = [
    {
        "id": "nota_001",
        "texto": "qualquer texto",
        "esperado": {
            "fornecedor": "Papelaria Modelo Ltda",
            "cnpj": "12.345.678/0001-90",
            "data": "2024-03-15",
            "valor": "150.00",
        },
    },
    {
        "id": "nota_002",
        "texto": "outro texto",
        "esperado": {
            "fornecedor": "TechSuprimentos SA",
            "cnpj": "98.765.432/0001-10",
            "data": "2024-07-10",
            "valor": "2300.00",
        },
    },
]


@pytest.fixture(autouse=True)
def _sem_pausa(monkeypatch) -> None:
    monkeypatch.setattr(settings, "pausa_gemini_segundos", 0)
    monkeypatch.setattr("bancada_de_modelos.avaliar.ESPERA_INICIAL_SEGUNDOS", 0)


def _nota_correta(esperado: dict) -> NotaFiscal:
    return NotaFiscal(**esperado)


def _resultado_certo(texto: str, modelo: str) -> ResultadoExtracao:
    item = next(n for n in _NOTAS if n["texto"] == texto)
    return ResultadoExtracao(
        modelo=modelo,
        nota=_nota_correta(item["esperado"]),
        tentativas=1,
        medicao=Medicao(
            tempo_segundos=1.0, tokens_entrada=100, tokens_saida=50, custo=Decimal("0.00003")
        ),
    )


def test_avaliar_modelo_conta_acertos() -> None:
    with patch("bancada_de_modelos.avaliar.extrair", side_effect=_resultado_certo):
        resultado = avaliar_modelo(_NOTAS, "gemini-3.6-flash")

    assert resultado["total"] == 2
    assert resultado["invalidas"] == 0
    for campo in ["fornecedor", "cnpj", "data", "valor"]:
        assert resultado["acertos"][campo] == 2


def test_avaliar_modelo_conta_invalidas() -> None:
    def _falhar(texto: str, modelo: str) -> ResultadoExtracao:
        return ResultadoExtracao(modelo=modelo, nota=None, tentativas=2, erro="erro")

    with patch("bancada_de_modelos.avaliar.extrair", side_effect=_falhar):
        resultado = avaliar_modelo(_NOTAS, "gemini-3.6-flash")

    assert resultado["invalidas"] == 2
    for campo in ["fornecedor", "cnpj", "data", "valor"]:
        assert resultado["acertos"][campo] == 0


def test_gerar_tabela_tem_colunas_corretas() -> None:
    dados = [
        {
            "modelo": "gemini-3.6-flash",
            "total": 2,
            "invalidas": 0,
            "falhas": 1,
            "acertos": {"fornecedor": 2, "cnpj": 1, "data": 2, "valor": 2},
            "tempo_mediano": 1.0,
            "custo_por_100": 0.015,
        }
    ]
    tabela = gerar_tabela(dados)
    assert "gemini-3.6-flash" in tabela
    assert "fornecedor" in tabela
    assert "2/2" in tabela
    assert "1/2" in tabela
    assert "| falhas na chamada | 1/2 |" in tabela


def test_valor_com_menos_casas_decimais_conta_como_acerto() -> None:
    """O modelo devolve 150.0 (número JSON) e o esperado é "150.00"."""

    def _valor_numerico(texto: str, modelo: str) -> ResultadoExtracao:
        item = next(n for n in _NOTAS if n["texto"] == texto)
        esperado = item["esperado"]
        nota = NotaFiscal(**{**esperado, "valor": float(esperado["valor"])})
        return ResultadoExtracao(modelo=modelo, nota=nota)

    with patch("bancada_de_modelos.avaliar.extrair", side_effect=_valor_numerico):
        resultado = avaliar_modelo(_NOTAS, "gemini-3.6-flash")

    assert resultado["acertos"]["valor"] == 2


def test_falha_em_uma_nota_nao_derruba_a_avaliacao() -> None:
    def _falhar_na_primeira(texto: str, modelo: str) -> ResultadoExtracao:
        if texto == _NOTAS[0]["texto"]:
            raise RuntimeError("limite de uso atingido")
        return _resultado_certo(texto, modelo)

    with patch("bancada_de_modelos.avaliar.extrair", side_effect=_falhar_na_primeira):
        resultado = avaliar_modelo(_NOTAS, "gemini-3.6-flash")

    assert resultado["falhas"] == 1
    assert resultado["invalidas"] == 0
    assert resultado["acertos"]["valor"] == 1
    # a nota que falhou não entra na média de custo
    assert resultado["custo_por_100"] == Decimal("0.0030")


@pytest.mark.parametrize(("modelo", "pausas"), [("gemini-3.6-flash", 1), ("gemma3:1b", 0)])
def test_pausa_entre_notas_so_no_gemini(monkeypatch, modelo: str, pausas: int) -> None:
    monkeypatch.setattr(settings, "pausa_gemini_segundos", 6)
    with (
        patch("bancada_de_modelos.avaliar.extrair", side_effect=_resultado_certo),
        patch("bancada_de_modelos.avaliar.time.sleep") as mock_sleep,
    ):
        avaliar_modelo(_NOTAS, modelo)
    assert mock_sleep.call_count == pausas


@pytest.mark.parametrize(
    ("argumento", "esperados"),
    [
        ("gemini-3.6-flash, gemma3:1b,", ["gemini-3.6-flash", "gemma3:1b"]),
        (",", ["modelo-padrao"]),
    ],
)
def test_lista_de_modelos_ignora_espacos_e_itens_vazios(
    monkeypatch, argumento: str, esperados: list[str]
) -> None:
    monkeypatch.setattr(settings, "modelo_padrao", "modelo-padrao")
    monkeypatch.setattr("sys.argv", ["avaliar", argumento])
    with (
        patch("bancada_de_modelos.avaliar._carregar_notas", return_value=_NOTAS),
        patch("bancada_de_modelos.avaliar.extrair", side_effect=_resultado_certo) as mock_extrair,
    ):
        main()

    chamados = [chamada.args[1] for chamada in mock_extrair.call_args_list]
    assert chamados == [modelo for modelo in esperados for _ in _NOTAS]


class _ErroDaApi(Exception):
    """Imita o erro do SDK do Gemini, que traz o código HTTP em `code`."""

    def __init__(self, code: int, mensagem: str = "sobrecarga") -> None:
        super().__init__(mensagem)
        self.code = code


@pytest.mark.parametrize(
    ("erros", "chamadas", "falhas"),
    [
        ([_ErroDaApi(503), _ErroDaApi(429)], 3, 0),  # passageiros: tenta de novo e acerta
        ([_ErroDaApi(503)] * 5, 5, 1),  # desiste depois de 5 tentativas
        ([_ErroDaApi(400)], 1, 1),  # erro definitivo: não repete
        ([_ErroDaApi(429, "GenerateRequestsPerDay")], 1, 1),  # cota do dia: não adianta esperar
    ],
)
def test_so_repete_erros_passageiros(erros: list[Exception], chamadas: int, falhas: int) -> None:
    nota = _NOTAS[0]
    certo = _resultado_certo(str(nota["texto"]), "gemini-3.6-flash")
    with patch("bancada_de_modelos.avaliar.extrair", side_effect=[*erros, certo]) as extrair:
        resultado = avaliar_modelo([nota], "gemini-3.6-flash")

    assert extrair.call_count == chamadas
    assert resultado["falhas"] == falhas


def test_carrega_o_modelo_local_antes_de_medir() -> None:
    with (
        patch("bancada_de_modelos.avaliar.extrair", side_effect=_resultado_certo),
        patch("bancada_de_modelos.avaliar.httpx.post") as post,
    ):
        avaliar_modelo(_NOTAS, "gemma3:1b")

    post.assert_called_once()
    assert post.call_args.kwargs["json"] == {"model": "gemma3:1b"}
