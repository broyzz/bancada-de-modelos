# Diário de estudo: bancada-de-modelos

O Claude atualiza este arquivo ao fim de cada tarefa.

## Minhas fichas

Preencha com suas palavras e copie o bloco para cada conceito novo.

### [Conceito]
- O que é, em uma frase:
- Que problema resolve:
- Onde usei:
- O que acontece quando dá errado:
- Quando eu não usaria:
- Minha dúvida:

## Tarefas concluídas

### Tarefa 1 — Formato da nota em Pydantic, com testes

**Arquivos criados:**
- `src/bancada_de_modelos/nota.py` — modelo `NotaFiscal` com 4 campos e 2 validadores
- `tests/test_nota.py` — 5 testes cobrindo o caminho feliz e os casos de erro

**Conceitos novos:**

#### Pydantic BaseModel
- O que é: uma classe que descreve a "forma" de um dado e valida os tipos automaticamente ao criar o objeto.
- Que problema resolve: evita verificar manualmente se cada campo tem o tipo certo; o Pydantic faz isso ao instanciar.
- Onde usei: `NotaFiscal(fornecedor=..., cnpj=..., data=..., valor=...)` já valida tudo.
- O que acontece quando dá errado: levanta `ValidationError` com uma lista de erros detalhados.
- Quando eu não usaria: para objetos internos simples onde a validação não agrega valor.
- Minha dúvida:

```python
from pydantic import BaseModel
from datetime import date

class NotaFiscal(BaseModel):
    fornecedor: str
    data: date

nota = NotaFiscal(fornecedor="Acme", data="2024-01-15")  # string → date automaticamente
```

#### field_validator
- O que é: um decorador que adiciona uma regra de validação extra a um campo específico.
- Que problema resolve: validações que vão além do tipo — por exemplo, "o valor não pode ser negativo".
- Onde usei: `valor_deve_ser_positivo` rejeita zero e negativos; `cnpj_formato_valido` verifica o padrão XX.XXX.XXX/XXXX-XX.
- O que acontece quando dá errado: `raise ValueError(...)` dentro do validador vira um item no `ValidationError`.
- Quando eu não usaria: quando a constraint cabe em `Field(gt=0)` — mais curto para casos simples.
- Minha dúvida:

```python
from pydantic import field_validator

class NotaFiscal(BaseModel):
    valor: Decimal

    @field_validator("valor")
    @classmethod
    def valor_positivo(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("deve ser positivo")
        return v  # sempre retorne o valor no fim
```

#### pytest.raises
- O que é: gerenciador de contexto que faz um teste passar quando o código levanta a exceção esperada.
- Que problema resolve: testar que erros são disparados corretamente (testar o caminho infeliz).
- Onde usei: `with pytest.raises(ValidationError):` em todos os testes de entrada inválida.
- O que acontece quando dá errado: se a exceção não for levantada, o teste falha.
- Quando eu não usaria: quando quero testar o retorno de uma chamada bem-sucedida.
- Minha dúvida:

```python
import pytest
from pydantic import ValidationError

def test_valor_negativo_e_invalido():
    with pytest.raises(ValidationError):
        NotaFiscal(fornecedor="X", cnpj="00.000.000/0001-00",
                   data="2024-01-01", valor="-5")
```

---

**3 perguntas para você responder (sem consultar as respostas):**

1. Se você passar `valor="abc"` para `NotaFiscal`, o Pydantic levanta `ValidationError` ou `ValueError`? Por quê?
2. No `field_validator`, por que o método tem `@classmethod` além do próprio decorador?
3. Se eu remover o `return v` no final do validador, o que acontece com o campo após a validação?
