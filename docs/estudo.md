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

### Tarefa 2 — Chamada direta a um modelo e validação

**Arquivos criados/modificados:**
- `src/bancada_de_modelos/extrator.py` — função `extrair(texto, modelo)` que chama Gemini ou Ollama e valida a resposta
- `src/bancada_de_modelos/config.py` — adicionados `gemini_api_key`, `ollama_url` e `modelo_padrao`
- `tests/test_extrator.py` — 5 testes com mocks das chamadas de API

**Conceitos novos:**

#### unittest.mock.patch
- O que é: substitui temporariamente uma função por um objeto controlável durante o teste.
- Que problema resolve: permite testar código que chama APIs externas sem fazer chamadas reais.
- Onde usei: `patch("bancada_de_modelos.extrator._chamar_modelo", return_value=_NOTA_JSON)` evita chamar o Gemini.
- O que acontece quando dá errado: se o nome do caminho estiver errado, o mock não é aplicado e o teste chama a função real.
- Quando eu não usaria: quando quero testar a integração real (testes de integração).
- Minha dúvida:

```python
from unittest.mock import patch

with patch("modulo.funcao", return_value="resposta simulada"):
    resultado = funcao_que_chama_modulo()
# fora do `with`, a função original é restaurada
```

#### Importação lazy (dentro da função)
- O que é: importar uma biblioteca somente quando a função que a usa é chamada.
- Que problema resolve: evita que testes quebrem ao importar o módulo quando a biblioteca não está instalada ou não precisa ser carregada.
- Onde usei: `from google import genai` dentro de `_chamar_gemini` — testes que mocam `_chamar_gemini` nunca chegam nessa linha.
- O que acontece quando dá errado: se a biblioteca não estiver instalada e a função for chamada sem mock, importa o erro na hora da chamada.
- Quando eu não usaria: quando a biblioteca é usada por toda a aplicação e o custo de importação importa.
- Minha dúvida:

```python
def _chamar_gemini(prompt: str, modelo: str) -> str:
    from google import genai  # importado só quando esta função é chamada
    ...
```

---

**3 perguntas para você responder:**

1. Por que mocamos `_chamar_modelo` em vez de `_chamar_gemini` diretamente nos primeiros testes?
2. Se eu mudar `GEMINI_API_KEY` no `.env` mas o teste usa mock, o teste usa a chave real? Por quê?
3. O que acontece se o modelo retornar um JSON válido mas com um campo a mais que não existe no `NotaFiscal`?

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
