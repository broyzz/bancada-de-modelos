import pytest
from pydantic import ValidationError

from bancada_de_modelos.nota import NotaFiscal

NOTA_VALIDA = {
    "fornecedor": "Papelaria Central",
    "cnpj": "12.345.678/0001-90",
    "data": "2024-03-15",
    "valor": "150.00",
}


def test_nota_valida_e_criada_com_sucesso() -> None:
    nota = NotaFiscal(**NOTA_VALIDA)
    assert nota.fornecedor == "Papelaria Central"
    assert str(nota.valor) == "150.00"


def test_valor_negativo_e_invalido() -> None:
    with pytest.raises(ValidationError):
        NotaFiscal(**{**NOTA_VALIDA, "valor": "-10.00"})


def test_valor_zero_e_invalido() -> None:
    with pytest.raises(ValidationError):
        NotaFiscal(**{**NOTA_VALIDA, "valor": "0"})


def test_cnpj_sem_formatacao_e_invalido() -> None:
    with pytest.raises(ValidationError):
        NotaFiscal(**{**NOTA_VALIDA, "cnpj": "12345678000190"})


def test_data_invalida_e_rejeitada() -> None:
    with pytest.raises(ValidationError):
        NotaFiscal(**{**NOTA_VALIDA, "data": "não-é-uma-data"})
