import re
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, field_validator


class NotaFiscal(BaseModel):
    fornecedor: str
    cnpj: str
    data: date
    valor: Decimal

    @field_validator("cnpj")
    @classmethod
    def cnpj_formato_valido(cls, v: str) -> str:
        if not re.fullmatch(r"\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}", v):
            raise ValueError("CNPJ deve estar no formato XX.XXX.XXX/XXXX-XX")
        return v

    @field_validator("valor")
    @classmethod
    def valor_deve_ser_positivo(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("valor deve ser maior que zero")
        return v
